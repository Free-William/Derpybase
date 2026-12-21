"""Make High Derpish (the butler voice) read like a person, without changing a word (words frozen at PR 611 f0b15816).

Reads writer plans (the call form models write: #1 = keep(...)) and renders each step three ways:
  base  the butler line from rows/voices.csv, filled in as is (what Will saw: 'that are whether ... equals ...')
  A     frames.csv: a test inside keep / either / both is said as a clause ('whose status is crash'), not as 'whether'
  B     A, plus no nesting deeper than one: an inner step that is not a test becomes a sentence of its own, named
Every form is made of rows (voices.csv + frames.csv); this file only walks the plan. Fork tongue-butler-natural.

  python3 render.py stats            clunk counts per fork over plans/*.csv
  python3 render.py show NODE [...]  one plan in every fork
"""
import csv, glob, os, re, sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROWS = os.path.join(HERE, "..", "..", "rows")

def _rows(path):
    with open(path, newline="") as f:
        return list(csv.DictReader(f))

BUTLER = {r["word"]: r["says"] for r in _rows(os.path.join(ROWS, "voices.csv")) if r["voice"] == "butler"}
WORDS = {r["word"]: r for r in _rows(os.path.join(ROWS, "words.csv"))}
FRAMES = {(r["word"], r["form"]): r["says"] for r in _rows(os.path.join(HERE, "frames.csv"))}
# argument positions that take a test about one row (a program or a yes or no), read from words.csv takes
TEST_SLOT = {w: [i for i, t in enumerate(r["takes"].split("|")) if t in ("program", "yes or no")] for w, r in WORDS.items()}
ALIASES = {"is at least": "at least"}


# ---- parse the call form ------------------------------------------------------------------------------------------
def parse(text):
    """'#1 = keep(#0; is("a"; "b"))' -> ('#1', ('keep', [...])). Strings stay str, refs stay '#n', missing: lines kept."""
    steps = []
    for line in text.splitlines():
        line = line.strip()
        if not line:
            continue
        m = re.match(r"(#\d+)\s*=\s*(.*)$", line)
        name, body = (m.group(1), m.group(2)) if m else ("", line)
        if body.lower().startswith("missing:"):
            steps.append((name, ("missing:", [body[8:].strip()])))
            continue
        try:
            expr, rest = _expr(body, 0)
            steps.append((name, expr))
        except Exception:
            steps.append((name, ("?", [body])))
    return steps

def _expr(s, i):
    i = _ws(s, i)
    if s[i] == '"':
        j = s.index('"', i + 1)
        return ("str", s[i + 1:j]), j + 1
    m = re.compile(r"#\d+").match(s, i)
    if m:
        return ("ref", m.group(0)), m.end()
    m = re.compile(r"[A-Za-z][A-Za-z ]*?(?=\s*\()").match(s, i)
    if m:
        word, j = m.group(0).strip(), _ws(s, m.end()) + 1
        args = []
        while True:
            j = _ws(s, j)
            if s[j] == ")":
                return (word, args), j + 1
            a, j = _expr(s, j)
            args.append(a)
            j = _ws(s, j)
            if s[j] in ";,":
                j += 1
    m = re.compile(r"[^;,()]+").match(s, i)
    return ("str", m.group(0).strip()), m.end()

def _ws(s, i):
    while i < len(s) and s[i] == " ":
        i += 1
    return i


# ---- render ---------------------------------------------------------------------------------------------------------
def _fill(t, parts):
    for k, p in enumerate(parts, 1):
        t = t.replace("{%d}" % k, p)
    return re.sub(r"\{\d\}", "...", t)

FIRST_IS_FIELD = {w for (w, f) in FRAMES if f == "test"} - {"both", "any of", "always", "any where", "every where"}

def _namelike(t):
    return bool(t) and not t[0].isdigit() and not re.match(r"(the|a|an|its|this|that|step) ", t)

def say(e, fork, role="value", lifted=None):
    kind = e[0]
    if kind == "str":
        return re.sub(r"#(\d+)", r"step \1", e[1])
    if kind == "ref":
        return lifted.get(e[1], "step " + e[1][1:]) if lifted is not None else "step " + e[1][1:]
    if kind in ("missing:", "?"):
        return e[1][0]
    word, args = ALIASES.get(kind, kind), e[1]
    if fork != "base" and word == "not" and args and args[0][0] not in ("str", "ref"):
        inner = ALIASES.get(args[0][0], args[0][0])
        t = FRAMES.get((inner, "not"))
        if t and role in ("test", "clause"):
            return _fill(t, [say(a, fork, "test" if j in TEST_SLOT.get(inner, []) else "arg", lifted) for j, a in enumerate(args[0][1])])
    slots = TEST_SLOT.get(word, [])
    inner = "clause" if role in ("test", "clause") else "arg"
    parts = [say(a, fork, "test" if (fork != "base" and j in slots) else inner, lifted) for j, a in enumerate(args)]
    if fork != "base":
        if role in ("test", "clause") and word in FIRST_IS_FIELD and args and args[0][0] == "str" and _namelike(args[0][1]):
            parts[0] = "the " + args[0][1]
        if word == "field" and len(args) == 2 and all(a[0] == "str" for a in args):
            return "the %s of %s" % (args[0][1], args[1][1])   # both named: keep both (box read-back R2); writers put the field first
        if word == "field" and role in ("test", "clause"):
            names = [a[1] for a in args if a[0] == "str"]
            owner = [a for a in args if not (a[0] == "str" and names and a[1] == names[0])]
            if len(names) == 1 and (not owner or owner[0][0] == "ref"):
                return "the " + names[0]   # the row in hand, as in: where the status is crash
        if word == "field":   # writers often swap the order; the name is the quoted one
            names = [a for a in args if a[0] == "str"]
            other = [a for a in args if a[0] != "str"]
            if len(names) == 1 and other:
                return "the %s of %s" % (names[0][1], say(other[0], fork, "arg", lifted))
        t = FRAMES.get((word, "test")) if role in ("test", "clause") else None
        t = t or FRAMES.get((word, "value")) or BUTLER.get(word)
    else:
        t = BUTLER.get(word)
    if t is None:
        return "%s(%s)" % (word, "; ".join(parts))
    return _fill(t, parts)

def render(steps, fork):
    out, lifted, n = [], {}, [0]
    names = "ABCDEFGHJKLMNPQRSTUVWXYZ"
    for name, e in steps:
        if fork == "B":
            e = _lift(e, out, lifted, n, names, top=True)
        f = "A" if fork == "B" else fork
        top = ALIASES.get(e[0], e[0])
        gives = WORDS.get(top, {}).get("gives")
        if f == "A" and gives == "yes or no" and top not in ("both", "any of", "always"):
            line = "whether " + say(e, f, "test", lifted if fork == "B" else None)   # a yes-or-no step on its own is a question
        else:
            line = say(e, f, "value", lifted if fork == "B" else None)
        out.append(("Step %s: " % name[1:] if name else "") + line[:1].upper() + line[1:] + ".")
    return out

ACTS = {"hand to", "ask", "tell", "remind", "wait for", "do", "message", "your way", "because", "by", "lasting", "ahead of",
        "when", "every", "until", "then", "undo", "allowed only for", "according to", "do both and wait"}

def _lift(e, out, lifted, n, names, top=False, role="value"):
    """Fork B: an inner call that is not a test and is itself a call over calls becomes its own sentence."""
    if e[0] in ("str", "ref", "missing:", "?"):
        return e
    word, args = ALIASES.get(e[0], e[0]), e[1]
    slots = TEST_SLOT.get(word, [])
    new = [_lift(a, out, lifted, n, names, role="test" if j in slots else "arg") for j, a in enumerate(args)]
    e = (e[0], new)
    deep = any(a[0] not in ("str", "ref") for a in new)
    if not top and role == "arg" and deep and word not in ACTS:
        tag = "#" + names[n[0] % len(names)]
        n[0] += 1
        lifted[tag] = names[(n[0] - 1) % len(names)]
        line = say(e, "A", "value", lifted)
        out.append("Let %s be %s." % (lifted[tag], line))
        return ("ref", tag)
    return e


# ---- clunk counts ---------------------------------------------------------------------------------------------------
CLUNK = [("whether nested", re.compile(r"\S.*\bwhether\b")), ("that are whether", re.compile(r"that are whether|where whether")),
         ("reverse of", re.compile(r"reverse of")), ("recorded for", re.compile(r"recorded for")),
         ("word left in call form", re.compile(r"[a-z]\(")), ("of the ... of the ... of", re.compile(r"\bof\b.*\bof\b.*\bof\b.*\bof\b"))]

def plans():
    for path in sorted(glob.glob(os.path.join(HERE, "plans", "*.csv"))):
        for r in _rows(path):
            yield os.path.basename(path)[:-4], r["node"], r["reply"]

def stats():
    forks = ("base", "A", "B")
    tot = {f: {k: 0 for k, _ in CLUNK} for f in forks}
    words = {f: [] for f in forks}
    n = 0
    for _, node, text in plans():
        steps = parse(text)
        n += len(steps)
        for f in forks:
            for line in render(steps, f):
                body = line.split(": ", 1)[-1]
                words[f].append(len(body.split()))
                for k, rx in CLUNK:
                    tot[f][k] += bool(rx.search(body))
    print("steps:", n)
    print("fork,lines," + ",".join(k for k, _ in CLUNK) + ",words per line (mean),longest")
    for f in forks:
        w = words[f]
        print("%s,%d,%s,%.1f,%d" % (f, len(w), ",".join(str(tot[f][k]) for k, _ in CLUNK), sum(w) / len(w), max(w)))

def show(nodes):
    for src, node, text in plans():
        if node in nodes and src.endswith("full-a"):
            print("==", node)
            for f in ("base", "A", "B"):
                print(" [%s]" % f)
                for line in render(parse(text), f):
                    print("   ", line)

def write():
    """views: every plan in every fork, one row per plan, for blind read-back by other models (HDF-8)."""
    with open(os.path.join(HERE, "rendered.csv"), "w", newline="") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(["source", "node", "fork", "text"])
        for src, node, text in plans():
            steps = parse(text)
            for fk in ("base", "A", "B"):
                w.writerow([src, node, fk, " ".join(render(steps, fk))])

if __name__ == "__main__":
    if sys.argv[1:2] == ["stats"]:
        stats()
    elif sys.argv[1:2] == ["write"]:
        write()
    else:
        show(sys.argv[2:])
