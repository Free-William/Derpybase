import re


def compare_versions(a: str, b: str) -> int:
    """Compare SemVer precedence after validating both versions."""
    number = r"(?:0|[1-9][0-9]*)"
    identifiers = r"[A-Za-z0-9-]+(?:\.[A-Za-z0-9-]+)*"
    pattern = re.compile(
        rf"({number})\.({number})\.({number})"
        rf"(?:-({identifiers}))?(?:\+{identifiers})?"
    )
    keys = []
    for version in (a, b):
        match = pattern.fullmatch(version) if isinstance(version, str) else None
        if match is None:
            raise ValueError(f"Invalid semantic version: {version!r}")
        major, minor, patch, prerelease = match.groups()
        # Digit count then lexical order handles arbitrarily long integers.
        core = tuple((len(n), n) for n in (major, minor, patch))
        components = []
        if prerelease is not None:
            for item in prerelease.split("."):
                if item.isdigit():
                    if len(item) > 1 and item.startswith("0"):
                        raise ValueError(f"Leading zero in pre-release: {version!r}")
                    components.append((0, len(item), item))
                else:
                    components.append((1, item))
        keys.append((core, prerelease is None, components))
    left, right = keys
    return (left > right) - (left < right)
