def apply_r6(text: str) -> str:
    """R6: Insert one space after ',', ';', or ':' when directly followed by a letter."""
    out = []
    n = len(text)
    for i, ch in enumerate(text):
        out.append(ch)
        if ch in ",;:" and i + 1 < n and text[i + 1].isalpha():
            out.append(" ")
    return "".join(out)
