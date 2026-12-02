"""Deliberate breaks: each must fail test_improve. Run: python mutate.py"""
import shutil
import subprocess
import sys

M = [
 ("improve.py", 'if (kind == "field" and a not in WRITABLE)', 'if False and (kind == "field" and a not in WRITABLE)'),
 ("improve.py", 'if kind == "field" and name not in byname:', 'if False:'),
 ("improve.py", '        if cap in caps:', '        if False:'),
 ("improve.py", '    return out\n\n\ndef save(', '    return []\n\n\ndef save('),
 ("improve.py", 'new = o["description"] + ("\\nTeam note: " + f["description"] if f["description"] else "")', 'new = o["description"]'),
 ("improve.py", 'elif f["folder"] and strip_prefix(f["folder"])[1] is not None:', 'elif False:'),
 ("improve.py", '        many, one = (fx, fy) if dx > dy else (fy, fx)', '        many, one = (fy, fx) if dx > dy else (fx, fy)'),
 ("improve.py", '    return bool(re.search(r"/\\s*(?:\\[|\\(|[A-Za-z_]\\w*\\s*\\()", x))', '    return "/" in f["formula"]'),
 ("improve.py", "                        shutil.copyfileobj(r, w, 1 << 20)", "                        w.write(b'')"),
 ("improve.py", '        lay.set("dim-ordering", "ordinal")', '        pass'),
 ("improve.py", '            put(b.tableau_folder(w["folder"]), item, front=True)', '            pass'),
 ("improve.py", '            if r["attr"] not in WRITABLE:\n                skipped', '            if False:\n                skipped'),
 ("improve.py", 'and not UNITS.match(s[m.end():])', ''),
 ("improve.py", 'if not rep["changed"]:\n        return None, rep', 'if False:\n        return None, rep'),
 ("improve.py", 'touched = touched or (r["origin"] != "tableau" and (kind == "drill" or a in ("folder", "hidden", "position")))', 'touched = True'),
 ("improve.py", 'if o and o.get("value_labels") and not f["value_labels"]:', 'if False:'),
 # what the reviewers found
 ("improve.py", 'and KINDS.get(a) in kinds:', ':'),
 ("improve.py", 'and byname[x]["remote"] and byname[x]["remote"] == byname[y]["remote"]]', ']'),
 ("improve.py", '        if many["folder"]:\n            continue', '        pass'),
 ("improve.py", '    return tag.split("}")[-1].rsplit("...", 1)[-1]', '    return tag.split("}")[-1]'),
 ("improve.py", '"graph": "".join(_canon(g) for g in _all(ds, "object-graph")),', '"graph": _canon(ds.find("object-graph")),'),
 ("improve.py", '    return ET.canonicalize(ET.tostring(el, encoding="unicode"), strip_text=True) if el is not None else ""', '    return ET.tostring(el, encoding="unicode") if el is not None else ""'),
 ("improve.py", '        if labels and labels != f["value_labels"]:', '        if labels:'),
 ("improve.py", '            v, why = check_value(r["attr"], v)\n            if why:', '            why = None\n            if why:'),
 ("improve.py", '            v, why = check_value(a, v)\n            if why:', '            why = None\n            if why:'),
 ("improve.py", 'r.get("agg") not in ("Count", "CountD")', 'True'),
 ("improve.py", '    for ds in _datasources(ET.fromstring(text)):', '    for ds in _datasources(ET.fromstring(text))[:1]:'),
 ("improve.py", 'and ds.find("connection").get("class") == "sqlproxy"', 'and False'),
 ("improve.py", 'w.get("hidden") is True and not byname[n]["hidden"] and n in used:', 'False:'),
 ("improve.py", '    had = {fo[0] for fo in folders if fo[2]}', '    had = {fo[0] for fo in folders}'),
 ("improve.py", '        return k if k.startswith("#") and k.endswith("#") else "#%s#" % k', '        return \'"%s"\' % k'),
 ("improve.py", '        if f["user_filter"]:', '        if False:'),
 ("improve.py", '            zout.comment = zin.comment', '            pass'),
 ("improve.py", '    crlf = "\\r\\n" in text', '    crlf = False'),
 ("improve.py", '"Server matches on that name, not on the file name. ', '"'),
 ("improve.py", '        p("field:" + many["name"], "caption", "%s (%s)" % (capnow(many), many["table"]), "inferred",', '        p("field:" + many["name"], "note", "%s (%s)" % (capnow(many), many["table"]), "inferred",'),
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
