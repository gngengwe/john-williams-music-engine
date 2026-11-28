"""M2 checks (handoff §5.2, §11.3–11.4, §13.1): MusicXML import fidelity,
explicit part selection, unknown context, bounded export round trip, and the
same workflow (analysis, A/B variation, staleness) on a second passage."""

from __future__ import annotations

import base64
from fractions import Fraction
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from engine.analysis import analyze_version
from engine.api import create_app
from engine.exporters import export_musicxml
from engine.importers.musicxml import ImportError_, import_musicxml, inspect_musicxml
from engine.storage import EXAMPLES, FIXTURES_DIR, ProjectStore, build_example, instantiate_from_fixture
from engine.variations import apply_replace_harmony

FEATURES = FIXTURES_DIR / "musicxml" / "import-features.musicxml"
ODE = FIXTURES_DIR / "musicxml" / "ode-to-joy-8.musicxml"


def melody(p):
    return [e for e in p.versions[0].events if e.part_id == "melody"]


def obs(ana, oid):
    return next(o for o in ana["observations"] if o["id"] == oid)


@pytest.fixture(scope="module")
def features():
    return import_musicxml(FEATURES.read_bytes(), FEATURES.name, 0, "features")


def test_parts_are_listed_not_chosen_implicitly():
    info = inspect_musicxml(FEATURES.read_bytes(), FEATURES.name)
    assert [(p["index"], p["name"]) for p in info["parts"]] == [(0, "Tune"), (1, "Bass")]
    bass = import_musicxml(FEATURES.read_bytes(), FEATURES.name, 1, "bass")
    assert [e.sounding_midi for e in melody(bass) if e.kind == "note"] == [43, 50]   # the part asked for
    with pytest.raises(ImportError_):
        import_musicxml(FEATURES.read_bytes(), FEATURES.name, 5, "x")


def test_import_fidelity_pickup_rest_tie_tuplet(features):
    mm = [(m.label, m.span.start, m.span.end) for m in features.passage.measure_map]
    assert mm == [("0", "0", "1"), ("1", "1", "4"), ("2", "4", "7")]            # pickup kept, labels preserved
    ev = [(e.kind, e.onset_q, e.duration_q, e.sounding_midi) for e in melody(features)]
    assert ev == [
        ("note", "0", "1", 62),                       # pickup D4
        ("note", "1", "1", 67),
        ("rest", "2", "1", None),                     # explicit rest
        ("note", "3", "2", 71),                       # B4 tied across the barline → one sounding event
        ("note", "5", "1/3", 69), ("note", "16/3", "1/3", 71), ("note", "17/3", "1/3", 69),  # exact triplet
        ("note", "6", "1", 67),
    ]
    tied = next(e for e in melody(features) if e.onset_q == "3")
    assert tied.tie_components == [{"onset_q": "3", "duration_q": "1", "measure_label": "1"},
                                   {"onset_q": "4", "duration_q": "1", "measure_label": "2"}]
    assert tied.source_locator.measure_label == "1"
    assert sum(Fraction(e.duration_q) for e in melody(features)) == 7


def test_unknown_key_is_not_invented(features):
    key = next(c for c in features.versions[0].contexts if c.kind == "key")
    assert key.value is None
    assert key.alternatives and all(a["origin"] == "heuristic_proposal" for a in key.alternatives)
    assert "not a probability" in key.alternatives[0]["method"]
    ana = analyze_version(features, features.versions[0])
    assert not [o for o in ana["observations"] if o["type"] in ("scale_degree", "roman_numeral")]
    assert any("Key mode not declared" in n for n in features.notes)
    assert any("default of 96 BPM" in n for n in features.notes)     # tempo default is disclosed
    # chord symbols still give chord-relative facts, including a mid-bar change
    chords = [(c.id, c.span.start, c.span.end, c.value["symbol"]) for c in features.versions[0].contexts if c.kind == "chord"]
    assert chords == [("chord-1", "1", "4", "G"), ("chord-2", "4", "6", "D7"), ("chord-2b", "6", "7", "G")]
    assert obs(ana, "obs-chordpos-m1n3@chord-1")["value"]["position_name"] == "major 3rd"
    assert obs(ana, "obs-chordpos-m1n3@chord-2")["value"]["position_name"] == "6th / 13th"  # held note judged under each chord


def test_bounded_export_round_trip(features):
    for p in (features, build_example(EXAMPLES[0]), instantiate_from_fixture(FIXTURES_DIR / "synthetic-demo-01.json")):
        back = import_musicxml(export_musicxml(p, p.versions[0]), "rt.musicxml", 0, "rt")
        sig = lambda q: [(e.kind, e.onset_q, e.duration_q, e.sounding_midi,  # noqa: E731
                          (e.written_pitch.step, e.written_pitch.alter) if e.written_pitch else None) for e in melody(q)]
        assert sig(back) == sig(p), p.project_id
        assert [(m.span.start, m.span.end) for m in back.passage.measure_map] == \
            [(m.span.start, m.span.end) for m in p.passage.measure_map]
        csig = lambda q: [(c.span.start, c.value and c.value["symbol"]) for c in q.versions[0].contexts if c.kind == "chord"]  # noqa: E731
        assert csig(back) == csig(p)


def test_second_passage_workflow():
    p = build_example(EXAMPLES[0])
    a = analyze_version(p, p.versions[0])
    assert a["validation"]["ok"]
    for x, y in (("1", "5"), ("2", "6"), ("3", "7")):
        assert obs(a, f"obs-cmp-bar{x}-bar{y}")["value"]["classification"] == "exact_repeat"
    assert obs(a, "obs-cmp-bar4-bar8")["value"]["transposition_semitones"] == -2
    assert [x["ending_proposal"] for x in a["proposals"]] == ["open_ending", "arrival_supported"]
    assert all(s["status"] == "current" for s in a["interpretation_status"].values())
    assert p.versions[0].narratives[0].origin == "assistant_authored"
    # the same A/B operation on an imported mid-bar chord region
    b = apply_replace_harmony(p, "A", {"start": "30", "end": "32"}, {"symbol": "A7"})
    p.versions.append(b)
    sb = analyze_version(p, b)["interpretation_status"]
    assert sb["gesture-2"]["status"] == "needs_review" and sb["gesture-1"]["status"] == "current"


def test_import_api(tmp_path):
    client = TestClient(create_app(ProjectStore(tmp_path)))
    assert {x["project_id"] for x in client.get("/api/projects").json()} == {"synthetic-demo-01", "ode-to-joy-8"}
    data = base64.b64encode(FEATURES.read_bytes()).decode()
    r = client.post("/api/import", json={"filename": "import-features.musicxml", "data_base64": data})
    assert r.status_code == 200 and len(r.json()["parts"]) == 2
    r = client.post("/api/import", json={"filename": "import-features.musicxml", "data_base64": data, "part_index": 0})
    assert r.status_code == 200 and r.json()["project"]["project_id"] == "import-features"
    r = client.post("/api/import", json={"filename": "evil.exe", "data_base64": data, "part_index": 0})
    assert r.status_code == 422
    bad = base64.b64encode(b'<?xml version="1.0"?><!DOCTYPE x [<!ENTITY e SYSTEM "file:///etc/passwd">]><x>&e;</x>').decode()
    assert client.post("/api/import", json={"filename": "x.musicxml", "data_base64": bad}).status_code == 422
    r = client.get("/api/projects/ode-to-joy-8/export.musicxml")
    assert r.status_code == 200 and b"<score-partwise" in r.content
