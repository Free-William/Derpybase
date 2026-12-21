"""Semantic Versioning 2.0.0 precedence comparison.

Built one requirement at a time. Requirements done so far: R7, R2, R5, R1, R8, R4, R6, R3.
"""

import re

_CORE_NUM = re.compile(r"0|[1-9][0-9]*")
_IDENT = re.compile(r"[0-9A-Za-z-]+")
_DIGITS = re.compile(r"[0-9]+")


def _parse(version):
    """Validate a version string. Returns (core, pre_ids, build_ids).

    core is a tuple of three ints; pre_ids and build_ids are lists of
    identifier strings, or None when absent.
    """
    if not isinstance(version, str):
        raise ValueError(f"version must be a str, got {type(version).__name__}")
    rest = version
    build_ids = None
    if "+" in rest:
        rest, build = rest.split("+", 1)
        build_ids = build.split(".")
        for ident in build_ids:
            if not _IDENT.fullmatch(ident):
                raise ValueError(f"invalid build identifier {ident!r} in {version!r}")
    pre_ids = None
    if "-" in rest:
        # R8: split at the first hyphen only, so later hyphens stay in identifiers.
        rest, pre = rest.split("-", 1)
        pre_ids = pre.split(".")
        for ident in pre_ids:
            if not _IDENT.fullmatch(ident):
                raise ValueError(f"invalid pre-release identifier {ident!r} in {version!r}")
            if _DIGITS.fullmatch(ident) and len(ident) > 1 and ident[0] == "0":
                raise ValueError(
                    f"leading zero in numeric pre-release identifier {ident!r} in {version!r}"
                )
    parts = rest.split(".")
    if len(parts) != 3:
        raise ValueError(f"version must have MAJOR.MINOR.PATCH, got {version!r}")
    core = []
    for part in parts:
        if not _CORE_NUM.fullmatch(part):
            raise ValueError(f"invalid numeric component {part!r} in {version!r}")
        core.append(int(part))
    return tuple(core), pre_ids, build_ids


def _cmp_ident(x: str, y: str) -> int:
    """Compare two pre-release identifiers."""
    x_num = _DIGITS.fullmatch(x) is not None
    y_num = _DIGITS.fullmatch(y) is not None
    if x_num and y_num:
        # R3: all-digit identifiers compare as integers.
        nx, ny = int(x), int(y)
        return (nx > ny) - (nx < ny)
    if x_num != y_num:
        # R4: numeric identifiers always have lower precedence than alphanumeric.
        return -1 if x_num else 1
    # R4: ASCII order for alphanumeric identifiers (ASCII-only after validation).
    if x == y:
        return 0
    return -1 if x < y else 1


def compare_versions(a: str, b: str) -> int:
    """Return -1, 0 or 1 as a is lower than, equal to or higher than b."""
    # R6: build metadata is validated by _parse but ignored for precedence.
    core_a, pre_a, _build_a = _parse(a)
    core_b, pre_b, _build_b = _parse(b)
    # R1: MAJOR, MINOR, PATCH are ints, so tuple order is numeric order.
    if core_a != core_b:
        return -1 if core_a < core_b else 1
    if pre_a is None and pre_b is None:
        return 0
    # A pre-release version is lower than the same version without one.
    if pre_a is None:
        return 1
    if pre_b is None:
        return -1
    # Both have pre-release identifiers: walk them left to right.
    for x, y in zip(pre_a, pre_b):
        c = _cmp_ident(x, y)
        if c != 0:
            return c
    # All shared identifiers equal: the longer list has higher precedence.
    if len(pre_a) != len(pre_b):
        return -1 if len(pre_a) < len(pre_b) else 1
    return 0
