from __future__ import annotations

import re

_ABBREVIATIONS = ("e.g.", "i.e.", "etc.", "vs.", "Dr.", "Mr.", "Ms.")

_R2_SPACES_TABS = re.compile(r"[ \t]+")
_R5_SPACE_BEFORE_PUNCT = re.compile(r" +([,.;:!?])")
_R7_THREE_DOTS = re.compile(r"(?<!\.)\.\.\.(?!\.)")
_R8_DOUBLE_HYPHEN = re.compile(r"([^ -]) *-- *(?=[^ -])")
_R9_STANDALONE_I = re.compile(r"(?<![^ ,;:!?'\"])i(?![^ ,;:!?'\"])")
_R10_ASCII_WORD = re.compile(r"[A-Za-z]+")


def _split_inline_code(line: str) -> list[tuple[bool, str]]:
    """Split a line into alternating (is_code, segment) pairs.

    Backticks pair left to right; a trailing unpaired backtick stays ordinary text.
    The returned list always begins and ends with a non-code segment (possibly empty).
    """
    positions = [i for i, ch in enumerate(line) if ch == "`"]
    pair_count = len(positions) // 2
    if pair_count == 0:
        return [(False, line)]

    parts: list[tuple[bool, str]] = []
    pos = 0
    for idx in range(0, pair_count * 2, 2):
        start = positions[idx]
        end = positions[idx + 1] + 1
        parts.append((False, line[pos:start]))
        parts.append((True, line[start:end]))
        pos = end
    parts.append((False, line[pos:]))
    return parts


def _apply_r6(s: str) -> str:
    out: list[str] = []
    n = len(s)
    for i, ch in enumerate(s):
        out.append(ch)
        if ch in ",;:" and i + 1 < n and s[i + 1].isalpha():
            out.append(" ")
    return "".join(out)


def _apply_r10(s: str) -> str:
    n = len(s)
    out: list[str] = []
    cursor = 0
    prev_end: int | None = None
    prev_lower: str | None = None

    for match in _R10_ASCII_WORD.finditer(s):
        start, end = match.start(), match.end()
        left_ok = start == 0 or not (s[start - 1].isalpha() or s[start - 1] == "'")
        right_ok = end == n or not (s[end].isalpha() or s[end] == "'")
        if not (left_ok and right_ok):
            continue

        word_lower = match.group(0).lower()
        if (
            prev_end is not None
            and start == prev_end + 1
            and s[prev_end] == " "
            and word_lower == prev_lower
        ):
            cursor = end
            prev_end = end
        else:
            out.append(s[cursor:end])
            cursor = end
            prev_end = end
            prev_lower = word_lower

    out.append(s[cursor:])
    return "".join(out)


def _apply_r12(s: str) -> str:
    if '"' not in s:
        return s
    out: list[str] = []
    for i, ch in enumerate(s):
        if ch == '"':
            if i == 0 or s[i - 1] in " ([":
                out.append("\u201c")
            else:
                out.append("\u201d")
        else:
            out.append(ch)
    return "".join(out)


def _clean_text_piece(piece: str) -> str:
    if not piece:
        return piece
    # R2: collapse runs of spaces or tabs inside non-code text to a single space.
    s = _R2_SPACES_TABS.sub(" ", piece)
    # R5: remove spaces directly before , . ; : ! ?
    s = _R5_SPACE_BEFORE_PUNCT.sub(r"\1", s)
    # R6: add one space after , ; : directly followed by a letter.
    s = _apply_r6(s)
    # R7: exactly three dots become ellipsis (U+2026).
    s = _R7_THREE_DOTS.sub("\u2026", s)
    # R8: two hyphens between non-space, non-hyphen chars become " — ".
    s = _R8_DOUBLE_HYPHEN.sub(lambda m: f"{m.group(1)} \u2014 ", s)
    # R9: standalone "i" becomes "I".
    s = _R9_STANDALONE_I.sub("I", s)
    # R10: drop immediately repeated ASCII words after one space (case-insensitive).
    s = _apply_r10(s)
    # R12: straight double quotes become curly quotes.
    s = _apply_r12(s)
    return s


def _is_non_ending_dot(piece: str, dot_idx: int) -> bool:
    for abbr in _ABBREVIATIONS:
        start = dot_idx - len(abbr) + 1
        if start >= 0 and piece[start : dot_idx + 1] == abbr:
            if start == 0 or not (piece[start - 1].isalnum() or piece[start - 1] == "."):
                return True
    return False


def _piece_ends_sentence(piece: str) -> bool:
    if not piece:
        return False
    last = piece[-1]
    if last in "!?":
        return True
    if last == ".":
        return not _is_non_ending_dot(piece, len(piece) - 1)
    return False


def _capitalize_ascii_lower(ch: str) -> str:
    if "a" <= ch <= "z":
        return ch.upper()
    return ch


def _apply_r11_to_parts(
    parts: list[tuple[bool, str]],
    line_starts_sentence: bool,
) -> list[tuple[bool, str]]:
    new_parts: list[tuple[bool, str]] = []
    for part_idx, (is_code, seg) in enumerate(parts):
        if is_code or not seg:
            new_parts.append((is_code, seg))
            continue

        cap_indices: set[int] = set()
        if part_idx == 0 and line_starts_sentence:
            cap_indices.add(0)

        n = len(seg)
        for i in range(n - 2):
            if seg[i + 1] != " ":
                continue
            ch = seg[i]
            if ch in "!?" or (ch == "." and not _is_non_ending_dot(seg, i)):
                cap_indices.add(i + 2)

        if cap_indices:
            chars = list(seg)
            for idx in cap_indices:
                chars[idx] = _capitalize_ascii_lower(chars[idx])
            seg = "".join(chars)

        new_parts.append((False, seg))
    return new_parts


def tidy(text: str) -> str:
    raw_lines = text.split("\n")
    parsed: list[tuple[str, str | list[tuple[bool, str]]]] = []
    in_fence = False

    for raw_line in raw_lines:
        is_fence_marker = raw_line.strip().startswith("```")
        if in_fence:
            parsed.append(("fence", raw_line))
            if is_fence_marker:
                in_fence = False
            continue
        if is_fence_marker:
            parsed.append(("fence", raw_line))
            in_fence = True
            continue

        stripped = raw_line.strip()
        if not stripped:
            parsed.append(("blank", ""))
            continue

        parts = _split_inline_code(stripped)
        cleaned_parts = [
            (True, seg) if is_code else (False, _clean_text_piece(seg))
            for is_code, seg in parts
        ]
        parsed.append(("text", cleaned_parts))

    # R3: collapse runs of blank lines outside fences and trim leading/trailing blanks.
    kept: list[tuple[str, str | list[tuple[bool, str]]]] = []
    for kind, payload in parsed:
        if kind == "blank" and (not kept or kept[-1][0] == "blank"):
            continue
        kept.append((kind, payload))
    while kept and kept[-1][0] == "blank":
        kept.pop()

    # R11: capitalize sentence starts after R5-R10 and R12.
    output_lines: list[str] = []
    prev_kind: str | None = None
    prev_ended_sentence = False

    for kind, payload in kept:
        if kind == "fence":
            assert isinstance(payload, str)
            output_lines.append(payload)
            prev_kind = "fence"
            prev_ended_sentence = False
        elif kind == "blank":
            output_lines.append("")
            prev_kind = "blank"
            prev_ended_sentence = False
        else:
            assert isinstance(payload, list)
            starts_paragraph = prev_kind != "text"
            line_starts_sentence = starts_paragraph or prev_ended_sentence
            ended_sentence = _piece_ends_sentence(payload[-1][1])
            updated_parts = _apply_r11_to_parts(payload, line_starts_sentence)
            output_lines.append("".join(seg for _, seg in updated_parts))
            prev_kind = "text"
            prev_ended_sentence = ended_sentence

    return "\n".join(output_lines)
