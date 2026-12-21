"""Side by side: each test before the fork and after it, and every break the shadow run caught, sorted by cause.

    python compare.py           reads out/tests.csv, out/breaks-after.csv and rows/causes.csv; writes out/verdict.csv
                                and out/break-causes.csv, and prints the summary

A test that passed before and fails after is a break the fork caused. A test that failed before is not counted
(it needs something this machine lacks). Each shadow break is matched to a cause row (rows/causes.csv: a pattern in
the error, the cause in plain words, and the fix: a word, a translator rule, or 'keep as Python').
"""
import csv
import os
import re
from collections import Counter

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "out")


def rows(path):
    return list(csv.DictReader(open(path, encoding="utf-8"))) if os.path.exists(path) else []


def main(label="after"):
    tests = rows(os.path.join(OUT, "tests.csv"))
    before = {r["test"]: r for r in tests if r["label"] == "before"}
    after = {r["test"]: r for r in tests if r["label"] == label}
    verdict = []
    for t in sorted(set(before) | set(after)):
        b, a = before.get(t, {}).get("result", ""), after.get(t, {}).get("result", "")
        v = ("not run in this round" if not a else "still passes" if a == "pass" else "BROKEN by the fork") if b == "pass" else \
            ("failed before too" if b else "not run before")
        verdict.append({"test": t, "before": b, "after": a, "verdict": v, "after_last_line": after.get(t, {}).get("last_line", "")})
    with open(os.path.join(OUT, "verdict-%s.csv" % label), "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, ["test", "before", "after", "verdict", "after_last_line"])
        w.writeheader()
        w.writerows(verdict)
    causes = rows(os.path.join(HERE, "rows", "causes.csv"))
    breaks = rows(os.path.join(OUT, "breaks-%s.csv" % label))
    out = []
    for b in breaks:
        text = " ".join([b["break"], b["python"], b["derpish"], b.get("detail", "")])
        c = next((c for c in causes if re.search(c["pattern"], text)), None)
        out.append(dict(b, cause=c["cause"] if c else "not sorted yet", fix=c["fix"] if c else ""))
    with open(os.path.join(OUT, "break-causes-%s.csv" % label), "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, ["program", "scope", "break", "python", "derpish", "detail", "cause", "fix"], extrasaction="ignore")
        w.writeheader()
        w.writerows(out)
    vc = Counter(v["verdict"] for v in verdict)
    print("tests:", ", ".join("%s %d" % kv for kv in vc.most_common()))
    print("shadow breaks: %d in %d programs" % (len(breaks), len({(b["program"], b["scope"]) for b in breaks})))
    for c, n in Counter(o["cause"] for o in out).most_common():
        print("  %4d  %s" % (n, c))


if __name__ == "__main__":
    import sys
    main(sys.argv[1] if len(sys.argv) > 1 else "after")
