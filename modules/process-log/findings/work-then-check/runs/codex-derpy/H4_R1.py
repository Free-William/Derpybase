def fenced_lines(text: str):
    """Yield (original line, protected) for each line, including fence markers."""
    inside = False
    for line in text.split("\n"):
        marker = line.strip().startswith("```")
        yield line, inside or marker
        if marker:
            inside = not inside
