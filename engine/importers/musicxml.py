"""MusicXML → canonical project (M2), via music21.

Supported, and shown to the user rather than hidden:
  * explicit melody part selection (never "highest note everywhere")
  * a single voice in the selected part (other voices are reported, not merged)
  * rests, ties (written components kept; sounding duration derived), pickups,
    tuplets (exact rational timing), transposing parts (written vs sounding)
  * key: declared only when <key> carries <mode>; otherwise unknown, with
    music21 key-analysis alternatives recorded as proposals (not applied)
  * chord symbols (<harmony>) → chord regions + fixture-style block-chord
    playback voicings (computed_default_voicing)
  * tempo from a metronome mark; otherwise a labelled playback default
Out of scope (reported as warnings): repeats/endings (written order is used),
grace notes and ornaments (skipped), percussion, microtones.

Safety: input size is bounded; compressed .mxl archives are size-checked
before extraction; the XML parser does not fetch external resources.
"""

from __future__ import annotations

import hashlib
import io
import math
import zipfile
from fractions import Fraction
from pathlib import Path
from typing import Any

from ..models import Project
from ..rational import format_q
from .. import theory, SCHEMA_VERSION

MAX_BYTES = 5 * 1024 * 1024
MAX_UNZIPPED = 25 * 1024 * 1024
DEFAULT_TEMPO = 96

KIND_TO_QUALITY = {
    "major": "major", "minor": "minor", "dominant": "dominant_seventh", "dominant-seventh": "dominant_seventh",
    "major-seventh": "major_seventh", "minor-seventh": "minor_seventh", "diminished": "diminished",
    "half-diminished": "half_diminished_seventh", "augmented": "augmented",
}
QUALITY_SUFFIX = {"major": "", "minor": "m", "dominant_seventh": "7", "major_seventh": "maj7",
                  "minor_seventh": "m7", "diminished": "dim", "half_diminished_seventh": "m7b5", "augmented": "aug"}


class ImportError_(ValueError):
    def __init__(self, field: str, message: str):
        super().__init__(message)
        self.field = field
        self.message = message


def _check_bytes(data: bytes, filename: str) -> None:
    if len(data) > MAX_BYTES:
        raise ImportError_("file", f"file larger than {MAX_BYTES // 1024 // 1024} MB")
    if filename.lower().endswith(".mxl") or data[:2] == b"PK":
        with zipfile.ZipFile(io.BytesIO(data)) as z:
            total = sum(i.file_size for i in z.infolist())
            if total > MAX_UNZIPPED:
                raise ImportError_("file", "compressed MusicXML expands beyond the size limit")
    elif b"<!ENTITY" in data[:4096]:
        raise ImportError_("file", "XML entity declarations are not accepted")


def _parse(data: bytes, filename: str):
    _check_bytes(data, filename)
    from music21 import converter

    fmt = "mxl" if (filename.lower().endswith(".mxl") or data[:2] == b"PK") else "musicxml"
    try:
        if fmt == "mxl":
            return converter.parse(data, format="mxl")
        return converter.parseData(data.decode("utf-8", errors="replace"), format="musicxml")
    except Exception as e:  # music21 raises many types
        raise ImportError_("file", f"could not parse MusicXML: {e}") from None


def _q(x) -> Fraction:
    return Fraction(x).limit_denominator(10080) if not isinstance(x, Fraction) else x


def inspect_musicxml(data: bytes, filename: str) -> dict:
    """List parts so the user can choose the melody part explicitly."""
    score = _parse(data, filename)
    parts = []
    for i, p in enumerate(score.parts):
        notes = p.recurse().notes
        voices = {v.id for v in p.recurse().getElementsByClass("Voice")}
        parts.append({
            "index": i, "id": p.id if isinstance(p.id, str) else f"P{i + 1}",
            "name": p.partName or f"Part {i + 1}",
            "note_count": sum(1 for n in notes if n.isNote),
            "chord_count": sum(1 for n in notes if n.isChord and not n.classes.count("ChordSymbol")),
            "voices": sorted(str(v) for v in voices) or ["1"],
            "measures": len(p.getElementsByClass("Measure")),
            "has_chord_symbols": bool(p.recurse().getElementsByClass("ChordSymbol")),
        })
    md = score.metadata
    return {"title": (md.title if md and md.title else Path(filename).stem), "parts": parts}


def import_musicxml(data: bytes, filename: str, part_index: int, project_id: str, title: str | None = None,
                    composer_attribution: str = "unknown", provenance: str = "", source_kind: str = "lead_sheet",
                    voice: str | None = None, measure_range: tuple[int, int] | None = None,
                    catalog_id: str = "", redistribution: str = "unknown") -> Project:
    score = _parse(data, filename)
    return import_score(score, filename, "sha256:" + hashlib.sha256(data).hexdigest(), part_index, project_id,
                        title=title, composer_attribution=composer_attribution, provenance=provenance,
                        source_kind=source_kind, voice=voice, measure_range=measure_range, catalog_id=catalog_id,
                        redistribution=redistribution, raw=data,
                        source_format="MusicXML (.mxl)" if filename.lower().endswith(".mxl") else "MusicXML")


def import_corpus(corpus_path: str, part_index: int, project_id: str, measure_range: tuple[int, int] | None = None,
                  **kw: Any) -> Project:
    """Import a passage from music21's bundled corpus (comparison material).
    Files stay inside the music21 install; nothing is copied into this repo."""
    from music21 import corpus

    try:
        path = corpus.getWork(corpus_path)
    except Exception:
        raise ImportError_("corpus_path", f"not in the music21 corpus: {corpus_path}") from None
    raw = Path(path).read_bytes()
    score = corpus.parse(corpus_path)
    if not hasattr(score, "parts") or not len(score.parts):
        raise ImportError_("corpus_path", "corpus item has no parts (it may be an opus; choose a single work)")
    return import_score(score, Path(path).name, "sha256:" + hashlib.sha256(raw).hexdigest(), part_index, project_id,
                        measure_range=measure_range, raw=raw if Path(path).suffix in (".xml", ".musicxml") else None,
                        source_format=f"music21 corpus ({Path(path).suffix.lstrip('.')})", **kw)


def import_score(score, filename: str, digest: str, part_index: int, project_id: str, title: str | None = None,
                 composer_attribution: str = "unknown", provenance: str = "", source_kind: str = "lead_sheet",
                 voice: str | None = None, measure_range: tuple[int, int] | None = None, catalog_id: str = "",
                 redistribution: str = "unknown", raw: bytes | None = None, source_format: str = "MusicXML") -> Project:
    from music21 import key as m21key

    if not (0 <= part_index < len(score.parts)):
        raise ImportError_("part_index", f"choose a part between 0 and {len(score.parts) - 1}")
    part = score.parts[part_index]
    warnings: list[str] = []
    all_measures = list(part.getElementsByClass("Measure"))
    measures = all_measures
    if measure_range:
        a, b = measure_range
        measures = [m for m in all_measures if m.number is not None and a <= m.number <= b]
        if not measures:
            raise ImportError_("measure_range", f"no measures numbered {a}–{b} in the selected part")
        warnings.append(f"Selected span: measures {a}–{b} of {len(all_measures)}; offsets start at measure {measures[0].number}.")
    if not measures:
        raise ImportError_("part_index", "selected part has no measures")
    # Offsets are always read relative to the selected part: later music21
    # calls (e.g. part.measures for key analysis) can re-site measure objects.
    moff = lambda m: _q(m.getOffsetBySite(part))  # noqa: E731
    base_off = moff(measures[0])

    # ---- measure map, pickups ------------------------------------------
    measure_map = []
    for m in measures:
        start = moff(m) - base_off
        dur = _q(m.duration.quarterLength)
        measure_map.append({"label": str(m.measureNumberWithSuffix() if hasattr(m, "measureNumberWithSuffix") else m.number),
                            "span": {"start": format_q(start), "end": format_q(start + dur)}})
    first = measures[0]
    if getattr(first, "paddingLeft", 0):
        warnings.append(f"Pickup measure {measure_map[0]['label']} ({format_q(_q(first.duration.quarterLength))} q) kept; offsets start at the pickup.")
    length = moff(measures[-1]) + _q(measures[-1].duration.quarterLength) - base_off
    if any(m.recurse().getElementsByClass("RepeatMark") or m.recurse().getElementsByClass("Repeat") for m in measures):
        warnings.append("Repeat signs found: events are kept in written order (repeats are not expanded).")

    # ---- transposition (written vs sounding) ------------------------------
    instrument = part.getInstrument(returnDefault=False)
    transposition = getattr(instrument, "transposition", None) if instrument else None
    sounding_shift = transposition.semitones if transposition is not None else 0
    if sounding_shift:
        warnings.append(f"Transposing part: sounding pitch = written {sounding_shift:+d} semitones.")

    # ---- melody events ------------------------------------------------------
    events: list[dict] = []
    voices = list(measures[0].getElementsByClass("Voice"))
    chosen_voice = voice or (str(voices[0].id) if voices else None)
    if len({v.id for m in measures for v in m.getElementsByClass("Voice")}) > 1:
        warnings.append(f"Multiple voices in the part; using voice {chosen_voice} only.")
    n_counter: dict[str, int] = {}
    skipped_grace = skipped_chords = 0
    tie_open: dict[int, dict] = {}
    for m, mm in zip(measures, measure_map):
        container = m
        if chosen_voice is not None:
            vs = [v for v in m.getElementsByClass("Voice") if str(v.id) == chosen_voice]
            container = vs[0] if vs else m
        m_start = moff(m) - base_off
        for el in container.notesAndRests:
            if el.duration.isGrace:
                skipped_grace += 1
                continue
            if el.isChord and "ChordSymbol" in el.classes:
                continue
            on = m_start + _q(el.offset)
            dur = _q(el.duration.quarterLength)
            label = mm["label"]
            n_counter[label] = n_counter.get(label, 0) + 1
            eid = f"m{label}n{n_counter[label]}"
            base = {"id": eid, "part_id": "melody", "voice_id": str(chosen_voice or "1"),
                    "onset_q": format_q(on), "duration_q": format_q(dur), "velocity": 0.8,
                    "source_locator": {"measure_label": label, "offset_in_measure_q": format_q(_q(el.offset))},
                    "origin": "source_notated"}
            if el.isRest:
                events.append({**base, "kind": "rest"})
                continue
            if el.isChord:
                skipped_chords += 1
                el = sorted(el.notes, key=lambda n: n.pitch.midi)[-1]
            p = el.pitch
            alter = int(p.accidental.alter) if p.accidental is not None else 0
            ev = {**base, "kind": "note", "sounding_midi": int(p.midi) + sounding_shift,
                  "written_pitch": {"step": p.step, "alter": alter, "octave": int(p.octave)}}
            if el.tie is not None:
                ev["tie"] = el.tie.type if el.tie.type in ("start", "continue", "stop") else None
            events.append(ev)
    if skipped_grace:
        warnings.append(f"{skipped_grace} grace notes skipped (ornaments are out of scope).")
    if skipped_chords:
        warnings.append(f"{skipped_chords} melody chords reduced to their top note (explicitly; check the part choice).")
    events = _merge_ties(events, warnings)

    # ---- key --------------------------------------------------------------
    contexts: list[dict] = []
    first_m = measures[0]

    def in_span(cls):
        found = [x for m in measures for x in m.recurse().getElementsByClass(cls)]
        ctx = first_m.getContextByClass(cls)
        return ([ctx] if ctx is not None and (not found or found[0] is not ctx) and moff(first_m) > 0 else []) + found

    ksigs = in_span("KeySignature")
    ts = in_span("TimeSignature")   # gathered now, before any analysis re-sites the measures
    keys = [k for k in ksigs if isinstance(k, m21key.Key)]
    key_value = None
    alternatives: list[dict] = []
    key_origin = "source_notated"
    if keys and keys[0] is ksigs[0] and getattr(keys[0], "mode", None) in ("major", "minor") \
            and (raw is None or _has_mode_element(raw)):
        k = keys[0]
        key_value = {"tonic": k.tonic.name.replace("-", "b"), "mode": k.mode}
    else:
        key_origin = "computed"
        try:
            est = part.measures(measures[0].number, measures[-1].number).analyze("key") if measure_range \
                else part.analyze("key")
            cands = [est] + list(getattr(est, "alternateInterpretations", [])[:3])
            alternatives = [{"tonic": c.tonic.name.replace("-", "b"), "mode": c.mode,
                             "score": round(float(c.correlationCoefficient), 3),
                             "method": "music21 Krumhansl-Schmuckler (correlation, not a probability)",
                             "origin": "heuristic_proposal"} for c in cands]
        except Exception:
            pass
        sig = f" (key signature: {ksigs[0].sharps:+d} sharps)" if ksigs else ""
        warnings.append(f"Key mode not declared in the source{sig}: key left unknown; proposals listed, not applied.")
    if len({(k.sharps, getattr(k, "mode", None)) for k in ksigs}) > 1:
        warnings.append("Key changes found: only the first key is used for M2 analysis.")
    contexts.append({"id": "key-1", "kind": "key", "span": {"start": "0", "end": format_q(length)},
                     "value": key_value, "origin": "source_notated" if key_value else key_origin,
                     "supplied_by": filename, "alternatives": alternatives})

    # ---- meter / tempo ------------------------------------------------------
    meter = {"numerator": ts[0].numerator, "denominator": ts[0].denominator} if ts else None
    if len({(t.numerator, t.denominator) for t in ts}) > 1:
        warnings.append("Meter changes found: measure map follows the source; beat labels use each measure's length.")
    contexts.append({"id": "meter-1", "kind": "meter", "span": {"start": "0", "end": format_q(length)},
                     "value": meter, "origin": "source_notated", "supplied_by": filename})
    mms = [x for x in score.recurse().getElementsByClass("MetronomeMark")
           if _q(x.getOffsetInHierarchy(score)) <= moff(measures[-1])] if measure_range else \
        list(score.recurse().getElementsByClass("MetronomeMark"))
    mms = mms[-1:] if measure_range else mms
    if mms and mms[0].getQuarterBPM():
        qpm, tempo_origin = float(mms[0].getQuarterBPM()), "source_notated"
    else:
        qpm, tempo_origin = DEFAULT_TEMPO, "computed_default_voicing"
        warnings.append(f"No tempo marking: playback uses a default of {DEFAULT_TEMPO} BPM (not from the source).")
    contexts.append({"id": "tempo-1", "kind": "tempo", "span": {"start": "0", "end": format_q(length)},
                     "value": {"qpm": qpm}, "origin": tempo_origin, "supplied_by": filename})

    # ---- chord symbols → regions + playback voicings ------------------------
    symbols = []
    for m in measures:
        for cs in m.recurse().getElementsByClass("ChordSymbol"):
            symbols.append((moff(m) - base_off + _q(cs.getOffsetInHierarchy(m)), cs))
    symbols.sort(key=lambda t: t[0])
    voicings: dict[str, dict] = {}
    if not symbols:
        warnings.append("No chord symbols: harmony is unknown; chord-relative analysis is unavailable.")
    for i, (off, cs) in enumerate(symbols):
        end = symbols[i + 1][0] if i + 1 < len(symbols) else length
        if end <= off:
            continue
        label = _measure_label(measure_map, off)
        used = {c["id"] for c in contexts}
        cid = f"chord-{label}"
        for suffix in "bcdefgh":
            if cid not in used:
                break
            cid = f"chord-{label}{suffix}"
        quality = KIND_TO_QUALITY.get(cs.chordKind)
        if quality is None or cs.root() is None:
            contexts.append({"id": cid, "kind": "chord", "span": {"start": format_q(off), "end": format_q(end)},
                             "value": None, "origin": "source_notated", "supplied_by": filename,
                             "alternatives": [{"unsupported_chord_kind": cs.chordKind, "figure": cs.figure}]})
            warnings.append(f"Chord '{cs.figure}' ({cs.chordKind}) at {label} is not supported; left unknown.")
            continue
        root = cs.root().name.replace("-", "b")
        symbol = root + QUALITY_SUFFIX[quality]
        midis = _default_voicing(root, quality)
        voicings.setdefault(symbol, {"root": root, "quality": quality, "midi": midis,
                                     "names": [theory.note_name(*theory.midi_to_default_spelling(x)) for x in midis],
                                     "origin": "computed_default_voicing"})
        acc_ids = []
        vel = round(0.32 * math.sqrt(3 / len(midis)), 4)
        for j, mid in enumerate(midis, start=1):
            aid = f"a{cid[len('chord-'):]}n{j}"
            acc_ids.append(aid)
            step, alt, octv = theory.midi_to_default_spelling(mid)
            events.append({"id": aid, "kind": "note", "part_id": "accompaniment", "voice_id": "1",
                           "onset_q": format_q(off), "duration_q": format_q(end - off), "sounding_midi": mid,
                           "written_pitch": {"step": step, "alter": alt, "octave": octv}, "velocity": vel,
                           "source_locator": {"measure_label": label, "offset_in_measure_q": "0"},
                           "origin": "computed_default_voicing"})
        contexts.append({"id": cid, "kind": "chord", "span": {"start": format_q(off), "end": format_q(end)},
                         "value": {"symbol": symbol, "root": root, "quality": quality},
                         "origin": "source_notated", "supplied_by": f"{filename} <harmony>",
                         "realized_event_ids": acc_ids})

    phrases = propose_phrases(events, measure_map, length)
    md = score.metadata
    if redistribution not in ("allowed", "not_allowed", "unknown"):
        raise ImportError_("redistribution", "redistribution must be allowed, not_allowed or unknown")
    proj = {
        "schema_version": SCHEMA_VERSION, "project_id": project_id, "revision": 0,
        "title": title or (md.title if md and md.title else Path(filename).stem),
        "subtitle": f"Imported from {Path(filename).name}",
        "sources": [{
            "id": "src-1", "kind": source_kind, "title": title or Path(filename).stem,
            "composer_attribution": composer_attribution,
            "arrangement_notes": f"Part {part_index}: {part.partName or ''}".strip(),
            "source_format": source_format,
            "provenance": provenance or f"local file {Path(filename).name}",
            "content_hash": digest, "selected_part": str(part_index),
            "selected_span": {"start": "0", "end": format_q(length)},
            "selected_measures": f"{measure_map[0]['label']}–{measure_map[-1]['label']}",
            "modifications": warnings,
            "usage": {"redistribution": redistribution, "training_eligibility": "unknown"},
            "catalog_id": catalog_id,
        }],
        "parts": [
            {"id": "melody", "name": part.partName or "Melody", "role": "melody", "origin": "source_notated"},
            {"id": "accompaniment", "name": "Accompaniment (block chords from chord symbols)", "role": "accompaniment",
             "origin": "computed_default_voicing",
             "note": "Default close voicings of the source chord symbols; a rendering, not the source's accompaniment."},
        ],
        "passage": {"length_q": format_q(length), "meter": meter or {}, "tempo_qpm": qpm,
                    "measure_map": measure_map, "voicings": voicings},
        "versions": [{
            "id": "A", "label": "A — as imported", "parent_id": None, "created_at_revision": 0, "variation": None,
            "events": events, "contexts": contexts, "phrases": phrases,
            "interpretations": [], "narratives": [], "active_narrative_id": None,
        }],
        "active_version_id": "A",
        "notes": ["Phrase boundaries are rule-based proposals; edit them.", *warnings],
    }
    return Project.model_validate(proj)


def _has_mode_element(data: bytes) -> bool:
    try:
        if data[:2] == b"PK":
            with zipfile.ZipFile(io.BytesIO(data)) as z:
                return any(b"<mode>" in z.read(n) for n in z.namelist() if n.endswith(".xml") or n.endswith(".musicxml"))
        return b"<mode>" in data
    except Exception:
        return False


def _measure_label(measure_map: list[dict], off: Fraction) -> str:
    for m in measure_map:
        if Fraction(m["span"]["start"]) <= off < Fraction(m["span"]["end"]):
            return m["label"]
    return measure_map[-1]["label"]


def _default_voicing(root: str, quality: str) -> list[int]:
    root_midi = 48 + theory.parse_spelled(root).pc
    if root_midi > 54:
        root_midi -= 12
    return [root_midi + i for i in theory.CHORD_INTERVALS[quality]]


def _merge_ties(events: list[dict], warnings: list[str]) -> list[dict]:
    """Tied notes → one sounding event (onset of the first, summed duration).
    The written components are kept in source_locator/tie_components."""
    out: list[dict] = []
    open_: dict | None = None
    merged = 0
    for e in events:
        if e["kind"] == "note" and e.get("tie") in ("continue", "stop") and open_ is not None \
                and open_["sounding_midi"] == e["sounding_midi"]:
            open_["duration_q"] = format_q(Fraction(open_["duration_q"]) + Fraction(e["duration_q"]))
            open_["tie_components"].append({"onset_q": e["onset_q"], "duration_q": e["duration_q"],
                                            "measure_label": e["source_locator"]["measure_label"]})
            merged += 1
            if e["tie"] == "stop":
                open_["tie"] = "start"
                open_ = None
            continue
        out.append(e)
        open_ = e if (e["kind"] == "note" and e.get("tie") == "start") else None
        if open_ is not None:
            open_["tie_components"] = [{"onset_q": e["onset_q"], "duration_q": e["duration_q"],
                                        "measure_label": e["source_locator"]["measure_label"]}]
    if merged:
        warnings.append(f"{merged} tied continuation notes merged into sustained sounding events (written components noted).")
    return out


def propose_phrases(events: list[dict], measure_map: list[dict], length: Fraction) -> list[dict]:
    """Rule-based phrase proposal: end a phrase after a rest or a note at least
    twice the median melody duration, once at least two bars have passed;
    otherwise group by two bars. Labelled heuristic_proposal."""
    mel = sorted((e for e in events if e["part_id"] == "melody"), key=lambda e: Fraction(e["onset_q"]))
    notes = [e for e in mel if e["kind"] == "note"]
    durs = sorted(Fraction(e["duration_q"]) for e in notes) or [Fraction(1)]
    median = durs[len(durs) // 2]
    bar_len = (Fraction(measure_map[-1]["span"]["end"]) - Fraction(measure_map[-1]["span"]["start"])) or Fraction(4)
    bounds = [Fraction(0)]
    for e in mel:
        end = Fraction(e["onset_q"]) + Fraction(e["duration_q"])
        long_ = e["kind"] == "rest" or Fraction(e["duration_q"]) >= 2 * median
        if long_ and end - bounds[-1] >= 2 * bar_len - Fraction(1, 1000) and end < length:
            bounds.append(end)
    if len(bounds) == 1:
        x = 2 * bar_len
        while x < length:
            bounds.append(x)
            x += 2 * bar_len
    if len(bounds) > 1 and length - bounds[-1] < bar_len:
        bounds.pop()  # never leave a final phrase shorter than one bar
    bounds.append(length)
    out = []
    for i, (a, b) in enumerate(zip(bounds, bounds[1:])):
        la, lb = _measure_label(measure_map, a), _measure_label(measure_map, b - Fraction(1, 10**6))
        out.append({"id": f"phrase-{i + 1}", "label": f"Bars {la}–{lb}" if la != lb else f"Bar {la}",
                    "span": {"start": format_q(a), "end": format_q(b)}, "boundary_origin": "heuristic_proposal"})
    return out
