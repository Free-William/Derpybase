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
            r = subprocess.run([sys.executable, os.path.join(HERE, "test_communities.py")], capture_output=True, text=True)
            ok = r.returncode != 0
            caught += ok
            print("M%02d %s %s: %s" % (i, "caught" if ok else "SURVIVED", os.path.basename(path), old[:60]))
        finally:
            shutil.move(path + ".bak", path)
    print("%d of %d caught" % (caught, len(MUTANTS)))
    return 0 if caught == len(MUTANTS) else 1


if __name__ == "__main__":
    sys.exit(main())
