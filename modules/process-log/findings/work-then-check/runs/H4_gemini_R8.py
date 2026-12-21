import re

_EM_DASH_RE = re.compile(r"(?<=[^\s-])[ \t]*--[ \t]*(?=[^\s-])")


def apply_r8_em_dash(text: str) -> str:
    """R8: Replace '--' between non-space, non-hyphen characters with ' — '."""
    return _EM_DASH_RE.sub(" \u2014 ", text)
