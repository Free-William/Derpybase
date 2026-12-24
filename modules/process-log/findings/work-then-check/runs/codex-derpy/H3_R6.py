def without_build_metadata(version: str) -> str:
    """Return the precedence-bearing part of a validated version."""
    return version.partition("+")[0]
