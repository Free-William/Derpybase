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
        self.arithmetic = 0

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
            if "arithmetic_budget" in self.T and not -(2**31) <= lane[1] < 2**31:
                raise ValueError("literal outside signed input domain")
            return self.t("literal", n=lane[1]) if "literal" in self.T else "%d" % lane[1]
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
        if isinstance(node, ast.Call):
            f = node.func.id
            args = [self.expr(a, L) for a in node.args]
            if f in ("cmp_ge", "cmp_eq"):
                m = self.tmp("m")
                self.emit(self.t("cmp", m=m, a=self.at(args[0][1]), op=">=" if f == "cmp_ge" else "==", b=self.at(args[1][1])))
                return ("mask", m)
            if f in ("fits_add", "fits_sub"):     # 1 where the answer fits the lane: chips wrap without a word
                m = self.tmp("m")
                self.emit(self.t("fits", m=m, a=self.at(args[0][1]), b=self.at(args[1][1]), op=f[5:]))
                return ("mask", m)
            if f == "member":
                m = self.tmp("m")
                test = self.T["or_join"].join(self.t("eq_part", a=self.at(args[0][1]), c=self.at(("const", c))) for c in args[1][1][1])
                self.emit(self.t("cmp", m=m, a="(%s)" % test, op="!=", b=self.T.get("false", "0")))
                return ("mask", m)
            if f in ("add", "sub", "min", "select"):
                # Signed 32-bit inputs. Each add/sub can at most double the
                # absolute bound. Min and selection cannot increase it.
                if f in ("add", "sub") and "arithmetic_budget" in self.T:
                    self.arithmetic += 1
                    if self.arithmetic > int(self.T["arithmetic_budget"]):
                        raise ValueError("cannot prove signed arithmetic fits")
                t = self.tmp("v")
                if f == "select":
                    e = self.t("select", c=args[0][1], a=self.at(args[1][1]), b=self.at(args[2][1]))
                else:
                    e = self.t(f, a=self.at(args[0][1]), b=self.at(args[1][1]))
                self.emit(self.t("lane_op", t=t, e=e))
                return ("lane", ("arr", t))
            raise NotImplementedError(f)
        raise NotImplementedError(ast.dump(node))

    def source(self):
        p = self.p
        params = [self.t("params_out")]
        if "param_in" in self.T:
            params[:0] = [self.t("param_in", j=j) for j, _ in enumerate(p.inputs)]
        slices = " ".join(self.t("slice_in", j=j) for j, _ in enumerate(p.inputs)) if "slice_in" in self.T else ""
        pre = self.t("prelude", slices=slices)
        if pre:
            self.emit(pre, 1)
        self.emit(self.t("loop_open"), 1)
        self.emit(self.t("base_all"))
        for st in p.steps:
            v = self.var(st["name"])
            self.emit(self.t("comment", text="%s: %s" % (st["name"], st["word"])))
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
        return self.t("head", name=self.fname) + "\n" + self.t("fn", name=self.fname, params=", ".join(params)) + "\n" + \
            "\n".join(self.lines) + "\n" + self.t("fn_close") + "\n"
