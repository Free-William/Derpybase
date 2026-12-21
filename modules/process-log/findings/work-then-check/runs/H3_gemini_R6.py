"""Requirement R6: Strip and validate optional SemVer 2.0.0 build metadata."""

import re

_BUILD_IDENT_RE = re.compile(r"[0-9A-Za-z-]+")


def strip_build_metadata(version: str) -> str:
    """Validate optional '+...' build metadata and remove it for precedence comparison.

    Per SemVer 2.0.0 (R6):
    - Build metadata is optional and follows a '+' sign after the patch or pre-release.
    - It consists of one or more dot-separated non-empty identifiers containing only
      ASCII letters, digits, and hyphens ([0-9A-Za-z-]+). Leading zeros are permitted.
    - Build metadata is ignored when determining version precedence, so this step
      returns only the version portion preceding '+'.

    Raises:
        ValueError: If '+' is present with empty or invalid build metadata identifiers,
            or if nothing precedes '+'.
    """
    if "+" not in version:
        return version

    precedence_part, build_metadata = version.split("+", 1)
    if not precedence_part:
        raise ValueError(f"Missing version before build metadata: {version!r}")
    if not build_metadata:
        raise ValueError(f"Empty build metadata: {version!r}")

    for identifier in build_metadata.split("."):
        if not _BUILD_IDENT_RE.fullmatch(identifier):
            raise ValueError(
                f"Invalid build metadata identifier {identifier!r} in {version!r}"
            )

    return precedence_part
