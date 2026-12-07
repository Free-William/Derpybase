# SPDX-License-Identifier: Apache-2.0
# DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
"""Score question answerers on blind_examples.csv (four example layers). A cell may list alternatives with '|'.

  python fallback/evaluate_blind.py EXAMPLES_DIR [CASES.csv] [-v]       EXAMPLES_DIR = data/examples
"""
import csv
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [HERE, os.path.join(os.path.dirname(HERE), "questions"), os.path.dirname(HERE)]
import layers  # noqa: E402
import questions as Q  # noqa: E402


def right(got, want):
    if want["measure"] == "refuse":
        return got.get("measure") == "refuse"
    for k in ("measure", "by", "filter", "top"):
        if str(got.get(k, "")) not in want[k].split("|") if want[k] else str(got.get(k, "")) != "":
            return False
    return True


def run(examples, answerers, verbose=False, cases="blind_examples.csv"):
    with open(os.path.join(HERE, cases), newline="", encoding="utf-8") as f:
        rows = list(csv.DictReader(f))
    cache = {}
    out = {}
    for name, fn in answerers.items():
        ok, miss, per = 0, [], {}
        for r in rows:
            if r["layer"] not in cache:
                cache[r["layer"]] = layers.layer_from_semantic(os.path.join(examples, r["layer"], "semantic"))
            got = fn(cache[r["layer"]], r["question"])
            hit = right(got, r)
            ok += hit
            per.setdefault(r["layer"], [0, 0])
            per[r["layer"]][0] += hit
            per[r["layer"]][1] += 1
            if not hit:
                miss.append((r["id"], r["question"], {k: got.get(k) for k in ("measure", "by", "filter", "top")}))
        out[name] = (ok, len(rows), per, miss)
        print("%-8s %d/%d  %s" % (name, ok, len(rows), "  ".join("%s %d/%d" % (k, a, b) for k, (a, b) in per.items())))
        if verbose:
            for m in miss:
                print("    ", m)
    return out


if __name__ == "__main__":
    a = Q.Asker()
    cases = next((x for x in sys.argv[2:] if x.endswith(".csv")), "blind_examples.csv")
    run(sys.argv[1], {"rules": Q.rules_ask, "model": a.ask}, "-v" in sys.argv, cases)
