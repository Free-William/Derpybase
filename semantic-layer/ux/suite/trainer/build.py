# SPDX-License-Identifier: Apache-2.0
# DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
"""Write trainer_rows.js from rows/*.csv, so the page opens from disk with no server.

    python semantic-layer/ux/suite/trainer/build.py [--check]

--check stops with an error when trainer_rows.js is out of date, or when the rows don't hang together: every verb
has moves, every move names a known primitive, every placeholder a move or sentence uses is an argument of its verb,
and every menu row names a group in shell.csv.
"""
import csv
import glob
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "trainer_rows.js")
MOVES = {"ensure", "click", "drag", "tick", "wait"}
ENSURE = {"menu", "panel"}
LABELS = {"ds_label": "ds", "viz_label": "viz", "field_label": "field", "shelf_label": "shelf", "look_label": "look"}


def read(name):
    with open(os.path.join(HERE, "rows", name + ".csv"), newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f, strict=True))


def check(R):
    bad = []
    verbs = {v["verb"]: set(filter(None, v["args"].split("|"))) for v in R["verbs"]}
    for v in R["verbs"]:
        if not any(m["verb"] == v["verb"] for m in R["moves"]):
            bad.append("verb %s has no moves" % v["verb"])
    for m in R["moves"]:
        if m["verb"] not in verbs:
            bad.append("move for unknown verb %s" % m["verb"])
            continue
        if m["move"] not in MOVES:
            bad.append("%s step %s: unknown move %s" % (m["verb"], m["n"], m["move"]))
        if m["move"] == "ensure" and m["target"] not in ENSURE:
            bad.append("%s step %s: ensure takes %s" % (m["verb"], m["n"], "|".join(sorted(ENSURE))))
    for v in R["verbs"]:
        texts = [v["says"], v["plain"], v["expect"]] + [m["target"] + m["to"] + m["caption"] for m in R["moves"] if m["verb"] == v["verb"]]
        for t in texts:
            for k in re.findall(r"\{(\w+)\}", t):
                if LABELS.get(k, k) not in verbs[v["verb"]]:
                    bad.append("verb %s uses {%s}, not one of its args" % (v["verb"], k))
    groups = {r["menu"] for r in R["shell"]}
    for r in R["menu"]:
        if r["menu"] not in groups:
            bad.append("menu row %s: group %s is not in shell.csv" % (r["item"], r["menu"]))
    styles = {}
    for s in R["styles"]:
        styles.setdefault(s["part"], []).append(s)
    for part, ss in styles.items():
        if sum(1 for s in ss if s["default"] == "1") != 1:
            bad.append("styles: part %s needs exactly one default" % part)
        if len(ss) < 2:
            bad.append("styles: part %s needs two heavily varied choices (Will 12-15)" % part)
    return sorted(set(bad))


def main(argv):
    R = {os.path.basename(p)[:-4]: None for p in sorted(glob.glob(os.path.join(HERE, "rows", "*.csv")))}
    for k in R:
        R[k] = read(k)
    bad = check(R)
    if bad:
        raise SystemExit("trainer rows don't hang together:\n  " + "\n  ".join(bad))
    body = "/* Written by build.py from rows/*.csv: change the rows, then run it. */\nwindow.TRAINER_ROWS=" + json.dumps(R, ensure_ascii=False, separators=(",", ":")) + ";\n"
    if "--check" in argv:
        cur = open(OUT, encoding="utf-8").read() if os.path.exists(OUT) else ""
        if cur != body:
            raise SystemExit("trainer_rows.js is out of date: run python semantic-layer/ux/suite/trainer/build.py")
        print("trainer rows ok (%d verbs, %d moves)" % (len(R["verbs"]), len(R["moves"])))
        return
    with open(OUT, "w", encoding="utf-8", newline="\n") as f:
        f.write(body)
    print("wrote %s (%d verbs, %d moves)" % (os.path.relpath(OUT), len(R["verbs"]), len(R["moves"])))


if __name__ == "__main__":
    main(sys.argv[1:])
