"""Semantic Versioning 2.0.0 version comparison."""

from __future__ import annotations

import re
from typing import Tuple, Union

_NUMERIC_RE = re.compile(r"\A(?:0|[1-9][0-9]*)\Z")
_IDENT_RE = re.compile(r"\A[0-9A-Za-z-]+\Z")
_DIGITS_RE = re.compile(r"\A[0-9]+\Z")

_PreIdent = Tuple[int, Union[int, str]]
_ParsedVersion = Tuple[int, int, int, int, Tuple[_PreIdent, ...]]


def _parse_version(version: str) -> _ParsedVersion:
    if not isinstance(version, str):
        raise ValueError(f"Version must be a string, got {type(version).__name__}")

    if "+" in version:
        main_part, build_part = version.split("+", 1)
        if not build_part:
            raise ValueError(f"Empty build metadata in version: {version!r}")
        for ident in build_part.split("."):
            if not _IDENT_RE.match(ident):
                raise ValueError(f"Invalid build metadata identifier {ident!r} in version: {version!r}")
    else:
        main_part = version

    if "-" in main_part:
        core_part, pre_part = main_part.split("-", 1)
        if not pre_part:
            raise ValueError(f"Empty pre-release in version: {version!r}")
        pre_idents = []
        for ident in pre_part.split("."):
            if not _IDENT_RE.match(ident):
                raise ValueError(f"Invalid pre-release identifier {ident!r} in version: {version!r}")
            if _DIGITS_RE.match(ident):
                if len(ident) > 1 and ident[0] == "0":
                    raise ValueError(f"Leading zero in numeric pre-release identifier {ident!r} in version: {version!r}")
                pre_idents.append((0, int(ident)))
            else:
                pre_idents.append((1, ident))
        has_no_pre = 0
        pre_tuple: Tuple[_PreIdent, ...] = tuple(pre_idents)
    else:
        core_part = main_part
        has_no_pre = 1
        pre_tuple = ()

    core_parts = core_part.split(".")
    if len(core_parts) != 3:
        raise ValueError(f"Version core must have 3 dot-separated parts in version: {version!r}")

    nums = []
    for part in core_parts:
        if not _NUMERIC_RE.match(part):
            raise ValueError(f"Invalid core version component {part!r} in version: {version!r}")
        nums.append(int(part))

    return (nums[0], nums[1], nums[2], has_no_pre, pre_tuple)


def compare_versions(a: str, b: str) -> int:
    """Compare two Semantic Versioning 2.0.0 version strings.

    Returns -1 if a < b, 0 if a and b have equal precedence, and 1 if a > b.
    Raises ValueError if either input is not a valid SemVer 2.0.0 string.
    """
    parsed_a = _parse_version(a)
    parsed_b = _parse_version(b)
    if parsed_a < parsed_b:
        return -1
    if parsed_a > parsed_b:
        return 1
    return 0
