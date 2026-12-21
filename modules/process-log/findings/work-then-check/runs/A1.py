"""Parse human-readable durations into a whole number of seconds.

Supported forms (see /tmp/wc/task1.txt for the full requirements):
    "1h30m", "30m1h", "2m5s", "1d", " 1h 30m ", "1H30M", "1.5h", "90"

Only the standard library is used.
"""

import re
from decimal import Decimal, ROUND_HALF_UP

__all__ = ["parse_duration"]

# Seconds per unit, keyed by lower-case unit letter.
_UNIT_SECONDS = {
    "d": Decimal(86400),
    "h": Decimal(3600),
    "m": Decimal(60),
    "s": Decimal(1),
}

# A non-negative number: "12", "1.5", ".5". No sign, no trailing dot, no "1..5".
_NUMBER_RE = re.compile(r"(?:[0-9]+(?:\.[0-9]+)?|\.[0-9]+)")

# A single unit letter, case-insensitive.
_UNIT_RE = re.compile(r"[dhmsDHMS]")

# Whitespace (including Unicode whitespace) is allowed around parts.
_WS_RE = re.compile(r"\s*")


def parse_duration(s: str) -> int:
    """Return the number of seconds described by ``s``.

    Parts may be combined in any order, each unit may appear at most once,
    values may be decimals, and the total is rounded half-up to the nearest
    whole second. A bare number with no unit means seconds, but it cannot be
    mixed with unit parts.

    Raises:
        TypeError: if ``s`` is not a string.
        ValueError: if ``s`` is empty, negative, or otherwise malformed.
    """
    if not isinstance(s, str):
        raise TypeError(f"parse_duration expects str, not {type(s).__name__}")

    text = s.strip()
    if not text:
        raise ValueError("empty duration")

    # Tokenise into (number, unit-or-None) pairs.
    tokens = []  # list of (Decimal value, lower-case unit or None)
    pos = 0
    end = len(text)
    while pos < end:
        pos = _WS_RE.match(text, pos).end()
        if pos >= end:
            break

        num_match = _NUMBER_RE.match(text, pos)
        if num_match is None:
            raise ValueError(f"malformed duration {s!r} at position {pos}")
        value = Decimal(num_match.group(0))
        pos = num_match.end()

        # Optional whitespace between a number and its unit.
        pos = _WS_RE.match(text, pos).end()
        unit_match = _UNIT_RE.match(text, pos)
        if unit_match is not None:
            unit = unit_match.group(0).lower()
            pos = unit_match.end()
            tokens.append((value, unit))
        else:
            tokens.append((value, None))

    if not tokens:
        raise ValueError("empty duration")

    # A unit-less number is only valid as the whole input: plain seconds.
    if any(unit is None for _, unit in tokens):
        if len(tokens) == 1:
            total = tokens[0][0]
        else:
            raise ValueError(f"bare number cannot be mixed with unit parts: {s!r}")
    else:
        seen = set()
        total = Decimal(0)
        for value, unit in tokens:
            if unit in seen:
                raise ValueError(f"unit {unit!r} appears more than once: {s!r}")
            seen.add(unit)
            total += value * _UNIT_SECONDS[unit]

    return int(total.quantize(Decimal(1), rounding=ROUND_HALF_UP))
