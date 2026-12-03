# SPDX-License-Identifier: Apache-2.0
# DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
"""Deliberate breaks of pbi_blend.py: each must make test_pbi_blend fail. Run with the same environment as the tests
(DERPY_PG_URL, DERPY_TOMCHECK, DERPY_PBIR_SCHEMAS) so the live and Microsoft checks count too."""
import shutil
import subprocess
import sys

M = [
 ("pbi_blend.py", 'r"\\g<1>%s" % pmode', 'r"\\g<1>import"'),
 ("pbi_blend.py", 'return "import", "Generic ODBC sources import only', 'return mode, "Generic ODBC sources import only'),
 ("pbi_blend.py", 'if r.get("active", True):\n            continue', 'if False:\n            continue'),
 ("pbi_blend.py", 'if tabs != {ft["name"]}:', 'if False:'),
 ("pbi_blend.py", 'x["active"] = x["from_column"] == r["from_column"]', 'pass'),
 ("pbi_blend.py", 'v["label"] = labels[k]', 'pass'),
 ("pbi_blend.py", 'files["expressions.tmdl"] = parameters_tmdl(dbfacts, server)', 'pass'),
 ("pbi_blend.py", 'host = server or "%s:%s"', 'host = "%s:%s"'),
 ("pbi_blend.py", 'shutil.rmtree(os.path.join(out, d), ignore_errors=True)', 'pass'),
 ("pbi_blend.py", 'c.setdefault("derpy", {})["position"] = pos[(t["name"], "c", c["name"])]', 'pass'),
 ("pbi_blend.py", 'new = blend.drift(blend.read_rows(metadata), cat)     # step 4', 'new = []     # step 4'),
 ("pbi_blend.py", 'ir, rep = blend.build_ir(rows, cat, include_proposed=include_proposed)', 'ir, rep = blend.build_ir(rows, cat, include_proposed=True)'),
 ("pbi_blend.py", '"status": "fallback",\n                  "why": "Power BI\'s field list', '"status": "native",\n                  "why": "Power BI\'s field list'),
 ("pbi_blend.py", 'Data = Source{[Schema=%s, Item=%s]}[Data]', 'Data = Source{[Item=%s, Schema=%s]}[Data]'),
 ("pbi_blend.py", 'if mode not in MODES:', 'if False:'),
 ("pbi_blend.py", 'report = check_report(ir, witness_requests) if witness_requests else None', 'report = None'),
 ("pbi_blend.py", 'for h in rep["held"]:\n        items.append', 'for h in []:\n        items.append'),
]
caught = 0
for f, old, new in M:
    src = open(f).read()
    assert src.count(old) == 1, (f, old)
    shutil.copy(f, f + ".bak")
    open(f, "w").write(src.replace(old, new))
    try:
        r = subprocess.run([sys.executable, "-m", "unittest", "test_pbi_blend"], capture_output=True, text=True)
    finally:
        shutil.move(f + ".bak", f)
    ok = r.returncode != 0
    caught += ok
    print("CAUGHT " if ok else "MISSED ", f, old[:70].replace("\n", " "))
print("%d of %d mutations caught" % (caught, len(M)))
sys.exit(0 if caught == len(M) else 1)
