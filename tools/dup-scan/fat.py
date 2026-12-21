#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
# DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
"""Where do we get fat? One row per part outside the kernel: how much of it is code and how much is rows, how many of
its files the copy check flags, and what its manifest says it needs from outside.

  python tools/dup-scan/fat.py [--root DIR] > fat.csv

Columns: part, kind (from module.csv when there is one), needs, code_lines (non-blank lines of Python, JavaScript,
HTML script and CSS that someone wrote, built pages and tests left out), test_lines, row_lines (non-blank lines of
CSV/TSV rows, headers left out), rows_per_100_code (row_lines / code_lines x 100), data_in_code_lines (an estimate:
code lines holding only literals, such as strings, numbers, brackets and keys, which is data written as code), copies (keys check.py counts for the
part: patterns, identical files, same functions), biggest (its largest hand-written code file and its lines).
A part is a folder under modules/ or apps/, or a top-level folder (semantic-layer/ux sub-folders count separately).
Standard library only.
"""
import argparse
import csv
import re
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import check  # noqa: E402

CODE = (".py", ".js", ".mjs", ".html", ".css", ".ts")
STR = re.compile(r'"(?:[^"\\]|\\.)*"|\'(?:[^\'\\]|\\.)*\'|`[^`]*`')
LITERAL_ONLY = re.compile(r"^[\s\[\]{}(),:0-9.\-+eE\"'`]*$")


def literal_line(ln):
    """A line that is only data written as code: strings, numbers, brackets and keys, with no logic in it."""
    if not re.search(r"[\"'`0-9]", ln):
        return False
    bare = STR.sub('""', ln.strip())
    if re.search(r"\b(return|if|for|while|const|let|var|def|function|lambda|import|class|true|false|null|None)\b|=", bare):
        return False
    bare = re.sub(r"\b[A-Za-z_]\w*\s*:", "", bare)          # object keys
    return bool(LITERAL_ONLY.match(bare)) and len(bare) > 3
ROWS = (".csv", ".tsv")


import os as _os, sys as _sys  # Derpish fork (make_fork.py)
_dhome = [_d for _d in (_os.path.join(_os.path.dirname(_os.path.abspath(__file__)), "..", "..", "modules", "derpish", "findings", "fork-repo"), _os.environ.get("DERPISH_FORK_HOME", "")) if _d and _os.path.isfile(_os.path.join(_d, "dfork.py"))]
if _dhome or _os.environ.get("DERPISH_FORK_STRICT"):
    _sys.path.insert(0, _dhome[0] if _dhome else "")
    import dfork as _dfork
else:
    class _dfork:
        said = staticmethod(lambda program, scope: (lambda f: f))
@_dfork.said("part_of()", "code/fork/tools/dup-scan/fat")
def part_of(path):
    p = path.split("/")
    if p[0] in ("modules", "apps") and len(p) > 2:
        return "/".join(p[:2])
    if p[:2] == ["semantic-layer", "ux"] and len(p) > 3:
        return "/".join(p[:3])
    if len(p) > 1:
        return p[0] if p[0] != "semantic-layer" else "/".join(p[:2])
    return None


def lines(root, path):
    try:
        with open(os.path.join(root, path), encoding="utf-8", errors="replace") as f:
            return [ln for ln in f if ln.strip()]
    except OSError:
        return []


def manifest(root, part):
    p = os.path.join(root, part, "module.csv")
    if not os.path.exists(p):
        return {}
    return {r["key"]: r["value"] for r in check.read_csv(p)}


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--root", default=os.path.dirname(os.path.dirname(HERE)))
    a = ap.parse_args(argv)
    root = a.root
    paths = check.tracked(root)
    skips = [r["path"] for r in check.rows(root, "skip.csv")]
    outputs = {g["output"] for g in check.rows(root, "generated.csv")}
    found, _ = check.scan(root)
    stats = {}
    for p in paths:
        part = part_of(p)
        if not part or check.skipped(p, skips) or check.built(p) or p in outputs or p.startswith(("docs/", "data/", "site/evidence")):
            continue
        s = stats.setdefault(part, {"code": 0, "test": 0, "rows": 0, "lit": 0, "big": ("", 0)})
        if p.endswith(CODE):
            ls = lines(root, p)
            n = len(ls)
            if n > 3000 and p.endswith(".html"):
                continue                       # a page holding its data inline: counted as neither
            if check.TESTISH.search(p):
                s["test"] += n
            else:
                s["code"] += n
                s["lit"] += sum(1 for ln in ls if literal_line(ln))
                if n > s["big"][1]:
                    s["big"] = (p, n)
        elif p.endswith(ROWS):
            s["rows"] += max(0, len(lines(root, p)) - 1)
    copies = {}
    for (c, key) in found:
        path = key.split("::", 1)[1] if c == "P" else key.split("::", 1)[0]
        part = part_of(path)
        if part:
            copies[part] = copies.get(part, 0) + 1
    w = csv.writer(sys.stdout, lineterminator="\n")
    w.writerow(("part", "kind", "needs", "code_lines", "test_lines", "row_lines", "rows_per_100_code", "data_in_code_lines", "copies", "biggest"))
    for part, s in sorted(stats.items(), key=lambda kv: -kv[1]["code"]):
        if s["code"] + s["rows"] < 50:
            continue
        m = manifest(root, part)
        ratio = round(100 * s["rows"] / s["code"]) if s["code"] else ""
        big = "%s (%d)" % (s["big"][0].split("/")[-1], s["big"][1]) if s["big"][0] else ""
        w.writerow((part, m.get("kind", ""), m.get("needs", ""), s["code"], s["test"], s["rows"], ratio, s["lit"], copies.get(part, 0), big))
    return 0


if __name__ == "__main__":
    sys.exit(main())
