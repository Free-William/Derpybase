"""Render a plain-text table from headers and rows."""


def _display(value) -> str:
    """Return the text shown for a cell value (R5, R6)."""
    if value is None:
        return ""
    if isinstance(value, bool):
        return "yes" if value else "no"
    if isinstance(value, int):
        return str(value)
    if isinstance(value, float):
        return f"{value:.2f}"
    return str(value)


def _is_number(value) -> bool:
    """Numbers are int or float, but not bool (R4)."""
    return isinstance(value, (int, float)) and not isinstance(value, bool)


def format_table(headers: list, rows: list) -> str:
    """Render headers and rows as a plain-text table.

    Cells are separated by " | ". A "-" separator line follows the header
    line. Each column is as wide as its longest displayed cell. Numbers are
    right-aligned; all other values and all headers are left-aligned.
    Trailing whitespace is removed and there is no trailing newline.
    """
    headers = list(headers)
    ncols = len(headers)

    # Normalise rows: pad short rows with None, reject long rows (R8).
    norm_rows = []
    for row in rows:
        cells = list(row)
        if len(cells) > ncols:
            raise ValueError(
                f"row has {len(cells)} cells but there are only {ncols} headers"
            )
        cells.extend([None] * (ncols - len(cells)))
        norm_rows.append(cells)

    header_text = [_display(h) for h in headers]
    body_text = [[_display(v) for v in cells] for cells in norm_rows]

    # Column width is the longest displayed cell, header included (R3).
    widths = [len(h) for h in header_text]
    for cells in body_text:
        for i, text in enumerate(cells):
            if len(text) > widths[i]:
                widths[i] = len(text)

    def render(texts, values, is_header):
        parts = []
        for i, text in enumerate(texts):
            right = not is_header and _is_number(values[i])
            parts.append(text.rjust(widths[i]) if right else text.ljust(widths[i]))
        return " | ".join(parts).rstrip()

    lines = []
    lines.append(render(header_text, headers, True))
    lines.append("-+-".join("-" * w for w in widths))
    for cells, texts in zip(norm_rows, body_text):
        lines.append(render(texts, cells, False))

    return "\n".join(line.rstrip() for line in lines)
