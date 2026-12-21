from __future__ import annotations


def collapse_blank_lines(lines: list[str]) -> list[str]:
    """Apply R3: normalize blank lines outside fenced blocks.

    Outside fenced blocks (lines whose stripped content starts with "```"
    toggle fence state, with an unclosed fence running to the end):
    - Each run of blank lines (empty after stripping whitespace) collapses to
      a single empty line "".
    - Blank lines at the very start and very end of the output are removed.
    - Fence lines count as non-blank.
    - Fence lines and all lines inside fenced blocks are copied unchanged.
    """
    result: list[str] = []
    in_fence = False
    pending_blank = False

    for line in lines:
        is_fence = line.strip().startswith("```")

        if in_fence:
            result.append(line)
            if is_fence:
                in_fence = False
        elif is_fence:
            if pending_blank:
                result.append("")
                pending_blank = False
            result.append(line)
            in_fence = True
        elif line.strip() == "":
            if result:
                pending_blank = True
        else:
            if pending_blank:
                result.append("")
                pending_blank = False
            result.append(line)

    return result
