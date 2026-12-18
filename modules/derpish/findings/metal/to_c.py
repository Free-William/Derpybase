# SPDX-License-Identifier: Apache-2.0
# DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
"""Rung: lowered Derpish to plain C, 64 rows at a time (one 64-bit word per plane), so a C compiler can turn it
into the CPU's own instructions. Nothing here knows any Derpish word: it only walks the trees lower.py made
from rows/lowering.csv. The C is plain on purpose (no intrinsics), so the same file compiles for x86, ARM and
RISC-V and we can read what each compiler chose."""
import ast

HEAD = """/* Generated from DERPYBase Derpish rows by findings/metal/to_c.py. Do not edit: change the rows. */
typedef unsigned long long u64;
typedef int i32;
#define LANES 64
"""


class CWriter:
    def __init__(self, prog, fname):
        self.p, self.fname = prog, fname
        self.lines, self.n = [], 0

    def tmp(self, kind):
        self.n += 1
        return "%s%d" % (kind, self.n)

    def emit(self, s):
        self.lines.append("    " + s)

    def var(self, step):
        return "s%d" % [s["name"] for s in self.p.steps].index(step)

    # a lane, read one row at a time: as a C expression of i
    def at(self, lane):
        k = lane[0]
        if k == "const":
            return "%d" % lane[1]
        if k == "input":
            return "in_%d[base + i]" % self.p.inputs.index(lane[1])
        if k == "lane":
            return "%s_v[i]" % self.var(lane[1])
        if k == "arr":
            return "%s[i]" % lane[1]
        raise ValueError(lane)

    def leaf(self, node, L):
        name = node.id
        if name == "all":
            return ("mask", "ALL")
        x = L.get(name)
        if name[0] == "x":
            return ("lane", x)
        if x is None:
            return ("mask", "0")
        if x[0] == "all":
            return ("mask", "ALL")
        if x[0] == "valid":
            return ("mask", "valid_%d[w]" % self.p.inputs.index(x[1]))
        if x[0] == "known":
            return ("mask", "%s_k" % self.var(x[1]))
        if x[0] == "yes":
            return ("mask", "%s_y" % self.var(x[1]))
        if x[0] == "const":
            return ("mask", "ALL" if x[1] else "0")
        raise ValueError(x)

    def expr(self, node, L):
        """('mask', C expression) or ('lane', lane leaf)."""
        if isinstance(node, ast.Name):
            return self.leaf(node, L)
        if isinstance(node, ast.BinOp):
            op = {ast.BitAnd: "&", ast.BitOr: "|"}[type(node.op)]
            a, b = self.expr(node.left, L)[1], self.expr(node.right, L)[1]
            return ("mask", "(%s %s %s)" % (a, op, b))
        if isinstance(node, ast.UnaryOp) and isinstance(node.op, ast.Invert):
            return ("mask", "(~%s)" % self.expr(node.operand, L)[1])
        if isinstance(node, ast.Call):
            f = node.func.id
            args = [self.expr(a, L) for a in node.args]
            if f in ("cmp_ge", "cmp_eq"):
                op = ">=" if f == "cmp_ge" else "=="
                m = self.tmp("m")
                self.emit("u64 %s = 0; for (int i = 0; i < LANES; i++) %s |= (u64)(%s %s %s) << i;"
                          % (m, m, self.at(args[0][1]), op, self.at(args[1][1])))
                return ("mask", m)
            if f == "member":
                pool = args[1][1]
                m = self.tmp("m")
                test = " | ".join("(%s == %d)" % (self.at(args[0][1]), c) for c in pool[1])
                self.emit("u64 %s = 0; for (int i = 0; i < LANES; i++) %s |= (u64)(%s) << i;" % (m, m, test))
                return ("mask", m)
            if f in ("add", "sub", "min", "select"):
                t = self.tmp("v")
                if f == "select":
                    c = args[0][1]
                    body = "(%s >> i & 1) ? %s : %s" % (c, self.at(args[1][1]), self.at(args[2][1]))
                elif f == "min":
                    a, b = self.at(args[0][1]), self.at(args[1][1])
                    body = "%s < %s ? %s : %s" % (a, b, a, b)
                else:
                    body = "%s %s %s" % (self.at(args[0][1]), "+" if f == "add" else "-", self.at(args[1][1]))
                self.emit("i32 %s[LANES]; for (int i = 0; i < LANES; i++) %s[i] = %s;" % (t, t, body))
                return ("lane", ("arr", t))
            raise NotImplementedError(f)
        raise NotImplementedError(ast.dump(node))

    def source(self):
        p = self.p
        params = []
        for j, _ in enumerate(p.inputs):
            params += ["const i32 *in_%d" % j, "const u64 *valid_%d" % j]
        params += ["long n", "u64 *out_yes", "u64 *out_known", "i32 *out_val"]
        self.emit("for (long w = 0; w * LANES < n; w++) {")
        self.emit("long base = w * LANES; u64 ALL = n - base >= LANES ? ~0ULL : (1ULL << (n - base)) - 1;")
        for st in p.steps:
            v = self.var(st["name"])
            self.emit("/* %s: %s */" % (st["name"], st["word"]))
            if st["word"] == "field":
                j = p.inputs.index(st["col"])
                self.emit("u64 %s_k = valid_%d[w] & ALL; const i32 *%s_v = in_%d + base;" % (v, j, v, j))
                continue
            L = st["leaves"]
            k = self.expr(st["known"], L)[1]
            self.emit("u64 %s_k = %s & ALL;" % (v, k))
            if st["kind"] == "bits":
                self.emit("u64 %s_y = %s & ALL;" % (v, self.expr(st["yes"], L)[1]))
            else:
                lane = self.expr(st["value"], L)[1]
                if lane[0] in ("arr",):
                    self.emit("i32 *%s_v = %s;" % (v, lane[1]))
                else:
                    self.emit("i32 %s_v[LANES]; for (int i = 0; i < LANES; i++) %s_v[i] = %s;" % (v, v, self.at(lane)))
        a = self.var(p.answer)
        last = [s for s in p.steps if s["name"] == p.answer][0]
        self.emit("out_known[w] = %s_k;" % a)
        if last["kind"] == "bits":
            self.emit("out_yes[w] = %s_y;" % a)
        else:
            self.emit("for (int i = 0; i < LANES; i++) out_val[base + i] = %s_v[i];" % a)
        self.emit("}")
        body = "\n".join("    " + ln if ln.strip() not in ("for (long w = 0; w * LANES < n; w++) {", "}") else ln
                         for ln in self.lines)
        return HEAD + "\nvoid %s(%s) {\n%s\n}\n" % (self.fname, ", ".join(params), body)
