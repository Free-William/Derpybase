def split_prerelease(version: str) -> tuple[str, bool, tuple[str, ...]]:
    """Return core, release rank, and identifiers after build metadata removal.

    For equal cores, compare release ranks first (False precedes True).
    """
    core, separator, suffix = version.partition("-")
    if not separator:
        return core, True, ()
    return core, False, tuple(suffix.split("."))
