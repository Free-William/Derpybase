import re


def compare_versions(a: str, b: str) -> int:
    """Compare SemVer precedence, validating both versions including metadata."""
    number = r"(?:0|[1-9][0-9]*)"
    identifier = r"[A-Za-z0-9-]+"
    pattern = (
        rf"{number}\.{number}\.{number}"
        rf"(?:-{identifier}(?:\.{identifier})*)?"
        rf"(?:\+{identifier}(?:\.{identifier})*)?"
    )
    keys = []
    for version in (a, b):
        if not isinstance(version, str) or not re.fullmatch(pattern, version):
            raise ValueError(f"Invalid semantic version: {version!r}")
        base = version.partition("+")[0]
        core, dash, suffix = base.partition("-")
        # Canonical decimal strings sort numerically by length, then digits.
        components = tuple((len(part), part) for part in core.split("."))
        identifiers = []
        if dash:
            for part in suffix.split("."):
                if part.isdigit():
                    if len(part) > 1 and part.startswith("0"):
                        raise ValueError(f"Leading zero in pre-release identifier: {part!r}")
                    identifiers.append((0, len(part), part))
                else:
                    identifiers.append((1, part))
        # A release outranks its pre-releases. Equal prefixes sort shorter first.
        keys.append((components, not dash, identifiers))
    left, right = keys
    return (left > right) - (left < right)
