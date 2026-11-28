"""Williams catalog, private-source guard, comparison set, and profiles."""

from __future__ import annotations

import json
import re

import pytest
from fastapi.testclient import TestClient

from engine.api import create_app
from engine.catalog import NotPublishable, assert_publishable, build_comparison, catalog_status, is_publishable, load_catalog
from engine.importers.musicxml import import_musicxml
from engine.profiles import METRIC_DEFINITIONS, passage_profile
from engine.snapshot import build_snapshot
from engine.storage import EXAMPLES, FIXTURES_DIR, ProjectStore, build_example, instantiate_from_fixture

FEATURES = FIXTURES_DIR / "musicxml" / "import-features.musicxml"


def test_committed_material_is_publishable_and_not_williams():
    """Guard for the public repo: bundled passages must be redistributable,
    and no committed score may carry a Williams composer credit."""
    for p in [instantiate_from_fixture(FIXTURES_DIR / "synthetic-demo-01.json")] + [build_example(e) for e in EXAMPLES]:
        assert is_publishable(p), p.project_id
        assert "williams" not in " ".join(s.composer_attribution.lower().replace("not john williams", "")
                                          for s in p.sources), p.project_id
    for f in list((FIXTURES_DIR / "musicxml").glob("*.musicxml")) + list((FIXTURES_DIR / "musicxml").glob("*.mxl")):
        creators = re.findall(r"<creator[^>]*>(.*?)</creator>", f.read_text(encoding="utf-8", errors="ignore"))
        assert not any("williams" in c.lower() for c in creators), f.name


def test_catalog_has_titles_not_notes():
    cat = load_catalog()
    assert len(cat["williams"]) >= 10
    assert [t["id"] for t in sorted(cat["williams"], key=lambda t: t["priority"])][:3] == \
        ["jw-close-encounters-signal", "jw-raiders-march", "jw-hedwigs-theme"]      # handoff order kept first
    forbidden = {"notes", "pitches", "midi", "events", "melody", "intervals"}
    for t in cat["williams"]:
        assert not (forbidden & set(t)), t["id"]
        assert t["supply"] and t["purpose"]
    raw = (FIXTURES_DIR / "catalog.json").read_text(encoding="utf-8")
    assert not re.search(r"\b[A-G][#b]?[0-9]\b", raw), "catalog must not contain note names with octaves"


def test_williams_import_is_private_by_default():
    p = import_musicxml(FEATURES.read_bytes(), FEATURES.name, 0, "jw-test", catalog_id="jw-raiders-march",
                        redistribution="not_allowed")
    assert not is_publishable(p)
    with pytest.raises(NotPublishable):
        assert_publishable(p)
    q = import_musicxml(FEATURES.read_bytes(), FEATURES.name, 0, "plain")
    assert q.sources[0].usage["redistribution"] == "unknown" and not is_publishable(q)
    snap = build_snapshot()                                   # hosted snapshot only carries the publishable demo
    assert snap["initial"]["project"]["sources"][0]["usage"]["redistribution"] == "allowed"


def test_measure_range_import():
    p = import_musicxml(FEATURES.read_bytes(), FEATURES.name, 0, "r", measure_range=(1, 2))
    assert [(m.label, m.span.start, m.span.end) for m in p.passage.measure_map] == [("1", "0", "3"), ("2", "3", "6")]
    mel = [(e.onset_q, e.duration_q, e.sounding_midi) for e in p.versions[0].events if e.part_id == "melody"]
    assert mel[0] == ("0", "1", 67) and mel[-1] == ("5", "1", 67)
    assert [(c.span.start, c.value["symbol"]) for c in p.versions[0].contexts if c.kind == "chord"] == \
        [("0", "G"), ("3", "D7"), ("5", "G")]
    assert p.sources[0].selected_measures == "1–2"
    meter = next(c for c in p.versions[0].contexts if c.kind == "meter")
    assert meter.value == {"numerator": 3, "denominator": 4}             # context carried in from before the span


def test_comparison_set_builds_privately(tmp_path):
    store = ProjectStore(tmp_path)
    p = build_comparison(store, "cmp-foster-jeanie")
    assert [m.label for m in p.passage.measure_map] == [str(i) for i in range(1, 9)]
    assert not is_publishable(p) and p.sources[0].catalog_id == "cmp-foster-jeanie"
    assert "Not John Williams music" in p.notes[0]
    assert any(c.kind == "chord" and c.value for c in p.versions[0].contexts)   # the lead sheet has chord symbols
    st = catalog_status(store)
    assert next(t for t in st["comparison"] if t["id"] == "cmp-foster-jeanie")["status"] == "imported"
    assert all(t["status"] == "source_needed" for t in st["williams"])


def test_profiles_are_defined_and_computed():
    p = build_example(EXAMPLES[0])
    prof = passage_profile(p)
    assert set(prof["metrics"]) == set(METRIC_DEFINITIONS)
    m = prof["metrics"]
    assert m["notes"] == 30 and m["range_semitones"] == 7 and m["largest_leap"] == 2 and m["leap_share"] == 0
    assert m["bars_reusing_material"] == 0.5                      # bars 5, 6, 7, 8 reuse earlier bars
    assert m["phrase_endings"] == ["open_ending", "arrival_supported"]


def test_catalog_api(tmp_path):
    client = TestClient(create_app(ProjectStore(tmp_path)))
    cat = client.get("/api/catalog").json()
    assert {t["status"] for t in cat["williams"]} == {"source_needed"}
    r = client.post("/api/catalog/cmp-johnson-lift-every-voice/build")
    assert r.status_code == 200 and r.json()["project"]["sources"][0]["usage"]["redistribution"] == "unknown"
    assert client.post("/api/catalog/jw-raiders-march/build").status_code == 404     # Williams targets cannot be "built"
    prof = client.get("/api/profiles").json()
    assert {r["project_id"] for r in prof["rows"]} >= {"synthetic-demo-01", "ode-to-joy-8", "cmp-johnson-lift-every-voice"}
    assert "not evidence of a composer's style" in prof["caveat"]
    assert json.dumps(cat).count('"projects": []') >= 10
