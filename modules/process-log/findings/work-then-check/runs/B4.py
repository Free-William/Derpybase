"""tidy(text) -- clean up plain text written by people. See /tmp/wc/task4.txt."""

import re

_ELLIPSIS = "\u2026"
_EM_DASH = "\u2014"
_OPEN_Q = "\u201c"
_CLOSE_Q = "\u201d"

# R5: spaces directly before , . ; : ! ?
_R5 = re.compile(r" +(?=[,.;:!?])")
# R6: , ; : directly followed by a letter gets one space after it
_R6 = re.compile(r"([,;:])(?=[^\W\d_])")
# R7: a run of exactly three dots
_R7 = re.compile(r"(?<!\.)\.\.\.(?!\.)")
# R8: exactly two hyphens between two non-space, non-hyphen characters
_R8 = re.compile(r"(?<=[^ \-])[ ]*(?<!-)--(?!-)[ ]*(?=[^ \-])")
# R9: the word "i" on its own
_R9 = re.compile(r"(?<![^ ,;:!?'\"])i(?![^ ,;:!?'\"])")
# R10: an ASCII word repeated after one space (ignoring case)
_R10 = re.compile(r"(?<![A-Za-z'])([A-Za-z]+)(?: \1(?![A-Za-z']))+", re.IGNORECASE)
# R11: abbreviations whose period does not end a sentence (case as written)
_ABBREV = re.compile(r"(?<![A-Za-z])(?:e\.g|i\.e|etc|vs|Dr|Mr|Ms)\.\Z")
# R2: runs of spaces or tabs
_WS_RUN = re.compile(r"[ \t]+")


def _is_abbrev(s):
    return _ABBREV.search(s) is not None


def _ends_sentence(s):
    if s.endswith("!") or s.endswith("?"):
        return True
    if s.endswith("."):
        return not _is_abbrev(s)
    return False


def _quotes(piece):
    # R12: " at piece start or after space, ( or [ opens; others close
    out = []
    for i, ch in enumerate(piece):
        if ch == '"':
            if i == 0 or piece[i - 1] in " ([":
                out.append(_OPEN_Q)
            else:
                out.append(_CLOSE_Q)
        else:
            out.append(ch)
    return "".join(out)


def _fix_piece(piece):
    # Rules R5-R10 and R12, applied to one text piece (outside inline code).
    piece = _R5.sub("", piece)
    piece = _R6.sub(r"\1 ", piece)
    piece = _R7.sub(_ELLIPSIS, piece)
    piece = _R8.sub(" " + _EM_DASH + " ", piece)
    piece = _R9.sub("I", piece)
    piece = _R10.sub(r"\1", piece)
    return _quotes(piece)


def _segments(line):
    # Split a line into (is_code, text) pieces. Backticks pair left to right;
    # a last unpaired backtick stays in ordinary text.
    ticks = [i for i, ch in enumerate(line) if ch == "`"]
    segs = []
    pos = 0
    for k in range(0, len(ticks) - 1, 2):
        start, end = ticks[k], ticks[k + 1]
        if start > pos:
            segs.append((False, line[pos:start]))
        segs.append((True, line[start:end + 1]))
        pos = end + 1
    if pos < len(line):
        segs.append((False, line[pos:]))
    return segs


def _process_line(line):
    # Returns (text, mask) where mask[i] is True when text[i] is inline code.
    segs = []
    for is_code, text in _segments(line):
        if is_code:
            segs.append((True, text))
        else:
            segs.append((False, _WS_RUN.sub(" ", text)))
    # R2: strip leading and trailing whitespace of the line (outside code)
    if segs and not segs[0][0]:
        segs[0] = (False, segs[0][1].lstrip())
    if segs and not segs[-1][0]:
        segs[-1] = (False, segs[-1][1].rstrip())
    chars = []
    mask = []
    for is_code, text in segs:
        if not text:
            continue
        if not is_code:
            text = _fix_piece(text)
        chars.append(text)
        mask.extend([is_code] * len(text))
    return "".join(chars), mask


def tidy(text: str) -> str:
    # Pass 1: classify lines. Fence lines and their contents are kept exactly.
    items = []
    in_fence = False
    for line in text.split("\n"):
        is_fence = line.strip().startswith("```")
        if in_fence:
            items.append(("fence", line))
            if is_fence:
                in_fence = False
            continue
        if is_fence:
            in_fence = True
            items.append(("fence", line))
            continue
        if line.strip() == "":
            items.append(("blank", None))
            continue
        items.append(("text", _process_line(line)))

    # R3: collapse blank runs; drop leading and trailing blanks.
    kept = []
    pending = False
    for kind, payload in items:
        if kind == "blank":
            pending = True
            continue
        if pending and kept:
            kept.append(("blank", None))
        pending = False
        kept.append((kind, payload))

    # R11: sentence-start capitals. Paragraph = run of text lines with no
    # blank or fence line between them.
    out = []
    prev = None  # previous text line in the same paragraph (before R11)
    for kind, payload in kept:
        if kind == "blank":
            out.append("")
            prev = None
        elif kind == "fence":
            out.append(payload)
            prev = None
        else:
            t, m = payload
            caps = set()
            if prev is None or _ends_sentence(prev):
                caps.add(0)
            for i in range(len(t) - 2):
                if (t[i] in ".!?" and t[i + 1] == " "
                        and not m[i] and not m[i + 1] and not m[i + 2]):
                    if t[i] == "." and _is_abbrev(t[:i + 1]):
                        continue
                    caps.add(i + 2)
            chars = list(t)
            for i in caps:
                if not m[i] and "a" <= t[i] <= "z":
                    chars[i] = t[i].upper()
            out.append("".join(chars))
            prev = t

    return "\n".join(out)
