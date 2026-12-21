"""Requirement R4: inline code splitting and protection."""

from __future__ import annotations

from typing import Callable, NamedTuple


class InlineSegment(NamedTuple):
    """A contiguous slice of a line, either inline code or ordinary text."""

    text: str
    is_code: bool


def split_inline_code(line: str) -> list[InlineSegment]:
    """Split a line into ordinary-text and inline-code segments per R4.

    Backticks pair up left to right. Each paired span (backticks included) is
    emitted with ``is_code=True`` so downstream rules (R5 to R12) never modify
    it or inspect its contents. A trailing unpaired backtick is ordinary text
    and stays attached to the surrounding ordinary-text piece rather than
    splitting it.
    """
    if "`" not in line:
        return [InlineSegment(line, False)] if line else []

    parts = line.split("`")
    num_backticks = len(parts) - 1
    num_pairs = num_backticks // 2

    segments: list[InlineSegment] = []
    for i in range(num_pairs):
        before = parts[2 * i]
        if before:
            segments.append(InlineSegment(before, False))
        segments.append(InlineSegment(f"`{parts[2 * i + 1]}`", True))

    tail_index = 2 * num_pairs
    if num_backticks % 2 == 1:
        tail = f"{parts[tail_index]}`{parts[tail_index + 1]}"
    else:
        tail = parts[tail_index]

    if tail:
        segments.append(InlineSegment(tail, False))

    return segments


def apply_to_text_segments(
    segments: list[InlineSegment],
    transform: Callable[[str], str],
) -> list[InlineSegment]:
    """Apply ``transform`` independently to each ordinary-text segment per R4.

    Inline-code segments are copied unchanged and never passed to ``transform``.
    Segment boundaries are preserved so later steps (such as R11) can still
    tell inline code apart from ordinary text.
    """
    result: list[InlineSegment] = []
    for segment in segments:
        if segment.is_code:
            result.append(segment)
        else:
            transformed = transform(segment.text)
            if transformed:
                result.append(InlineSegment(transformed, False))
    return result


def join_inline_segments(segments: list[InlineSegment]) -> str:
    """Reassemble inline segments back into a single line."""
    return "".join(segment.text for segment in segments)


def apply_outside_code(line: str, transform: Callable[[str], str]) -> str:
    """Apply ``transform`` to each non-code piece of ``line`` on its own per R4."""
    return join_inline_segments(
        apply_to_text_segments(split_inline_code(line), transform)
    )
