# SPDX-License-Identifier: Apache-2.0
# DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
"""Deliberate breaks of lint.py: each must make test_lint fail."""
import shutil
import subprocess
import sys

M = [
 ("lint.py", '        f = re.sub(r"\\{\\s*(FIXED|INCLUDE|EXCLUDE)\\b[^{}]*\\}", "[lod]", f, flags=re.I)', '        break'),
 ("lint.py", '        if _constant(op):\n            continue', '        pass'),
 ("lint.py", 'f = re.sub(r"//[^\\n]*|/\\*.*?\\*/", "", formula or "", flags=re.S)', 'f = formula or ""'),
 ("lint.py", 'if c and der in ("Sum", "Avg") and row_ratio(', 'if c and der in ("Sum",) and row_ratio('),
 ("lint.py", 'if der == "CountD" and tc is not None and tc.get("type") == "PctTotal" and part_whole:', 'if tc is not None and tc.get("type") == "PctTotal" and part_whole:'),
 ("lint.py", 'if marks & {"Bar", "Area"}:', 'if True:'),
 ("lint.py", '            if lo > 0:', '            if True:'),
 ("lint.py", 'return "(%s)" % _expand(c["formula"], dsn, cs, depth + 1) if c else m.group(0)', 'return m.group(0)'),
 ("lint.py", 'if not on_view:\n                continue', 'if False:\n                continue'),
 ("lint.py", 'return tag.rsplit("...", 1)[-1] if tag.startswith("_.fcp.") else tag', 'return tag'),
 ("lint.py", 'return 1 if n else 0', 'return 0'),
 ("lint.py", 'if fields and all(x in dims or x.lower() == "[parameters]" for x in fields):', 'if False:'),
 ("lint.py", 'if fields and CONVERT.search(label) and "[lod]" not in op:', 'if False:'),
 ("lint.py", 'if rest[:1] in "-+" and rest[:1]:', 'if False:'),
 ("lint.py", '                marks.add("Bar")', '                pass'),
 ("lint.py", 'and not DATE_PART.search(b_):', ':'),
 ("lint.py", 'if e.get("scale") in ("log", "symlog"):', 'if False:'),
 ("lint.py", '"fixedminindependentmax", "fixedminuniformmax"):', '"fixedminindependentmax"):'),
 ("lint.py", 'part_whole = "Pie" in marks or stacked', 'part_whole = True'),
 ("lint.py", 'and not TABLE_CALC.search(_strip(ex)):', ':'),
 ("lint.py", 'if rid == "L4" and field in zero_seen:', 'if False:'),
 ("lint.py", 'r = by_key[("L1", "avg")] if rid == "L1a" else by_key[(rid, "base")]', 'r = by_key[("L1", "base")] if rid == "L1a" else by_key[(rid, "base")]'),
 ("lint.py", 'if not rows:\n        return ["rules table is empty"]', 'if False:\n        return ["rules table is empty"]'),
 ("lint.py", 'if tool and tool not in TOOLS:', 'if False:'),
 ("lint.py", 'if sev and sev not in SEVERITIES:', 'if False:'),
 ("lint.py", 'if key in seen:', 'if False:'),
 ("lint.py", 'if prev != name:', 'if False:'),
 ("lint.py", 'if missing:\n            raise ValueError', 'if False:\n            raise ValueError'),
 ("lint.py", 'return bool(pat and re.search(pat, _strip_dax(expr), re.I))', 'return bool(pat and re.search(pat, expr, re.I))'),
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
