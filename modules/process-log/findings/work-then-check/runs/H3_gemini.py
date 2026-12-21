"""Semantic Versioning 2.0.0 version comparison."""

from __future__ import annotations

import re

_ASCII_DIGITS_RE = re.compile(r"[0-9]+", re.ASCII)
_IDENT_CHARS_RE = re.compile(r"[0-9A-Za-z-]+", re.ASCII)


def _is_numeric_identifier(ident: str) -> bool:
    """Return True if ident consists solely of one or more ASCII digits (0-9)."""
    return _ASCII_DIGITS_RE.fullmatch(ident) is not None


def _split_version_sections(version: str) -> tuple[str, str | None, str | None]:
    """Split a SemVer string into (core, prerelease, build).

    Splits on '+' first (maxsplit=1) and '-' second (maxsplit=1) so hyphens
    inside build metadata are never mistaken for a pre-release delimiter and
    hyphens inside pre-release identifiers stay intact.
    """
    if "+" in version:
        core_and_pre, build = version.split("+", 1)
    else:
        core_and_pre, build = version, None

    if "-" in core_and_pre:
        core, prerelease = core_and_pre.split("-", 1)
    else:
        core, prerelease = core_and_pre, None

    return core, prerelease, build


def _validate_build_metadata(build: str, version: str) -> None:
    """Validate dot-separated build metadata identifiers (R6, R7, R8)."""
    if not build:
        raise ValueError(f"Invalid version {version!r}: empty build metadata")
    for ident in build.split("."):
        if not ident:
            raise ValueError(
                f"Invalid version {version!r}: empty build metadata identifier"
            )
        if _IDENT_CHARS_RE.fullmatch(ident) is None:
            raise ValueError(
                f"Invalid version {version!r}: invalid characters in build metadata identifier {ident!r}"
            )


def _parse_core(core: str, version: str) -> tuple[int, int, int]:
    """Parse MAJOR.MINOR.PATCH into three non-negative integers (R1, R7)."""
    parts = core.split(".")
    if len(parts) != 3:
        raise ValueError(f"Invalid version {version!r}: expected MAJOR.MINOR.PATCH")
    numbers: list[int] = []
    for part in parts:
        if _ASCII_DIGITS_RE.fullmatch(part) is None:
            raise ValueError(
                f"Invalid version {version!r}: non-numeric core component {part!r}"
            )
        if len(part) > 1 and part[0] == "0":
            raise ValueError(
                f"Invalid version {version!r}: leading zero in core component {part!r}"
            )
        numbers.append(int(part))
    return numbers[0], numbers[1], numbers[2]


def _parse_prerelease(prerelease: str, version: str) -> tuple[str, ...]:
    """Validate and split dot-separated pre-release identifiers (R2, R7, R8)."""
    if not prerelease:
        raise ValueError(f"Invalid version {version!r}: empty pre-release section")
    idents = prerelease.split(".")
    for ident in idents:
        if not ident:
            raise ValueError(
                f"Invalid version {version!r}: empty pre-release identifier"
            )
        if _IDENT_CHARS_RE.fullmatch(ident) is None:
            raise ValueError(
                f"Invalid version {version!r}: invalid characters in pre-release identifier {ident!r}"
            )
        if _is_numeric_identifier(ident) and len(ident) > 1 and ident[0] == "0":
            raise ValueError(
                f"Invalid version {version!r}: leading zero in numeric pre-release identifier {ident!r}"
            )
    return tuple(idents)


def _parse_version(version: str) -> tuple[tuple[int, int, int], tuple[str, ...] | None]:
    """Validate and parse a SemVer 2.0.0 string into (core_tuple, prerelease_tuple_or_None)."""
    if not isinstance(version, str):
        raise ValueError(f"Version must be a string, got {type(version).__name__}")
    if not version or version != version.strip():
        raise ValueError(
            f"Invalid version {version!r}: empty or contains surrounding whitespace"
        )

    core_str, prerelease_str, build_str = _split_version_sections(version)

    if build_str is not None:
        _validate_build_metadata(build_str, version)

    core = _parse_core(core_str, version)
    prerelease = (
        _parse_prerelease(prerelease_str, version)
        if prerelease_str is not None
        else None
    )
    return core, prerelease


def _compare_prerelease_identifier(id_a: str, id_b: str) -> int:
    """Compare two pre-release identifiers according to R3, R4, and R8."""
    a_is_num = _is_numeric_identifier(id_a)
    b_is_num = _is_numeric_identifier(id_b)

    if a_is_num and b_is_num:
        va, vb = int(id_a), int(id_b)
        if va < vb:
            return -1
        if va > vb:
            return 1
        return 0

    if a_is_num != b_is_num:
        return -1 if a_is_num else 1

    if id_a < id_b:
        return -1
    if id_a > id_b:
        return 1
    return 0


def _compare_prerelease(
    pre_a: tuple[str, ...] | None,
    pre_b: tuple[str, ...] | None,
) -> int:
    """Compare optional pre-release sections according to R2, R3, R4, R5, and R8."""
    if pre_a is None and pre_b is None:
        return 0
    if pre_a is not None and pre_b is None:
        return -1
    if pre_a is None and pre_b is not None:
        return 1

    for id_a, id_b in zip(pre_a, pre_b):
        if id_a == id_b:
            continue
        cmp_val = _compare_prerelease_identifier(id_a, id_b)
        if cmp_val != 0:
            return cmp_val

    if len(pre_a) < len(pre_b):
        return -1
    if len(pre_a) > len(pre_b):
        return 1
    return 0


def compare_versions(a: str, b: str) -> int:
    """Compare two Semantic Versioning 2.0.0 strings.

    Returns -1 if a < b, 0 if they have equal precedence, and 1 if a > b.
    Raises ValueError if either string is not a valid SemVer 2.0.0 version.
    """
    core_a, pre_a = _parse_version(a)
    core_b, pre_b = _parse_version(b)

    if core_a < core_b:
        return -1
    if core_a > core_b:
        return 1

    return _compare_prerelease(pre_a, pre_b)
