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

    BLANK = 1   # every blank text (empty or spaces only) shares this code, so *is empty* is one compare

    def __init__(self):
        self.code, self.text = {"": self.BLANK}, {self.BLANK: ""}

    def __call__(self, s):
        if not s.strip():
            s = ""
        if s not in self.code:
            self.code[s] = len(self.code) + 1
            self.text[self.code[s]] = s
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


def parse(formula):
    return ast.parse(formula.replace(";", ","), mode="eval").body if formula else None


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
        self.text_steps = set()
        self.units, self.gives, self.field_col = {}, {}, {}   # unit of each input column (from the data) and each step's 'gives' row
        for st in T.steps[key]:
            row = low.get(st["word"])
            if row is None:
                raise NotImplementedError("no lowering row for %r yet" % st["word"])
            args = st["args"].split("|") if st["args"] else []
            leaves = {}
            self._text = False
            if st["word"] == "field":
                col = args[1][1:-1]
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

    def missing(self, a):
        """A plain missing value (an input with no value) is not the same as a held answer: 'is' counts missing as
        a value, but lets a hold travel. Only raw inputs can be plainly missing."""
        if a == self.arg:
            return ("missing", a)
        col = self.field_col.get(a)
        return ("missing", col) if col else None

    def leaf(self, a, kinds):
        k = dl.arg_kind(a)
        if k == "number":
            return ("const", int(a)), ("all",), None
        if k == "text":
            self._text = True
            return ("const", self.words(a[1:-1])), ("all",), None
        if k == "ctx":
            v = dl.ctx_value(self.T.ctx(a[1:], self.scope))
            if isinstance(v, list):
                return ("list", [self.words(s) for s in v]), ("all",), None
            if isinstance(v, bool):
                return None, ("all",), ("const", 1 if v else 0)
            if isinstance(v, dt.date):
                return ("const", day_number(v)), ("all",), None
            if not isinstance(v, int):
                self._text = True
            return ("const", v if isinstance(v, int) else self.words(v)), ("all",), None
        if a == self.arg:   # the argument itself used as a value (a place, not a row of fields)
            if a not in self.inputs:
                self.inputs.append(a)
            return ("input", a), ("valid", a), None
        if kinds[a] == "bits":
            return None, ("known", a), ("yes", a)
        self._text = self._text or a in self.text_steps
        return ("lane", a), ("known", a), None

    def encode(self, rows, lo=-2**31, hi=2**31 - 1):
        """{col: (values, valid)} for a list of row dicts: texts as codes, missing as 0 with a valid bit of 0.
        A number the lane can't hold (lo..hi, an i32 by default) is held too, never cut down to fit (fork
        tongue-bottom-up: narrowing must say so)."""
        out = {}
        for c in self.inputs:
            vals, ok = [], []
            for r in rows:
                v = r.get(c) if isinstance(r, dict) else r
                if isinstance(v, dt.date):
                    self.units[c] = "day"
                    v = day_number(v)
                if isinstance(v, int) and not lo <= v <= hi:
                    v = None
                ok.append(v is not None)
                vals.append(0 if v is None else v if isinstance(v, int) else self.words(v))
            out[c] = (vals, ok)
        return out

    def decode(self, kind, yes, known, value):
        if not known:
            return "held"
        if kind == "bits":
            return bool(yes)
        if self.answer in self.text_steps:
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
