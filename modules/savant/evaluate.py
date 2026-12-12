# SPDX-License-Identifier: Apache-2.0
# DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
"""Score the savant against the plain-rules baseline, row by row (EXPERIMENT).

Three test sets, from easiest to hardest:
  in-domain   fresh warehouses from the eight training domains (new seed: new names, styles and values)
  held-out    three domains the savant never trained on (library, food bank, sports league)
  heronwood   the BI modules' claims warehouse, answers from the team's own semantic layer (heronwood.py)

Writes results.csv (one row per set, task, proposer, metric) and prints a table. Gathering data, not chasing wins:
every task where rules match or beat the model is reported the same way.

  python evaluate.py --train TRAIN.jsonl --sets in:IN.jsonl,held:HELD.jsonl,heronwood:HW.json --model DIR --out results.csv
"""
import argparse
import collections
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import rules  # noqa: E402
import savant  # noqa: E402


def index(rows):
    out = collections.defaultdict(dict)
    for r in rows:
        out[r["subject"]][r["attr"]] = r["value"]
    return out


def tokf1(a, b):
    a, b = a.lower().replace(",", " ").split(), b.lower().replace(",", " ").split()
    if not a or not b:
        return 0.0
    common = sum((collections.Counter(a) & collections.Counter(b)).values())
    if not common:
        return 0.0
    p, r = common / len(a), common / len(b)
    return 2 * p * r / (p + r)


def score(whs, propose):
    acc = collections.defaultdict(lambda: [0.0, 0])
    prf = collections.defaultdict(lambda: [0, 0, 0])  # tp, fp, fn
    confusion = collections.Counter()
    for wh in whs:
        tr = index(wh["truth"])
        pr = index(propose(wh))
        for s, a in tr.items():
            if not s.startswith("column:"):
                continue
            p = pr.get(s, {})
            for attr in ("role", "hidden", "folder"):
                if attr in a:
                    ok = p.get(attr) == a[attr]
                    acc[attr][0] += ok
                    acc[attr][1] += 1
            if "role" in a:
                confusion[(a["role"], p.get("role"))] += 1
            if "summarize" in a:
                acc["summarize"][0] += p.get("summarize") == a["summarize"]
                acc["summarize"][1] += 1
            if "caption" in a:
                acc["caption exact"][0] += (p.get("caption") or "").lower() == a["caption"].lower()
                acc["caption exact"][1] += 1
                acc["caption word F1"][0] += tokf1(p.get("caption") or "", a["caption"])
                acc["caption word F1"][1] += 1
        for kind in ("relationship", "hierarchy"):
            t = {s for s in tr if s.startswith(kind + ":")}
            q = {s for s in pr if s.startswith(kind + ":")}
            prf[kind][0] += len(t & q)
            prf[kind][1] += len(q - t)
            prf[kind][2] += len(t - q)
    out = {k: v[0] / v[1] for k, v in acc.items() if v[1]}
    for k, (tp, fp, fn) in prf.items():
        if tp + fn == 0:
            continue          # the set labels none of this kind: unlabelled, not 'all wrong' (TPC-DS drill paths)
        p = tp / (tp + fp) if tp + fp else 0.0
        r = tp / (tp + fn) if tp + fn else 0.0
        out[k + " precision"] = p
        out[k + " recall"] = r
        out[k + " F1"] = 2 * p * r / (p + r) if p + r else 0.0
    return out, confusion


def load_set(path):
    if path.endswith(".jsonl"):
        return [json.loads(l) for l in open(path, encoding="utf-8")]
    return [json.load(open(path, encoding="utf-8"))]


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--sets", required=True)
    ap.add_argument("--model", default=HERE)
    ap.add_argument("--out", default=None)
    ap.add_argument("--confusion", action="store_true")
    x = ap.parse_args(argv)
    sv = savant.Savant(x.model)
    res = []
    order = ["role", "summarize", "hidden", "relationship precision", "relationship recall", "relationship F1",
             "hierarchy precision", "hierarchy recall", "hierarchy F1", "caption exact", "caption word F1", "folder"]
    for spec in x.sets.split(","):
        name, path = spec.split(":", 1)
        whs = load_set(path)
        r_rules, _ = score(whs, rules.propose)
        r_sav, conf = score(whs, sv.propose)
        print("\n== %s (%d warehouses)" % (name, len(whs)))
        print("%-26s %8s %8s" % ("task", "rules", "savant"))
        for k in order:
            if k in r_sav or k in r_rules:
                a, b = r_rules.get(k), r_sav.get(k)
                print("%-26s %8s %8s" % (k, "—" if a is None else "%.3f" % a, "—" if b is None else "%.3f" % b))
                for who, v in (("rules", a), ("savant", b)):
                    if v is not None:
                        res.append({"set": name, "warehouses": len(whs), "task": k, "proposer": who,
                                    "score": "%.4f" % v})
        if x.confusion:
            print("  role confusion (truth -> savant), misses only:")
            for (t, p), n in conf.most_common():
                if t != p:
                    print("    %-10s -> %-10s %d" % (t, p, n))
    if x.out:
        savant.write_csv(x.out, res, ["set", "warehouses", "task", "proposer", "score"])


if __name__ == "__main__":
    main()
