# SPDX-License-Identifier: Apache-2.0
# DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
"""Rung M3: lowered Derpish to WebGPU compute shaders (WGSL), aimed at Snapdragon Adreno GPUs in a browser
(desktop GPU as baseline).

Reads the same lowering trees lower.py builds from rows/lowering.csv, and fills templates from wgsl_backends.csv.
Three layouts from the same rows:
  wgsl-1row   conventional GPU: 1 thread = 1 row, coalesced loads, unpacked u32 output planes
  wgsl-coop32 unconventional fork: 1 thread = 1 row coalesced loads + lock-free workgroup ballot packing
              into 32-bit Arrow bit-planes (zero atomics, portable across Adreno/RDNA/Apple/SwiftShader)
  wgsl-word32 1 thread = 32 rows in one u32 word (mirrors the C/Rust bit-plane loop, measures coalescing cost)

Every variant uses 5 storage buffers + 1 uniform buffer (within WebGPU's guaranteed minimum of 8) and 2D workgroup
dispatch (scales past 65,535 workgroups). Signed i32 addition/subtraction checks overflow and marks overflowing rows
as held (known = 0), honoring Playbook P54 (never wraps)."""
import ast
import csv
import os
import sys
from string import Template

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import to_lang  # noqa: E402

VARIANTS = ("wgsl-1row", "wgsl-coop32", "wgsl-word32")


def templates():
    out = {}
    with open(os.path.join(HERE, "wgsl_backends.csv"), encoding="utf-8") as f:
        for r in csv.DictReader(f):
            out.setdefault(r["variant"], {})[r["piece"]] = r["template"]
    return out


class WGSLWriter:
    def __init__(self, prog, variant="wgsl-coop32"):
        self.p, self.variant = prog, variant
        self.T = templates()[variant]
        self.lines, self.n = [], 0
        self.word_mode = (variant == "wgsl-word32")
        self._cur_step = None

    def _refuse(self, reason):
        prog_label = getattr(self.p, "scope", "") or getattr(self.p, "answer", "program")
        if self._cur_step is not None:
            where = "%s step %r (%s)" % (prog_label, self._cur_step["name"], self._cur_step["word"])
        else:
            where = prog_label
        raise NotImplementedError("WGSL (%s) cannot lower %s: %s" % (self.variant, where, reason))

    def t(self, piece, **kw):
        return Template(self.T[piece]).substitute(**kw)

    def tmp(self, kind):
        self.n += 1
        return "%s%d" % (kind, self.n)

    def emit(self, s, depth=1):
        for ln in s.split("\n"):
            self.lines.append("    " * depth + ln)

    def var(self, step):
        return "s%d" % [s["name"] for s in self.p.steps].index(step)

    def _const_i32(self, c):
        if not isinstance(c, int) or isinstance(c, bool) or not (-2147483647 <= c <= 2147483647):
            self._refuse("constant %r cannot be lowered as an exact WGSL i32 literal" % (c,))
        return self.t("const_i32", c=c)

    def at(self, lane):
        k = lane[0]
        if k == "const":
            return self._const_i32(lane[1])
        if k == "input":
            return self.t("at_input", j=self.p.inputs.index(lane[1]))
        if k == "lane":
            return self.t("at_lane", v=self.var(lane[1]))
        if k == "arr":
            return self.t("at_arr", t=lane[1])
        self._refuse("unsupported lane kind %r" % (k,))

    def leaf(self, node, L):
        try:
            return to_lang.Writer.leaf(self, node, L)
        except ValueError as e:
            self._refuse("unsupported leaf %s" % e)

    def prim(self, f, args):
        """The comparisons the shared leaves ask for (the missing plane: not valid and stored as 0)."""
        if f not in ("cmp_ge", "cmp_eq"):
            self._refuse("unsupported primitive %r" % f)
        return self.cmp(">=" if f == "cmp_ge" else "==", self.at(args[0][1]), self.at(args[1][1]))

    def cmp(self, op, a, b):
        if self.word_mode:
            m = self.tmp("m")
            self.emit(self.t("cmp", m=m, a=a, op=op, b=b))
            return ("mask", m)
        return ("mask", self.t("cmp", a=a, op=op, b=b))

    def expr(self, node, L, guards=None):
        """Returns ('mask', wgsl_expr) or ('lane', lane_leaf). Appends any overflow-guard mask exprs to guards
        (the step's own list when the shared leaves call back in for a plane worked out from other planes)."""
        if guards is None:
            guards = getattr(self, "guards", [])
        if isinstance(node, ast.Name):
            return self.leaf(node, L)
        if isinstance(node, ast.BinOp):
            piece = {ast.BitAnd: "and", ast.BitOr: "or"}.get(type(node.op))
            if piece is None:
                self._refuse("unsupported bit operator %s" % type(node.op).__name__)
            return ("mask", self.t(piece, a=self.expr(node.left, L, guards)[1], b=self.expr(node.right, L, guards)[1]))
        if isinstance(node, ast.UnaryOp) and isinstance(node.op, ast.Invert):
            return ("mask", self.t("not", a=self.expr(node.operand, L, guards)[1]))
        if isinstance(node, ast.Constant):
            self._refuse("unsupported inline constant %r" % (node.value,))
        if isinstance(node, ast.Call):
            f = node.func.id
            args = [self.expr(a, L, guards) for a in node.args]
            if f in ("cmp_ge", "cmp_eq"):
                return self.cmp(">=" if f == "cmp_ge" else "==", self.at(args[0][1]), self.at(args[1][1]))
            if f == "blank":
                # every blank text has a code of 1 or less (lower.Words), as backends.csv p_blank says for C/Rust/DuckDB
                return self.cmp("<=", self.at(args[0][1]), self._const_i32(1))
            if f == "member":
                items = args[1][1][1]
                if not items:
                    self._refuse("empty member list")
                a = self.at(args[0][1])
                tests = self.T["or_join"].join(self.t("eq_part", a=a, c=self._const_i32(c)) for c in items)
                if self.word_mode:
                    m = self.tmp("m")
                    self.emit(self.t("member_cmp", m=m, tests=tests))
                    return ("mask", m)
                return ("mask", self.t("member", tests=tests))
            if f in ("fits_add", "fits_sub"):
                # the lowering rows say plus/minus are known only when the sum fits the lane (PR 518); on WGSL that
                # is the add_ok/sub_ok guard each variant already carries (fork-repo found the gap, 2026-12-20)
                a, b = self.at(args[0][1]), self.at(args[1][1])
                g = self.t(f[5:] + "_guard", a=a, b=b)
                if self.word_mode:
                    m = self.tmp("m")
                    self.emit(self.t("member_cmp", m=m, tests="(%s) != 0u" % g))
                    return ("mask", m)
                return ("mask", g)
            if f in ("add", "sub", "min", "select"):
                if f == "select":
                    e = self.t("select", c=args[0][1], a=self.at(args[1][1]), b=self.at(args[2][1]))
                    g = None
                else:
                    a, b = self.at(args[0][1]), self.at(args[1][1])
                    e = self.t(f, a=a, b=b)
                    g = self.t(f + "_guard", a=a, b=b) if f in ("add", "sub") else None
                if self.word_mode:
                    t = self.tmp("v")
                    if g is not None:
                        ok = self.tmp("ok")
                        self.emit(self.t("lane_op_checked", t=t, ok=ok, e=e, g=g))
                        guards.append(ok)
                    else:
                        self.emit(self.t("lane_op", t=t, e=e))
                    return ("lane", ("arr", t))
                if g is not None:
                    guards.append(g)
                return ("lane", ("expr", e))
            self._refuse("unsupported primitive %r" % f)
        self._refuse("unsupported expression %s" % ast.dump(node))

    def source(self):
        p = self.p
        self._cur_step = None
        if not p.inputs:
            self._refuse("program has no inputs")
        for st in p.steps:
            self._cur_step = st
            v = self.var(st["name"])
            self.emit(self.t("comment", text="%s: %s" % (st["name"], st["word"])))
            if st["word"] == "field":
                self.emit(self.t("field", v=v, j=p.inputs.index(st["col"])))
                continue
            L = st["leaves"]
            guards = self.guards = []
            if st["kind"] == "bits":
                k_expr = self.expr(st["known"], L, guards)[1]
                y_expr = self.expr(st["yes"], L, guards)[1]
                for g in guards:
                    k_expr = self.t("and", a=k_expr, b=g)
                self.emit(self.t("known", v=v, e=k_expr))
                self.emit(self.t("yes", v=v, e=y_expr))
            else:
                k_expr = self.expr(st["known"], L, guards)[1]
                lane = self.expr(st["value"], L, guards)[1]
                for g in guards:
                    k_expr = self.t("and", a=k_expr, b=g)
                self.emit(self.t("known", v=v, e=k_expr))
                if self.word_mode:
                    if lane[0] == "arr":
                        self.emit(self.t("value_alias", v=v, t=lane[1]))
                    else:
                        self.emit(self.t("value_fill", v=v, e=self.at(lane)))
                else:
                    e = lane[1] if lane[0] == "expr" else self.at(lane)
                    self.emit(self.t("val", v=v, e=e))
        self._cur_step = None
        a = self.var(p.answer)
        last = [s for s in p.steps if s["name"] == p.answer][0]
        self.emit(self.t("out_known", v=a))
        self.emit(self.t("out_yes" if last["kind"] == "bits" else "out_val", v=a))
        return self.t("head") + "\n" + "\n".join(self.lines) + "\n" + self.t("tail") + "\n"
