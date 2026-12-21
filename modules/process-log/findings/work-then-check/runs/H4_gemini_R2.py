import re

_SPACES_OR_TABS_RE = re.compile(r"[ \t]+")


def normalize_line_whitespace(line: str) -> str:
    """R2: Remove leading/trailing whitespace and collapse runs of spaces/tabs to a single space."""
    return _SPACES_OR_TABS_RE.sub(" ", line.strip())
