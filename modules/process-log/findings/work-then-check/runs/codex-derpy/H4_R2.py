import re


def normalize_whitespace(line: str) -> str:
    """Normalize one line outside a fenced block."""
    return re.sub(r"[ \t]+", " ", line.strip())
