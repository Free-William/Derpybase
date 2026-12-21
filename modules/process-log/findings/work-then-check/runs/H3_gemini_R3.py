"""Requirement R3: Left-to-right comparison of pre-release identifiers with numeric comparison."""

from typing import Callable, Optional, Sequence


def is_numeric_identifier(ident: str) -> bool:
    """Return True if ident is non-empty and made only of ASCII digits (0-9)."""
    return bool(ident) and all("0" <= ch <= "9" for ch in ident)


def compare_numeric_identifiers(a_ident: str, b_ident: str) -> int:
    """Compare two ASCII-digit pre-release identifiers numerically."""
    a_val = int(a_ident)
    b_val = int(b_ident)
    if a_val < b_val:
        return -1
    if a_val > b_val:
        return 1
    return 0


def compare_prerelease_r3(
    a_identifiers: Sequence[str],
    b_identifiers: Sequence[str],
    compare_other: Optional[Callable[[str, str], int]] = None,
) -> Optional[int]:
    """Compare pre-release identifier sequences left to right (R3).

    Identifiers made only of ASCII digits are compared numerically
    (e.g. ["alpha", "2"] < ["alpha", "10"]).

    If a differing pair is not both numeric, delegates to ``compare_other``
    when provided (R4) or returns ``None``. If all shared identifiers match,
    returns ``0`` when lengths are equal or ``None`` when lengths differ (R5).
    """
    for a_id, b_id in zip(a_identifiers, b_identifiers):
        if a_id == b_id:
            continue
        if is_numeric_identifier(a_id) and is_numeric_identifier(b_id):
            cmp_val = compare_numeric_identifiers(a_id, b_id)
            if cmp_val != 0:
                return cmp_val
            continue
        if compare_other is not None:
            cmp_val = compare_other(a_id, b_id)
            if cmp_val != 0:
                return cmp_val
            continue
        return None

    if len(a_identifiers) == len(b_identifiers):
        return 0
    return None
