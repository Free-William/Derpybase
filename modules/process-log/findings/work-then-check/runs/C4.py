import re

_CODE = re.compile(r"`[^`]*`")
_BLANKS = re.compile(r"[ \t]+")
_R5 = re.compile(r" +(?=[,.;:!?])")
_R6 = re.compile(r"([,;:])(?=[^\W\d_])")
_R7 = re.compile(r"(?<!\.)\.\.\.(?!\.)")
_R8 = re.compile(r"([^\s-])[ ]*--[ ]*(?=[^\s-])")
_SEP = r" ,;:!?'\""  # characters that may sit beside a standalone "i"
_R9 = re.compile(r"(?<![^%s])i(?![^%s])" % (_SEP, _SEP))
# R10: an ASCII word repeated after one space (case ignored) keeps only one copy.
_R10 = re.compile(r"(?<![A-Za-z'])([A-Za-z]+)((?: \1)+)(?![A-Za-z'])", re.IGNORECASE)
# R11: a "." right after one of these words does not end a sentence (case as written).
_ABBREV = re.compile(r"(?<![A-Za-z])(?:e\.g|i\.e|etc|vs|Dr|Mr|Ms)$")
# R12: a straight double quote at the start of a piece or after a space, "(" or "[" opens.
_R12_OPEN = re.compile(r'(^|[ (\[])"')


def _pieces(line):
    """R4: split a line into (is_code, text) pieces; code spans keep their backticks."""
    pieces = []
    pos = 0
    for m in _CODE.finditer(line):
        if m.start() > pos:
            pieces.append((False, line[pos:m.start()]))
        pieces.append((True, m.group()))
        pos = m.end()
    if pos < len(line):
        pieces.append((False, line[pos:]))
    return pieces


def _text_rules(s):
    """Per-piece rules, applied to text outside code spans only."""
    s = _R5.sub("", s)  # R5: no space directly before , . ; : ! ?
    s = _R6.sub(r"\1 ", s)  # R6: , ; : directly followed by a letter gets a space after
    s = _R7.sub("\u2026", s)  # R7: a run of exactly three dots becomes an ellipsis
    s = _R8.sub(lambda m: m.group(1) + " \u2014 ", s)  # R8: -- between chars becomes an em dash
    s = _R9.sub("I", s)  # R9: a standalone lowercase "i" becomes "I"
    s = _R10.sub(r"\1", s)  # R10: drop immediately repeated words
    s = _R12_OPEN.sub(lambda m: m.group(1) + "\u201c", s)  # R12: opening curly quotes
    s = s.replace('"', "\u201d")  # R12: every other straight quote closes
    return s


def _line_pieces(line):
    """R2 and the per-piece rules on a non-fence line. Code spans are copied unchanged.

    Returns (is_code, text) pieces with no empty text pieces; [] means a blank line.
    """
    pieces = _pieces(line)
    last = len(pieces) - 1
    out = []
    for i, (is_code, text) in enumerate(pieces):
        if not is_code:
            text = _BLANKS.sub(" ", text)
            if i == 0:
                text = text.lstrip()
            if i == last:
                text = text.rstrip()
            text = _text_rules(text)
        if text:
            out.append((is_code, text))
    return out


def _flat(pieces):
    """Join pieces into one string, plus a mask marking which characters are inside code."""
    s = "".join(t for _, t in pieces)
    mask = []
    for is_code, t in pieces:
        mask.extend([is_code] * len(t))
    return s, mask


def _ends_sentence(s, p):
    """True if the sentence punctuation s[p] ends a sentence."""
    if s[p] != ".":
        return True
    return _ABBREV.search(s[:p]) is None


def _render(items):
    """R11: capitalise sentence starts. items are (kind, data) with kind in raw/blank/text."""
    out = []
    for k, (kind, data) in enumerate(items):
        if kind != "text":
            out.append(data)
            continue
        s, mask = _flat(data)
        prev_kind, prev_data = items[k - 1] if k else ("blank", "")
        # First line of a paragraph, or previous line in the same paragraph ends a sentence.
        starts = prev_kind != "text"
        if not starts:
            ps, _ = _flat(prev_data)
            starts = ps[-1] in ".!?" and _ends_sentence(ps, len(ps) - 1)
        chars = list(s)
        if starts and not mask[0] and "a" <= s[0] <= "z":
            chars[0] = s[0].upper()
        # Character right after ". ", "! " or "? " on the same line.
        for i in range(2, len(s)):
            if (s[i - 1] == " " and s[i - 2] in ".!?" and "a" <= s[i] <= "z"
                    and not mask[i] and not mask[i - 2] and _ends_sentence(s, i - 2)):
                chars[i] = s[i].upper()
        out.append("".join(chars))
    return out


def tidy(text: str) -> str:
    items = []
    in_fence = False
    blank_pending = False
    for line in text.split("\n"):
        if line.strip().startswith("```"):
            # Fence line: non-blank, copied exactly.
            in_fence = not in_fence
            if blank_pending and items:
                items.append(("blank", ""))
            blank_pending = False
            items.append(("raw", line))
        elif in_fence:
            # Inside a fence: copied exactly, blank lines included.
            items.append(("raw", line))
        else:
            pieces = _line_pieces(line)
            if not pieces:
                # R3: a run of blank lines becomes one; leading/trailing ones are dropped.
                blank_pending = True
                continue
            if blank_pending and items:
                items.append(("blank", ""))
            blank_pending = False
            items.append(("text", pieces))
    return "\n".join(_render(items))
