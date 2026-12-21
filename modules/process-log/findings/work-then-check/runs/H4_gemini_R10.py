import re

_ASCII_WORD_RE = re.compile(r"[A-Za-z]+")


def _is_letter_or_apostrophe(ch: str) -> bool:
    return ch == "'" or ch.isalpha()


def remove_repeated_words(text: str) -> str:
    """Apply R10 to a single non-code text piece.

    A word (ASCII letters only, not touching a letter or apostrophe)
    immediately repeated after one space, ignoring case, loses the repeat,
    keeping the casing of the first occurrence.
    """
    out = []
    cursor = 0
    prev_word = None
    prev_end = -1
    n = len(text)

    for match in _ASCII_WORD_RE.finditer(text):
        start, end = match.span()
        if start > 0 and _is_letter_or_apostrophe(text[start - 1]):
            continue
        if end < n and _is_letter_or_apostrophe(text[end]):
            continue

        word_lower = match.group(0).lower()
        if (
            prev_word is not None
            and start == prev_end + 1
            and text[prev_end] == " "
            and word_lower == prev_word
        ):
            cursor = end
            prev_end = end
        else:
            out.append(text[cursor:end])
            cursor = end
            prev_word = word_lower
            prev_end = end

    out.append(text[cursor:])
    return "".join(out)
