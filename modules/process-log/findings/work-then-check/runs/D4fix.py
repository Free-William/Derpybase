"""Clean up plain text written by people. See tidy()."""

import re

_ABBREVIATIONS = frozenset({"i.e", "e.g", "etc", "vs", "Dr", "Mr", "Ms"})

_SPACE_RUN = re.compile(r"[ \t]+")
_SPACE_BEFORE_PUNCT = re.compile(r" +(?=[,.;:!?])")
_SPACE_AFTER_PUNCT = re.compile(r"([,;:])(?=[^\W\d_])")
_ELLIPSIS = re.compile(r"(?<!\.)\.\.\.(?!\.)")
_DOUBLE_HYPHEN = re.compile(r"(?<=[^ \-])[ ]*--[ ]*(?=[^ \-])")
_LONE_I = re.compile(r"""(?:^|(?<=[ ,;:!?'"]))i(?=\Z|[ ,;:!?'"])""")
_REPEATED_WORD = re.compile(
    r"""(?<![A-Za-z'])([A-Za-z]+)(?:[ ]\1(?![A-Za-z']))+""", re.IGNORECASE
)
_TAIL_WORD = re.compile(r"[A-Za-z.]*\Z")


def _curl_quotes(piece):
    out = []
    for k, ch in enumerate(piece):
        if ch == '"':
            if k == 0 or piece[k - 1] in " ([":
                out.append("\u201c")
            else:
                out.append("\u201d")
        else:
            out.append(ch)
    return "".join(out)


def _space_after_punct(m):
    # R6: add one space only when the next character is a letter
    # (so symbols such as superscript two are left alone).
    nxt = m.string[m.end()]
    return m.group(1) + " " if nxt.isalpha() else m.group(1)


def _rewrite_piece(p):
    # R5, R6, R7, R8, R9, R10, R12 applied to one text piece (outside code spans).
    p = _SPACE_BEFORE_PUNCT.sub("", p)
    p = _SPACE_AFTER_PUNCT.sub(_space_after_punct, p)
    p = _ELLIPSIS.sub("\u2026", p)
    p = _DOUBLE_HYPHEN.sub(" \u2014 ", p)
    p = _SPACE_BEFORE_PUNCT.sub("", p)  # R5 again: R8 must not leave a space before punctuation
    p = _LONE_I.sub("I", p)
    p = _REPEATED_WORD.sub(lambda m: m.group(1), p)
    return _curl_quotes(p)


def _clean_line(line):
    """R2 plus R4 segmentation and the per-piece rules.

    Returns (text, mask) where mask[i] is True when text[i] is inside a
    code span, or None if the line is blank.
    """
    marks = [i for i, c in enumerate(line) if c == "`"]
    if len(marks) % 2:
        marks.pop()  # last unpaired backtick is ordinary text
    pieces = []
    pos = 0
    for start, end in zip(marks[0::2], marks[1::2]):
        if start > pos:
            pieces.append((False, line[pos:start]))
        pieces.append((True, line[start:end + 1]))
        pos = end + 1
    if pos < len(line):
        pieces.append((False, line[pos:]))

    # R2: collapse space/tab runs outside code, strip line ends.
    pieces = [(code, t if code else _SPACE_RUN.sub(" ", t)) for code, t in pieces]
    if pieces and not pieces[0][0]:
        pieces[0] = (False, pieces[0][1].lstrip())
    if pieces and not pieces[-1][0]:
        pieces[-1] = (False, pieces[-1][1].rstrip())
    pieces = [(code, t) for code, t in pieces if t]
    if not pieces:
        return None

    parts, mask = [], []
    for code, t in pieces:
        if not code:
            t = _rewrite_piece(t)
        parts.append(t)
        mask.extend([code] * len(t))
    return "".join(parts), mask


def _is_abbreviation_period(s, i):
    """True when the '.' at s[i] ends one of the listed abbreviations."""
    return _TAIL_WORD.search(s[:i]).group(0) in _ABBREVIATIONS


def _ends_sentence(s, mask):
    if not s:
        return False
    i = len(s) - 1
    if mask[i] or s[i] not in ".!?":
        return False
    return not (s[i] == "." and _is_abbreviation_period(s, i))


def _capitalize_sentence_starts(s, mask, at_start):
    """R11 for one output line. at_start means the line begins a sentence."""
    targets = set()
    if at_start and not mask[0]:
        targets.add(0)
    for i in range(len(s) - 2):
        if s[i] in ".!?" and s[i + 1] == " " and not mask[i] and not mask[i + 2]:
            if s[i] == "." and _is_abbreviation_period(s, i):
                continue
            targets.add(i + 2)
    chars = list(s)
    for j in targets:
        if "a" <= chars[j] <= "z":
            chars[j] = chars[j].upper()
    return "".join(chars)


def tidy(text: str) -> str:
    items = []  # ("raw", line) | ("blank",) | ("text", s, mask)
    in_fence = False
    for line in text.split("\n"):
        fence_line = line.strip().startswith("```")
        if in_fence:
            items.append(("raw", line))
            if fence_line:
                in_fence = False
            continue
        if fence_line:
            in_fence = True
            items.append(("raw", line))
            continue
        cleaned = _clean_line(line)
        if cleaned is None:
            # R3: collapse blank runs, drop leading blanks.
            if items and items[-1][0] != "blank":
                items.append(("blank",))
        else:
            items.append(("text", cleaned[0], cleaned[1]))
    while items and items[-1][0] == "blank":
        items.pop()

    out = []
    prev = None
    for item in items:
        if item[0] == "raw":
            out.append(item[1])
        elif item[0] == "blank":
            out.append("")
        else:
            s, mask = item[1], item[2]
            para_start = prev is None or prev[0] != "text"
            if para_start:
                at_start = True
            else:
                at_start = _ends_sentence(prev[1], prev[2])
            out.append(_capitalize_sentence_starts(s, mask, at_start))
        prev = item
    return "\n".join(out)
