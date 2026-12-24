import re


def compare_versions(a: str, b: str) -> int:
    keys = []
    for version in (a, b):
        precedence, plus, build = version.partition("+")
        base, dash, suffix = precedence.partition("-")
        core = base.split(".")
        if len(core) != 3 or any(
            not re.fullmatch(r"0|[1-9][0-9]*", n) for n in core
        ):
            raise ValueError(f"Invalid version core: {version!r}")
        numbers = tuple((len(n), n) for n in core)
        identifiers = suffix.split(".") if dash else []
        metadata = build.split(".") if plus else []
        for item in identifiers + metadata:
            if not re.fullmatch(r"[A-Za-z0-9-]+", item):
                raise ValueError(f"Invalid identifier: {item!r}")
        for item in identifiers:
            if item.isdigit() and len(item) > 1 and item.startswith("0"):
                raise ValueError(f"Leading zero in pre-release: {item!r}")
        pre = [(0, len(item), item) if item.isdigit() else (1, item)
               for item in identifiers]
        # Tuple ordering puts a proper prefix before its longer sequence.
        keys.append((numbers, not dash, tuple(pre)))
    left, right = keys
    return (left > right) - (left < right)
