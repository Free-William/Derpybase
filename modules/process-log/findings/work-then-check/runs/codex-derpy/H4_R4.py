def split_inline_code(line: str) -> list[tuple[bool, str]]:
    """Return (is_code, text) pieces so later rules can skip code spans."""
    pieces = []
    start = 0
    while True:
        opening = line.find("`", start)
        if opening == -1:
            break
        closing = line.find("`", opening + 1)
        if closing == -1:
            break
        if start < opening:
            pieces.append((False, line[start:opening]))
        start = closing + 1
        pieces.append((True, line[opening:start]))
    if start < len(line):
        pieces.append((False, line[start:]))
    return pieces
