# SPDX-License-Identifier: Apache-2.0
"""Deliberate breaks: each must fail test_switchboard. Run: python mutate.py"""
import os
import shutil
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
S = "switchboard.py"
M = [
    # the file's own checks
    (S, 'if sha(data)[:12] != m.group(3):', 'if False:'),
    (S, 'if set(meta) != set(META) or meta["writer"] != m.group(1) or meta["seq"] != str(int(m.group(2))):', 'if set(meta) != set(META):'),
    (S, '        if meta["prev"] != last[1]:', '        if False:'),
    (S, '        if not rivals:', '        if True:'),
    (S, 'and m["id"] != owner and need in', 'and need in'),
    (S, '        if int(meta["seq"]) != last[0] + 1:', '        if int(meta["seq"]) > last[0] + 1 and False:'),
    (S, '        if seq <= done[0] or any(', '        if False and any('),
    # the writer gate
    (S, 'if w != root and _ents(conn).get("member:" + w, {}).get("writer") != "yes":', 'if False:'),
    # scope
    (S, '        return None if ent == "beat:" + writer else', '        return None if True else'),
    (S, '        if not ent.startswith("msg:%s/" % writer):', '        if False:'),
    (S, '            if value == "" and cur.get("owner") == me:\n                return None', '            if value == "":\n                return None'),
    (S, '                if not seen or at - parse_time(seen) > stale:', '                if True:'),
    (S, '            return "you claim only for yourself"', '            return None'),
    (S, '        if attr == "verdict" and new.get("checker", cur.get("checker")) != me:', '        if False:'),
    (S, '        if attr in ("result", "receipt", "blocked_on", "outcome") and new.get("owner", cur.get("owner")) != me:', '        if False:'),
    (S, '            if not belongs(mine, value, ents):', '            if False:'),
    (S, '        if not belongs(mine, "community:" + home, ents):', '        if False:'),
    (S, '    return community in (member.get("guilds") or "").split("|")', '    return True'),
    (S, '        if ent == "member:" + writer and attr in ("note", "name"):', '        if ent == "member:" + writer:'),
    (S, '        return "a member changes only its own name and note; our human declares members, homes and guilds"', '        return None'),
    (S, '        for r in [r for r in keep if r["entity"] in bad]:', '        for r in []:'),
    (S, '    if kind in ("holding", "persona"):', '    if kind == "holding":'),
    (S, '        if attr == "holder" and value != "community:" + home:', '        if False:'),
    # quota and play
    (S, '            if used > cap:', '            if False:'),
    (S, '    days = min(365.0, max(0.0, (at - joined) / 86400))', '    days = 0.0'),
    (S, 'csv.field_size_limit(2 ** 31 - 1)', 'pass'),
    (S, '        if ent in homes:\n            return e.get("writer") != "yes"', '        if ent in homes:\n            return True'),
    (S, '            return ent.split(":", 1)[1].split("/", 1)[0] in writers and e.get("shared") == "yes"', '            return ent.split(":", 1)[1].split("/", 1)[0] in writers'),
    (S, '                if e.get("mode") == "work":', '                if True:'),
    # claims and the loop
    (S, '        if not resting and e.get("status") == "claimed" and claim_state(f, e) == "settled":', '        if not resting and e.get("status") == "claimed":'),
    # listings and exports
    (S, '            data = open(p, "rb").read() if os.path.exists(p) else None', '            data = open(p, "rb").read() if os.path.exists(p) else b""'),
    (S, '        if ent in members and r["attr"] == "home" and r["value"] != cid:', '        if False:'),
    (S, '        if ent.startswith("holding:%s/" % home) or ent.startswith("persona:%s/" % home):\n            return e.get("shared") != "no"', '        if False:\n            return False'),
    # review fixes: work scope, bad files, imports, batch cap
    (S, '            if not ent.startswith("work:%s/" % writer):', '            if False:'),
    (S, '            return None if poster == me and (attr != "posted_by" or value == me) else \\', '            return None if True else \\'),
    (S, '            if me in (owner_now, owner_next, poster):', '            if True:'),
    (S, '        if None in r or any(v is None for v in r.values()):\n            raise ValueError("row %d', '        if False:\n            raise ValueError("row %d'),
    (S, '            safe_admit(e, meta, body)\n            drain()', '            admit(e, meta, body)\n            drain()'),
    (S, '    if talk > BATCH_MAX:', '    if False:'),
    (S, '    except ValueError:\n        start, joined = base, first', '    except KeyError:\n        start, joined = base, first'),
    (S, '            if attr == "kind":\n                out += [(hid, "kind", "holding"', '            if False:\n                out += [(hid, "kind", "holding"'),
    (S, '        if not (ent == cid or ent.startswith("holding:%s/" % home)', '        if False and not (ent == cid or ent.startswith("holding:%s/" % home)'),
    (S, '        if r["attr"] == "colour" and not HEX.match(r["value"]):', '        if False:'),
    (S, '        if e and (e.get("writer") == "yes" or e.get("home") != cid):', '        if False:'),
    (S, '    if any(r["attr"] in SELF_LOCAL for r in rows):', '    if False:'),
    (S, '        if r["superseded_at"] is not None or not travels(ent) or attr in SELF_LOCAL:', '        if r["superseded_at"] is not None or not travels(ent):'),
    # order from the files, and settling
    (S, "        return (1, 0, \"\", e[\"name\"], 0)\n    n = NAME_RE", "        return (0, 0, \"\", e[\"name\"], 0)\n    n = NAME_RE"),
    (S, "    return (0, seen, m.group(1).decode(errors=\"replace\"),", "    return (0, 0, m.group(1).decode(errors=\"replace\"),"),
    (S, "    seen = 1 + max([seen_of(e[\"data\"]) for e in entries] + [own_seen(state_path, writer)])", "    seen = 1"),
    (S, "    if not re.fullmatch(r\"[1-9]\\d{0,15}\", meta[\"seen\"]):", "    if False:"),
    (S, "        if active and latest[w][0] <= place:", "        if False:"),
    (S, "        active = any(t >= claimed - stale for t in written)", "        active = False"),
    (S, "    if not beat or t - parse_time(beat) >= float(f.app.get(\"beat_minutes\", 15)) * 60 or waiting_on_me:", "    if not beat or t - parse_time(beat) >= float(f.app.get(\"beat_minutes\", 15)) * 60:"),
    (S, "            if self.SKIP.match(name) or not os.path.isfile(p):", "            if not os.path.isfile(p):"),
    (S, "        w, at = meta[\"writer\"], max(parse_time(meta[\"written_at\"]), clock[0])", "        w, at = meta[\"writer\"], parse_time(meta[\"written_at\"])"),
    (S, "        if w in (claimant, root):", "        if w == claimant:"),
    ("pack/dictionary.csv", "user|feedback|project|reference|itch", "user|feedback|project|reference"),
    # local first, routing, the play floor
    (S, "                return local_first(cur, mine, ents, at, app)", "                return None"),
    (S, "    if tier == \"local\":\n        return", "    if False:\n        return"),
    (S, "    if posted and at - parse_time(posted) >= wait:", "    if True:"),
    (S, "    if not any(is_local(m) and m.get(\"writer\") == \"yes\"", "    if any(is_local(m) and m.get(\"writer\") == \"yes\""),
    (S, "        if n >= 3 and rate >= 0.8:", "        if False:"),
    (S, "    for v in (r.get(\"escalate_minutes\"), r.get(\"suggested_escalate_minutes\"),", "    for v in (r.get(\"suggested_escalate_minutes\"), r.get(\"escalate_minutes\"),"),
    (S, "        if attr in (\"kind\", \"suggested_escalate_minutes\", \"local_agrees\", \"local_disagrees\"):", "        if True:"),
    (S, "        return max(PLAY_FLOOR, float(app.get(\"play_floor\", PLAY_FLOOR)))", "        return float(app.get(\"play_floor\", PLAY_FLOOR))"),
    (S, "        if not resting and e.get(\"status\") == \"claimed\" and", "        if e.get(\"status\") == \"claimed\" and"),
    (S, "            and is_local(ents.get(e.get(\"owner\", \"\"), {}))]", "            ]"),
    (S, "        if attr in (\"result\", \"receipt\", \"blocked_on\", \"outcome\") and", "        if attr in (\"result\", \"receipt\", \"blocked_on\") and"),
    # the rules
    ("pack/rules.csv", "owner,*,,status == 'open',an owner is cleared only by releasing the item,", "owner,*,*,,,"),
    ("pack/rules.csv", "status,done,checked,checker != '' and checker != owner and verdict == 'agrees'", "status,done,checked,checker != ''"),
    ("pack/rules.csv", ",guard\n", ",\n"),
    # the game layer (page.html): every change answers back, and reduced motion keeps sound and captions
    ("page.html", "s=sound(e.k,panOf(at),sounds*.07)", "s=false"),
    ("page.html", "if(e.k!='batch'&&toasts<2){toast(e,s);toasts++}", ""),
    ("page.html", "function ripple(p,c,{r=44,dur=950,w=2.2}={}){if(RM||!p)return;", "function ripple(p,c,{r=44,dur=950,w=2.2}={}){if(!p)return;"),
    ("page.html", "if(k=='m'||k=='M')setSound(!SND.on)", "if(k=='m'||k=='M')0"),
    ("pack/rules.csv", "status,claimed,done,result != ''", "status,claimed,done,"),
]
def suite():
    return subprocess.run([sys.executable, "-W", "ignore", "-m", "unittest", "test_switchboard"], capture_output=True,
                          text=True, cwd=HERE, timeout=600)


base = suite()
if base.returncode != 0:   # a mutation only counts as caught against a suite that passes unmutated
    sys.exit("the unmutated suite fails, so no mutation can be judged:\n" + base.stderr[-2000:])
caught = 0
for f, old, new in M:
    p = os.path.join(HERE, f)
    src = open(p, encoding="utf-8").read()
    assert src.count(old) == 1, (f, old)
    shutil.copy(p, p + ".bak")
    open(p, "w", encoding="utf-8").write(src.replace(old, new))
    try:
        r = suite()
    finally:
        shutil.move(p + ".bak", p)
    ok = r.returncode != 0
    caught += ok
    print("CAUGHT " if ok else "MISSED ", f, old[:80].replace("\n", " "))
print("%d of %d mutations caught" % (caught, len(M)))
sys.exit(0 if caught == len(M) else 1)
