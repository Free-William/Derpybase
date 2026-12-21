_IDENT_CHARS = frozenset(
    "0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz-"
)


def _is_num(s):
    return s != "" and all("0" <= ch <= "9" for ch in s)


def _check_ident(ident, numeric_no_leading_zero):
    if ident == "":
        raise ValueError("empty identifier")
    if not all(ch in _IDENT_CHARS for ch in ident):
        raise ValueError("invalid character in identifier: %r" % ident)
    if (numeric_no_leading_zero and _is_num(ident)
            and len(ident) > 1 and ident[0] == "0"):
        raise ValueError("leading zero in numeric identifier: %r" % ident)


def _parse(v):
    # Build metadata follows the first plus sign and never affects precedence.
    # It is removed before the hyphen split so hyphens in it are not mistaken
    # for a pre-release separator.
    v, bsep, build = v.partition("+")
    if bsep:
        # Leading zeros are allowed in build identifiers.
        for ident in build.split("."):
            _check_ident(ident, False)

    # Only the first hyphen separates the core from the pre-release;
    # later hyphens are part of the identifiers.
    core, psep, pre = v.partition("-")
    parts = core.split(".")
    if len(parts) != 3:
        raise ValueError("version core must be MAJOR.MINOR.PATCH: %r" % core)
    for p in parts:
        if not _is_num(p) or (len(p) > 1 and p[0] == "0"):
            raise ValueError("invalid numeric part: %r" % p)
    # Core parts are compared as integers, so "10" > "9".
    nums = tuple(int(p) for p in parts)

    ids = None
    if psep:
        ids = pre.split(".")
        for ident in ids:
            _check_ident(ident, True)
    return nums, ids


def _cmp_ident(x, y):
    x_num = _is_num(x)
    y_num = _is_num(y)
    if x_num and y_num:
        xi, yi = int(x), int(y)
        return (xi > yi) - (xi < yi)
    if x_num != y_num:
        return -1 if x_num else 1
    return (x > y) - (x < y)


def _cmp_pre(a, b):
    # A version without a pre-release has higher precedence than one with.
    if a is None and b is None:
        return 0
    if a is None:
        return 1
    if b is None:
        return -1
    for x, y in zip(a, b):
        c = _cmp_ident(x, y)
        if c:
            return c
    # All shared identifiers are equal: more identifiers means greater.
    return (len(a) > len(b)) - (len(a) < len(b))


def compare_versions(a: str, b: str) -> int:
    ca, pa = _parse(a)
    cb, pb = _parse(b)
    if ca != cb:
        return -1 if ca < cb else 1
    return _cmp_pre(pa, pb)
