"""Handoff §6.6 transposition invariance, and minor-key correctness."""

from __future__ import annotations

import re

import pytest

from engine.analysis import analyze_version
from engine.edits import apply_ops
from engine.storage import FIXTURES_DIR, instantiate_from_fixture
from engine.variations import apply_transpose

# Keys that carry absolute pitch identity; everything else is relational.
ABSOLUTE_KEYS = {"note", "from", "to", "notes", "pitches_a", "pitches_b", "lowest", "highest", "midi",
                 "last_note", "chord_symbol", "symbol", "final_chord", "from_symbol", "to_symbol", "key",
                 "chord_pitch_classes", "next", "chord_id", "differences"}


def relational(value):
    if isinstance(value, dict):
        return {k: relational(v) for k, v in value.items() if k not in ABSOLUTE_KEYS}
    if isinstance(value, list):
        return [relational(v) for v in value]
    return value


@pytest.fixture
def project():
    return instantiate_from_fixture(FIXTURES_DIR / "synthetic-demo-01.json")


@pytest.mark.parametrize("steps,semis,tonic", [(1, 2, "D"), (3, 5, "F"), (-2, -3, "A"), (3, 6, "F#"), (4, 6, "Gb")])
def test_transposition_preserves_relational_description(project, steps, semis, tonic):
    t = apply_transpose(project, "A", steps, semis)
    project.versions.append(t)
    a, b = analyze_version(project, project.version("A")), analyze_version(project, t)
    # absolute pitches change ...
    ma = sorted(e.sounding_midi for e in project.version("A").events)
    mb = sorted(e.sounding_midi for e in t.events)
    assert [x + semis for x in ma] == mb
    assert next(c for c in t.contexts if c.kind == "key").value["tonic"] == tonic
    # ... while every observation's relational content is identical, by ID
    oa = {o["id"]: o for o in a["observations"]}
    ob = {o["id"]: o for o in b["observations"]}
    assert oa.keys() == ob.keys()
    for oid in oa:
        assert relational(oa[oid]["value"]) == relational(ob[oid]["value"]), oid
    # proposals and the structural relations are equivalent
    names = lambda t: re.sub(r"(?<![A-Za-z])[A-G](#|b)*-?[0-9](?![0-9])", "<note>", t)  # noqa: E731
    strip = lambda ps: [(p["ending_proposal"], [(r["type"], r["target_phrase_id"], names(r["feature"])) for r in p["relations"]])  # noqa: E731
                        for p in ps]
    assert strip(a["proposals"]) == strip(b["proposals"])
    sa = [names(c["text"]) for c in a["structural_account"]["clauses"]]
    sb = [names(c["text"]) for c in b["structural_account"]["clauses"]]
    chord_names = lambda t: re.sub(r"(?<![A-Za-z])[A-G](#|b)*(maj7|m7|7|m)?(?![A-Za-z])", "<chord>", t)  # noqa: E731
    assert [chord_names(x) for x in sa] == [chord_names(x) for x in sb]
    # spelled transposition keeps letter-name relationships (no enharmonic drift)
    deg_a = [r["degree"] for r in a["note_table"]]
    assert deg_a == [r["degree"] for r in b["note_table"]]


def test_minor_key_leading_tone(project):
    """In A minor, G# is the leading tone (#7); G natural is the subtonic, not a leading tone."""
    apply_ops(project, "A", [{"op": "set_key", "tonic": "A", "mode": "minor"}])
    ana = analyze_version(project, project.version("A"))
    # the fixture has G4 (subtonic in A minor) and no G#: no leading-tone observations
    assert not [o for o in ana["observations"] if o["type"] == "degree7_continuation"]
    g = next(r for r in ana["note_table"] if r["name"] == "G4")
    assert g["degree"] == "7" and g["solfege"] is None   # solfège only for major (documented convention)
    roman = {o["value"]["symbol"]: o["value"]["roman"] for o in ana["observations"] if o["type"] == "roman_numeral"}
    assert roman["G7"] == "VII7" and roman["Dm7"] == "iv7" and roman["C"] == "III"
    # transposing to E (up a 4th... down a 5th) introduces G# as a leading tone in a minor key
    t = apply_transpose(project, "A", 2, 4)          # up a major 3rd: B3 -> D#4, key A minor -> C# minor
    project.versions.append(t)
    tb = analyze_version(project, t)
    lts = [o for o in tb["observations"] if o["type"] == "degree7_continuation"]
    assert lts == []  # G4 -> B4 (subtonic of C# minor), still not a leading tone
