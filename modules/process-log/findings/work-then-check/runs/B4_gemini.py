from __future__ import annotations

import re

_ABBREVIATIONS = ("e.g.", "i.e.", "etc.", "vs.", "Dr.", "Mr.", "Ms.")

_RE_SPACES_TABS = re.compile(r"[ \t]+")
_RE_SPACE_BEFORE_PUNCT = re.compile(r" +(?=[.,;:!?])")
_RE_ELLIPSIS = re.compile(r"(?<!\.)\.{3}(?!\.)")
_RE_EM_DASH = re.compile(r"([^ -]) *-- *(?=[^ -])")
_RE_LONE_I = re.compile(r"""(?<![^ ,;:!?'"])i(?![^ ,;:!?'"])""")
_RE_ASCII_WORD = re.compile(r"[A-Za-z]+")


def _split_inline_code(line: str) -> list[tuple[bool, str]]:
    positions = [idx for idx, ch in enumerate(line) if ch == "`"]
    num_pairs = len(positions) // 2
    if num_pairs == 0:
        return [(False, line)] if line else []
    parts: list[tuple[bool, str]] = []
    cursor = 0
    for k in range(num_pairs):
        start = positions[2 * k]
        end = positions[2 * k + 1] + 1
        if start > cursor:
            parts.append((False, line[cursor:start]))
        parts.append((True, line[start:end]))
        cursor = end
    if cursor < len(line):
        parts.append((False, line[cursor:]))
    return parts


def _add_space_after_punct(piece: str) -> str:
    out: list[str] = []
    n = len(piece)
    for idx, ch in enumerate(piece):
        out.append(ch)
        if ch in ",;:" and idx + 1 < n and piece[idx + 1].isalpha():
            out.append(" ")
    return "".join(out)


def _remove_repeated_words(piece: str) -> str:
    n = len(piece)
    out: list[str] = []
    cursor = 0
    prev_word: str | None = None
    prev_end = -1

    for match in _RE_ASCII_WORD.finditer(piece):
        start, end = match.span()
        if start > 0 and (piece[start - 1].isalpha() or piece[start - 1] == "'"):
            continue
        if end < n and (piece[end].isalpha() or piece[end] == "'"):
            continue
        word_lower = match.group(0).lower()
        if prev_word is not None and start == prev_end + 1 and piece[prev_end] == " " and word_lower == prev_word:
            out.append(piece[cursor:prev_end])
            cursor = end
            prev_end = end
        else:
            prev_word = word_lower
            prev_end = end

    if cursor == 0:
        return piece
    out.append(piece[cursor:])
    return "".join(out)


def _curl_quotes(piece: str) -> str:
    if '"' not in piece:
        return piece
    out: list[str] = []
    for idx, ch in enumerate(piece):
        if ch == '"':
            if idx == 0 or piece[idx - 1] in " ([":
                out.append("\u201c")
            else:
                out.append("\u201d")
        else:
            out.append(ch)
    return "".join(out)


def _clean_piece(piece: str) -> str:
    piece = _RE_SPACES_TABS.sub(" ", piece)
    piece = _RE_SPACE_BEFORE_PUNCT.sub("", piece)
    piece = _add_space_after_punct(piece)
    piece = _RE_ELLIPSIS.sub("\u2026", piece)
    piece = _RE_EM_DASH.sub("\\1 \u2014 ", piece)
    piece = _RE_LONE_I.sub("I", piece)
    piece = _remove_repeated_words(piece)
    piece = _curl_quotes(piece)
    return piece


def _is_abbreviation_dot(piece: str, dot_idx: int) -> bool:
    prefix = piece[: dot_idx + 1]
    for abbr in _ABBREVIATIONS:
        if prefix.endswith(abbr):
            start = len(prefix) - len(abbr)
            if start == 0:
                return True
            prev_ch = prefix[start - 1]
            if not prev_ch.isalnum() and prev_ch != ".":
                return True
    return False


def _parts_end_sentence(parts: list[tuple[bool, str]]) -> bool:
    if not parts:
        return False
    is_code, text = parts[-1]
    if is_code or not text:
        return False
    last = text[-1]
    if last in "!?":
        return True
    if last == ".":
        return not _is_abbreviation_dot(text, len(text) - 1)
    return False


def _capitalize_parts(
    parts: list[tuple[bool, str]], line_starts_sentence: bool
) -> list[tuple[bool, str]]:
    result: list[tuple[bool, str]] = []
    for part_idx, (is_code, text) in enumerate(parts):
        if is_code:
            result.append((True, text))
            continue
        cap_indices: set[int] = set()
        if part_idx == 0 and line_starts_sentence and text:
            cap_indices.add(0)
        n = len(text)
        for i in range(n - 2):
            ch = text[i]
            if text[i + 1] == " ":
                if ch in "!?":
                    cap_indices.add(i + 2)
                elif ch == "." and not _is_abbreviation_dot(text, i):
                    cap_indices.add(i + 2)
        if cap_indices:
            chars = list(text)
            for idx in cap_indices:
                c = chars[idx]
                if "a" <= c <= "z":
                    chars[idx] = c.upper()
            text = "".join(chars)
        result.append((False, text))
    return result


def tidy(text: str) -> str:
    lines = text.split("\n")
    records: list[tuple[str, object]] = []
    in_fence = False

    for line in lines:
        is_fence_marker = line.strip().startswith("```")
        if in_fence:
            records.append(("fence", line))
            if is_fence_marker:
                in_fence = False
        elif is_fence_marker:
            in_fence = True
            records.append(("fence", line))
        else:
            stripped = line.strip()
            if not stripped:
                records.append(("blank", ""))
            else:
                parts = _split_inline_code(stripped)
                cleaned_parts = [
                    (is_code, chunk if is_code else _clean_piece(chunk))
                    for is_code, chunk in parts
                ]
                records.append(("text", cleaned_parts))

    collapsed: list[tuple[str, object]] = []
    for kind, value in records:
        if kind == "blank" and collapsed and collapsed[-1][0] == "blank":
            continue
        collapsed.append((kind, value))

    while collapsed and collapsed[0][0] == "blank":
        collapsed.pop(0)
    while collapsed and collapsed[-1][0] == "blank":
        collapsed.pop()

    output_lines: list[str] = []
    for idx, (kind, value) in enumerate(collapsed):
        if kind == "fence" or kind == "blank":
            output_lines.append(value)  # type: ignore[arg-type]
        else:
            parts = value  # type: ignore[assignment]
            if idx == 0 or collapsed[idx - 1][0] in ("blank", "fence"):
                line_starts_sentence = True
            else:
                line_starts_sentence = _parts_end_sentence(collapsed[idx - 1][1])  # type: ignore[arg-type]
            capped_parts = _capitalize_parts(parts, line_starts_sentence)
            output_lines.append("".join(chunk for _, chunk in capped_parts))

    return "\n".join(output_lines)
