# SPDX-License-Identifier: Apache-2.0
# DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
"""The shared front end for the metal rungs (Will, 2026-12-18: take Derpish down to the CPU and below).

It reads a program's step rows and each word's row in rows/lowering.csv, and turns them into one small tree per
step: the yes plane, the known plane and the values, written in the primitives of rows/primitives.csv. The
backends (to_c.py for today's CPUs, to_6502.py for a Commodore 64) only walk these trees, so the rows stay the
single source: change a lowering row and every rung below it changes with it."""
import ast
import csv
import datetime as dt
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(os.path.dirname(HERE)))
import derpish as dl  # noqa: E402


class Words:
    """Text values become small whole numbers (a dictionary, as column stores do), so every lane is a number."""

    BLANK = 1   # the empty text; every other blank text (spaces only) counts down from here, every other text up

    def __init__(self):
        self.code, self.text = {"": self.BLANK}, {self.BLANK: ""}
        self.low, self.high = self.BLANK, self.BLANK

    def __call__(self, s):
        """Each text keeps its own code, so ' ' is not '' (break-it D01/D02); blank texts get codes of 1 or less
        and the rest 2 or more, so *is empty* is still one compare (code <= 1)."""
        if s not in self.code:
            if s.strip():
                self.high += 1
                c = self.high
            else:
                self.low -= 1
                c = self.low
            self.code[s], self.text[c] = c, s
        return self.code[s]


EPOCH = dt.date(1970, 1, 1)   # a day is a whole number of days since this one, so days fit any lane


def day_number(d):
    return (d - EPOCH).days


def read_back(unit, v):
    """A lane value back in the interpreter's own form, by the unit its lowering row gives."""
    if unit == "day":
        return EPOCH + dt.timedelta(days=v)
    if unit == "week":
        return (EPOCH + dt.timedelta(days=v)).isoformat()
    if unit == "month":
        return "%04d-%02d" % (v // 12, v % 12 + 1)
    if unit == "quarter":
        return "%04d-Q%d" % (v // 4, v % 4 + 1)
    if unit == "year":
        return "%04d" % v
    return v


def lowering_rows(T):
    return {r["word"]: r for r in csv.DictReader(open(os.path.join(T.rows, "lowering.csv"), encoding="utf-8"))}


class _Fold(ast.NodeTransformer):
    def visit_UnaryOp(self, node):   # -719162 is one constant, so the back ends never see a minus sign
        node = self.generic_visit(node)
        if isinstance(node.op, ast.USub) and isinstance(node.operand, ast.Constant):
            return ast.Constant(-node.operand.value)
        return node


def parse(formula):
    return _Fold().visit(ast.parse(formula.replace(";", ","), mode="eval").body) if formula else None


class Program:
    """One program, lowered: .steps is a list of dicts with name, word, kind ('bits' or 'col') and leaves, and
    .inputs lists the columns read. Leaves: ('const', n), ('list', [n...]), ('input', col), ('lane', step),
    ('valid', col), ('known', step), ('yes', step), ('all',)."""

    def __init__(self, T, program, scope, arg):
        self.T, self.scope, self.arg = T, scope, arg
        self.words = Words()
        p = T.program(program, scope)
        if p is None:
            raise KeyError((program, scope))
        key = (p["program"], p["scope"])
        self.answer = p["gives"]
        low = lowering_rows(T)
        self.steps, self.inputs, kinds = [], [], {}
        self.text_steps, self.checks = set(), []
        self.units, self.gives, self.field_col = {}, {}, {}
        self.step_args = {}   # each step's own arguments, so 'either' can say what its two branches hold   # unit of each input column (from the data) and each step's 'gives' row
        for st in T.steps[key]:
            row = low.get(st["word"])
            if row is None:
                raise NotImplementedError("no lowering row for %r yet" % st["word"])
            args = st["args"].split("|") if st["args"] else []
            leaves = {}
            self._text = False
            if st["word"] == "field":
                ref = args[1]
                if dl.arg_kind(ref) == "text":
                    col = ref[1:-1]
                elif dl.arg_kind(ref) == "ctx":
                    setting = T.ctx(ref[1:], scope)
                    if setting is None or setting["kind"] != "text":
                        raise NotImplementedError("field %r needs a text setting in %r" % (ref, scope))
                    col = dl.ctx_value(setting)
                else:
                    raise NotImplementedError("field %r needs a fixed column name" % ref)
                if col not in self.inputs:
                    self.inputs.append(col)
                self.gives[st["name"]] = ("input", col)
                self.field_col[st["name"]] = col
                self.steps.append({"name": st["name"], "word": "field", "kind": "col", "col": col,
                                   "yes": None, "known": ("valid", col), "value": ("input", col)})
                kinds[st["name"]] = "col"
                continue
            for i, a in enumerate(args, 1):
                x, k, y = self.leaf(a, kinds)
                leaves.update({"x%d" % i: x, "k%d" % i: k, "y%d" % i: y, "m%d" % i: self.missing(a)})
            self.step_args[st["name"]] = (st["word"], args)
            if st["word"] in ("is", "is one of"):
                self.same_kind(st["word"], args, leaves, kinds)
                self.checks.append((st["word"], args, leaves, dict(kinds)))
            if st["word"] == "either" and kinds.get(args[0]) != "bits":
                raise NotImplementedError("'either' picks with a yes/no; %r isn't one on the chips" % args[0])
            if self.ORDERS & set(row["lanes"].split("|")):
                self.in_order(st["word"], args, kinds)
                self.checks.append((st["word"], args, leaves, dict(kinds)))
            if st["word"] == "is empty" and self.static_unit(args[0], kinds) not in (None, "text"):
                raise NotImplementedError("'is empty' of a %s isn't lowered (it is never a text)" % self.static_unit(args[0], kinds))
            # the same choice bits.py makes: either picks values when its branches are values
            bits = bool(row["yes"]) and not (row["value"] and leaves.get("x2") is not None)
            kind = "bits" if bits else "col"
            kinds[st["name"]] = kind
            if self._text and kind == "col":
                self.text_steps.add(st["name"])
            g = row.get("gives") or "x1"
            self.gives[st["name"]] = leaves.get(g) if g[0] == "x" else g
            self.steps.append({"name": st["name"], "word": st["word"], "kind": kind, "leaves": leaves,
                               "yes": parse(row["yes"]) if bits else None, "known": parse(row["known"]),
                               "value": None if bits else parse(row["value"])})
        self.kinds = kinds
        self.one_kind_answer()

    def one_kind_answer(self):
        """A value answer (or group key) must be one kind: a lane that may hold a text code or a month number
        reads back as whichever the decoder guesses (C53 choice/group: text codes came back as months, and two
        equal Januaries landed in two groups)."""
        if self.kinds.get(self.answer) == "col" and self.static_unit(self.answer, self.kinds) == "mixed":
            raise NotImplementedError("the answer may be a text or a number, so it can't be read back")

    def static_unit(self, a, kinds):
        """What an argument holds, when the program alone says so (inputs are only known from the data)."""
        k = dl.arg_kind(a)
        if k == "number":
            return "number"
        if k == "text":
            return "text"
        if k == "ctx":
            v = dl.ctx_value(self.T.ctx(a[1:], self.scope))
            if isinstance(v, list):
                return "number" if all(isinstance(e, int) for e in v) else "text"
            return "day" if isinstance(v, dt.date) else "number" if isinstance(v, int) else "text"
        if a == self.arg or a in self.field_col:
            return self.units.get(self.field_col.get(a, a))
        word, sargs = self.step_args.get(a, (None, []))
        if word == "either" and kinds.get(a) == "col":
            # A lane picked from two branches holds whatever either branch holds. Text codes and numbers share
            # the lane, so a text branch and a number branch can't be told apart there (C53: "A" and 2 were the
            # same lane value). Known only once both branches are.
            b = [self.static_unit(x, kinds) for x in sargs[1:3]]
            if "mixed" in b or (None not in b and b[0] != b[1]):
                return "mixed"
            known = [x for x in b if x is not None]
            return known[0] if known else None   # an input with no value yet holds nothing to mix up
        if kinds.get(a) == "bits":
            return "bits"
        if a in self.text_steps:
            return "text"
        u = self.unit(a)
        return None if u == "number" and self.gives.get(a) and self.gives[a][0] in ("input", "lane") else u

    CAL = {"month": lambda t: int(t[:4]) * 12 + int(t[5:7]) - 1, "quarter": lambda t: int(t[:4]) * 4 + int(t[6]) - 1,
           "year": lambda t: int(t), "week": lambda t: day_number(dt.date.fromisoformat(t)),
           "day": lambda t: day_number(dt.date.fromisoformat(t))}

    def same_kind(self, word, args, leaves, kinds, convert=True):
        """'is' must compare like with like (break-it D04/D05/D10): a month is compared as a month, so a written
        "2024-01" becomes that month's number; a month is never compared with a year, a number or a text code; and
        yes/no answers aren't compared here yet. What can't be lowered faithfully is refused, never guessed.
        convert=False is the check made once the data is known: code may already be written from these leaves, so
        nothing changes then; a written calendar text met by an input that turns out to hold days is refused
        (C53 reuse: a leaf changed by one batch was read with the next batch's codes)."""
        u = [self.static_unit(a, kinds) for a in args[:2]]
        if "mixed" in u:
            raise NotImplementedError("'%s' on a value that may be a text or a number isn't lowered" % word)
        if "bits" in u:
            raise NotImplementedError("'%s' on two yes/no answers isn't lowered yet" % word)
        if None in u or u[0] == u[1]:
            return
        for i, j in ((0, 1), (1, 0)):
            if u[i] in self.CAL and u[j] == "text" and dl.arg_kind(args[j]) == "text":
                t = args[j][1:-1]
                try:
                    v = self.CAL[u[i]](t)
                except (ValueError, IndexError):
                    break
                # Only a text written exactly as the interpreter writes that unit can match it (C53: "2024-13" and
                # "2025-01-31" packed into January 2025 though the interpreter says no). Anything else is refused.
                back = read_back(u[i], v)
                if (back.isoformat() if isinstance(back, dt.date) else back) != t:
                    break
                if leaves["x%d" % (j + 1)] == ("const", v):
                    return
                if not convert:
                    raise NotImplementedError("a written %s met an input whose kind is only known from the data" % u[i])
                leaves["x%d" % (j + 1)] = ("const", v)
                return
        raise NotImplementedError("'%s' between a %s and a %s isn't lowered yet" % (word, u[0], u[1]))

    ORDERS = {"cmp_ge", "cmp_gt", "cmp_le", "cmp_lt", "min", "max"}

    def in_order(self, word, args, kinds):
        """Order words compare lane values, and text codes count up in the order texts were first seen, not in
        the interpreter's order (C53: reversing a batch flipped 'at least' on text). So order on texts, or on a
        value that may be either, is refused; numbers, days and calendar numbers keep their order."""
        for a in args[:2]:
            u = self.static_unit(a, kinds)
            if u in ("text", "mixed"):
                raise NotImplementedError("'%s' on a %s isn't lowered (text codes aren't in text order)" % (word, u))

    EITHER_MISSING = "(y1 & m2) | (~y1 & k1 & m3)"

    def missing(self, a):
        """A plain missing value (an input with no value) is not the same as a held answer: 'is' counts missing as
        a value, but lets a hold travel. Raw inputs can be plainly missing, and so can 'either' when the branch it
        picks is (break-it D11)."""
        if a == self.arg:
            return ("missing", a)
        col = self.field_col.get(a)
        if col:
            return ("missing", col)
        st = next((s for s in self.steps if s["name"] == a), None)
        if st and st["word"] == "either" and (st["leaves"].get("m2") or st["leaves"].get("m3")):
            L = st["leaves"]
            return ("tree", parse(self.EITHER_MISSING), {n: L.get(n) for n in ("y1", "k1", "m2", "m3")})
        return None

    def leaf(self, a, kinds):
        k = dl.arg_kind(a)
        if k == "number":
            return ("const", self.fits(int(a))), ("all",), None
        if k == "text":
            self._text = True
            return ("const", self.words(a[1:-1])), ("all",), None
        if k == "ctx":
            v = dl.ctx_value(self.T.ctx(a[1:], self.scope))
            if isinstance(v, list):   # a list of numbers stays numbers (break-it D03)
                return ("list", [self.fits(s) if isinstance(s, int) else self.words(s) for s in v]), ("all",), None
            if isinstance(v, bool):
                return None, ("all",), ("const", 1 if v else 0)
            if isinstance(v, dt.date):
                return ("const", day_number(v)), ("all",), None
            if not isinstance(v, int):
                self._text = True
            return ("const", self.fits(v) if isinstance(v, int) else self.words(v)), ("all",), None
        if a == self.arg:   # the argument itself used as a value (a place, not a row of fields)
            if a not in self.inputs:
                self.inputs.append(a)
            return ("input", a), ("valid", a), None
        if kinds[a] == "bits":
            return None, ("known", a), ("yes", a)
        self._text = self._text or a in self.text_steps
        return ("lane", a), ("known", a), None

    @staticmethod
    def fits(n, lo=-2**31, hi=2**31 - 1):
        """A number written in the program must fit the lane, or the program isn't lowered (break-it D08: C wrapped
        it, Rust refused to build, DuckDB overflowed)."""
        if not lo <= n <= hi:
            raise NotImplementedError("the number %d doesn't fit a 32-bit lane" % n)
        return n

    def frame(self, rows):
        """The inputs as a table for SQL back ends: cN holds the lane value (NULL when not valid) and mN says the
        raw value was plainly missing, so a number too big for the lane is held, never missing (break-it D07)."""
        import pandas as pd
        enc = self.encode(rows)
        cols = {}
        for j, col in enumerate(self.inputs):
            vals, ok = enc[col]
            cols["c%d" % j] = pd.array([v if o else None for v, o in zip(vals, ok)], dtype="Int32")
            cols["m%d" % j] = pd.array([not o and v == 0 for v, o in zip(vals, ok)], dtype="boolean")
        return pd.DataFrame(cols, index=range(len(rows)))

    def encode(self, rows, lo=-2**31, hi=2**31 - 1):
        """{col: (values, valid)} for a list of row dicts: texts as codes, missing as 0 with a valid bit of 0.
        A number the lane can't hold (lo..hi, an i32 by default) is held too, never cut down to fit (fork
        tongue-bottom-up: narrowing must say so); it is stored as 1 with a valid bit of 0, so the missing plane
        (valid 0 and value 0) never mistakes it for a missing value (break-it D07)."""
        out = {}
        self.units = {}   # what each input holds is this batch's, not the last one's (C53 reuse)
        for c in self.inputs:
            vals, ok = [], []
            is_field = c in self.field_col.values()
            for r in rows:
                if is_field and isinstance(r, dict) and c not in r:
                    # _field raises for an absent key. Use the held lane, distinct from explicit None.
                    vals.append(1)
                    ok.append(False)
                    continue
                v = r.get(c) if isinstance(r, dict) else r
                if v is None:
                    if self.field_col.get(self.answer) == c:
                        # A direct field returns None verbatim. Output validity alone only says "held".
                        raise NotImplementedError("cannot return a bare None from field %r" % c)
                elif isinstance(v, float) or not isinstance(v, (int, str, dt.date)):
                    # the lanes hold whole numbers; a float is refused, never crashed on or cut (C53 order)
                    raise NotImplementedError("input %r holds a %s, which no lane holds yet" % (c, type(v).__name__))
                else:
                    kind = "day" if isinstance(v, dt.date) else "text" if isinstance(v, str) else "number"
                    if self.units.get(c, kind) != kind:   # one column, one kind (contracts.csv), or codes collide
                        raise NotImplementedError("input %r holds both a %s and a %s" % (c, self.units[c], kind))
                    self.units[c] = kind
                if isinstance(v, dt.date):
                    v = day_number(v)
                if isinstance(v, int) and not isinstance(v, bool) and not lo <= v <= hi:
                    ok.append(False)
                    vals.append(1)
                    continue
                ok.append(v is not None)
                vals.append(0 if v is None else v if isinstance(v, int) else self.words(v))
            out[c] = (vals, ok)
        for word, args, leaves, kinds in self.checks:   # now the data says what each input holds
            if word in ("is", "is one of"):
                self.same_kind(word, args, leaves, kinds, convert=False)
            else:
                self.in_order(word, args, kinds)
        self.one_kind_answer()
        return out

    def decode(self, kind, yes, known, value):
        if not known:
            return "held"
        if kind == "bits":
            return bool(yes)
        if self.answer in self.text_steps or self.unit(self.answer) == "text" or \
                self.static_unit(self.answer, self.kinds) == "text":
            return self.words.text[value]
        return read_back(self.unit(self.answer), value)

    def unit(self, name):
        """day, week, month, quarter, year or number: what a step's lane holds, followed through 'gives'."""
        g = self.gives.get(name)
        for _ in range(len(self.steps) + 2):
            if g is None or isinstance(g, str):
                return g or "number"
            if g[0] == "input":
                return self.units.get(g[1], "number")
            if g[0] == "lane":
                g = self.gives.get(g[1])
                continue
            return "number"
        return "number"
