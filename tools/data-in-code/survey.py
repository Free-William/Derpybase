#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
# DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
"""Find the building blocks that are written as code but are really data: literal tables, maps and lists in Python
and JavaScript (HTML <script> blocks included), and SQL written inside code strings. One row per finding.

  python tools/data-in-code/survey.py [--root DIR] [--out FILE] [--summary]

Thresholds live in rules.csv and the shapes in shapes.csv, beside this file. Paths in tools/dup-scan/skip.csv
(frozen evidence, the kernel) and tools/dup-scan/generated.csv (built outputs) are left out, as are tests.
Columns: lang, path, line, end, lines, name, shape, entries, keys, leaf_share, row_form.
JavaScript is parsed with acorn (node); without node or acorn, JavaScript findings are skipped and the summary says so.
"""
import argparse
import ast
import csv
import json
import os
import re
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
SQL = re.compile(r"^\s*(SELECT|WITH|INSERT|UPDATE|DELETE|CREATE|DROP|ALTER|PRAGMA)\b", re.I)
SQL_WORD = re.compile(r"\b(SELECT|FROM|WHERE|JOIN|GROUP BY|INSERT INTO|CREATE TABLE|CREATE VIEW|VALUES)\b")
TEST = re.compile(r"(^|/)(tests?|testing)/|(^|/)test_[^/]*$|\.test\.|_test\.|(^|/)mut_|(^|/)mutat|(^|/)record_|check_[^/]*\.js$")
SKIPD = {"node_modules", ".git", "__pycache__", "dist", "build", "vendor"}


def rows(name):
    with open(os.path.join(HERE, name), encoding="utf-8") as f:
        return list(csv.DictReader(f))


def settings():
    s = {r["key"]: float(r["value"]) for r in rows("rules.csv")}
    return s, {r["shape"]: r["row_form"] for r in rows("shapes.csv")}


def skipped(root):
    out = set()
    for name, col in (("skip.csv", "path"), ("generated.csv", "output")):
        p = os.path.join(root, "tools", "dup-scan", name)
        if os.path.exists(p):
            with open(p, encoding="utf-8") as f:
                out |= {r[col] for r in csv.DictReader(f) if r.get(col)}
    return out


import os as _os, sys as _sys  # Derpish fork (make_fork.py)
_dhome = [_d for _d in (_os.path.join(_os.path.dirname(_os.path.abspath(__file__)), "..", "..", "modules", "derpish", "findings", "fork-repo"), _os.environ.get("DERPISH_FORK_HOME", "")) if _d and _os.path.isfile(_os.path.join(_d, "dfork.py"))]
if _dhome or _os.environ.get("DERPISH_FORK_STRICT"):
    _sys.path.insert(0, _dhome[0] if _dhome else "")
    import dfork as _dfork
else:
    class _dfork:
        said = staticmethod(lambda program, scope: (lambda f: f))
@_dfork.said("is_skipped()", "code/fork/tools/data-in-code/survey")
def is_skipped(rel, skips):
    return any(rel == s or (s.endswith("/") and rel.startswith(s)) for s in skips)


# ---- Python ---------------------------------------------------------------------------------------------------
PLAIN = (ast.Constant,)


def leaves(node):
    """(plain, total) leaf counts of a literal tree; a unary minus on a number counts as plain."""
    if isinstance(node, ast.Dict):
        p = t = 0
        for k, v in zip(node.keys, node.values):
            for n in (k, v):
                if n is None:
                    continue
                a, b = leaves(n)
                p, t = p + a, t + b
        return p, t
    if isinstance(node, (ast.List, ast.Tuple, ast.Set)):
        p = t = 0
        for e in node.elts:
            a, b = leaves(e)
            p, t = p + a, t + b
        return p, t
    if isinstance(node, PLAIN) or (isinstance(node, ast.UnaryOp) and isinstance(node.operand, ast.Constant)):
        return 1, 1
    if isinstance(node, ast.JoinedStr):
        return 0, 1
    return 0, 1


def scalar(n):
    return isinstance(n, ast.Constant) or (isinstance(n, ast.UnaryOp) and isinstance(n.operand, ast.Constant))


def record_keys(n):
    if isinstance(n, ast.Dict) and all(isinstance(k, ast.Constant) for k in n.keys):
        return tuple(sorted(str(k.value) for k in n.keys))
    if isinstance(n, (ast.Tuple, ast.List)):
        return ("#%d" % len(n.elts),)
    return None


def py_shape(node):
    if isinstance(node, (ast.List, ast.Tuple, ast.Set)):
        el = node.elts
        if el and all(scalar(e) for e in el):
            return "list", len(el), ""
        ks = [record_keys(e) for e in el]
        if el and all(ks) and len(set(ks)) == 1:
            flat = all(all(scalar(x) for x in (e.values if isinstance(e, ast.Dict) else e.elts)) for e in el)
            return ("table" if flat else "nested"), len(el), "|".join(ks[0])
        if el and all(ks):
            return "nested", len(el), ""
        return "mixed", len(el), ""
    if isinstance(node, ast.Dict):
        vs = node.values
        if vs and all(scalar(v) for v in vs) and all(k is not None and scalar(k) for k in node.keys):
            return "map", len(vs), ""
        ks = [record_keys(v) for v in vs]
        if vs and all(ks) and len(set(ks)) == 1:
            flat = all(all(scalar(x) for x in (v.values if isinstance(v, ast.Dict) else v.elts)) for v in vs)
            return ("keyed_table" if flat else "nested"), len(vs), "|".join(ks[0])
        if vs and all(isinstance(v, (ast.Dict, ast.List, ast.Tuple, ast.Constant)) for v in vs):
            return "nested", len(vs), ""
        return "mixed", len(vs), ""
    return None


def target_name(parent):
    if isinstance(parent, ast.Assign):
        t = parent.targets[0]
    elif isinstance(parent, ast.AnnAssign):
        t = parent.target
    else:
        return type(parent).__name__.lower()
    if isinstance(t, ast.Name):
        return t.id
    if isinstance(t, ast.Attribute):
        return t.attr
    if isinstance(t, ast.Subscript):
        return "subscript"
    return "target"


def survey_python(path, rel, s, forms):
    try:
        src = open(path, encoding="utf-8", errors="replace").read()
        tree = ast.parse(src)
    except (SyntaxError, ValueError):
        return []
    out = []
    taken = []

    def inside(a, b):
        return any(x <= a and b <= y for x, y in taken)

    def visit(node, parent):
        if isinstance(node, (ast.Dict, ast.List, ast.Tuple, ast.Set)) and not inside(node.lineno, node.end_lineno):
            n = node.end_lineno - node.lineno + 1
            sh = py_shape(node)
            if sh and n >= s["min_lines"] and sh[1] >= s["min_entries"]:
                p, t = leaves(node)
                share = p / t if t else 0
                if share >= s["min_leaf_share"] or sh[0] == "mixed":
                    shape = sh[0] if share >= s["min_leaf_share"] else "mixed"
                    out.append(dict(lang="py", path=rel, line=node.lineno, end=node.end_lineno, lines=n,
                                    name=target_name(parent), shape=shape, entries=sh[1], keys=sh[2],
                                    leaf_share=round(share, 2), row_form=forms[shape]))
                    taken.append((node.lineno, node.end_lineno))
                    return
        if isinstance(node, ast.Constant) and isinstance(node.value, str) and SQL.match(node.value) \
                and len(SQL_WORD.findall(node.value)) >= 2:
            n = node.end_lineno - node.lineno + 1
            if n >= s["sql_min_lines"]:
                out.append(dict(lang="py", path=rel, line=node.lineno, end=node.end_lineno, lines=n,
                                name=target_name(parent), shape="sql", entries=1, keys="",
                                leaf_share=1.0, row_form=forms["sql"]))
        for child in ast.iter_child_nodes(node):
            visit(child, node)

    visit(tree, tree)
    return out


# ---- JavaScript ------------------------------------------------------------------------------------------------
def survey_js(files, root, s, forms):
    """files: list of (rel, kind). Runs survey_js.mjs once over all of them."""
    if not files:
        return [], "none"
    try:
        p = subprocess.run(["node", os.path.join(HERE, "survey_js.mjs"), root, json.dumps(s)],
                           input=json.dumps(files), capture_output=True, text=True, timeout=600)
    except (OSError, subprocess.TimeoutExpired) as e:
        return [], "skipped (%s)" % e.__class__.__name__
    if p.returncode != 0:
        return [], "skipped (%s)" % p.stderr.strip().splitlines()[-1:]
    res = json.loads(p.stdout)
    for r in res["findings"]:
        r["row_form"] = forms[r["shape"]]
    return res["findings"], "parsed %d, unparsed %d" % (res["parsed"], len(res["unparsed"]))


def walk(root, skips, maxb):
    for d, ds, fs in os.walk(root):
        ds[:] = sorted(x for x in ds if x not in SKIPD and not x.startswith("."))
        for f in sorted(fs):
            rel = os.path.relpath(os.path.join(d, f), root).replace(os.sep, "/")
            ext = os.path.splitext(f)[1]
            if ext not in (".py", ".js", ".mjs", ".html") or f.endswith(".min.js") or f.endswith(".bundle.js"):
                continue
            if TEST.search(rel) or is_skipped(rel, skips) or os.path.getsize(os.path.join(d, f)) > maxb:
                continue
            yield rel, ext


COLS = ["lang", "path", "line", "end", "lines", "name", "shape", "entries", "keys", "leaf_share", "row_form"]


def run(root):
    s, forms = settings()
    skips = skipped(root)
    found, js = [], []
    for rel, ext in walk(root, skips, s["max_file_bytes"]):
        if ext == ".py":
            found += survey_python(os.path.join(root, rel), rel, s, forms)
        else:
            js.append([rel, "html" if ext == ".html" else "js"])
    jf, note = survey_js(js, root, s, forms)
    found += jf
    found.sort(key=lambda r: (r["path"], int(r["line"])))
    return found, note


def summary(found, note):
    by = {}
    for r in found:
        k = (r["lang"], r["shape"])
        by.setdefault(k, [0, 0])
        by[k][0] += 1
        by[k][1] += int(r["lines"])
    out = ["javascript: " + note]
    for (lang, shape), (n, ln) in sorted(by.items(), key=lambda kv: -kv[1][1]):
        out.append("%-4s %-12s %4d findings %6d lines" % (lang, shape, n, ln))
    out.append("total %d findings, %d lines" % (len(found), sum(int(r["lines"]) for r in found)))
    return "\n".join(out)


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--root", default=os.path.abspath(os.path.join(HERE, "..", "..")))
    ap.add_argument("--out", help="write the findings CSV here (default stdout)")
    ap.add_argument("--summary", action="store_true", help="print totals by language and shape to stderr")
    a = ap.parse_args(argv)
    found, note = run(a.root)
    f = open(a.out, "w", newline="", encoding="utf-8") if a.out else sys.stdout
    w = csv.DictWriter(f, fieldnames=COLS, lineterminator="\n")
    w.writeheader()
    w.writerows(found)
    if a.out:
        f.close()
    if a.summary:
        print(summary(found, note), file=sys.stderr)
    return 0


if __name__ == "__main__":
    sys.exit(main())
