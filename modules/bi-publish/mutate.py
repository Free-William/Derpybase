# SPDX-License-Identifier: Apache-2.0
# DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
"""Deliberate breaks of publish_tableau.py: each must make test_publish_tableau fail."""
import shutil
import subprocess
import sys

M = [
 ("publish_tableau.py", 'out = sorted(out, key=lambda p: (p["kind"] != "datasource", p["file"]))', 'pass'),
 ("publish_tableau.py", 'stem = stem.replace(" - open me in Tableau", "")', 'pass'),
 ("publish_tableau.py", 'return root.get("caption") or (fn if fn and not fn.startswith("federated.") else "") or stem', 'return fn or stem'),
 ("publish_tableau.py", 'if size > MAX_SINGLE:', 'if False:'),
 ("publish_tableau.py", 'if ext not in KINDS:', 'if False:'),
 ("publish_tableau.py", '        c.sign_out()', '        pass'),
 ("publish_tableau.py", '        if len(hits) != 1:', '        if not hits:'),
 ("publish_tableau.py", 'if proj is not None and proj.get("id") and proj.get("id") != project_id:', 'if False:'),
 ("publish_tableau.py", '"true" if p["overwrite"] else "false"', '"true"'),
 ("publish_tableau.py", 'if embed:\n            cred =', 'if True:\n            embed = embed or ("", "")\n            cred ='),
 ("publish_tableau.py", 'if not name or not secret:', 'if False:'),
 ("publish_tableau.py", 'if dry_run:\n        return rec', 'if False:\n        return rec'),
 ("publish_tableau.py", 'return (s or "").replace("&", "&amp;").replace(\'"\', "&quot;")', 'return (s or "").replace("&", "&amp;")'),
 ("publish_tableau.py", 'if not server.lower().startswith("https://") and not allow_insecure:', 'if False:'),
 ("publish_tableau.py", 'if embed_user and any(p["kind"] == "workbook" for p in steps):', 'if False:'),
 ("publish_tableau.py", 'if el is not None and el.text and _v(el.text.strip()) < _v(self.api):', 'if False:'),
 ("publish_tableau.py", 'if len(out) >= total or page > 100:', 'if True:'),
 ("publish_tableau.py", 'hits = [p for p in ps if p["name"] == name and any(p["parent"] == h["id"] for h in hits)]', 'hits = [p for p in ps if p["name"] == name]'),
 ("publish_tableau.py", 'e.receipt = rec ', 'e.receipt = None '),
 ("publish_tableau.py", 'if p["kind"] == "workbook" and embeds_own_connection(p["file"]):', 'if False:'),
 ("publish_tableau.py", "payload = '<tsRequest><datasource name=\"%s\">%s<project id=\"%s\" /></datasource></tsRequest>' % (", "payload = '<tsRequest><datasource name=\"%s\" description=\"x\">%s<project id=\"%s\" /></datasource></tsRequest>' % ("),
]
caught = 0
for f, old, new in M:
    src = open(f).read()
    assert src.count(old) == 1, (f, old)
    shutil.copy(f, f + ".bak")
    open(f, "w").write(src.replace(old, new))
    try:
        r = subprocess.run([sys.executable, "-m", "unittest", "test_publish_tableau"], capture_output=True, text=True)
    finally:
        shutil.move(f + ".bak", f)
    ok = r.returncode != 0
    caught += ok
    print("CAUGHT " if ok else "MISSED ", old[:80].replace("\n", " "))
print("%d of %d mutations caught" % (caught, len(M)))
sys.exit(0 if caught == len(M) else 1)
