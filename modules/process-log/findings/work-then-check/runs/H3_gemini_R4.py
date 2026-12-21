"""Requirement R4: Pre-release identifier comparison (alphanumeric lexical ASCII order and numeric < alphanumeric)."""


def is_numeric_identifier(ident: str) -> bool:
    """Return True if ident consists solely of one or more ASCII digits (0-9)."""
    return bool(ident) and all("0" <= ch <= "9" for ch in ident)


def compare_prerelease_identifier(id_a: str, id_b: str) -> int:
    """Compare two pre-release identifiers according to SemVer 2.0.0 R4.

    Rules:
    - A numeric identifier (ASCII digits only) always has lower precedence than
      an alphanumeric identifier (contains at least one ASCII letter or hyphen).
    - Two alphanumeric identifiers are compared lexically in ASCII sort order.
    - Two numeric identifiers are compared numerically.

    Returns:
        -1 if id_a < id_b, 0 if id_a == id_b, 1 if id_a > id_b.
    """
    a_is_num = is_numeric_identifier(id_a)
    b_is_num = is_numeric_identifier(id_b)

    if a_is_num != b_is_num:
        return -1 if a_is_num else 1

    if a_is_num and b_is_num:
        va, vb = int(id_a), int(id_b)
        return (va > vb) - (va < vb)

    return (id_a > id_b) - (id_a < id_b)
