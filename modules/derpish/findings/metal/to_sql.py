# SPDX-License-Identifier: Apache-2.0
# DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
"""Rung: lowered Derpish as one DuckDB statement. Each input column c<j> may be NULL; every step gets its own
*_k (known) and *_y (yes) or *_v (value) column, so held is carried as data and SQL's NULL rules never decide an
answer. Uses DuckDB's lateral column aliases (a later column may name an earlier one in the same SELECT)."""
import ast
from string import Template

from to_lang import PRIMS, templates, safe_comment


class SqlWriter:
    def __init__(self, prog):
        self.p = prog
        self.cols = []
        self.T = templates()["duckdb"]   # SQL's way of doing each primitive: rows in backends.csv, lang duckdb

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
        if x[0] == "tree":   # a plane worked out from other planes (missing through 'either')
            return self.expr(x[1], x[2])
        return ("mask", {"all": lambda: "TRUE",
                         "valid": lambda: "(c%d IS NOT NULL)" % self.p.inputs.index(x[1]),
                         "missing": lambda: "coalesce(m%d, FALSE)" % self.p.inputs.index(x[1]),
                         "known": lambda: "%s_k" % self.var(x[1]),
                         "yes": lambda: "%s_y" % self.var(x[1]),
                         "const": lambda: "TRUE" if x[1] else "FALSE"}[x[0]]())

    def expr(self, node, L):
        if isinstance(node, ast.Name):
            return self.leaf(node, L)
        if isinstance(node, ast.BinOp):
            op = "AND" if isinstance(node.op, ast.BitAnd) else "OR"
            return ("mask", "(%s %s %s)" % (self.expr(node.left, L)[1], op, self.expr(node.right, L)[1]))
        if isinstance(node, ast.Constant):
            return ("lane", ("const", node.value))
        if isinstance(node, ast.UnaryOp):
            return ("mask", "(NOT %s)" % self.expr(node.operand, L)[1])
        f = node.func.id
        a = [self.expr(x, L) for x in node.args]
        if f == "member":
            return ("mask", "coalesce(%s IN (%s), FALSE)" % (self.at(a[0][1]), ", ".join(map(str, a[1][1][1]))))
        kind = PRIMS[f]["kind"] if f in PRIMS else None
        if kind not in ("mask", "lane") or "p_" + f not in self.T:
            raise NotImplementedError("no duckdb row for primitive %r in backends.csv" % f)
        e = Template(self.T["p_" + f]).substitute({n: (self.at(v) if k == "lane" else v) for n, (k, v) in zip("abc", a)})
        return ("mask", e) if kind == "mask" else ("lane", ("sql", e))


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
        cols.append("%s AS %s_k  -- %s" % (w.expr(st["known"], L)[1], v, safe_comment(st)))
        if st["kind"] == "bits":
            cols.append("%s AS %s_y" % (w.expr(st["yes"], L)[1], v))
        else:
            # a held row's value is NULL, so nothing wider than the lane ever flows into the next step
            # (fuzz finding 3, 2026-12-18: a product of products overflowed DuckDB's BIGINT and raised)
            cols.append("CASE WHEN %s_k THEN %s END AS %s_v" % (v, w.at(w.expr(st["value"], L)[1]), v))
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
    return ("-- Generated from Derpish rows by findings/metal/to_sql.py. Change the rows, not this.\n"
            "SELECT %s%s FROM (\n  SELECT\n%s\n  FROM t\n)" % (keep + ", " if keep else "", tail, ",\n".join(lines)))
