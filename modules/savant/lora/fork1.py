# SPDX-License-Identifier: Apache-2.0
# DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
"""Fork 1 of the savant LoRA kit (EXPERIMENT): the same kit and data, but bf16, early stopping, and a split of the work.

  python lora/fork1.py OUT_DIR [--checkpoints 100,150,200] [--base Qwen/Qwen2.5-0.5B-Instruct]

Run from modules/savant after run_all.py and make_sft.py have filled work/. Differences from train_lora.py:
- the base is loaded in bf16, while the LoRA weights stay fp32 (same rank, targets, lr, batch, seed);
- training stops at the last checkpoint. Each checkpoint is scored on a VALIDATION slice: sft_held.jsonl
  pairs 200..299, which eval_lora.py never scores (it takes the first 200). The best checkpoint is picked there, so
  the held-out test numbers stay clean. Pick score = mean(caption word F1, description word F1);
- the best checkpoint is then scored on held-out (first 200) and Heronwood three ways: the LoRA alone; v0's caption
  plus the LoRA's description ("combo"); and v0's caption alone (description scores n/a).
Scores use eval_lora.checks, plus a description word F1 against the truth. Every output is kept as a row.
"""
import argparse
import csv
import json
import os
import random
import sys
import time

import torch

HERE = os.path.dirname(os.path.abspath(__file__))
SAV = os.path.dirname(HERE)
sys.path.insert(0, SAV)
sys.path.insert(0, HERE)
import evaluate  # noqa: E402
import savant  # noqa: E402
from eval_lora import checks  # noqa: E402
from make_sft import prompt_for  # noqa: E402
from train_lora import encode  # noqa: E402


def pairs_with_v0(corpus, sv, limit, seed=0):
    """make_sft.pairs, line for line, plus v0's own caption for each pair (same order: same list, same shuffle)."""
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
                            "subject": s, "domain": wh.get("domain"), "truth": tr,
                            "v0_caption": str(p.get("caption") or "")})
    rnd.shuffle(out)
    return out[:limit]


def parse(out):
    try:
        j = json.loads(out.strip().split("\n")[0])
        return str(j.get("caption", "")), str(j.get("description", ""))
    except Exception:
        return None, None


def generate(model, tok, prompts, dev, bs=16):
    tok.padding_side = "left"
    outs = []
    for i in range(0, len(prompts), bs):
        enc = tok(prompts[i:i + bs], return_tensors="pt", padding=True, add_special_tokens=False).to(dev)
        with torch.no_grad():
            g = model.generate(**enc, max_new_tokens=96, do_sample=False, pad_token_id=tok.pad_token_id)
        outs += tok.batch_decode(g[:, enc["input_ids"].shape[1]:], skip_special_tokens=True)
    return outs


def score(rows_out, pairs, outs, tag, kind):
    """kind: lora | combo | v0. Returns {metric: (mean, n)} and appends one row per pair."""
    tot = {}
    for p, out in zip(pairs, outs):
        cap, desc = parse(out)
        if kind == "combo" and cap is not None:
            out = json.dumps({"caption": p["v0_caption"], "description": desc})
        if kind == "v0":
            out = json.dumps({"caption": p["v0_caption"], "description": ""})
        s = checks(out, p["truth"])
        if kind == "v0":   # v0 writes no description: only its caption is scored
            s = {"caption exact": s["caption exact"], "caption word F1": s["caption word F1"]}
        else:
            _, d = parse(out)
            s["description word F1"] = evaluate.tokf1(d or "", p["truth"]["description"]) if d is not None else 0.0
        rows_out.append({"set": tag, "kind": kind, "subject": p["subject"], "domain": p.get("domain"),
                         "output": out, "truth": p["completion"].strip(),
                         **{k: "" if v is None else v for k, v in s.items()}})
        for k, v in s.items():
            if v is not None:
                tot.setdefault(k, []).append(v)
    return {k: (sum(v) / len(v), len(v)) for k, v in tot.items()}


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("out")
    ap.add_argument("--base", default="Qwen/Qwen2.5-0.5B-Instruct")
    ap.add_argument("--checkpoints", default="100,150,200")
    ap.add_argument("--batch", type=int, default=8)
    ap.add_argument("--lr", type=float, default=2e-4)
    ap.add_argument("--max-len", type=int, default=384)
    ap.add_argument("--seed", type=int, default=0)
    x = ap.parse_args(argv)
    from peft import LoraConfig, PeftModel, get_peft_model
    from transformers import AutoModelForCausalLM, AutoTokenizer
    os.makedirs(x.out, exist_ok=True)
    cks = sorted(int(c) for c in x.checkpoints.split(","))
    sv = savant.Savant(SAV)
    load = lambda p: [json.loads(l) for l in open(p, encoding="utf-8")]  # noqa: E731
    train = load("work/sft_train.jsonl")
    held = pairs_with_v0(load("work/held.jsonl"), sv, 300)
    heron = pairs_with_v0(load("work/heronwood/heronwood.json"), sv, 6000)
    # the rebuilt pairs must be the very pairs make_sft wrote, or the comparison with the first run is off
    assert [p["prompt"] for p in held] == [p["prompt"] for p in load("work/sft_held.jsonl")], "held pairs differ"
    assert [p["prompt"] for p in heron] == [p["prompt"] for p in load("work/sft_heronwood.jsonl")], "heron differ"
    val, test = held[200:300], held[:200]

    random.seed(x.seed)
    torch.manual_seed(x.seed)
    dev = "cuda"
    tok = AutoTokenizer.from_pretrained(x.base)
    if tok.pad_token is None:
        tok.pad_token = tok.eos_token
    model = AutoModelForCausalLM.from_pretrained(x.base, torch_dtype=torch.bfloat16).to(dev)
    model = get_peft_model(model, LoraConfig(r=16, lora_alpha=32, lora_dropout=0.05,
                                             target_modules=["q_proj", "k_proj", "v_proj", "o_proj"],
                                             task_type="CAUSAL_LM"))
    for p in model.parameters():   # adapter in fp32, frozen base in bf16
        if p.requires_grad:
            p.data = p.data.float()
    tok.padding_side = "right"
    data = [encode(tok, p, x.max_len) for p in train]
    opt = torch.optim.AdamW([p for p in model.parameters() if p.requires_grad], lr=x.lr)
    log, ck_rows, t0, train_s = [], [], time.time(), 0.0
    model.train()
    seg = time.time()
    for step in range(1, cks[-1] + 1):
        batch = random.sample(data, min(x.batch, len(data)))
        n = max(len(i) for i, _ in batch)
        ids = torch.tensor([i + [tok.pad_token_id] * (n - len(i)) for i, _ in batch], device=dev)
        lab = torch.tensor([l + [-100] * (n - len(l)) for _, l in batch], device=dev)
        att = (torch.arange(n, device=dev)[None, :] < torch.tensor([len(i) for i, _ in batch], device=dev)[:, None])
        loss = model(input_ids=ids, attention_mask=att.long(), labels=lab).loss
        loss.backward()
        opt.step()
        opt.zero_grad()
        if step % 10 == 0 or step == 1:
            log.append({"step": step, "loss": "%.4f" % loss.item(), "train_seconds": "%.1f" % (train_s + time.time() - seg)})
            print(log[-1], flush=True)
        if step in cks:
            train_s += time.time() - seg
            model.save_pretrained(os.path.join(x.out, "ckpt-%d" % step))
            model.eval()
            t1 = time.time()
            outs = generate(model, tok, [p["prompt"] for p in val], dev)
            tok.padding_side = "right"
            sc = score([], val, outs, "val", "lora")
            pick = (sc["caption word F1"][0] + sc["description word F1"][0]) / 2
            ck_rows.append({"step": step, "loss": "%.4f" % loss.item(), "pick_score": "%.4f" % pick,
                            **{k: "%.4f" % v[0] for k, v in sc.items()}, "eval_seconds": "%.1f" % (time.time() - t1)})
            print("checkpoint", ck_rows[-1], flush=True)
            model.train()
            seg = time.time()
    best = max(ck_rows, key=lambda r: float(r["pick_score"]))
    print("best checkpoint:", best["step"], flush=True)

    # score the best checkpoint fresh from disk, exactly as a user would load it
    del model
    torch.cuda.empty_cache()
    base = AutoModelForCausalLM.from_pretrained(x.base, torch_dtype=torch.bfloat16)
    model = PeftModel.from_pretrained(base, os.path.join(x.out, "ckpt-%s" % best["step"])).to(dev).eval()
    rows, summary = [], []
    for tag, ps in (("held", test), ("heronwood", heron)):
        outs = generate(model, tok, [p["prompt"] for p in ps], dev)
        for kind in ("lora", "combo", "v0"):
            for k, (v, n) in score(rows, ps, outs, tag, kind).items():
                summary.append({"set": tag, "kind": kind, "metric": k, "score": "%.4f" % v, "n": n})
                print("%-9s %-5s %-20s %.3f (n=%d)" % (tag, kind, k, v, n), flush=True)

    def dump(name, rs):
        with open(os.path.join(x.out, name), "w", newline="", encoding="utf-8") as f:
            keys = list(dict.fromkeys(k for r in rs for k in r))
            w = csv.DictWriter(f, fieldnames=keys, lineterminator="\n")
            w.writeheader()
            w.writerows(rs)
    dump("train_log.csv", log)
    dump("checkpoints.csv", ck_rows)
    dump("scores.csv", summary)
    dump("rows.csv", rows)
    json.dump({"base": x.base, "dtype": "bf16 base, fp32 adapter", "checkpoints": cks, "best_step": int(best["step"]),
               "pick": "mean(caption word F1, description word F1) on sft_held pairs 200..299",
               "batch": x.batch, "lr": x.lr, "seed": x.seed, "device": torch.cuda.get_device_name(0),
               "train_seconds": round(train_s, 1), "total_seconds": round(time.time() - t0, 1)},
              open(os.path.join(x.out, "run.json"), "w"), indent=1)


if __name__ == "__main__":
    main()
