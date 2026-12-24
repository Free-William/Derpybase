def r10(piece: str) -> str:
    import re

    parts = []
    cursor = 0
    previous = None
    previous_end = -1
    for match in re.finditer(r"[A-Za-z]+", piece):
        start, end = match.span()
        if start and (piece[start - 1].isalpha() or piece[start - 1] == "'"):
            continue
        if end < len(piece) and (piece[end].isalpha() or piece[end] == "'"):
            continue
        word = match.group().lower()
        if word == previous and piece[previous_end:start] == " ":
            parts.append(piece[cursor:previous_end])
            cursor = end
        previous = word
        previous_end = end
    parts.append(piece[cursor:])
    return "".join(parts)
