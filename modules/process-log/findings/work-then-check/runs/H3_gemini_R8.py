"""Requirement R8: hyphens allowed inside pre-release and build identifiers."""

from __future__ import annotations

import re

_IDENT_RE = re.compile(r"[0-9A-Za-z-]+")
_NUMERIC_RE = re.compile(r"[0-9]+")


def split_version_sections(version: str) -> tuple[str, str | None, str | None]:
    """Split a SemVer string into (core, prerelease, build).

    Splits on '+' first (maxsplit=1) and '-' second (maxsplit=1) so hyphens
    inside build metadata are never mistaken for a pre-release delimiter and
    hyphens inside pre-release identifiers (e.g. '1.0.0-x-y-z.--') stay intact.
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


def parse_prerelease_identifiers(prerelease: str) -> tuple[tuple[int, int | str], ...]:
    """Parse dot-separated pre-release identifiers allowing internal hyphens.

    Returns comparable (kind, value) keys where:
    - numeric-only identifiers map to (0, int(ident))
    - identifiers containing letters or hyphens (e.g. 'x-y', '--', '01-a')
      map to (1, ident) for ASCII lexical comparison (e.g. 'x-y' > 'x') and
      higher precedence than numeric identifiers.
    """
    if not prerelease:
        raise ValueError("Empty pre-release section")

    parsed: list[tuple[int, int | str]] = []
    for ident in prerelease.split("."):
        if not ident or _IDENT_RE.fullmatch(ident) is None:
            raise ValueError(f"Invalid pre-release identifier: {ident!r}")

        if _NUMERIC_RE.fullmatch(ident) is not None:
            if len(ident) > 1 and ident[0] == "0":
                raise ValueError(f"Leading zero in numeric pre-release identifier: {ident!r}")
            parsed.append((0, int(ident)))
        else:
            # Contains at least one ASCII letter or hyphen: alphanumeric identifier.
            parsed.append((1, ident))

    return tuple(parsed)


def parse_build_identifiers(build: str) -> tuple[str, ...]:
    """Validate and split dot-separated build identifiers allowing internal hyphens."""
    if not build:
        raise ValueError("Empty build metadata section")

    idents = build.split(".")
    for ident in idents:
        if not ident or _IDENT_RE.fullmatch(ident) is None:
            raise ValueError(f"Invalid build identifier: {ident!r}")

    return tuple(idents)
