import subprocess, shutil, sys
M = [
 ("dbconnect.py", 'hit = _WRITE.search(bare)', 'hit = None'),
 ("dbconnect.py", 'if ";" in bare:', 'if False:'),
 ("dbconnect.py", '"file:%s?mode=ro"', '"file:%s?mode=rw"'),
 ("dbconnect.py", 'PGOPTIONS="-c default_transaction_read_only=on"', 'PGOPTIONS=""'),
 ("dbconnect.py", 'if int(v["n"]) >= small_cell:', 'if True:'),
 ("dbconnect.py", 'if k >= small_cell:', 'if True:'),
 ("dbconnect.py", 'if ident and not keys:', 'if False:'),
 ("dbconnect.py", 'return urllib.parse.urlunsplit((u.scheme, netloc, u.path, u.query, ""))', 'return url'),
 ("blend.py", 'return r["status"] == "approved" or (include_proposed and r["status"] == "proposed")', 'return True'),
 ("blend.py", 'set_state(subject, True, "column %s is not in the database" % name)', 'pass'),
 ("blend.py", 'set_state(subject, True, "type changed from %s to %s" % (want["value"], have))', 'pass'),
 ("blend.py", 'and (cur.get("column:%s.%s" % c, {}).get("additivity") or {}).get("value") == "non-additive"]', 'and False]'),
 ("blend.py", 'if col.get("summarize") not in (None, "none") and add == "non-additive":', 'if False:'),
 ("blend.py", 'missing = [m for m in formula_refs(f)[2] if m not in names]', 'missing = []'),
 ("blend.py", 'out.append(row(subject, "_state", "approved", "catalog", "approved", "back in the database: " + why, t0))', 'pass'),
 ("blend.py", 'if NON_ADDITIVE.search(c["name"]):', 'if False:'),
 ("blend.py", '"sslmode": "", "username": ""', '"sslmode": "", "username": dbfacts.get("user") or "postgres"'),
 ("blend.py", 'desc = (desc + "\\n" if desc else "") + "Database comment: " + t["comment"]', 'pass'),
 ("blend.py", 'col["description"] = (col.get("description") + "\\n" if col.get("description") else "") + "Database comment: " + c["comment"]', 'pass'),
 ("blend.py", 'return {g: (None if a.get(g) is None or not c.get(g) else a[g] / c[g]) for g in set(a) | set(c)}', 'return {g: (a.get(g) or 0) / (c.get(g) or 1) for g in set(a) | set(c)}'),
 ("blend.py", 'if "declared_fk" not in cur.get(s, {}):', 'if True:'),
]
caught = 0
for f, old, new in M:
    src = open(f).read()
    assert src.count(old) == 1, (f, old)
    shutil.copy(f, f + ".bak")
    open(f, "w").write(src.replace(old, new))
    r = subprocess.run([sys.executable, "-m", "unittest", "test_blend"], capture_output=True, text=True)
    shutil.move(f + ".bak", f)
    ok = r.returncode != 0
    caught += ok
    print("CAUGHT " if ok else "MISSED ", f, old[:70])
print("%d of %d mutations caught" % (caught, len(M)))
