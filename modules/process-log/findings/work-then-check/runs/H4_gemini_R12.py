def curly_double_quotes(text: str) -> str:
    """R12: Convert straight double quotes in a text piece to curly quotes.

    A '"' at the start of its text piece or immediately after a space, '(' or '['
    becomes '\u201c' (U+201C); every other '"' becomes '\u201d' (U+201D).
    """
    if '"' not in text:
        return text
    out: list[str] = []
    for i, ch in enumerate(text):
        if ch == '"':
            if i == 0 or text[i - 1] in (" ", "(", "["):
                out.append("\u201c")
            else:
                out.append("\u201d")
        else:
            out.append(ch)
    return "".join(out)
