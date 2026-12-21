"""Plain-text tidier implementing requirements R1 through R12."""

from __future__ import annotations

import re
from typing import Callable, NamedTuple

_SPACES_OR_TABS_RE = re.compile(r"[ \t]+")
_SPACES_BEFORE_PUNCT_RE = re.compile(r" +([,.;:!?])")
_THREE_DOTS_RE = re.compile(r"(?<!\.)\.\.\.(?!\.)")
_EM_DASH_RE = re.compile(r"(?<=[^\s-])[ \t]*--[ \t]*(?=[^\s-])")
_STANDALONE_I_RE = re.compile(r"""(?<![^ ,;:!?'"])i(?![^ ,;:!?'"])""")
_ASCII_WORD_RE = re.compile(r"[A-Za-z]+")

_ABBREVIATIONS = ("e.g.", "i.e.", "etc.", "vs.", "Dr.", "Mr.", "Ms.")
_SENTENCE_ENDERS = frozenset(".!?")


class _InlineSegment(NamedTuple):
    text: str
    is_code: bool


def _mark_fenced_lines(lines: list[str]) -> list[tuple[str, bool]]:
    """R1: Tag each line with whether it belongs to a fenced block."""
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


def _collapse_blank_lines(
    tagged_lines: list[tuple[str, bool]],
) -> list[tuple[str, bool]]:
    """R3: Collapse runs of blank lines outside fences and trim outer blanks."""
    result: list[tuple[str, bool]] = []
    pending_blank = False

    for line, is_fenced in tagged_lines:
        if is_fenced:
            if pending_blank:
                result.append(("", False))
                pending_blank = False
            result.append((line, True))
        elif line.strip() == "":
            if result:
                pending_blank = True
        else:
            if pending_blank:
                result.append(("", False))
                pending_blank = False
            result.append((line, False))

    return result


def _split_inline_code(line: str) -> list[_InlineSegment]:
    """R4: Split a line into ordinary-text and inline-code segments."""
    if "`" not in line:
        return [_InlineSegment(line, False)] if line else []

    parts = line.split("`")
    num_backticks = len(parts) - 1
    num_pairs = num_backticks // 2

    segments: list[_InlineSegment] = []
    for i in range(num_pairs):
        before = parts[2 * i]
        if before:
            segments.append(_InlineSegment(before, False))
        segments.append(_InlineSegment(f"`{parts[2 * i + 1]}`", True))

    tail_index = 2 * num_pairs
    if num_backticks % 2 == 1:
        tail = f"{parts[tail_index]}`{parts[tail_index + 1]}"
    else:
        tail = parts[tail_index]

    if tail:
        segments.append(_InlineSegment(tail, False))

    return segments


def _apply_to_text_segments(
    segments: list[_InlineSegment],
    transform: Callable[[str], str],
) -> list[_InlineSegment]:
    """R4: Apply a transform independently to each ordinary-text segment."""
    result: list[_InlineSegment] = []
    for segment in segments:
        if segment.is_code:
            result.append(segment)
        else:
            transformed = transform(segment.text)
            if transformed:
                result.append(_InlineSegment(transformed, False))
    return result


def _collapse_spaces_and_tabs(text: str) -> str:
    """R2: Collapse runs of spaces or tabs inside a non-code piece to one space."""
    return _SPACES_OR_TABS_RE.sub(" ", text)


def _remove_spaces_before_punctuation(text: str) -> str:
    """R5: Remove spaces directly before , . ; : ! ?."""
    return _SPACES_BEFORE_PUNCT_RE.sub(r"\1", text)


def _space_after_punct_before_letter(text: str) -> str:
    """R6: Insert one space after ',', ';', or ':' directly followed by a letter."""
    out: list[str] = []
    n = len(text)
    for i, ch in enumerate(text):
        out.append(ch)
        if ch in ",;:" and i + 1 < n and text[i + 1].isalpha():
            out.append(" ")
    return "".join(out)


def _three_dots_to_ellipsis(text: str) -> str:
    """R7: Replace runs of exactly three dots with the ellipsis character."""
    return _THREE_DOTS_RE.sub("\u2026", text)


def _double_hyphen_to_em_dash(text: str) -> str:
    """R8: Replace '--' between non-space, non-hyphen characters with ' — '."""
    return _EM_DASH_RE.sub(" \u2014 ", text)


def _capitalize_standalone_i(text: str) -> str:
    """R9: Replace standalone lowercase 'i' with 'I'."""
    return _STANDALONE_I_RE.sub("I", text)


def _is_letter_or_apostrophe(ch: str) -> bool:
    return ch == "'" or ch.isalpha()


def _remove_repeated_words(text: str) -> str:
    """R10: Drop an ASCII word immediately repeated after one space (case-insensitive)."""
    out: list[str] = []
    cursor = 0
    prev_word: str | None = None
    prev_end = -1
    n = len(text)

    for match in _ASCII_WORD_RE.finditer(text):
        start, end = match.span()
        if start > 0 and _is_letter_or_apostrophe(text[start - 1]):
            continue
        if end < n and _is_letter_or_apostrophe(text[end]):
            continue

        word_lower = match.group(0).lower()
        if (
            prev_word is not None
            and start == prev_end + 1
            and text[prev_end] == " "
            and word_lower == prev_word
        ):
            cursor = end
            prev_end = end
        else:
            out.append(text[cursor:end])
            cursor = end
            prev_word = word_lower
            prev_end = end

    out.append(text[cursor:])
    return "".join(out)


def _curly_double_quotes(text: str) -> str:
    """R12: Convert straight double quotes to curly quotes."""
    if '"' not in text:
        return text
    out: list[str] = []
    for i, ch in enumerate(text):
        if ch == '"':
            if i == 0 or text[i - 1] in (" ", "(", "["):
                out.append("\u201c")
            else:
                out.append("\u201d")
        else:
            out.append(ch)
    return "".join(out)


def _transform_text_piece(piece: str) -> str:
    """Apply per-piece rules R2 (internal whitespace), R5-R10, and R12 in order."""
    piece = _collapse_spaces_and_tabs(piece)
    piece = _remove_spaces_before_punctuation(piece)
    piece = _space_after_punct_before_letter(piece)
    piece = _three_dots_to_ellipsis(piece)
    piece = _double_hyphen_to_em_dash(piece)
    piece = _capitalize_standalone_i(piece)
    piece = _remove_repeated_words(piece)
    piece = _curly_double_quotes(piece)
    return piece


def _is_abbreviation_dot(piece: str, dot_index: int) -> bool:
    """Return True if piece[dot_index] ('.') ends one of R11's abbreviations."""
    prefix = piece[: dot_index + 1]
    for abbr in _ABBREVIATIONS:
        if prefix.endswith(abbr):
            start = dot_index + 1 - len(abbr)
            if start == 0:
                return True
            prev = piece[start - 1]
            if not (prev.isalnum() or prev in ("_", ".")):
                return True
    return False


def _ends_sentence(segments: list[_InlineSegment]) -> bool:
    """Return True if a non-blank line outside fences ends a sentence (R11)."""
    if not segments:
        return False
    last_text, is_code = segments[-1]
    if is_code or not last_text:
        return False
    last_char = last_text[-1]
    if last_char not in _SENTENCE_ENDERS:
        return False
    if last_char == "." and _is_abbreviation_dot(last_text, len(last_text) - 1):
        return False
    return True


def _capitalize_piece(piece: str, capitalize_start: bool) -> str:
    """Capitalize sentence starts within a single non-code text piece (R11)."""
    cap_indices: set[int] = set()
    if capitalize_start and piece:
        cap_indices.add(0)

    limit = len(piece) - 2
    for i in range(limit):
        ch = piece[i]
        if ch in _SENTENCE_ENDERS and piece[i + 1] == " ":
            if ch == "." and _is_abbreviation_dot(piece, i):
                continue
            cap_indices.add(i + 2)

    if not cap_indices:
        return piece

    chars = list(piece)
    for idx in cap_indices:
        ch = chars[idx]
        if "a" <= ch <= "z":
            chars[idx] = ch.upper()
    return "".join(chars)


def tidy(text: str) -> str:
    """Clean up plain text according to requirements R1 through R12."""
    tagged = _mark_fenced_lines(text.split("\n"))
    collapsed = _collapse_blank_lines(tagged)

    result: list[str] = []
    at_paragraph_start = True
    prev_ended_sentence = False

    for line, is_fenced in collapsed:
        if is_fenced:
            result.append(line)
            at_paragraph_start = True
            prev_ended_sentence = False
            continue

        stripped = line.strip()
        if not stripped:
            result.append("")
            at_paragraph_start = True
            prev_ended_sentence = False
            continue

        segments = _apply_to_text_segments(
            _split_inline_code(stripped),
            _transform_text_piece,
        )

        line_starts_sentence = at_paragraph_start or prev_ended_sentence
        out_parts: list[str] = []
        for seg_idx, segment in enumerate(segments):
            if segment.is_code:
                out_parts.append(segment.text)
            else:
                out_parts.append(
                    _capitalize_piece(
                        segment.text,
                        capitalize_start=(seg_idx == 0 and line_starts_sentence),
                    )
                )

        result.append("".join(out_parts))
        at_paragraph_start = False
        prev_ended_sentence = _ends_sentence(segments)

    return "\n".join(result)
