import subprocess, shutil, sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
M = [
 ("dbconnect.py", 'hit = _WRITE.search(bare)', 'hit = None'),
 ("dbconnect.py", 'if ";" in bare:', 'if False:'),
 ("dbconnect.py", '"file:%s?mode=ro"', '"file:%s?mode=rw"'),
 ("dbconnect.py", 'PGOPTIONS="-c default_transaction_read_only=on"', 'PGOPTIONS=""'),
 ("dbconnect.py", 'keep = [v for v in vals if int(v["n"]) >= small_cell]', 'keep = list(vals)'),
 ("dbconnect.py", 'while keep and 0 < rest < small_cell:', 'while False:'),
 ("dbconnect.py", 'if 0 < n < small_cell:\n            add(t, c, "suppressed"', 'if False:\n            add(t, c, "suppressed"'),
 ("dbconnect.py", 'if k >= small_cell:', 'if True:'),
 ("dbconnect.py", 'if is_identifier(cat, t, c["name"]) and not keys:', 'if False:'),
 ("dbconnect.py", 'hit = _WRITE.search(bare) or _DENY_FN.search(bare)', 'hit = _WRITE.search(bare)'),
 ("dbconnect.py", 'pw = (q.pop("password", [None]) or [None])[0] or pw', 'pw = (q.get("password", [None]) or [None])[0] or pw'),
 ("dbconnect.py", 'q = [(k, v) for k, v in urllib.parse.parse_qsl(u.query) if k.lower() not in _SECRET_KEYS]', 'q = urllib.parse.parse_qsl(u.query)'),
 ("blend.py", 'return r["status"] == "approved" or (include_proposed and r["status"] == "proposed")', 'return True'),
 ("blend.py", 'set_state(subject, True, "column %s is not in the database" % name)', 'pass'),
 ("blend.py", 'set_state(subject, True, "type changed from %s to %s" % (want["value"], have))', 'pass'),
 ("blend.py", 'return bool(r and usable(r, include_proposed) and r["value"] == "non-additive")', 'return False'),
 ("blend.py", 'if dt and len(same) == 1 and len(olds) == 1:', 'if False:'),
 ("blend.py", 'f = re.sub(r"\\b%s\\.%s(\\s*\\))" % (re.escape(tn), re.escape(old)), "%s.%s\\\\1" % (tn, new), f)', 'pass'),
 ("blend.py", 'if m:      # accepting', 'if False:      # accepting'),
 ("blend.py", 'groups = list(groups) + [None]', 'pass'),
 ("blend.py", 'if col.get("summarize") not in (None, "none") and add == "non-additive":', 'if False:'),
 ("blend.py", 'missing = [m for m in formula_refs(f)[2] if m not in names]', 'missing = []'),
 ("blend.py", 'out.append(row(subject, "_state", "approved", "catalog", "approved", "back in the database: " + why, t0))', 'pass'),
 ("blend.py", 'if NON_ADDITIVE.search(c["name"]):', 'if False:'),
 ("blend.py", '"sslmode": dbfacts.get("sslmode") or "", "username": ""', '"sslmode": dbfacts.get("sslmode") or "", "username": dbfacts.get("user") or "postgres"'),
 ("blend.py", 'desc = (desc + "\\n" if desc else "") + "Database comment: " + t["comment"]', 'pass'),
 ("blend.py", 'col["description"] = (col.get("description") + "\\n" if col.get("description") else "") + "Database comment: " + c["comment"]', 'pass'),
 ("blend.py", 'return {g: (None if a.get(g) is None or not c.get(g) else a[g] / c[g]) for g in set(a) | set(c)}', 'return {g: (a.get(g) or 0) / (c.get(g) or 1) for g in set(a) | set(c)}'),
 ("blend.py", 'if "declared_fk" not in cur.get(s, {}):', 'if True:'),
 ("blend.py", 'lay.set("dim-ordering", "ordinal")', 'pass'),
 ("blend.py", 'it["columns"].sort(key=lambda c, tn=tn: order_of[(tn, "c", c["name"])])', 'pass'),
 ("blend.py", 'ET.SubElement(f, "folder-item", {"name": DRILLPATH_ITEM % hn, "type": "drillpath"})', 'pass'),
 ("blend.py", '            fk["hidden"] = True', '            pass'),
 ("blend.py", 'folders = sorted(fc.findall("folder"), key=first)', 'folders = fc.findall("folder")'),
 ("blend.py", '        b.tableau_split = one_part if on else _KERNEL_SPLIT', '        b.tableau_split = one_part'),
 ("blend.py", '        finally:\n            b.tableau_split = prev', '        finally:\n            pass'),
 ("blend.py", '    part["tables"] = [t for t in part["tables"] if t["name"] in keep]', '    pass'),
 ("blend.py", '        items = [i for i in items if i["item"] != "model shape"]', '        pass'),
 ("blend.py", '    if part.get("_multi_fact"):\n        _inline_calcs(root)', '    if False:\n        _inline_calcs(root)'),
 ("blend.py", '                    if u["name"] in m["_shared"]:\n                        continue', '                    if False:\n                        continue'),
 ("blend.py", '            shared = set.intersection(*(_reach(part, f) for f in fs)) - fs', '            shared = set.union(*(_reach(part, f) for f in fs)) - fs'),
 ("blend.py", '                if "_shared" not in m:\n                    continue', '                if False:\n                    continue'),
 ("blend.py", '                os.remove(os.path.join(out, name))', '                pass'),
]
suite = [sys.executable, "-m", "unittest", "test_blend"]
baseline = subprocess.run(suite, cwd=HERE, capture_output=True, text=True)
if baseline.returncode or "skipped=" in baseline.stderr or "Ran 0 tests" in baseline.stderr:
    sys.exit("Refusing to score mutations without a complete green baseline.\n" + baseline.stderr)
caught = 0
for f, old, new in M:
    f = str(HERE / f)
    src = open(f, encoding="utf-8").read()
    assert src.count(old) == 1, (f, old)
    shutil.copy(f, f + ".bak")
    try:
        with open(f, "w", encoding="utf-8") as dest:
            dest.write(src.replace(old, new))
        r = subprocess.run(suite, cwd=HERE, capture_output=True, text=True)
    finally:
        shutil.move(f + ".bak", f)
    ok = r.returncode != 0
    caught += ok
    print("CAUGHT " if ok else "MISSED ", f, old[:70])
print("%d of %d mutations caught" % (caught, len(M)))
