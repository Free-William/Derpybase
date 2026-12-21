def compare_prerelease_presence(a: str, b: str) -> int:
    """Compare versions with equal cores solely by pre-release presence."""
    a_has_pre = "-" in a.partition("+")[0]
    b_has_pre = "-" in b.partition("+")[0]
    return b_has_pre - a_has_pre
def compare_identifiers(a: str, b: str) -> int:
    """Compare two validated SemVer pre-release identifiers."""
    a_numeric, b_numeric = a.isdigit(), b.isdigit()
    if a_numeric != b_numeric:
        return -1 if a_numeric else 1
    if a_numeric and len(a) != len(b):
        return -1 if len(a) < len(b) else 1
    return (a > b) - (a < b)

def compare_prerelease_lengths(a: list[str], b: list[str]) -> int:
    """Compare two pre-release lists after all shared identifiers matched."""
    return (len(a) > len(b)) - (len(a) < len(b))

def strip_build_metadata(version: str) -> str:
    """Return the precedence-bearing portion of a validated SemVer string."""
    return version.partition("+")[0]

def validate_version(version: str) -> None:
    import re

    if not isinstance(version, str):
        raise ValueError("Expected a version string")

    main, plus, build = version.partition("+")
    core, dash, prerelease = main.partition("-")
    number = r"(?:0|[1-9][0-9]*)"
    if not re.fullmatch(rf"{number}\.{number}\.{number}", core):
        raise ValueError("Invalid version core")

    for separator, section in ((dash, prerelease), (plus, build)):
        if not separator:
            continue
        for identifier in section.split("."):
            if not re.fullmatch(r"[A-Za-z0-9-]+", identifier):
                raise ValueError("Invalid version identifier")
            if separator == "-" and identifier.isdigit() and len(identifier) > 1 and identifier.startswith("0"):
                raise ValueError("Leading zero in numeric pre-release identifier")

def split_identifiers(version: str) -> tuple[str, list[str], list[str]]:
    """Split only at the first pre-release hyphen, preserving identifier hyphens."""
    main, plus, build = version.partition("+")
    core, dash, prerelease = main.partition("-")
    return core, prerelease.split(".") if dash else [], build.split(".") if plus else []


def compare_versions(a: str, b: str) -> int:
    validate_version(a)
    validate_version(b)
    left, px, _ = split_identifiers(strip_build_metadata(a))
    right, py, _ = split_identifiers(strip_build_metadata(b))
    x = tuple((len(n), n) for n in left.split('.'))
    y = tuple((len(n), n) for n in right.split('.'))
    if x != y:
        return (x > y) - (x < y)
    presence = compare_prerelease_presence(a, b)
    if presence:
        return presence
    for u, v in zip(px, py):
        if u != v:
            return compare_identifiers(u, v)
    return compare_prerelease_lengths(px, py)
