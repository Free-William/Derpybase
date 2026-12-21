import re

_CODE = re.compile(r"`[^`]*`")
_REPEAT = re.compile(r"(?<![A-Za-z'])([A-Za-z]+) \1(?![A-Za-z'])", re.IGNORECASE)
_ABBR = re.compile(r"(?<![A-Za-z])(?:e\.g|i\.e|etc|vs|Dr|Mr|Ms)$")
_AFTER = re.compile(r"([.!?]) ([a-z])")


def _segments(line):
    segs = []  # (is_code, text)
    pos = 0
    for m in _CODE.finditer(line):
        if m.start() > pos:
            segs.append((False, line[pos:m.start()]))
        segs.append((True, m.group(0)))
        pos = m.end()
    if pos < len(line):
        segs.append((False, line[pos:]))
    return segs


def _ends_sentence(s):
    if s.endswith(("!", "?")):
        return True
    return s.endswith(".") and not _ABBR.search(s[:-1])


def _after_marks(s):
    def rep(m):
        if m.group(1) == "." and _ABBR.search(s[:m.start(1)]):
            return m.group(0)
        return m.group(1) + " " + m.group(2).upper()
    return _AFTER.sub(rep, s)


def _caps_first(s):
    body = s.lstrip(" ")
    if "a" <= body[:1] <= "z":
        return s[:len(s) - len(body)] + body[0].upper() + body[1:]
    return s


def _text(s):
    s = re.sub(r"[ \t]+", " ", s)  # R2
    s = re.sub(r" +(?=[,.;:!?])", "", s)  # R5
    s = re.sub(r"(?<=[^ \-]) ?-- ?(?=[^ \-])", " — ", s)  # R8
    s = re.sub(r"([,;:])(?=[^\W\d_])", r"\1 ", s)  # R6
    s = re.sub(r"(?<![^ ,;:!?'\"])i(?![^ ,;:!?'\"])", "I", s)  # R9
    while True:  # R10
        new = _REPEAT.sub(r"\1", s)
        if new == s:
            break
        s = new
    s = re.sub(r"(?<!\.)\.\.\.(?!\.)", "…", s)  # R7
    s = re.sub(r'(?<![^ (\[])"', "“", s)  # R12
    return s.replace('"', "”")


def _plain(line, start):
    out = []
    for i, (is_code, s) in enumerate(_segments(line.strip())):  # R2 edges, R4
        if is_code:
            out.append(s)
            continue
        s = _after_marks(_text(s))  # R11
        if i == 0 and start:  # R11
            s = _caps_first(s)
        out.append(s)
    return "".join(out)


def tidy(text: str) -> str:
    entries = []  # (kind, line): 0 = blank outside fence, 1 = text, 2 = fence line or fenced line
    in_fence = False
    prev = None  # processed previous text line in the same paragraph, or None
    for line in text.split("\n"):
        if line.strip().startswith("```"):
            in_fence = not in_fence
            entries.append((2, line))
            prev = None
        elif in_fence:
            entries.append((2, line))
        elif line.strip() == "":
            entries.append((0, ""))
            prev = None
        else:
            start = prev is None or _ends_sentence(prev)
            prev = _plain(line, start)
            entries.append((1, prev))
    kept = []
    for kind, line in entries:
        if kind == 0 and (not kept or kept[-1][0] == 0):
            continue
        kept.append((kind, line))
    while kept and kept[-1][0] == 0:
        kept.pop()
    return "\n".join(line for _, line in kept)
