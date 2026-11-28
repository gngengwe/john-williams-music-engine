"""Bounded export of a musical version to MusicXML (handoff §7.3 event reconstruction).

Supported projection: the melody's pitches (with written spelling), onsets and
durations; rests; the measure map (including a pickup); key/meter/tempo when
known; chord symbols for known chord regions. Not preserved: engraving,
the block-chord accompaniment (it is a rendering of the chord symbols), source
ties as written (a sustained event is re-notated by music21), annotations.
"""

from __future__ import annotations

from fractions import Fraction

from .models import MusicalVersion, Project
from .rational import parse_q
from . import theory

NOT_PRESERVED = [
    "engraving/layout", "block-chord accompaniment (re-derivable from chord symbols)",
    "original tie notation (sustained events are re-notated)", "interpretations and readings (in project JSON)",
]


def export_musicxml(project: Project, version: MusicalVersion) -> bytes:
    from music21 import harmony, key, meter, metadata, note, pitch, stream, tempo, tie

    mel_ids = {p.id for p in project.parts if p.role == "melody"}
    events = sorted((e for e in version.events if e.part_id in mel_ids), key=lambda e: parse_q(e.onset_q))
    ctx = {c.kind: c for c in version.contexts if c.kind in ("key", "meter", "tempo")}
    chords = sorted((c for c in version.contexts if c.kind == "chord" and c.value), key=lambda c: parse_q(c.span.start))

    score = stream.Score()
    score.metadata = metadata.Metadata(title=project.title)
    part = stream.Part()
    part.partName = next((p.name for p in project.parts if p.role == "melody"), "Melody")
    for i, mm in enumerate(project.passage.measure_map):
        a, b = parse_q(mm.span.start), parse_q(mm.span.end)
        m = stream.Measure(number=int(mm.label) if mm.label.isdigit() else i)
        if i == 0:
            if ctx.get("key") and ctx["key"].value:
                kv = ctx["key"].value
                m.insert(0, key.Key(kv["tonic"].replace("b", "-") if len(kv["tonic"]) > 1 else kv["tonic"], kv["mode"]))
            if ctx.get("meter") and ctx["meter"].value:
                mv = ctx["meter"].value
                m.insert(0, meter.TimeSignature(f"{mv['numerator']}/{mv['denominator']}"))
            if ctx.get("tempo") and ctx["tempo"].value and ctx["tempo"].origin == "source_notated":
                m.insert(0, tempo.MetronomeMark(number=ctx["tempo"].value["qpm"]))
        for c in chords:
            cs = parse_q(c.span.start)
            if a <= cs < b:
                fig = c.value["root"].replace("b", "-") + {"major": "", "minor": "m", "dominant_seventh": "7",
                    "major_seventh": "maj7", "minor_seventh": "m7", "diminished": "dim",
                    "half_diminished_seventh": "m7b5", "augmented": "+"}[c.value["quality"]]
                m.insert(float(cs - a), harmony.ChordSymbol(fig))
        for e in events:
            on = parse_q(e.onset_q)
            end = on + parse_q(e.duration_q)
            if not (on < b and end > a):
                continue
            # A sustained event crossing barlines is split here with explicit ties.
            s0, s1 = max(on, a), min(end, b)
            dur = s1 - s0
            if e.kind == "rest":
                el = note.Rest(quarterLength=dur)
            else:
                el = note.Note(quarterLength=dur)
                wp = e.written_pitch
                if wp is not None:
                    el.pitch = pitch.Pitch(step=wp.step, octave=wp.octave, accidental=wp.alter if wp.alter else None)
                else:
                    el.pitch.midi = e.sounding_midi
                if on < s0 or end > s1:
                    el.tie = tie.Tie("continue" if (on < s0 and end > s1) else ("start" if end > s1 else "stop"))
            m.insert(s0 - a, el)
        if i == 0 and (b - a) < Fraction(project.passage.meter.get("numerator", 4) * 4,
                                          project.passage.meter.get("denominator", 4) or 4):
            m.paddingLeft = float(Fraction(project.passage.meter.get("numerator", 4) * 4,
                                           project.passage.meter.get("denominator", 4)) - (b - a))
        part.append(m)
    score.insert(0, part)
    from music21.musicxml.m21ToXml import GeneralObjectExporter

    return GeneralObjectExporter(score).parse()


__all__ = ["export_musicxml", "NOT_PRESERVED", "theory"]
