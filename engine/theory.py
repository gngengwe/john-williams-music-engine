"""Small, exact pitch/interval/harmony helpers.

Everything here is deterministic arithmetic over spelled pitches and supplied
chord symbols. No key or chord is ever inferred in this module.
"""

from __future__ import annotations

from dataclasses import dataclass

STEPS = ["C", "D", "E", "F", "G", "A", "B"]
STEP_PC = {"C": 0, "D": 2, "E": 4, "F": 5, "G": 7, "A": 9, "B": 11}
MAJOR_SCALE = [0, 2, 4, 5, 7, 9, 11]
NATURAL_MINOR_SCALE = [0, 2, 3, 5, 7, 8, 10]

CHORD_INTERVALS = {
    "major": [0, 4, 7],
    "minor": [0, 3, 7],
    "diminished": [0, 3, 6],
    "augmented": [0, 4, 8],
    "dominant_seventh": [0, 4, 7, 10],
    "minor_seventh": [0, 3, 7, 10],
    "major_seventh": [0, 4, 7, 11],
    "half_diminished_seventh": [0, 3, 6, 10],
}

# Name of a pitch's position above a chord root, by semitones mod 12. Names
# for non-chord positions use "x / compound" wording so a 2 semitone position
# reads as "2nd / 9th" rather than asserting a voicing.
CHORD_POSITION_NAMES = {
    0: "root",
    1: "minor 2nd / flat 9th",
    2: "2nd / 9th",
    3: "minor 3rd",
    4: "major 3rd",
    5: "4th / 11th",
    6: "tritone / sharp 11th",
    7: "5th",
    8: "minor 6th / flat 13th",
    9: "6th / 13th",
    10: "minor 7th",
    11: "major 7th",
}

SOLFEGE_MAJOR = {1: "do", 2: "re", 3: "mi", 4: "fa", 5: "sol", 6: "la", 7: "ti"}


@dataclass(frozen=True)
class Spelled:
    step: str
    alter: int

    @property
    def pc(self) -> int:
        return (STEP_PC[self.step] + self.alter) % 12

    @property
    def name(self) -> str:
        return self.step + accidental(self.alter)


def accidental(alter: int) -> str:
    return {-2: "bb", -1: "b", 0: "", 1: "#", 2: "##"}.get(alter, f"({alter:+d})")


def parse_spelled(name: str) -> Spelled:
    if not name or name[0] not in STEP_PC:
        raise ValueError(f"cannot parse pitch class {name!r}")
    rest = name[1:]
    alter = {"": 0, "#": 1, "##": 2, "b": -1, "bb": -2}.get(rest)
    if alter is None:
        raise ValueError(f"cannot parse accidental in {name!r}")
    return Spelled(name[0], alter)


def note_name(step: str, alter: int, octave: int) -> str:
    return f"{step}{accidental(alter)}{octave}"


def midi_to_default_spelling(midi: int) -> tuple[str, int, int]:
    """Sharp-based spelling used only when no written pitch is supplied."""
    names = [("C", 0), ("C", 1), ("D", 0), ("D", 1), ("E", 0), ("F", 0),
             ("F", 1), ("G", 0), ("G", 1), ("A", 0), ("A", 1), ("B", 0)]
    step, alter = names[midi % 12]
    return step, alter, midi // 12 - 1


def chord_pitch_classes(root: str, quality: str) -> list[int]:
    r = parse_spelled(root).pc
    return [(r + i) % 12 for i in CHORD_INTERVALS[quality]]


def chord_position(midi: int, root: str, quality: str) -> dict:
    r = parse_spelled(root).pc
    semis = (midi - r) % 12
    members = [i % 12 for i in CHORD_INTERVALS[quality]]
    return {
        "semitones_above_root_mod12": semis,
        "position_name": CHORD_POSITION_NAMES[semis],
        "in_chord_pitch_set": semis in members,
    }


def scale_degree(step: str, alter: int, key_tonic: str, mode: str) -> dict:
    """Degree of a spelled pitch in a declared key, e.g. 1, 7, or b3."""
    tonic = parse_spelled(key_tonic)
    degree = (STEPS.index(step) - STEPS.index(tonic.step)) % 7 + 1
    scale = MAJOR_SCALE if mode == "major" else NATURAL_MINOR_SCALE
    expected_pc = (tonic.pc + scale[degree - 1]) % 12
    actual_pc = (STEP_PC[step] + alter) % 12
    diff = (actual_pc - expected_pc + 6) % 12 - 6  # -6..5
    label = {0: "", 1: "#", -1: "b", 2: "##", -2: "bb"}.get(diff, f"({diff:+d})") + str(degree)
    solfege = SOLFEGE_MAJOR.get(degree) if (mode == "major" and diff == 0) else None
    return {"degree": degree, "chromatic_alteration": diff, "label": label, "solfege_movable_do": solfege}


INTERVAL_NAMES = {1: "unison", 2: "2nd", 3: "3rd", 4: "4th", 5: "5th", 6: "6th", 7: "7th", 8: "octave"}
PERFECT_SIMPLE = {1: 0, 4: 5, 5: 7, 8: 12}
MAJOR_SIMPLE = {2: 2, 3: 4, 6: 9, 7: 11}


def spelled_interval(a: tuple[str, int, int], b: tuple[str, int, int]) -> dict:
    """Interval from spelled pitch a=(step, alter, octave) to b."""
    da = a[2] * 7 + STEPS.index(a[0])
    db = b[2] * 7 + STEPS.index(b[0])
    ma = (a[2] + 1) * 12 + STEP_PC[a[0]] + a[1]
    mb = (b[2] + 1) * 12 + STEP_PC[b[0]] + b[1]
    direction = "up" if mb > ma else "down" if mb < ma else "same"
    if (db - da) * (mb - ma) < 0:
        # Pathological spelling (e.g. B#3 -> C4); report semitones only.
        return {"semitones": mb - ma, "direction": direction, "name": None}
    steps = abs(db - da)
    semis = abs(mb - ma)
    octaves, simple_steps = divmod(steps, 7)
    number = simple_steps + 1
    simple_semis = semis - 12 * octaves
    if number in PERFECT_SIMPLE:
        diff = simple_semis - PERFECT_SIMPLE[number]
        quality = {0: "perfect", 1: "augmented", -1: "diminished"}.get(diff)
    else:
        diff = simple_semis - MAJOR_SIMPLE[number]
        quality = {0: "major", -1: "minor", 1: "augmented", -2: "diminished"}.get(diff)
    base = INTERVAL_NAMES[number]
    name = f"{quality} {base}" if quality else None
    if name and octaves:
        name += f" + {octaves} octave{'s' if octaves > 1 else ''}"
    return {"semitones": mb - ma, "direction": direction, "name": name}


ROMAN = ["I", "II", "III", "IV", "V", "VI", "VII"]


def roman_numeral(chord_root: str, quality: str, key_tonic: str, mode: str) -> str:
    """Roman-numeral label of a supplied chord relative to a declared key.

    This is a labelling computation. It does not establish harmonic function.
    """
    root = parse_spelled(chord_root)
    deg = scale_degree(root.step, root.alter, key_tonic, mode)
    numeral = ROMAN[deg["degree"] - 1]
    prefix = {0: "", 1: "#", -1: "b"}.get(deg["chromatic_alteration"], "?")
    lower = quality in ("minor", "minor_seventh", "diminished", "half_diminished_seventh")
    if lower:
        numeral = numeral.lower()
    suffix = {
        "major": "", "minor": "", "dominant_seventh": "7", "minor_seventh": "7",
        "major_seventh": "maj7", "diminished": "°", "half_diminished_seventh": "ø7",
        "augmented": "+",
    }[quality]
    return prefix + numeral + suffix
