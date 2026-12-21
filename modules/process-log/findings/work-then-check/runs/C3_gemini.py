"""Semantic Versioning 2.0.0 comparator."""

from __future__ import annotations

__all__ = ["compare_versions"]


def _is_numeric_identifier(ident: str) -> bool:
    """Return True if ident consists solely of one or more ASCII digits."""
    return bool(ident) and all("0" <= ch <= "9" for ch in ident)


def _is_valid_identifier(ident: str) -> bool:
    """Return True if ident is non-empty and uses only ASCII letters, digits, or hyphen."""
    return bool(ident) and all(
        ("0" <= ch <= "9") or ("A" <= ch <= "Z") or ("a" <= ch <= "z") or ch == "-"
        for ch in ident
    )


def _parse_core_number(part: str, version: str) -> int:
    """Parse a MAJOR, MINOR, or PATCH numeric identifier without leading zeros."""
    if not _is_numeric_identifier(part):
        raise ValueError(f"Invalid version {version!r}: invalid numeric part {part!r}")
    if len(part) > 1 and part[0] == "0":
        raise ValueError(f"Invalid version {version!r}: leading zero in {part!r}")
    return int(part)


def _parse_version(version: str) -> tuple[tuple[int, int, int], tuple[str, ...] | None]:
    """Parse and validate a SemVer 2.0.0 string into ((major, minor, patch), prerelease)."""
    if not isinstance(version, str):
        raise ValueError(f"Invalid version {version!r}: expected str")

    if "+" in version:
        main_part, build_part = version.split("+", 1)
        build_ids = build_part.split(".")
        for ident in build_ids:
            if not _is_valid_identifier(ident):
                raise ValueError(
                    f"Invalid version {version!r}: invalid build identifier {ident!r}"
                )
    else:
        main_part = version

    if "-" in main_part:
        core_part, pre_part = main_part.split("-", 1)
        pre_ids = tuple(pre_part.split("."))
        for ident in pre_ids:
            if not _is_valid_identifier(ident):
                raise ValueError(
                    f"Invalid version {version!r}: invalid pre-release identifier {ident!r}"
                )
            if _is_numeric_identifier(ident) and len(ident) > 1 and ident[0] == "0":
                raise ValueError(
                    f"Invalid version {version!r}: leading zero in numeric pre-release identifier {ident!r}"
                )
        prerelease: tuple[str, ...] | None = pre_ids
    else:
        core_part = main_part
        prerelease = None

    core_parts = core_part.split(".")
    if len(core_parts) != 3:
        raise ValueError(
            f"Invalid version {version!r}: expected MAJOR.MINOR.PATCH"
        )

    major = _parse_core_number(core_parts[0], version)
    minor = _parse_core_number(core_parts[1], version)
    patch = _parse_core_number(core_parts[2], version)
    return (major, minor, patch), prerelease


def _compare_prerelease(pre_a: tuple[str, ...], pre_b: tuple[str, ...]) -> int:
    """Compare two pre-release identifier tuples left to right."""
    for id_a, id_b in zip(pre_a, pre_b):
        if id_a == id_b:
            continue
        is_num_a = _is_numeric_identifier(id_a)
        is_num_b = _is_numeric_identifier(id_b)
        if is_num_a and is_num_b:
            num_a = int(id_a)
            num_b = int(id_b)
            if num_a < num_b:
                return -1
            if num_a > num_b:
                return 1
            continue
        if is_num_a != is_num_b:
            return -1 if is_num_a else 1
        if id_a < id_b:
            return -1
        return 1

    if len(pre_a) < len(pre_b):
        return -1
    if len(pre_a) > len(pre_b):
        return 1
    return 0


def compare_versions(a: str, b: str) -> int:
    """Compare two Semantic Versioning 2.0.0 version strings.

    Returns -1 if a < b, 0 if equal precedence, and 1 if a > b.
    """
    core_a, pre_a = _parse_version(a)
    core_b, pre_b = _parse_version(b)

    if core_a < core_b:
        return -1
    if core_a > core_b:
        return 1

    if pre_a is None and pre_b is None:
        return 0
    if pre_a is None:
        return 1
    if pre_b is None:
        return -1

    return _compare_prerelease(pre_a, pre_b)
