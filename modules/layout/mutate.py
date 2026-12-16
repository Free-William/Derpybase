#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
# DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
"""Deliberate breaks: each edits one rule row in a scratch copy of rows/ and the checks must fail.
Run: python mutate.py"""
import os
import shutil
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
BREAKS = [
    ("roles.csv", "L4,4,decimal|integer", "L4,4,integer", "decimals stop being numbers"),
    ("roles.csv", "L2,2,code,grouped", "L2,2,code,never", "grouped codes are never grouped"),
    ("priority.csv", "proposed,2,view,", "proposed,2,view|index,", "proposed columns may be indexed"),
    ("parents.csv", 'left3,"substr(value, 1, 3)"', 'left3,"substr(value, 1, 4)"', "the ICD-10 parent level is read wrong"),
    ("actions.csv", "store (attr, CAST(value AS REAL), entity)", "store (attr, value, entity)", "numbers indexed as text"),
    ("actions.csv", "any,sqlite,view,", "text,sqlite,view,", "views only for text columns"),
]
caught = 0
for f, old, new, what in BREAKS:
    with tempfile.TemporaryDirectory() as d:
        shutil.copytree(os.path.join(HERE, "rows"), os.path.join(d, "rows"))
        p = os.path.join(d, "rows", f)
        s = open(p, encoding="utf-8").read()
        assert old in s, (f, old)
        open(p, "w", encoding="utf-8").write(s.replace(old, new, 1))
        r = subprocess.run([sys.executable, os.path.join(HERE, "test_layout.py")], capture_output=True, text=True,
                           env=dict(os.environ, LAYOUT_ROWS=os.path.join(d, "rows")))
        ok = r.returncode != 0
        caught += ok
        print("%s  %s: %s" % ("caught" if ok else "MISSED", what, (r.stderr.strip().splitlines() or [""])[-1]))
print("%d/%d deliberate breaks caught" % (caught, len(BREAKS)))
sys.exit(0 if caught == len(BREAKS) else 1)
