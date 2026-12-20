def compare_prerelease_lengths(a: list[str], b: list[str]) -> int:
    """Compare two present pre-releases after all shared identifiers match."""
    return (len(a) > len(b)) - (len(a) < len(b))
