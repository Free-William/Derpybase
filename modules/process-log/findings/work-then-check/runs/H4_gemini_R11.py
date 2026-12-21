"""Requirement R11: sentence start capitalization."""

from __future__ import annotations

_ABBREVIATIONS = ("e.g.", "i.e.", "etc.", "vs.", "Dr.", "Mr.", "Ms.")
_SENTENCE_ENDERS = frozenset(".!?")


def _split_inline_code(line: str) -> list[tuple[str, bool]]:
    """Split a line into (text, is_code) segments per R4 backtick pairing."""
    ticks = [i for i, ch in enumerate(line) if ch == "`"]
    if len(ticks) < 2:
        return [(line, False)] if line else []

    segments: list[tuple[str, bool]] = []
    pos = 0
    for k in range(0, len(ticks) - 1, 2):
        start, end = ticks[k], ticks[k + 1]
        if start > pos:
            segments.append((line[pos:start], False))
        segments.append((line[start : end + 1], True))
        pos = end + 1
    if pos < len(line):
        segments.append((line[pos:], False))
    return segments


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


def _ends_sentence(segments: list[tuple[str, bool]]) -> bool:
    """Return True if a non-blank line outside fences ends a sentence."""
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
    """Capitalize sentence starts within a single non-code text piece."""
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


def apply_r11(lines: list[str]) -> list[str]:
    """Apply R11 (sentence-start capitalization) to lines after R1-R10 and R12."""
    result: list[str] = []
    in_fence = False
    at_paragraph_start = True
    prev_ended_sentence = False

    for line in lines:
        if line.strip().startswith("```"):
            in_fence = not in_fence
            result.append(line)
            at_paragraph_start = True
            prev_ended_sentence = False
            continue

        if in_fence:
            result.append(line)
            at_paragraph_start = True
            prev_ended_sentence = False
            continue

        if not line.strip():
            result.append(line)
            at_paragraph_start = True
            prev_ended_sentence = False
            continue

        segments = _split_inline_code(line)
        line_starts_sentence = at_paragraph_start or prev_ended_sentence

        out_parts: list[str] = []
        for seg_idx, (seg_text, is_code) in enumerate(segments):
            if is_code:
                out_parts.append(seg_text)
            else:
                out_parts.append(
                    _capitalize_piece(
                        seg_text,
                        capitalize_start=(seg_idx == 0 and line_starts_sentence),
                    )
                )

        result.append("".join(out_parts))
        at_paragraph_start = False
        prev_ended_sentence = _ends_sentence(segments)

    return result
