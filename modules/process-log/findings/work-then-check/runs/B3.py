"""Semantic Versioning 2.0.0 precedence comparison."""

import re

_NUMERIC = r"(0|[1-9][0-9]*)"
_CORE_RE = re.compile(_NUMERIC + r"\." + _NUMERIC + r"\." + _NUMERIC)
_IDENT_RE = re.compile(r"[0-9A-Za-z-]+")
_DIGITS_RE = re.compile(r"[0-9]+")


def _check_identifiers(text, is_pre_release):
    """Split a dot-separated identifier list and validate each identifier."""
    idents = text.split(".")
    for ident in idents:
        if not _IDENT_RE.fullmatch(ident):
            raise ValueError("invalid identifier %r in %r" % (ident, text))
        if (is_pre_release and _DIGITS_RE.fullmatch(ident)
                and len(ident) > 1 and ident[0] == "0"):
            raise ValueError("leading zero in numeric identifier %r" % ident)
    return idents


def _parse(version):
    """Return (core tuple of ints, list of pre-release identifiers or None).

    Build metadata is validated but otherwise ignored.
    """
    if not isinstance(version, str):
        raise ValueError("version must be a string")

    core, plus, build = version.partition("+")
    if plus:
        _check_identifiers(build, is_pre_release=False)

    main, hyphen, pre = core.partition("-")
    match = _CORE_RE.fullmatch(main)
    if not match:
        raise ValueError("invalid MAJOR.MINOR.PATCH in %r" % version)
    numbers = (int(match.group(1)), int(match.group(2)), int(match.group(3)))

    pre_idents = None
    if hyphen:
        pre_idents = _check_identifiers(pre, is_pre_release=True)
    return numbers, pre_idents


def _cmp(x, y):
    return (x > y) - (x < y)


def _compare_identifiers(x, y):
    x_numeric = _DIGITS_RE.fullmatch(x) is not None
    y_numeric = _DIGITS_RE.fullmatch(y) is not None
    if x_numeric and y_numeric:
        return _cmp(int(x), int(y))
    if x_numeric:
        return -1  # numeric identifiers sit below alphanumeric ones
    if y_numeric:
        return 1
    return _cmp(x, y)  # ASCII order; identifiers are validated ASCII


def compare_versions(a: str, b: str) -> int:
    """Return -1 if a < b, 0 if equal precedence, 1 if a > b.

    Raises ValueError if either string is not a valid SemVer 2.0.0 version.
    """
    core_a, pre_a = _parse(a)
    core_b, pre_b = _parse(b)

    if core_a != core_b:
        return _cmp(core_a, core_b)

    if pre_a is None and pre_b is None:
        return 0
    if pre_a is None:
        return 1  # a release outranks its pre-releases
    if pre_b is None:
        return -1

    for x, y in zip(pre_a, pre_b):
        result = _compare_identifiers(x, y)
        if result:
            return result
    return _cmp(len(pre_a), len(pre_b))  # more identifiers wins when prefix equal
