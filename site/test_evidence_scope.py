#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
# DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
"""Checks for site/evidence_scope.csv, the paths whose changes do not make the site's figures stale.

A row is only honest while nothing under test loads the file it names. So for every file a row matches:
  - no other code file under semantic-layer/ or kernel/ names it in a line that opens, reads, requires or imports;
  - it is not one of the commands site/evidence.py runs.
And the gate itself is exercised in a scratch repository: a change to a listed path is not stale, a change to any
other path under semantic-layer/ or kernel/ is, and so is evidence from a commit that is not in the checkout.

Run from the repository root:   python3 site/test_evidence_scope.py
"""
import os
import re
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)
import build_site   # noqa: E402
import evidence     # noqa: E402

n, failed = 0, []


def check(name, cond, extra=""):
    global n
    n += 1
    if not cond:
        failed.append(name)
        print("FAIL", name, extra)


def git(*a, cwd=ROOT):
    return subprocess.run(["git", *a], cwd=cwd, capture_output=True, text=True)


rows = build_site.scope()
check("the scope file lists at least one path and every row gives a reason",
      rows and all(r.strip() for r in open(os.path.join(HERE, "evidence_scope.csv"), encoding="utf-8").read().splitlines()[1:]))
check("every row is under semantic-layer/ or kernel/", all(r.startswith(("semantic-layer/", "kernel/")) for r in rows), rows)

files = git("ls-files", "semantic-layer", "kernel").stdout.split()
listed = [f for f in git("ls-files", "--", *[":(glob)" + r for r in rows]).stdout.split()]
check("each row matches at least one tracked file", all(git("ls-files", "--", ":(glob)" + r).stdout.strip() for r in rows),
      [r for r in rows if not git("ls-files", "--", ":(glob)" + r).stdout.strip()])
check("no listed file is a test, a rule-break suite, a page source or a builder",
      not [f for f in listed if re.search(r"(^|/)(test_|mutations|embed\.py|.*_bridge\.py|.*app\.html|studio\.html)", f)], listed)

LOADS = re.compile(r"\b(open|read_text|readFileSync|require|import|execFile|spawn|subprocess|src=|href=)\b")
code = [f for f in files if f not in listed and f.endswith((".py", ".js", ".html", ".yml", ".json")) and os.path.getsize(os.path.join(ROOT, f)) < 3_000_000]
hits = []
names = {os.path.basename(f) for f in listed if os.path.basename(f) != "README.md"}
for f in code:
    try:
        for i, line in enumerate(open(os.path.join(ROOT, f), encoding="utf-8", errors="replace"), 1):
            if len(line) > 4000 or not LOADS.search(line):
                continue
            readme = [m.lstrip("./") for m in re.findall(r"[\w./-]*README\.md", line)]   # a README named with its folder
            if any(nm in line for nm in names) or any(m == "README.md" or any(x.endswith("/" + m) or x == m for x in listed) for m in readme):
                hits.append(f"{f}:{i}: {line.strip()[:120]}")
    except OSError:
        pass
check("nothing under test opens, reads, requires or imports a listed file", not hits, hits[:8])

cmds = [" ".join(c) for _, _, c in evidence.SUITES]
check("no listed file is a command the evidence run executes",
      not [f for f in listed if any(os.path.basename(f) in c for c in cmds)])

# the gate, in a scratch repository
with tempfile.TemporaryDirectory() as d:
    def g(*a):
        return subprocess.run(["git", "-c", "user.name=t", "-c", "user.email=t@example.invalid", "-c", "commit.gpgsign=false", *a],
                              cwd=d, capture_output=True, text=True)
    def put(path, text):
        os.makedirs(os.path.dirname(os.path.join(d, path)), exist_ok=True)
        open(os.path.join(d, path), "w").write(text)
    g("init", "-q")
    for p in ["semantic-layer/ux/app.html", "semantic-layer/ux/record/record_x.js", "semantic-layer/ux/record/capture.js",
              "semantic-layer/ux/adapt/README.md", "kernel/README.md", "kernel/derpybase_mini.py", "docs/x.md"]:
        put(p, "one\n")
    g("add", "-A"); g("commit", "-q", "-m", "base")
    base = g("rev-parse", "HEAD").stdout.strip()
    saved, build_site.ROOT = build_site.ROOT, d
    scope_rows = rows
    build_site.scope = lambda: scope_rows
    try:
        def after(path):
            g("checkout", "-q", base); g("checkout", "-q", "-B", "t")
            put(path, "two\n"); g("add", "-A"); g("commit", "-q", "-m", "change")
            return build_site.stale({"commit": base})
        check("nothing changed: not stale", not build_site.stale({"commit": base}))
        check("a path outside semantic-layer/ and kernel/ changed: not stale", not after("docs/x.md"))
        check("a clip recorder changed: not stale", not after("semantic-layer/ux/record/record_x.js"))
        check("a README under semantic-layer/ changed: not stale", not after("semantic-layer/ux/adapt/README.md"))
        # kernel/README.md is read by test_semantic_layer.py (t79 doc counts), so a change to it can change a result
        check("kernel/README.md changed: stale (a suite reads it)", after("kernel/README.md"))
        check("a page source changed: stale", after("semantic-layer/ux/app.html"))
        check("the recorders' shared kit, which is not listed, changed: stale", after("semantic-layer/ux/record/capture.js"))
        check("kernel code changed: stale", after("kernel/derpybase_mini.py"))
        check("a new file beside a recorder that is not a recorder: stale", after("semantic-layer/ux/record/hybrid-data.js"))
        check("evidence from a commit that is not in the checkout: stale", build_site.stale({"commit": "0" * 40}))
    finally:
        build_site.ROOT = saved

print(f"{n - len(failed)}/{n} evidence scope checks passed")
sys.exit(1 if failed else 0)
