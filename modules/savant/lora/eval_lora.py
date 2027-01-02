# SPDX-License-Identifier: Apache-2.0
# DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
"""Score the LoRA savant's captions and descriptions against the small savant v0 and the base model alone
(EXPERIMENT). Same held-out pairs for all three; every output is kept as a row so a person can read them.

  python lora/eval_lora.py EVAL_SFT.jsonl RUN_DIR [--base-only] [--limit 200]

Scores per output: valid JSON; caption exact and word F1 against the truth; and three description checks a reader
would make: it is one or two sentences, it names a money unit when the column is money, and it says not to add up a
column whose truth is 'avg'. Writes RUN_DIR/eval_rows_<model>_<evalset>.csv (every output) and RUN_DIR/eval_<model>_<evalset>.csv (the scores).

The prompt goes through the base model's chat template exactly when training used it (run.json "template"), with
thinking off, for the base alone and with the adapter. Up to --max-new tokens (256) are generated; an output that
used them all without ending is marked cut. The JSON is the first whole object in the reply, fenced or pretty-printed,
after any thinking. A reply that isn't JSON scores 0 on every check that applies to its column, so each check's n is
the same for every model (audit3 AG-P1-02: it read only the first line, stopped at 96 tokens and dropped failed
replies from the denominators, which favoured a model that failed more).
"""
import argparse
import csv
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
import evaluate  # noqa: E402

MONEY = re.compile(r"dollar|usd|\$", re.I)
NO_ADD = re.compile(r"never add|not add|don't add|do not add|average", re.I)


MAX_NEW = 256


def prompt_text(tok, prompt, template):
    """The prompt as training saw it (train_lora.encode): through the chat template, thinking off, when it used one."""
    if template:
        return tok.apply_chat_template([{"role": "user", "content": prompt}], add_generation_prompt=True,
                                       tokenize=False, enable_thinking=False)
    return prompt


def first_object(out):
    """The first whole JSON object in a reply, after any thinking; None when there is none."""
    s = re.sub(r"(?is)<think>.*?</think>", "", out or "")
    s = re.split(r"(?i)</think>", s)[-1]
    s = re.split(r"(?i)<think>", s)[0]
    dec = json.JSONDecoder()
    for m in re.finditer(r"\{", s):
        try:
            j, _ = dec.raw_decode(s, m.start())
        except ValueError:
            continue
        if isinstance(j, dict):
            return j
    return None


def checks(out, truth):
    unit = 0 if MONEY.search(truth.get("description", "")) else None
    no_add = 0 if truth.get("summarize") == "avg" else None
    j = first_object(out)
    if j is None:   # a failed reply stays in every denominator that applies to its column, as a 0
        return {"json": 0, "caption exact": 0, "caption word F1": 0, "short": 0, "unit": unit, "no_add": no_add}
    cap, desc, ok = str(j.get("caption", "")), str(j.get("description", "")), 1
    s = {"json": ok, "caption exact": int(cap.lower() == truth["caption"].lower()),
         "caption word F1": evaluate.tokf1(cap, truth["caption"]),
         "short": int(0 < len(re.findall(r"[.!?](\s|$)", desc)) <= 2)}
    s["unit"] = int(bool(MONEY.search(desc))) if MONEY.search(truth.get("description", "")) else None
    s["no_add"] = int(bool(NO_ADD.search(desc))) if truth.get("summarize") == "avg" else None
    return s


def totals(rows):
    """{check: (sum, n)} over scored rows; a check that doesn't apply to a column (None) is left out of its n."""
    tot = {}
    for s in rows:
        for k, v in s.items():
            if v is not None and k != "cut":
                a, n = tot.get(k, (0, 0))
                tot[k] = (a + v, n + 1)
    return tot


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("eval")
    ap.add_argument("run")
    ap.add_argument("--base-only", action="store_true", help="score the base model with no adapter")
    ap.add_argument("--limit", type=int, default=200)
    ap.add_argument("--max-new", type=int, default=MAX_NEW)
    x = ap.parse_args(argv)
    import torch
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
    template = bool(run.get("template"))   # a run.json from before 2026-12-26 trained without it
    rows, scored = [], []
    for p in pairs:
        ids = tok(prompt_text(tok, p["prompt"], template), return_tensors="pt", add_special_tokens=False).to(dev)
        with torch.no_grad():
            g = model.generate(**ids, max_new_tokens=x.max_new, do_sample=False, pad_token_id=tok.pad_token_id)
        new = g[0][ids["input_ids"].shape[1]:]
        out = tok.decode(new, skip_special_tokens=True)
        s = checks(out, p["truth"])
        scored.append(s)
        cut = int(len(new) >= x.max_new and int(new[-1]) != tok.eos_token_id)
        rows.append({"subject": p["subject"], "domain": p.get("domain"), "output": out, "cut": cut,
                     "truth": p["completion"].strip(), **{k: "" if v is None else v for k, v in s.items()}})
    tot = totals(scored)
    tot["cut"] = (sum(r["cut"] for r in rows), len(rows))
    # one file pair per (model, eval set): SV-5 and SV-6 no longer overwrite each other
    tag = ("base" if x.base_only else "lora") + "_" + os.path.splitext(os.path.basename(x.eval))[0]
    keys = ["subject", "domain", "output", "cut", "truth", "json", "caption exact", "caption word F1", "short", "unit",
            "no_add"]
    with open(os.path.join(x.run, "eval_rows_%s.csv" % tag), "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=keys, lineterminator="\n")
        w.writeheader()
        w.writerows(rows)
    with open(os.path.join(x.run, "eval_%s.csv" % tag), "w", newline="") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(["proposer", "metric", "score", "n"])
        for k, (a, n) in tot.items():
            w.writerow([tag, k, "%.4f" % (a / n), n])
            print("%-5s %-16s %.3f (n=%d)" % (tag, k, a / n, n))


if __name__ == "__main__":
    main()
