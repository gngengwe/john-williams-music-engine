"""Build fixtures/synthetic-demo-01.json from the handoff's Section 6 table.

Run:  .venv/Scripts/python fixtures/build_synthetic_fixture.py

The melody is a synthetic educational fixture authored in the handoff. It is
NOT John Williams music. The interpretations and paragraph below are
handoff-authored demonstration annotations, not automatically discovered
findings; the engine computes the musical observations they cite.
"""

from __future__ import annotations

import hashlib
import json
import math
from fractions import Fraction
from pathlib import Path

HERE = Path(__file__).resolve().parent
OUT = HERE / "synthetic-demo-01.json"

STEP_PC = {"C": 0, "D": 2, "E": 4, "F": 5, "G": 7, "A": 9, "B": 11}

# Bar -> (chord symbol, [(pitch, duration_q), ...])  — handoff §6.1
BARS = [
    ("C", [("C4", 1), ("E4", 1), ("G4", 2)]),
    ("G", [("A4", 1), ("G4", 1), ("D4", 2)]),
    ("C", [("C4", 1), ("E4", 1), ("G4", 2)]),
    ("G7", [("A4", 1), ("G4", 1), ("D4", 1), ("B3", 1)]),
    ("F", [("F4", 1), ("A4", 1), ("C5", 2)]),
    ("Dm7", [("E5", 1), ("D5", 1), ("A4", 2)]),
    ("G7", [("D5", 1), ("C5", 1), ("B4", 1), ("D5", 1)]),
    ("C", [("C5", 4)]),
]

# Fixture-defined accompaniment voicings — handoff §6.1
VOICINGS = {
    "C": {"root": "C", "quality": "major", "notes": ["C3", "E3", "G3"]},
    "G": {"root": "G", "quality": "major", "notes": ["G2", "B2", "D3"]},
    "G7": {"root": "G", "quality": "dominant_seventh", "notes": ["G2", "B2", "D3", "F3"]},
    "F": {"root": "F", "quality": "major", "notes": ["F2", "A2", "C3"]},
    "Dm7": {"root": "D", "quality": "minor_seventh", "notes": ["D3", "F3", "A3", "C4"]},
}

MELODY_VELOCITY = 0.8
ACCOMP_BASE_VELOCITY = 0.32  # for a three-voice chord


def accomp_velocity(n_voices: int) -> float:
    """Equal-power gain normalisation so 3/4/5-voice chords sound similar."""
    return round(ACCOMP_BASE_VELOCITY * math.sqrt(3 / n_voices), 4)


def parse_pitch(name: str) -> dict:
    step, octave = name[0], int(name[-1])
    acc = name[1:-1]
    alter = {"": 0, "#": 1, "b": -1}[acc]
    midi = (octave + 1) * 12 + STEP_PC[step] + alter
    return {"step": step, "alter": alter, "octave": octave, "midi": midi}


def q(f: Fraction | int) -> str:
    f = Fraction(f)
    return str(f.numerator) if f.denominator == 1 else f"{f.numerator}/{f.denominator}"


def build() -> dict:
    events, contexts, measure_map = [], [], []
    for bar_index, (symbol, notes) in enumerate(BARS):
        bar = bar_index + 1
        bar_start = Fraction(4 * bar_index)
        measure_map.append({"label": str(bar), "span": {"start": q(bar_start), "end": q(bar_start + 4)}})
        offset = Fraction(0)
        for i, (pitch, dur) in enumerate(notes, start=1):
            p = parse_pitch(pitch)
            events.append({
                "id": f"m{bar}n{i}",
                "kind": "note",
                "part_id": "melody",
                "voice_id": "1",
                "onset_q": q(bar_start + offset),
                "duration_q": q(dur),
                "sounding_midi": p["midi"],
                "written_pitch": {"step": p["step"], "alter": p["alter"], "octave": p["octave"]},
                "velocity": MELODY_VELOCITY,
                "source_locator": {"measure_label": str(bar), "offset_in_measure_q": q(offset)},
                "origin": "fixture_defined",
            })
            offset += dur
        assert offset == 4, f"bar {bar} does not fill 4/4"
        voicing = VOICINGS[symbol]
        acc_ids = []
        for i, pitch in enumerate(voicing["notes"], start=1):
            p = parse_pitch(pitch)
            eid = f"a{bar}n{i}"
            acc_ids.append(eid)
            events.append({
                "id": eid,
                "kind": "note",
                "part_id": "accompaniment",
                "voice_id": "1",
                "onset_q": q(bar_start),
                "duration_q": "4",
                "sounding_midi": p["midi"],
                "written_pitch": {"step": p["step"], "alter": p["alter"], "octave": p["octave"]},
                "velocity": accomp_velocity(len(voicing["notes"])),
                "source_locator": {"measure_label": str(bar), "offset_in_measure_q": "0"},
                "origin": "fixture_defined",
            })
        contexts.append({
            "id": f"chord-bar{bar}",
            "kind": "chord",
            "span": {"start": q(bar_start), "end": q(bar_start + 4)},
            "value": {"symbol": symbol, "root": voicing["root"], "quality": voicing["quality"]},
            "origin": "fixture_defined",
            "review_status": "unreviewed",
            "supplied_by": "handoff §6.1 supplied chord",
            "realized_event_ids": acc_ids,
        })

    contexts.insert(0, {
        "id": "key-1", "kind": "key", "span": {"start": "0", "end": "32"},
        "value": {"tonic": "C", "mode": "major"}, "origin": "fixture_defined",
        "supplied_by": "handoff §6.1 declared context (not inferred)",
    })
    contexts.insert(1, {
        "id": "meter-1", "kind": "meter", "span": {"start": "0", "end": "32"},
        "value": {"numerator": 4, "denominator": 4}, "origin": "fixture_defined",
        "supplied_by": "handoff §6.1",
    })
    contexts.insert(2, {
        "id": "tempo-1", "kind": "tempo", "span": {"start": "0", "end": "32"},
        "value": {"qpm": 96}, "origin": "fixture_defined", "supplied_by": "handoff §6.1",
    })

    phrases = [
        {"id": f"phrase-{i + 1}", "label": f"Bars {2 * i + 1}–{2 * i + 2}",
         "span": {"start": q(8 * i), "end": q(8 * i + 8)}, "boundary_origin": "fixture_defined"}
        for i in range(4)
    ]

    interpretations = [
        {
            "id": "gesture-1", "phrase_id": "phrase-1", "label": "introduce_and_continue",
            "description": "Bar 1 outlines the supplied C chord upward; bar 2 moves in a different "
                           "direction over G, so the idea is stated and then carried on rather than repeated.",
            "observation_ids": ["obs-chord-outline-bar1", "obs-cmp-bar1-bar2", "obs-chordpos-m2n1@chord-bar2"],
            "relations": [],
            "origin": "handoff_authored",
            "alternative_readings": [{
                "id": "alt-1-reply", "label": "statement_and_reply",
                "description": "Hear bar 2 as a reply to bar 1 rather than its continuation.",
                "origin": "handoff_authored",
            }],
        },
        {
            "id": "gesture-2", "phrase_id": "phrase-2", "label": "revisit_and_remain_open",
            "description": "The opening bar returns exactly, but the ending changes: D4 is shortened and "
                           "B3 is added over G7. B3 is a chord member yet scale degree 7, so the phrase stays open.",
            "observation_ids": ["obs-cmp-bar1-bar3", "obs-cmp-bar2-bar4", "obs-phrase-ending-phrase-2",
                                "obs-chordpos-m4n4@chord-bar4", "obs-degree-m4n4"],
            "relations": [
                {"type": "repeats", "target_phrase_id": "phrase-1", "feature": "bar 1 returns exactly as bar 3"},
                {"type": "answers", "target_phrase_id": "phrase-1", "feature": "changed ending: B3 over G7 instead of a held D4"},
            ],
            "origin": "handoff_authored",
            "alternative_readings": [],
        },
        {
            "id": "gesture-3", "phrase_id": "phrase-3", "label": "develop_familiar_material_higher",
            "description": "The opening shape returns transposed up five semitones, and the following bar "
                           "carries bar 2's shape up seven semitones to the passage's highest pitch, E5.",
            "observation_ids": ["obs-cmp-bar1-bar5", "obs-cmp-bar2-bar6", "obs-register-peak",
                                "obs-phrase-register-phrase-3"],
            "relations": [
                {"type": "develops", "target_phrase_id": "phrase-1", "feature": "register: same shapes placed higher"},
            ],
            "origin": "handoff_authored",
            "alternative_readings": [{
                "id": "alt-3-contrast", "label": "contrast_in_new_register",
                "description": "Contrast through a familiar shape in a new register.",
                "origin": "handoff_authored",
            }],
        },
        {
            "id": "gesture-4", "phrase_id": "phrase-4", "label": "arrive_and_settle",
            "description": "After ii7–V7 in bars 6–7, the final bar moves to the tonic chord and the melody "
                           "holds C5 (scale degree 1, chord root) for the whole bar, supporting an arrival reading.",
            "observation_ids": ["obs-harmony-motion-bar7-bar8", "obs-phrase-ending-phrase-4",
                                "obs-chordpos-m8n1@chord-bar8", "obs-degree-m8n1", "obs-nct-m7n2"],
            "relations": [
                {"type": "continues", "target_phrase_id": "phrase-3", "feature": "descends from the bar-6 peak toward C5"},
            ],
            "origin": "handoff_authored",
            "alternative_readings": [{
                "id": "alt-4-open", "label": "remain_open",
                "description": "If the final harmony stays on the dominant, the held C5 sits outside the "
                               "chord and the ending reads as unresolved rather than arrived.",
                "suggested_clause_text": "We are nearly there, but I still have something to say.",
                "origin": "handoff_authored",
            }],
        },
    ]

    def clause(cid: str, text: str, gid: str, back: list[str]) -> dict:
        return {"id": cid, "text": text, "interpretation_ids": [gid], "refers_back_to": back,
                "origin": "handoff_authored",
                "history": [{"text": text, "origin": "handoff_authored", "revision": 0,
                             "note": "handoff §6.4 authored demonstration reading"}]}

    narrative = {
        "id": "reading-demo-a",
        "title": "Authored demonstration reading",
        "mode": "musical_metaphor",
        "origin": "handoff_authored",
        "clauses": [
            clause("c1", "Let me show you where we can go.", "gesture-1", []),
            clause("c2", "You recognize the idea now, although we have not quite found our footing.", "gesture-2", ["c1"]),
            clause("c3", "Let’s try it from a new place and reach a little further.", "gesture-3", ["c1", "c2"]),
            clause("c4", "There—we’ve arrived.", "gesture-4", ["c3"]),
        ],
    }

    music_hash = hashlib.sha256(
        json.dumps({"events": events, "contexts": contexts}, sort_keys=True, ensure_ascii=False).encode("utf-8")
    ).hexdigest()

    voicings_out = {}
    for sym, v in VOICINGS.items():
        voicings_out[sym] = {"root": v["root"], "quality": v["quality"],
                             "midi": [parse_pitch(n)["midi"] for n in v["notes"]],
                             "names": v["notes"], "origin": "fixture_defined"}

    return {
        "schema_version": "0.1",
        "project_id": "synthetic-demo-01",
        "revision": 0,
        "title": "Synthetic eight-bar demonstration",
        "subtitle": "Handoff-authored educational fixture — not John Williams music",
        "sources": [{
            "id": "src-synthetic-01",
            "kind": "synthetic_fixture",
            "title": "Synthetic eight-bar demonstration melody",
            "composer_attribution": "Authored for the handoff as a synthetic fixture; not John Williams music; "
                                    "not checked for uniqueness against existing compositions",
            "arrangement_notes": "Melody plus fixture-defined block-chord accompaniment voicings",
            "source_format": "canonical fixture JSON (built by fixtures/build_synthetic_fixture.py)",
            "provenance": "JOHN_WILLIAMS_MUSIC_ENGINE_CLI_HANDOFF.md §6.1",
            "content_hash": "sha256:" + music_hash,
            "selected_part": "melody",
            "selected_span": {"start": "0", "end": "32"},
            "modifications": [],
            "usage": {"redistribution": "allowed", "redistribution_basis": "authored for this project (handoff fixture)",
                      "training_eligibility": "unknown"},
        }],
        "parts": [
            {"id": "melody", "name": "Melody", "role": "melody", "origin": "fixture_defined"},
            {"id": "accompaniment", "name": "Accompaniment (block chords)", "role": "accompaniment",
             "origin": "fixture_defined",
             "note": "Fixture-defined playback voicings; a rendering of the supplied chords, not an orchestration."},
        ],
        "passage": {
            "length_q": "32",
            "meter": {"numerator": 4, "denominator": 4},
            "tempo_qpm": 96,
            "measure_map": measure_map,
            "voicings": voicings_out,
        },
        "versions": [{
            "id": "A",
            "label": "A — original (final chord C)",
            "parent_id": None,
            "created_at_revision": 0,
            "variation": None,
            "events": events,
            "contexts": contexts,
            "phrases": phrases,
            "interpretations": interpretations,
            "narratives": [narrative],
            "active_narrative_id": "reading-demo-a",
        }],
        "active_version_id": "A",
        "notes": [
            "Phrase boundaries are manually seeded by the fixture, not automatically detected.",
            "The paragraph and gesture labels are handoff-authored demonstration annotations.",
        ],
    }


if __name__ == "__main__":
    data = build()
    OUT.write_text(json.dumps(data, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(f"wrote {OUT}")
