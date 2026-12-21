import re

_NUM = re.compile(r"0|[1-9][0-9]*")
_DIGITS = re.compile(r"[0-9]+")
_IDENT = re.compile(r"[0-9A-Za-z-]+")  # hyphens are allowed inside identifiers


def _idents(text, v, is_pre):
    ids = text.split(".")
    for ident in ids:
        if not _IDENT.fullmatch(ident):
            raise ValueError(f"invalid identifier {ident!r} in {v!r}")
        if (is_pre and _DIGITS.fullmatch(ident) and len(ident) > 1
                and ident[0] == "0"):
            raise ValueError(f"leading zero in {ident!r} in {v!r}")
    return ids


def _parse(v):
    if not isinstance(v, str):
        raise ValueError("version must be a string")
    main, plus, build = v.partition("+")  # build metadata is ignored for precedence
    # split at the first hyphen only: the core has none, so hyphens later belong to the pre-release
    core, dash, pre = main.partition("-")
    parts = core.split(".")
    if len(parts) != 3 or not all(_NUM.fullmatch(p) for p in parts):
        raise ValueError(f"invalid version: {v!r}")
    pre_ids = _idents(pre, v, True) if dash else None
    if plus:
        _idents(build, v, False)
    return tuple(int(p) for p in parts), pre_ids


def _cmp_id(x, y):
    xn = _DIGITS.fullmatch(x) is not None
    yn = _DIGITS.fullmatch(y) is not None
    if xn and yn:
        x, y = int(x), int(y)
    elif xn != yn:
        return -1 if xn else 1  # numeric identifiers rank below alphanumeric ones
    return (x > y) - (x < y)  # str comparison is ASCII order


def _cmp_pre(pa, pb):
    if pa is None and pb is None:
        return 0
    if pa is None:  # a release outranks any pre-release
        return 1
    if pb is None:
        return -1
    for x, y in zip(pa, pb):
        c = _cmp_id(x, y)
        if c:
            return c
    return (len(pa) > len(pb)) - (len(pa) < len(pb))  # more identifiers wins


def compare_versions(a: str, b: str) -> int:
    ca, pa = _parse(a)
    cb, pb = _parse(b)
    if ca != cb:
        return -1 if ca < cb else 1
    return _cmp_pre(pa, pb)
