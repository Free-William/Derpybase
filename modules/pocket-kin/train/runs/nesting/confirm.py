"""Does the grouping fix hold on fresh questions? The first test suggested it after the answers were in; here the rule
comes first.

  python confirm.py build | selftest | run OUT NAME=ADAPTER [NAME=ADAPTER ...] | score

The rule, no model in it: cut the question every two sentences; a lone last sentence joins the group before it; translate
each group alone; drop a last "done your way" line from every group but the final one when that group's English has no
such job (no question here has one before the end); join.
"""
import collections
import csv
import json
import os
import random
import sys

import nesting as N

SEED, F = 20261221, os.path.join(N.HERE, "confirm-asks.csv")


def build():
    rng = random.Random(SEED)
    with open(os.path.join(N.HERE, "asks.csv"), encoding="utf-8") as f:
        old = {(r["source"], r["sentences"]) for r in csv.DictReader(f)}
    out = []
    for n in N.LENGTHS:
        k = 0
        while k < N.EACH:
            src, sents, plan, _ = N.chain(rng, n)
            if (src, " | ".join(sents)) in old:
                continue
            old.add((src, " | ".join(sents)))
            k += 1
            out.append({"id": "C%02d-%02d" % (n, k), "steps": n, "source": src, "sentences": " | ".join(sents), "plan": json.dumps(plan)})
    with open(F, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, out[0], lineterminator="\n")
        w.writeheader()
        w.writerows(out)
    print(len(out), "fresh asks")


def asks():
    with open(F, encoding="utf-8") as f:
        return [dict(r, steps=int(r["steps"]), sents=r["sentences"].split(" | "), gold=N.lines(json.loads(r["plan"]))) for r in csv.DictReader(f)]


def pairs(r):
    s = r["sents"]
    g = [s[i:i + 2] for i in range(0, len(s), 2)]
    if len(g) > 1 and len(g[-1]) == 1:
        g[-2:] = [g[-2] + g[-1]]
    return ["Use the %s. %s" % (r["source"], " ".join(g[0]))] + ["Use the group %d result. %s" % (k, " ".join(p)) for k, p in enumerate(g[1:], 1)]


def tidy(said):
    out = []
    for k, s in enumerate(said):
        L = s.splitlines()
        out.append("\n".join(L[:-1]) if k < len(said) - 1 and len(L) > 1 and " done your way" in L[-1] else s)
    return out


def run(out, who):
    import torch
    from peft import PeftModel
    from transformers import AutoModelForCausalLM, AutoTokenizer, BitsAndBytesConfig
    import translator as X
    base = "Qwen/Qwen3.5-4B"
    tok = AutoTokenizer.from_pretrained(base)
    q = BitsAndBytesConfig(load_in_4bit=True, bnb_4bit_quant_type="nf4", bnb_4bit_compute_dtype=torch.bfloat16)
    model = AutoModelForCausalLM.from_pretrained(base, quantization_config=q, torch_dtype=torch.bfloat16, device_map={"": 0})
    for i, (name, path) in enumerate(who):
        model = model.load_adapter(path, adapter_name=name) and model if i else PeftModel.from_pretrained(model, path, adapter_name=name)
    model.eval()
    system, pre, A = X.system(), N.prefix(), asks()
    with open(out, "w", encoding="utf-8", newline="\n") as f:
        for name, _ in who:
            model.set_adapter(name)
            for way in ("flat", "pairs"):
                parts = [["Use the %s. %s" % (r["source"], " ".join(r["sents"]))] if way == "flat" else pairs(r) for r in A]
                by, got = {}, {}
                for p in dict.fromkeys(p for ps in parts for p in ps):
                    ids = tok.apply_chat_template([{"role": "system", "content": system}, {"role": "user", "content": pre + p}],
                                                  add_generation_prompt=True, enable_thinking=False, return_dict=False)
                    by.setdefault(len(ids), []).append((p, ids))
                for _, rows in sorted(by.items()):
                    for k in range(0, len(rows), 8):
                        some = rows[k:k + 8]
                        ids = torch.tensor([r[1] for r in some], device=model.device)
                        with torch.no_grad():
                            g = model.generate(ids, attention_mask=torch.ones_like(ids), max_new_tokens=700, do_sample=False,
                                               eos_token_id=tok.eos_token_id, pad_token_id=tok.pad_token_id)
                        for (p, _), x in zip(some, g[:, ids.shape[1]:]):
                            got[p] = tok.decode(x, skip_special_tokens=True).strip()
                for r, ps in zip(A, parts):
                    f.write(json.dumps({"who": name, "way": way, "id": r["id"], "parts": ps, "said": [got[p] for p in ps]}) + "\n")
                f.flush()
                print(name, way, flush=True)


def score():
    import translator as X
    A = {r["id"]: r for r in asks()}
    by = collections.defaultdict(lambda: [0, 0])
    with open(os.path.join(N.HERE, "confirm-replies.jsonl"), encoding="utf-8") as f:
        for r in map(json.loads, f):
            a = A[r["id"]]
            gold = X.steps_of(a["gold"])
            for way, said in ((r["way"], r["said"]),) + ((("pairs, tidied", tidy(r["said"])),) if r["way"] == "pairs" else ()):
                plan = said[0] if len(said) == 1 else N.join(said)
                b = by[r["who"], way, a["steps"]]
                b[0] += 1
                b[1] += N.right(X.steps_of(plan), gold)
    with open(os.path.join(N.HERE, "confirm-summary.csv"), "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(["who", "way", "steps", "asks", "right_result"])
        w.writerows([*k, *v] for k, v in by.items())
    print("right result, by steps".ljust(26), *["%5d" % n for n in N.LENGTHS])
    for w in dict.fromkeys(k[:2] for k in by):
        print(("%s %s" % w).ljust(26), *["%5s" % ("%d/%d" % tuple(by[w + (n,)][::-1])) for n in N.LENGTHS])


def selftest():
    import translator as X
    ok = 0
    for r in asks():
        plan, gold, size, ps, i = json.loads(r["plan"]), X.steps_of(r["gold"]), [p.count(".") - 1 for p in pairs(r)], [], 0
        for k, n in enumerate(size):
            part = [list(s) for s in plan[i:i + n]]
            if k:
                part[0][2] = "group %d result" % k
            ps.append(N.lines(part))
            i += n
        ok += i == len(plan) and X.steps_of(N.join(tidy(ps))) == gold and N.right(gold, gold)
    print("gold, cut by the rule, tidied and joined, equals gold:", ok, "of", len(asks()))


if __name__ == "__main__":
    c = sys.argv[1]
    run(sys.argv[2], [a.split("=", 1) for a in sys.argv[3:]]) if c == "run" else {"build": build, "score": score, "selftest": selftest}[c]()
