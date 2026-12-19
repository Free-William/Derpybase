# SPDX-License-Identifier: Apache-2.0
"""PP2 (pairing p4): training data for a Pip-tuned small model, from the same rows Hearth's kit reads, with no persona.

Two folds, so every one of the 12 tasks is answered by a model that never trained on its family:
  a   trains on common-ai + dev plans, tested on ours
  b   trains on ours plans, tested on common-ai + dev
Both also train on Derpish's slices (split=train) and the synthetic PP3 plans (patterns held out whole).

    python pip_lora.py build --out work/pip          # work/pip/a and work/pip/b: train.jsonl, held.jsonl, receipt.json
"""
import argparse
import hashlib
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [HERE, os.path.join(HERE, "..", "..", "pocket-kin", "train")]
import conditions as C  # noqa: E402
import hearth as H  # noqa: E402

SYSTEM = "You plan and read work in Derpish, a small exact language for steps. Answer with only what is asked."
FOLDS = {"a": ("ours",), "b": ("common-ai", "dev")}   # fold -> the families it never trains on


def build(out_dir):
    H.system = lambda: SYSTEM
    slices, steps = H.slice_examples(), H.step_examples()
    asks = {H.PLAN_ASK + t["ask"] + (" Inputs: %s." % t["data"].replace(";", ", ") if t["data"] else ""): t["family"]
            for t in C.TASKS}
    every = steps["train"] + steps["test"]
    cloud = [(asks[e["messages"][1]["content"]], e) for e in every if e["messages"][1]["content"] in asks]
    made = {s: [e for e in steps[s] if e["messages"][1]["content"] not in asks] for s in steps}
    got = {}
    for fold, out_fams in FOLDS.items():
        d = os.path.join(out_dir, fold)
        os.makedirs(d, exist_ok=True)
        rows = {"train": slices["train"] + made["train"] + [e for f, e in cloud if f not in out_fams],
                "held": slices["test"] + made["test"] + [e for f, e in cloud if f in out_fams]}
        r = {"fold": fold, "held_families": list(out_fams), "slices": len(slices["train"]), "made_plans": len(made["train"]),
             "cloud_plans": sum(f not in out_fams for f, _ in cloud), "sha256": {}}
        for k, v in rows.items():
            data = "".join(json.dumps(e) + "\n" for e in v).encode()
            with open(os.path.join(d, k + ".jsonl"), "wb") as fh:
                fh.write(data)
            r[k], r["sha256"][k] = len(v), hashlib.sha256(data).hexdigest()
        with open(os.path.join(d, "receipt.json"), "wb") as fh:
            fh.write(json.dumps(r, indent=1).encode())
        got[fold] = r
    return got


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("cmd", choices=["build"])
    ap.add_argument("--out", required=True)
    print(json.dumps(build(ap.parse_args().out), indent=1))