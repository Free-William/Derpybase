"""Tidy plain text written by people. See tidy()."""

import re

_ABBREVIATIONS = {"e.g", "i.e", "etc", "vs", "Dr", "Mr", "Ms"}

# R2
_RUN_SPACES = re.compile(r"[ \t]+")
# R5
_R5 = re.compile(r" +(?=[,.;:!?])")
# R6
_R6 = re.compile(r"([,;:])(?=[^\W\d_])")
# R7
_R7 = re.compile(r"(?<!\.)\.\.\.(?!\.)")
# R8
_R8 = re.compile(r"(?<=[^ \-])[ ]*--[ ]*(?=[^ \-])")
# R9: "i" with each side a piece boundary, a space, or one of , ; : ! ? ' "
_NOT_BOUNDARY = "[^ ,;:!?'\"]"
_R9 = re.compile("(?<!" + _NOT_BOUNDARY + ")i(?!" + _NOT_BOUNDARY + ")")
# R10: repeated ASCII word after one space, ignoring case
_R10 = re.compile(r"(?<![A-Za-z'])([A-Za-z]+) \1(?![A-Za-z'])", re.IGNORECASE)
# R12: opening double quote after start, space, ( or [
_R12_OPEN = re.compile(r'(?<![^ (\[])"')


def _split(s):
    """Split a stripped line into (is_code, text) segments.

    Backticks pair up left to right; a last unpaired backtick is ordinary text.
    """
    ticks = [j for j, c in enumerate(s) if c == "`"]
    segs = []
    cur = 0
    for k in range(0, len(ticks) - 1, 2):
        a, b = ticks[k], ticks[k + 1]
        segs.append((False, s[cur:a]))
        segs.append((True, s[a:b + 1]))
        cur = b + 1
    segs.append((False, s[cur:]))
    return segs


def _text_rules(p):
    """Apply R5-R10 and R12 to one text piece (between code spans)."""
    p = _R5.sub("", p)
    p = _R6.sub(r"\1 ", p)
    p = _R7.sub("\u2026", p)
    p = _R8.sub(" \u2014 ", p)
    p = _R9.sub("I", p)
    while True:
        q = _R10.sub(r"\1", p)
        if q == p:
            break
        p = q
    p = _R12_OPEN.sub("\u201c", p)
    p = p.replace('"', "\u201d")
    return p


def _process_line(raw):
    """Apply R2 and the text rules to one outside-fence line.

    Returns (text, flags) where flags[i] is True if text[i] is inside inline code.
    """
    s = raw.strip()
    if not s:
        return "", []
    out_chars = []
    out_flags = []
    for is_code, piece in _split(s):
        if is_code:
            out_chars.extend(piece)
            out_flags.extend([True] * len(piece))
        else:
            p = _text_rules(_RUN_SPACES.sub(" ", piece))
            out_chars.extend(p)
            out_flags.extend([False] * len(p))
    return "".join(out_chars), out_flags


def _is_abbrev(prefix):
    """True if prefix ends with one of the listed abbreviations (case as written)."""
    m = re.search(r"(?<![A-Za-z.])((?:[A-Za-z]+\.)*[A-Za-z]+)$", prefix)
    return bool(m) and m.group(1) in _ABBREVIATIONS


def _ends(s, flags, i):
    """True if s[i] is a text character that ends a sentence (. ! or ?)."""
    if flags[i] or s[i] not in ".!?":
        return False
    if s[i] == ".":
        return not _is_abbrev(s[:i])
    return True


def _cap(s, flags, start_cap):
    """R11: capitalise sentence starts. Positions are judged on the unchanged text."""
    if not s:
        return s
    caps = set()
    if start_cap and not flags[0]:
        caps.add(0)
    for i in range(len(s) - 2):
        if (_ends(s, flags, i) and s[i + 1] == " "
                and not flags[i + 1] and not flags[i + 2]):
            caps.add(i + 2)
    chars = list(s)
    for idx in caps:
        if "a" <= chars[idx] <= "z":
            chars[idx] = chars[idx].upper()
    return "".join(chars)


def tidy(text: str) -> str:
    # Pass 1: classify lines. Fence lines ("F") and fenced content ("C") are kept
    # verbatim; outside lines ("T") are processed.
    entries = []
    in_fence = False
    for raw in text.split("\n"):
        if raw.strip().startswith("```"):
            entries.append(("F", raw))
            in_fence = not in_fence
        elif in_fence:
            entries.append(("C", raw))
        else:
            entries.append(("T", _process_line(raw)))

    # Pass 2: R3 - collapse blank runs outside fences, drop leading/trailing ones.
    out = []
    for kind, val in entries:
        if kind == "T":
            s, _flags = val
            if not s:
                if out and out[-1][0] != "B":
                    out.append(("B", None))
                continue
        out.append((kind, val))
    while out and out[-1][0] == "B":
        out.pop()

    # Pass 3: emit lines, applying R11 to outside lines that start a sentence.
    result = []
    prev = None
    for kind, val in out:
        if kind == "T":
            s, flags = val
            start_cap = (prev is None or prev[0] != "T"
                         or (bool(prev[1][0]) and _ends(prev[1][0], prev[1][1],
                                                        len(prev[1][0]) - 1)))
            result.append(_cap(s, flags, start_cap))
        elif kind == "B":
            result.append("")
        else:
            result.append(val)
        prev = (kind, val)
    return "\n".join(result)
