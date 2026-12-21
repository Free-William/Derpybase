"""Semantic Versioning 2.0.0 precedence comparison.

Provides compare_versions(a, b) -> -1 | 0 | 1.
"""

import re

_NUMERIC_CORE = r"(0|[1-9][0-9]*)"
_IDENT_CHARS = r"[0-9A-Za-z-]+"

_VERSION_RE = re.compile(
    r"(?P<major>" + _NUMERIC_CORE + r")\."
    r"(?P<minor>" + _NUMERIC_CORE + r")\."
    r"(?P<patch>" + _NUMERIC_CORE + r")"
    r"(?:-(?P<pre>" + _IDENT_CHARS + r"(?:\." + _IDENT_CHARS + r")*))?"
    r"(?:\+(?P<build>" + _IDENT_CHARS + r"(?:\." + _IDENT_CHARS + r")*))?"
)


def _parse(version: str):
    """Return (core_tuple, pre_identifiers_or_None). Raises ValueError if invalid."""
    if not isinstance(version, str):
        raise ValueError(f"version must be a str, got {type(version).__name__}")
    m = _VERSION_RE.fullmatch(version)
    if m is None:
        raise ValueError(f"invalid semantic version: {version!r}")

    core = (int(m.group("major")), int(m.group("minor")), int(m.group("patch")))

    pre = m.group("pre")
    pre_ids = None
    if pre is not None:
        pre_ids = pre.split(".")
        for ident in pre_ids:
            # Numeric pre-release identifiers must not have leading zeros.
            if ident.isdigit() and len(ident) > 1 and ident[0] == "0":
                raise ValueError(
                    f"numeric pre-release identifier has leading zero: {version!r}"
                )
    # Build metadata (group "build") is validated by the regex and ignored for precedence.
    return core, pre_ids


def _compare_identifier(x: str, y: str) -> int:
    x_num = x.isdigit()
    y_num = y.isdigit()
    if x_num and y_num:
        xi, yi = int(x), int(y)
        return (xi > yi) - (xi < yi)
    if x_num != y_num:
        # Numeric identifiers always have lower precedence than alphanumeric ones.
        return -1 if x_num else 1
    # Both alphanumeric: ASCII lexical comparison.
    return (x > y) - (x < y)


def compare_versions(a: str, b: str) -> int:
    """Compare two SemVer 2.0.0 strings by precedence.

    Returns -1 if a < b, 0 if a and b have equal precedence, 1 if a > b.
    Build metadata is ignored. Raises ValueError for invalid versions.
    """
    core_a, pre_a = _parse(a)
    core_b, pre_b = _parse(b)

    if core_a != core_b:
        return -1 if core_a < core_b else 1

    # Same core version: a version without pre-release has higher precedence.
    if pre_a is None and pre_b is None:
        return 0
    if pre_a is None:
        return 1
    if pre_b is None:
        return -1

    for x, y in zip(pre_a, pre_b):
        c = _compare_identifier(x, y)
        if c != 0:
            return c

    # All shared identifiers equal: more identifiers means greater precedence.
    if len(pre_a) == len(pre_b):
        return 0
    return -1 if len(pre_a) < len(pre_b) else 1
