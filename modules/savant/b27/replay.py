# SPDX-License-Identifier: Apache-2.0
"""Run from modules/savant/b27 with python3 replay.py > results.csv.

Hold role fixed at measure. Each arm gets zero seconds of human review.
Read the shipped two-label logits directly, with sum winning ties as in Logit.predict.
The masked control removes all lexical features while keeping the value profile.
"""
import csv
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
import features
import rules


def read(path):
    with path.open(encoding="utf-8", newline="") as stream:
        return list(csv.DictReader(stream))


words = {r["token"]: r["word"] for r in read(HERE.parent / "words.csv")}
weights = {(r["feature"], r["label"]): float(r["weight"])
           for r in read(HERE.parent / "weights.csv") if r["model"] == "summarize"}
out = csv.writer(sys.stdout, lineterminator="\n")
out.writerow(["scale", "column", "type", "sample", "expected", "learned", "rule", "masked",
              "avg_minus_sum", "contributions", "rule_hits", "review_seconds", "status"])
for scale in (1, 10):
    for case in read(HERE / "cases.csv"):
        name = case["column"]
        assert name.split("_")[0] not in words, name
        sample = [0.12, 0.36, 0.48, 0.12, 0.24, 0.72]
        sample = [round(scale * x, 2) for x in sample]
        col = {"name": name, "type": "REAL", "values": sample}
        wh = {"tables": [{"name": "observations", "columns": [col]}]}
        ctx = features.warehouse_context(wh, set(words))
        f = features.column_features(ctx, "observations", name, words)
        delta = {k: v * (weights.get((k, "avg"), 0) - weights.get((k, "sum"), 0))
                 for k, v in f.items()}
        margin = sum(delta.values())
        masked = sum(v for k, v in delta.items()
                     if not k.startswith(("tok=", "word=", "last=", "lastword=", "cue:")))
        rule, = [p["value"] for p in rules.propose(wh) if p["attr"] == "summarize"]
        hits = sorted(set(features.tokens(name)) & rules.AVG)
        assert rule == ("avg" if hits else "sum")
        out.writerow([scale, name, col["type"], " ".join(map(str, sample)), case["expected"],
                      "avg" if margin > 0 else "sum", rule, "avg" if masked > 0 else "sum",
                      f"{margin:.4f}", " ".join(f"{k}({v:+.4f})" for k, v in delta.items() if v),
                      " ".join(hits), 0, "proposed"])
