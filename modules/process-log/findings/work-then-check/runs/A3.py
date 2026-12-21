"""Semantic Versioning 2.0.0 precedence comparison.

Provides compare_versions(a, b) -> -1 | 0 | 1 following the SemVer 2.0.0
precedence rules. Build metadata is validated but ignored for precedence.
"""

import re

_IDENT = r"[0-9A-Za-z-]+"
_DOTTED = _IDENT + r"(?:\." + _IDENT + r")*"

# MAJOR.MINOR.PATCH with no leading zeros, optional -prerelease, optional +build.
# fullmatch() is used so surrounding whitespace or trailing newlines are rejected.
_VERSION_RE = re.compile(
    r"(0|[1-9][0-9]*)\.(0|[1-9][0-9]*)\.(0|[1-9][0-9]*)"
    r"(?:-(" + _DOTTED + r"))?"
    r"(?:\+(" + _DOTTED + r"))?"
)


def _is_numeric(identifier):
    return all("0" <= ch <= "9" for ch in identifier)


def _prerelease_key(prerelease, version):
    """Build a comparable key for a dot-separated pre-release string.

    Numeric identifiers map to (0, int) and alphanumeric identifiers to
    (1, str), so a numeric identifier sorts below an alphanumeric one, and
    numeric identifiers compare by value while alphanumeric ones compare
    by ASCII order. A longer list with an equal prefix sorts higher.
    """
    key = []
    for identifier in prerelease.split("."):
        if _is_numeric(identifier):
            if len(identifier) > 1 and identifier[0] == "0":
                raise ValueError(
                    "numeric pre-release identifier has leading zero: "
                    f"{version!r}"
                )
            key.append((0, int(identifier)))
        else:
            key.append((1, identifier))
    return key


def _parse(version):
    """Return ((major, minor, patch), prerelease_key_or_None)."""
    if not isinstance(version, str):
        raise TypeError(f"version must be a str, not {type(version).__name__}")

    match = _VERSION_RE.fullmatch(version)
    if match is None:
        raise ValueError(f"invalid semantic version: {version!r}")

    major, minor, patch = int(match.group(1)), int(match.group(2)), int(match.group(3))
    prerelease = match.group(4)
    # group 5 (build metadata) is validated by the regex and ignored for precedence.

    core = (major, minor, patch)
    if prerelease is None:
        return core, None
    return core, _prerelease_key(prerelease, version)


def compare_versions(a: str, b: str) -> int:
    """Compare two SemVer 2.0.0 strings by precedence.

    Returns -1 if a < b, 0 if they have equal precedence, 1 if a > b.
    Raises ValueError for an invalid version string.
    """
    core_a, pre_a = _parse(a)
    core_b, pre_b = _parse(b)

    if core_a != core_b:
        return -1 if core_a < core_b else 1

    # Same core version: a release (no pre-release) outranks any pre-release.
    if pre_a is None and pre_b is None:
        return 0
    if pre_a is None:
        return 1
    if pre_b is None:
        return -1

    if pre_a == pre_b:
        return 0
    return -1 if pre_a < pre_b else 1
