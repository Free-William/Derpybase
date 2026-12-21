import re

_ABBREVIATIONS = ("e.g.", "i.e.", "etc.", "vs.", "Dr.", "Mr.", "Ms.")


def _code_spans(s):
    return [m.span() for m in re.finditer(r"`[^`]*`", s)]


def _map_text(s, f):
    out = []
    pos = 0
    for a, b in _code_spans(s):
        out.append(f(s[pos:a]))
        out.append(s[a:b])
        pos = b
    out.append(f(s[pos:]))
    return "".join(out)


def _collapse(s):
    return re.sub(r"[ \t]+", " ", s)


def _r5(s):
    return re.sub(r" +(?=[,.;:!?])", "", s)


def _r6(s):
    return re.sub(r"([,;:])(?=[^\W\d_])", r"\1 ", s)


def _r7(s):
    return re.sub(r"(?<!\.)\.\.\.(?!\.)", "\u2026", s)


def _r8(s):
    return re.sub(r"([^ \-])[ ]*--[ ]*(?=[^ \-])", r"\1 " + "\u2014" + " ", s)


def _r9(s):
    return re.sub(r"(?<![^ ,;:!?'\"])i(?![^ ,;:!?'\"])", "I", s)


def _r10(s):
    pattern = re.compile(r"(?<![A-Za-z'])([A-Za-z]+) \1(?![A-Za-z'])", re.IGNORECASE)
    while True:
        new = pattern.sub(r"\1", s)
        if new == s:
            return s
        s = new


def _r12(s):
    s = re.sub(r'(^|[ (\[])"', lambda m: m.group(1) + "\u201c", s)
    return s.replace('"', "\u201d")


def _piece(s):
    return _r12(_r10(_r9(_r8(_r7(_r6(_r5(s)))))))


def _inline(line):
    s = _map_text(line, _collapse).strip()
    return _map_text(s, _piece)


def _is_lower(c):
    return "a" <= c <= "z"


def _is_abbrev(s, p):
    # s[p] is a "." ; the word it ends is the last run of non-space characters
    word = re.search(r"\S*$", s[: p + 1]).group(0).lstrip("([\"'")
    return word in _ABBREVIATIONS


def _caps(s, para_start):
    code = [False] * len(s)
    for a, b in _code_spans(s):
        for k in range(a, b):
            code[k] = True
    targets = []
    if para_start and s and not code[0] and _is_lower(s[0]):
        targets.append(0)
    for m in re.finditer(r"[.!?](?= )", s):
        p = m.start()
        q = p + 2
        if code[p] or q >= len(s) or code[q] or not _is_lower(s[q]):
            continue
        if s[p] == "." and _is_abbrev(s, p):
            continue
        targets.append(q)
    chars = list(s)
    for t in targets:
        chars[t] = chars[t].upper()
    return "".join(chars)


def tidy(text):
    items = []
    in_fence = False
    for line in text.split("\n"):
        if line.strip().startswith("```"):
            in_fence = not in_fence
            items.append(("f", line))
        elif in_fence:
            items.append(("f", line))
        elif line.strip() == "":
            if items and items[-1] != ("b", ""):
                items.append(("b", ""))
        else:
            items.append(("t", _inline(line)))
    while items and items[-1] == ("b", ""):
        items.pop()
    out = []
    prev = None
    for kind, raw in items:
        val = raw
        if kind == "t":
            starts = prev is None or prev[0] != "t"
            if not starts:
                pv = prev[1]
                starts = pv[-1] in ".!?" and not (pv[-1] == "." and _is_abbrev(pv, len(pv) - 1))
            val = _caps(raw, starts)
        out.append(val)
        prev = (kind, raw)
    return "\n".join(out)
