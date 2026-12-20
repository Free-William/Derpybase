# SPDX-License-Identifier: Apache-2.0
# DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
"""Walk the whole codebase from the kernel up and sort every line of code into rows, Mad Libs card or host code.

Every rule, marker and word mapping is a row in rows/ (buckets, rules, markers, constructs, calls, layers); this file
only reads the code and applies them. Python is read with ast, JavaScript (files and <script> blocks) with acorn
through walk_js.mjs, CSS and HTML markup by line. Exact Mad Libs shapes come from tools/code-layer (each member must
rebuild from its rows). Derpish words are checked against modules/derpish/rows/words.csv on every run.

    python tools/data-in-code/walk/walk.py            # writes out/ and prints the summary
    python tools/data-in-code/walk/walk.py --json     # the summary as JSON
"""
import argparse
import ast
import csv
import io
import json
import os
import re
import subprocess
import sys
import tokenize
from collections import Counter, defaultdict

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "code-layer"))
import layer  # noqa: E402  (tools/code-layer, PR 408)

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
TEST = re.compile(r"(^|/)(tests?|testing)(/|$)|(^|/)test_[^/]*$|_test\.|\.test\.|(^|/)mutat|(^|/)conftest\.py$", re.I)
SKIPD = {"node_modules", ".git", "__pycache__", "dist", "build", "vendor", "target", ".venv", "venv"}
CODE_EXT = {".py": "py", ".js": "js", ".mjs": "js", ".cjs": "js", ".html": "html", ".htm": "html", ".css": "css"}
STDLIB = set(getattr(sys, "stdlib_module_names", ()))
SQL = re.compile(r"^\s*(SELECT|WITH|INSERT|UPDATE|DELETE|CREATE|DROP|ALTER|PRAGMA)\b", re.I)
OPS = {ast.Eq: "==", ast.NotEq: "!=", ast.Lt: "<", ast.LtE: "<=", ast.Gt: ">", ast.GtE: ">=", ast.In: "in",
       ast.NotIn: "notin", ast.Is: "is", ast.IsNot: "isnot", ast.And: "and", ast.Or: "or", ast.Not: "not",
       ast.USub: "neg", ast.UAdd: "pos", ast.Invert: "~", ast.Add: "+", ast.Sub: "-", ast.Mult: "*", ast.Div: "/",
       ast.FloorDiv: "//", ast.Mod: "%", ast.Pow: "**", ast.BitAnd: "&", ast.BitOr: "|", ast.BitXor: "^",
       ast.LShift: "<<", ast.RShift: ">>", ast.MatMult: "@"}


def rows(name, folder=None):
    with open(os.path.join(folder or os.path.join(HERE, "rows"), name), newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


# ---- the rows -------------------------------------------------------------------------------------------------------
class Book:
    """Everything the walk decides with, read from rows."""

    def __init__(self, root):
        here = os.path.join(root, "modules", "derpish", "rows")
        # someone else's repo has no Derpish of its own: judge it against ours
        self.words = {r["word"] for r in rows("words.csv", here if os.path.isdir(here) else os.path.join(ROOT, "modules", "derpish", "rows"))}
        self.cons = {}
        for r in rows("constructs.csv"):
            self.cons[r["construct"]] = r["word"]
        self.calls = {"py": {}, "js": {}, "any": {}}
        for r in rows("calls.csv"):
            self.calls[r["lang"]][r["name"]] = r["word"]
        self.markers = defaultdict(list)
        for r in rows("markers.csv"):
            self.markers[(r["lang"], r["match"])].append((r["pattern"], r["kind"]))
        self.layers = sorted(rows("layers.csv"), key=lambda r: int(r["order"]))
        bad = [w for w in list(self.cons.values()) + [w for d in self.calls.values() for w in d.values()]
               if w not in self.words and not w.startswith("need:") and w not in ("(structure)", "host")]
        self.unknown_words = sorted(set(bad))  # a mapped word that Derpish no longer has counts as a gap

    def word(self, w):
        """A word from the rows, checked against the live Derpish list: 'ok', or the missing word."""
        if w in ("(structure)",) or w in self.words:
            return None
        return w[5:] if w.startswith("need:") else w

    def host_kind(self, lang, name=None, method=None, prop=None, readprop=None, stmt=None):
        for la in (lang,):
            if name:
                for p, k in self.markers.get((la, "prefix"), ()):
                    if name == p or name.startswith(p + "."):
                        return k
                for p, k in self.markers.get((la, "name"), ()):
                    if name == p:
                        return k
            if method:
                for p, k in self.markers.get((la, "method"), ()):
                    if method == p:
                        return k
            if prop:
                for p, k in self.markers.get((la, "prop"), ()):
                    if prop == p:
                        return k
            if readprop:
                for p, k in self.markers.get((la, "readprop"), ()):
                    if readprop == p:
                        return k
            if stmt:
                for p, k in self.markers.get((la, "stmt"), ()):
                    if stmt == p:
                        return k
        return None

    def layer(self, rel):
        for r in self.layers:
            if any(rel.startswith(p) for p in r["prefix"].split("|")):
                return int(r["order"]), r["layer"]
        return 10, "other modules"


# ---- files ----------------------------------------------------------------------------------------------------------
ONLY = []   # path prefixes to keep (--only): someone else's product source, not their bundles or docs


def files(root):
    try:
        listed = subprocess.run(["git", "-C", root, "ls-files"], capture_output=True, text=True, check=True).stdout.split("\n")
    except (OSError, subprocess.CalledProcessError):
        listed = [os.path.relpath(os.path.join(d, f), root) for d, ds, fs in os.walk(root) for f in fs]
    skips = layer.skipped(root)  # one copy: tools/code-layer reads skip.csv + generated.csv, kernel kept
    for rel in sorted(x.replace(os.sep, "/") for x in listed if x):
        ext = os.path.splitext(rel)[1].lower()
        if ext not in CODE_EXT or any(part in SKIPD for part in rel.split("/")):
            continue
        if any(rel == s or (s.endswith("/") and rel.startswith(s)) for s in skips):
            continue
        if ONLY and not any(rel == o or (o.endswith("/") and rel.startswith(o)) for o in ONLY):
            continue
        p = os.path.join(root, rel)
        if not os.path.isfile(p) or os.path.getsize(p) > 1_500_000 or rel.endswith(".min.js"):
            continue
        yield rel, CODE_EXT[ext]


# ---- Python facts ---------------------------------------------------------------------------------------------------
def code_lines(src):
    """Lines that hold code (not blank, not only a comment)."""
    out = set()
    try:
        for t in tokenize.generate_tokens(io.StringIO(src).readline):
            if t.type in (tokenize.COMMENT, tokenize.NL, tokenize.NEWLINE, tokenize.INDENT, tokenize.DEDENT,
                          tokenize.ENCODING, tokenize.ENDMARKER):
                continue
            out.update(range(t.start[0], t.end[0] + 1))
    except (tokenize.TokenError, IndentationError, SyntaxError):
        out = {i + 1 for i, l in enumerate(src.split("\n")) if l.strip() and not l.strip().startswith("#")}
    return out


def dotted(n, alias):
    parts = []
    while isinstance(n, ast.Attribute):
        parts.append(n.attr)
        n = n.value
    if isinstance(n, ast.Name):
        parts.append(alias.get(n.id, n.id))
        return ".".join(reversed(parts)), True
    return ".".join(reversed(parts)), False


def scalar(n):
    return isinstance(n, ast.Constant) or (isinstance(n, ast.UnaryOp) and isinstance(n.operand, ast.Constant))


def leaves(n):
    if isinstance(n, ast.Dict):
        s = t = 0
        for k, v in zip(n.keys, n.values):
            a, b = leaves(v)
            s, t = s + a, t + b
        return s, t
    if isinstance(n, (ast.List, ast.Tuple, ast.Set)):
        s = t = 0
        for e in n.elts:
            a, b = leaves(e)
            s, t = s + a, t + b
        return s, t
    if isinstance(n, ast.Call) and isinstance(n.func, (ast.Name, ast.Attribute)) and n.args and not n.keywords:
        s = t = 0
        for e in n.args:  # a row written as a call: N('native', 'drawn', ...) is a row of plain values
            a, b = leaves(e)
            s, t = s + a, t + b
        return (s, t) if s == t else (0, max(1, t))
    return (1, 1) if scalar(n) else (0, 1)


def is_literal(n):
    if not isinstance(n, (ast.Dict, ast.List, ast.Tuple, ast.Set)):
        return False
    s, t = leaves(n)
    return s >= 3 and s / t >= 0.8


def const_test(t):
    return (isinstance(t, ast.Compare) and len(t.ops) == 1 and isinstance(t.ops[0], (ast.Eq, ast.In))
            and isinstance(t.left, (ast.Name, ast.Attribute, ast.Subscript))
            and (scalar(t.comparators[0]) or is_literal(t.comparators[0]) or
                 (isinstance(t.comparators[0], (ast.Tuple, ast.List, ast.Set)) and all(scalar(e) for e in t.comparators[0].elts))))


def plain_arm(body):
    if len(body) != 1:
        return False
    s = body[0]
    v = s.value if isinstance(s, (ast.Return, ast.Assign)) else None
    return v is not None and (scalar(v) or is_literal(v) or isinstance(v, ast.Name))


def decision_chain(node):
    n, arms = node, 0
    while isinstance(n, ast.If):
        if not (const_test(n.test) and plain_arm(n.body)):
            return 0
        arms += 1
        if len(n.orelse) == 1 and isinstance(n.orelse[0], ast.If):
            n = n.orelse[0]
        elif not n.orelse or plain_arm(n.orelse):
            break
        else:
            return 0
    return arms


def carries(loop):
    """A loop whose steps feed the next one (v = f(v) inside it) is a fold, not 'each' (fork walk-to-rows, bi_flex look)."""
    for n in ast.walk(loop):
        if isinstance(n, ast.Assign) and n is not loop:
            names = {t.id for t in n.targets if isinstance(t, ast.Name)}
            if names & {x.id for x in ast.walk(n.value) if isinstance(x, ast.Name)}:
                return True
    return False


class PyFacts:
    def __init__(self, book, local_names, repo_modules):
        self.b, self.local, self.repo = book, local_names, repo_modules

    def file(self, rel, src):
        tree = ast.parse(src)
        alias = {}
        for n in ast.walk(tree):
            if isinstance(n, ast.Import):
                for a in n.names:
                    alias[a.asname or a.name.split(".")[0]] = a.name if a.asname else a.name.split(".")[0]
            elif isinstance(n, ast.ImportFrom) and n.module and not n.level:
                for a in n.names:
                    alias[a.asname or a.name] = n.module + "." + a.name
        self.alias = alias
        units = []
        self.block(tree.body, units, doc_ok=True)
        return units

    # one unit per statement (compound statements first, their children override their lines)
    def block(self, body, units, doc_ok=False):
        for i, st in enumerate(body):
            if doc_ok and i == 0 and isinstance(st, ast.Expr) and isinstance(st.value, ast.Constant) and isinstance(st.value.value, str):
                units.append(self.unit(st, [], cons=[], bucket="prose"))
                continue
            self.stmt(st, units)

    def unit(self, st, exprs, cons, bucket=None, a=None, b=None, stmt=None, fn=None):
        u = {"a": a or st.lineno, "b": b or (st.end_lineno or st.lineno), "cons": list(cons), "calls": [], "host": [],
             "need": [], "bucket": bucket, "template": False, "literal": False, "fn": fn}
        if stmt:
            k = self.b.host_kind("py", stmt=stmt)
            if k:
                u["host"].append(k)
        for e in exprs:
            if e is not None:
                self.expr(e, u)
        return u

    def stmt(self, st, units):
        T = type(st)
        if T in (ast.Import, ast.ImportFrom, ast.Pass):
            units.append(self.unit(st, [], [], bucket="wiring"))
        elif T in (ast.FunctionDef, ast.AsyncFunctionDef):
            a = min([d.lineno for d in st.decorator_list] + [st.lineno])
            hb = max(st.lineno, st.body[0].lineno - 1)
            u = self.unit(st, st.decorator_list + st.args.defaults + [d for d in st.args.kw_defaults if d], ["def"], a=a, b=hb)
            u["fnhead"] = (a, st.end_lineno)
            units.append(u)
            self.block(st.body, units, doc_ok=True)
        elif T is ast.ClassDef:
            a = min([d.lineno for d in st.decorator_list] + [st.lineno])
            units.append(self.unit(st, [], [], bucket="wiring", a=a, b=max(st.lineno, st.body[0].lineno - 1)))
            self.block(st.body, units, doc_ok=True)
        elif T is ast.If:
            if (isinstance(st.test, ast.Compare) and isinstance(st.test.left, ast.Name) and st.test.left.id == "__name__"):
                units.append(self.unit(st, [], [], bucket="wiring", b=st.lineno))
                self.block(st.body, units)
                return
            arms = decision_chain(st)
            if arms >= 3:
                u = self.unit(st, [], ["if"])
                u["decision"] = arms
                units.append(u)
                return
            units.append(self.unit(st, [st.test], ["if"]))
            self.block(st.body, units)
            self.block(st.orelse, units)
        elif T in (ast.For, ast.AsyncFor):
            units.append(self.unit(st, [st.target, st.iter], ["for-each"] + (["fold"] if carries(st) else []),
                                   stmt="asyncfor" if T is ast.AsyncFor else None))
            self.block(st.body, units)
            self.block(st.orelse, units)
        elif T is ast.While:
            units.append(self.unit(st, [st.test], ["while"]))
            self.block(st.body, units)
            self.block(st.orelse, units)
        elif T in (ast.With, ast.AsyncWith):
            units.append(self.unit(st, [i.context_expr for i in st.items], [], stmt="with"))
            self.block(st.body, units)
        elif T is ast.Try or T.__name__ == "TryStar":
            units.append(self.unit(st, [h.type for h in st.handlers], [], stmt="try"))
            self.block(st.body, units)
            for h in st.handlers:
                self.block(h.body, units)
            self.block(st.orelse, units)
            self.block(st.finalbody, units)
        elif T is ast.Match:
            units.append(self.unit(st, [st.subject], ["switch"]))
            for c in st.cases:
                self.block(c.body, units)
        else:
            cons = {ast.Assign: ["assign"], ast.AnnAssign: ["assign"], ast.Return: ["return"], ast.Raise: ["raise"],
                    ast.Assert: ["assert"], ast.Break: ["break"], ast.Continue: ["continue"], ast.Delete: ["del"]}.get(T, [])
            if T is ast.AugAssign:
                cons = ["op:" + OPS.get(type(st.op), "?")]
            stmt = {ast.Global: "global", ast.Nonlocal: "nonlocal"}.get(T)
            u = self.unit(st, [st], cons, stmt=stmt)
            v = getattr(st, "value", None)
            if v is not None and is_literal(v):
                u["literal"] = True
            units.append(u)

    def expr(self, root, u):
        stack = [root]
        while stack:
            n = stack.pop()
            if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)) and n is not root:
                continue
            T = type(n)
            if T is ast.Compare:
                u["cons"] += ["op:" + OPS[type(o)] for o in n.ops]
            elif T is ast.BoolOp:
                u["cons"].append("op:" + OPS[type(n.op)])
            elif T is ast.UnaryOp:
                u["cons"].append("op:" + OPS[type(n.op)])
            elif T is ast.BinOp:
                texty = any(isinstance(x, ast.JoinedStr) or (isinstance(x, ast.Constant) and isinstance(x.value, str)) for x in (n.left, n.right))
                u["cons"].append("fstring" if texty and type(n.op) in (ast.Add, ast.Mod) else "op:" + OPS[type(n.op)])
            elif T is ast.IfExp:
                u["cons"].append("ifexp")
            elif T is ast.Subscript:
                u["cons"].append("slice" if isinstance(n.slice, ast.Slice) else "index")
            elif T in (ast.ListComp, ast.SetComp, ast.DictComp, ast.GeneratorExp):
                u["cons"].append("comp")
                if any(g.ifs for g in n.generators):
                    u["cons"].append("comp-if")
            elif T is ast.Lambda:
                u["cons"].append("lambda")
            elif T is ast.JoinedStr:
                if (n.end_lineno or n.lineno) - n.lineno >= 2:
                    u["template"] = True
                u["cons"].append("fstring")
            elif T is ast.Constant and isinstance(n.value, str):
                if (n.end_lineno or n.lineno) - n.lineno >= 2 or SQL.match(n.value):
                    u["template"] = True
            elif T in (ast.Yield, ast.YieldFrom):
                u["cons"].append("yield")
            elif T is ast.Await:
                u["host"].append(self.b.host_kind("py", stmt="await") or "io")
            elif T in (ast.Dict, ast.List, ast.Tuple, ast.Set) and getattr(n, "elts", None) or (T is ast.Dict and n.keys):
                u["cons"].append("container")
            elif T is ast.Starred:
                u["cons"].append("starred")
            elif T is ast.NamedExpr:
                u["cons"].append("assign")
            elif T is ast.Attribute and not getattr(n, "_callee", False):
                name, rooted = dotted(n, self.alias)
                k = self.b.host_kind("py", name=name) if rooted and name.split(".")[0] in STDLIB | {"numpy", "pandas"} else None
                if k:
                    u["host"].append(k)
                else:
                    u["cons"].append("attr")
            elif T is ast.Call:
                self.call(n, u)
                if isinstance(n.func, ast.Attribute):
                    n.func._callee = True
            stack.extend(ast.iter_child_nodes(n))

    def call(self, n, u):
        f = n.func
        name, rooted = dotted(f, self.alias) if isinstance(f, (ast.Name, ast.Attribute)) else ("", False)
        u["calls"].append(name or "?")
        if isinstance(f, ast.Name):
            nm = self.alias.get(f.id, f.id)
            k = self.b.host_kind("py", name=nm)
            if k:
                u["host"].append(k)
                return
            if nm in self.b.calls["py"]:
                u["cons"].append("@" + self.b.calls["py"][nm])
                return
            top = nm.split(".")[0]
            if "." in nm and top in STDLIB and top not in self.repo:
                u["cons"].append("@need:unmapped " + nm)
                return
            if "." in nm and top not in STDLIB and top not in self.repo:
                u["host"].append("lib")
                return
            u["cons"].append("call-local")
            return
        if isinstance(f, ast.Attribute):
            top = name.split(".")[0] if rooted else ""
            is_module = rooted and (top in STDLIB or top in self.repo) and isinstance(_root(f), ast.Name) and _root(f).id in self.alias
            if is_module or (rooted and top in STDLIB and _root(f).id == top):
                k = self.b.host_kind("py", name=name)
                if k:
                    u["host"].append(k)
                    return
                if name in self.b.calls["py"]:
                    u["cons"].append("@" + self.b.calls["py"][name])
                    return
                if top in self.repo and top not in STDLIB:
                    u["cons"].append("call-local")
                    return
                u["cons"].append("@need:unmapped " + name)
                return
            if rooted and top not in STDLIB and top not in self.repo and isinstance(_root(f), ast.Name) and _root(f).id in self.alias:
                u["host"].append("lib")
                return
            m = f.attr
            k = self.b.host_kind("py", method=m)
            if k:
                u["host"].append(k)
                return
            if "." + m in self.b.calls["any"]:
                w = self.b.calls["any"]["." + m]
                if w == "host":
                    u["host"].append("io")
                else:
                    u["cons"].append("@" + w)
                return
            if m in self.local:
                u["cons"].append("call-local")
                return
            u["cons"].append("@need:unmapped ." + m)
            return
        u["cons"].append("call-local")


def _root(n):
    while isinstance(n, ast.Attribute):
        n = n.value
    return n


# ---- HTML and CSS ---------------------------------------------------------------------------------------------------
SCRIPT = re.compile(r"<script\b([^>]*)>(.*?)</script\s*>", re.S | re.I)
STYLE = re.compile(r"<style\b[^>]*>(.*?)</style\s*>", re.S | re.I)


def html_parts(src):
    """Script blocks (start line, text, kind) and line sets for style and markup."""
    scripts, style = [], set()
    covered = set()
    for m in SCRIPT.finditer(src):
        attrs, body = m.group(1), m.group(2)
        a = src.count("\n", 0, m.start(2)) + 1
        b = src.count("\n", 0, m.end(2)) + 1
        covered.update(range(src.count("\n", 0, m.start()) + 1, src.count("\n", 0, m.end()) + 2))
        if re.search(r"type\s*=\s*['\"]?(application/(ld\+)?json|importmap|text/csv|text/plain)", attrs, re.I):
            scripts.append((a, body, "data"))
        elif re.search(r"\bsrc\s*=", attrs, re.I) and not body.strip():
            continue
        else:
            scripts.append((a, body, "module" if "module" in attrs else "script"))
    for m in STYLE.finditer(src):
        a = src.count("\n", 0, m.start()) + 1
        b = src.count("\n", 0, m.end()) + 1
        style.update(range(a, b + 1))
    lines = src.split("\n")
    markup = {i + 1 for i, l in enumerate(lines) if l.strip()} - covered - style
    style = {i for i in style if lines[i - 1].strip()}
    return scripts, style, markup


# ---- the walk -------------------------------------------------------------------------------------------------------
def card_ranges(root):
    """Line ranges of exact code-layer shape members that rebuilt from their rows: {file: [(a, b, shape)]}."""
    import contextlib
    with contextlib.redirect_stdout(io.StringIO()):
        res = layer.run(root, os.path.join(HERE, "out", ".code-layer"), False)
    out = defaultdict(list)
    for fam in res["fams"]:
        if fam["rebuilt"] != len(fam["members"]):
            continue
        for m in fam["members"]:
            n = m["node"]
            a = min([d.lineno for d in n.decorator_list] + [n.lineno])
            out[m["file"]].append((a, n.end_lineno, fam["id"]))
    for fam in res["phrases"]:
        if fam["rebuilt"] != len(fam["members"]):
            continue
        for m in fam["members"]:
            out[m["fn"]["file"]].append((m["node"].lineno, m["node"].end_lineno, fam["id"]))
    return out, layer.skipped(root)


def classify(book, u):
    """The rules in rules.csv, in order. Returns (bucket, host kinds, missing words)."""
    if u.get("bucket"):
        return u["bucket"], [], []
    if u.get("template") and not (u["host"] and u["b"] - u["a"] < 2):
        return "card:template", [], []
    cli = {p for p, _ in book.markers.get(("py", "cli"), ())}
    if u["calls"] and not u["host"] and all(c.split(".")[-1] in cli for c in u["calls"]):
        return "rows:data", [], []
    if u.get("literal") and not u["host"]:
        return "rows:data", [], []
    if u.get("decision"):
        return "rows:data", [], []
    if u["host"]:
        return "host", sorted(set(u["host"])), []
    need = []
    for c in u["cons"]:
        w = c[1:] if c.startswith("@") else book.cons.get(c, "need:unmapped " + c)
        if w == "host":
            return "host", ["io"], []
        miss = book.word(w)
        if miss:
            need.append(miss)
    return ("rows:needs-word", [], sorted(set(need))) if need else ("rows:logic", [], [])


def walk(root, use_cards=True):
    book = Book(root)
    flist = list(files(root))
    cards, layer_skips = (card_ranges(root) if use_cards else ({}, set()))
    # local names: every function and method we define, and every repo module
    local, repo_mods = set(), set()
    py_src = {}
    for rel, lang in flist:
        if lang == "py":
            repo_mods.add(os.path.splitext(os.path.basename(rel))[0])
            repo_mods.update(p_ for p_ in rel.split("/")[:-1] if p_ not in STDLIB)  # package folders are the repo's own too (import rich.console)
            try:
                src = open(os.path.join(root, rel), encoding="utf-8").read()
                py_src[rel] = src
                for n in ast.walk(ast.parse(src)):
                    if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
                        local.add(n.name)
            except (SyntaxError, UnicodeDecodeError, ValueError):
                pass
    pyf = PyFacts(book, local, repo_mods)
    per_file = {}
    js_jobs = []
    errors = []
    for rel, lang in flist:
        src_path = os.path.join(root, rel)
        if lang == "py":
            src = py_src.get(rel)
            if src is None:
                errors.append((rel, "unparsed"))
                continue
            try:
                units = pyf.file(rel, src)
            except (SyntaxError, ValueError) as e:
                errors.append((rel, e.__class__.__name__))
                continue
            per_file[rel] = ("py", code_lines(src), units)
        elif lang == "css":
            src = open(src_path, encoding="utf-8", errors="replace").read()
            lines = {i + 1 for i, l in enumerate(src.split("\n")) if l.strip() and not l.strip().startswith(("/*", "*"))}
            per_file[rel] = ("css", lines, [{"a": 1, "b": len(src.split("\n")), "bucket": "rows:style", "cons": [], "host": [], "calls": []}])
        elif lang == "js":
            js_jobs.append({"rel": rel, "off": 0, "kind": "file"})
        else:
            src = open(src_path, encoding="utf-8", errors="replace").read()
            scripts, style, markup = html_parts(src)
            units = [{"a": i, "b": i, "bucket": "rows:style", "cons": [], "host": [], "calls": []} for i in sorted(style)]
            units += [{"a": i, "b": i, "bucket": "card:markup", "cons": [], "host": [], "calls": []} for i in sorted(markup)]
            lines = set(style) | set(markup)
            for a, body, kind in scripts:
                blines = {a + i for i, l in enumerate(body.split("\n")) if l.strip() and not l.strip().startswith("//")}
                lines |= blines
                if kind == "data":
                    units += [{"a": i, "b": i, "bucket": "rows:data", "cons": [], "host": [], "calls": []} for i in sorted(blines)]
                else:
                    js_jobs.append({"rel": rel, "off": a - 1, "kind": kind, "text": body})
            per_file[rel] = ("html", lines, units)
    if js_jobs:
        js_units, js_lines, js_err = run_js(root, js_jobs, local)
        errors += js_err
        for rel, us in js_units.items():
            if rel in per_file:
                per_file[rel][2].extend(us)
            else:
                per_file[rel] = ("js", js_lines.get(rel, set()), us)
    # assign buckets to lines
    result = []
    gaps = Counter()
    gap_files = defaultdict(set)
    hosts = Counter()
    unmapped = Counter()
    for rel, (lang, lines, units) in sorted(per_file.items()):
        if rel in layer_skips and lang == "py" and not rel.startswith("kernel"):
            pass
        line_b, line_need, line_host = {}, {}, {}
        heads, spans = [], []
        for u in units:
            if u.get("span") and not u.get("fnhead") and u.get("a") is None:
                spans.append(tuple(u["span"]))
                continue
            bk, hk, need = classify(book, u)
            for i in range(u["a"], u["b"] + 1):
                line_b[i], line_need[i], line_host[i] = bk, need, hk
            if u.get("fnhead"):
                heads.append((u["a"], u["b"], u["fnhead"]))
                spans.append(tuple(u["fnhead"]))
            if u.get("span"):
                spans.append(tuple(u["span"]))
        # a def line goes with the majority of its body (a program row is as movable as its steps)
        for a, b, (fa, fb) in heads:
            body = Counter(line_b.get(i) for i in range(b + 1, fb + 1) if i in lines and line_b.get(i) not in ("prose", None))
            if body:
                win = body.most_common(1)[0][0]
                for i in range(a, b + 1):
                    if line_b.get(i) in ("rows:logic", "rows:needs-word", "host"):
                        line_b[i], line_need[i], line_host[i] = win, [], []
        for a, b, shape in cards.get(rel, ()):
            for i in range(a, b + 1):
                if line_b.get(i) not in ("prose", "wiring"):
                    line_b[i], line_need[i], line_host[i] = "card:proven", [], []
        # strict view: a function (innermost) that calls the host anywhere in its own lines stays code as written
        own = {}
        for a, b in sorted(set(spans), key=lambda x: -(x[1] - x[0])):
            for i in range(a, b + 1):
                own[i] = (a, b)
        tainted = {own[i] for i in lines if i in own and line_b.get(i) == "host"}
        strict = {i: ("host" if own.get(i) in tainted and line_b.get(i) not in ("prose", "wiring") else line_b.get(i, "wiring")) for i in lines}
        test = bool(TEST.search(rel))
        order, layer_name = book.layer(rel)
        if not test:
            src_l = None
            for a, b in sorted(set(spans)):
                mine = [i for i in lines if own.get(i) == (a, b)]
                c = Counter(line_b.get(i, "wiring") for i in mine)
                if True:
                    FUNCS.append({"file": rel, "a": a, "b": b, "layer": layer_name, "own_lines": len(mine),
                                  **{k: c.get(k, 0) for k in BUCKETS},
                                  "missing": "|".join(sorted({w for i in mine for w in line_need.get(i, ())}))})
        cnt = Counter("strict " + b for b in strict.values())
        for i in lines:
            bk = line_b.get(i, "wiring")
            cnt[bk] += 1
            if not test and bk == "rows:needs-word":
                NEEDS[frozenset(line_need.get(i, ()))] += 1
            if not test:
                for w in line_need.get(i, ()):
                    gaps[w] += 1 / max(1, len(line_need[i]))
                    gap_files[w].add(rel)
                    if w.startswith("unmapped"):
                        unmapped[w] += 1
                for k in line_host.get(i, ()):
                    hosts[(layer_name, k)] += 1 / max(1, len(line_host[i]))
        if SHOW.get("file") == rel:
            src_l = open(os.path.join(root, rel), encoding="utf-8", errors="replace").read().split("\n")
            for i in sorted(lines):
                print("%-16s %-22s %4d  %s" % (line_b.get(i, "wiring"), ",".join(line_need.get(i, ()))[:22] or ",".join(line_host.get(i, ())), i, src_l[i - 1][:110]))
        result.append({"file": rel, "lang": lang, "role": "test" if test else "code", "layer_order": order,
                       "layer": layer_name, **{k: cnt.get(k, 0) for k in BUCKETS},
                       **{"strict " + k: cnt.get("strict " + k, 0) for k in BUCKETS}})
    return result, gaps, gap_files, hosts, unmapped, errors, book


SHOW = {}
FUNCS = []
NEEDS = Counter()   # set of missing words -> product lines waiting on exactly that set


def word_order(needs, top=15):
    """Greedy: the word that frees the most lines next, given the words before it (a line frees when all its words are in)."""
    have, out, left = set(), [], Counter(needs)
    words = {w for k in needs for w in k}
    for _ in range(min(top, len(words))):
        best = max(sorted(words - have), key=lambda w: sum(v for k, v in left.items() if k <= have | {w}))
        freed = sum(v for k, v in left.items() if k <= have | {best})
        have.add(best)
        for k in [k for k in left if k <= have]:
            del left[k]
        out.append((best, freed))
    return out
BUCKETS = ["rows:data", "rows:style", "rows:logic", "rows:needs-word", "card:proven", "card:template", "card:markup",
           "host", "wiring", "prose"]


def run_js(root, jobs, local):
    script = os.path.join(HERE, "walk_js.mjs")
    payload = json.dumps({"root": root, "jobs": jobs, "local": sorted(local)})
    p = subprocess.run(["node", script], input=payload, capture_output=True, text=True)
    if p.returncode != 0:
        print(p.stderr[-2000:], file=sys.stderr)
        return {}, {}, [("(javascript)", "acorn missing or walk_js failed")]
    data = json.loads(p.stdout)
    return data["units"], {k: set(v) for k, v in data["lines"].items()}, [tuple(e) for e in data["errors"]]


def summarize(result, gaps, hosts):
    def share(rows_, keys):
        tot = sum(r[k] for r in rows_ for k in BUCKETS if k not in ("prose",))
        return {k: sum(r[k] for r in rows_) for k in keys}, tot
    code = [r for r in result if r["role"] == "code"]
    groups = {"rows": ["rows:data", "rows:style", "rows:logic"], "rows once Derpish has the word": ["rows:needs-word"],
              "card": ["card:proven", "card:template", "card:markup"], "host": ["host"], "wiring": ["wiring"]}
    by_layer = []
    layers = sorted({(r["layer_order"], r["layer"]) for r in result})
    for o, name in layers:
        rs = [r for r in code if r["layer"] == name]
        tot = sum(r[k] for r in rs for k in BUCKETS if k != "prose")
        row = {"order": o, "layer": name, "lines": tot}
        for k in BUCKETS:
            row[k] = sum(r[k] for r in rs)
            row["strict " + k] = sum(r["strict " + k] for r in rs)
        by_layer.append(row)
    return by_layer, groups


def write_out(out, result, gaps, gap_files, hosts, unmapped, errors, by_layer):
    os.makedirs(out, exist_ok=True)
    with open(os.path.join(out, "files.csv"), "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, ["file", "lang", "role", "layer_order", "layer"] + BUCKETS + ["strict " + k for k in BUCKETS])
        w.writeheader()
        w.writerows(result)
    with open(os.path.join(out, "layers.csv"), "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, ["order", "layer", "lines"] + BUCKETS + ["strict " + k for k in BUCKETS])
        w.writeheader()
        w.writerows(by_layer)
    with open(os.path.join(out, "functions.csv"), "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, ["file", "a", "b", "layer", "own_lines"] + BUCKETS + ["missing"])
        w.writeheader()
        w.writerows(FUNCS)
    with open(os.path.join(out, "gaps.csv"), "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["missing", "lines_freed", "files", "example_files"])
        for k, v in gaps.most_common():
            w.writerow([k, round(v), len(gap_files[k]), "|".join(sorted(gap_files[k])[:3])])
    with open(os.path.join(out, "host.csv"), "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["layer", "kind", "lines"])
        for (layer_name, k), v in sorted(hosts.items(), key=lambda x: (-x[1])):
            w.writerow([layer_name, k, round(v)])
    reasons = {r["kind"]: r for r in rows("host_reasons.csv")}
    by_kind = Counter()
    for (_, k), v in hosts.items():
        by_kind[k] += v
    with open(os.path.join(out, "host-reasons.csv"), "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["kind", "lines", "outside", "reason", "derpish_option"])
        for k, v in by_kind.most_common():
            r = reasons.get(k)
            if r and len(r["reason"].split()) >= 6:  # a reason that can't be said plainly is a Derpish gap
                w.writerow([k, round(v), r["outside"], r["reason"], r["derpish_option"]])
            else:
                w.writerow([k, round(v), "", "gap: no plain reason row (rows/host_reasons.csv)", ""])
    with open(os.path.join(out, "word-order.csv"), "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["order", "word", "lines_freed", "cumulative"])
        cum = 0
        for i, (wd, freed) in enumerate(word_order(NEEDS), 1):
            cum += freed
            w.writerow([i, wd, freed, cum])
    with open(os.path.join(out, "errors.csv"), "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["file", "error"])
        w.writerows(errors)


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--root", default=ROOT)
    ap.add_argument("--out", default=os.path.join(HERE, "out"))
    ap.add_argument("--no-cards", action="store_true", help="skip the code-layer exact shapes")
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--only", default="", help="walk only these path prefixes, | separated (folders end in /)")
    ap.add_argument("--show", help="print one file line by line with its bucket")
    a = ap.parse_args()
    if a.show:
        SHOW["file"] = a.show
    ONLY[:] = [o for o in a.only.split("|") if o]
    result, gaps, gap_files, hosts, unmapped, errors, book = walk(a.root, not a.no_cards)
    by_layer, groups = summarize(result, gaps, hosts)
    write_out(a.out, result, gaps, gap_files, hosts, unmapped, errors, by_layer)
    tot = Counter()
    for r in by_layer:
        for k in BUCKETS:
            tot[k] += r[k]
            tot["strict " + k] += r["strict " + k]
    denom = sum(tot[k] for k in BUCKETS if k != "prose")
    summary = {"files": len(result), "code_lines": denom, "test_lines": sum(r[k] for r in result if r["role"] == "test" for k in BUCKETS if k != "prose"),
               "buckets": {k: tot[k] for k in BUCKETS},
               "groups": {g: round(100 * sum(tot[k] for k in ks) / denom, 1) for g, ks in groups.items()},
               "strict_groups": {g: round(100 * sum(tot["strict " + k] for k in ks) / denom, 1) for g, ks in groups.items()},
               "errors": len(errors), "mapped_words_missing_from_derpish": book.unknown_words}
    if a.json:
        print(json.dumps(summary, indent=1))
        return
    print("files %d, product code lines %d (tests %d apart), parse errors %d" % (summary["files"], denom, summary["test_lines"], len(errors)))
    print("  %-32s %8s %8s" % ("", "adapters", "as-is"))
    for g, v in summary["groups"].items():
        print("  %-32s %7.1f%% %7.1f%%" % (g, v, summary["strict_groups"][g]))
    print("\n%-22s %7s " % ("layer", "lines") + " ".join("%8s" % g[:8] for g in groups))
    for r in by_layer:
        n = max(1, r["lines"])
        print("%-22s %7d " % (r["layer"], r["lines"]) + " ".join("%7.0f%%" % (100 * sum(r[k] for k in ks) / n) for ks in groups.values())
              + "   as-is: " + " ".join("%3.0f%%" % (100 * sum(r["strict " + k] for k in ks) / n) for ks in groups.values()))
    print("\ntop missing words:", ", ".join("%s %d" % (k, v) for k, v in gaps.most_common(12)))


if __name__ == "__main__":
    main()
