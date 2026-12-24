def split_version_sections(version: str) -> tuple[str, str | None, str | None]:
    base, plus, build = version.partition("+")
    core, dash, prerelease = base.partition("-")
    return core, prerelease if dash else None, build if plus else None
