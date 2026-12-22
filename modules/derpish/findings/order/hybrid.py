# SPDX-License-Identifier: Apache-2.0
# DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
"""Hybrid route: the first run decides what it can; the second run's pairs fill only the pairs the first leaves
open, and never overrule it. Cues first (rules-strict, then a model) or model first (a model, then rules-strict):
round 2 found model first better for every model tried. Writes runs/hybrid-<model run>.jsonl from two existing runs."""
import json, sys, os
import order as O

def edges(reply, names):
    rows, _ = O.parse(reply)
    before = O.order_of(rows)
    return rows, {(a, b) for a in before for b in before[a] if a in names and b in names}

cue_run, model_run, out = sys.argv[1], sys.argv[2], sys.argv[3]
T, E, C = O.task_rows()
cue = {json.loads(l)["task"]: json.loads(l) for l in open(cue_run)}
mod = {json.loads(l)["task"]: json.loads(l) for l in open(model_run)}
with open(out, "w") as f:
    for tid in T:
        names = [e["event"] for e in E[tid]]
        rec = {"task": tid, "model": "cues + " + mod[tid].get("model", "?")}
        for turn in ("1", "2"):
            _, ce = edges(cue[tid]["reply" + turn], names)
            _, me = edges(mod[tid]["reply" + turn], names) if tid in mod else (None, set())
            keep = set(ce) | {(a, b) for a, b in me if (b, a) not in ce}
            # model pairs that would make a circle with the cue pairs are dropped
            keep = {(a, b) for a, b in keep if (b, a) not in keep or (a, b) in ce}
            lines = ['%s = do("@event:%s")' % (n, n) for n in sorted(names)]
            lines += ["p_%s_%s = then(%s, %s)" % (a, b, a, b) for a, b in sorted(keep)]
            par = [l for l in cue[tid]["reply" + turn].splitlines() if "do both and wait" in l]
            rec["reply" + turn] = "\n".join(lines + par)
        f.write(json.dumps(rec) + "\n")
