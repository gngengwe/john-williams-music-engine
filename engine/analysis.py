"""Deterministic observations computed from canonical events + declared context.

Every observation records: id, type, value, evidence event IDs, context IDs,
method + method version, origin, and a fingerprint of the inputs it depends
on. Origins:
  * "computed"            exact arithmetic over events/context
  * "heuristic_proposal"  a rule-based analytical candidate (e.g. passing tone)

Nothing here is inferred from a title, film, or composer. Missing key or chord
context makes the dependent analyses *unavailable*; it never falls back to a
default key or chord.
"""

from __future__ import annotations

import hashlib
import json
from dataclasses import dataclass
from fractions import Fraction
from typing import Any, Optional

from .models import ContextRegion, Event, MusicalVersion, Phrase, Project
from .rational import format_q, parse_q
from . import theory

METHOD_VERSION = "1"


# --------------------------------------------------------------------------
# helpers


@dataclass
class Note:
    ev: Event
    on: Fraction
    off: Fraction

    @property
    def id(self) -> str:
        return self.ev.id

    @property
    def midi(self) -> int:
        return int(self.ev.sounding_midi)

    @property
    def dur(self) -> Fraction:
        return self.off - self.on

    @property
    def spelled(self) -> tuple[str, int, int]:
        wp = self.ev.written_pitch
        if wp is not None:
            return (wp.step, wp.alter, wp.octave)
        return theory.midi_to_default_spelling(self.midi)

    @property
    def spelling_origin(self) -> str:
        return "supplied" if self.ev.written_pitch is not None else "inferred_default_sharps"

    @property
    def name(self) -> str:
        s = self.spelled
        return theory.note_name(*s)


def _fp(payload: Any) -> str:
    raw = json.dumps(payload, sort_keys=True, ensure_ascii=False, default=str)
    return hashlib.sha256(raw.encode("utf-8")).hexdigest()[:16]


def _span(a: Fraction, b: Fraction) -> dict:
    return {"start": format_q(a), "end": format_q(b)}


def _q(x: Fraction) -> str:
    return format_q(x)


def melody_part_ids(project: Project) -> set[str]:
    return {p.id for p in project.parts if p.role == "melody"}


def melody_notes(project: Project, version: MusicalVersion) -> list[Note]:
    mids = melody_part_ids(project)
    notes = [
        Note(e, parse_q(e.onset_q), parse_q(e.onset_q) + parse_q(e.duration_q))
        for e in version.events
        if e.part_id in mids and e.kind == "note"
    ]
    notes.sort(key=lambda n: (n.on, n.midi))
    return notes


def melody_rests(project: Project, version: MusicalVersion) -> list[Event]:
    mids = melody_part_ids(project)
    return [e for e in version.events if e.part_id in mids and e.kind == "rest"]


def contexts_of(version: MusicalVersion, kind: str) -> list[ContextRegion]:
    out = [c for c in version.contexts if c.kind == kind]
    out.sort(key=lambda c: parse_q(c.span.start))
    return out


def overlapping(regions: list[ContextRegion], a: Fraction, b: Fraction) -> list[ContextRegion]:
    return [r for r in regions if parse_q(r.span.start) < b and parse_q(r.span.end) > a]


def short_id(context_id: str) -> str:
    return context_id[len("chord-"):] if context_id.startswith("chord-") else context_id


def key_value(region: ContextRegion) -> Optional[dict]:
    v = region.value
    if not v or "tonic" not in v or "mode" not in v:
        return None
    return v


def chord_value(region: ContextRegion) -> Optional[dict]:
    v = region.value
    if not v or "root" not in v or "quality" not in v:
        return None
    return v


def roman_for(chord: ContextRegion, keys: list[ContextRegion]) -> Optional[dict]:
    cv = chord_value(chord)
    if cv is None:
        return None
    ks = overlapping(keys, parse_q(chord.span.start), parse_q(chord.span.end))
    if len(ks) != 1 or key_value(ks[0]) is None:
        return None
    kv = key_value(ks[0])
    return {
        "label": theory.roman_numeral(cv["root"], cv["quality"], kv["tonic"], kv["mode"]),
        "key_id": ks[0].id,
        "key": f"{kv['tonic']} {kv['mode']}",
    }


def position_label(project: Project, x: Fraction) -> str:
    for m in project.passage.measure_map:
        ms, me = parse_q(m.span.start), parse_q(m.span.end)
        if ms <= x < me:
            return f"bar {m.label}, beat {format_q(x - ms + 1)}"
    return f"q{format_q(x)}"


def span_label(project: Project, start: Fraction, end: Fraction) -> str:
    """Human label such as "Bars 1–2" or "Bar 4 beat 3 – Bar 6"."""

    def locate(x: Fraction, is_end: bool) -> str:
        for m in project.passage.measure_map:
            ms, me = parse_q(m.span.start), parse_q(m.span.end)
            if (ms <= x < me) or (is_end and ms < x <= me):
                if (not is_end and x == ms) or (is_end and x == me):
                    return f"{m.label}"
                beat = (x - ms) + 1
                return f"{m.label} beat {format_q(beat)}"
        return f"q{format_q(x)}"

    a, b = locate(start, False), locate(end, True)
    if a == b:
        return f"Bar {a}"
    if " beat " in a or " beat " in b:
        return f"Bar {a} – Bar {b}"
    return f"Bars {a}–{b}"


# --------------------------------------------------------------------------
# observation builder


class _Obs:
    def __init__(self) -> None:
        self.items: list[dict] = []
        self.unavailable: list[dict] = []

    def add(self, oid: str, otype: str, summary: str, value: dict, evidence: list[str],
            contexts: list[ContextRegion] | None = None, method: str = "", origin: str = "computed",
            phrase_ids: list[str] | None = None) -> None:
        ctx = contexts or []
        ctx_payload = [{"id": c.id, "value": c.value} for c in ctx]
        self.items.append({
            "id": oid,
            "type": otype,
            "summary": summary,
            "value": value,
            "evidence_event_ids": evidence,
            "context_ids": [c.id for c in ctx],
            "phrase_ids": phrase_ids or [],
            "method": method,
            "method_version": METHOD_VERSION,
            "origin": origin,
            "fingerprint": _fp({"type": otype, "value": value, "evidence": evidence,
                                "contexts": ctx_payload, "method": method, "mv": METHOD_VERSION}),
        })


def _segment(notes: list[Note], a: Fraction, b: Fraction) -> list[Note]:
    return [n for n in notes if a <= n.on < b]


def _directions(seg: list[Note]) -> list[str]:
    out = []
    for x, y in zip(seg, seg[1:]):
        out.append("up" if y.midi > x.midi else "down" if y.midi < x.midi else "same")
    return out


def compare_segments(sa: list[Note], sb: list[Note]) -> dict:
    pa, pb = [n.midi for n in sa], [n.midi for n in sb]
    da, db = [_q(n.dur) for n in sa], [_q(n.dur) for n in sb]
    ia = [y - x for x, y in zip(pa, pa[1:])]
    ib = [y - x for x, y in zip(pb, pb[1:])]
    same_len = len(pa) == len(pb)
    durations_equal = da == db
    intervals_equal = ia == ib
    contour_equal = _directions(sa) == _directions(sb)
    prefix = 0
    for (x, dx), (y, dy) in zip(zip(pa, da), zip(pb, db)):
        if x == y and dx == dy:
            prefix += 1
        else:
            break
    offset = pb[0] - pa[0] if (pa and pb) else None

    differences = []
    for i in range(max(len(sa), len(sb))):
        if i >= len(sa):
            differences.append(f"added {sb[i].name} ({_q(sb[i].dur)} q)")
        elif i >= len(sb):
            differences.append(f"dropped {sa[i].name} ({_q(sa[i].dur)} q)")
        elif sa[i].midi != sb[i].midi or da[i] != db[i]:
            parts = []
            if sa[i].midi != sb[i].midi:
                parts.append(f"{sa[i].name}→{sb[i].name}")
            else:
                parts.append(f"same pitch {sa[i].name}")
            if da[i] != db[i]:
                parts.append(f"duration {da[i]}→{db[i]} q")
            differences.append(f"note {i + 1}: " + ", ".join(parts))

    if same_len and pa == pb and durations_equal:
        cls = "exact_repeat"
    elif same_len and durations_equal and intervals_equal and offset:
        cls = "transposition"
    elif prefix >= 2 and not (same_len and pa == pb and durations_equal):
        cls = "changed_ending"
    elif same_len and durations_equal and contour_equal:
        cls = "contour_and_rhythm_match"
    elif same_len and durations_equal:
        cls = "rhythm_match"
    elif same_len and contour_equal:
        cls = "contour_match"
    else:
        cls = "different"
    return {
        "classification": cls,
        "transposition_semitones": offset if cls == "transposition" else None,
        "shared_exact_prefix": prefix,
        "durations_equal": durations_equal,
        "intervals_equal": intervals_equal,
        "contour_equal": contour_equal,
        "intervals_a": ia, "intervals_b": ib,
        "durations_a": da, "durations_b": db,
        "pitches_a": [n.name for n in sa], "pitches_b": [n.name for n in sb],
        "differences": differences,
    }


CMP_TEXT = {
    "exact_repeat": "exact repeat (pitches and durations match)",
    "transposition": "transposition",
    "changed_ending": "same beginning, changed ending",
    "contour_and_rhythm_match": "same contour and rhythm, different interval sizes",
    "rhythm_match": "same rhythm, different pitches/contour",
    "contour_match": "same contour, different rhythm",
    "different": "no exact, transposed, contour, or rhythm match",
}


def _cmp_summary(la: str, lb: str, c: dict) -> str:
    text = _cmp_summary_raw(la, lb, c)
    return text[0].upper() + text[1:]


def _v(label: str, singular: str, plural: str) -> str:
    """Verb agreement for labels such as "Bars 3–4" (plural) vs "bar 3"."""
    return plural if label.lower().startswith("bars ") else singular


def _cmp_summary_raw(la: str, lb: str, c: dict) -> str:
    cls = c["classification"]
    if cls == "transposition":
        s = c["transposition_semitones"]
        return f"{lb} = {la} transposed {'up' if s > 0 else 'down'} {abs(s)} semitones (durations unchanged)."
    if cls == "exact_repeat":
        return f"{lb} {_v(lb, 'repeats', 'repeat')} {la} exactly (pitch and duration)."
    if cls == "changed_ending":
        return (f"{lb} {_v(lb, 'matches', 'match')} {la} for the first {c['shared_exact_prefix']} notes, then {_v(lb, 'changes', 'change')}: "
                + "; ".join(c["differences"]) + ".")
    return f"{la} vs {lb}: {CMP_TEXT[cls]}."


# --------------------------------------------------------------------------
# main analysis


def analyze_version(project: Project, version: MusicalVersion) -> dict:
    o = _Obs()
    notes = melody_notes(project, version)
    rests = melody_rests(project, version)
    keys = contexts_of(version, "key")
    chords = contexts_of(version, "chord")
    tempo = project.passage.tempo_qpm
    length = parse_q(project.passage.length_q)
    by_id = {n.id: n for n in notes}

    # 1. Passage summary -------------------------------------------------
    if notes:
        lo = min(notes, key=lambda n: n.midi)
        hi = max(notes, key=lambda n: n.midi)
        o.add("obs-passage-summary", "passage_summary",
              f"{len(notes)} melody notes over {_q(length)} quarter notes "
              f"({float(length * 60 / Fraction(tempo)):g} s at {tempo:g} BPM); range {lo.name}–{hi.name} "
              f"= {hi.midi - lo.midi} semitones.",
              {"melody_note_count": len(notes), "melody_rest_count": len(rests), "length_q": _q(length),
               "duration_seconds": float(length * 60 / Fraction(tempo)), "tempo_qpm": tempo,
               "lowest": lo.name, "highest": hi.name, "range_semitones": hi.midi - lo.midi},
              [n.id for n in notes], method="direct_count")

    # 2. Melodic intervals -----------------------------------------------
    for a, b in zip(notes, notes[1:]):
        iv = theory.spelled_interval(a.spelled, b.spelled)
        across_rest = b.on > a.off
        o.add(f"obs-int-{a.id}-{b.id}", "melodic_interval",
              f"{a.name}→{b.name}: {iv['semitones']:+d} semitones"
              + (f" ({iv['name']})" if iv["name"] else "") + (" across a rest" if across_rest else "") + ".",
              {**iv, "from": a.name, "to": b.name, "across_rest": across_rest,
               "spelling": "supplied" if a.spelling_origin == b.spelling_origin == "supplied" else "inferred"},
              [a.id, b.id], method="spelled_interval")

    # 3. Scale degrees (requires declared key) ---------------------------
    degree_of: dict[str, dict] = {}
    for n in notes:
        ks = overlapping(keys, n.on, n.off)
        if len(ks) != 1 or key_value(ks[0]) is None:
            continue
        kv = key_value(ks[0])
        sd = theory.scale_degree(n.spelled[0], n.spelled[1], kv["tonic"], kv["mode"])
        degree_of[n.id] = sd
        o.add(f"obs-degree-{n.id}", "scale_degree",
              f"{n.name} is scale degree {sd['label']} in the declared key of {kv['tonic']} {kv['mode']}.",
              {**sd, "note": n.name, "key": f"{kv['tonic']} {kv['mode']}", "spelling": n.spelling_origin},
              [n.id], [ks[0]], method="spelled_degree_in_declared_key")
    if not keys or any(key_value(k) is None for k in keys):
        o.unavailable.append({"analysis": "scale_degree",
                              "reason": "Key context is unknown, so scale degrees and Roman-numeral labels are not computed."})

    # 4. Chord-relative positions, each overlapping chord region --------
    chordpos: dict[str, list[dict]] = {}
    for n in notes:
        for c in overlapping(chords, n.on, n.off):
            cv = chord_value(c)
            if cv is None:
                continue
            pos = theory.chord_position(n.midi, cv["root"], cv["quality"])
            ov_a, ov_b = max(n.on, parse_q(c.span.start)), min(n.off, parse_q(c.span.end))
            entry = {**pos, "note": n.name, "chord_symbol": cv["symbol"], "chord_id": c.id,
                     "chord_pitch_classes": theory.chord_pitch_classes(cv["root"], cv["quality"]),
                     "overlap": _span(ov_a, ov_b)}
            chordpos.setdefault(n.id, []).append(entry)
            member = "inside" if pos["in_chord_pitch_set"] else "outside"
            o.add(f"obs-chordpos-{n.id}@{c.id}", "chord_position",
                  f"{n.name} over {cv['symbol']}: "
                  + ("the root" if pos["semitones_above_root_mod12"] == 0 else f"{pos['position_name']} above the root")
                  + "; "
                  f"{member} the supplied {cv['symbol']} pitch set.",
                  entry, [n.id] + list(c.realized_event_ids), [c], method="pitch_class_vs_supplied_chord")
    if any(chord_value(c) is None for c in chords) or not chords:
        o.unavailable.append({"analysis": "chord_position",
                              "reason": "Some or all chord context is unknown; chord-relative analysis is limited to known regions."})

    # 5. Roman-numeral labels and adjacent harmony motion ---------------
    romans: dict[str, dict] = {}
    for c in chords:
        r = roman_for(c, keys)
        if r is None:
            continue
        romans[c.id] = r
        kctx = [k for k in keys if k.id == r["key_id"]]
        o.add(f"obs-roman-{c.id}", "roman_numeral",
              f"{c.value['symbol']} is labelled {r['label']} relative to the declared key of {r['key']}.",
              {"symbol": c.value["symbol"], "roman": r["label"], "key": r["key"]},
              list(c.realized_event_ids), [c] + kctx, method="root_degree_and_quality_label")
    for c1, c2 in zip(chords, chords[1:]):
        r1, r2 = romans.get(c1.id), romans.get(c2.id)
        if not (r1 and r2):
            continue
        root_motion = (theory.parse_spelled(c2.value["root"]).pc - theory.parse_spelled(c1.value["root"]).pc) % 12
        if c1.value["symbol"] == c2.value["symbol"]:
            motion = "same_harmony_continues"
            text = f"{c1.value['symbol']} continues into the next region (no change of harmony)."
        elif r1["label"] in ("V", "V7") and r2["label"] in ("I", "i"):
            motion = "dominant_label_to_tonic_label"
            text = f"{r1['label']}→{r2['label']}: dominant-labelled chord followed by tonic-labelled chord."
        elif r2["label"] in ("V", "V7"):
            motion = "moves_to_dominant_label"
            text = f"{r1['label']}→{r2['label']}: motion to a dominant-labelled chord."
        else:
            motion = "other"
            text = f"{r1['label']}→{r2['label']}."
        o.add(f"obs-harmony-motion-{short_id(c1.id)}-{short_id(c2.id)}", "harmony_motion",
              text + " (Label pattern only; not a cadence claim.)",
              {"from": r1["label"], "to": r2["label"], "from_symbol": c1.value["symbol"],
               "to_symbol": c2.value["symbol"], "root_motion_semitones_up_mod12": root_motion,
               "classification": motion},
              list(c1.realized_event_ids) + list(c2.realized_event_ids), [c1, c2],
              method="adjacent_roman_label_pattern")

    # 6. Bars: chord outlines and pairwise comparisons -------------------
    bars = [(m.label, parse_q(m.span.start), parse_q(m.span.end)) for m in project.passage.measure_map]
    bar_segs = {label: _segment(notes, a, b) for label, a, b in bars}
    for label, a, b in bars:
        seg = bar_segs[label]
        cs = overlapping(chords, a, b)
        if not seg or len(cs) != 1 or chord_value(cs[0]) is None:
            continue
        cv = chord_value(cs[0])
        members = [theory.chord_position(n.midi, cv["root"], cv["quality"])["in_chord_pitch_set"] for n in seg]
        dirs = _directions(seg)
        direction = ("ascending" if dirs and all(d == "up" for d in dirs)
                     else "descending" if dirs and all(d == "down" for d in dirs) else "mixed")
        all_members = all(members)
        if len(seg) < 3:
            direction = "single_note" if len(seg) == 1 else direction
        text = (f"Bar {label}: the single melody note {seg[0].name} belongs to the supplied {cv['symbol']} chord."
                if all_members and len(seg) == 1 else
                f"Bar {label}: every melody note ({', '.join(n.name for n in seg)}) belongs to the supplied "
                f"{cv['symbol']} chord, moving {direction}" + (" — an outline of the chord." if len(seg) >= 3 else ".")
                if all_members else
                f"Bar {label}: {sum(members)} of {len(seg)} melody notes belong to the supplied {cv['symbol']} chord.")
        o.add(f"obs-chord-outline-bar{label}", "chord_outline", text,
              {"bar": label, "all_chord_members": all_members, "direction": direction,
               "notes": [n.name for n in seg], "chord_symbol": cv["symbol"]},
              [n.id for n in seg], [cs[0]], method="bar_notes_vs_supplied_chord")

    for i, (la, _, _) in enumerate(bars):
        for lb, _, _ in bars[i + 1:]:
            sa, sb = bar_segs[la], bar_segs[lb]
            if not sa or not sb:
                continue
            c = compare_segments(sa, sb)
            o.add(f"obs-cmp-bar{la}-bar{lb}", "segment_comparison",
                  _cmp_summary(f"bar {la}", f"bar {lb}", c),
                  {**c, "a": f"bar {la}", "b": f"bar {lb}", "unit": "bar"},
                  [n.id for n in sa] + [n.id for n in sb],
                  method="exact_pitch_offset_and_duration_match")

    # Rhythm groups
    groups: dict[tuple, list[str]] = {}
    for label, _, _ in bars:
        groups.setdefault(tuple(_q(n.dur) for n in bar_segs[label]), []).append(label)
    o.add("obs-rhythm-groups", "rhythm_groups",
          "Bars grouped by duration pattern: " + "; ".join(
              f"[{', '.join(k)}] in bars {', '.join(v)}" for k, v in groups.items()) + ".",
          {"groups": [{"durations_q": list(k), "bars": v} for k, v in groups.items()]},
          [n.id for n in notes], method="duration_sequence_equality")

    # 7. Register -------------------------------------------------------
    if notes:
        top = max(n.midi for n in notes)
        tops = [n for n in notes if n.midi == top]
        bottom = min(n.midi for n in notes)
        bots = [n for n in notes if n.midi == bottom]
        o.add("obs-register-peak", "register_extreme",
              f"Highest melody pitch: {tops[0].name}, reached "
              f"{'once' if len(tops) == 1 else f'{len(tops)} times'} (first at {position_label(project, tops[0].on)}).",
              {"extreme": "highest", "note": tops[0].name, "midi": top, "occurrences": len(tops),
               "first_onset_q": _q(tops[0].on)}, [n.id for n in tops], method="max_pitch")
        o.add("obs-register-low", "register_extreme",
              f"Lowest melody pitch: {bots[0].name} (at {position_label(project, bots[0].on)}).",
              {"extreme": "lowest", "note": bots[0].name, "midi": bottom, "occurrences": len(bots),
               "first_onset_q": _q(bots[0].on)}, [n.id for n in bots], method="min_pitch")

    # 8. Non-chord-tone candidates (heuristic) ---------------------------
    for idx, n in enumerate(notes):
        cs = overlapping(chords, n.on, n.on + Fraction(1, 10**9))
        if len(cs) != 1 or chord_value(cs[0]) is None:
            continue
        cv = chord_value(cs[0])
        pos = theory.chord_position(n.midi, cv["root"], cv["quality"])
        if pos["in_chord_pitch_set"]:
            continue
        prev = notes[idx - 1] if idx > 0 else None
        nxt = notes[idx + 1] if idx + 1 < len(notes) else None
        into = n.midi - prev.midi if prev else None
        out = nxt.midi - n.midi if nxt else None
        step = lambda x: x is not None and 1 <= abs(x) <= 2  # noqa: E731
        if step(into) and step(out) and (into > 0) == (out > 0):
            cand, why = "passing_tone_candidate", "approached and left by step in the same direction"
        elif step(into) and step(out) and prev.midi == nxt.midi:
            cand, why = "neighbor_tone_candidate", "approached by step and left by step back to the same pitch"
        elif into is not None and abs(into) > 2 and step(out) and (into > 0) != (out > 0):
            cand, why = "appoggiatura_like_candidate", "approached by leap and left by step in the opposite direction"
        elif nxt is None:
            cand, why = "unresolved_at_passage_end", "outside the chord and nothing follows within the passage"
        else:
            cand, why = "other_non_chord_tone", "outside the chord; approach/departure match no simple rule"
        o.add(f"obs-nct-{n.id}", "non_chord_tone_candidate",
              f"{n.name} over {cv['symbol']} ({pos['position_name']}) is outside the supplied chord pitch set; "
              f"{why}: {cand.replace('_', ' ')}. (Analytical candidate, not a fact.)",
              {"note": n.name, "chord_symbol": cv["symbol"], "candidate": cand,
               "interval_in": into, "interval_out": out, "position_name": pos["position_name"]},
              [x.id for x in (prev, n, nxt) if x], [cs[0]],
              method="step_approach_departure_rules", origin="heuristic_proposal")

    # 9. Leading-tone continuation ---------------------------------------
    # The leading tone is degree 7 a semitone below the tonic: unaltered 7 in
    # major, #7 (relative to natural minor) in minor. A subtonic b7/7-in-minor
    # is not treated as a leading tone.
    for idx, n in enumerate(notes):
        sd = degree_of.get(n.id)
        ks = overlapping(keys, n.on, n.off)
        if not sd or sd["degree"] != 7 or len(ks) != 1 or key_value(ks[0]) is None:
            continue
        tonic_pc = theory.parse_spelled(key_value(ks[0])["tonic"]).pc
        if (n.midi - tonic_pc) % 12 != 11:
            continue
        lt = f"degree {sd['label']}, leading tone"
        nxt = notes[idx + 1] if idx + 1 < len(notes) else None
        if nxt is None:
            val = {"note": n.name, "degree": sd["label"], "next": None, "resolves_up_by_semitone_to_degree_1": False}
            text = f"{n.name} ({lt}) is the last note; it does not move on to the tonic."
        else:
            nsd = degree_of.get(nxt.id, {})
            res = (nxt.midi - n.midi == 1) and nsd.get("degree") == 1
            val = {"note": n.name, "degree": sd["label"], "next": nxt.name, "interval_semitones": nxt.midi - n.midi,
                   "next_degree": nsd.get("label"), "resolves_up_by_semitone_to_degree_1": res}
            text = (f"{n.name} ({lt}) moves {nxt.midi - n.midi:+d} semitones to {nxt.name} "
                    f"(degree {nsd.get('label', '?')}): "
                    + ("a direct leading-tone resolution." if res else "not a direct leading-tone-to-tonic resolution."))
        o.add(f"obs-degree7-continuation-{n.id}", "degree7_continuation", text, val,
              [n.id] + ([nxt.id] if nxt else []), ks, method="next_note_degree")

    # 10. Phrase-level observations -------------------------------------
    phrases = sorted(version.phrases, key=lambda p: parse_q(p.span.start))
    phrase_segs = {p.id: _segment(notes, parse_q(p.span.start), parse_q(p.span.end)) for p in phrases}
    prev_peak = None
    for p in phrases:
        seg = phrase_segs[p.id]
        if not seg:
            continue
        lo = min(seg, key=lambda n: n.midi)
        hi = max(seg, key=lambda n: n.midi)
        new_peak = prev_peak is None or hi.midi > prev_peak
        o.add(f"obs-phrase-register-{p.id}", "phrase_register",
              f"{p.label}: range {lo.name}–{hi.name} ({hi.midi - lo.midi} semitones)"
              + ("; highest pitch so far." if (new_peak and prev_peak is not None) else "."),
              {"phrase_span": p.span.model_dump(), "lowest": lo.name, "highest": hi.name,
               "range_semitones": hi.midi - lo.midi,
               "exceeds_all_earlier_peaks": bool(new_peak and prev_peak is not None)},
              [n.id for n in seg], method="phrase_min_max", phrase_ids=[p.id])
        prev_peak = hi.midi if prev_peak is None else max(prev_peak, hi.midi)

        last = seg[-1]
        cs = overlapping(chords, last.on, last.off)
        final_chord = cs[-1] if cs else None
        cv = chord_value(final_chord) if final_chord else None
        pos = theory.chord_position(last.midi, cv["root"], cv["quality"]) if cv else None
        rom = romans.get(final_chord.id) if final_chord else None
        prior_chords = [c for c in chords if final_chord and parse_q(c.span.end) <= parse_q(final_chord.span.start)]
        prior_rom = romans.get(prior_chords[-1].id) if prior_chords else None
        sd = degree_of.get(last.id)
        val = {
            "phrase_span": p.span.model_dump(), "last_note": last.name, "last_note_id": last.id,
            "duration_q": _q(last.dur), "longest_in_phrase": last.dur == max(n.dur for n in seg),
            "scale_degree": sd["label"] if sd else None,
            "final_chord": cv["symbol"] if cv else None,
            "final_chord_roman": rom["label"] if rom else None,
            "preceding_chord_roman": prior_rom["label"] if prior_rom else None,
            "position_in_final_chord": pos["position_name"] if pos else None,
            "in_final_chord_pitch_set": pos["in_chord_pitch_set"] if pos else None,
        }
        bits = [f"{p.label} {'end' if p.label.startswith('Bars') else 'ends'} on {last.name} held {_q(last.dur)} q"]
        if sd:
            bits.append(f"scale degree {sd['label']}")
        if cv:
            bits.append(f"{pos['position_name']} of {cv['symbol']}" + (f" ({rom['label']})" if rom else "")
                        + ("" if pos["in_chord_pitch_set"] else ", outside the chord pitch set"))
        else:
            bits.append("final harmony unknown")
        ctx = ([final_chord] if final_chord else []) + overlapping(keys, last.on, last.off)
        o.add(f"obs-phrase-ending-{p.id}", "phrase_ending", "; ".join(bits) + ".", val,
              [last.id] + (list(final_chord.realized_event_ids) if final_chord else []), ctx,
              method="last_note_vs_context", phrase_ids=[p.id])

    for i, pa in enumerate(phrases):
        for pb in phrases[i + 1:]:
            sa, sb = phrase_segs[pa.id], phrase_segs[pb.id]
            if not sa or not sb:
                continue
            c = compare_segments(sa, sb)
            o.add(f"obs-cmp-{pa.id}-{pb.id}", "segment_comparison",
                  _cmp_summary(pa.label, pb.label, c),
                  {**c, "a": pa.label, "b": pb.label, "unit": "phrase",
                   "a_span": pa.span.model_dump(), "b_span": pb.span.model_dump()},
                  [n.id for n in sa] + [n.id for n in sb],
                  method="exact_pitch_offset_and_duration_match", phrase_ids=[pa.id, pb.id])

    observations = o.items
    by_obs = {x["id"]: x for x in observations}
    proposals = propose_phrase_readings(project, version, phrases, phrase_segs, by_obs, bars)
    return {
        "version_id": version.id,
        "observations": observations,
        "unavailable": o.unavailable,
        "note_table": _note_table(project, notes, degree_of, chordpos),
        "chords": [_chord_row(c, romans) for c in chords],
        "phrase_notes": {pid: [n.id for n in seg] for pid, seg in phrase_segs.items()},
        "proposals": proposals,
        "structural_account": structural_account(project, phrases, proposals, by_obs),
        "interpretation_status": interpretation_status(version, by_obs),
        "validation": validate_version(project, version, by_obs),
    }


def _note_table(project: Project, notes: list[Note], degree_of: dict, chordpos: dict) -> list[dict]:
    rows = []
    for n in notes:
        sd = degree_of.get(n.id)
        rows.append({
            "event_id": n.id, "name": n.name, "midi": n.midi,
            "onset_q": _q(n.on), "duration_q": _q(n.dur),
            "bar": n.ev.source_locator.measure_label if n.ev.source_locator else None,
            "degree": sd["label"] if sd else None,
            "solfege": sd["solfege_movable_do"] if sd else None,
            "chords": [{"chord_id": c["chord_id"], "symbol": c["chord_symbol"], "position": c["position_name"],
                        "in_chord": c["in_chord_pitch_set"], "overlap": c["overlap"]}
                       for c in chordpos.get(n.id, [])],
        })
    return rows


def _chord_row(c: ContextRegion, romans: dict) -> dict:
    cv = chord_value(c)
    return {"id": c.id, "span": c.span.model_dump(), "symbol": cv["symbol"] if cv else None,
            "roman": romans.get(c.id, {}).get("label"), "origin": c.origin,
            "realized_event_ids": list(c.realized_event_ids)}


# --------------------------------------------------------------------------
# rule-based proposals (heuristic layer, never stored as truth)


ENDING_RULE_VERSION = "1"

REL_ORDER = {"repeats": 0, "returns_to": 1, "transforms": 2, "develops": 3, "answers": 4}


def propose_phrase_readings(project: Project, version: MusicalVersion, phrases: list[Phrase],
                            phrase_segs: dict, by_obs: dict, bars: list) -> list[dict]:
    """Rule-based phrase proposals: ending support + relations to earlier phrases."""
    out = []

    def bars_in(p: Phrase) -> list[tuple]:
        a, b = parse_q(p.span.start), parse_q(p.span.end)
        return [(label, s, e) for label, s, e in bars if s >= a and e <= b]

    def phrase_of_bar(label: str) -> Optional[Phrase]:
        for p in phrases:
            if any(lb == label for lb, _, _ in bars_in(p)):
                return p
        return None

    for i, p in enumerate(phrases):
        end = by_obs.get(f"obs-phrase-ending-{p.id}")
        trace = []
        ending = "unknown"
        if end:
            v = end["value"]
            tonic_end = v["final_chord_roman"] in ("I", "i")
            dominant_end = v["final_chord_roman"] in ("V", "V7")
            member = v["in_final_chord_pitch_set"] is True
            stable_degree = v["scale_degree"] in ("1", "3", "5")
            held = parse_q(v["duration_q"]) >= 2
            after_dom = v["preceding_chord_roman"] in ("V", "V7")
            trace = [
                {"condition": "final chord labelled tonic (I/i)", "value": v["final_chord_roman"], "passed": tonic_end},
                {"condition": "preceding chord labelled dominant (V/V7)", "value": v["preceding_chord_roman"], "passed": after_dom},
                {"condition": "last note inside final chord pitch set", "value": v["position_in_final_chord"], "passed": member},
                {"condition": "last note is scale degree 1, 3, or 5", "value": v["scale_degree"], "passed": stable_degree},
                {"condition": "last note held ≥ 2 quarter notes", "value": v["duration_q"], "passed": held},
            ]
            if v["final_chord_roman"] is None or v["scale_degree"] is None:
                ending = "unknown"
            elif tonic_end and member and stable_degree and held and after_dom:
                ending = "arrival_supported"
            elif tonic_end and member and stable_degree:
                ending = "partial_arrival"
            elif dominant_end or v["scale_degree"] in ("7", "#7", "2", "4") or not member:
                ending = "open_ending"
            else:
                ending = "continuing"

        relations: list[dict] = []
        # Phrase-level comparisons against each earlier phrase.
        for q_ in phrases[:i]:
            pc = by_obs.get(f"obs-cmp-{q_.id}-{p.id}")
            if not pc:
                continue
            cls = pc["value"]["classification"]
            rel = None
            if cls == "exact_repeat":
                rel = ("repeats", "the whole phrase, exactly")
            elif cls == "changed_ending":
                rel = ("answers", f"same first {pc['value']['shared_exact_prefix']} notes, then "
                       + "; ".join(pc["value"]["differences"]))
            elif cls == "transposition":
                rel = ("transforms", f"whole phrase transposed {pc['value']['transposition_semitones']:+d} semitones")
            elif cls == "contour_and_rhythm_match":
                rel = ("develops", "same contour and rhythm, different interval sizes")
            if rel:
                relations.append({"type": rel[0], "target_phrase_id": q_.id, "feature": rel[1],
                                  "observation_ids": [pc["id"]]})

        # Bar-level links: each bar of this phrase vs the earliest earlier bar
        # it repeats exactly or transposes.
        start = parse_q(p.span.start)
        earlier_bars = [b for b in bars if b[2] <= start]
        bar_links: dict[str, list[dict]] = {}
        for label, _, _ in bars_in(p):
            for e_label, _, _ in earlier_bars:
                bc = by_obs.get(f"obs-cmp-bar{e_label}-bar{label}")
                if not bc or bc["value"]["classification"] not in ("exact_repeat", "transposition"):
                    continue
                tgt = phrase_of_bar(e_label)
                if tgt is None:
                    break
                bar_links.setdefault(tgt.id, []).append({"bar": label, "earlier_bar": e_label,
                                                         "cls": bc["value"]["classification"],
                                                         "semis": bc["value"]["transposition_semitones"],
                                                         "obs": bc["id"]})
                break
        for tgt_id, links in bar_links.items():
            if any(r["target_phrase_id"] == tgt_id and r["type"] in ("repeats", "transforms") for r in relations):
                continue
            feats = [f"bar {x['bar']} = bar {x['earlier_bar']} exactly" if x["cls"] == "exact_repeat"
                     else f"bar {x['bar']} = bar {x['earlier_bar']} transposed {x['semis']:+d} semitones"
                     for x in links]
            n_exact = sum(x["cls"] == "exact_repeat" for x in links)
            rtype = "returns_to" if n_exact * 2 >= len(links) else "transforms"
            relations.append({"type": rtype, "target_phrase_id": tgt_id, "feature": "; ".join(feats),
                              "observation_ids": [x["obs"] for x in links]})
        relations.sort(key=lambda r: (REL_ORDER[r["type"]], r["target_phrase_id"]))

        reg = by_obs.get(f"obs-phrase-register-{p.id}")
        register_note = None
        if reg and reg["value"]["exceeds_all_earlier_peaks"]:
            register_note = {"text": f"reaching the highest pitch so far ({reg['value']['highest']})",
                             "observation_id": reg["id"]}
        out.append({
            "phrase_id": p.id, "phrase_label": p.label, "ending_proposal": ending,
            "ending_rule_trace": trace, "relations": relations, "register_note": register_note,
            "origin": "heuristic_proposal", "method": "phrase_ending_rules+comparison_relations",
            "method_version": ENDING_RULE_VERSION,
        })
    return out


ENDING_TEXT = {
    "arrival_supported": "the ending rules support an arrival",
    "partial_arrival": "it lands on a stable tonic sound, though not every arrival condition holds",
    "open_ending": "the ending rules read it as open",
    "continuing": "the ending rules read it as continuing",
    "unknown": "the ending cannot be assessed without key and chord context",
}

REL_VERB = {
    "repeats": "repeat {t} ({f})",
    "returns_to": "return to {t} ({f})",
    "transforms": "transform {t} ({f})",
    "develops": "develop {t} ({f})",
    "answers": "answer {t} with a changed ending ({f})",
}


def _join(items: list[str]) -> str:
    if len(items) <= 1:
        return "".join(items)
    return ", ".join(items[:-1]) + " and " + items[-1]


def structural_account(project: Project, phrases: list[Phrase], proposals: list[dict], by_obs: dict) -> dict:
    """Template-built connected account from computed observations.

    Deterministic text assembly — not a language model and not a claim of
    meaning. Each sentence lists the observation IDs it uses.
    """
    clauses = []
    label = {p.id: p.label for p in phrases}
    for i, (p, prop) in enumerate(zip(phrases, proposals)):
        used: list[str] = []
        head = ""
        phrase_notes = set(by_obs.get(f"obs-phrase-register-{p.id}", {}).get("evidence_event_ids", []))
        if i == 0:
            outline = next((ob for ob in by_obs.values() if ob["type"] == "chord_outline"
                            and ob["value"]["all_chord_members"] and len(ob["value"]["notes"]) >= 3
                            and set(ob["evidence_event_ids"]) <= phrase_notes), None)
            if outline:
                used.append(outline["id"])
                head = (f"{p.label} open with an {outline['value']['direction']} outline of "
                        f"{outline['value']['chord_symbol']} ({'–'.join(outline['value']['notes'])})")
            else:
                head = f"{p.label} open the passage"
        else:
            bits, seen_targets = [], set()
            for r in prop["relations"]:
                used.extend(r["observation_ids"])
                t = "it" if r["target_phrase_id"] in seen_targets else label.get(r["target_phrase_id"], r["target_phrase_id"])
                seen_targets.add(r["target_phrase_id"])
                bits.append(REL_VERB[r["type"]].format(t=t, f=r["feature"]))
            lead = "Then " if i < len(phrases) - 1 else "Finally, "
            if bits:
                head = f"{lead}{p.label} " + _join(bits)
            else:
                head = (f"{lead}{p.label} bring material with no exact, transposed, or contour match "
                        "to an earlier phrase")
        if prop.get("register_note"):
            used.append(prop["register_note"]["observation_id"])
            head += ", " + prop["register_note"]["text"]
        end = by_obs.get(f"obs-phrase-ending-{p.id}")
        tail = ""
        if end:
            used.append(end["id"])
            v = end["value"]
            hm = next((ob for ob in by_obs.values() if ob["type"] == "harmony_motion" and v["final_chord"]
                       and ob["value"]["to_symbol"] == v["final_chord"]
                       and set(ob["evidence_event_ids"]) & set(end["evidence_event_ids"])), None)
            desc = f"{v['last_note']} for {v['duration_q']} q"
            if v["scale_degree"] or v["position_in_final_chord"]:
                info = []
                if v["scale_degree"]:
                    info.append(f"degree {v['scale_degree']}")
                if v["position_in_final_chord"]:
                    info.append(f"{v['position_in_final_chord']} of {v['final_chord']}"
                                + ("" if v["in_final_chord_pitch_set"] else ", outside the chord"))
                desc += f" ({', '.join(info)})"
            harm = ""
            if hm:
                used.append(hm["id"])
                harm = (f" while the harmony stays on {hm['value']['to']}"
                        if hm["value"]["classification"] == "same_harmony_continues"
                        else f" as the harmony moves {hm['value']['from']}→{hm['value']['to']}")
            tail = f"; the phrase ends on {desc}{harm}, so {ENDING_TEXT[prop['ending_proposal']]}"
        text = head + tail + "."
        text = text[0].upper() + text[1:]
        clauses.append({"id": f"s{i + 1}", "phrase_id": p.id, "text": text,
                        "observation_ids": list(dict.fromkeys(used))})
    return {"origin": "computed", "method": "template_from_observations", "method_version": "1",
            "note": "Assembled by fixed templates from computed observations and rule proposals; not a language model.",
            "clauses": clauses}


# --------------------------------------------------------------------------
# dependency tracking


def snapshot_for(observation_ids: list[str], by_obs: dict) -> dict[str, str]:
    return {oid: by_obs[oid]["fingerprint"] for oid in observation_ids if oid in by_obs}


def interpretation_status(version: MusicalVersion, by_obs: dict) -> dict:
    status = {}
    for it in version.interpretations:
        changed, missing = [], []
        for oid in it.observation_ids:
            cur = by_obs.get(oid)
            if cur is None:
                missing.append(oid)
            elif it.evidence_snapshot.get(oid) is None:
                missing.append(oid)
            elif it.evidence_snapshot[oid] != cur["fingerprint"]:
                changed.append(oid)
        st = "current" if not changed and not missing else "needs_review"
        status[it.id] = {"status": st, "changed_observation_ids": changed, "missing_observation_ids": missing,
                         "review_status": it.review_status, "snapshot_revision": it.snapshot_revision}
    return status


# --------------------------------------------------------------------------
# reference validation


def validate_version(project: Project, version: MusicalVersion, by_obs: dict) -> dict:
    errors, warnings = [], []
    length = parse_q(project.passage.length_q)
    ev_ids = [e.id for e in version.events]
    if len(set(ev_ids)) != len(ev_ids):
        errors.append({"field": "events", "message": "duplicate event IDs"})
    ev_set = set(ev_ids)
    part_ids = {p.id for p in project.parts}
    for e in version.events:
        if e.part_id not in part_ids:
            errors.append({"field": f"events.{e.id}.part_id", "message": f"unknown part {e.part_id}"})
        if parse_q(e.onset_q) < 0 or parse_q(e.onset_q) + parse_q(e.duration_q) > length:
            errors.append({"field": f"events.{e.id}", "message": "event outside passage span"})
    for c in version.contexts:
        for rid in c.realized_event_ids:
            if rid not in ev_set:
                errors.append({"field": f"contexts.{c.id}.realized_event_ids", "message": f"missing event {rid}"})
    phrases = sorted(version.phrases, key=lambda p: parse_q(p.span.start))
    for a, b in zip(phrases, phrases[1:]):
        if parse_q(a.span.end) > parse_q(b.span.start):
            errors.append({"field": f"phrases.{b.id}", "message": f"overlaps {a.id}"})
    for p in phrases:
        if parse_q(p.span.start) < 0 or parse_q(p.span.end) > length:
            errors.append({"field": f"phrases.{p.id}", "message": "phrase outside passage"})
    phrase_ids = {p.id for p in version.phrases}
    interp_ids = {i.id for i in version.interpretations}
    for it in version.interpretations:
        if it.phrase_id not in phrase_ids:
            errors.append({"field": f"interpretations.{it.id}.phrase_id", "message": f"missing phrase {it.phrase_id}"})
        for r in it.relations:
            if r.target_phrase_id not in phrase_ids:
                errors.append({"field": f"interpretations.{it.id}.relations", "message": f"missing phrase {r.target_phrase_id}"})
        for oid in it.observation_ids:
            if oid not in by_obs:
                warnings.append({"field": f"interpretations.{it.id}.observation_ids",
                                 "message": f"observation {oid} no longer produced by analysis (interpretation needs review)"})
    for n in version.narratives:
        seen = set()
        for cl in n.clauses:
            for iid in cl.interpretation_ids:
                if iid not in interp_ids:
                    errors.append({"field": f"narratives.{n.id}.{cl.id}", "message": f"missing interpretation {iid}"})
            for back in cl.refers_back_to:
                if back not in seen:
                    errors.append({"field": f"narratives.{n.id}.{cl.id}.refers_back_to",
                                   "message": f"{back} is not an earlier clause"})
            seen.add(cl.id)
    if version.active_narrative_id and version.active_narrative_id not in {n.id for n in version.narratives}:
        errors.append({"field": "active_narrative_id", "message": "missing narrative"})
    for ob in by_obs.values():
        for eid in ob["evidence_event_ids"]:
            if eid not in ev_set:
                errors.append({"field": f"observations.{ob['id']}", "message": f"missing event {eid}"})
    return {"ok": not errors, "errors": errors, "warnings": warnings}


# --------------------------------------------------------------------------
# A/B comparison


def compare_versions(project: Project, a: MusicalVersion, b: MusicalVersion,
                     ana_a: dict | None = None, ana_b: dict | None = None) -> dict:
    ana_a = ana_a or analyze_version(project, a)
    ana_b = ana_b or analyze_version(project, b)
    oa = {x["id"]: x for x in ana_a["observations"]}
    ob = {x["id"]: x for x in ana_b["observations"]}
    mids = melody_part_ids(project)

    def mel(v: MusicalVersion) -> list:
        return sorted((e.id, e.onset_q, e.duration_q, e.sounding_midi, e.velocity) for e in v.events if e.part_id in mids)

    def acc(v: MusicalVersion) -> dict:
        return {e.id: e for e in v.events if e.part_id not in mids}

    acc_a, acc_b = acc(a), acc(b)
    changed_obs = [{"id": k, "type": oa[k]["type"], "before": oa[k]["summary"], "after": ob[k]["summary"]}
                   for k in oa if k in ob and oa[k]["fingerprint"] != ob[k]["fingerprint"]]
    unchanged = [k for k in oa if k in ob and oa[k]["fingerprint"] == ob[k]["fingerprint"]]
    unchanged_types: dict[str, int] = {}
    for k in unchanged:
        unchanged_types[oa[k]["type"]] = unchanged_types.get(oa[k]["type"], 0) + 1
    ctx_a = {c.id: c for c in a.contexts}
    ctx_b = {c.id: c for c in b.contexts}
    changed_ctx = [{"id": k, "before": ctx_a[k].value, "after": ctx_b[k].value}
                   for k in ctx_a if k in ctx_b and ctx_a[k].value != ctx_b[k].value]

    def ending_row(ana: dict) -> dict:
        props = ana["proposals"]
        last = props[-1] if props else None
        end = next((x for x in ana["observations"]
                    if last and x["id"] == f"obs-phrase-ending-{last['phrase_id']}"), None)
        if not end:
            return {}
        v = end["value"]
        return {
            "final_melody_pitch": v["last_note"],
            "key_relative_degree": v["scale_degree"],
            "relation_to_final_chord": (f"{v['position_in_final_chord']} of {v['final_chord']}; "
                                        + ("inside" if v["in_final_chord_pitch_set"] else "outside")
                                        + " the supplied chord pitch set") if v["final_chord"] else None,
            "harmonic_ending": f"{v['preceding_chord_roman']}→{v['final_chord_roman']} ({v['final_chord']})",
            "rule_based_ending_proposal": last["ending_proposal"],
        }

    return {
        "a": a.id, "b": b.id,
        "variation": b.variation.model_dump() if b.variation else None,
        "melody_identical": mel(a) == mel(b),
        "melody_event_count": len(mel(a)),
        "accompaniment_removed": sorted(set(acc_a) - set(acc_b)),
        "accompaniment_added": sorted(set(acc_b) - set(acc_a)),
        "changed_contexts": changed_ctx,
        "observations_changed": changed_obs,
        "observations_added": [{"id": k, "summary": ob[k]["summary"]} for k in ob if k not in oa],
        "observations_removed": [{"id": k, "summary": oa[k]["summary"]} for k in oa if k not in ob],
        "observations_unchanged_count": len(unchanged),
        "observations_unchanged_by_type": unchanged_types,
        "interpretations_needing_review_in_b": [k for k, s in ana_b["interpretation_status"].items()
                                                if s["status"] == "needs_review"],
        "ending_table": {"a": ending_row(ana_a), "b": ending_row(ana_b)},
    }


def analyze_project(project: Project) -> dict:
    analyses = {v.id: analyze_version(project, v) for v in project.versions}
    base = project.versions[0]
    comparisons = {
        v.id: compare_versions(project, base, v, analyses[base.id], analyses[v.id])
        for v in project.versions[1:]
    }
    return {"analyses": analyses, "comparisons": comparisons}
