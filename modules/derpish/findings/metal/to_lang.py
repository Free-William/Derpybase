# SPDX-License-Identifier: Apache-2.0
# DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
"""Rung: lowered Derpish to a programming language people use today, 64 rows at a time (one 64-bit word per
plane). Will (2026-12-18): aim at today's languages and chips, not the C64. Each language is rows in
backends.csv (a template per piece of the kernel), so adding a language means adding rows, and this walker knows
no Derpish word and no language: it only fills templates from the trees lower.py made from rows/lowering.csv."""
import ast
import csv
import os
from string import Template

HERE = os.path.dirname(os.path.abspath(__file__))
ROWS = os.path.join(os.path.dirname(os.path.dirname(HERE)), "rows")
PRIMS = {r["primitive"]: r for r in csv.DictReader(open(os.path.join(ROWS, "primitives.csv"), encoding="utf-8"))}


def safe_comment(step):
    """Keep labels on one line and neutralize block delimiters in every dialect."""
    text = "%s: %s" % (step["name"], step["word"])
    return "".join(c if c.isprintable() else " " for c in text).replace("/*", "/ *").replace("*/", "* /")


def templates():
    out = {}
    for r in csv.DictReader(open(os.path.join(HERE, "backends.csv"), encoding="utf-8")):
        out.setdefault(r["lang"], {})[r["piece"]] = r["template"]
    return out


class Writer:
    def __init__(self, prog, fname, lang="c"):
        self.p, self.fname, self.lang = prog, fname, lang
        self.T = templates()[lang]
        self.lines, self.n = [], 0

    def t(self, piece, **kw):
        return Template(self.T[piece]).substitute(**kw)

    def tmp(self, kind):
        self.n += 1
        return "%s%d" % (kind, self.n)

    def emit(self, s, depth=2):
        for ln in s.split("\n"):
            self.lines.append("    " * depth + ln)

    def var(self, step):
        return "s%d" % [s["name"] for s in self.p.steps].index(step)

    def at(self, lane):
        k = lane[0]
        if k == "const":
            return self.t("const", n=int(lane[1]))
        if k == "input":
            return self.t("at_input", j=self.p.inputs.index(lane[1]))
        if k == "lane":
            return self.t("at_lane", v=self.var(lane[1]))
        if k == "arr":
            return self.t("at_arr", t=lane[1])
        raise ValueError(lane)

    def leaf(self, node, L):
        name = node.id
        if name == "all":
            return ("mask", self.t("all"))
        x = L.get(name)
        if name[0] == "x":
            return ("lane", x)
        if x is None:
            return ("mask", self.t("zero"))
        if x[0] == "all":
            return ("mask", self.t("all"))
        if x[0] == "valid":
            return ("mask", self.t("valid", j=self.p.inputs.index(x[1])))
        if x[0] == "tree":   # a plane worked out from other planes (missing through 'either')
            return self.expr(x[1], x[2])
        if x[0] == "missing":   # not valid, and stored as 0 (a number too big for the lane is stored as 1)
            zero = self.prim("cmp_eq", [("lane", ("input", x[1])), ("lane", ("const", 0))])[1]
            return ("mask", self.t("and", a=self.t("not", a=self.t("valid", j=self.p.inputs.index(x[1]))), b=zero))
        if x[0] == "known":
            return ("mask", self.t("kvar", v=self.var(x[1])))
        if x[0] == "yes":
            return ("mask", self.t("yvar", v=self.var(x[1])))
        if x[0] == "const":
            return ("mask", self.t("all") if x[1] else self.t("zero"))
        raise ValueError(x)

    def expr(self, node, L):
        """('mask', expression) or ('lane', lane leaf)."""
        if isinstance(node, ast.Name):
            return self.leaf(node, L)
        if isinstance(node, ast.BinOp):
            piece = {ast.BitAnd: "and", ast.BitOr: "or"}[type(node.op)]
            return ("mask", self.t(piece, a=self.expr(node.left, L)[1], b=self.expr(node.right, L)[1]))
        if isinstance(node, ast.UnaryOp) and isinstance(node.op, ast.Invert):
            return ("mask", self.t("not", a=self.expr(node.operand, L)[1]))
        if isinstance(node, ast.Constant):
            return ("lane", ("const", node.value))
        if isinstance(node, ast.Call):
            f = node.func.id
            args = [self.expr(a, L) for a in node.args]
            if f == "member":   # one-of: an equality per list item, ORed (the list is known when the code is made)
                m = self.tmp("m")
                test = self.T["or_join"].join(self.t("eq_part", a=self.at(args[0][1]), c=self.at(("const", c))) for c in args[1][1][1])
                self.emit(self.t("mask_op", m=m, e=test))
                return ("mask", m)
            return self.prim(f, args)
        raise NotImplementedError(ast.dump(node))

    def prim(self, f, args):
        """Any primitive in rows/primitives.csv: its kind (mask or lane) says how the answer is kept, and this
        language's p_<primitive> row in backends.csv says how one lane of it is worked out ($a, $b, $c in order)."""
        kind = PRIMS[f]["kind"] if f in PRIMS else None
        if kind not in ("mask", "lane") or "p_" + f not in self.T:
            raise NotImplementedError("no %s row for primitive %r in backends.csv" % (self.lang, f))
        kw = {n: (self.at(v) if k == "lane" else v) for n, (k, v) in zip("abc", args)}
        e = self.t("p_" + f, **kw)
        if kind == "mask":
            m = self.tmp("m")
            self.emit(self.t("mask_op", m=m, e=e))
            return ("mask", m)
        t = self.tmp("v")
        self.emit(self.t("lane_op", t=t, e=e))
        return ("lane", ("arr", t))

    def source(self):
        p = self.p
        params = [self.t("param_in", j=j) for j, _ in enumerate(p.inputs)] + [self.t("params_out")]
        slices = " ".join(self.t("slice_in", j=j) for j, _ in enumerate(p.inputs)) if "slice_in" in self.T else ""
        pre = self.t("prelude", slices=slices)
        if pre:
            self.emit(pre, 1)
        self.emit(self.t("loop_open"), 1)
        self.emit(self.t("base_all"))
        for st in p.steps:
            v = self.var(st["name"])
            self.emit(self.t("comment", text=safe_comment(st)))
            if st["word"] == "field":
                self.emit(self.t("field", v=v, j=p.inputs.index(st["col"])))
                continue
            L = st["leaves"]
            self.emit(self.t("known", v=v, e=self.expr(st["known"], L)[1]))
            if st["kind"] == "bits":
                self.emit(self.t("yes", v=v, e=self.expr(st["yes"], L)[1]))
            else:
                lane = self.expr(st["value"], L)[1]
                if lane[0] == "arr":
                    self.emit(self.t("value_alias", v=v, t=lane[1]))
                else:
                    self.emit(self.t("value_fill", v=v, e=self.at(lane)))
        a = self.var(p.answer)
        last = [s for s in p.steps if s["name"] == p.answer][0]
        self.emit(self.t("out_known", v=a))
        self.emit(self.t("out_yes" if last["kind"] == "bits" else "out_val", v=a))
        self.emit(self.t("loop_close"), 1)
        return self.t("head") + "\n" + self.t("fn", name=self.fname, params=", ".join(params)) + "\n" + \
            "\n".join(self.lines) + "\n" + self.t("fn_close") + "\n"
