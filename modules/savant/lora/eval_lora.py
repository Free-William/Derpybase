# SPDX-License-Identifier: Apache-2.0
# DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
"""Score the LoRA savant's captions and descriptions against the small savant v0 and the base model alone
(EXPERIMENT). Same held-out pairs for all three; every output is kept as a row so a person can read them.

  python lora/eval_lora.py EVAL_SFT.jsonl RUN_DIR [--base-only] [--limit 200]

Scores per output: valid JSON; caption exact and word F1 against the truth; and three description checks a reader
would make: it is one or two sentences, it names a money unit when the column is money, and it says not to add up a
column whose truth is 'avg'. Writes RUN_DIR/eval_rows_<model>_<evalset>.csv (every output) and RUN_DIR/eval_<model>_<evalset>.csv (the scores).
"""
import argparse
import csv
import json
import os
import re
import sys

import torch

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
import evaluate  # noqa: E402

MONEY = re.compile(r"dollar|usd|\$", re.I)
NO_ADD = re.compile(r"never add|not add|don't add|do not add|average", re.I)


def checks(out, truth):
    try:
        j = json.loads(out.strip().split("\n")[0])
        cap, desc = str(j.get("caption", "")), str(j.get("description", ""))
        ok = 1
    except Exception:
        return {"json": 0, "caption exact": 0, "caption word F1": 0, "short": 0, "unit": None, "no_add": None}
    s = {"json": ok, "caption exact": int(cap.lower() == truth["caption"].lower()),
         "caption word F1": evaluate.tokf1(cap, truth["caption"]),
         "short": int(0 < len(re.findall(r"[.!?](\s|$)", desc)) <= 2)}
    s["unit"] = int(bool(MONEY.search(desc))) if MONEY.search(truth.get("description", "")) else None
    s["no_add"] = int(bool(NO_ADD.search(desc))) if truth.get("summarize") == "avg" else None
    return s


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("eval")
    ap.add_argument("run")
    ap.add_argument("--base-only", action="store_true", help="score the base model with no adapter")
    ap.add_argument("--limit", type=int, default=200)
    x = ap.parse_args(argv)
    from transformers import AutoModelForCausalLM, AutoTokenizer
    run = json.load(open(os.path.join(x.run, "run.json")))
    adapter = os.path.join(x.run, "adapter")
    tok = AutoTokenizer.from_pretrained(adapter)
    model = AutoModelForCausalLM.from_pretrained(run["base"])
    if not x.base_only:
        from peft import PeftModel
        model = PeftModel.from_pretrained(model, adapter)
    dev = "cuda" if torch.cuda.is_available() else "cpu"
    model.to(dev).eval()
    pairs = [json.loads(l) for l in open(x.eval, encoding="utf-8")][:x.limit]
    rows, tot = [], {}
    for p in pairs:
        ids = tok(p["prompt"], return_tensors="pt", add_special_tokens=False).to(dev)
        with torch.no_grad():
            g = model.generate(**ids, max_new_tokens=96, do_sample=False, pad_token_id=tok.pad_token_id)
        out = tok.decode(g[0][ids["input_ids"].shape[1]:], skip_special_tokens=True)
        s = checks(out, p["truth"])
        rows.append({"subject": p["subject"], "domain": p.get("domain"), "output": out,
                     "truth": p["completion"].strip(), **{k: "" if v is None else v for k, v in s.items()}})
        for k, v in s.items():
            if v is not None:
                tot.setdefault(k, []).append(v)
    # one file pair per (model, eval set): SV-5 and SV-6 no longer overwrite each other
    tag = ("base" if x.base_only else "lora") + "_" + os.path.splitext(os.path.basename(x.eval))[0]
    keys = ["subject", "domain", "output", "truth", "json", "caption exact", "caption word F1", "short", "unit",
            "no_add"]
    with open(os.path.join(x.run, "eval_rows_%s.csv" % tag), "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=keys, lineterminator="\n")
        w.writeheader()
        w.writerows(rows)
    with open(os.path.join(x.run, "eval_%s.csv" % tag), "w", newline="") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(["proposer", "metric", "score", "n"])
        for k, v in tot.items():
            w.writerow([tag, k, "%.4f" % (sum(v) / len(v)), len(v)])
            print("%-5s %-16s %.3f (n=%d)" % (tag, k, sum(v) / len(v), len(v)))


if __name__ == "__main__":
    main()
