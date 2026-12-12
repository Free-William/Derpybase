# SPDX-License-Identifier: Apache-2.0
# DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
"""How well does the faithfulness check work? (EXPERIMENT)

Every subject in a proposals file gets a template explanation (must pass), then five kinds of planted error
(must fail): a changed number, an invented percentage, a column from ANOTHER subject, an invented code, an invented
quoted caption. Plus one kind the check is known not to see: two true numbers swapped. Seeded, so reruns match.

  python explain/evaluate_explain.py PROPOSALS.csv
"""
import collections
import csv
import random
import re
import sys
import os

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from faithful import explain, check, NUM  # noqa: E402


def plants(text, rows, others, rnd):
    nums = [m for m in NUM.finditer(text)]
    out = {}
    if nums:
        m = rnd.choice(nums)
        s = m.group(0)
        try:
            x = float(s.replace(",", "").rstrip("%"))
            alt = ("%.2f" % (x + 0.07)) if "." in s else str(int(x) + 3)
            out["changed number"] = text[:m.start()] + alt + text[m.end():]
        except ValueError:
            pass
    out["invented percent"] = text + " That is up %d%% on last year." % rnd.randint(2, 40)
    if others:
        out["name from another subject"] = text + " Group it by %s." % rnd.choice(others)
    out["invented code"] = text + " It follows rule %s-%d." % (rnd.choice(["DQ", "HOLD", "RX"]), rnd.randint(10, 99))
    out["invented caption"] = text + ' Some teams call it "%s".' % rnd.choice(["Net spend", "Total due", "Visit count"])
    if len(nums) >= 2 and nums[0].group(0) != nums[1].group(0):
        a, b = nums[0], nums[1]
        out["swapped numbers"] = (text[:a.start()] + b.group(0) + text[a.end():b.start()]
                                                     + a.group(0) + text[b.end():])
    return out


def main(path, seed=2026):
    rnd = random.Random(seed)
    with open(path, newline="", encoding="utf-8") as f:
        rows = list(csv.DictReader(f))
    by = collections.OrderedDict()
    for r in rows:
        by.setdefault(r["subject"], []).append(r)
    names = sorted({s.split(":", 1)[1].split("->")[0] for s in by if s.startswith("column:")})
    names = [n.split(".", 1)[1] for n in names if "." in n and "_" in n.split(".", 1)[1]]
    tally = collections.Counter()
    caught = collections.Counter()
    false_alarms = []
    for subj, rs in by.items():
        text = explain(rs)
        if not text:
            continue
        ok, bad = check(text, rs)
        tally["template"] += 1
        caught["template"] += (not ok)
        if not ok:
            false_alarms.append((subj, bad))
        own = " ".join(r["subject"] + " " + r["value"] for r in rs)
        others = [n for n in names if n not in own]
        for kind, t in plants(text, rs, others, rnd).items():
            tally[kind] += 1
            caught[kind] += (not check(t, rs)[0])
    print("%-38s %6s %8s" % ("text", "n", "flagged"))
    for k in tally:
        print("%-38s %6d %7.0f%%" % (k, tally[k], 100.0 * caught[k] / tally[k]))
    for s, b in false_alarms[:5]:
        print("false alarm:", s, b)
    return tally, caught


if __name__ == "__main__":
    main(sys.argv[1])
