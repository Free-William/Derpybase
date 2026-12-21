import re

_SPACES_BEFORE_PUNCT_RE = re.compile(r" +([,.;:!?])")


def remove_spaces_before_punctuation(text: str) -> str:
    """R5: Remove spaces directly before , . ; : ! ? in a non-code text piece."""
    return _SPACES_BEFORE_PUNCT_RE.sub(r"\1", text)
