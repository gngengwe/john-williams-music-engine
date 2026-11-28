"""Exact quarter-note timing as rational strings ("0", "3/2", "1/3").

Floating-point seconds exist only in the browser playback adapter.
"""

from __future__ import annotations

import re
from fractions import Fraction

_RATIONAL_RE = re.compile(r"^-?\d+(/[1-9]\d*)?$")


def parse_q(value: str) -> Fraction:
    if not isinstance(value, str) or not _RATIONAL_RE.match(value):
        raise ValueError(f"not a rational quarter-note string: {value!r}")
    return Fraction(value)


def format_q(value: Fraction | int) -> str:
    f = Fraction(value)
    return str(f.numerator) if f.denominator == 1 else f"{f.numerator}/{f.denominator}"


def is_rational_string(value: str) -> bool:
    return isinstance(value, str) and bool(_RATIONAL_RE.match(value))
