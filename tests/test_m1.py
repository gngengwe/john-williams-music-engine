"""M1 checks from handoff §13.1 — musical invariants and user-visible risks.

Expected values below are typed independently from the handoff table rather
than read back from the fixture builder.
"""

from __future__ import annotations

from fractions import Fraction

import pytest
from fastapi.testclient import TestClient

from engine.analysis import analyze_version, compare_versions
from engine.api import create_app
from engine.edits import EditError, apply_ops
from engine.storage import FIXTURES_DIR, ConflictError, ProjectStore, instantiate_from_fixture
from engine.variations import VariationError, apply_replace_harmony

FIXTURE = FIXTURES_DIR / "synthetic-demo-01.json"

EXPECTED_MELODY = [  # (bar, name, midi, duration_q) — handoff §6.1
    (1, "C4", 60, 1), (1, "E4", 64, 1), (1, "G4", 67, 2),
    (2, "A4", 69, 1), (2, "G4", 67, 1), (2, "D4", 62, 2),
    (3, "C4", 60, 1), (3, "E4", 64, 1), (3, "G4", 67, 2),
    (4, "A4", 69, 1), (4, "G4", 67, 1), (4, "D4", 62, 1), (4, "B3", 59, 1),
    (5, "F4", 65, 1), (5, "A4", 69, 1), (5, "C5", 72, 2),
    (6, "E5", 76, 1), (6, "D5", 74, 1), (6, "A4", 69, 2),
    (7, "D5", 74, 1), (7, "C5", 72, 1), (7, "B4", 71, 1), (7, "D5", 74, 1),
    (8, "C5", 72, 4),
]


@pytest.fixture
def project():
    return instantiate_from_fixture(FIXTURE)


def obs(analysis, oid):
    return next(o for o in analysis["observations"] if o["id"] == oid)


def with_b(project):
    b = apply_replace_harmony(project, "A", {"start": "28", "end": "32"}, {"symbol": "G7"})
    project.versions.append(b)
    return b


# --- fixture timing and content ---------------------------------------------

def test_fixture_timing_and_content(project):
    a = project.version("A")
    mel = sorted((e for e in a.events if e.part_id == "melody"), key=lambda e: Fraction(e.onset_q))
    assert len(mel) == 24
    assert [(int(e.source_locator.measure_label), e.sounding_midi, Fraction(e.duration_q)) for e in mel] == \
        [(bar, midi, Fraction(d)) for bar, _, midi, d in EXPECTED_MELODY]
    end = max(Fraction(e.onset_q) + Fraction(e.duration_q) for e in a.events)
    assert end == 32 and project.passage.length_q == "32"
    assert float(end * 60 / Fraction(project.passage.tempo_qpm)) == 20.0
    s = obs(analyze_version(project, a), "obs-passage-summary")["value"]
    assert (s["lowest"], s["highest"], s["range_semitones"]) == ("B3", "E5", 17)
    # every bar is filled and onsets are contiguous
    t = Fraction(0)
    for e in mel:
        assert Fraction(e.onset_q) == t
        t += Fraction(e.duration_q)
    # seeded phrases: [0,8) [8,16) [16,24) [24,32), labelled as fixture-seeded
    assert [(p.span.start, p.span.end, p.boundary_origin) for p in a.phrases] == \
        [("0", "8", "fixture_defined"), ("8", "16", "fixture_defined"),
         ("16", "24", "fixture_defined"), ("24", "32", "fixture_defined")]


def test_exact_musical_relationships(project):
    ana = analyze_version(project, project.version("A"))
    r13 = obs(ana, "obs-cmp-bar1-bar3")
    assert r13["value"]["classification"] == "exact_repeat" and r13["origin"] == "computed"
    r15 = obs(ana, "obs-cmp-bar1-bar5")
    assert r15["value"]["classification"] == "transposition"
    assert r15["value"]["transposition_semitones"] == 5 and r15["value"]["durations_equal"]
    assert r15["evidence_event_ids"] == ["m1n1", "m1n2", "m1n3", "m5n1", "m5n2", "m5n3"]
    # Engine-found (not stated in the handoff table): bar 6 = bar 2 + 7 semitones.
    r26 = obs(ana, "obs-cmp-bar2-bar6")
    assert r26["value"]["classification"] == "transposition" and r26["value"]["transposition_semitones"] == 7
    r24 = obs(ana, "obs-cmp-bar2-bar4")
    assert r24["value"]["classification"] == "changed_ending" and r24["value"]["shared_exact_prefix"] == 2


def test_handoff_interpretation_boundaries(project):
    """§6.3: chord membership ≠ arrival; B3→F4 is not a leading-tone resolution;
    A4 / E5 are outside the supplied chords; C5 in bar 7 is a passing candidate."""
    ana = analyze_version(project, project.version("A"))
    b3 = obs(ana, "obs-chordpos-m4n4@chord-bar4")["value"]
    assert b3["in_chord_pitch_set"] and obs(ana, "obs-degree-m4n4")["value"]["label"] == "7"
    lt = obs(ana, "obs-degree7-continuation-m4n4")["value"]
    assert lt["interval_semitones"] == 6 and not lt["resolves_up_by_semitone_to_degree_1"]
    for oid in ("obs-chordpos-m2n1@chord-bar2", "obs-chordpos-m4n1@chord-bar4", "obs-chordpos-m6n1@chord-bar6"):
        assert obs(ana, oid)["value"]["in_chord_pitch_set"] is False
        assert obs(ana, oid)["value"]["position_name"] == "2nd / 9th"
    pt = obs(ana, "obs-nct-m7n2")
    assert pt["value"]["candidate"] == "passing_tone_candidate" and pt["origin"] == "heuristic_proposal"
    assert "cadence" not in " ".join(o["type"] for o in ana["observations"])


# --- A/B comparison ------------------------------------------------------------

def test_key_versus_chord_relationship_and_audible_change(project):
    b = with_b(project)
    a = project.version("A")
    ana_a, ana_b = analyze_version(project, a), analyze_version(project, b)
    # final C stays degree 1 ...
    assert obs(ana_a, "obs-degree-m8n1")["fingerprint"] == obs(ana_b, "obs-degree-m8n1")["fingerprint"]
    assert obs(ana_b, "obs-degree-m8n1")["value"]["label"] == "1"
    # ... while its chord-relative classification changes
    pa, pb = obs(ana_a, "obs-chordpos-m8n1@chord-bar8")["value"], obs(ana_b, "obs-chordpos-m8n1@chord-bar8")["value"]
    assert (pa["position_name"], pa["in_chord_pitch_set"]) == ("root", True)
    assert (pb["position_name"], pb["in_chord_pitch_set"]) == ("4th / 11th", False)

    # melody-only rendering identical; accompaniment in bar 8 really changes
    def part(v, pid):
        return sorted((e.onset_q, e.duration_q, e.sounding_midi, e.velocity) for e in v.events if e.part_id == pid)
    assert part(a, "melody") == part(b, "melody")
    bar8 = lambda v: sorted(e.sounding_midi for e in v.events if e.part_id == "accompaniment" and e.onset_q == "28")  # noqa: E731
    assert bar8(a) == [48, 52, 55]          # C3 E3 G3
    assert bar8(b) == [43, 47, 50, 53]      # G2 B2 D3 F3
    rest = lambda v: sorted((e.onset_q, e.sounding_midi) for e in v.events if e.part_id == "accompaniment" and e.onset_q != "28")  # noqa: E731
    assert rest(a) == rest(b)
    assert all(c["passed"] for c in b.variation.constraint_results)
    chord8 = next(c for c in b.contexts if c.id == "chord-bar8")
    assert sorted(chord8.realized_event_ids) == sorted(b.variation.added_event_ids)
    assert chord8.history and chord8.history[0]["value"]["symbol"] == "C"

    cmp_ = compare_versions(project, a, b)
    assert cmp_["melody_identical"]
    assert cmp_["ending_table"]["a"]["rule_based_ending_proposal"] == "arrival_supported"
    assert cmp_["ending_table"]["b"]["rule_based_ending_proposal"] == "open_ending"


def test_dependency_handling_after_chord_edit(project):
    b = with_b(project)
    ana_a, ana_b = analyze_version(project, project.version("A")), analyze_version(project, b)
    assert all(s["status"] == "current" for s in ana_a["interpretation_status"].values())
    st = ana_b["interpretation_status"]
    assert st["gesture-4"]["status"] == "needs_review"
    assert set(st["gesture-4"]["changed_observation_ids"]) == {
        "obs-harmony-motion-bar7-bar8", "obs-phrase-ending-phrase-4", "obs-chordpos-m8n1@chord-bar8"}
    assert all(st[g]["status"] == "current" for g in ("gesture-1", "gesture-2", "gesture-3"))
    # absolute-pitch melody facts unaffected
    fa = {o["id"]: o["fingerprint"] for o in ana_a["observations"]}
    for o in ana_b["observations"]:
        if o["type"] in ("melodic_interval", "segment_comparison", "register_extreme", "phrase_register", "scale_degree"):
            assert fa[o["id"]] == o["fingerprint"], o["id"]
    # the alternative wording is offered, not applied
    g4 = next(i for i in b.interpretations if i.id == "gesture-4")
    assert g4.alternative_readings[0].suggested_clause_text.startswith("We are nearly there")
    assert b.narratives[0].clauses[3].text == "There—we’ve arrived."


def test_variation_rejects_bad_requests(project):
    with pytest.raises(VariationError):
        apply_replace_harmony(project, "A", {"start": "29", "end": "32"}, {"symbol": "G7"})
    with pytest.raises(VariationError):
        apply_replace_harmony(project, "A", {"start": "28", "end": "32"}, {"symbol": "C"})
    with pytest.raises(VariationError):
        apply_replace_harmony(project, "A", {"start": "28", "end": "32"}, {"symbol": "H7"})


# --- evidence integrity ----------------------------------------------------------

def test_evidence_integrity(project):
    b = with_b(project)
    for v in (project.version("A"), b):
        ana = analyze_version(project, v)
        assert ana["validation"]["ok"], ana["validation"]["errors"]
        by_obs = {o["id"]: o for o in ana["observations"]}
        events = {e.id for e in v.events}
        interps = {i.id: i for i in v.interpretations}
        phrases = {p.id for p in v.phrases}
        for narr in v.narratives:
            for cl in narr.clauses:
                for iid in cl.interpretation_ids:
                    it = interps[iid]
                    assert it.phrase_id in phrases
                    for oid in it.observation_ids:
                        assert oid in by_obs, (v.id, iid, oid)
                        assert set(by_obs[oid]["evidence_event_ids"]) <= events
        for c in ana["structural_account"]["clauses"]:
            assert c["observation_ids"] and all(o in by_obs for o in c["observation_ids"])
    # authored vs computed are never conflated
    a = project.version("A")
    assert all(i.origin == "handoff_authored" for i in a.interpretations)
    assert all(o["origin"] in ("computed", "heuristic_proposal") for o in analyze_version(project, a)["observations"])


# --- unknown context ----------------------------------------------------------------

def test_unknown_key_produces_no_invented_certainty(project):
    apply_ops(project, "A", [{"op": "set_key", "unknown": True}])
    ana = analyze_version(project, project.version("A"))
    assert not [o for o in ana["observations"] if o["type"] in ("scale_degree", "roman_numeral", "harmony_motion")]
    assert any(u["analysis"] == "scale_degree" for u in ana["unavailable"])
    assert all(p["ending_proposal"] == "unknown" for p in ana["proposals"])
    # gestures citing key-dependent evidence go stale; key-free ones do not
    st = ana["interpretation_status"]
    assert st["gesture-2"]["status"] == st["gesture-4"]["status"] == "needs_review"
    assert st["gesture-1"]["status"] == st["gesture-3"]["status"] == "current"


# --- editing and persistence -----------------------------------------------------------

def test_edits_survive_save_and_reload(tmp_path):
    store = ProjectStore(tmp_path)
    p = store.ensure_demo()
    assert p.revision == 0

    apply_ops(p, "A", [{"op": "edit_clause", "narrative_id": "reading-demo-a", "clause_id": "c2",
                        "text": "You know this one — but the ending slips away."}])
    store.commit(p, 0, "edit", "clause")
    p = store.load("synthetic-demo-01")
    apply_ops(p, "A", [{"op": "set_phrase_boundaries", "boundaries": ["8", "18", "24"]},
                       {"op": "set_key", "tonic": "C", "mode": "major"},
                       {"op": "add_narrative", "from_narrative_id": "reading-demo-a", "title": "George's reading"}])
    store.commit(p, 1, "edit", "boundaries+reading")
    p = store.load("synthetic-demo-01")
    p.versions.append(apply_replace_harmony(p, "A", {"start": "28", "end": "32"}, {"symbol": "G7"}))
    store.commit(p, 2, "variation", "B")

    fresh = ProjectStore(tmp_path).load("synthetic-demo-01")   # new store == reload from disk
    a = fresh.version("A")
    c2 = a.narratives[0].clauses[1]
    assert c2.text == "You know this one — but the ending slips away."
    assert c2.origin == "user_authored" and [h.origin for h in c2.history] == ["handoff_authored", "user_authored"]
    assert [(ph.span.start, ph.span.end) for ph in a.phrases] == [("0", "8"), ("8", "18"), ("18", "24"), ("24", "32")]
    assert a.phrases[1].boundary_origin == "user_authored" and a.phrases[1].label == "Bar 3 – Bar 5 beat 3"
    assert a.active_narrative_id == "reading-user-1"
    assert len(a.narratives) == 2 and a.narratives[1].origin == "user_authored"
    assert fresh.revision == 3 and [v.id for v in fresh.versions] == ["A", "B"]
    # B inherited the user's edited wording rather than erasing it
    assert fresh.version("B").narratives[0].clauses[1].text.startswith("You know this one")
    assert [h["revision"] for h in store.history("synthetic-demo-01")] == [0, 1, 2, 3]
    assert store.load_revision("synthetic-demo-01", 0).version("A").narratives[0].clauses[1].origin == "handoff_authored"
    assert not list((tmp_path / "projects" / "synthetic-demo-01").rglob("*.tmp"))

    with pytest.raises(ConflictError):
        store.commit(fresh, 1, "edit", "stale base")


def test_boundary_edit_marks_dependent_interpretations(project):
    apply_ops(project, "A", [{"op": "set_phrase_boundaries", "boundaries": ["8", "18", "24"]}])
    st = analyze_version(project, project.version("A"))["interpretation_status"]
    assert st["gesture-3"]["status"] == "needs_review"        # its phrase register changed
    assert "obs-phrase-register-phrase-3" in st["gesture-3"]["changed_observation_ids"]
    assert st["gesture-1"]["status"] == "current"


def test_mark_reviewed_clears_staleness_without_changing_text(project):
    b = with_b(project)
    apply_ops(project, "B", [{"op": "mark_reviewed", "interpretation_id": "gesture-4"}])
    st = analyze_version(project, b)["interpretation_status"]["gesture-4"]
    assert st["status"] == "current" and st["review_status"] == "reviewed"
    assert b.narratives[0].clauses[3].text == "There—we’ve arrived."


def test_invalid_edits_are_rejected(project):
    for op in ({"op": "edit_clause", "narrative_id": "reading-demo-a", "clause_id": "c1", "text": "  "},
               {"op": "set_phrase_boundaries", "boundaries": ["8", "8", "24"]},
               {"op": "set_phrase_boundaries", "boundaries": ["8", "24"]},
               {"op": "set_key", "tonic": "X", "mode": "major"},
               {"op": "nonsense"}):
        with pytest.raises(EditError):
            apply_ops(project, "A", [op])


# --- local API -----------------------------------------------------------------

def test_api_round_trip(tmp_path):
    client = TestClient(create_app(ProjectStore(tmp_path)))
    r = client.get("/api/projects/synthetic-demo-01")
    assert r.status_code == 200 and r.json()["project"]["revision"] == 0
    r = client.post("/api/projects/synthetic-demo-01/variations", json={
        "base_revision": 0, "source_version_id": "A", "operation": "replace_harmony",
        "span_q": {"start": "28", "end": "32"}, "replacement": {"symbol": "G7"}})
    assert r.status_code == 200, r.text
    body = r.json()
    assert body["comparisons"]["B"]["interpretations_needing_review_in_b"] == ["gesture-4"]
    r = client.post("/api/projects/synthetic-demo-01/edits", json={
        "base_revision": 0, "version_id": "A", "ops": [{"op": "set_active_version", "target_version_id": "B"}]})
    assert r.status_code == 409
    r = client.post("/api/projects/synthetic-demo-01/edits", json={
        "base_revision": 1, "version_id": "B",
        "ops": [{"op": "edit_clause", "narrative_id": "reading-demo-a", "clause_id": "c4",
                 "text": "We are nearly there, but I still have something to say."}]})
    assert r.status_code == 200
    assert r.json()["project"]["versions"][1]["narratives"][0]["clauses"][3]["origin"] == "user_authored"
    r = client.post("/api/projects/synthetic-demo-01/edits", json={
        "base_revision": 2, "version_id": "A", "ops": [{"op": "set_key", "tonic": "Q", "mode": "major"}]})
    assert r.status_code == 422 and r.json()["detail"]["field"] == "ops[0].tonic"
    assert client.get("/api/projects/../etc").status_code == 404
    r = client.get("/api/projects/synthetic-demo-01/export")
    assert r.status_code == 200 and r.json()["project"]["revision"] == 2
    r = client.post("/api/projects/synthetic-demo-01/revert", json={"base_revision": 2, "to_revision": 0})
    assert r.status_code == 200 and len(r.json()["project"]["versions"]) == 1 and r.json()["project"]["revision"] == 3
