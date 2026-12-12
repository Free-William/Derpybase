# SPDX-License-Identifier: Apache-2.0
# DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
"""LoRA fine-tune of a small open model on the savant's instruction pairs (EXPERIMENT; made to run on BEAST).

  python lora/train_lora.py TRAIN_SFT.jsonl OUT_DIR [--base Qwen/Qwen2.5-0.5B-Instruct] [--steps 600]
  python lora/train_lora.py TRAIN_SFT.jsonl OUT_DIR --smoke      a tiny random model + tokenizer built offline,
                                                                  to prove the pipeline runs without any download

Only the adapter is trained (rank 16 on the attention projections); the base stays frozen, and the loss is taken on
the completion only. Writes OUT_DIR/adapter (peft), OUT_DIR/train_log.csv (step, loss, seconds) and
OUT_DIR/run.json (base model, its revision, seed, steps, data digest), so the run is a row like any other.
Works on CPU (slow: expect a few hours for 600 steps at 0.5B) or a CUDA GPU (minutes).
"""
import argparse
import csv
import hashlib
import json
import os
import random
import time

import torch


def load_pairs(path):
    return [json.loads(l) for l in open(path, encoding="utf-8")]


def smoke_model(pairs, out_dir):
    """A 2-layer Llama with a byte-level BPE tokenizer trained on the pairs themselves: no network needed."""
    from tokenizers import Tokenizer, models, pre_tokenizers, trainers, decoders
    from transformers import LlamaConfig, LlamaForCausalLM, PreTrainedTokenizerFast
    tok = Tokenizer(models.BPE(unk_token="<unk>"))
    tok.pre_tokenizer = pre_tokenizers.ByteLevel(add_prefix_space=False)
    tok.decoder = decoders.ByteLevel()
    tok.train_from_iterator([p["prompt"] + p["completion"] for p in pairs],
                            trainers.BpeTrainer(vocab_size=2000, special_tokens=["<unk>", "<pad>", "<eos>"]))
    hf = PreTrainedTokenizerFast(tokenizer_object=tok, unk_token="<unk>", pad_token="<pad>", eos_token="<eos>")
    cfg = LlamaConfig(vocab_size=hf.vocab_size, hidden_size=64, intermediate_size=128, num_hidden_layers=2,
                      num_attention_heads=4, num_key_value_heads=4, max_position_embeddings=512,
                      pad_token_id=hf.pad_token_id, eos_token_id=hf.eos_token_id)
    torch.manual_seed(0)
    model = LlamaForCausalLM(cfg)
    base = os.path.join(out_dir, "smoke-base")
    model.save_pretrained(base)
    hf.save_pretrained(base)
    return base


def encode(tok, p, max_len):
    a = tok(p["prompt"], add_special_tokens=False)["input_ids"]
    b = tok(p["completion"], add_special_tokens=False)["input_ids"] + [tok.eos_token_id]
    ids = (a + b)[:max_len]
    labels = ([-100] * len(a) + b)[:max_len]
    return ids, labels


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("train")
    ap.add_argument("out")
    ap.add_argument("--base", default="Qwen/Qwen2.5-0.5B-Instruct")
    ap.add_argument("--steps", type=int, default=600)
    ap.add_argument("--batch", type=int, default=8)
    ap.add_argument("--lr", type=float, default=2e-4)
    ap.add_argument("--max-len", type=int, default=384)
    ap.add_argument("--seed", type=int, default=0)
    ap.add_argument("--smoke", action="store_true")
    x = ap.parse_args(argv)
    from peft import LoraConfig, get_peft_model
    from transformers import AutoModelForCausalLM, AutoTokenizer
    random.seed(x.seed)
    torch.manual_seed(x.seed)
    os.makedirs(x.out, exist_ok=True)
    pairs = load_pairs(x.train)
    base = smoke_model(pairs, x.out) if x.smoke else x.base
    tok = AutoTokenizer.from_pretrained(base)
    if tok.pad_token is None:
        tok.pad_token = tok.eos_token
    dev = "cuda" if torch.cuda.is_available() else "cpu"
    model = AutoModelForCausalLM.from_pretrained(base, torch_dtype=torch.float32).to(dev)
    targets = ["q_proj", "k_proj", "v_proj", "o_proj"]
    model = get_peft_model(model, LoraConfig(r=16, lora_alpha=32, lora_dropout=0.05, target_modules=targets,
                                             task_type="CAUSAL_LM"))
    data = [encode(tok, p, x.max_len) for p in pairs]
    opt = torch.optim.AdamW([p for p in model.parameters() if p.requires_grad], lr=x.lr)
    log, t0 = [], time.time()
    model.train()
    for step in range(1, x.steps + 1):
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
            log.append({"step": step, "loss": "%.4f" % loss.item(), "seconds": "%.1f" % (time.time() - t0)})
            print(log[-1])
    model.save_pretrained(os.path.join(x.out, "adapter"))
    tok.save_pretrained(os.path.join(x.out, "adapter"))
    with open(os.path.join(x.out, "train_log.csv"), "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=["step", "loss", "seconds"], lineterminator="\n")
        w.writeheader()
        w.writerows(log)
    digest = hashlib.sha256(open(x.train, "rb").read()).hexdigest()
    rev = getattr(getattr(model, "config", None), "_commit_hash", None)
    json.dump({"base": base, "base_revision": rev, "smoke": x.smoke, "steps": x.steps, "batch": x.batch, "lr": x.lr,
               "seed": x.seed, "device": dev, "train_sha256": digest, "pairs": len(pairs),
               "seconds": round(time.time() - t0, 1)}, open(os.path.join(x.out, "run.json"), "w"), indent=1)


if __name__ == "__main__":
    main()
