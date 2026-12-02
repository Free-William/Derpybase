"""Deliberate breaks: each must fail test_improve. Run: python mutate.py"""
import shutil
import subprocess
import sys

M = [
 ("improve.py", 'if a not in WRITABLE:\n                    rep["refused"]', 'if False:\n                    rep["refused"]'),
 ("improve.py", 'if name not in byname:\n                    rep["held"]', 'if False:\n                    rep["held"]'),
 ("improve.py", '        if cap in caps:', '        if False:'),
 ("improve.py", '    return out\n\n\ndef save(', '    return []\n\n\ndef save('),
 ("improve.py", 'new = o["description"] + ("\\nTeam note: " + f["description"] if f["description"] else "")', 'new = o["description"]'),
 ("improve.py", 'elif f["folder"] and strip_prefix(f["folder"])[1] is not None:', 'elif False:'),
 ("improve.py", 'many, one = (fx, fy) if degree.get(fx["table"], 0) >= degree.get(fy["table"], 0) else (fy, fx)', 'many, one = (fy, fx)'),
 ("improve.py", 'and "/" in f["formula"] and not re.search(', 'and not re.search('),
 ("improve.py", 'z.writestr(n, text.encode("utf-8") if n == src["inner"] else data)', 'z.writestr(n, text.encode("utf-8") if n == src["inner"] else b"")'),
 ("improve.py", '        lay.set("dim-ordering", "ordinal")', '        pass'),
 ("improve.py", 'ET.SubElement(fe, "folder-item", {"name": it[1], "type": "drillpath"})', 'pass'),
 ("improve.py", '            if r["attr"] not in WRITABLE:\n                skipped', '            if False:\n                skipped'),
 ("improve.py", "PREFIX = re.compile(r\"^\\s*(\\d{1,3})", "PREFIX = re.compile(r\"^\\s*(\\d{1,4})"),
 ("improve.py", 'if not rep["changed"]:\n        return src["text"], rep', 'if False:\n        return src["text"], rep'),
 ("improve.py", 'pane_touched = pane_touched or (r["origin"] != "tableau" and a in ("folder", "hidden", "position"))', 'pane_touched = True'),
 ("improve.py", 'if o and o.get("value_labels") and not f["value_labels"]:', 'if False:'),
]
caught = 0
for f, old, new in M:
    src = open(f).read()
    assert src.count(old) == 1, (f, old)
    shutil.copy(f, f + ".bak")
    open(f, "w").write(src.replace(old, new))
    r = subprocess.run([sys.executable, "-m", "unittest", "test_improve"], capture_output=True, text=True)
    shutil.move(f + ".bak", f)
    ok = r.returncode != 0
    caught += ok
    print("CAUGHT " if ok else "MISSED ", f, old[:70].replace("\n", " "))
print("%d of %d mutations caught" % (caught, len(M)))
