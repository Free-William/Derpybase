def _display(value):
    """Return the text shown for a cell (headers and values alike)."""
    if value is None:
        return ""
    if isinstance(value, bool):
        return "yes" if value else "no"
    if isinstance(value, int):
        return str(value)
    if isinstance(value, float):
        return f"{value:.2f}"
    return str(value)


def _is_number(value):
    return isinstance(value, (int, float)) and not isinstance(value, bool)


def format_table(headers: list, rows: list) -> str:
    ncols = len(headers)

    norm_rows = []
    for row in rows:
        row = list(row)
        if len(row) > ncols:
            raise ValueError(
                f"row has {len(row)} cells but there are only {ncols} headers"
            )
        row = row + [None] * (ncols - len(row))
        norm_rows.append(row)

    header_cells = [_display(h) for h in headers]
    body = [[_display(v) for v in row] for row in norm_rows]

    widths = [len(cell) for cell in header_cells]
    for cells in body:
        for i, cell in enumerate(cells):
            if len(cell) > widths[i]:
                widths[i] = len(cell)

    def fmt_line(cells, right_flags):
        parts = []
        for i, cell in enumerate(cells):
            if right_flags[i]:
                parts.append(cell.rjust(widths[i]))
            else:
                parts.append(cell.ljust(widths[i]))
        return " | ".join(parts).rstrip()

    lines = [fmt_line(header_cells, [False] * ncols)]
    lines.append("-+-".join("-" * w for w in widths))
    for raw, cells in zip(norm_rows, body):
        right_flags = [_is_number(v) for v in raw]
        lines.append(fmt_line(cells, right_flags))

    return "\n".join(lines)
