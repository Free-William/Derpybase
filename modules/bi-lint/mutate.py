# SPDX-License-Identifier: Apache-2.0
# DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
"""Deliberate breaks of lint.py: each must make test_lint fail."""
import shutil
import subprocess
import sys

M = [
 ("lint.py", '        f = re.sub(r"\\{\\s*(FIXED|INCLUDE|EXCLUDE)\\b[^{}]*\\}", "[lod]", f, flags=re.I)', '        break'),
 ("lint.py", 'if not re.match(r"(\\d+(\\.\\d+)?|\\.\\d+)\\s*($|[)+\\-*/,\\s])", rest):', 'if True:'),
 ("lint.py", 'f = re.sub(r"//[^\\n]*", "", formula or "")', 'f = formula or ""'),
 ("lint.py", "if c and der in (\"Sum\", \"Avg\") and row_ratio(_expand(c[\"formula\"], dsn, cs)):", "if c and der in (\"Sum\",) and row_ratio(_expand(c[\"formula\"], dsn, cs)):"),
 ("lint.py", 'if der == "CountD" and tc is not None and tc.get("type") == "PctTotal":', 'if tc is not None and tc.get("type") == "PctTotal":'),
 ("lint.py", 'if marks & {"Bar", "Area"}:', 'if True:'),
 ("lint.py", 'if lo > 0 and f and f in shelves:', 'if f and f in shelves:'),
 ("lint.py", 'return "(%s)" % _expand(c["formula"], dsn, cs, depth + 1) if c else m.group(0)', 'return m.group(0)'),
 ("lint.py", 'if not on_view:\n                continue', 'if False:\n                continue'),
 ("lint.py", 'return tag.rsplit("...", 1)[-1] if tag.startswith("_.fcp.") else tag', 'return tag'),
 ("lint.py", 'return 1 if n else 0', 'return 0'),
]
caught = 0
for f, old, new in M:
    src = open(f).read()
    assert src.count(old) == 1, (f, old)
    shutil.copy(f, f + ".bak")
    open(f, "w").write(src.replace(old, new))
    try:
        r = subprocess.run([sys.executable, "-m", "unittest", "test_lint"], capture_output=True, text=True)
    finally:
        shutil.move(f + ".bak", f)
    ok = r.returncode != 0
    caught += ok
    print("CAUGHT " if ok else "MISSED ", old[:80].replace("\n", " "))
print("%d of %d mutations caught" % (caught, len(M)))
sys.exit(0 if caught == len(M) else 1)
