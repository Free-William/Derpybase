# SPDX-License-Identifier: Apache-2.0
"""Deliberate breaks: each disables one rule; the tests must catch every one.
Run: python modules/switchboard/communities/mutate.py"""
import os
import shutil
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
C, S, A, P, T = (os.path.join(HERE, "communities.py"), os.path.join(ROOT, "modules/swatch/swatch.py"),
                 os.path.join(ROOT, "modules/almanac/almanac.py"), os.path.join(ROOT, "modules/pinboard/pinboard.py"),
                 os.path.join(HERE, "board.template.html"))
VO = os.path.join(HERE, "voices.py")
IN = os.path.join(HERE, "interpret.py")
MUTANTS = [
    (C, 'out.append(("C1", r["id"], "a resident has one home', 'pass  # ("C1", r["id"], "a resident has one home'),
    (C, "if total > RESIDENT_CAP:", "if False:"),
    (C, 'if c != "green" and len(makers) < MIN_MAKERS:', "if False:"),
    (C, "            if not leads:", "            if False:"),
    (C, 'elif not any(r["tier"] in ("local", "local-first") for r in leads):', "elif False:"),
    (C, 'if not w["check"].strip() or not w["known_bad"].strip():', "if False:"),
    (C, "            if need not in selfs:", "            if False:"),
    (C, 'if r["lane"] == "ship" and r["licence"] not in SHIP_OK:', "if False:"),
    (C, 'if r["family"] != "open-models":', "if False:"),
    (C, 'and not r["why"].strip():', "and False:"),
    (C, 'and not comp.get("manifest_in"):', "and False:"),
    (C, "elif size <= left:", "elif True:"),
    (C, '"home", "community:" + r["community"]', '"home", "community:green"'),
    (C, "min(1.0, days / 365.0)", "days / 365.0"),
    (C, 'if not m[k].strip():', "if False:"),
    (C, 'if m["base"] not in ids:', "if False:"),
    (C, 'if p["light"] != p["was"]:', "if False:"),
    (S, "return (la + 0.05) / (lb + 0.05)", "return (la + 0.05) / (lb + 0.5)"),
    (S, "if d < min_de:", "if d < 0:"),
    (S, '"deutan": ((0.367322', '"deutan": ((1, 0, 0), (0, 1, 0), (0, 0, 1)), "x": ((0.367322'),
    (A, 'if due <= made:', 'if False:'),
    (A, "if not 0 <= p <= 1:", "if False:"),
    (A, "else brier < BASELINE", "else True"),
    (P, 'if roster.get(m, {}).get("lane") == "play":', "if False:"),
    (P, "elif len(makers_of) < 2:", "elif False:"),
    (P, "statistics.median(scores) < PASS:", "False:"),
    (P, 'if not piece.get("source", "").strip():', "if False:"),
    (T, "const hit = w && r.stage===w.stage;", "const hit = false;"),
    (VO, 'out.append(("C13", c, "no one speaks for it"))', "pass"),
    (VO, '!= 1:\n            out.append(("C13", c, "one voice per community', '!= 99:\n            out.append(("C13", c, "one voice per community'),
    (VO, 'if not m or m["kind"] != "resident":', "if False:"),
    (VO, 'if not any(r["min_gb"] >= BIG for r in s["rungs"]):', "if False:"),
    (VO, '["model"] != m["behind"]:', '["model"] == "never":'),
    (VO, 'if r["lane"] != "ship":', "if False:"),
    (VO, 'if c == "kite" and not all(', "if False and not all("),
    (VO, "if len({r[\"maker\"] for r in big}) < 3:", "if False:"),
    (VO, 'if not (u["max_per_day"].isdigit() and int(u["max_per_day"]) >= 1):', "if False:"),
    (VO, 'if u["when"] == "message" and "NOTHING" not in u["ask"]:', "if False:"),
    (VO, 'if not any(u["community"] == c and u["when"] == "message" for u in d["duties"]):', "if False:"),
    (VO, "if counts.get(key, 0) >= int(u[\"max_per_day\"]):", "if False:"),
    (VO, "        if vre.match(m[2]):", "        if False:"),
    (VO, 'if r["min_gb"] <= ram_gb and (installed is None or has(installed, r["model"])):', "if True:"),
    (VO, 'ok = [(int(r.get("ram_gb", "0") or 0), name) for name, r in reports.items() if usable(r, now)]',
     'ok = [(int(r.get("ram_gb", "0") or 0), name) for name, r in reports.items()]'),
    (VO, 'and state.setdefault("weekly", {}).get(c) != week:', "and True:"),
    (VO, 'now - _parse(m[0]) > FIRST_LOOK]', 'False]'),
    (VO, '        return ""\n    for r in rules:', '        pass\n    for r in rules:'),
    (VO, "except Exception as e:  # one voice failing", "except ZeroDivisionError as e:  # one voice failing"),
    (VO, 'if r["min_gb"] and float(r.get("size_gb") or 0) > FIT * r["min_gb"]:', "if False:"),
    (VO, "return want, need, free - need >= KEEP_FREE_GB", "return want, need, True"),
    (VO, "        for r in ladder:            # a rung that fails", "        for r in ladder[:1]:            # a rung that fails"),
    (VO, 'text = re.sub(r["match"], r["replace"], text, flags=re.M)', "pass"),
    (VO, 'j["context"] = [m for m in msgs if not vre.match(m[2])][-15:]', 'j["context"] = []'),
    (VO, 'out.append(("C14", "voice-rules", "nothing stops', 'pass  # ("C14", "voice-rules", "nothing stops'),
    (VO, 'and not mentions(text, s, c) \\', 'and True \\'),
    (C, "if v[\"lane\"] == \"ship\" and v[\"licence\"] not in SHIP_OK:", "if False:"),
    (VO, "    if not who:\n        return text", "    if True:\n        return text"),
    (VO, "    if still:\n", "    if False:\n"),
    (VO, "initial and (w in NOBODY or w.lower() in lower or not PERSONISH", "initial and (True or not PERSONISH"),
    (VO, "|[a-z]{2,}ed)", ")"),                                   # past-tense verbs no longer make a someone
    (VO, "        if ACRONYM_AFTER.match", "        if False and ACRONYM_AFTER.match"),
    (VO, "w in NOBODY or ", ""),
]

MUTANTS += [   # Hearth interprets (interpret.py, C15)
    (IN, 'if "one-cloud" not in profiles:', "if False:"),
    (IN, '        if need not in kinds:', "        if False:"),
    (IN, 'if k in proposed and proposed[k] != a["home"]:', "if False:"),
    (IN, 'if a["status"] == "chosen" and (a["home"], a["who"]) not in members:', "if False:"),
    (IN, 'a["status"] in ("observed", "chosen")', 'a["status"] in ("observed", "chosen", "proposed")'),
    (IN, "        if need not in ids:", "        if False:"),
    (IN, 'or "Hearth" not in one(d, "label")', ""),
    (IN, 'in ("daily", "weekly"):\n            out.append(("C15", r["id"]', 'in ():\n            out.append(("C15", r["id"]'),
    (IN, 'and not (r["host"] and r["model"] and r["seen_at"] and r["evidence"]):', "and False:"),
    (IN, '            if (h, p) not in seen:', "            if False:"),
    (IN, 'or r["home"] == interpreter(d)\n', 'or False\n'),
    (IN, 'if home != interpreter(d) and h["state"] == "native-seen":', 'if h["state"] == "native-seen" or True:'),
    (IN, 'return one(d, "footer").format', 'return "" or one(d, "label").format'),
    (VO, 'if not ladder and I.interpreter(d) in sp and I.allowed(d, j["duty"]):', "if False:"),
    (VO, "{re.escape(h[\"home_name\"]) for h in d.get(\"homes\", [])}", "set()"),
]


def main():
    caught = 0
    for i, (path, old, new) in enumerate(MUTANTS, 1):
        src = open(path, encoding="utf-8").read()
        if src.count(old) != 1:
            print("M%02d: pattern not found once in %s: %r" % (i, os.path.basename(path), old))
            return 2
        shutil.copy(path, path + ".bak")
        try:
            open(path, "w", encoding="utf-8").write(src.replace(old, new))
            ok = any(subprocess.run([sys.executable, os.path.join(HERE, t)], capture_output=True).returncode != 0
                     for t in ("test_communities.py", "test_voices.py", "test_interpret.py"))
            caught += ok
            print("M%02d %s %s: %s" % (i, "caught" if ok else "SURVIVED", os.path.basename(path), old[:60]))
        finally:
            shutil.move(path + ".bak", path)
    print("%d of %d caught" % (caught, len(MUTANTS)))
    return 0 if caught == len(MUTANTS) else 1


if __name__ == "__main__":
    sys.exit(main())
