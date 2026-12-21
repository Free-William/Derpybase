"""Say a Python function in Derpish, or say exactly why it can't be said yet.

Will (2026-12-20 22:18Z): make a Derpish fork of our repo and see if we can break it. This is the translator the fork
is built with. It takes one plain function (no class, no decorator, no generator) and gives Derpish program and step
rows, the shape of modules/derpish/rows/programs.csv and steps.csv. When a piece has no Derpish word yet it stops and
names the piece: those refusals are rows too (refusals.csv), so every function that stays Python has a stated reason.

What it says, and how (the table is in rows/py_words.csv; the code below only walks the tree):
  names and assignments    single-assignment step names (x, x 2, x 3 ...)
  if / return / ifexp      'either' (only the branch chosen is worked out, as Python)
  and / or / not           'both', 'any of', 'not' (as tests; as values Python gives the operand: a break if used)
  + - * /, comparisons      plus, minus, times, divided by, is, at least, is before, is one of
  x["k"], x.get("k", d)    field, and either + is one of + keys of for the default
  len, sum, min/max of two  count, add up, smaller of, larger of
  comprehensions, any/all  keep + each with a small program for the loop body (it sees the caller's names)
"""
import ast
import csv
import os

HERE = os.path.dirname(os.path.abspath(__file__))


class NoWord(Exception):
    """This piece of Python has no Derpish word yet: the message is the reason, said plainly."""


def rows(name):
    with open(os.path.join(HERE, "rows", name), newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


CALLS = {(r["python"], int(r["arity"])): r["word"] for r in rows("py_words.csv") if r["kind"] == "call"}
BINOPS = {r["python"]: r["word"] for r in rows("py_words.csv") if r["kind"] == "binop"}
PREVIEW = rows("preview_words.csv")   # the 13 walk words + inline literal forms, for this fork only (preview.py)
P_CALLS = {(r["python"], int(r["arity"])): r["word"] for r in PREVIEW if r["python_kind"] == "call"}
P_METHODS = {(r["python"], int(r["arity"])): r["word"] for r in PREVIEW if r["python_kind"] == "method"}
P_BINOPS = {r["python"]: r["word"] for r in PREVIEW if r["python_kind"] == "binop"}


def program_name(fn):
    return fn + "()"


class Prog:
    """One Derpish program being written: its inputs, its steps, and the name each Python name has now."""

    def __init__(self, tr, name, takes, parent=None):
        self.tr, self.name, self.takes, self.parent = tr, name, list(takes), parent
        self.steps = []
        self.used = set(takes) | (parent.all_names() if parent else set())
        self.now = {t: t for t in takes}
        self.made = set()   # Python names this function made itself (safe to change: nobody else holds them)

    def all_names(self):
        return self.used | (self.parent.all_names() if self.parent else set())

    def fresh(self, base):
        base = (base or "v").replace("_", " ").strip() or "v"
        n, i = base, 2
        while n in self.used or n in self.tr.reserved:
            n, i = "%s %d" % (base, i), i + 1
        self.used.add(n)
        return n

    def emit(self, base, word, args):
        for a in args:
            if "|" in a:
                raise NoWord("a text with a | in it (the step row's separator)")
        name = self.fresh(base)
        self.steps.append({"name": name, "word": word, "args": "|".join(args)})
        return name

    def lookup(self, py):
        p = self
        while p:
            if py in p.now:
                return p.now[py]
            p = p.parent
        raise NoWord("the name %r is not an input or a step here (a global or a builtin)" % py)


class Translator:
    def __init__(self, scope, local_programs, words, preview=False, consts=None):
        self.scope, self.local, self.words, self.preview = scope, local_programs, words, preview
        self.consts = consts or {}
        self.reserved = set(words) | {program_name(f) for f in local_programs}
        self.programs = []
        self.k = 0

    # ---- statements: a block is said as the value the function gives
    def function(self, fn):
        a = fn.args
        if a.vararg or a.kwarg or a.kwonlyargs or a.posonlyargs:
            raise NoWord("*args, **kwargs or keyword-only inputs")
        if any(isinstance(n, (ast.Yield, ast.YieldFrom, ast.Await, ast.Global, ast.Nonlocal)) for n in ast.walk(fn)):
            raise NoWord("a generator, await, global or nonlocal")
        takes = [x.arg for x in a.args]
        if not takes:
            raise NoWord("no inputs (a program with nothing to take is a constant or a host call)")
        p = Prog(self, program_name(fn.name), takes)
        body = [s for s in fn.body if not (isinstance(s, ast.Expr) and isinstance(s.value, ast.Constant) and isinstance(s.value.value, str))]
        ans = self.block(p, body)
        if ans is None:
            raise NoWord("a path through the function gives nothing (falls off the end: None)")
        self.finish(p, ans, fn.name)
        return self.programs

    def finish(self, p, ans, about):
        if ans in p.takes or not p.steps or p.steps[-1]["name"] != ans:
            ans = p.emit("answer", "either", [self.true(p), ans, ans])
        self.programs.append({"program": p.name, "scope": self.scope, "takes": "|".join(p.takes), "gives": ans,
                              "steps": p.steps, "about": about})

    def block(self, p, stmts):
        """The value the block gives (a step name), or None if it ends without returning."""
        for i, s in enumerate(stmts):
            rest = stmts[i + 1:]
            if isinstance(s, ast.Return):
                if s.value is None:
                    raise NoWord("a bare return (None)")
                return self.expr(p, s.value)
            if isinstance(s, ast.Assign) and len(s.targets) == 1 and isinstance(s.targets[0], ast.Tuple) \
                    and all(isinstance(e, ast.Name) for e in s.targets[0].elts) and self.preview:
                v = self.expr(p, s.value, "parts")
                v = p.emit("parts", "exactly this many", [v, str(len(s.targets[0].elts))])  # a, b = x needs exactly 2
                for i, e in enumerate(s.targets[0].elts):
                    p.now[e.id] = p.emit(e.id, "item at", [v, str(i)])
                    p.made.discard(e.id)
                continue
            if isinstance(s, ast.Assign) and len(s.targets) == 1 and isinstance(s.targets[0], ast.Subscript) \
                    and isinstance(s.targets[0].value, ast.Name) and s.targets[0].value.id in p.made and self.preview:
                t = s.targets[0]
                d = p.lookup(t.value.id)
                if isinstance(t.slice, ast.Slice):
                    raise NoWord("assigning into a slice")
                k = self.expr(p, t.slice)
                p.now[t.value.id] = p.emit(t.value.id, "with item", [d, k, self.expr(p, s.value)])
                continue
            if isinstance(s, ast.Assign):
                if len(s.targets) != 1 or not isinstance(s.targets[0], ast.Name):
                    raise NoWord("assigning into a part of something, or to several names (rows don't change once made)")
                v = self.expr(p, s.value, s.targets[0].id)
                p.now[s.targets[0].id] = v
                if isinstance(s.value, (ast.List, ast.Dict, ast.ListComp, ast.Tuple)):
                    p.made.add(s.targets[0].id)
                else:
                    p.made.discard(s.targets[0].id)
                continue
            if isinstance(s, ast.Expr) and isinstance(s.value, ast.Call) and isinstance(s.value.func, ast.Attribute) \
                    and s.value.func.attr == "append" and isinstance(s.value.func.value, ast.Name) and len(s.value.args) == 1 \
                    and not s.value.keywords and self.preview:
                nm = s.value.func.value.id
                if nm not in p.made:
                    raise NoWord("adding to a list someone else holds (it changes for them too)")
                p.now[nm] = p.emit(nm, "added to", [p.lookup(nm), self.expr(p, s.value.args[0])])
                continue
            if isinstance(s, ast.For) and self.preview:
                self.for_(p, s)
                continue
            if isinstance(s, ast.AugAssign) and isinstance(s.target, ast.Name):
                v = self.expr(p, ast.BinOp(left=ast.Name(id=s.target.id, ctx=ast.Load()), op=s.op, right=s.value), s.target.id)
                p.now[s.target.id] = v
                continue
            if isinstance(s, ast.If):
                return self.if_(p, s, rest)
            if isinstance(s, ast.Pass):
                continue
            if isinstance(s, ast.Raise):
                raise NoWord("raise (a refusal said as an error; Derpish holds instead)")
            if isinstance(s, (ast.For, ast.While)):
                raise NoWord("a loop that changes names as it goes (fold)")
            if isinstance(s, ast.Expr):
                raise NoWord("a call made for what it does, not what it gives (a host action)")
            raise NoWord("the statement %s" % type(s).__name__)
        return None

    def changed(self, stmts):
        """Python names a block sets (assignments, appends, item puts), in first-seen order."""
        out = []
        for st in stmts:
            for n in ast.walk(st):
                tgts = []
                if isinstance(n, ast.Assign):
                    tgts = n.targets
                elif isinstance(n, ast.AugAssign):
                    tgts = [n.target]
                elif isinstance(n, ast.For):
                    tgts = [n.target]
                elif isinstance(n, ast.Call) and isinstance(n.func, ast.Attribute) and n.func.attr == "append" and isinstance(n.func.value, ast.Name):
                    tgts = [n.func.value]
                for t in tgts:
                    for x in ast.walk(t):
                        if isinstance(x, ast.Name) and x.id not in out:
                            out.append(x.id)
        return out

    def for_(self, p, s):
        """A loop that carries names along: said as 'fold' over the list, the names travelling in one row."""
        if s.orelse or any(isinstance(n, (ast.Break, ast.Continue, ast.Return, ast.Yield)) for n in ast.walk(ast.Module(body=s.body, type_ignores=[]))):
            raise NoWord("a loop that stops early or gives from inside (stop when)")
        tnames = [x.id for x in ast.walk(s.target) if isinstance(x, ast.Name)]
        if not isinstance(s.target, (ast.Name, ast.Tuple)) or (isinstance(s.target, ast.Tuple) and not all(isinstance(e, ast.Name) for e in s.target.elts)):
            raise NoWord("a loop over nested pairs")
        state = []
        for nm in self.changed(s.body):
            if nm in tnames:
                continue
            try:
                p.lookup(nm)
                state.append(nm)
            except NoWord:
                pass
        if not state:
            raise NoWord("a loop for what it does, not what it gives")
        xs = self.expr(p, s.iter, "list")
        keys = {nm: "s%d" % i for i, nm in enumerate(state, 1)}
        start = None
        for nm in state:
            v = p.lookup(nm)
            start = p.emit("start", "new row", ['"%s"' % keys[nm], v]) if start is None else p.emit("start", "with", [start, '"%s"' % keys[nm], v])
        self.k += 1
        sp = Prog(self, "%s part %d" % (p.name, self.k), ["step"], parent=p)
        sp.made = set(p.made)
        acc = sp.emit("so far", "field", ["step", '"acc"'])
        for nm in state:
            sp.now[nm] = sp.emit(nm, "field", [acc, '"%s"' % keys[nm]])
        it = sp.emit("item", "field", ["step", '"it"'])
        if isinstance(s.target, ast.Name):
            sp.now[s.target.id] = it
        else:
            it = sp.emit("parts", "exactly this many", [it, str(len(s.target.elts))])
            for i, e in enumerate(s.target.elts):
                sp.now[e.id] = sp.emit(e.id, "item at", [it, str(i)])
        if self.block(sp, s.body) is not None:
            raise NoWord("a loop that gives from inside (stop when)")
        out = None
        for nm in state:
            out = sp.emit("next", "new row", ['"%s"' % keys[nm], sp.now[nm]]) if out is None else sp.emit("next", "with", [out, '"%s"' % keys[nm], sp.now[nm]])
        self.finish(sp, out, "loop body")
        done = p.emit("done", "fold", [xs, start, sp.name])
        for nm in state:
            p.now[nm] = p.emit(nm, "field", [done, '"%s"' % keys[nm]])

    def if_(self, p, s, rest):
        test = self.expr(p, s.test, "test")
        before = dict(p.now)
        a = self.block(p, s.body)
        now_a = dict(p.now)
        p.now = dict(before)
        b = self.block(p, s.orelse) if s.orelse else None
        now_b = dict(p.now)
        if a is not None and b is not None:
            return p.emit("answer", "either", [test, a, b])
        if a is None and b is None:
            # no return in either branch: each name either branch set becomes 'either test, then, else'
            p.now = dict(before)
            for name in sorted(set(now_a) | set(now_b)):
                va, vb = now_a.get(name), now_b.get(name)
                if va == vb:
                    if va is not None:
                        p.now[name] = va
                    continue
                if va is None or vb is None:
                    raise NoWord("a name set in only one branch of an if, with no value before it")
                p.now[name] = p.emit(name, "either", [test, va, vb])
            return self.block(p, rest)
        # one branch returns, the other falls through to the rest of the block
        p.now = now_b if a is not None else now_a
        r = self.block(p, rest)
        if r is None:
            raise NoWord("a path through the function gives nothing (falls off the end: None)")
        return p.emit("answer", "either", [test, a, r] if a is not None else [test, r, b])

    def pw(self, word, piece):
        """A preview word, only when the fork is built with them; otherwise the refusal names the missing piece."""
        if not self.preview:
            raise NoWord(piece)
        return word

    # ---- expressions: each gives a step name or a literal argument
    def true(self, p):
        return p.emit("yes", "is", ["1", "1"])

    def lit(self, p, v):
        if isinstance(v, bool):
            return p.emit("yes" if v else "no", "is", ["1", "1" if v else "2"])
        if isinstance(v, int):
            return str(v)
        if isinstance(v, str):
            if '"' in v:
                raise NoWord("a text with a quote mark in it")
            return '"%s"' % v
        if v is None:
            return p.emit("nothing", self.pw("nothing", "None (Derpish has no 'nothing' value: missing is a hold)"), [])
        if isinstance(v, float):
            return p.emit("number", self.pw("as number", "the literal %r (Derpish numbers are whole numbers)" % v), ['"%r"' % v])
        raise NoWord("the literal %r (Derpish numbers are whole numbers; fractions come from divided by)" % (v,))

    def named(self, p, a, base):
        """An argument that must be a step name (core words take names or literals; either takes either)."""
        return a

    def expr(self, p, n, base="v"):
        if isinstance(n, ast.Constant):
            return self.lit(p, n.value)
        if isinstance(n, ast.Name):
            if n.id in ("True", "False"):
                return self.lit(p, n.id == "True")
            try:
                return p.lookup(n.id)
            except NoWord:
                if n.id in self.consts:   # a module constant: its value is said where it is used (a constant row)
                    return self.expr(p, self.consts[n.id], n.id)
                raise
        if isinstance(n, ast.BinOp):
            k = type(n.op).__name__
            if k == "Mod" and isinstance(n.left, ast.Constant) and isinstance(n.left.value, str):
                # one Python sign, two meanings: with a text on the left, % fills in blanks (round 1 break, 12-20)
                return p.emit(base, self.pw("filled in", "the operator Mod (filling in a text)"), [self.expr(p, n.left), self.expr(p, n.right)])
            w = BINOPS.get(k) or (P_BINOPS.get(k) and self.pw(P_BINOPS[k], "the operator %s" % k))
            if not w:
                raise NoWord("the operator %s" % k)
            return p.emit(base, w, [self.expr(p, n.left), self.expr(p, n.right)])
        if isinstance(n, ast.UnaryOp):
            if isinstance(n.op, ast.Not):
                return p.emit(base, "not", [self.expr(p, n.operand)])
            if isinstance(n.op, ast.USub):
                if isinstance(n.operand, ast.Constant) and type(n.operand.value) is int:
                    return str(-n.operand.value)
                return p.emit(base, "minus", ["0", self.expr(p, n.operand)])
            raise NoWord("the operator %s" % type(n.op).__name__)
        if isinstance(n, ast.BoolOp):
            # Python's and/or give one of their values and stop early; 'either' does both (only the branch chosen is
            # worked out). 'both' / 'any of' would give yes or no and work out both sides (round 1 break, 12-20).
            acc = self.expr(p, n.values[0])
            for v in n.values[1:]:
                nxt = self.expr(p, v)
                acc = p.emit(base, "either", [acc, nxt, acc] if isinstance(n.op, ast.And) else [acc, acc, nxt])
            return acc
        if isinstance(n, ast.Compare):
            if len(n.ops) == 1 and type(n.ops[0]).__name__ in ("Is", "IsNot") and isinstance(n.comparators[0], ast.Constant) and n.comparators[0].value is None:
                return self.compare_none(p, n.ops[0], n.left, base)
            parts, left = [], self.expr(p, n.left)
            for op, right_n in zip(n.ops, n.comparators):
                right = self.expr(p, right_n)
                parts.append(self.compare(p, op, left, right, base))
                left = right
            acc = parts[0]
            for x in parts[1:]:
                acc = p.emit(base, "either", [acc, x, acc])  # a < b < c stops at the first no, as Python does
            return acc
        if isinstance(n, ast.IfExp):
            t = self.expr(p, n.test, "test")
            return p.emit(base, "either", [t, self.expr(p, n.body), self.expr(p, n.orelse)])
        if isinstance(n, ast.Subscript):
            if isinstance(n.slice, ast.Constant) and isinstance(n.slice.value, str):
                return p.emit(base, "field", [self.expr(p, n.value), self.lit(p, n.slice.value)])
            if isinstance(n.slice, ast.Slice):
                if n.slice.step is not None:
                    raise NoWord("a slice with a step (part of)")
                w = self.pw("part of", "taking a part by position or slice (part of)")
                lo = self.expr(p, n.slice.lower) if n.slice.lower else self.lit(p, None)
                hi = self.expr(p, n.slice.upper) if n.slice.upper else self.lit(p, None)
                return p.emit(base, w, [self.expr(p, n.value), lo, hi])
            w = self.pw("item at", "taking a part by position or slice (part of)")
            return p.emit(base, w, [self.expr(p, n.value), self.expr(p, n.slice)])
        if isinstance(n, ast.Call):
            return self.call(p, n, base)
        if isinstance(n, (ast.ListComp, ast.GeneratorExp)):
            return self.comp(p, n, base)
        if isinstance(n, ast.JoinedStr):
            return self.fstring(p, n, base)
        if isinstance(n, ast.Attribute):
            raise NoWord("reading an attribute of an object (objects are not rows)")
        if isinstance(n, (ast.List, ast.Tuple)) and self.preview and len(n.elts) <= 12 and not any(isinstance(e, ast.Starred) for e in n.elts):
            # a tuple keeps its kind: Python's (1, 2) and [1, 2] are not equal (round 2 break, 12-20)
            return p.emit(base, "fixed list of" if isinstance(n, ast.Tuple) else "list of", [self.expr(p, e) for e in n.elts])
        if isinstance(n, ast.Dict) and not n.keys and self.preview:
            return p.emit(base, "empty row", [])
        if isinstance(n, ast.Dict) and n.keys and all(isinstance(k, ast.Constant) and isinstance(k.value, str) for k in n.keys):
            row = None
            for k, v in zip(n.keys, n.values):
                kv, vv = self.lit(p, k.value), self.expr(p, v)
                row = p.emit(base, "new row", [kv, vv]) if row is None else p.emit(base, "with", [row, kv, vv])
            return row
        if isinstance(n, (ast.List, ast.Tuple, ast.Dict, ast.Set)):
            raise NoWord("a list, tuple, dict or set written out (no literal for it in a step)")
        if isinstance(n, ast.Lambda):
            raise NoWord("a lambda handed on as a value")
        raise NoWord("the expression %s" % type(n).__name__)

    def compare(self, p, op, a, b, base):
        k = type(op).__name__
        if k == "Eq":
            return p.emit(base, "is", [a, b])
        if k == "NotEq":
            return p.emit(base, "not", [p.emit(base, "is", [a, b])])
        if k == "GtE":
            return p.emit(base, "at least", [a, b])
        if k == "LtE":
            return p.emit(base, "at least", [b, a])
        # < and > are "is before", not "not at least": with NaN both questions are no in Python (blind round, 12-20)
        if k == "Lt":
            return p.emit(base, "is before", [a, b])
        if k == "Gt":
            return p.emit(base, "is before", [b, a])
        if k == "In":
            return p.emit(base, "is one of", [a, b])
        if k == "NotIn":
            return p.emit(base, "not", [p.emit(base, "is one of", [a, b])])
        raise NoWord("the comparison %s (is missing)" % k)

    def compare_none(self, p, op, n, base):
        k = type(op).__name__
        w = self.pw("is missing", "the comparison %s (is missing)" % k)
        got = p.emit(base, w, [self.expr(p, n)])
        return got if k == "Is" else p.emit(base, "not", [got])

    def fstring(self, p, n, base):
        if not self.preview:
            raise NoWord("an f-string (says)")
        pat, row, i = "", None, 0
        for part in n.values:
            if isinstance(part, ast.Constant):
                pat += str(part.value).replace("{", "{{").replace("}", "}}")
                continue
            i += 1
            key = "b%d" % i
            conv = {-1: "", 115: "!s", 114: "!r", 97: "!a"}[part.conversion]
            spec = ""
            if part.format_spec is not None:
                if not all(isinstance(x, ast.Constant) for x in part.format_spec.values):
                    raise NoWord("an f-string with a worked-out format")
                spec = ":" + "".join(str(x.value) for x in part.format_spec.values)
            pat += "{%s%s%s}" % (key, conv, spec)
            v = self.expr(p, part.value)
            row = p.emit(base, "new row", ['"%s"' % key, v]) if row is None else p.emit(base, "with", [row, '"%s"' % key, v])
        if row is None:
            return self.lit(p, pat.replace("{{", "{").replace("}}", "}"))
        return p.emit(base, "says", [self.lit(p, pat), row])

    def call(self, p, n, base):
        f = n.func
        if n.keywords and isinstance(f, ast.Name) and f.id in self.local and not any(k.arg is None for k in n.keywords):
            n = self.by_position(n, self.local[f.id])
        if isinstance(f, ast.Name) and f.id == "sorted" and len(n.args) == 1 and len(n.keywords) == 1 and n.keywords[0].arg == "key" \
                and isinstance(n.keywords[0].value, ast.Lambda) and len(n.keywords[0].value.args.args) == 1:
            lam = n.keywords[0].value
            xs = self.expr(p, n.args[0])
            return p.emit(base, self.pw("in order by", "sorted with a key"), [xs, self.sub(p, lam.args.args[0].arg, lam.body, base)])
        if n.keywords:
            raise NoWord("a call with named inputs")
        if isinstance(f, ast.Attribute) and f.attr == "get" and len(n.args) == 2 and isinstance(n.args[0], ast.Constant) \
                and isinstance(n.args[0].value, str) and not self.preview:
            row = self.expr(p, f.value)
            key = self.lit(p, n.args[0].value)
            has = p.emit(base, "is one of", [key, p.emit(base, "keys of", [row])])
            got = p.emit(base, "field", [row, key])
            return p.emit(base, "either", [has, got, self.expr(p, n.args[1])])
        if isinstance(f, ast.Name) and f.id in self.local:
            if len(n.args) < len(self.local[f.id].args.args):
                n = self.by_position(n, self.local[f.id])
            return p.emit(base, program_name(f.id), [self.expr(p, x) for x in n.args])
        if isinstance(f, ast.Name) and f.id in ("any", "all", "sum", "len") and len(n.args) == 1 and isinstance(n.args[0], (ast.GeneratorExp, ast.ListComp)):
            g = n.args[0]
            if f.id in ("any", "all") and len(g.generators) == 1 and not g.generators[0].ifs:
                xs, var = self.source(p, g.generators[0])
                test = self.sub(p, var, g.elt, "test")
                if self.preview:  # stops at the first answer, as Python does (core any where checks every item)
                    return p.emit(base, self.pw("any one where" if f.id == "any" else "every one where", "any/all"), [xs, test])
                return p.emit(base, "any where" if f.id == "any" else "every where", [xs, test])
        if any(isinstance(x, ast.Starred) for x in n.args):
            raise NoWord("a call with *spread inputs")
        if isinstance(f, ast.Name) and (f.id, len(n.args)) in CALLS:
            return p.emit(base, CALLS[(f.id, len(n.args))], [self.expr(p, x) for x in n.args])
        if isinstance(f, ast.Name) and f.id in ("min", "max") and len(n.args) == 1:
            w = self.pw("smallest of" if f.id == "min" else "largest of", "%s of one list" % f.id)
            return p.emit(base, w, [self.expr(p, n.args[0])])
        if isinstance(f, ast.Name) and f.id == "isinstance" and len(n.args) == 2:
            w = self.pw("is of kind", "a call to isinstance, which is not said in Derpish here")
            ks = n.args[1].elts if isinstance(n.args[1], ast.Tuple) else [n.args[1]]
            if not all(isinstance(k, ast.Name) for k in ks) or len(ks) > 12:
                raise NoWord("isinstance with a worked-out kind")
            kinds = p.emit(base, "list of", [self.lit(p, k.id) for k in ks])
            return p.emit(base, w, [self.expr(p, n.args[0]), kinds])
        if isinstance(f, ast.Name) and (f.id, len(n.args)) in P_CALLS:
            w = self.pw(P_CALLS[(f.id, len(n.args))], "a call to %s, which is not said in Derpish here" % f.id)
            return p.emit(base, w, [self.expr(p, x) for x in n.args])
        if isinstance(f, ast.Attribute):
            if f.attr == "join" and len(n.args) == 1:
                w = self.pw("joined by", "the method .join (a text or list word)")
                return p.emit(base, w, [self.expr(p, f.value), self.expr(p, n.args[0])])
            if f.attr == "get" and len(n.args) == 2:
                w = self.pw("field or", "the method .get (a text or list word)")
                return p.emit(base, w, [self.expr(p, f.value), self.expr(p, n.args[0]), self.expr(p, n.args[1])])
            if isinstance(f.value, ast.Name) and ("%s.%s" % (f.value.id, f.attr), len(n.args)) in P_CALLS and self.preview:
                return p.emit(base, P_CALLS[("%s.%s" % (f.value.id, f.attr), len(n.args))], [self.expr(p, x) for x in n.args])
            if f.attr == "get" and len(n.args) == 1:
                w = self.pw("field or nothing", "the method .get (a text or list word)")
                return p.emit(base, w, [self.expr(p, f.value), self.expr(p, n.args[0])])
            if (f.attr, len(n.args)) in P_METHODS and self.preview:
                return p.emit(base, P_METHODS[(f.attr, len(n.args))], [self.expr(p, f.value)] + [self.expr(p, x) for x in n.args])
            raise NoWord("the method .%s (a text or list word)" % f.attr)
        if isinstance(f, ast.Name):
            raise NoWord("a call to %s, which is not said in Derpish here" % f.id)
        raise NoWord("a call through an expression")

    def by_position(self, n, fn):
        names = [a.arg for a in fn.args.args]
        args = list(n.args)
        given = {k.arg: k.value for k in n.keywords}
        if any(k not in names for k in given):
            raise NoWord("a named input the function does not take")
        defaults = dict(zip(names[len(names) - len(fn.args.defaults):], fn.args.defaults))
        for nm in names[len(args):]:
            if nm in given:
                args.append(given[nm])
            elif nm in defaults:
                args.append(defaults[nm])
            else:
                raise NoWord("a call that leaves out an input")
        return ast.Call(func=n.func, args=args, keywords=[])

    def source(self, p, gen):
        if gen.is_async or not isinstance(gen.target, ast.Name):
            raise NoWord("a loop over pairs or an async loop (pair up)")
        return self.expr(p, gen.iter), gen.target.id

    def sub(self, p, var, body, base):
        """A small program for a loop body: takes the loop name, sees the caller's names."""
        self.k += 1
        sp = Prog(self, "%s part %d" % (p.name, self.k), [var.replace("_", " ")], parent=p)
        sp.now[var] = var.replace("_", " ")
        ans = self.expr(sp, body, base)
        self.finish(sp, ans, "loop body")
        return sp.name

    def comp(self, p, n, base):
        if len(n.generators) != 1:
            raise NoWord("a comprehension over two loops (every pair)")
        xs, var = self.source(p, n.generators[0])
        for c in n.generators[0].ifs:
            xs = p.emit(base, "keep", [xs, self.sub(p, var, c, "test")])
        if isinstance(n.elt, ast.Name) and n.elt.id == var:
            return xs
        return p.emit(base, "each", [xs, self.sub(p, var, n.elt, base)])


def translate(fn, scope, local_programs, words, preview=False, consts=None):
    """[program rows with their steps] for one function, or raises NoWord with the reason. local_programs maps the
    same file's said function names to their definitions (for named inputs); preview allows preview_words.csv."""
    return Translator(scope, local_programs, words, preview, consts).function(fn)
