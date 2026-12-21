import re

_THREE_DOTS_RE = re.compile(r"(?<!\.)\.\.\.(?!\.)")


def apply_r7(text: str) -> str:
    """R7: Replace runs of exactly three dots with the ellipsis character (U+2026).

    Runs of two or four or more dots are left unchanged. Operates on a single
    non-code text piece (after R5 has removed spaces before '.').
    """
    return _THREE_DOTS_RE.sub("\u2026", text)
