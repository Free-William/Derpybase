"""Compare two Semantic Versioning 2.0.0 version strings."""

_DIGITS = frozenset("0123456789")
_ALLOWED = frozenset(
    "0123456789"
    "ABCDEFGHIJKLMNOPQRSTUVWXYZ"
    "abcdefghijklmnopqrstuvwxyz"
    "-"
)


def _identifiers(text, label, strict_numeric):
    """Split a dot-separated identifier list into comparable keys.

    Numeric identifiers become (0, int, "") and alphanumeric ones become
    (1, 0, text), so a numeric identifier always sorts below an alphanumeric
    one, and ASCII order applies within each group.
    """
    keys = []
    for ident in text.split("."):
        if ident == "":
            raise ValueError("empty identifier in %s: %r" % (label, text))
        for ch in ident:
            if ch not in _ALLOWED:
                raise ValueError("invalid character %r in %s" % (ch, label))
        if all(ch in _DIGITS for ch in ident):
            if strict_numeric and len(ident) > 1 and ident[0] == "0":
                raise ValueError("leading zero in %s identifier %r" % (label, ident))
            keys.append((0, int(ident), ""))
        else:
            keys.append((1, 0, ident))
    return keys


def _core_number(part, version):
    if part == "" or any(ch not in _DIGITS for ch in part):
        raise ValueError("invalid numeric version part %r in %r" % (part, version))
    if len(part) > 1 and part[0] == "0":
        raise ValueError("leading zero in %r" % (version,))
    return int(part)


def _parse(version):
    if not isinstance(version, str):
        raise TypeError("version must be a str, not %s" % type(version).__name__)

    # Split off build metadata first: it may contain hyphens, which must not
    # be mistaken for the pre-release separator.
    build = None
    head = version
    if "+" in version:
        head, build = version.split("+", 1)

    pre = None
    core = head
    if "-" in head:
        core, pre = head.split("-", 1)

    parts = core.split(".")
    if len(parts) != 3:
        raise ValueError("version must be MAJOR.MINOR.PATCH: %r" % (version,))
    numbers = tuple(_core_number(p, version) for p in parts)

    pre_keys = None
    if pre is not None:
        pre_keys = _identifiers(pre, "pre-release", strict_numeric=True)
    if build is not None:
        # Build identifiers may have leading zeros (SemVer 2.0.0, item 10).
        _identifiers(build, "build metadata", strict_numeric=False)

    return numbers, pre_keys


def _cmp(x, y):
    return (x > y) - (x < y)


def compare_versions(a: str, b: str) -> int:
    """Return -1 if a < b, 0 if equal precedence, 1 if a > b."""
    numbers_a, pre_a = _parse(a)
    numbers_b, pre_b = _parse(b)

    result = _cmp(numbers_a, numbers_b)
    if result:
        return result

    if pre_a is None and pre_b is None:
        return 0
    if pre_a is None:
        return 1  # a release outranks its pre-releases
    if pre_b is None:
        return -1

    # Lists compare element by element; a shorter list that is a prefix of
    # the other is smaller, which gives the rule that more identifiers win.
    return _cmp(pre_a, pre_b)
