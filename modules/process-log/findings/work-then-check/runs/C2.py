def _is_number(value):
    return isinstance(value, (int, float)) and not isinstance(value, bool)


def _display(value):
    if value is None:
        return ""
    if isinstance(value, bool):
        return "yes" if value else "no"
    if isinstance(value, float):
        return f"{value:.2f}"
    return str(value)


def format_table(headers: list, rows: list) -> str:
    head = [str(h) for h in headers]
    ncols = len(head)

    # Body cells as (display text, is_number) pairs.
    body = []
    for row in rows:
        cells = list(row)
        if len(cells) > ncols:
            raise ValueError(f"row has {len(cells)} cells but there are {ncols} headers")
        # A short row is padded with empty (None) cells.
        cells += [None] * (ncols - len(cells))
        body.append([(_display(c), _is_number(c)) for c in cells])

    # Column width = longest displayed cell (header or value) in that column.
    widths = [len(h) for h in head]
    for row in body:
        for i, (text, _) in enumerate(row):
            if i < ncols:
                widths[i] = max(widths[i], len(text))

    # Numbers right-aligned, everything else (and all headers) left-aligned.
    def fmt_row(cells):
        out = []
        for i, (text, is_num) in enumerate(cells):
            if i >= ncols:
                continue
            out.append(text.rjust(widths[i]) if is_num else text.ljust(widths[i]))
        return " | ".join(out)

    lines = [" | ".join(h.ljust(widths[i]) for i, h in enumerate(head))]
    lines.append("-+-".join("-" * w for w in widths))
    for row in body:
        lines.append(fmt_row(row))
    # No trailing whitespace on any line; "\n" between lines, none at the end.
    lines = [line.rstrip() for line in lines]
    return "\n".join(lines)
