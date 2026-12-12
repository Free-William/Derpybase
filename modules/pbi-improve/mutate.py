# SPDX-License-Identifier: Apache-2.0
# DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
"""Deliberate breaks of pbi_improve.py: each must make test_pbi_improve fail. Run with DERPY_TOMCHECK set so
Microsoft's TOM counts too."""
import shutil
import subprocess
import sys

M = [
 ("pbi_improve.py", 'm = re.match(r"([^\\s=.]+)(.*)$", rest)', 'm = re.match(r"([^\\s=]+)(.*)$", rest)'),
 ("pbi_improve.py", 'while k >= 0 and lines[k].startswith("\\t" * d + "///") and _depth(lines[k]) == d:', 'while False:'),
 ("pbi_improve.py", 'while j < n and lines[j].strip() != "```":', 'while j < n and lines[j].strip() != "```" and False:'),
 ("pbi_improve.py", 'return {r["from"] for r in inv["relationships"] if r["to"][0] not in auto}', 'return {r["from"] for r in inv["relationships"]}'),
 ("pbi_improve.py", 'if f["summarize"] not in (None, "none") and KEYISH.search(f["name"]):', 'if False:'),
 ("pbi_improve.py", 'if desc and not f["description"]:\n                    add(s, "description", desc, "ours", "from', 'if desc:\n                    add(s, "description", desc, "ours", "from'),
 ("pbi_improve.py", 'and (t["name"], f["name"]) not in inv["used"]:', ':'),
 ("pbi_improve.py", 'if r["status"] == "proposed" and (origin is None or r["origin"] == origin) and KINDS.get(a) in kinds]', 'if r["status"] == "proposed" and (origin is None or r["origin"] == origin)]'),
 ("pbi_improve.py", 'return (v, None) if v in SUMMARIZE else', 'return (v, None) if True else'),
 ("pbi_improve.py", 'return None, "hidden takes true or false, not %r" % v', 'return v, None'),
 ("pbi_improve.py", 'if have["levels"] != v:', 'if False:'),
 ("pbi_improve.py", 'if tgt is None or v == name:', 'if False:'),
 ("pbi_improve.py", 'if kind == "measure" and a in ("summarize", "sort_by"):', 'if False:'),
 ("pbi_improve.py", 'ops.append((ann["decl"], "replace", re.sub(r"=\\s*\\w+\\s*$", "= User", lines[ann["decl"]])))', 'pass'),
 ("pbi_improve.py", 'ops.append((idx, "delete", None) if line is None else (idx, "replace", line))', 'ops.append((idx, "replace", line or lines[idx]))'),
 ("pbi_improve.py", 'ops.append((o["desc_from"], "replace_range", (o["decl"], _desc_block(v, d))))', 'ops.append((o["decl"], "insert", _desc_block(v, d)))'),
 ("pbi_improve.py", 'if _sig(after) != _sig(inv):', 'if False:'),
 ("pbi_improve.py", 'if dest == root or root.startswith(dest + os.sep) or dest.startswith(root + os.sep):', 'if dest == root:'),
 ("pbi_improve.py", 'f.write((b"\\xef\\xbb\\xbf" if bom else b"") + text.replace("\\n", nl).encode("utf-8"))', 'f.write(text.encode("utf-8"))'),
 ("pbi_improve.py", 'if a == "suggested_name":', 'if False:'),
 ("pbi_improve.py", '    for t in inv["tables"]:\n        if t["auto_date"]:\n            continue\n        out.append(blend.row(subject("table"', '    for t in inv["tables"]:\n        if False:\n            continue\n        out.append(blend.row(subject("table"'),
 ("pbi_improve.py", 'if (f.get(a) or (False if a == "hidden" else None)) == v:\n                continue', 'if False:\n                continue'),
 ("pbi_improve.py", 'if f["expr"] and bilint.dax_row_ratio(f["expr"], path=rules_path) and not f["description"]:', 'if False:'),
 ("pbi_improve.py", 'if f["expr"] and bilint.dax_row_ratio(f["expr"], path=rules_path):', 'if False:'),
 ("pbi_improve.py", 'if os.listdir(dest) and not ours:', 'if False:'),
 ("pbi_improve.py", 'shutil.rmtree(dest, ignore_errors=True)      # never leave', 'pass      # never leave'),
 ("pbi_improve.py", 'return not (a and b_ and a != b_)', 'return True'),
 ("pbi_improve.py", 'if len(im) == 1 and not re.search(', 'if len(im) == 1 and True or re.search('),
 ("pbi_improve.py", '        if _THEIRS_ONLY.match(line):\n            continue', '        pass'),
 ("pbi_improve.py", '            src = mine            # a column', '            src = ((ours or {}).get("sums", {}).get((t["db_table"], f.get("source_column") or f["name"])) if same and f["summarize"] not in (None, "none") else None) or mine  # a column'),
 ("pbi_improve.py", 'return None              # "Allowed to Billed"', 'pass              # "Allowed to Billed"'),
 ("pbi_improve.py", 'elif not have and not (attrs.get("levels")', 'elif False and not (attrs.get("levels")'),
 ("pbi_improve.py", 'v = v.replace("\\r\\n", "\\n").replace("\\r", "\\n")', 'pass'),
 ("pbi_improve.py", 'i = expr_end if expr_end > i + 1 else i + 1', 'i += 1'),
]
caught = 0
for f, old, new in M:
    src = open(f).read()
    assert src.count(old) == 1, (f, old)
    shutil.copy(f, f + ".bak")
    open(f, "w").write(src.replace(old, new))
    try:
        r = subprocess.run([sys.executable, "-m", "unittest", "test_pbi_improve"], capture_output=True, text=True)
    finally:
        shutil.move(f + ".bak", f)
    ok = r.returncode != 0
    caught += ok
    print("CAUGHT " if ok else "MISSED ", old[:80].replace("\n", " "))
print("%d of %d mutations caught" % (caught, len(M)))
sys.exit(0 if caught == len(M) else 1)
