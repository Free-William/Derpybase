"""Parse human-readable durations such as "1h30m" into seconds.

Standard library only (math, re, fractions).
"""
import math
import re
from fractions import Fraction

_UNITS = {'d': 86400, 'h': 3600, 'm': 60, 's': 1}
_NUMBER = re.compile(r'\d+(?:\.\d+)?|\.\d+')
_PART = re.compile(r'(\d+(?:\.\d+)?|\.\d+)([dhms])', re.IGNORECASE)


def parse_duration(s: str) -> int:
    """Return the duration in whole seconds (rounded to nearest, halves up)."""
    s = s.strip()
    if not s:
        raise ValueError("empty duration")
    # bare number (no unit) means seconds, and may not be mixed with unit parts
    if _NUMBER.fullmatch(s):
        return math.floor(Fraction(s) + Fraction(1, 2))
    total = Fraction(0)
    seen = set()
    pos = 0
    while pos < len(s):
        if s[pos].isspace():
            pos += 1
            continue
        m = _PART.match(s, pos)
        if not m:
            raise ValueError(f"malformed duration: {s!r}")
        unit = m.group(2).lower()
        if unit in seen:
            raise ValueError(f"unit repeated: {s!r}")
        seen.add(unit)
        total += Fraction(m.group(1)) * _UNITS[unit]
        pos = m.end()
    return math.floor(total + Fraction(1, 2))
