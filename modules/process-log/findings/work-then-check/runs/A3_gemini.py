from __future__ import annotations

import re

__all__ = ["compare_versions"]

_NUMERIC_RE = re.compile(r"\A(?:0|[1-9][0-9]*)\Z")
_IDENT_RE = re.compile(r"\A[0-9A-Za-z-]+\Z")
_DIGITS_RE = re.compile(r"\A[0-9]+\Z")


def _parse_version(
    version: str,
) -> tuple[int, int, int, int, tuple[tuple[int, int | str], ...]]:
    if not isinstance(version, str):
        raise ValueError(f"Invalid semantic version: {version!r}")

    if "+" in version:
        base, build = version.split("+", 1)
        for ident in build.split("."):
            if not _IDENT_RE.fullmatch(ident):
                raise ValueError(f"Invalid build metadata in version: {version!r}")
    else:
        base = version

    if "-" in base:
        core, pre_str = base.split("-", 1)
    else:
        core = base
        pre_str = None

    core_parts = core.split(".")
    if len(core_parts) != 3:
        raise ValueError(f"Invalid version core: {version!r}")

    core_nums: list[int] = []
    for part in core_parts:
        if not _NUMERIC_RE.fullmatch(part):
            raise ValueError(f"Invalid numeric version core component in: {version!r}")
        core_nums.append(int(part))

    if pre_str is None:
        return (core_nums[0], core_nums[1], core_nums[2], 1, ())

    pre_idents: list[tuple[int, int | str]] = []
    for ident in pre_str.split("."):
        if not _IDENT_RE.fullmatch(ident):
            raise ValueError(f"Invalid pre-release identifier in version: {version!r}")
        if _DIGITS_RE.fullmatch(ident):
            if len(ident) > 1 and ident[0] == "0":
                raise ValueError(
                    f"Leading zero in numeric pre-release identifier: {version!r}"
                )
            pre_idents.append((0, int(ident)))
        else:
            pre_idents.append((1, ident))

    return (core_nums[0], core_nums[1], core_nums[2], 0, tuple(pre_idents))


def compare_versions(a: str, b: str) -> int:
    """Compare two Semantic Versioning 2.0.0 version strings.

    Returns -1 if a < b, 0 if a and b have equal precedence, and 1 if a > b.
    Raises ValueError if either string is not a valid SemVer 2.0.0 version.
    """
    parsed_a = _parse_version(a)
    parsed_b = _parse_version(b)
    if parsed_a < parsed_b:
        return -1
    if parsed_a > parsed_b:
        return 1
    return 0
