"""compare_versions: Semantic Versioning 2.0.0 precedence comparison."""

import string

# R7: identifiers may only contain ASCII letters, digits and hyphens.
_ID_CHARS = frozenset(string.ascii_letters + string.digits + '-')


def _is_num(x: str) -> bool:
    return x.isascii() and x.isdigit()


def _check_idents(ids, v: str, no_leading_zero_numeric: bool) -> None:
    for x in ids:
        # R7: empty identifiers are invalid.
        if not x:
            raise ValueError(f"invalid version {v!r}: empty identifier")
        # R7: only ASCII letters, digits and hyphens are allowed.
        if not all(ch in _ID_CHARS for ch in x):
            raise ValueError(f"invalid version {v!r}: bad characters in identifier {x!r}")
        # R7: numeric pre-release identifiers may not have leading zeros.
        if no_leading_zero_numeric and _is_num(x) and len(x) > 1 and x[0] == '0':
            raise ValueError(f"invalid version {v!r}: leading zero in {x!r}")


def _parse(v: str):
    """Return (core, pre_identifiers_or_None). Build metadata is validated and dropped (R6)."""
    # R6/R8: the build starts at the first '+'; the pre-release starts at the first '-'
    # of the rest, so hyphens inside pre-release and build identifiers are kept.
    core_pre, plus, build = v.partition('+')
    core, hyphen, pre = core_pre.partition('-')

    # R7: exactly three numeric parts, no leading zeros (also rejects whitespace).
    parts = core.split('.')
    if len(parts) != 3:
        raise ValueError(f"invalid version {v!r}: need MAJOR.MINOR.PATCH")
    for p in parts:
        if not _is_num(p) or (len(p) > 1 and p[0] == '0'):
            raise ValueError(f"invalid version {v!r}: bad core part {p!r}")
    core_t = tuple(int(p) for p in parts)  # R1

    pre_ids = None
    if hyphen:
        pre_ids = pre.split('.')
        _check_idents(pre_ids, v, no_leading_zero_numeric=True)
    if plus:
        # R6/R7: build identifiers are validated, but leading zeros are allowed.
        _check_idents(build.split('.'), v, no_leading_zero_numeric=False)
    return core_t, pre_ids


def _ident_cmp(x: str, y: str) -> int:
    x_num, y_num = _is_num(x), _is_num(y)
    # R3: all-digit identifiers compare numerically.
    if x_num and y_num:
        xi, yi = int(x), int(y)
        return (xi > yi) - (xi < yi)
    # R4: a numeric identifier has lower precedence than an alphanumeric one.
    if x_num != y_num:
        return -1 if x_num else 1
    # R4: otherwise compare lexically in ASCII order.
    return (x > y) - (x < y)


def _cmp_pre(pa, pb) -> int:
    for x, y in zip(pa, pb):
        c = _ident_cmp(x, y)
        if c:
            return c
    # R5: if all shared identifiers are equal, more identifiers means greater precedence.
    return (len(pa) > len(pb)) - (len(pa) < len(pb))


def compare_versions(a: str, b: str) -> int:
    ca, pa = _parse(a)
    cb, pb = _parse(b)
    if ca != cb:
        return -1 if ca < cb else 1
    # R2: a version with no pre-release has higher precedence than one with a pre-release.
    if pa is None and pb is None:
        return 0
    if pa is None:
        return 1
    if pb is None:
        return -1
    return _cmp_pre(pa, pb)
