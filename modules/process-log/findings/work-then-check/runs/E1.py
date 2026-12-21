"""Parse a human-readable duration string into a whole number of seconds."""

import math
import re
from fractions import Fraction

_NUMBER = r"[0-9]+(?:\.[0-9]+)?"
_PART_RE = re.compile(rf"({_NUMBER})([dhms])", re.IGNORECASE)
_PARTS_RE = re.compile(rf"(?:{_NUMBER}[dhms]\s*)+", re.IGNORECASE)
_BARE_RE = re.compile(_NUMBER)
_SECONDS_PER_UNIT = {"d": 86400, "h": 3600, "m": 60, "s": 1}


def parse_duration(s: str) -> int:
    if not isinstance(s, str):
        raise ValueError(f"duration must be a string, got {type(s).__name__}")
    text = s.strip()
    if not text:
        raise ValueError("empty duration")

    if _BARE_RE.fullmatch(text):
        # A bare number with no unit means seconds.
        total = Fraction(text)
    elif _PARTS_RE.fullmatch(text):
        total = Fraction(0)
        seen = set()
        for number, unit in _PART_RE.findall(text):
            unit = unit.lower()
            if unit in seen:
                raise ValueError(f"unit {unit!r} appears more than once in {s!r}")
            seen.add(unit)
            total += Fraction(number) * _SECONDS_PER_UNIT[unit]
    else:
        raise ValueError(f"malformed duration: {s!r}")

    # Exact arithmetic, rounding half up to the nearest whole second.
    return math.floor(total + Fraction(1, 2))
