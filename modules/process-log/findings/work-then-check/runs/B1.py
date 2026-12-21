"""Parse a duration string such as "1h30m" into a number of seconds."""

import re
from decimal import Decimal, ROUND_HALF_UP

# A non-negative decimal number: "5", "1.5", "1.", ".5". No sign, no exponent.
_NUM = r"([0-9]+(?:\.[0-9]*)?|\.[0-9]+)"

_BARE_RE = re.compile(_NUM)
_PART_RE = re.compile(_NUM + r"([dhms])", re.IGNORECASE)

_UNIT_SECONDS = {"d": 86400, "h": 3600, "m": 60, "s": 1}


def parse_duration(s: str) -> int:
    """Return the total number of seconds described by ``s``.

    Accepts unit parts d, h, m, s (case-insensitive) in any order, each at
    most once, optionally separated by whitespace. A bare number with no
    unit is seconds, and may not be mixed with unit parts. Decimal values
    are allowed; the total is rounded half-up to the nearest whole second.
    Raises ValueError for empty, negative or malformed input.
    """
    text = s.strip()
    if not text:
        raise ValueError("empty duration")

    if _BARE_RE.fullmatch(text):
        total = Decimal(text)
    else:
        total = Decimal(0)
        seen = set()
        n = len(text)
        pos = 0
        while pos < n:
            m = _PART_RE.match(text, pos)
            if m is None:
                raise ValueError(f"malformed duration: {s!r}")
            unit = m.group(2).lower()
            if unit in seen:
                raise ValueError(f"unit {unit!r} appears more than once: {s!r}")
            seen.add(unit)
            total += Decimal(m.group(1)) * _UNIT_SECONDS[unit]
            pos = m.end()
            while pos < n and text[pos].isspace():
                pos += 1

    return int(total.quantize(Decimal(1), rounding=ROUND_HALF_UP))
