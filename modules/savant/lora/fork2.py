# SPDX-License-Identifier: Apache-2.0
# DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
"""Fork 2 of the savant LoRA kit (EXPERIMENT): a per-column caption chooser, v0 or the LoRA, by confidence.

  python lora/fork2.py CKPT_DIR OUT_DIR          e.g. work/fork1/ckpt-100 work/fork2

Run from modules/savant after fork1.py. Two confidence signals per column:
- v0 coverage: the share of the column name's words that v0's word table knows. v0's caption row has a fixed confidence
  of 1.0, so its own note ("word table: t->w ...") is the only signal it gives;
- LoRA probability: the geometric mean of the LoRA's token probabilities over its caption (greedy decoding).
The chooser takes the LoRA's caption when v0 coverage < A and LoRA probability >= B, else v0's. A and B are picked
on the validation slice only (sft_held pairs 200..299) by caption word F1; ties go to the rule that switches less.
Single-signal rules and a per-column oracle (the better of the two, a ceiling no rule can beat) are reported too.
Descriptions are the LoRA's throughout, so only captions are scored here.
"""
import argparse
import csv
import json
import os
import sys

import torch

HERE = os.path.dirname(os.path.abspath(__file__))
SAV = os.path.dirname(HERE)
sys.path.insert(0, SAV)
sys.path.insert(0, HERE)
import evaluate  # noqa: E402
import savant  # noqa: E402
from fork1 import pairs_with_v0, parse  # noqa: E402
from make_sft import prompt_for  # noqa: E402


def v0_coverage(corpus, sv):
    """{prompt: share of the column name's words that v0's word table knows}. Keyed by the pair's prompt (table,
    column, type, values, role), so a subject that repeats across warehouses keeps its own warehouse's value."""
    cov = {}
    for wh in corpus:
        props = {}
        for r in sv.propose(wh):
            props.setdefault(r["subject"], {})[r["attr"]] = r
        for t in wh["tables"]:
            for c in t["columns"]:
                s = "column:%s.%s" % (t["name"], c["name"])
                p = props.get(s, {})
                role = p["role"]["value"] if "role" in p else "?"
                summ = p["summarize"]["value"] if "summarize" in p else None
                note = str(p["caption"]["note"]) if "caption" in p else ""
                toks = [w.split("->")[0] for w in note.split("word table:", 1)[-1].split() if "->" in w]
                cov[prompt_for(t["name"], c, role, summ)] = (sum(w in sv.words for w in toks) / len(toks)) \
                    if toks else 0.0
    return cov


def gen_with_conf(model, tok, prompts, dev, bs=16):
    """Greedy outputs plus the geometric-mean probability of the tokens that spell the caption."""
    tok.padding_side = "left"
    outs, confs = [], []
    for i in range(0, len(prompts), bs):
        enc = tok(prompts[i:i + bs], return_tensors="pt", padding=True, add_special_tokens=False).to(dev)
        with torch.no_grad():
            g = model.generate(**enc, max_new_tokens=96, do_sample=False, pad_token_id=tok.pad_token_id,
                               output_scores=True, return_dict_in_generate=True)
        lp = model.compute_transition_scores(g.sequences, g.scores, normalize_logits=True)
        new = g.sequences[:, enc["input_ids"].shape[1]:]
        for j in range(new.shape[0]):
            ids = new[j].tolist()
            text = tok.decode(ids, skip_special_tokens=True)
            outs.append(text)
            cut = text.find('"description"')
            cut = len(text) if cut < 0 else cut
            k, acc = 0, []
            while k < len(ids) and len(tok.decode(ids[:k + 1], skip_special_tokens=True)) <= cut:
                acc.append(float(lp[j, k]))
                k += 1
            confs.append(float(torch.tensor(acc).mean().exp()) if acc else 0.0)
    return outs, confs


def caption_f1s(ps, outs):
    lo, v0 = [], []
    for p, out in zip(ps, outs):
        cap, _ = parse(out)
        lo.append((cap or "", evaluate.tokf1(cap or "", p["truth"]["caption"]),
                   int((cap or "").lower() == p["truth"]["caption"].lower())))
        v0.append((p["v0_caption"], evaluate.tokf1(p["v0_caption"], p["truth"]["caption"]),
                   int(p["v0_caption"].lower() == p["truth"]["caption"].lower())))
    return lo, v0


def apply(rule, items):
    a, b = rule
    picks = [("lora" if (it["v0_cov"] < a and it["lora_p"] >= b) else "v0") for it in items]
    f1 = sum(it[k + "_f1"] for it, k in zip(items, picks)) / len(items)
    ex = sum(it[k + "_exact"] for it, k in zip(items, picks)) / len(items)
    return f1, ex, picks.count("lora")


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("ckpt")
    ap.add_argument("out")
    ap.add_argument("--base", default="Qwen/Qwen2.5-0.5B-Instruct")
    x = ap.parse_args(argv)
    from peft import PeftModel
    from transformers import AutoModelForCausalLM, AutoTokenizer
    os.makedirs(x.out, exist_ok=True)
    sv = savant.Savant(SAV)
    load = lambda p: [json.loads(l) for l in open(p, encoding="utf-8")]  # noqa: E731
    sets = {}
    for tag, path, lim in (("held", "work/held.jsonl", 300), ("heronwood", "work/heronwood/heronwood.json", 6000)):
        corpus = load(path)
        cov = v0_coverage(corpus, sv)
        ps = pairs_with_v0(corpus, sv, lim)
        sets[tag] = (ps, cov)
    dev = "cuda"
    tok = AutoTokenizer.from_pretrained(x.base)
    if tok.pad_token is None:
        tok.pad_token = tok.eos_token
    base = AutoModelForCausalLM.from_pretrained(x.base, dtype=torch.bfloat16)
    model = PeftModel.from_pretrained(base, x.ckpt).to(dev).eval()

    items = {}
    for tag, (ps, cov) in sets.items():
        outs, confs = gen_with_conf(model, tok, [p["prompt"] for p in ps], dev)
        lo, v0 = caption_f1s(ps, outs)
        rows = []
        for p, o, c, l, v in zip(ps, outs, confs, lo, v0):
            rows.append({"subject": p["subject"], "domain": p.get("domain"), "truth_caption": p["truth"]["caption"],
                         "v0_caption": v[0], "lora_caption": l[0], "v0_cov": cov[p["prompt"]],
                         "lora_p": c, "v0_f1": v[1], "lora_f1": l[1], "v0_exact": v[2], "lora_exact": l[2]})
        items[tag] = rows
    held = items["held"]
    val, test, heron = held[200:300], held[:200], items["heronwood"]

    A = [0.0, 0.25, 0.5, 0.75, 0.999, 1.01]           # 0.0 = never LoRA; 1.01 = coverage ignored
    B = sorted(set([0.0] + [round(q, 3) for q in
                            torch.quantile(torch.tensor([r["lora_p"] for r in val]),
                                           torch.linspace(0, 1, 11)).tolist()] + [1.01]))
    grid = []
    for a in A:
        for b in B:
            f1, ex, n = apply((a, b), val)
            grid.append({"A": a, "B": b, "val_caption_F1": round(f1, 4), "val_exact": round(ex, 4), "switches": n})
    best = max(grid, key=lambda g: (g["val_caption_F1"], -g["switches"]))
    rule = (best["A"], best["B"])
    print("picked on validation: A=%s B=%s (val F1 %.3f, %d of 100 switched)" % (rule[0], rule[1],
                                                                                best["val_caption_F1"],
                                                                                best["switches"]), flush=True)
    named = {"v0 alone": (0.0, 1.01), "LoRA alone": (1.01, 0.0), "chooser (picked on val)": rule}
    # best single-signal rules, also picked on validation only
    cov_only = max((g for g in grid if g["B"] == 0.0), key=lambda g: (g["val_caption_F1"], -g["switches"]))
    p_only = max((g for g in grid if g["A"] == 1.01), key=lambda g: (g["val_caption_F1"], -g["switches"]))
    named["coverage only (val)"] = (cov_only["A"], 0.0)
    named["LoRA prob only (val)"] = (1.01, p_only["B"])
    summary = []
    for tag, its in (("validation", val), ("held", test), ("heronwood", heron)):
        for name, r in named.items():
            f1, ex, n = apply(r, its)
            summary.append({"set": tag, "proposer": name, "A": r[0], "B": r[1], "caption exact": round(ex, 4),
                            "caption word F1": round(f1, 4), "switched to LoRA": n, "n": len(its)})
        orf1 = sum(max(i["v0_f1"], i["lora_f1"]) for i in its) / len(its)
        orex = sum(max(i["v0_exact"], i["lora_exact"]) for i in its) / len(its)
        summary.append({"set": tag, "proposer": "oracle (ceiling)", "A": "", "B": "", "caption exact": round(orex, 4),
                        "caption word F1": round(orf1, 4), "switched to LoRA": "", "n": len(its)})
    for s in summary:
        print("%-10s %-24s exact %.3f  F1 %.3f  switched %s/%d" % (s["set"], s["proposer"], s["caption exact"],
                                                                   s["caption word F1"], s["switched to LoRA"],
                                                                   s["n"]), flush=True)

    def dump(name, rs):
        with open(os.path.join(x.out, name), "w", newline="", encoding="utf-8") as f:
            w = csv.DictWriter(f, fieldnames=list(rs[0].keys()), lineterminator="\n")
            w.writeheader()
            w.writerows(rs)
    dump("grid_validation.csv", grid)
    dump("scores.csv", summary)
    dump("rows.csv", [dict(r, set=t) for t, rs in (("held_test", test), ("validation", val), ("heronwood", heron))
                      for r in rs])
    json.dump({"ckpt": x.ckpt, "rule": {"A_v0_coverage_below": rule[0], "B_lora_prob_at_least": rule[1]},
               "picked_on": "sft_held pairs 200..299, caption word F1, ties to fewer switches"},
              open(os.path.join(x.out, "run.json"), "w"), indent=1)


if __name__ == "__main__":
    main()
