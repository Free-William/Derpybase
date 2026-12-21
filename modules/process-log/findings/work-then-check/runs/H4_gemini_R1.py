from __future__ import annotations


def mark_fenced_lines(lines: list[str]) -> list[tuple[str, bool]]:
    """Tag each line with whether it belongs to a fenced block (R1).

    A line whose content, after stripping whitespace, starts with "```" opens a
    fenced block, and the next such line closes it. Fence lines and every line
    between them are kept verbatim with ``is_fenced=True`` so later steps skip
    them. An unclosed fence runs to the end of the input.
    """
    result: list[tuple[str, bool]] = []
    in_fence = False
    for line in lines:
        is_fence_line = line.strip().startswith("```")
        if in_fence:
            result.append((line, True))
            if is_fence_line:
                in_fence = False
        elif is_fence_line:
            in_fence = True
            result.append((line, True))
        else:
            result.append((line, False))
    return result
