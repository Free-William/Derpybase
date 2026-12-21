import re

_ASCII_DIGITS_RE = re.compile(r"[0-9]+", re.ASCII)
_IDENT_CHARS_RE = re.compile(r"[0-9A-Za-z-]+", re.ASCII)


def validate_version(version: str) -> None:
    """Validate a Semantic Versioning 2.0.0 string per requirement R7.

    Raises ValueError if the version string is invalid.
    """
    if not isinstance(version, str):
        raise ValueError(f"Version must be a string, got {type(version).__name__}")
    if not version or version != version.strip():
        raise ValueError(f"Invalid version {version!r}: empty or contains surrounding whitespace")

    if "+" in version:
        core_and_pre, build = version.split("+", 1)
    else:
        core_and_pre, build = version, None

    if "-" in core_and_pre:
        core, prerelease = core_and_pre.split("-", 1)
    else:
        core, prerelease = core_and_pre, None

    core_parts = core.split(".")
    if len(core_parts) != 3:
        raise ValueError(f"Invalid version {version!r}: expected MAJOR.MINOR.PATCH")

    for part in core_parts:
        if not _ASCII_DIGITS_RE.fullmatch(part):
            raise ValueError(f"Invalid version {version!r}: non-numeric core component {part!r}")
        if len(part) > 1 and part[0] == "0":
            raise ValueError(f"Invalid version {version!r}: leading zero in core component {part!r}")

    if prerelease is not None:
        for ident in prerelease.split("."):
            if not ident:
                raise ValueError(f"Invalid version {version!r}: empty pre-release identifier")
            if not _IDENT_CHARS_RE.fullmatch(ident):
                raise ValueError(
                    f"Invalid version {version!r}: invalid characters in pre-release identifier {ident!r}"
                )
            if _ASCII_DIGITS_RE.fullmatch(ident) and len(ident) > 1 and ident[0] == "0":
                raise ValueError(
                    f"Invalid version {version!r}: leading zero in numeric pre-release identifier {ident!r}"
                )

    if build is not None:
        for ident in build.split("."):
            if not ident:
                raise ValueError(f"Invalid version {version!r}: empty build metadata identifier")
            if not _IDENT_CHARS_RE.fullmatch(ident):
                raise ValueError(
                    f"Invalid version {version!r}: invalid characters in build metadata identifier {ident!r}"
                )
