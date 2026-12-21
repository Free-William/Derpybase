import re

_ABBR = re.compile(r"(?<![A-Za-z])(?:e\.g|i\.e|etc|vs|Dr|Mr|Ms)$")
_REPEAT = re.compile(r"(?<![A-Za-z'])([A-Za-z]+) \1(?![A-Za-z'])", re.IGNORECASE)
_I_WORD = re.compile(r"(?<![^ ,;:!?'\"])i(?![^ ,;:!?'\"])")
_SPACE_BEFORE_PUNCT = re.compile(r" +(?=[,.;:!?])")
_COMMA_LETTER = re.compile(r"([,;:])(?=[^\W\d_])")
_ELLIPSIS = re.compile(r"(?<!\.)\.\.\.(?!\.)")
_DASH = re.compile(r"(?<=[^ \-])[ ]*--[ ]*(?=[^ \-])")


def _normalize(line):
    # R2: strip the line, then each run of spaces/tabs becomes one space.
    return re.sub(r"[ \t]+", " ", line.strip())


def _split_code(s):
    # R4: pair backticks left to right; returns (is_code, text) pieces.
    pieces = []
    start = 0
    i = 0
    while True:
        a = s.find("`", i)
        if a == -1:
            break
        b = s.find("`", a + 1)
        if b == -1:
            break
        if a > start:
            pieces.append((False, s[start:a]))
        pieces.append((True, s[a:b + 1]))
        start = i = b + 1
    if start < len(s):
        pieces.append((False, s[start:]))
    return pieces


def _fix_text(p):
    # Rules R5-R10 and R12 applied to one text piece on its own.
    p = _SPACE_BEFORE_PUNCT.sub("", p)                 # R5
    p = _COMMA_LETTER.sub(r"\1 ", p)                   # R6
    p = _ELLIPSIS.sub("\u2026", p)                     # R7
    p = _DASH.sub(" \u2014 ", p)                       # R8
    p = _I_WORD.sub("I", p)                            # R9
    while True:                                        # R10 (repeat until stable)
        q = _REPEAT.sub(r"\1", p)
        if q == p:
            break
        p = q
    out = []                                           # R12
    for k, ch in enumerate(p):
        if ch == '"':
            out.append("\u201c" if k == 0 or p[k - 1] in " ([" else "\u201d")
        else:
            out.append(ch)
    return "".join(out)


def _process_line(s):
    parts = []
    mask = []
    for is_code, p in _split_code(s):
        if is_code:
            parts.append(p)
            mask.extend([True] * len(p))
        else:
            f = _fix_text(p)
            parts.append(f)
            mask.extend([False] * len(f))
    s2 = "".join(parts)
    res = list(s2)
    # R11 (sentence start after ". ", "! ", "? ")
    for i in range(len(s2) - 2):
        if (s2[i] in ".!?" and not mask[i]
                and s2[i + 1] == " " and not mask[i + 1]
                and not mask[i + 2] and "a" <= s2[i + 2] <= "z"):
            if s2[i] == "." and _ABBR.search(s2[:i]):
                continue
            res[i + 2] = s2[i + 2].upper()
    return "".join(res), mask


def _capitalize_first(s, mask):
    if s and not mask[0] and "a" <= s[0] <= "z":
        return s[0].upper() + s[1:]
    return s


def _ends_sentence(prev):
    if not prev:
        return False
    last = prev[-1]
    if last in "!?":
        return True
    if last == ".":
        return _ABBR.search(prev[:-1]) is None
    return False


def tidy(text):
    items = []
    in_fence = False
    for line in text.split("\n"):
        if line.strip().startswith("```"):          # R1: fence line, copied exactly
            items.append(("verb", line))
            in_fence = not in_fence
        elif in_fence:
            items.append(("verb", line))
        else:
            norm = _normalize(line)
            items.append(("blank", "") if norm == "" else ("text", norm))

    # R3: collapse blank runs outside fences; drop leading/trailing blanks.
    kept = []
    for kind, val in items:
        if kind == "blank" and (not kept or kept[-1][0] == "blank"):
            continue
        kept.append((kind, val))
    while kept and kept[-1][0] == "blank":
        kept.pop()

    out = []
    for idx, (kind, val) in enumerate(kept):
        if kind == "blank":
            out.append("")
        elif kind == "verb":
            out.append(val)
        else:
            s, mask = _process_line(val)
            prev_kind = kept[idx - 1][0] if idx > 0 else None
            if prev_kind == "text":
                if _ends_sentence(out[-1]):
                    s = _capitalize_first(s, mask)
            else:
                s = _capitalize_first(s, mask)     # first line of a paragraph
            out.append(s)
    return "\n".join(out)
