import re
ABBR = {"e.g.", "i.e.", "etc.", "vs.", "Dr.", "Mr.", "Ms."}
B = set(" ,;:!?'\"")
def _piece(s):
    s = re.sub(r" +(?=[,.;:!?])", "", s)
    s = re.sub(r"([,;:])(?=[A-Za-z])", r"\1 ", s)
    s = re.sub(r"(?<!\.)\.\.\.(?!\.)", "\u2026", s)
    s = re.sub(r"(?<=[^\s-]) *(?<!-)--(?!-) *(?=[^\s-])", " \u2014 ", s)
    out = []
    for i, ch in enumerate(s):
        if ch == "i" and (i == 0 or s[i-1] in B) and (i == len(s)-1 or s[i+1] in B):
            ch = "I"
        out.append(ch)
    s = "".join(out)
    pat = re.compile(r"(?<![A-Za-z'])([A-Za-z]+) (\1)(?![A-Za-z'])", re.I)
    while True:
        n = pat.sub(r"\1", s)
        if n == s: break
        s = n
    out = []
    for i, ch in enumerate(s):
        if ch == '"':
            ch = "\u201c" if i == 0 or s[i-1] in " ([" else "\u201d"
        out.append(ch)
    return "".join(out)
def _segments(line):
    ticks = [i for i, c in enumerate(line) if c == "`"]
    if len(ticks) % 2: ticks = ticks[:-1]
    segs, pos = [], 0
    for a, b in zip(ticks[::2], ticks[1::2]):
        segs.append((False, line[pos:a])); segs.append((True, line[a:b+1])); pos = b + 1
    segs.append((False, line[pos:]))
    return segs
def _ends_abbr(text):
    for a in ABBR:
        for w in (a, a[:1].upper() + a[1:]):
            if text.endswith(w) and (len(text) == len(w) or not text[-len(w)-1].isalpha()):
                return True
    return False
def tidy(text):
    out, fenced, cap, last_fenced = [], False, True, 0
    for raw in text.split("\n"):
        if raw.strip().startswith("```"):
            out.append(raw); fenced = not fenced; cap = True; continue
        if fenced:
            out.append(raw); last_fenced = len(out); continue
        line = "".join(t if code else re.sub(r"[ \t]+", " ", t) for code, t in _segments(raw.strip()))
        if not line:
            if out and out[-1] != "": out.append("")
            cap = True; continue
        res, ended = [], False
        for code, t in _segments(line):
            if code:
                res.append(t); cap = False; ended = False; continue
            t = _piece(t)
            chars = list(t)
            for i, ch in enumerate(chars):
                if cap:
                    if "a" <= ch <= "z": chars[i] = ch.upper()
                    cap = False
            # second pass for sentence starts inside the piece
            j = 0
            while j < len(chars):
                ch = chars[j]
                if ch in ".!?" and j + 2 < len(chars) and chars[j+1] == " ":
                    if not (ch == "." and _ends_abbr("".join(chars[:j+1]))):
                        if "a" <= chars[j+2] <= "z": chars[j+2] = chars[j+2].upper()
                j += 1
            t = "".join(chars)
            if t:
                ended = t[-1] in ".!?" and not (t[-1] == "." and _ends_abbr(t))
                if t.endswith((". ", "! ", "? ")) and not _ends_abbr(t[:-1]):
                    cap = True
            res.append(t)
        out.append("".join(res))
        cap = ended
    while len(out) > last_fenced and out[-1] == "": out.pop()
    return "\n".join(out)
