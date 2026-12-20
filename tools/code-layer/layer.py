#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
# DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
"""See the code the way we see a semantic layer: every folder, file, class and function becomes an object row
(entity, attr, value, origin), with a kind, a container ("in") and links ("calls"). Functions that share a shape
become a template ("Mad Libs": the fixed words plus numbered blanks) and each member is a row of fills, the way a
dynamic SQL transpose of EAV rows is one statement plus the attribute rows that fill it.

Every template is pre-tested: each member is rebuilt from template + fills and must give the same syntax tree as
the original. Then the code is cut into modules three ways (rows/cuts.csv) and each cut is measured.

  python tools/code-layer/layer.py [--root DIR] [--out DIR] [--summary]

Settings live in rows/settings.csv. Paths in tools/dup-scan/skip.csv (frozen evidence) and generated.csv (built
outputs) are left out; the kernel and the tests are kept, with the kind "test" on test files.
Python only for now (the JavaScript half is the next fork; survey_js.mjs already parses it with acorn).
"""
import argparse
import ast
import builtins
import copy
import csv
import hashlib
import json
import os
import re
import sys
from collections import Counter, defaultdict

HERE = os.path.dirname(os.path.abspath(__file__))
SKIPD = {"node_modules", ".git", "__pycache__", "dist", "build", "vendor"}
TEST = re.compile(r"(^|/)(tests?|testing)/|(^|/)test_[^/]*$|_test\.py$|(^|/)mut_|(^|/)mutat")
FIXED = set(dir(builtins)) | {"self", "cls"}
MARK = "\u00a7"  # a slot placeholder: §n


def rows(name):
    with open(os.path.join(HERE, "rows", name), encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f))


def settings():
    return {r["key"]: float(r["value"]) for r in rows("settings.csv")}


def skipped(root):
    out = set()
    for name, col in (("skip.csv", "path"), ("generated.csv", "output")):
        p = os.path.join(root, "tools", "dup-scan", name)
        if os.path.exists(p):
            with open(p, encoding="utf-8") as f:
                out |= {r[col] for r in csv.DictReader(f) if r.get(col)}
    return {s for s in out if not s.startswith("kernel")}


def py_files(root):
    skips = skipped(root)
    for d, dirs, files in os.walk(root):
        dirs[:] = sorted(x for x in dirs if x not in SKIPD and not x.startswith("."))
        for f in sorted(files):
            if f.endswith(".py"):
                rel = os.path.relpath(os.path.join(d, f), root).replace(os.sep, "/")
                if not any(rel == s or (s.endswith("/") and rel.startswith(s)) for s in skips):
                    yield rel


# ---- frames: a function with its blanks taken out -------------------------------------------------------------
class Framer(ast.NodeTransformer):
    """Replace every changeable word with a numbered slot. The same word gets the same slot, so a template knows
    when one blank is used twice (like a Mad Libs noun that comes back in the next sentence)."""

    def __init__(self):
        self.slots = {}  # (kind, value) -> n
        self.order = []  # [(kind, value)]

    def slot(self, kind, value):
        key = (kind, value)
        if key not in self.slots:
            self.slots[key] = len(self.order) + 1
            self.order.append(key)
        return "%s%d" % (MARK, self.slots[key])

    def visit_Name(self, n):
        if n.id not in FIXED:
            n.id = self.slot("name", n.id)
        return n

    def visit_Attribute(self, n):
        self.generic_visit(n)
        n.attr = self.slot("attr", n.attr)
        return n

    def visit_arg(self, n):
        self.generic_visit(n)
        if n.arg not in FIXED:
            n.arg = self.slot("arg", n.arg)
        return n

    def visit_keyword(self, n):
        self.generic_visit(n)
        if n.arg:
            n.arg = self.slot("kw", n.arg)
        return n

    def visit_Constant(self, n):
        if isinstance(n.value, (str, int, float)) and not isinstance(n.value, bool):
            n.value = self.slot("const", repr(n.value))
        return n

    def visit_JoinedStr(self, n):
        for v in n.values:
            if isinstance(v, ast.FormattedValue):
                self.visit(v)
        return n

    def visit_ExceptHandler(self, n):
        self.generic_visit(n)
        if n.name:
            n.name = self.slot("name", n.name)
        return n

    def _def(self, n):
        n.name = self.slot("def", n.name)
        self.generic_visit(n)
        return n

    visit_FunctionDef = visit_AsyncFunctionDef = visit_ClassDef = _def


def strip_doc(fn):
    """The docstring is prose, not shape: it travels as its own fill."""
    body = fn.body
    if body and isinstance(body[0], ast.Expr) and isinstance(body[0].value, ast.Constant) and isinstance(body[0].value.value, str):
        return body[0].value.value, body[1:] or [ast.Pass()]
    return None, body


def frame(fn):
    f = copy.deepcopy(fn)
    doc, f.body = strip_doc(f)
    fr = Framer()
    f = fr.visit(f)
    dump = ast.dump(f)
    return {"key": hashlib.sha1(dump.encode()).hexdigest()[:12], "tree": f, "order": fr.order, "doc": doc}


class Filler(ast.NodeTransformer):
    """Put the fills back into a template: the reverse of Framer."""

    def __init__(self, fills):
        self.fills = fills  # "§n" -> value

    def word(self, s):
        return self.fills.get(s, s) if isinstance(s, str) and s.startswith(MARK) else s

    def generic_visit(self, n):
        super().generic_visit(n)
        for field in ("id", "attr", "arg", "name"):
            if isinstance(getattr(n, field, None), str):
                setattr(n, field, self.word(getattr(n, field)))
        if isinstance(n, ast.Constant) and isinstance(n.value, str) and n.value.startswith(MARK) and n.value in self.fills:
            n.value = ast.literal_eval(self.fills[n.value])
        return n


def rebuild(template, fills, doc):
    t = Filler(fills).visit(copy.deepcopy(template))
    if doc is not None:
        t.body = [ast.Expr(ast.Constant(doc))] + ([] if (len(t.body) == 1 and isinstance(t.body[0], ast.Pass)) else t.body)
    return t


def size(n):
    return sum(1 for _ in ast.walk(n))


# ---- objects ------------------------------------------------------------------------------------------------------
import os as _os, sys as _sys  # Derpish fork (make_fork.py)
_dhome = [_d for _d in (_os.path.join(_os.path.dirname(_os.path.abspath(__file__)), "..", "..", "modules", "derpish", "findings", "fork-repo"), _os.environ.get("DERPISH_FORK_HOME", "")) if _d and _os.path.isfile(_os.path.join(_d, "dfork.py"))]
if _dhome or _os.environ.get("DERPISH_FORK_STRICT"):
    _sys.path.insert(0, _dhome[0] if _dhome else "")
    import dfork as _dfork
else:
    class _dfork:
        said = staticmethod(lambda program, scope: (lambda f: f))
@_dfork.said("group_of()", "code/fork/tools/code-layer/layer")
def group_of(rel):
    parts = rel.split("/")
    return "/".join(parts[:2]) if len(parts) > 2 else parts[0] if len(parts) > 1 else "(root)"


def calls_in(fn):
    """(base, name) for each call: base is None for f(), the object's name for mod.f()."""
    out = set()
    for n in ast.walk(fn):
        if isinstance(n, ast.Call):
            f = n.func
            if isinstance(f, ast.Name):
                out.add((None, f.id))
            elif isinstance(f, ast.Attribute):
                out.add((f.value.id if isinstance(f.value, ast.Name) else "", f.attr))
    return out


def imported(tree):
    """Names a file brings in: from x import a (a), import x as y (y)."""
    names = set()
    for n in ast.walk(tree):
        if isinstance(n, ast.ImportFrom):
            names |= {a.asname or a.name for a in n.names}
        elif isinstance(n, ast.Import):
            names |= {(a.asname or a.name).split(".")[0] for a in n.names}
    return names


def collect(root):
    objs, fns, errors = [], [], []
    folders = set()
    imports = {}
    for rel in py_files(root):
        try:
            with open(os.path.join(root, rel), encoding="utf-8") as fh:
                src = fh.read()
            tree = ast.parse(src)
        except (SyntaxError, UnicodeDecodeError, ValueError) as e:
            errors.append((rel, e.__class__.__name__))
            continue
        d = os.path.dirname(rel) or "(root)"
        while d and d not in folders:
            folders.add(d)
            d = os.path.dirname(d) if os.path.dirname(d) else ("(root)" if d != "(root)" else "")
        fid = "py:" + rel
        imports[rel] = imported(tree)
        objs.append((fid, "file", os.path.dirname(rel) or "(root)", rel, src.count("\n") + 1, "test" if TEST.search(rel) else "code"))
        for node in tree.body:
            todo = [(node, fid, "function")]
            if isinstance(node, ast.ClassDef):
                cid = fid + "::" + node.name
                objs.append((cid, "class", fid, node.name, (node.end_lineno or node.lineno) - node.lineno + 1, ""))
                todo = [(m, cid, "method") for m in node.body]
            for fn, parent, kind in todo:
                if isinstance(fn, (ast.FunctionDef, ast.AsyncFunctionDef)):
                    oid = parent + ("." if kind == "method" else "::") + fn.name
                    lines = (fn.end_lineno or fn.lineno) - fn.lineno + 1
                    objs.append((oid, kind, parent, fn.name, lines, ""))
                    fns.append({"id": oid, "file": rel, "group": group_of(rel), "name": fn.name, "node": fn,
                                "lines": lines, "size": size(fn), "calls": calls_in(fn), "test": bool(TEST.search(rel))})
    for d in sorted(folders):
        parent = os.path.dirname(d) if d != "(root)" else ""
        objs.append((d, "folder", parent or ("(root)" if d != "(root)" else ""), d.split("/")[-1], "", ""))
    return objs, fns, errors, imports


def link_calls(fns, imports):
    by_file = defaultdict(dict)
    by_name = defaultdict(list)
    for f in fns:
        by_file[f["file"]][f["name"]] = f["id"]
        by_name[f["name"]].append(f["id"])
    links = []
    for f in fns:
        imp = imports.get(f["file"], set())
        for base, c in sorted(f["calls"], key=lambda x: (x[0] or "", x[1])):
            if base is None and c in by_file[f["file"]]:
                links.append((f["id"], by_file[f["file"]][c], "same file"))
            elif len(by_name.get(c, [])) == 1 and ((base is None and c in imp) or (base and base in imp)):
                links.append((f["id"], by_name[c][0], "imported, unique name"))
    return [l for l in links if l[0] != l[1]]


# ---- templates --------------------------------------------------------------------------------------------------
def templates(fns, s):
    by_key = defaultdict(list)
    for f in fns:
        if f["size"] >= s["min_nodes"]:
            fr = frame(f["node"])
            f["frame"] = fr
            by_key[fr["key"]].append(f)
    fams = []
    for key, members in by_key.items():
        if len(members) < s["min_members"]:
            continue
        n = len(members[0]["frame"]["order"])
        fills = [{MARK + str(i + 1): m["frame"]["order"][i][1] for i in range(n)} for m in members]
        kinds = [members[0]["frame"]["order"][i][0] for i in range(n)]
        varying = [i for i in range(n) if len({fl[MARK + str(i + 1)] for fl in fills}) > 1]
        share = len(varying) / n if n else 0
        if share > s["max_blank_share"]:
            continue
        # pre-test: rebuild every member from template + fills; it must equal the original tree
        ok = 0
        for m, fl in zip(members, fills):
            back = rebuild(m["frame"]["tree"], fl, m["frame"]["doc"])
            ok += ast.dump(back) == ast.dump(m["node"])
        groups = sorted({m["group"] for m in members})
        fams.append({"key": key, "members": members, "fills": fills, "kinds": kinds, "varying": varying,
                     "slots": n, "rebuilt": ok, "groups": groups, "size": members[0]["size"],
                     "lines": sum(m["lines"] for m in members), "test": all(m["test"] for m in members)})
    fams.sort(key=lambda f: (-(len(f["members"]) - 1) * f["members"][0]["lines"], f["key"]))
    for i, f in enumerate(fams, 1):
        f["id"] = "T%03d" % i
        for m in f["members"]:
            m["template"] = f["id"]
    return fams


PHRASE = (ast.For, ast.With, ast.If, ast.Try, ast.While, ast.Assign, ast.Return, ast.Expr)


def phrases(fns, s):
    """The same Mad Libs test one level down: blocks inside function bodies that repeat with only the blanks
    changed, even when the functions around them differ."""
    by_key = defaultdict(list)
    for f in fns:
        for i, st in enumerate(f["node"].body):
            if isinstance(st, PHRASE) and size(st) >= s["min_phrase_nodes"]:
                fr = Framer()
                t = fr.visit(copy.deepcopy(st))
                key = hashlib.sha1(ast.dump(t).encode()).hexdigest()[:12]
                by_key[key].append({"fn": f, "node": st, "tree": t, "order": fr.order, "at": i,
                                    "lines": (st.end_lineno or st.lineno) - st.lineno + 1})
    fams = []
    for key, members in by_key.items():
        if len({m["fn"]["id"] for m in members}) < s["min_members"]:
            continue
        n = len(members[0]["order"])
        fills = [{MARK + str(i + 1): m["order"][i][1] for i in range(n)} for m in members]
        varying = [i for i in range(n) if len({fl[MARK + str(i + 1)] for fl in fills}) > 1]
        if n and len(varying) / n > s["max_blank_share"]:
            continue
        ok = sum(ast.dump(Filler(fl).visit(copy.deepcopy(m["tree"]))) == ast.dump(m["node"]) for m, fl in zip(members, fills))
        fams.append({"key": key, "members": members, "fills": fills, "kinds": [members[0]["order"][i][0] for i in range(n)],
                     "varying": varying, "slots": n, "rebuilt": ok, "size": size(members[0]["node"]),
                     "groups": sorted({m["fn"]["group"] for m in members}), "lines": sum(m["lines"] for m in members)})
    fams.sort(key=lambda f: (-(len(f["members"]) - 1) * f["members"][0]["lines"], f["key"]))
    for i, f in enumerate(fams, 1):
        f["id"] = "P%03d" % i
    return fams


TOKEN = "ZZSLOT%dZZ"
SLOT = re.compile(r"\{(\d+)\}")


def shape_text(tree, order, varying, first_fills):
    """The Mad Libs card as Python text: fixed words written in, each blank written {1}, {2} ... in order of first
    use. The same text with a member's fills dropped in (derive) is that member's code."""
    blank_no = {i: k + 1 for k, i in enumerate(varying)}
    fills = {}
    for i in range(len(order)):
        tok = MARK + str(i + 1)
        fills[tok] = (TOKEN % blank_no[i]) if i in blank_no else first_fills[tok]

    class Show(Filler):
        def visit_Constant(self, n):
            if isinstance(n.value, str) and n.value in self.fills:
                v = self.fills[n.value]
                return ast.Name(v) if v.startswith("ZZSLOT") else ast.Constant(ast.literal_eval(v))
            return n

    text = ast.unparse(Show(fills).visit(copy.deepcopy(tree)))
    if SLOT.search(text):
        return None  # the code itself holds {n}; not safe as a text template (kept as a tree only)
    return re.sub(r"ZZSLOT(\d+)ZZ", r"{\1}", text)


def derive(text, blanks):
    """Python from rows: the template text with this member's blanks filled in."""
    return SLOT.sub(lambda m: blanks[int(m.group(1))], text)


def derive_ok(text, blanks, original):
    try:
        return ast.dump(ast.parse(derive(text, blanks)).body[0]) == ast.dump(original)
    except SyntaxError:
        return False


def template_text(f):
    return shape_text(f["members"][0]["frame"]["tree"], f["members"][0]["frame"]["order"], f["varying"], f["fills"][0])


class Skeleton(ast.NodeTransformer):
    """Looser than a frame: keyword arguments dropped and every word blanked, so two spellings of one idea
    (open(p) and open(p, encoding='utf-8', newline='')) land together."""

    def generic_visit(self, n):
        super().generic_visit(n)
        if isinstance(n, ast.Call):
            n.keywords = []
        for field in ("id", "attr", "arg", "name"):
            if isinstance(getattr(n, field, None), str) and getattr(n, field) not in FIXED:
                setattr(n, field, "_")
        if isinstance(n, ast.Constant) and not isinstance(n.value, bool) and n.value is not None:
            n.value = "_"
        return n


def idioms(fns, s):
    """One idea, several spellings: phrases whose skeletons match though their exact shapes differ."""
    by = defaultdict(list)
    for f in fns:
        for st in f["node"].body:
            if isinstance(st, PHRASE) and size(st) >= s["min_phrase_nodes"] * 0.6:
                sk = hashlib.sha1(ast.dump(Skeleton().visit(copy.deepcopy(st))).encode()).hexdigest()[:12]
                exact = hashlib.sha1(ast.dump(Framer().visit(copy.deepcopy(st))).encode()).hexdigest()[:12]
                by[sk].append((f, exact, ast.unparse(st).splitlines()[0][:110]))
    out = []
    for sk, ms in by.items():
        spellings = Counter(e for _, e, _ in ms)
        if len(ms) >= 3 and len(spellings) >= 2:
            out.append({"members": len(ms), "spellings": len(spellings), "groups": len({f["group"] for f, _, _ in ms}),
                        "example": ms[0][2], "where": ms[0][0]["id"]})
    out.sort(key=lambda r: (-r["members"], -r["spellings"]))
    for i, r in enumerate(out, 1):
        r["id"] = "I%03d" % i
    return out


def card_rows(fams, fns, links):
    """The robustness around each card, as tall rows: what it is, each blank's kind, its values and a likely
    default, who uses it, what tests reach it, and how it was proven. A couple of dozen rows per card; the Python
    is regenerated from the card only now and then. Hand-written notes (rows/card_notes.csv) join by key."""
    origin = "derived: tools/code-layer/layer.py"
    test_fn = {f["id"] for f in fns if f["test"]}
    callers = defaultdict(set)
    for a, b, _ in links:
        if a in test_fn:
            callers[b].add(a)
    out = []
    for f in fams:
        k = f.get("skey")
        if not k:
            continue
        phrase = f["id"].startswith("P")
        ids = [(m["fn"]["id"] if phrase else m["id"]) for m in f["members"]]
        docs = 0 if phrase else sum(1 for m in f["members"] if m["frame"]["doc"])
        tests = set().union(*(callers[i] for i in ids))
        out += [(k, "kind", "phrase" if phrase else "function shape", origin), (k, "rank", f["id"], origin),
                (k, "lang", "python", origin), (k, "members", len(ids), origin), (k, "folders", len(f["groups"]), origin),
                (k, "lines_each", f["members"][0]["lines"], origin), (k, "fixed_words", f["slots"] - len(f["varying"]), origin),
                (k, "blanks", len(f["varying"]), origin), (k, "documented_members", docs, origin),
                (k, "tests_reaching", len(tests), "inferred: test functions that call a member"),
                (k, "rebuilt", "%d/%d" % (f["rebuilt"], len(ids)), "tested: rebuild equals original tree"),
                (k, "derived", "%d/%d" % (f.get("derived", 0), len(ids)), "tested: text + fills parse to original tree")]
        out += [(k, "member", i, origin) for i in ids]
        for n, i in enumerate(f["varying"], 1):
            vals = Counter(fl[MARK + str(i + 1)] for fl in f["fills"])
            top, cnt = vals.most_common(1)[0]
            out += [(k, "blank:%d:kind" % n, f["kinds"][i], origin), (k, "blank:%d:distinct" % n, len(vals), origin)]
            if cnt * 2 > len(f["fills"]):
                out.append((k, "blank:%d:default" % n, top, "inferred: used by %d of %d members" % (cnt, len(f["fills"]))))
    path = os.path.join(HERE, "rows", "card_notes.csv")
    if os.path.exists(path):
        keys = {f.get("skey") for f in fams}
        for r in rows("card_notes.csv"):
            if r["key"] in keys:
                out.append((r["key"], r["attr"], r["value"], "note: " + r["why"]))
    return out


# ---- cuts -------------------------------------------------------------------------------------------------------
def label_propagation(ids, links, rounds=20):
    nb = defaultdict(list)
    for a, b, _ in links:
        nb[a].append(b)
        nb[b].append(a)
    lab = {i: i for i in ids}
    for _ in range(rounds):
        changed = 0
        for i in sorted(ids):
            if not nb[i]:
                continue
            c = Counter(lab[j] for j in nb[i])
            best = sorted(c.items(), key=lambda kv: (-kv[1], kv[0]))[0][0]
            if best != lab[i]:
                lab[i], changed = best, changed + 1
        if not changed:
            break
    return lab


def cuts(fns, links, fams):
    ids = [f["id"] for f in fns]
    repo = {f["id"]: f["group"] for f in fns}
    lp = label_propagation(ids, links)
    calls = {i: ("calls:" + lp[i]) if lp[i] != i else ("alone:" + repo[i]) for i in ids}
    tmpl = {f["id"]: ("template:" + f["template"]) if f.get("template") else repo[f["id"]] for f in fns}
    out = []
    for name, cut in (("repo", repo), ("calls", calls), ("templates", tmpl)):
        groups = Counter(cut.values())
        cross = sum(1 for a, b, _ in links if cut[a] != cut[b])
        split = sum(1 for fam in fams if len({cut[m["id"]] for m in fam["members"]}) > 1)
        repeated = sum((len(fam["members"]) - 1) * fam["members"][0]["lines"] for fam in fams
                       if len({cut[m["id"]] for m in fam["members"]}) > 1)
        out.append({"cut": name, "groups": len(groups), "biggest": max(groups.values(), default=0), "links": len(links),
                    "cross_links": cross, "cross_share": round(cross / len(links), 3) if links else 0,
                    "templates_split": split, "repeated_lines_across_groups": repeated, "assign": cut})
    return out


# ---- write ------------------------------------------------------------------------------------------------------
def write_csv(path, header, data):
    with open(path, "w", encoding="utf-8", newline="") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(header)
        w.writerows(data)


def run(root, out, summary):
    s = settings()
    objs, fns, errors, imports = collect(root)
    links = link_calls(fns, imports)
    fams = templates(fns, s)
    phr = phrases(fns, s)
    ids = idioms(fns, s)
    cs = cuts(fns, links, fams)
    os.makedirs(out, exist_ok=True)
    origin = "derived: tools/code-layer/layer.py"
    tall = []
    for oid, kind, parent, name, lines, role in objs:
        tall += [(oid, "kind", kind, origin), (oid, "in", parent, origin), (oid, "name", name, origin)]
        if lines != "":
            tall.append((oid, "lines", lines, origin))
        if role:
            tall.append((oid, "role", role, origin))
    for f in fns:
        if f.get("template"):
            tall.append((f["id"], "fills", f["template"], origin))
    for a, b, how in links:
        tall.append((a, "calls", b, "inferred: %s" % how))
    for fam in fams:
        tall += [(fam["id"], "kind", "template", origin), (fam["id"], "members", len(fam["members"]), origin),
                 (fam["id"], "blanks", len(fam["varying"]), origin), (fam["id"], "rebuilt", "%d/%d" % (fam["rebuilt"], len(fam["members"])), "tested: rebuild equals original tree")]
    for c in cs:
        for fid, g in sorted(c["assign"].items()):
            tall.append((fid, "group:" + c["cut"], g, origin))
    write_csv(os.path.join(out, "objects.csv"), ["entity", "attr", "value", "origin"], tall)
    write_csv(os.path.join(out, "templates.csv"),
              ["template", "members", "blanks", "slots", "nodes", "lines_each", "lines_total", "lines_saved", "groups", "test_only", "rebuilt", "first_member"],
              [(f["id"], len(f["members"]), len(f["varying"]), f["slots"], f["size"], f["members"][0]["lines"], f["lines"],
                (len(f["members"]) - 1) * f["members"][0]["lines"], len(f["groups"]), int(f["test"]),
                "%d/%d" % (f["rebuilt"], len(f["members"])), f["members"][0]["id"]) for f in fams])
    fill_rows = []
    for f in fams:
        for m, fl in zip(f["members"], f["fills"]):
            for k, i in enumerate(f["varying"]):
                fill_rows.append((f["id"], m["id"], k + 1, f["kinds"][i], fl[MARK + str(i + 1)]))
            if m["frame"]["doc"] is not None:
                fill_rows.append((f["id"], m["id"], "doc", "doc", repr(m["frame"]["doc"])))
    write_csv(os.path.join(out, "cuts.csv"),
              ["cut", "groups", "biggest", "links", "cross_links", "cross_share", "templates_split", "repeated_lines_across_groups"],
              [tuple(c[k] for k in ("cut", "groups", "biggest", "links", "cross_links", "cross_share", "templates_split", "repeated_lines_across_groups")) for c in cs])
    write_csv(os.path.join(out, "phrases.csv"),
              ["phrase", "members", "functions", "blanks", "slots", "nodes", "lines_each", "lines_total", "lines_saved", "groups", "rebuilt", "first_member"],
              [(f["id"], len(f["members"]), len({m["fn"]["id"] for m in f["members"]}), len(f["varying"]), f["slots"], f["size"],
                f["members"][0]["lines"], f["lines"], (len(f["members"]) - 1) * f["members"][0]["lines"], len(f["groups"]),
                "%d/%d" % (f["rebuilt"], len(f["members"])), f["members"][0]["fn"]["id"]) for f in phr])
    for f in phr:
        for m, fl in zip(f["members"], f["fills"]):
            for k, i in enumerate(f["varying"]):
                fill_rows.append((f["id"], m["fn"]["id"] + "@%d" % m["at"], k + 1, f["kinds"][i], fl[MARK + str(i + 1)]))
            tall.append((m["fn"]["id"], "uses", f["id"], origin))
        tall += [(f["id"], "kind", "phrase", origin), (f["id"], "members", len(f["members"]), origin),
                 (f["id"], "rebuilt", "%d/%d" % (f["rebuilt"], len(f["members"])), "tested: rebuild equals original tree")]
    write_csv(os.path.join(out, "fills.csv"), ["shape", "member", "slot", "slot_kind", "value"], fill_rows)
    write_csv(os.path.join(out, "objects.csv"), ["entity", "attr", "value", "origin"], tall)
    write_csv(os.path.join(out, "idioms.csv"), ["idiom", "members", "spellings", "groups", "first_line", "first_member"],
              [(r["id"], r["members"], r["spellings"], r["groups"], r["example"], r["where"]) for r in ids])
    shapes = []
    for f in fams + phr:
        phrase = f["id"].startswith("P")
        text = (shape_text(f["members"][0]["tree"], f["members"][0]["order"], f["varying"], f["fills"][0]) if phrase
                else template_text(f))
        derived = 0
        if text is not None:
            for m, fl in zip(f["members"], f["fills"]):
                blanks = {k + 1: fl[MARK + str(i + 1)] for k, i in enumerate(f["varying"])}
                if phrase:
                    orig = m["node"]
                else:
                    orig = copy.deepcopy(m["node"])
                    orig.body = strip_doc(orig)[1]
                derived += derive_ok(text, blanks, orig)
        f["derived"] = derived
        key = "py-" + hashlib.sha1((text or f["key"]).encode()).hexdigest()[:12]
        f["skey"], f["text"] = key, text
        shapes.append((f["id"], key, "python", text if text is not None else "", ";".join(f["kinds"][i] for i in f["varying"]),
                       len(f["members"]), "rebuilt %d/%d; derived from text %d/%d" % (f["rebuilt"], len(f["members"]), derived, len(f["members"]))))
    write_csv(os.path.join(out, "cards.csv"), ["entity", "attr", "value", "origin"], card_rows(fams + phr, fns, links))
    write_csv(os.path.join(out, "shapes.csv"), ["shape", "key", "lang", "text", "slot_kinds", "members", "tested"], shapes)
    tested = sum(f["rebuilt"] for f in fams + phr)
    total = sum(len(f["members"]) for f in fams + phr)
    derived = sum(f["derived"] for f in fams + phr)
    report = {"files": sum(1 for o in objs if o[1] == "file"), "functions": len(fns), "links": len(links),
              "templates": len(fams), "phrases": len(phr),
              "phrase_lines_saved_if_shared": sum((len(f["members"]) - 1) * f["members"][0]["lines"] for f in phr),
              "template_members": total, "derived_from_text": derived, "rebuilt": tested,
              "lines_in_templates": sum(f["lines"] for f in fams),
              "lines_saved_if_shared": sum((len(f["members"]) - 1) * f["members"][0]["lines"] for f in fams),
              "idioms": len(ids), "idiom_members": sum(r["members"] for r in ids),
              "idiom_spellings": sum(r["spellings"] for r in ids), "cross_folder_templates": sum(1 for f in fams if len(f["groups"]) > 1),
              "parse_errors": len(errors), "object_rows": len(tall)}
    with open(os.path.join(out, "summary.json"), "w", encoding="utf-8") as fh:
        json.dump(report, fh, indent=1)
    if summary:
        for k, v in report.items():
            print("%-26s %s" % (k, v))
        for c in cs:
            print("cut %-10s groups %4d  cross-links %5d (%.0f%%)  templates split %3d  repeated lines across groups %5d"
                  % (c["cut"], c["groups"], c["cross_links"], 100 * c["cross_share"], c["templates_split"], c["repeated_lines_across_groups"]))
    return {"report": report, "fams": fams, "phrases": phr, "cuts": cs, "fns": fns, "idioms": ids, "shapes": shapes}


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--root", default=os.path.abspath(os.path.join(HERE, "..", "..")))
    ap.add_argument("--out", default=os.path.join(HERE, "out"))
    ap.add_argument("--summary", action="store_true")
    a = ap.parse_args()
    report = run(a.root, a.out, a.summary)["report"]
    if report["rebuilt"] != report["template_members"]:
        print("FAIL: %d of %d template members did not rebuild from their rows" % (report["template_members"] - report["rebuilt"], report["template_members"]), file=sys.stderr)
        sys.exit(1)


if __name__ == "__main__":
    main()
