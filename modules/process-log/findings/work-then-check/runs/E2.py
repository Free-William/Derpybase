"""Plain-text table rendering."""


def _is_number(value):
    return isinstance(value, (int, float)) and not isinstance(value, bool)


def _display(value):
    """Return the text a cell shows. None is an empty cell."""
    if value is None:
        return ""
    if isinstance(value, bool):  # must come before the int check
        return "yes" if value else "no"
    if isinstance(value, int):
        return str(value)
    if isinstance(value, float):
        return f"{value:.2f}"
    return str(value)


def format_table(headers: list, rows: list) -> str:
    headers = list(headers)
    ncols = len(headers)

    # Normalise rows: reject long rows, pad short rows with empty cells.
    body = []
    for row in rows:
        cells = list(row)
        if len(cells) > ncols:
            raise ValueError(
                f"row has {len(cells)} cells but there are only {ncols} headers"
            )
        cells += [None] * (ncols - len(cells))
        body.append(cells)

    header_text = ["" if h is None else str(h) for h in headers]
    shown = [[_display(v) for v in cells] for cells in body]

    # Each column is as wide as its longest displayed cell (header included).
    widths = [len(h) for h in header_text]
    for cells in shown:
        for i, text in enumerate(cells):
            if len(text) > widths[i]:
                widths[i] = len(text)

    lines = []
    # Headers are always left-aligned.
    lines.append(" | ".join(h.ljust(w) for h, w in zip(header_text, widths)))
    lines.append("-+-".join("-" * w for w in widths))

    for raw, cells in zip(body, shown):
        parts = []
        for raw_value, text, w in zip(raw, cells, widths):
            # Alignment is decided per cell: numbers right, everything else left.
            if _is_number(raw_value):
                parts.append(text.rjust(w))
            else:
                parts.append(text.ljust(w))
        lines.append(" | ".join(parts))

    # No line may carry trailing whitespace; no trailing newline.
    return "\n".join(line.rstrip() for line in lines)
