# SPDX-License-Identifier: Apache-2.0
# DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
"""A readable tree, distilled from the savant's weights (EXPERIMENT).

The weights score; the tree explains. Train the savant as now, then grow a small decision tree whose answers are
the WEIGHTS' answers (not the truth), over the same named features. The tree is rows (tree.csv): one row per node,
'feature', 'if_yes', 'if_no', and at a leaf the label, how many practice columns reached it and how often the
weights agreed there. A decision is explained by the path of rows it took.

Questions this answers, with numbers (results.csv):
  fidelity   how often the tree says what the weights say, on practice and on real warehouses
  accuracy   how often each is right against the truth
  editing    a person changes one leaf row (its label). Two ways to apply it: (a) the tree overrides the weights
             for columns that reach that leaf; (b) the edit becomes training data: practice columns in that leaf
             are relabelled and the weights refit. Measured on a set the edit was NOT made from.

  python tree/distill.py WORK_DIR        WORK_DIR from run_all.py (train.jsonl, held.jsonl, heronwood/, tpcds.json)
"""
import collections
import csv
import json
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
import features as F  # noqa: E402
import savant  # noqa: E402


def role_cases(whs, sv):
    """(features, truth role or None, weights' role) for every column."""
    out = []
    for wh in whs:
        tm = savant.truth_map(wh)
        ctx = F.warehouse_context(wh, sv.known)
        for t in wh["tables"]:
            for c in t["columns"]:
                f = F.column_features(ctx, t["name"], c["name"], sv.expand)
                truth = tm.get("column:%s.%s" % (t["name"], c["name"]), {}).get("role")
                out.append((f, truth, sv.m["role"].predict(f)[0], "%s.%s" % (t["name"], c["name"])))
    return out


import os as _os, sys as _sys  # Derpish fork (make_fork.py)
_dhome = [_d for _d in (_os.path.join(_os.path.dirname(_os.path.abspath(__file__)), "..", "..", "..", "modules", "derpish", "findings", "fork-repo"), _os.environ.get("DERPISH_FORK_HOME", "")) if _d and _os.path.isfile(_os.path.join(_d, "dfork.py"))]
if _dhome or _os.environ.get("DERPISH_FORK_STRICT"):
    _sys.path.insert(0, _dhome[0] if _dhome else "")
    import dfork as _dfork
else:
    class _dfork:
        said = staticmethod(lambda program, scope: (lambda f: f))
@_dfork.said("has()", "code/fork/modules/savant/tree/distill")
def has(f, feat):
    return f.get(feat, 0) > 0


def grow(cases, depth=4, min_leaf=25, min_count=40):
    """CART on 'is this feature on', gini over the weights' labels."""
    counts = collections.Counter(k for f, *_ in cases for k, v in f.items() if v > 0)
    feats = sorted(k for k, n in counts.items() if n >= min_count and k != "bias")
    rows = []

    def gini(labels):
        n = len(labels)
        return 1 - sum((c / n) ** 2 for c in collections.Counter(labels).values()) if n else 0

    def node(idx, d):
        nid = len(rows)
        rows.append(None)
        labels = [cases[i][2] for i in idx]
        top, n_top = collections.Counter(labels).most_common(1)[0]
        best = None
        if d < depth and len(set(labels)) > 1:
            g0 = gini(labels)
            for ft in feats:
                yes = [i for i in idx if has(cases[i][0], ft)]
                if len(yes) < min_leaf or len(idx) - len(yes) < min_leaf:
                    continue
                ys = set(yes)
                no = [i for i in idx if i not in ys]
                gain = g0 - (len(yes) * gini([cases[i][2] for i in yes]) + len(no) * gini([cases[i][2] for i in no])) / len(idx)
                if best is None or gain > best[0] + 1e-12:
                    best = (gain, ft, yes, no)
        if best is None or best[0] < 0.005:
            rows[nid] = {"node": nid, "feature": "", "if_yes": "", "if_no": "", "label": top, "n": len(idx),
                         "weights_agree": "%.3f" % (n_top / len(idx))}
            return nid
        _, ft, yes, no = best
        rows[nid] = {"node": nid, "feature": ft, "if_yes": "", "if_no": "", "label": top, "n": len(idx),
                     "weights_agree": ""}
        rows[nid]["if_yes"] = node(yes, d + 1)
        rows[nid]["if_no"] = node(no, d + 1)
        return nid

    node(list(range(len(cases))), 0)
    return rows


def walk(tree, f):
    """(label, path of (node, feature, yes/no), leaf node)."""
    by = {int(r["node"]): r for r in tree}
    n, path = 0, []
    while by[n]["feature"]:
        y = has(f, by[n]["feature"])
        path.append((n, by[n]["feature"], "yes" if y else "no"))
        n = int(by[n]["if_yes"] if y else by[n]["if_no"])
    return by[n]["label"], path, n


def explain(tree, f):
    lab, path, leaf = walk(tree, f)
    return "%s, because %s (tree leaf %d)" % (lab, ", ".join("%s %s" % (ft, yn) for _, ft, yn in path) or "always", leaf)


def scores(tree, cases):
    n = len(cases)
    agree = sum(walk(tree, f)[0] == w for f, _, w, _ in cases)
    lab = [(f, t, w) for f, t, w, _ in cases if t]
    return {"n": n, "tree agrees with weights": agree / n,
            "weights right": sum(w == t for f, t, w in lab) / max(1, len(lab)),
            "tree right": sum(walk(tree, f)[0] == t for f, t, w in lab) / max(1, len(lab)), "labelled": len(lab)}


def read_jsonl(p, limit=None):
    with open(p, encoding="utf-8") as f:
        return [json.loads(l) for _, l in zip(range(limit or 10 ** 9), f)]


def main(work, out=HERE):
    sv = savant.Savant()
    train = read_jsonl(os.path.join(work, "train.jsonl"), 300)
    held = read_jsonl(os.path.join(work, "held.jsonl"), 120)
    with open(os.path.join(work, "heronwood", "heronwood.json"), encoding="utf-8") as f:
        hw = json.load(f)
    with open(os.path.join(work, "tpcds.json"), encoding="utf-8") as f:
        tp = json.load(f)
    tc = role_cases(train, sv)
    res = []
    for depth in (2, 3, 4, 5, 6):
        tree = grow(tc, depth=depth)
        leaves = sum(1 for r in tree if not r["feature"])
        for name, cs in (("practice (fit on)", tc), ("held-out domains", role_cases(held, sv)),
                         ("heronwood", role_cases([hw], sv)), ("tpcds", role_cases([tp], sv))):
            s = scores(tree, cs)
            res.append(dict(depth=depth, leaves=leaves, set=name, **{k: ("%.3f" % v if isinstance(v, float) else v)
                                                                     for k, v in s.items()}))
        if depth == 6:
            savant.write_csv(os.path.join(out, "tree.csv"), tree,
                             ["node", "feature", "if_yes", "if_no", "label", "n", "weights_agree"])
    savant.write_csv(os.path.join(out, "results.csv"), res, list(res[0]))
    for r in res:
        print(r)
    return res


def edit_experiment(work, leaf, new_label, depth=6, out=HERE):
    """A person changes one leaf row's label. (a) tree overrides weights at that leaf; (b) practice columns at that
    leaf are relabelled and the role weights refit. Scored against truth, everywhere the truth has roles."""
    sv = savant.Savant()
    train = read_jsonl(os.path.join(work, "train.jsonl"), 300)
    tc = role_cases(train, sv)
    tree = grow(tc, depth=depth)
    edited = [dict(r) for r in tree]
    by = {int(r["node"]): r for r in edited}
    assert not by[leaf]["feature"], "not a leaf"
    old = by[leaf]["label"]
    by[leaf]["label"] = new_label
    # (b) relabel every practice column of the full training run that lands in the leaf, then refit the role model
    X, y = [], []
    for f, t, w, _ in role_cases(train, sv):
        X.append(f)
        y.append(new_label if walk(tree, f)[2] == leaf else t)
    refit = savant.Logit(savant.ROLES).fit(X, y)
    with open(os.path.join(work, "heronwood", "heronwood.json"), encoding="utf-8") as f:
        hw = json.load(f)
    with open(os.path.join(work, "tpcds.json"), encoding="utf-8") as f:
        tp = json.load(f)
    res = []
    for name, whs in (("held-out domains", read_jsonl(os.path.join(work, "held.jsonl"), 120)),
                      ("tpcds (not used for the edit)", [tp]), ("heronwood (the edit was made from it)", [hw])):
        cs = [c for c in role_cases(whs, sv) if c[1]]
        n = len(cs)
        at_leaf = [c for c in cs if walk(tree, c[0])[2] == leaf]
        base = sum(w == t for f, t, w, _ in cs)
        over = sum((new_label if walk(tree, f)[2] == leaf else w) == t for f, t, w, _ in cs)
        ref = sum(refit.predict(f)[0] == t for f, t, w, _ in cs)
        res.append({"set": name, "columns": n, "at edited leaf": len(at_leaf),
                    "weights right": "%.3f" % (base / n), "(a) tree overrides": "%.3f" % (over / n),
                    "(b) refit weights": "%.3f" % (ref / n),
                    "refit agrees with edited tree at leaf": "%.3f" % (
                        sum(refit.predict(c[0])[0] == new_label for c in at_leaf) / max(1, len(at_leaf)))})
    savant.write_csv(os.path.join(out, "edit-%d-%s.csv" % (leaf, new_label)), res, list(res[0]))
    print("leaf %d: %s -> %s" % (leaf, old, new_label))
    for r in res:
        print(r)
    return res


if __name__ == "__main__":
    if len(sys.argv) > 3 and sys.argv[1] == "edit":     # python tree/distill.py edit WORK LEAF LABEL
        edit_experiment(sys.argv[2], int(sys.argv[3]), sys.argv[4])
    else:
        main(sys.argv[1])
