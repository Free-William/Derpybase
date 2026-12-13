# SPDX-License-Identifier: Apache-2.0
# DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
"""Deliberate breaks of rights.py: each must make test_rights fail. Run from this folder: python mutate.py"""
import os
import shutil
import subprocess
import sys

os.chdir(os.path.dirname(os.path.abspath(__file__)))
M = [
 ('return self.settings.get("proposed_deny_counts", "yes") == "yes"', 'return False'),
 ('return self.settings.get("proposed_allow_counts", "no") == "yes"', 'return True'),
 ('if snap.setting("four_eyes") == "yes" and by in proposers:', 'if False:'),
 ('if not snap.can(by, "set_rights", "rights")["allowed"]:', 'if False:'),
 ('if e.get("kind") == "member_of" and e.get("from") == x and self._counts(e, effect) and e["to"] not in out:',
  'if e.get("kind") == "member_of" and e.get("from") == x and e["to"] not in out and x == p:'),
 ('if e.get("kind") == "reports_to" and e.get("to") == x and self._counts(e, "allow") and e["from"] not in out:',
  'if e.get("kind") == "reports_to" and e.get("to") == x and e["from"] not in out and x == p:'),
 ('if eff == "deny" and r.get("unless") and self.applies(r["unless"], p, "allow"):\n                continue\n            if r.get("op") == "held"',
  'if False:\n                continue\n            if r.get("op") == "held"'),
 ('ok = bool(allows) and not (denies and self.setting("deny_wins") != "no")', 'ok = bool(allows)'),
 ('return val is not None and val in self.entitled(p, arg)', 'return val is not None'),
 ('return val is not None and val == arg', 'return val is not None and val != arg'),
 ('rid, c = max(hits, key=lambda h: RESTRICT[h[1]["treatment"]])', 'rid, c = min(hits, key=lambda h: RESTRICT[h[1]["treatment"]])'),
 ('for lv in self.levels(p, "deny"):\n            hits = [(rid, c)', 'for lv in self.levels(p, "deny")[::-1]:\n            hits = [(rid, c)'),
 ('deny = [gid for gid, g in hits if g["effect"] == "deny"]', 'deny = []'),
 ('for depth in range(len(parts), 0, -1):', 'for depth in range(1, len(parts) + 1):'),
 ('if len(small) == 1 and len(cells) > 1:', 'if False:'),
 ('small = sorted(g for g, v in cells.items() if v["rows"] < n)', 'small = []'),
 ('out["columns"][a] = max(ts, key=lambda t: RESTRICT[t["treatment"]])', 'out["columns"][a] = ts[0]'),
 ('if all(d[ent]["visible"] for d in decisions):', 'if decisions[0][ent]["visible"]:'),
 ('return "ai_read" if snap.kind(p) == "agent" else "view"', 'return "view"'),
 ('if t in ("hide", "mask"):\n            return {"refused"', 'if t == "hide":\n            return {"refused"'),
 ('vals = [(attr, x) for x in sorted(snap.under(p))]', 'vals = [(attr, p)]'),
 ('if eff == "deny" and r.get("unless") and snap.applies(r["unless"], p, "allow"):\n                continue\n            op, attr',
  'op, attr'),
 ('lines += ["", "\\t\\tcolumnPermission %s" % columns', 'lines += ["", "\\t\\t// columnPermission %s" % columns'),
 ('if d["visible"]:\n                    row = snap.data[kind][ent]', 'if True:\n                    row = snap.data[kind][ent]'),
 ('specs = [("held", "*", expr)]', 'specs = []'),
 ('denies.append(rid)   # a rule we couldn', 'allows.append(rid)   # a rule we couldn'),
 ('if not any(t["treatment"] in ("show", "mask") for t in out["columns"].values()):', 'if False:'),
 ('for (e, a, v, appr, _o, vf, vt, _l) in k.believed(conn, known_at, valid_on=on):', 'for (e, a, v, appr, _o, vf, vt, _l) in k.believed(conn, known_at):'),
 ('return "••••" if (full or len(s) - 2 < min_hidden) else "•••" + s[-2:]', 'return "•••" + s[-2:]'),
 ('while len(small) >= 2 and sum(cells[g]["rows"] for g in small) < n:', 'while False:'),
 ('total_suppressed = (total_rows < n) or slice_diff_leak', 'total_suppressed = False'),
 ('elif eff == "deny" and self.setting("null_deny_attr") == "deny"', 'elif False'),
 ('if ok and dim_allows:\n            ok = all(dim_allows.values())', 'if ok and dim_allows:\n            ok = any(dim_allows.values())'),
 ('if pol["decision"] != "allow" or w_op not in PRED_OPS:\n                out["refused"]', 'if False:\n                out["refused"]'),
]
caught = 0
for old, new in M:
    src = open("rights.py", encoding="utf-8").read()
    assert src.count(old) == 1, old
    shutil.copy("rights.py", "rights.py.bak")
    open("rights.py", "w", encoding="utf-8").write(src.replace(old, new))
    try:
        res = subprocess.run([sys.executable, "-m", "unittest", "test_rights"], capture_output=True, text=True)
    finally:
        shutil.move("rights.py.bak", "rights.py")
    ok = res.returncode != 0
    caught += ok
    print("CAUGHT " if ok else "MISSED ", old[:90].replace("\n", " "))
print("%d of %d mutations caught" % (caught, len(M)))
sys.exit(0 if caught == len(M) else 1)
