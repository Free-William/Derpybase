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
 # C93 K10/K04 (antigravity 12-27): each fail-closed fix put back the way it was
 ('return need is None or any(rule.get(f) in (None, "") for f in need)', 'return False'),
 ('if _incomplete(rule):   # no usable op', 'if False:   # no usable op'),
 ('                op = "held"\n', '                continue\n'),
 ('return FAIL_CLOSED_SETTINGS.get(name) if v is None else v', 'return v'),
 ('if small and sum(cells[g]["rows"] for g in small) < n:', 'if False:'),
 ('g["unread"] += 1   # counted', 'g["sum"] += 0.0   # counted'),
 ('ok = bool(allows) and not (denies and self.setting("deny_wins") != "no")', 'ok = bool(allows)'),
 ('return val is not None and val in self.entitled(p, arg)', 'return val is not None'),
 ('return val is not None and val == arg', 'return val is not None and val != arg'),
 ('rid, c = max(hits, key=lambda h: RESTRICT[h[1]["treatment"]])', 'rid, c = min(hits, key=lambda h: RESTRICT[h[1]["treatment"]])'),
 ('for i, lv in enumerate(allow_levels):', 'for i, lv in enumerate(allow_levels[::-1]):'),
 ('deny = sorted({gid for gid, g in hits if g["effect"] == "deny"})', 'deny = []'),
 ('allow_levels = self.levels(p, "allow")\n        res =', 'allow_levels = self.levels(p, "deny")\n        res ='),
 ('and RESTRICT[c["treatment"]] > RESTRICT[res["treatment"]]):', 'and True):'),
 ('for i in range(min(base_level + 1, len(deny_levels))):', 'for i in range(1):'),
 ('and g.get("principal") in (allow_lv if g["effect"] == "allow" else deny_lv)', 'and g.get("principal") in deny_lv'),
 ('self.ents.update(approved_ents)', 'pass'),
 ('self.settings = {e[8:]: d.get("setting") for e, d in approved_ents.items() if e.startswith("setting:")}',
  'self.settings = {e[8:]: d.get("setting") for e, d in approved_ents.items() if e.startswith("setting:") and e not in pending_ents}'),
 ('if e in approved_ents:\n                        out.append((e, approved_ents[e]))',
  'if e in approved_ents and e not in pending_ents:\n                        out.append((e, approved_ents[e]))'),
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
 ('denies.append((rid, r))   # a rule we couldn', 'allows.append((rid, r))   # a rule we couldn'),
 ('lines.append("%s by %s%s: %s" % (verb, rid, tag, r.get("why") or r.get("op")))',
  'lines.append("%s by %s%s: %s" % (verb, rid, tag, self.rules[rid].get("why") or self.rules[rid].get("op")))'),
 ('tag = "" if r["_approved"] else " (proposed)"', 'tag = ""'),
 ('if not any(t["treatment"] in ("show", "mask") for t in out["columns"].values()):', 'if False:'),
 ('for (e, a, v, appr, _o, vf, vt, _l) in k.believed(conn, known_at, valid_on=on):', 'for (e, a, v, appr, _o, vf, vt, _l) in k.believed(conn, known_at):'),
 # audit3 AG-P1-10: exports take kit()'s on-date (the total that would reveal a suppressed cell is master's C93 K10 row above)
 ('write_tableau(conn, "claim", "id", os.path.join(out_dir, "tableau"), at, on=on)', 'write_tableau(conn, "claim", "id", os.path.join(out_dir, "tableau"), at)'),
 ('write_powerbi(conn, "claim", "Claims", os.path.join(out_dir, "power-bi"), at, on=on)', 'write_powerbi(conn, "claim", "Claims", os.path.join(out_dir, "power-bi"), at)'),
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
