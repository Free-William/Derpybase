# SPDX-License-Identifier: Apache-2.0
# DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
"""Instruction pairs for the savant's language half (EXPERIMENT): given one column as the savant sees it (table, name,
type, a few values, and the role the small model proposed), write the caption and a one- or two-sentence description
as JSON. Built from the same practice warehouses, so every answer is known-correct by construction; vocab.csv's
descriptions are the targets.

  python lora/make_sft.py TRAIN.jsonl OUT_train.jsonl [--max 6000]
  python lora/make_sft.py HELD.jsonl OUT_eval.jsonl --max 600

Each line: {"prompt": ..., "completion": ..., "subject": ..., "truth": {...}}. The prompt never contains the answer.
"""
import argparse
import json
import os
import random
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
import savant  # noqa: E402

INSTRUCTION = ("You write semantic-layer metadata for a database column. Reply with JSON only: "
               '{"caption": short readable name in sentence case, "description": one or two plain sentences: what it '
               "is, its unit, and how to add it up or when not to use it}.")


def prompt_for(table, col, role, summarize=None):
    vals = ", ".join(str(v) for v in col["values"][:6])
    lines = [INSTRUCTION, "", "table: %s" % table, "column: %s" % col["name"], "type: %s" % col.get("type", ""),
             "sample values: %s" % vals, "proposed role: %s" % role]
    if summarize:
        lines.append("proposed aggregation: %s" % summarize)
    return "\n".join(lines) + "\nJSON:"


def pairs(corpus, sv, limit, seed=0):
    rnd = random.Random(seed)
    out = []
    for wh in corpus:
        tm = savant.truth_map(wh)
        props = {}
        for r in sv.propose(wh):
            props.setdefault(r["subject"], {})[r["attr"]] = r["value"]
        for t in wh["tables"]:
            for c in t["columns"]:
                s = "column:%s.%s" % (t["name"], c["name"])
                tr = tm.get(s, {})
                if not tr.get("description") or not tr.get("caption"):
                    continue
                p = props.get(s, {})
                out.append({"prompt": prompt_for(t["name"], c, p.get("role", "?"), p.get("summarize")),
                            "completion": " " + json.dumps({"caption": tr["caption"],
                                                            "description": tr["description"]}),
                            "subject": s, "domain": wh.get("domain"), "truth": tr})
    rnd.shuffle(out)
    return out[:limit]


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("corpus")
    ap.add_argument("out")
    ap.add_argument("--max", type=int, default=6000)
    x = ap.parse_args(argv)
    corpus = [json.loads(l) for l in open(x.corpus, encoding="utf-8")]
    rows = pairs(corpus, savant.Savant(os.path.dirname(HERE)), x.max)
    with open(x.out, "w", encoding="utf-8") as f:
        for r in rows:
            f.write(json.dumps(r) + "\n")
    print("wrote %d pairs to %s" % (len(rows), x.out))


if __name__ == "__main__":
    main()
