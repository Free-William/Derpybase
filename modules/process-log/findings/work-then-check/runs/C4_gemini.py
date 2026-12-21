"""Clean up plain text written by people."""

from __future__ import annotations

import re


def _is_fence_line(line: str) -> bool:
    return line.strip().startswith("```")


def _split_inline_code(line: str) -> list[tuple[str, bool]]:
    """Split a line into (segment, is_code) tuples.

    Backticks pair up left to right; a last unpaired backtick is ordinary text.
    """
    segments: list[tuple[str, bool]] = []
    pos = 0
    n = len(line)
    while pos < n:
        open_idx = line.find("`", pos)
        if open_idx == -1:
            segments.append((line[pos:], False))
            break
        close_idx = line.find("`", open_idx + 1)
        if close_idx == -1:
            segments.append((line[pos:], False))
            break
        if open_idx > pos:
            segments.append((line[pos:open_idx], False))
        segments.append((line[open_idx : close_idx + 1], True))
        pos = close_idx + 1
    return segments


def _normalize_whitespace_segments(line: str) -> list[tuple[str, bool]]:
    stripped = line.strip()
    if not stripped:
        return []
    segments = _split_inline_code(stripped)
    return [
        (seg if is_code else re.sub(r"[ \t]+", " ", seg), is_code)
        for seg, is_code in segments
    ]


_ASCII_WORD_RE = re.compile(r"[A-Za-z]+")
_ABBREVS = ("e.g.", "i.e.", "etc.", "vs.", "Dr.", "Mr.", "Ms.")


def _add_space_after_punct(piece: str) -> str:
    out: list[str] = []
    n = len(piece)
    for i, ch in enumerate(piece):
        out.append(ch)
        if ch in ",;:" and i + 1 < n and piece[i + 1].isalpha():
            out.append(" ")
    return "".join(out)


def _dedupe_repeated_words(piece: str) -> str:
    n = len(piece)
    out: list[str] = []
    pos = 0
    while pos < n:
        m = _ASCII_WORD_RE.search(piece, pos)
        if m is None:
            out.append(piece[pos:])
            break
        start, end = m.start(), m.end()
        word = m.group(0)
        left_ok = start == 0 or (
            not piece[start - 1].isalpha() and piece[start - 1] != "'"
        )
        right_ok = end == n or (
            not piece[end].isalpha() and piece[end] != "'"
        )
        if not (left_ok and right_ok):
            out.append(piece[pos:end])
            pos = end
            continue

        out.append(piece[pos:end])
        pos = end
        word_lower = word.lower()
        word_len = len(word)
        while pos < n and piece[pos] == " ":
            rep_start = pos + 1
            rep_end = rep_start + word_len
            if (
                rep_end <= n
                and piece[rep_start:rep_end].isascii()
                and piece[rep_start:rep_end].lower() == word_lower
                and (
                    rep_end == n
                    or (not piece[rep_end].isalpha() and piece[rep_end] != "'")
                )
            ):
                pos = rep_end
            else:
                break
    return "".join(out)


def _curl_double_quotes(piece: str) -> str:
    if '"' not in piece:
        return piece
    out: list[str] = []
    for i, ch in enumerate(piece):
        if ch == '"':
            if i == 0 or piece[i - 1] in " ([":
                out.append("\u201c")
            else:
                out.append("\u201d")
        else:
            out.append(ch)
    return "".join(out)


def _clean_text_piece(piece: str) -> str:
    # R5: remove spaces directly before , . ; : ! ?
    piece = re.sub(r" +([,.;:!?])", r"\1", piece)
    # R6: add one space after , ; : directly followed by a letter
    piece = _add_space_after_punct(piece)
    # R7: exactly three dots -> ellipsis (U+2026)
    piece = re.sub(r"(?<!\.)\.\.\.(?!\.)", "\u2026", piece)
    # R8: two hyphens between non-space, non-hyphen chars -> " — " (U+2014)
    piece = re.sub(r"([^ -]) *-- *(?=[^ -])", "\\1 \u2014 ", piece)
    # R9: standalone "i" -> "I"
    piece = re.sub(r"""(?<![^ ,;:!?'"])i(?![^ ,;:!?'"])""", "I", piece)
    # R10: immediately repeated ASCII words (case-insensitive) -> keep first
    piece = _dedupe_repeated_words(piece)
    # R12: straight double quotes -> curly (U+201C / U+201D)
    piece = _curl_double_quotes(piece)
    return piece


def _process_plain_segments(
    segments: list[tuple[str, bool]],
) -> list[tuple[str, bool]]:
    return [
        (seg if is_code else _clean_text_piece(seg), is_code)
        for seg, is_code in segments
    ]


def _is_abbrev_dot(line_str: str, is_code_char: list[bool], dot_idx: int) -> bool:
    for abbr in _ABBREVS:
        start = dot_idx - len(abbr) + 1
        if start < 0:
            continue
        if line_str[start : dot_idx + 1] != abbr:
            continue
        if any(is_code_char[start : dot_idx + 1]):
            continue
        if start == 0 or (
            not is_code_char[start - 1]
            and not line_str[start - 1].isalnum()
            and line_str[start - 1] != "."
        ):
            return True
    return False


def _line_ends_sentence(line_str: str, is_code_char: list[bool]) -> bool:
    if not line_str:
        return False
    last_idx = len(line_str) - 1
    if is_code_char[last_idx]:
        return False
    last_ch = line_str[last_idx]
    if last_ch in "!?":
        return True
    if last_ch == ".":
        return not _is_abbrev_dot(line_str, is_code_char, last_idx)
    return False


def _capitalize_line(
    segments: list[tuple[str, bool]], start_is_sentence_start: bool
) -> tuple[str, bool]:
    line_str = "".join(seg for seg, _ in segments)
    is_code_char: list[bool] = []
    for seg, is_code in segments:
        is_code_char.extend([is_code] * len(seg))

    n = len(line_str)
    cap_indices: set[int] = set()

    if start_is_sentence_start and n > 0:
        cap_indices.add(0)

    for i in range(n - 2):
        if is_code_char[i] or is_code_char[i + 1]:
            continue
        ch = line_str[i]
        if line_str[i + 1] != " ":
            continue
        if ch in "!?":
            cap_indices.add(i + 2)
        elif ch == "." and not _is_abbrev_dot(line_str, is_code_char, i):
            cap_indices.add(i + 2)

    chars = list(line_str)
    for idx in cap_indices:
        if not is_code_char[idx] and "a" <= chars[idx] <= "z":
            chars[idx] = chars[idx].upper()

    ends_sentence = _line_ends_sentence(line_str, is_code_char)
    return "".join(chars), ends_sentence


def _collapse_blank_lines(
    records: list[tuple[str, list[tuple[str, bool]] | None, str]],
) -> list[tuple[str, list[tuple[str, bool]] | None, str]]:
    collapsed: list[tuple[str, list[tuple[str, bool]] | None, str]] = []
    prev_blank_plain = False
    for raw, segments, kind in records:
        is_blank_plain = kind == "plain" and not segments
        if is_blank_plain:
            if not prev_blank_plain:
                collapsed.append((raw, segments, kind))
            prev_blank_plain = True
        else:
            collapsed.append((raw, segments, kind))
            prev_blank_plain = False

    start = 0
    while start < len(collapsed) and collapsed[start][2] == "plain" and not collapsed[start][1]:
        start += 1
    end = len(collapsed)
    while end > start and collapsed[end - 1][2] == "plain" and not collapsed[end - 1][1]:
        end -= 1
    return collapsed[start:end]


def tidy(text: str) -> str:
    """Clean up plain text according to the formatting rules."""
    lines = text.split("\n")
    records: list[tuple[str, list[tuple[str, bool]] | None, str]] = []
    in_fence = False

    for line in lines:
        if _is_fence_line(line):
            in_fence = not in_fence
            records.append((line, None, "fence"))
        elif in_fence:
            records.append((line, None, "fenced"))
        else:
            segments = _normalize_whitespace_segments(line)
            if segments:
                segments = _process_plain_segments(segments)
            records.append((line, segments, "plain"))

    records = _collapse_blank_lines(records)

    output_lines: list[str] = []
    prev_kind: str | None = None
    prev_ended_sentence = False

    for raw, segments, kind in records:
        if segments is None:
            output_lines.append(raw)
            prev_kind = kind
            prev_ended_sentence = False
        elif not segments:
            output_lines.append("")
            prev_kind = "blank"
            prev_ended_sentence = False
        else:
            is_para_start = prev_kind in (None, "blank", "fence")
            start_is_sentence_start = is_para_start or prev_ended_sentence
            cleaned_line, prev_ended_sentence = _capitalize_line(
                segments, start_is_sentence_start
            )
            output_lines.append(cleaned_line)
            prev_kind = "plain"

    return "\n".join(output_lines)
