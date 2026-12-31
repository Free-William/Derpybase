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
 ('if snap.setting("four_eyes") != "no" and by in proposers:', 'if False:'),
 # C86 master break-it (antigravity 12-31): R1, R2, R6 put back the way they were
 ('FAIL_CLOSED_SETTINGS = {"untranslated_rule": "deny_all", "four_eyes": "yes"}', 'FAIL_CLOSED_SETTINGS = {"untranslated_rule": "deny_all"}'),
 ('                    with_acct.add(v)\n', '                    pass\n'),
 ('    return n if n >= 1 else MIN_CELL_DEFAULT', '    return n'),
 ('if not snap.can(by, "set_rights", "rights")["allowed"]:', 'if False:'),
 ('if (e.get("kind") == "member_of" and e.get("from") == x and e.get("to") and self._counts(e, effect)',
  'if (e.get("kind") == "member_of" and e.get("from") == x and e.get("to") and x == p'),
 ('if (e.get("kind") == "reports_to" and e.get("to") == x and e.get("from") and self._counts(e, "allow")',
  'if (e.get("kind") == "reports_to" and e.get("to") == x and e.get("from") and x == p'),
 ('if eff == "deny" and r.get("unless") and self.applies(r["unless"], p, "allow"):\n                continue\n            if r.get("op") == "held"',
  'if False:\n                continue\n            if r.get("op") == "held"'),
 # C93 K10/K04 (antigravity 12-27): each fail-closed fix put back the way it was
 ('return need is None or any(rule.get(f) in (None, "") for f in need)', 'return False'),
 ('if _incomplete(rule):   # no usable op', 'if False:   # no usable op'),
 ('                op = "held"\n', '                continue\n'),
 ('return FAIL_CLOSED_SETTINGS.get(name) if v is None else v', 'return v'),
 ('if small and (len(small) == len(cells) or sum(cells[g]["rows"] for g in small) < n):', 'if False:'),
 ('g["unread"] += 1   # counted', 'g["sum"] += 0.0   # counted'),
 ('ok = bool(allows) and not (denies and self.setting("deny_wins") != "no")', 'ok = bool(allows)'),
 ('return val is not None and val in self.entitled(p, arg)', 'return val is not None'),
 ('return val is not None and val == arg', 'return val is not None and val != arg'),
 ('rid, c = max(hits, key=lambda h: RESTRICT[h[1]["treatment"]])', 'rid, c = min(hits, key=lambda h: RESTRICT[h[1]["treatment"]])'),
 ('for i, lv in enumerate(allow_levels):', 'for i, lv in enumerate(allow_levels[::-1]):'),
 ('deny = sorted({gid for gid, g in hits if g["effect"] == "deny"})', 'deny = []'),
 ('allow_levels = self.levels(p, "allow")\n        res =', 'allow_levels = self.levels(p, "deny")\n        res ='),
 ('if RESTRICT[c["treatment"]] > RESTRICT[res["treatment"]]:\n                        res = {',
  'if True:\n                        res = {'),
 ('for i, lv in enumerate(deny_levels):', 'for i, lv in enumerate(deny_levels[:1]):'),
 ('and g.get("principal") in (allow_lv if g["effect"] == "allow" else deny_lv)', 'and g.get("principal") in deny_lv'),
 ('self.ents.update(approved_ents)', 'pass'),
 ('self.settings = {e[8:]: d.get("setting") for e, d in approved_ents.items() if e.startswith("setting:")}',
  'self.settings = {e[8:]: d.get("setting") for e, d in approved_ents.items() if e.startswith("setting:") and e not in pending_ents}'),
 ('if e in approved_ents:\n                        out.append((e, approved_ents[e]))',
  'if e in approved_ents and e not in pending_ents:\n                        out.append((e, approved_ents[e]))'),
 ('for depth in range(len(parts), 0, -1):', 'for depth in range(1, len(parts) + 1):'),
 ('if len(small) == 1 and len(cells) > 1:', 'if False:'),
 ('small = sorted((g for g, v in cells.items() if v["rows"] < n), key=group_key)', 'small = []'),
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
 ('rows = k.believed(conn, known_at, valid_on=on)', 'rows = k.believed(conn, known_at)'),
    ('return sorted(rows, key=lambda r: (r[7], order.get((r[0], r[1], r[2], r[3], r[5], r[6], r[7]), 0)))', 'return rows'),
 ('if not entity.startswith(OWN_PREFIXES):', 'if False:'),
 # C86 round two (antigravity 12-29, on master): each fix put back the way it was
 ('if not _canonical_path(obj):', 'if False:'),
 ('if p in self.inactive:\n            return {"allowed": False, "by": ["inactive account"], "level": None}',
  'if False:\n            return {"allowed": False, "by": ["inactive account"], "level": None}'),
 ('self.inactive = with_acct - active', 'self.inactive = {e for e in with_acct}'),
 ('res = dict(max((wild[1], named[1]), key=lambda t: RESTRICT[t["treatment"]]))', 'res = dict(wild[1])'),
 ('if tb.get("named") in ("hide", "mask"):', 'if False:'),
 ('if not by_shown and small:', 'if False:'),
 ('return "•••" + v[-2:] if len(v) >= 8 else "•••"', 'return "•••" + v[-2:]'),
 ('if not any(snap.can(asker, cap, "rights")["allowed"] and now.can(asker, cap, "rights")["allowed"]\n'
  '               for cap in ("audit_rights", "set_rights")):', 'if False:'),
 # C86-A1, R3 (antigravity's master break-it, 12-31): each fix put back the way it was
 (' and now.can(asker, cap, "rights")["allowed"]\n', '\n'),
 ('if any(snap.column(p, kind, a)["treatment"] in ("show", "mask") for a in attrs):\n            out.append(p)',
  'if True:\n            out.append(p)'),
 ('for e, d in approved_ents.items():   # a proposed claim', 'for e, d in self.ents.items():   # a proposed claim'),
 ('if odd:\n        raise k.Refusal(["the Power BI filter', 'if False:\n        raise k.Refusal(["the Power BI filter'),
 ('if bad:   # names go into DAX', 'if False:   # names go into DAX'),
 ('cur["expr"].append(text)   # a continuation of the filter', 'pass'),
 ('cur["none"] = True', 'pass'),
 # IN\s*\{([^{}]+)\}$ -> (.+) went equivalent when _in_values began holding anything not plain literals (PR 122 F2):
 # the compound IN is now held twice over. These break the literal parser instead.
 ('return None   # an empty item, a trailing comma', 'break   # an empty item, a trailing comma'),
 ('m.group(1).replace(\'""\', \'"\')', 'm.group(1)'),
 ('elif m_in and _in_values(m_in.group(2)) is not None:', 'elif m_in:'),
 ('while "(suppressed %d)" % i in taken:', 'while False:'),   # PR 122 F3
 ('if PROP_RE.fullmatch(text) and _none_prop(text):\n                cur["cols"].append(col)',
  'if text.startswith("metadataPermission") and col == text:\n                cur["cols"].append(col)'),
 # PR 122 review, antigravity on derpy 12-29: each fix put back the way it was
 ('if named and (not wild or named[0] < wild[0]):', 'if named and (not wild or named[0] <= wild[0]):'),   # F03
 ('or outranked(c.get("attr"), i)):', 'or outranked(c.get("attr"), i)) or i > base_level:'),   # F04: the old cap, for proposed rules too
 ('named_t = c["treatment"]   # aggregate()', 'pass   # aggregate()'),   # P2-1 named mask
 ('d = self.approved_ents.get(p)\n        return', 'd = self.ents.get(p)\n        return'),   # F07 kind
 ('(self.approved_ents.get(p) or {}).get("login"))', '(self.ents.get(p) or {}).get("login"))'),   # F07 login
 ('depth = ws.count("\\t") + ws.count(" ") // unit', 'depth = ws.count("\\t")'),   # F06 spaces
 ('if heads != len(tables) or ', 'if False or '),   # F06 fail closed
 ('return re.sub(r"\\s+", "", text).lower() == "metadatapermission:none"',
  'return text.replace(" ", "").lower() == "metadatapermission:none"'),   # F06 tab after the colon
 ('out["cells"] = dict([(g, v) for g, v in out["cells"].items() if g not in names]\n'
  '                            + [(names[g], out["cells"][g]) for g in out["suppressed"]])',
  'out["cells"] = {names.get(g, g): v for g, v in out["cells"].items()}'),   # P2-1 order
 ('if slugs.setdefault(g, role) != role:', 'if False:'),   # P2-2
 # fold recheck (antigravity 12-29): each fix put back the way it was
 ('return named_level is not None and i > named_level\n', 'return wild_level is not None and i > wild_level\n'),
 ('if heads != len(tables) or nones != placed or strays or not _even_indent(body):', 'if heads != len(tables):'),
 ('return all(not w or set(w) == {"\\t"} or (set(w) == {" "} and len(w) % unit == 0) for w in leads)', 'return True'),
 ('if spaces and any(w and set(w) != {" "} for w in leads):', 'if False:'),   # head recheck: tabs and spaces in one role
 # PR122-F3-01 (antigravity 12-29): a continuation on the head's own depth
 ('or nones != placed or strays or not', 'or nones != placed or not'),
 ('text.split()[0] in ("member", "annotation")', 'False'),
 ('if strays is not None and not (owner == "member" and _tmdl_member_line(text)):', 'if False:'),
 ('            continue   # a comment closes nothing', '            pass   # a comment closes nothing'),
 # antigravity's ed3400c notes: anything under a member was skipped; a BOM hid the first role
 ('not (owner == "member" and _tmdl_member_line(text))', 'owner != "member"'),
 ('return PROP_RE.fullmatch(text) is not None or text.split()[0] == "annotation"', 'return True'),
 ('or text.split()[0] == "annotation"', ''),
 ('ROLE_RE.split(tmdl_text.removeprefix("\\ufeff"))', 'ROLE_RE.split(tmdl_text)'),
]
caught = 0
for old, new in M:
    src = open("rights.py", encoding="utf-8").read()
    assert src.count(old) == 1, old
    shutil.copy("rights.py", "rights.py.bak")
    open("rights.py", "w", encoding="utf-8").write(src.replace(old, new))
    try:
        res = subprocess.run([sys.executable, "-m", "unittest", "-f", "test_rights", "test_rights_c86"], capture_output=True, text=True)
    finally:
        shutil.move("rights.py.bak", "rights.py")
    ok = res.returncode != 0
    caught += ok
    print("CAUGHT " if ok else "MISSED ", old[:90].replace("\n", " "))
print("%d of %d mutations caught" % (caught, len(M)))
sys.exit(0 if caught == len(M) else 1)
