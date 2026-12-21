from __future__ import annotations

from collections.abc import Sequence


def compare_prerelease_presence(
    pre_a: Sequence[str] | None,
    pre_b: Sequence[str] | None,
) -> int | None:
    """Compare two versions by optional pre-release presence (SemVer 2.0.0 R2).

    A version with a pre-release has lower precedence than the same version
    without one (e.g., "1.0.0-alpha" < "1.0.0").

    Args:
        pre_a: Pre-release identifiers (or raw pre-release string) for version a,
            or None / empty if version a has no pre-release.
        pre_b: Pre-release identifiers (or raw pre-release string) for version b,
            or None / empty if version b has no pre-release.

    Returns:
        0 if neither version has a pre-release.
        -1 if a has a pre-release and b does not.
        1 if b has a pre-release and a does not.
        None if both versions have a pre-release (defer to identifier comparison).
    """
    has_a = bool(pre_a)
    has_b = bool(pre_b)

    if not has_a and not has_b:
        return 0
    if has_a and not has_b:
        return -1
    if not has_a and has_b:
        return 1
    return None
