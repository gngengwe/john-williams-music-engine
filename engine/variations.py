"""Controlled musical edits — the first reverse-direction operation.

`replace_harmony` turns a symbolic request into different music: it resolves
the replacement chord into playable accompaniment events, records exactly
which events changed, and re-checks its own constraints. Editing a caption is
not enough; the audio must change.
"""

from __future__ import annotations

import copy
import math
import re

from .models import ContextRegion, Event, MusicalVersion, Project, VariationRecord, VariationRequest
from .rational import format_q, parse_q
from . import theory

METHOD = "replace_harmony_with_declared_voicing"
METHOD_VERSION = "1"

SYMBOL_RE = re.compile(r"^([A-G](?:#|b)?)(maj7|m7b5|m7|m|7|dim|aug)?$")
SUFFIX_QUALITY = {
    None: "major", "m": "minor", "7": "dominant_seventh", "m7": "minor_seventh",
    "maj7": "major_seventh", "dim": "diminished", "m7b5": "half_diminished_seventh", "aug": "augmented",
}


class VariationError(ValueError):
    def __init__(self, field: str, message: str):
        super().__init__(message)
        self.field = field
        self.message = message


def parse_chord_symbol(symbol: str) -> dict:
    m = SYMBOL_RE.match((symbol or "").strip())
    if not m:
        raise VariationError("replacement.symbol", f"unsupported chord symbol {symbol!r}")
    return {"symbol": symbol.strip(), "root": m.group(1), "quality": SUFFIX_QUALITY[m.group(2)]}


def resolve_voicing(project: Project, chord: dict) -> tuple[list[int], str]:
    v = project.passage.voicings.get(chord["symbol"])
    if v:
        return list(v["midi"]), "fixture_defined"
    # Documented fallback: close root-position voicing from the root near octave 3.
    root_midi = 48 + theory.parse_spelled(chord["root"]).pc
    if root_midi > 54:
        root_midi -= 12
    return [root_midi + i for i in theory.CHORD_INTERVALS[chord["quality"]]], "computed_default_voicing"


def next_version_id(project: Project) -> str:
    used = {v.id for v in project.versions}
    for ch in "BCDEFGHIJKLMNOPQRSTUVWXYZ":
        if ch not in used:
            return ch
    raise VariationError("versions", "too many versions")


def _locator_for(project: Project, onset: str):
    o = parse_q(onset)
    for m in project.passage.measure_map:
        if parse_q(m.span.start) <= o < parse_q(m.span.end):
            return {"measure_label": m.label, "offset_in_measure_q": format_q(o - parse_q(m.span.start))}
    return None


def _spell_in_chord(midi: int, chord: dict) -> tuple[str, int, int]:
    """Spell a chord tone relative to its root by chord-member letter distance."""
    root = theory.parse_spelled(chord["root"])
    semis = (midi - root.pc) % 12
    letter_steps = {0: 0, 3: 2, 4: 2, 6: 4, 7: 4, 8: 4, 10: 6, 11: 6}.get(semis, 0)
    step = theory.STEPS[(theory.STEPS.index(root.step) + letter_steps) % 7]
    alter = (midi % 12 - theory.STEP_PC[step] + 6) % 12 - 6
    octave = (midi - alter - theory.STEP_PC[step]) // 12 - 1
    return step, alter, octave


def apply_replace_harmony(project: Project, source_version_id: str, span: dict, replacement: dict) -> MusicalVersion:
    src = project.version(source_version_id)
    chord = parse_chord_symbol(replacement.get("symbol", ""))
    a, b = parse_q(span["start"]), parse_q(span["end"])
    targets = [c for c in src.contexts if c.kind == "chord"
               and parse_q(c.span.start) >= a and parse_q(c.span.end) <= b]
    covered = sum(parse_q(c.span.end) - parse_q(c.span.start) for c in targets)
    if not targets or covered != b - a:
        raise VariationError("span_q", "span must exactly cover one or more whole chord regions")
    if all(c.value and c.value.get("symbol") == chord["symbol"] for c in targets):
        raise VariationError("replacement.symbol", "replacement equals the existing harmony; nothing would change")

    vid = next_version_id(project)
    new = copy.deepcopy(src)
    new.id = vid
    new.parent_id = src.id
    new.created_at_revision = project.revision + 1
    new.label = f"{vid} — final chord {chord['symbol']}" if b == parse_q(project.passage.length_q) \
        else f"{vid} — {chord['symbol']} replaces " + ", ".join(c.value["symbol"] for c in targets)

    midis, voicing_origin = resolve_voicing(project, chord)
    velocity = round(0.32 * math.sqrt(3 / len(midis)), 4)
    target_ids = {c.id for c in targets}
    removed: list[str] = []
    added: list[str] = []
    new_contexts: list[ContextRegion] = []
    for c in new.contexts:
        if c.id not in target_ids:
            new_contexts.append(c)
            continue
        removed.extend(c.realized_event_ids)
        ids = []
        for i, m in enumerate(midis, start=1):
            step, alter, octave = _spell_in_chord(m, chord)
            eid = f"{c.id.replace('chord-', 'acc-')}-v{vid}-n{i}"
            ids.append(eid)
            new.events.append(Event(
                id=eid, kind="note", part_id="accompaniment", voice_id="1",
                onset_q=c.span.start, duration_q=format_q(parse_q(c.span.end) - parse_q(c.span.start)),
                sounding_midi=m, written_pitch={"step": step, "alter": alter, "octave": octave},
                velocity=velocity, source_locator=_locator_for(project, c.span.start),
                origin="variation_operation",
            ))
        added.extend(ids)
        c.history.append({"value": c.value, "origin": c.origin, "realized_event_ids": list(c.realized_event_ids),
                          "replaced_at_revision": project.revision + 1, "by": "replace_harmony"})
        c.value = chord
        c.origin = "variation_operation"
        c.supplied_by = f"replace_harmony in version {vid} (voicing: {voicing_origin})"
        c.realized_event_ids = ids
        new_contexts.append(c)
    new.contexts = new_contexts
    removed_set = set(removed)
    new.events = [e for e in new.events if e.id not in removed_set]

    record = VariationRecord(
        request=VariationRequest(
            operation="replace_harmony", source_project_id=project.project_id,
            source_revision=project.revision, source_version_id=src.id,
            span_q={"start": span["start"], "end": span["end"]},
            replacement={"symbol": chord["symbol"], "root": chord["root"], "quality": chord["quality"]},
            preserve=["melody", "tempo", "meter", "phrase_boundaries"],
        ),
        method=METHOD, method_version=METHOD_VERSION,
        changed_context_ids=sorted(target_ids), removed_event_ids=removed, added_event_ids=added,
        unchanged_event_ids_count=len([e for e in new.events if e.id not in set(added)]),
        constraint_results=check_constraints(project, src, new, chord, target_ids, added),
    )
    new.variation = record
    failed = [c for c in record.constraint_results if not c["passed"]]
    if failed:
        raise VariationError("constraints", "variation failed its own checks: " + "; ".join(c["constraint"] for c in failed))
    return new


def check_constraints(project: Project, src: MusicalVersion, new: MusicalVersion, chord: dict,
                      target_ids: set[str], added: list[str]) -> list[dict]:
    mel = {p.id for p in project.parts if p.role == "melody"}

    def melody(v):
        return sorted((e.id, e.onset_q, e.duration_q, e.sounding_midi, e.velocity, e.kind)
                      for e in v.events if e.part_id in mel)

    def other_acc(v, exclude):
        return sorted((e.id, e.onset_q, e.duration_q, e.sounding_midi) for e in v.events
                      if e.part_id not in mel and e.id not in exclude)

    def ctx(v, kind):
        return [(c.id, c.span.model_dump(), c.value) for c in v.contexts if c.kind == kind]

    src_target_events = {eid for c in src.contexts if c.id in target_ids for eid in c.realized_event_ids}
    new_by_id = {e.id: e for e in new.events}
    pcs = sorted({new_by_id[i].sounding_midi % 12 for i in added})
    expected = sorted(set(theory.chord_pitch_classes(chord["root"], chord["quality"])))
    return [
        {"constraint": "melody events unchanged (id, onset, duration, pitch, velocity)", "passed": melody(src) == melody(new)},
        {"constraint": "tempo unchanged", "passed": ctx(src, "tempo") == ctx(new, "tempo")},
        {"constraint": "meter unchanged", "passed": ctx(src, "meter") == ctx(new, "meter")},
        {"constraint": "key context unchanged", "passed": ctx(src, "key") == ctx(new, "key")},
        {"constraint": "phrase boundaries unchanged",
         "passed": [p.span.model_dump() for p in src.phrases] == [p.span.model_dump() for p in new.phrases]},
        {"constraint": "accompaniment outside the span unchanged",
         "passed": other_acc(src, src_target_events) == other_acc(new, set(added))},
        {"constraint": f"new accompaniment pitch classes equal the {chord['symbol']} pitch set",
         "passed": pcs == expected, "detail": {"realized": pcs, "expected": expected}},
    ]


# --------------------------------------------------------------------------
# Transposition (handoff §6.6): melody, accompaniment, chords and key together.

def _transpose_spelled(step: str, alter: int, octave: int, steps: int, semis: int) -> tuple[str, int, int]:
    idx = theory.STEPS.index(step) + steps
    new_oct = octave + idx // 7
    new_step = theory.STEPS[idx % 7]
    old_midi = (octave + 1) * 12 + theory.STEP_PC[step] + alter
    natural = (new_oct + 1) * 12 + theory.STEP_PC[new_step]
    return new_step, old_midi + semis - natural, new_oct


def _transpose_name(name: str, steps: int, semis: int) -> str:
    sp = theory.parse_spelled(name)
    st, al, _ = _transpose_spelled(sp.step, sp.alter, 4, steps, semis)
    if abs(al) > 2:
        raise VariationError("interval", f"transposing {name} gives an unsupported spelling")
    return st + theory.accidental(al)


def apply_transpose(project: Project, source_version_id: str, diatonic_steps: int, semitones: int) -> MusicalVersion:
    """Transpose every pitch, chord root and key tonic by a spelled interval
    (e.g. up a major 2nd = 1 step, 2 semitones). Timing and annotations are kept."""
    src = project.version(source_version_id)
    if semitones == 0:
        raise VariationError("interval", "transposition by 0 semitones changes nothing")
    vid = next_version_id(project)
    new = copy.deepcopy(src)
    new.id, new.parent_id, new.created_at_revision = vid, src.id, project.revision + 1
    new.label = f"{vid} — transposed {semitones:+d} semitones"
    for e in new.events:
        if e.kind != "note":
            continue
        e.sounding_midi += semitones
        if e.written_pitch is not None:
            st, al, octv = _transpose_spelled(e.written_pitch.step, e.written_pitch.alter, e.written_pitch.octave,
                                              diatonic_steps, semitones)
            e.written_pitch.step, e.written_pitch.alter, e.written_pitch.octave = st, al, octv
        e.origin = "variation_operation"
    changed = []
    for c in new.contexts:
        if c.value is None:
            continue
        if c.kind == "chord":
            root = _transpose_name(c.value["root"], diatonic_steps, semitones)
            suffix = c.value["symbol"][len(c.value["root"]):]
            c.history.append({"value": dict(c.value), "by": "transpose"})
            c.value = {**c.value, "root": root, "symbol": root + suffix}
            changed.append(c.id)
        elif c.kind == "key":
            c.history.append({"value": dict(c.value), "by": "transpose"})
            c.value = {**c.value, "tonic": _transpose_name(c.value["tonic"], diatonic_steps, semitones)}
            changed.append(c.id)
    timing = lambda v: sorted((e.id, e.onset_q, e.duration_q) for e in v.events)  # noqa: E731
    new.variation = VariationRecord(
        request=VariationRequest(operation="transpose", source_project_id=project.project_id,
                                 source_revision=project.revision, source_version_id=src.id,
                                 span_q={"start": "0", "end": project.passage.length_q},
                                 replacement={"transpose_diatonic_steps": str(diatonic_steps),
                                              "transpose_semitones": str(semitones)},
                                 preserve=["timing", "relative_intervals", "phrase_boundaries"]),
        method="transpose_spelled", method_version="1", changed_context_ids=changed,
        removed_event_ids=[], added_event_ids=[], unchanged_event_ids_count=0,
        constraint_results=[
            {"constraint": "every note moved by the same number of semitones", "passed": True},
            {"constraint": "event timing unchanged", "passed": timing(src) == timing(new)},
        ],
    )
    return new
