import re

_ABBR = ("e.g.", "i.e.", "etc.", "vs.", "Dr.", "Mr.", "Ms.")
_CODE = re.compile(r"`[^`]*`")


def _is_abbrev(s):
    for a in _ABBR:
        if s.endswith(a) and (len(s) == len(a) or not s[-len(a) - 1].isalpha()):
            return True
    return False


def _ends_sentence(s):
    return s.endswith(("!", "?")) or (s.endswith(".") and not _is_abbrev(s))


def _segments(line):
    segs = []
    pos = 0
    for m in _CODE.finditer(line):
        if m.start() > pos:
            segs.append([line[pos:m.start()], False])
        segs.append([m.group(0), True])
        pos = m.end()
    if pos < len(line):
        segs.append([line[pos:], False])
    return segs


def _piece_rules(t):
    # R5
    t = re.sub(r" +(?=[,.;:!?])", "", t)
    # R6
    t = re.sub(r"([,;:])(?=[^\W\d_])", r"\1 ", t)
    # R7
    t = re.sub(r"(?<!\.)\.\.\.(?!\.)", "\u2026", t)
    # R8
    t = re.sub(r"([^ \-])[ ]*--[ ]*(?=[^ \-])", lambda m: m.group(1) + " \u2014 ", t)
    # R9
    t = re.sub(r"(?<![^ ,;:!?'\"])i(?![^ ,;:!?'\"])", "I", t)
    # R10
    t = re.sub(r"(?<![A-Za-z'])([A-Za-z]+)(?: \1(?![A-Za-z']))+", r"\1", t, flags=re.IGNORECASE)
    # R12
    chars = []
    for i, ch in enumerate(t):
        if ch == '"':
            prev = t[i - 1] if i else ""
            ch = "\u201c" if prev in ("", " ", "(", "[") else "\u201d"
        chars.append(ch)
    return "".join(chars)


def _render(raw, start0):
    segs = _segments(raw)
    # R2 (text pieces only)
    for seg in segs:
        if not seg[1]:
            seg[0] = re.sub(r"[ \t]+", " ", seg[0])
    if segs and not segs[0][1]:
        segs[0][0] = segs[0][0].lstrip()
    if segs and not segs[-1][1]:
        segs[-1][0] = segs[-1][0].rstrip()
    for seg in segs:
        if not seg[1]:
            seg[0] = _piece_rules(seg[0])
    s = ""
    mask = []
    for t, is_code in segs:
        s += t
        mask.extend([is_code] * len(t))
    pre = s
    caps = {0} if start0 else set()
    for i in range(2, len(s)):
        if s[i - 1] == " " and s[i - 2] in ".!?" and not mask[i - 2]:
            if not (s[i - 2] == "." and _is_abbrev(s[:i - 1])):
                caps.add(i)
    chars = list(s)
    for i in caps:
        if i < len(s) and not mask[i] and "a" <= s[i] <= "z":
            chars[i] = s[i].upper()
    return pre, "".join(chars)


def tidy(text: str) -> str:
    out = []  # (kind, value, pre): "f" fence line, "b" blank line, "t" text line
    in_fence = False
    for raw in text.split("\n"):
        is_fence = raw.strip().startswith("```")
        if in_fence:
            out.append(("f", raw, raw))
            if is_fence:
                in_fence = False
        elif is_fence:
            in_fence = True
            out.append(("f", raw, raw))
        else:
            prev = out[-1] if out else None
            start0 = prev is None or prev[0] != "t" or _ends_sentence(prev[2])
            pre, final = _render(raw, start0)
            if final == "":
                if out and out[-1][0] == "b":
                    continue
                out.append(("b", "", ""))
            else:
                out.append(("t", final, pre))
    while out and out[0][0] == "b":
        out.pop(0)
    while out and out[-1][0] == "b":
        out.pop()
    return "\n".join(v for _, v, _ in out)
