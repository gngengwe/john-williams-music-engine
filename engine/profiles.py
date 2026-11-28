"""Computed passage profiles for side-by-side comparison (toward M5).

Every metric is defined in METRIC_DEFINITIONS and computed from melody events
(and supplied context where stated). These are descriptions of the chosen
passages, not evidence of a composer's style: a handful of passages cannot
support such a claim (handoff §13.3, §14.2).
"""

from __future__ import annotations

from .analysis import analyze_version, melody_notes
from .models import Project

METRIC_DEFINITIONS = {
    "notes": "Number of melody notes (rests excluded).",
    "bars": "Number of measures in the selected span.",
    "range_semitones": "Highest minus lowest melody pitch.",
    "step_share": "Share of consecutive-note intervals of 1–2 semitones.",
    "repeat_share": "Share of consecutive-note intervals of 0 semitones (repeated pitch).",
    "leap_share": "Share of consecutive-note intervals of 5 semitones or more.",
    "largest_leap": "Largest absolute interval between consecutive notes, in semitones.",
    "mean_abs_interval": "Mean absolute interval between consecutive notes, in semitones.",
    "duration_values": "Number of distinct note durations.",
    "bars_reusing_material": "Share of bars that exactly repeat or transpose an earlier bar (same rhythm, same intervals).",
    "phrase_endings": "Rule-based ending proposal for each phrase (requires key and chords; 'unknown' otherwise).",
    "context": "Whether key and chord symbols were supplied by the source.",
}


def passage_profile(project: Project, version_id: str = "A") -> dict:
    v = project.version(version_id)
    notes = melody_notes(project, v)
    ints = [b.midi - a.midi for a, b in zip(notes, notes[1:])]
    n = len(ints) or 1
    ana = analyze_version(project, v)
    bars = [m.label for m in project.passage.measure_map]
    reused = set()
    for o in ana["observations"]:
        if o["type"] == "segment_comparison" and o["value"].get("unit") == "bar" \
                and o["value"]["classification"] in ("exact_repeat", "transposition"):
            reused.add(o["value"]["b"])
    key = next((c for c in v.contexts if c.kind == "key"), None)
    chords = [c for c in v.contexts if c.kind == "chord" and c.value]
    src = project.sources[0] if project.sources else None
    return {
        "project_id": project.project_id,
        "title": project.title,
        "attribution": (src.composer_attribution.split(";")[0] if src else ""),
        "catalog_id": next((s.catalog_id for s in project.sources if s.catalog_id), ""),
        "publishable": bool(project.sources) and all(s.usage.get("redistribution") == "allowed" for s in project.sources),
        "metrics": {
            "notes": len(notes),
            "bars": len(bars),
            "range_semitones": (max(x.midi for x in notes) - min(x.midi for x in notes)) if notes else 0,
            "step_share": round(sum(1 for i in ints if 1 <= abs(i) <= 2) / n, 3),
            "repeat_share": round(sum(1 for i in ints if i == 0) / n, 3),
            "leap_share": round(sum(1 for i in ints if abs(i) >= 5) / n, 3),
            "largest_leap": max((abs(i) for i in ints), default=0),
            "mean_abs_interval": round(sum(abs(i) for i in ints) / n, 2),
            "duration_values": len({x.dur for x in notes}),
            "bars_reusing_material": round(len(reused) / len(bars), 3) if bars else 0,
            "phrase_endings": [p["ending_proposal"] for p in ana["proposals"]],
            "context": {"key": bool(key and key.value), "chord_symbols": bool(chords)},
        },
    }


def profiles(projects: list[Project]) -> dict:
    return {
        "definitions": METRIC_DEFINITIONS,
        "caveat": "Descriptions of the selected passages only; not evidence of a composer's style.",
        "rows": [passage_profile(p) for p in projects],
    }


__all__ = ["passage_profile", "profiles", "METRIC_DEFINITIONS"]
