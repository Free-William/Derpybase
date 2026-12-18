# SPDX-License-Identifier: Apache-2.0
# DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
"""Rung: lowered Derpish as one DuckDB statement. Each input column c<j> may be NULL; every step gets its own
*_k (known) and *_y (yes) or *_v (value) column, so held is carried as data and SQL's NULL rules never decide an
answer. Uses DuckDB's lateral column aliases (a later column may name an earlier one in the same SELECT)."""
import ast


class SqlWriter:
    def __init__(self, prog):
        self.p = prog
        self.cols = []

    def var(self, step):
        return "s%d" % [s["name"] for s in self.p.steps].index(step)

    def at(self, lane):
        k = lane[0]
        if k == "const":
            return "%d" % lane[1]
        if k == "input":
            return "c%d" % self.p.inputs.index(lane[1])
        if k == "lane":
            return "%s_v" % self.var(lane[1])
        if k == "sql":
            return lane[1]
        raise ValueError(lane)

    def leaf(self, node, L):
        name = node.id
        if name == "all":
            return ("mask", "TRUE")
        x = L.get(name)
        if name[0] == "x":
            return ("lane", x)
        if x is None:
            return ("mask", "FALSE")
        return ("mask", {"all": lambda: "TRUE",
                         "valid": lambda: "(c%d IS NOT NULL)" % self.p.inputs.index(x[1]),
                         "known": lambda: "%s_k" % self.var(x[1]),
                         "yes": lambda: "%s_y" % self.var(x[1]),
                         "const": lambda: "TRUE" if x[1] else "FALSE"}[x[0]]())

    def expr(self, node, L):
        if isinstance(node, ast.Name):
            return self.leaf(node, L)
        if isinstance(node, ast.BinOp):
            op = "AND" if isinstance(node.op, ast.BitAnd) else "OR"
            return ("mask", "(%s %s %s)" % (self.expr(node.left, L)[1], op, self.expr(node.right, L)[1]))
        if isinstance(node, ast.UnaryOp):
            return ("mask", "(NOT %s)" % self.expr(node.operand, L)[1])
        f = node.func.id
        a = [self.expr(x, L) for x in node.args]
        if f in ("cmp_ge", "cmp_eq"):
            return ("mask", "coalesce(%s %s %s, FALSE)" % (self.at(a[0][1]), ">=" if f == "cmp_ge" else "=", self.at(a[1][1])))
        if f == "member":
            return ("mask", "coalesce(%s IN (%s), FALSE)" % (self.at(a[0][1]), ", ".join(map(str, a[1][1][1]))))
        if f in ("add", "sub"):   # in BIGINT, so a sum past the lane is a value fits_* can hold, not an error
            return ("lane", ("sql", "(CAST(%s AS BIGINT) %s %s)" % (self.at(a[0][1]), "+" if f == "add" else "-", self.at(a[1][1]))))
        if f in ("fits_add", "fits_sub"):   # the i32 lane the other back ends use (fork tongue-bottom-up)
            return ("mask", "coalesce((CAST(%s AS BIGINT) %s %s) BETWEEN -2147483648 AND 2147483647, FALSE)"
                    % (self.at(a[0][1]), "+" if f == "fits_add" else "-", self.at(a[1][1])))
        if f == "min":
            return ("lane", ("sql", "least(%s, %s)" % (self.at(a[0][1]), self.at(a[1][1]))))
        if f == "select":
            return ("lane", ("sql", "CASE WHEN %s THEN %s ELSE %s END" % (a[0][1], self.at(a[1][1]), self.at(a[2][1]))))
        raise NotImplementedError(f)


def duckdb_sql(prog, keep=None):
    """keep: a column of t to carry through untouched (a row id, say), first in the output."""
    w = SqlWriter(prog)
    cols = []
    for st in prog.steps:
        v = w.var(st["name"])
        if st["word"] == "field":
            j = prog.inputs.index(st["col"])
            cols += ["(c%d IS NOT NULL) AS %s_k" % (j, v), "c%d AS %s_v" % (j, v)]
            continue
        L = st["leaves"]
        cols.append("%s AS %s_k  -- %s: %s" % (w.expr(st["known"], L)[1], v, st["name"], st["word"]))
        if st["kind"] == "bits":
            cols.append("%s AS %s_y" % (w.expr(st["yes"], L)[1], v))
        else:
            cols.append("%s AS %s_v" % (w.at(w.expr(st["value"], L)[1]), v))
    a = w.var(prog.answer)
    last = [s for s in prog.steps if s["name"] == prog.answer][0]
    tail = "%s_k, %s, %s" % (a, "%s_y" % a if last["kind"] == "bits" else "FALSE",
                             "%s_v" % a if last["kind"] != "bits" else "NULL")
    lines = ["    %s" % keep] if keep else []
    for c in cols:
        if "  -- " in c:
            code, note = c.split("  -- ", 1)
            lines.append("    -- %s\n    %s" % (note, code))
        else:
            lines.append("    %s" % c)
    return ("-- Generated from DERPYBase Derpish rows by findings/metal/to_sql.py. Change the rows, not this.\n"
            "SELECT %s%s FROM (\n  SELECT\n%s\n  FROM t\n)" % (keep + ", " if keep else "", tail, ",\n".join(lines)))
