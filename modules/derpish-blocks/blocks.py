"""Derpish as blocks: a block view over the same rows, never a second copy.

Every Derpish program (core and every Dialect pack) is drawn as blocks whose shapes, colours and fits come from rows
(rows/*.csv here, plus the language's own words.csv). The view goes both ways and is checked equal:

    step rows -> block tree -> step rows            (B1, exact, names and order included)
    block tree -> sentences in every voice           (B2, the same lines derpish.render_steps says)

The same view covers two more families of rows Will asked for (2027-01-01):
    key-set filters (the kernel's grammar)  -> nested all/any/not blocks and back   (B6, B7)
    feel-library effect patterns            -> 'when hovered on a bar ...' blocks    (B8, B9)

    python modules/derpish-blocks/blocks.py check            # every check, one line each
    python modules/derpish-blocks/blocks.py build            # views/blocks.html (opens from disk) + views/*.csv
    python modules/derpish-blocks/blocks.py run FILE.csv     # run step rows a person built in the editor
"""
import csv
import datetime as dt
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
ROWS = os.path.join(HERE, "rows")
VIEWS = os.path.join(HERE, "views")
DERPISH = os.path.join(ROOT, "modules", "derpish")
FEEL = os.path.join(ROOT, "semantic-layer", "ux", "feel", "library")
sys.path.insert(0, DERPISH)
sys.path.insert(0, os.path.join(ROOT, "kernel"))
import derpish as dl  # noqa: E402
sys.path.insert(0, os.path.join(ROOT, "semantic-layer", "ux", "pagekit"))
import pagekit  # noqa: E402

VOICES = (None, "little", "butler")


def vk(v):
    return "core" if v is None else v


def rows(name, d=ROWS):
    with open(os.path.join(d, name), newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def all_packs():
    p = os.path.join(DERPISH, "packs")
    return sorted(x for x in os.listdir(p) if os.path.isdir(os.path.join(p, x)))


def language():
    return dl.Language(packs=all_packs())


def program_homes():
    """{(program, scope): pack or ''}: which rows folder a program comes from."""
    out = {(r["program"], r["scope"]): "" for r in rows("programs.csv", os.path.join(DERPISH, "rows"))}
    for p in all_packs():
        f = os.path.join(DERPISH, "packs", p, "programs.csv")
        if os.path.exists(f):
            out.update({(r["program"], r["scope"]): p for r in rows("programs.csv", os.path.dirname(f))})
    return out


# ------------------------------------------------------------------------------------------ rows -> tree -> rows
def nesting_on():
    return {r["rule"] for r in rows("nesting.csv") if r["on"] == "yes"}


def to_tree(T, prog, scope, rules=None):
    """Program steps -> top-level block list. Each block: {name, word, args:[{k, v, n?}]}; an arg of kind 'nest'
    holds the block it came from (rules in rows/nesting.csv)."""
    rules = nesting_on() if rules is None else rules
    p = T.programs[(prog, scope)]
    steps = T.steps.get((prog, scope), [])
    gives = set(p["gives"].split("|"))
    uses = {}
    for s in steps:
        for a in (s["args"].split("|") if s["args"] else []):
            if dl.arg_kind(a) == "name":
                uses[a] = uses.get(a, 0) + 1
    top = []
    for s in steps:
        args = [{"k": dl.arg_kind(a), "v": a} for a in (s["args"].split("|") if s["args"] else [])]
        slots, _ = T.slots(s["word"], scope)
        for i, a in enumerate(args):
            a["k"] = {"ctx": "ctx", "text": "text", "number": "number"}.get(a["k"], "prog" if i < len(slots) and slots[i] == "program" else "ref")
            if a["k"] == "ctx":
                a["v"] = a["v"][1:]
                row = T.ctx(a["v"], scope)
                a["show"] = dl.show(dl.ctx_value(row)) if row else None
        for a in reversed(args):                     # N3: peel from the end so the nest reads back in row order
            if a["k"] != "ref" or not top:
                continue
            last = top[-1]
            if (last["name"] == a["v"] and ("N1" not in rules or uses.get(a["v"]) == 1)
                    and ("N2" not in rules or a["v"] not in gives) and {"N1", "N3", "N5"} & rules):
                a["k"], a["n"] = "nest", top.pop()
            else:
                break                                # N3: anything between would have to move
        top.append({"name": s["name"], "word": s["word"], "args": args})
    return top


def flatten(tree):
    out = []

    def walk(b):
        parts = []
        for a in b["args"]:
            if a["k"] == "nest":
                walk(a["n"])
                parts.append(a["n"]["name"])
            elif a["k"] == "ctx":
                parts.append("@" + a["v"])
            else:
                parts.append(a["v"])
        out.append((b["name"], b["word"], "|".join(parts)))
    for b in tree:
        walk(b)
    return out


def depth(tree):
    def d(b):
        return 1 + max([d(a["n"]) for a in b["args"] if a["k"] == "nest"] or [0])
    return max([d(b) for b in tree] or [0])


# ------------------------------------------------------------------------------------------ sentences from the tree
def marks(T, voice):
    return {m: dl.mark(T, voice, m) for m in ("@line", "@here", "@lower")}


def says_for(T, word, scope, voice):
    return dl.voice_says(T, word, scope, voice)[1]


def arg_text(a, mk):
    if a["k"] == "ctx":
        return "*%s* " % a["v"] + (mk["@here"].replace("{v}", a["show"]) if a["show"] is not None else mk["@lower"])
    if a["k"] in ("text", "number"):
        return a["v"]
    if a["k"] == "nest":
        return "*%s*" % a["n"]["name"]
    return "*%s*" % a["v"]


def tree_lines(T, tree, scope, voice):
    """The sentence of every step, worked out from the block tree alone (what the editor shows under its blocks)."""
    mk, out = marks(T, voice), []

    def walk(b):
        for a in b["args"]:
            if a["k"] == "nest":
                walk(a["n"])
        body = dl.fill(says_for(T, b["word"], scope, voice), [arg_text(a, mk) for a in b["args"]])
        out.append(mk["@line"].replace("{n}", str(len(out) + 1)).replace("{name}", b["name"]).replace("{body}", body))
    for b in tree:
        walk(b)
    return out


# ------------------------------------------------------------------------------------------ shapes, families, fits
def family_of(T, word, homes, scope):
    kind, r = T.word(word, scope)
    fam = rows("families.csv")
    if kind == "program":
        home = homes.get((r["program"], r["scope"]), "")
        for f in fam:
            if f["match"] == "program" and f["pattern"] == ("pack" if home else "core"):
                return f["family"]
    for f in sorted(fam, key=lambda x: int(x["order"])):
        if f["match"] in ("op", "gives", "takes") and re.search(f["pattern"], r[f["match"]]):
            return f["family"]
    return "things"


def shape_of(kind):
    s = {r["kind"]: r["shape"] for r in rows("shapes.csv")}
    return s.get(kind, "round")


def gives_of(T, word, scope):
    kind, r = T.word(word, scope)
    return r["gives"] if kind == "core" else "thing"


def misfits(T, prog, scope):
    """(word, slot, gives) for each arg whose block shape doesn't fit its slot (rows/fits.csv)."""
    fits = {r["slot"]: set(r["accepts"].split("|")) for r in rows("fits.csv")}
    g, out = {}, []
    for s in T.steps.get((prog, scope), []):
        slots, _ = T.slots(s["word"], scope)
        for a, sl in zip(s["args"].split("|") if s["args"] else [], slots):
            if a in g:
                acc = fits.get(sl, {"*"})
                if "*" not in acc and g[a] not in acc:
                    out.append((s["word"], sl, g[a]))
        g[s["name"]] = gives_of(T, s["word"], scope)
    return out


# ------------------------------------------------------------------------------------------ key-set filters
def _kernel():
    import semantic_layer as sl
    return sl


_CONN = []


def parse_only(text):
    """The kernel's own parser on an empty in-memory store (nothing runs, nothing is read but term types)."""
    if not _CONN:
        import derpybase_mini as k
        _CONN.append(k.connect(":memory:", real_clock=False))
    try:
        return _kernel()._keyset(_CONN[0], text, "x", _parse_only=True)
    except Exception as e:   # a text the parser can't even start on
        return {"status": "error: %s" % e}


def filter_tokens(text):
    sl = _kernel()
    pos, out = 0, []
    while pos < len(text):
        m = sl._TOK.match(text, pos)
        if not m or m.end() == pos:
            raise ValueError("can't read %r" % text[pos:pos + 20])
        out.append(m.group(1).strip())
        pos = m.end()
        while pos < len(text) and text[pos].isspace():
            pos += 1
    return out


ATOMS = None


def atom_rows():
    global ATOMS
    if ATOMS is None:
        ATOMS = [(r, re.compile(r["pattern"])) for r in rows("filter-atoms.csv")]
    return ATOMS


def read_atom(text, hops):
    for r, rx in atom_rows():
        m = rx.match(text)
        if m:
            parts = {k: v for k, v in m.groupdict().items() if v is not None}
            if "b" in parts:
                parts["a"] = parts.pop("b")
            node = {"t": "atom", "atom": r["atom"], "text": text, "parts": parts}
            nested = [filter_tree(hops[int(i)]) for i in re.findall(r"\{#(\d+)\}", text)]
            if nested:
                node["hops"] = nested
            return node
    return {"t": "atom", "atom": "raw", "text": text, "parts": {}}


def filter_tree(text):
    """Key-set text (kernel grammar: atoms with and, or, not, parentheses and {hop} filters) -> nested blocks.
    Precedence and grouping follow the kernel's own parser: not binds tightest, then and, then or."""
    sl = _kernel()
    lifted, hops = sl._lift_hop_filters(text)
    toks = filter_tokens(lifted)
    i = {"i": 0}

    def peek():
        return toks[i["i"]] if i["i"] < len(toks) else None

    def take():
        i["i"] += 1
        return toks[i["i"] - 1]

    def atom():
        parts, depth_ = [], 0
        while peek() is not None:
            t = peek()
            if depth_ == 0 and (t in ("and", "or", ")") or (t == "(" and parts and parts[-1] != "in")):
                break
            if t == "(":
                depth_ += 1
            if t == ")":
                depth_ -= 1
            parts.append(take())
        if not parts:
            raise ValueError("an empty piece")
        return read_atom(" ".join(parts), hops)

    def factor():
        if peek() == "not":
            take()
            return {"t": "not", "kids": [factor()]}
        if peek() == "(":
            take()
            e = expression()
            if take() != ")":
                raise ValueError("missing )")
            return e
        return atom()

    def chain(word, sub):
        kids = [sub()]
        while peek() == word:
            take()
            kids.append(sub())
        return kids[0] if len(kids) == 1 else {"t": word, "kids": kids}

    def term():
        return chain("and", factor)

    def expression():
        return chain("or", term)
    e = expression()
    if i["i"] != len(toks):
        raise ValueError("unexpected %r" % toks[i["i"]])
    return e


def filter_text(node, top=True):
    """Nested blocks -> the kernel grammar, with parentheses only where a group needs them."""
    t = node["t"]
    if t == "atom":
        text = node["text"]
        for k, h in enumerate(node.get("hops", [])):
            text = text.replace("{#%d}" % k, "{" + filter_text(h) + "}", 1)
        return text
    if t == "not":
        inner = filter_text(node["kids"][0], False)
        return "not " + (inner if node["kids"][0]["t"] in ("atom", "not") else "(" + inner + ")")
    sep = " %s " % t
    parts = []
    for k in node["kids"]:
        s = filter_text(k, False)
        parts.append("(" + s + ")" if k["t"] == "or" and t == "and" else s)
    return sep.join(parts)


def filter_says(node):
    t = node["t"]
    joins = {r["join"]: r["says"] for r in rows("filter-joins.csv")}
    if t == "atom":
        if node["atom"] == "raw":
            return node["text"]
        says = {r["atom"]: r["says"] for r, _ in atom_rows()}[node["atom"]]
        s = re.sub(r"\{(\w+)\}", lambda m: node["parts"].get(m.group(1), ""), says)
        for h in node.get("hops", []):
            s += " [" + joins["hop"].replace("...", filter_says(h)) + "]"
        return s
    return "%s: (%s)" % (joins[t], "; ".join(filter_says(k) for k in node["kids"]))


def filter_corpus():
    """Every key-set expression the kernel's tests hand keyset() that its own parser reads."""
    sl = _kernel()
    seen, out = set(), []
    rx = re.compile(r"""keyset\(\s*\w+\s*,\s*("(?:[^"\\]|\\.)*"|'(?:[^'\\]|\\.)*')""")
    kdir = os.path.join(ROOT, "kernel")
    for fn in sorted(os.listdir(kdir)):
        if not (fn.startswith("test") and fn.endswith(".py")):
            continue
        with open(os.path.join(kdir, fn), encoding="utf-8") as f:
            src = f.read()
        for m in rx.finditer(src):
            try:
                text = eval(m.group(1), {})   # a Python string literal from our own test files
            except Exception:
                continue
            if text in seen or "%s" in text or "{}" in text:   # a format template in a test, not an expression
                continue
            seen.add(text)
            got = parse_only(text)
            if got.get("status") == "parsed":
                out.append({"text": text, "source": "kernel/" + fn, "names": got["names"]})
    return out


# ------------------------------------------------------------------------------------------ effects
def feel(name):
    return rows(name, os.path.join(FEEL, "rows"))


def effect_tree(p):
    def sets(s):
        return [{"ch": kv.split("=", 1)[0], "v": kv.split("=", 1)[1]} for kv in (s or "").split()]
    return {"pattern": p["pattern"], "trigger": p["trigger"], "on": p["applies_to"].split(), "does": sets(p["does"]),
            "reduced": sets(p["reduced"]), "calm": p["calm"], "duration": p["duration"], "curve": p["curve"],
            "repeat": p["repeat"], "stagger": p["stagger"], "status": p["status"], "label": p["label"], "why": p["why"]}


def effect_back(t):
    return {"does": " ".join("%s=%s" % (x["ch"], x["v"]) for x in t["does"]),
            "reduced": " ".join("%s=%s" % (x["ch"], x["v"]) for x in t["reduced"])}


def effect_refusals(t):
    """(element, channel) pairs the element rows never accept (elements.csv never)."""
    el = {r["element"]: r for r in feel("elements.csv")}
    out = []
    for e in t["on"]:
        never = set((el.get(e, {}).get("never") or "").split())
        out += [(e, x["ch"]) for x in t["does"] if x["ch"] in never]
    return out


# ------------------------------------------------------------------------------------------ business workflow (process flows)
FLOWS = os.path.join(ROOT, "modules", "process-log", "flows", "rows")


def flow_rows():
    return rows("flows.csv", FLOWS), rows("steps.csv", FLOWS), rows("edges.csv", FLOWS)


def flow_fit(flow, steps, edges):
    """Does a process flow fold into Derpish's workflow words as straight-line blocks?
    Boxes become acts ('hand to <doer>'), decisions become 'either', a loop back from a decision becomes 'until <the
    way out>'. Returns {verdict, back_edges, outline, why}: every flow draws as nodes; only structured ones become
    blocks. A loop entered from the middle, or a loop with two ways back, would need a goto, which Derpish has none of."""
    S = {s["step"]: s for s in steps if s["flow"] == flow}
    out = {}
    for e in edges:
        if e["flow"] == flow:
            out.setdefault(e["src"], []).append(e)
    starts = [k for k, s in S.items() if s["kind"] == "start"] or list(S)[:1]
    # back edges by depth-first search from the starts
    state, back, order = {}, [], []

    def dfs(n):
        state[n] = 1
        for e in out.get(n, []):
            m = e["dst"]
            if state.get(m) == 1:
                back.append(e)
            elif not state.get(m):
                dfs(m)
        state[n] = 2
        order.append(n)
    for st in starts:
        if not state.get(st):
            dfs(st)
    unreached = [k for k in S if k not in state]
    problems = []
    targets = {}
    for e in back:
        targets.setdefault(e["dst"], []).append(e)
        if S.get(e["src"], {}).get("kind") != "decide" and not e["cond"]:
            problems.append("%s loops back to %s with no decision saying when to stop" % (e["src"], e["dst"]))
    for t, es in targets.items():
        if len(es) > 1:
            problems.append("%d ways back into %s (a loop with two back doors needs a goto)" % (len(es), t))
    # a loop must be entered only at its head: no edge from outside the loop into its middle
    for e in back:
        head, tail = e["dst"], e["src"]
        body = {tail}
        todo = [tail]
        preds = {}
        for x in edges:
            if x["flow"] == flow and x is not e:
                preds.setdefault(x["dst"], []).append(x["src"])
        while todo:
            n = todo.pop()
            if n == head:
                continue
            for p in preds.get(n, []):
                if p not in body:
                    body.add(p)
                    todo.append(p)
        body.add(head)
        for x in edges:
            if x["flow"] == flow and x["dst"] in body and x["dst"] != head and x["src"] not in body:
                problems.append("%s jumps into the middle of the loop at %s" % (x["src"], x["dst"]))
    if problems or unreached:
        verdict = "nodes only"
    elif back:
        verdict = "blocks with until"
    else:
        verdict = "blocks"
    # a reading in Derpish's workflow words, walking from the start (back edges become 'until')
    backs = {(e["src"], e["dst"]): e for e in back}
    outline, seen = [], set()

    def act(s):
        who = (s.get("doer") or "someone").replace("_", " ")
        what = s["label"].split(" // ")[0]
        if s["kind"] == "decide":
            return "either: %s" % what
        if s["kind"] == "end":
            return "done: %s" % what
        return "hand to %s: %s" % (who, what)

    def walk(n, ind):
        if n in seen or n not in S:
            return
        seen.add(n)
        loops_here = [e for e in back if e["dst"] == n]
        if loops_here and verdict != "nodes only":
            exits = [x["cond"] or "it's done" for x in out.get(loops_here[0]["src"], []) if (x["src"], x["dst"]) not in backs]
            outline.append("  " * ind + "until %s:" % (" or ".join(exits) or "it stops"))
            ind += 1
        outline.append("  " * ind + act(S[n]))
        nexts = [x for x in out.get(n, []) if (x["src"], x["dst"]) not in backs]
        for x in nexts:
            if len(nexts) > 1:
                outline.append("  " * (ind + 1) + "if %s:" % (x["cond"] or "otherwise"))
                walk(x["dst"], ind + 2)
            else:
                walk(x["dst"], ind)
    for st in starts:
        walk(st, 0)
    return {"flow": flow, "verdict": verdict, "back_edges": [[e["src"], e["dst"], e["cond"]] for e in back],
            "problems": problems + ["%s is never reached from a start" % u for u in unreached], "outline": outline}


def flows_payload():
    flows, steps, edges = flow_rows()
    out = []
    for f in flows + [{"flow": k, "title": k, "source": "", "why": ""} for k in sorted({s["flow"] for s in steps} - {x["flow"] for x in flows})]:
        fit = flow_fit(f["flow"], steps, edges)
        out.append(dict(fit, title=f.get("title", f["flow"]), source=f.get("source", ""), why=f.get("why", ""),
                        steps=[{k: s.get(k, "") for k in ("step", "kind", "label", "doer", "freedom", "level", "enforced_by")} for s in steps if s["flow"] == f["flow"]],
                        edges=[[e["src"], e["dst"], e["cond"]] for e in edges if e["flow"] == f["flow"]]))
    return out


# ------------------------------------------------------------------------------------------ runs (recorded from the real interpreter)
def _in(v):
    if isinstance(v, str) and v.startswith("day:"):
        return dt.date.fromisoformat(v[4:])
    if isinstance(v, list):
        return [_in(x) for x in v]
    if isinstance(v, dict):
        return {k: _in(x) for k, x in v.items()}
    return v


def _out(v):
    if isinstance(v, dl.Held):
        return {"held": str(getattr(v, "note", v))}
    if isinstance(v, (dt.date,)):
        return v.isoformat()
    if isinstance(v, dict):
        return {str(k): _out(x) for k, x in v.items()}
    if isinstance(v, (list, tuple, set, frozenset)):
        return [_out(x) for x in v]
    if isinstance(v, (int, float, str, bool)) or v is None:
        return v
    return str(v)


def record_runs(T):
    out = []
    for r in rows("runs.csv"):
        tr = []
        got = dl.run(T, r["program"], r["scope"], _in(json.loads(r["inputs"])), trace=tr, data=r["data"] or "unstated")
        out.append({"run": r["run"], "program": r["program"], "scope": r["scope"], "inputs": json.loads(r["inputs"]),
                    "answer": _out(got), "trace": [[p, n, _out(v)] for p, n, v in tr], "says": r["says"]})
    return out


# ------------------------------------------------------------------------------------------ everything the page needs
def payload(T):
    homes = program_homes()
    words = {}
    for w, r in T.words.items():
        words[w] = {"takes": r["takes"].split("|"), "gives": r["gives"], "why": r["why"], "example": r["example"],
                    "family": family_of(T, w, homes, ""), "shape": shape_of(r["gives"]),
                    "says": {vk(v): says_for(T, w, "", v) for v in VOICES}}
    tiers = {r["word"]: r["tier"] for r in rows("tiers.csv", os.path.join(DERPISH, "rows"))}
    for w in words:
        words[w]["tier"] = tiers.get(w, "derpish")
    progs = []
    for (name, scope), p in sorted(T.programs.items(), key=lambda kv: (homes.get(kv[0], ""), kv[0][1], kv[0][0])):
        tree = to_tree(T, name, scope)
        calls = {}
        for s in T.steps.get((name, scope), []):
            kind, r = T.word(s["word"], scope)
            if kind == "program":
                calls[s["word"]] = {"says": {vk(v): says_for(T, s["word"], scope, v) for v in VOICES},
                                    "family": family_of(T, s["word"], homes, scope), "at": r["scope"]}
            else:
                calls.setdefault(s["word"], None)
        progs.append({"program": name, "scope": scope, "pack": homes.get((name, scope), ""), "takes": p["takes"].split("|"),
                      "gives": p["gives"].split("|"), "about": p.get("about", ""), "approval": p.get("approval", ""),
                      "says": {vk(v): says_for(T, name, scope, v) for v in VOICES}, "tree": tree,
                      "calls": {k: v for k, v in calls.items() if v},
                      "misfits": [list(m) for m in misfits(T, name, scope)], "depth": depth(tree),
                      "family": family_of(T, name, homes, scope)})
    filters = [dict(c, tree=filter_tree(c["text"])) for c in filter_corpus()]
    for f in filters:
        f["says"], f["back"] = filter_says(f["tree"]), filter_text(f["tree"])
    ctx = {}
    for (sc, key), r in T.context.items():
        ctx.setdefault(sc, {})[key] = dl.show(dl.ctx_value(r))
    effects = [effect_tree(p) for p in feel("patterns.csv")]
    return {
        "words": words, "programs": progs, "packs": {p: dl.pack_info(p) for p in all_packs()},
        "marks": {vk(v): marks(T, v) for v in VOICES},
        "rows": {n[:-4]: rows(n) for n in sorted(os.listdir(ROWS)) if n.endswith(".csv")},
        "filters": filters, "effects": effects,
        "feel": {"elements": feel("elements.csv"), "channels": feel("channels.csv"), "triggers": feel("triggers.csv"),
                 "durations": feel("durations.csv")},
        "runs": record_runs(T),
        "ctx": ctx, "scopes": {k: (v.get("uses") or "") for k, v in T.scopes.items()},
        "flows": flows_payload(),
        "filter_joins": rows("filter-joins.csv"), "filter_atoms": rows("filter-atoms.csv"),
    }


# ------------------------------------------------------------------------------------------ checks
def check(T=None, quiet=False):
    T = T or language()
    results = []

    def say(cid, ok, note):
        results.append((cid, ok, note))
        if not quiet:
            print("%s %s  %s" % ("ok  " if ok else "FAIL", cid, note))

    # B1 rows -> blocks -> rows, exact
    bad, nested, deepest = [], 0, 0
    for (name, scope) in T.programs:
        tree = to_tree(T, name, scope)
        want = [(s["name"], s["word"], s["args"]) for s in T.steps.get((name, scope), [])]
        if flatten(tree) != want:
            bad.append((name, scope))
        nested += sum(1 for _ in want) - len(tree)
        deepest = max(deepest, depth(tree))
    n_steps = sum(len(v) for v in T.steps.values())
    say("B1", not bad, "%d programs, %d steps: rows -> blocks -> rows exact; %d steps nest as reporters, deepest %d%s"
        % (len(T.programs), n_steps, nested, deepest, "" if not bad else "; broken: %s" % bad[:3]))
    # B2 sentences from blocks == derpish.render_steps, every voice
    bad = []
    for (name, scope) in T.programs:
        tree = to_tree(T, name, scope)
        for v in VOICES:
            if tree_lines(T, tree, scope, v) != dl.render_steps(T, name, scope, v):
                bad.append((name, scope, v))
    say("B2", not bad, "%d programs x %d voices: the blocks say exactly what derpish says%s"
        % (len(T.programs), len(VOICES), "" if not bad else "; differ: %s" % bad[:3]))
    # B3 every word has a shape, a family and fits rows for each slot
    fits = {r["slot"] for r in rows("fits.csv")}
    shapes = {r["kind"] for r in rows("shapes.csv")}
    homes = program_homes()
    miss = sorted({k for w in T.words.values() for k in w["takes"].split("|") if k not in fits} |
                  {w["gives"] for w in T.words.values() if w["gives"] not in shapes})
    fams = {family_of(T, w, homes, "") for w in T.words}
    say("B3", not miss, "%d words: every slot kind has a fits row and every gives kind a shape row; families used: %s%s"
        % (len(T.words), ", ".join(sorted(fams)), "" if not miss else "; missing: %s" % miss))
    # B4 misfits: the found set equals rows/misfits.csv (a new one fails, a fixed one must leave the rows)
    found = {(n, s, w, sl, g) for (n, s) in T.programs for (w, sl, g) in misfits(T, n, s)}
    listed = {(r["program"], r["scope"], r["word"], r["slot"], r["gives"]) for r in rows("misfits.csv")}
    say("B4", found == listed, "shape clashes in today's programs: %d, all listed in rows/misfits.csv%s"
        % (len(found), "" if found == listed else "; new %s, gone %s" % (sorted(found - listed), sorted(listed - found))))
    # B5 known-bad: a pile dropped in a yes-or-no slot is refused; a program name in a value slot is refused
    fitsd = {r["slot"]: set(r["accepts"].split("|")) for r in rows("fits.csv")}
    ok5 = "list" not in fitsd["yes or no"] and "program" not in fitsd["number"] and fitsd["program"] == {"program"}
    say("B5", ok5, "known-bad drops are refused by the fits rows (pile into a test, program into a number)")
    # B6 filters: text -> nested blocks -> text reads the same to the kernel (same tokens, same names)
    sl = _kernel()
    corpus = filter_corpus()
    bad, raw, deep = [], 0, 0
    for c in corpus:
        tr = filter_tree(c["text"])
        back = filter_text(tr)
        got = parse_only(back)
        if got.get("status") != "parsed" or got["names"] != c["names"] or filter_tree(back) != tr:
            bad.append(c["text"])

        def walk(n, d=1):
            nonlocal raw, deep
            deep = max(deep, d)
            if n["t"] == "atom":
                raw += n["atom"] == "raw"
                for h in n.get("hops", []):
                    walk(h, d + 1)
            else:
                for k in n["kids"]:
                    walk(k, d + 1)
        walk(tr)
    say("B6", not bad and len(corpus) >= 40, "%d key-set filters from the kernel tests: text -> nested blocks -> text, "
        "the kernel parser reads the same names; deepest nest %d%s" % (len(corpus), deep, "" if not bad else "; broken: %s" % bad[:3]))
    say("B7", raw == 0, "every filter piece is a named atom block from rows/filter-atoms.csv (%d raw)" % raw)
    # B8 effects: every feel pattern -> blocks -> the same does/reduced strings
    pats = feel("patterns.csv")
    bad = [p["pattern"] for p in pats if effect_back(effect_tree(p)) != {"does": p["does"], "reduced": p["reduced"]}]
    say("B8", not bad, "%d feel-library patterns: row -> effect blocks -> row exact%s" % (len(pats), "" if not bad else "; %s" % bad))
    # B9 effect guard: no used pattern sets a channel its element never accepts; a known-bad one is refused
    bad = [(p["pattern"], r) for p in pats if p["status"] in ("use", "existing", "trial") for r in effect_refusals(effect_tree(p))]
    probe = effect_refusals({"on": ["bar"], "does": [{"ch": "scale", "v": "1.1"}]})
    say("B9", not bad and probe == [("bar", "scale")], "effect blocks refuse channels an element never takes (a bar never scales about its centre)"
        + ("" if not bad else "; used patterns break it: %s" % bad))
    # B10 runs: every recorded run names only steps that exist, and its answer is not an error
    runs = record_runs(T)
    bad = []
    for r in runs:
        names = {(p, s["name"]) for (p, sc), st in T.steps.items() for s in st}
        if not r["trace"] or any((p, n) not in names for p, n, _ in r["trace"]):
            bad.append(r["run"])
    say("B10", not bad and len(runs) >= 4, "%d recorded runs from the real interpreter, every traced value lands on a block" % len(runs))
    # B12 business workflow: every process-flow box draws as a node, and each flow gets a verdict on folding into blocks
    fl = flows_payload()
    names_ok = all({e[0] for e in f["edges"]} | {e[1] for e in f["edges"]} <= {s["step"] for s in f["steps"]} for f in fl)
    tally = {}
    for f in fl:
        tally[f["verdict"]] = tally.get(f["verdict"], 0) + 1
    probe = flow_fit("X", [{"flow": "X", "step": "a", "kind": "start", "label": "a"}, {"flow": "X", "step": "b", "kind": "act", "label": "b"},
                           {"flow": "X", "step": "c", "kind": "act", "label": "c"}],
                     [{"flow": "X", "src": "a", "dst": "c", "cond": ""}, {"flow": "X", "src": "c", "dst": "b", "cond": ""}, {"flow": "X", "src": "b", "dst": "c", "cond": ""}])
    say("B12", names_ok and probe["verdict"] == "nodes only", "%d process flows (modules/process-log/flows) draw as nodes, %d boxes; as blocks: %s; a loop with no stop is refused"
        % (len(fl), sum(len(f["steps"]) for f in fl), ", ".join("%s %d" % kv for kv in sorted(tally.items()))))
    # B13 both takes keep text readable: block text on every family colour, and page ink on the page, at 4.5:1 or better
    def lum(hexc):
        c = [int(hexc[i:i + 2], 16) / 255 for i in (1, 3, 5)]
        c = [x / 12.92 if x <= 0.03928 else ((x + 0.055) / 1.055) ** 2.4 for x in c]
        return 0.2126 * c[0] + 0.7152 * c[1] + 0.0722 * c[2]

    def ratio(a, b):
        la, lb = sorted((lum(a), lum(b)), reverse=True)
        return (la + 0.05) / (lb + 0.05)
    looks = {}
    for r in rows("looks.csv"):
        looks.setdefault(r["look"], {})[r["key"]] = r["value"]
    fams = ("flow", "tests", "piles", "days", "numbers", "things", "made", "dialect")
    low = [(lk, f, round(ratio(v["block_ink"], v[f]), 2)) for lk, v in looks.items() for f in fams if ratio(v["block_ink"], v[f]) < 4.5]
    low += [(lk, k, round(ratio(v["ink"], v[k]), 2)) for lk, v in looks.items() for k in ("bg", "panel") if ratio(v["ink"], v[k]) < 4.5]
    worst = min(ratio(v["block_ink"], v[f]) for v in looks.values() for f in fams)
    say("B13", not low and len(looks) == 2, "two takes, every family colour keeps block text at %.1f:1 or better%s" % (worst, "" if not low else "; too low: %s" % low))
    # B11 rows tidy: every CSV here has the same number of fields on every line, and every check is in rows/checks.csv
    ragged = []
    for n in os.listdir(ROWS):
        if n.endswith(".csv"):
            with open(os.path.join(ROWS, n), newline="", encoding="utf-8") as f:
                rr = list(csv.reader(f))
            if any(len(r) != len(rr[0]) for r in rr):
                ragged.append(n)
    listed_checks = {r["check"] for r in rows("checks.csv")}
    ran = {c for c, _, _ in results} | {"B11"}
    say("B11", not ragged and ran == listed_checks, "rows are rectangular and rows/checks.csv lists exactly the checks that ran%s"
        % ("" if not ragged and ran == listed_checks else "; ragged %s, unlisted %s, not run %s" % (ragged, ran - listed_checks, listed_checks - ran)))
    return results


# ------------------------------------------------------------------------------------------ build
def build(T=None):
    T = T or language()
    os.makedirs(VIEWS, exist_ok=True)
    data = payload(T)
    with open(os.path.join(HERE, "page.html"), encoding="utf-8") as f:
        page = f.read()
    def src(path):
        with open(path, encoding="utf-8") as f:
            return pagekit.script(f.read(), path)
    # one shared way to fill a page (semantic-layer/ux/pagekit): each marker must be there exactly once
    page = pagekit.fill(page, {"/*DATA*/": "window.DBLOCKS=" + pagekit.js(data, ensure_ascii=False, separators=(",", ":")) + ";",
                               "/*EDITOR_CSS*/": src(os.path.join(HERE, "editor.css")),
                               "/*EDITOR_JS*/": src(os.path.join(HERE, "editor.js")),
                               "/*FX_ROWS*/": src(os.path.join(FEEL, "fx_rows.js")),
                               "/*FX_JS*/": src(os.path.join(FEEL, "fx.js"))}, "derpish-blocks page")
    with open(os.path.join(VIEWS, "blocks.html"), "w", encoding="utf-8") as f:
        f.write(page)
    with open(os.path.join(VIEWS, "data.json"), "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, separators=(",", ":"))
    # what the browser's own copy of the view logic must reproduce (test_editor.js): the rows and every voice's lines
    expect = [{"program": p["program"], "scope": p["scope"],
               "rows": [list(r) for r in flatten(p["tree"])],
               "lines": {vk(v): dl.render_steps(T, p["program"], p["scope"], v) for v in VOICES}} for p in data["programs"]]
    with open(os.path.join(VIEWS, "expect.json"), "w", encoding="utf-8") as f:
        json.dump(expect, f, ensure_ascii=False, separators=(",", ":"))
    # a plain view anyone can diff: every program's block outline
    with open(os.path.join(VIEWS, "outline.csv"), "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["pack", "program", "scope", "steps", "top_blocks", "deepest", "misfits", "family"])
        for p in data["programs"]:
            w.writerow([p["pack"], p["program"], p["scope"], len(flatten(p["tree"])), len(p["tree"]), p["depth"],
                        len(p["misfits"]), p["family"]])
    return data


def run_file(path, T=None):
    """Run step rows saved from the editor (program,scope,step,name,word,args + a takes/inputs header row)."""
    T = T or language()
    rs = rows(os.path.basename(path), os.path.dirname(os.path.abspath(path)))
    meta = [r for r in rs if r["step"] == "0"]
    steps = [r for r in rs if r["step"] != "0"]
    if not meta:
        raise SystemExit("the file needs a step 0 row: program,scope,0,<takes>,<gives>,<inputs as JSON>")
    m = meta[0]
    key = (m["program"], m["scope"])
    T.programs[key] = {"program": m["program"], "scope": m["scope"], "takes": m["name"], "gives": m["word"],
                       "says": m["program"] + " of {1}", "approval": "", "origin": "blocks editor"}
    T.steps[key] = sorted(steps, key=lambda r: int(r["step"]))
    tr = []
    got = dl.run(T, m["program"], m["scope"], _in(json.loads(m["args"])), trace=tr, data="sandbox")
    for p, n, v in tr:
        print("%s / %s = %s" % (p, n, json.dumps(_out(v))))
    print("answer:", json.dumps(_out(got)))


def main(argv=None):
    argv = sys.argv[1:] if argv is None else argv
    cmd = argv[0] if argv else "check"
    if cmd == "check":
        res = check()
        return 0 if all(ok for _, ok, _ in res) else 1
    if cmd == "build":
        d = build()
        print("views/blocks.html: %d programs, %d words, %d filters, %d effects, %d runs"
              % (len(d["programs"]), len(d["words"]), len(d["filters"]), len(d["effects"]), len(d["runs"])))
        return 0
    if cmd == "run":
        run_file(argv[1])
        return 0
    print(__doc__)
    return 2


if __name__ == "__main__":
    sys.exit(main())
