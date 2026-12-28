# SPDX-License-Identifier: Apache-2.0
# DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
"""LoRA fine-tune of a small open model on the savant's instruction pairs (EXPERIMENT; made to run on BEAST).

  python lora/train_lora.py TRAIN_SFT.jsonl OUT_DIR [--base Qwen/Qwen2.5-0.5B-Instruct] [--steps 600]
  python lora/train_lora.py TRAIN_SFT.jsonl OUT_DIR --smoke      a tiny random model + tokenizer built offline,
                                                                  to prove the pipeline runs without any download

Only the adapter is trained (rank 16 on the attention projections); the base stays frozen, and the loss is taken on
the completion only. Writes OUT_DIR/adapter (peft), OUT_DIR/train_log.csv (step, loss, seconds) and
OUT_DIR/run.json (base model, its revision, seed, steps, data digest), so the run is a row like any other.

Two example shapes train: chat ({"messages": [...]}, what pocket kin's kin.py sft and hearth.py build; loss on the last
turn) and pairs ({"prompt", "completion"}, the savant's make_sft.py). Both go through the base model's own chat template
with thinking off when it has one (run.json "template"; eval_lora.py reads it, so train and eval agree). At --max-len
an example whose prompt leaves no room for a target token is not trained on, and one whose completion is cut is
counted: run.json records both (zero_label, truncated_completions) and the supervised tokens. A run where no example
has a target refuses to start, and a loss that isn't finite stops the run with its step (audit3 CX-03, CW-P1-4).
Works on CPU (slow: expect a few hours for 600 steps at 0.5B) or a CUDA GPU (minutes).
"""
import argparse
import csv
import hashlib
import json
import os
import random
import time


def load_pairs(path):
    return [json.loads(l) for l in open(path, encoding="utf-8")]


def smoke_model(pairs, out_dir):
    """A 2-layer Llama with a byte-level BPE tokenizer trained on the pairs themselves: no network needed."""
    import torch
    from tokenizers import Tokenizer, models, pre_tokenizers, trainers, decoders
    from transformers import LlamaConfig, LlamaForCausalLM, PreTrainedTokenizerFast
    tok = Tokenizer(models.BPE(unk_token="<unk>"))
    tok.pre_tokenizer = pre_tokenizers.ByteLevel(add_prefix_space=False)
    tok.decoder = decoders.ByteLevel()
    texts = [" ".join(m["content"] for m in p["messages"]) if "messages" in p else p["prompt"] + p["completion"]
             for p in pairs]
    tok.train_from_iterator(texts,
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
    """(ids, labels) for one example, prompt masked. The model's own chat template wraps the prompt when it has one,
    with thinking off; the offline smoke tokenizer has none, so a plain role: text form stands in."""
    msgs = p["messages"][:-1] if "messages" in p else [{"role": "user", "content": p["prompt"]}]
    completion = p["messages"][-1]["content"] if "messages" in p else p["completion"]
    if getattr(tok, "chat_template", None):
        prompt = tok.apply_chat_template(msgs, add_generation_prompt=True, tokenize=False, enable_thinking=False)
    elif "messages" in p:
        prompt = "".join("%s: %s\n" % (m["role"], m["content"]) for m in msgs) + "assistant: "
    else:
        prompt = p["prompt"]
    a = tok(prompt, add_special_tokens=False)["input_ids"]
    b = tok(completion, add_special_tokens=False)["input_ids"] + [tok.eos_token_id]
    ids = (a + b)[:max_len]
    labels = ([-100] * len(a) + b)[:max_len]
    return ids, labels


def encode_all(tok, pairs, max_len):
    """Every example encoded, and what the length limit did to them. An example with no target token left would add
    nothing but a nan to the loss, so it is left out and counted. A completion cut short (its end or EOS lost) is left
    out and counted too (audit 3 round 2, Codex BEAST): trained on, it teaches the model to stop mid-answer, or never
    to stop. No example that fits at all: refuse to start."""
    data, zero, cut = [], 0, 0
    for p in pairs:
        ids, labels = encode(tok, p, max_len)
        want = labels.count(-100)
        full = len(encode(tok, p, 10 ** 9)[0])
        if want == len(labels):
            zero += 1
            continue
        if full > max_len:
            cut += 1
            continue
        data.append((ids, labels))
    stats = {"max_len": max_len, "examples": len(pairs), "used": len(data), "zero_label": zero,
             "truncated_completions": cut, "supervised_tokens": sum(len(l) - l.count(-100) for _, l in data),
             "template": bool(getattr(tok, "chat_template", None))}
    if not data:
        raise SystemExit("no target token survives --max-len %d whole (with its EOS) in any of the %d examples: "
                         "nothing to train on" % (max_len, len(pairs)))
    if zero or cut:
        print("at --max-len %d: %d of %d examples left out: %d with no target token left, %d cut short"
              % (max_len, zero + cut, len(pairs), zero, cut))
    return data, stats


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
    ap.add_argument("--bits", type=int, default=0, help="4: load the base in 4 bits (QLoRA, needs bitsandbytes)")
    ap.add_argument("--dtype", default="fp32", choices=["fp32", "bf16"])
    ap.add_argument("--targets", default="attention", choices=["attention", "all-linear"])
    x = ap.parse_args(argv)
    import torch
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
    dtype = torch.bfloat16 if x.dtype == "bf16" else torch.float32
    if x.bits == 4 and not x.smoke:
        from peft import prepare_model_for_kbit_training
        from transformers import BitsAndBytesConfig
        q = BitsAndBytesConfig(load_in_4bit=True, bnb_4bit_quant_type="nf4", bnb_4bit_compute_dtype=dtype)
        model = AutoModelForCausalLM.from_pretrained(base, quantization_config=q, torch_dtype=dtype, device_map={"": 0})
        model = prepare_model_for_kbit_training(model, use_gradient_checkpointing=True)
    else:
        model = AutoModelForCausalLM.from_pretrained(base, torch_dtype=dtype).to(dev)
    targets = ["q_proj", "k_proj", "v_proj", "o_proj"] if x.targets == "attention" else "all-linear"
    model = get_peft_model(model, LoraConfig(r=16, lora_alpha=32, lora_dropout=0.05, target_modules=targets,
                                             task_type="CAUSAL_LM"))
    data, stats = encode_all(tok, pairs, x.max_len)
    opt = torch.optim.AdamW([p for p in model.parameters() if p.requires_grad], lr=x.lr)
    log, t0 = [], time.time()
    model.train()
    for step in range(1, x.steps + 1):
        batch = random.sample(data, min(x.batch, len(data)))
        n = max(len(i) for i, _ in batch)
        ids = torch.tensor([i + [tok.pad_token_id] * (n - len(i)) for i, _ in batch], device=dev)
        lab = torch.tensor([l + [-100] * (n - len(l)) for _, l in batch], device=dev)
        att = (torch.arange(n, device=dev)[None, :] < torch.tensor([len(i) for i, _ in batch], device=dev)[:, None])
        # Score only the positions the loss uses: the same loss, without vocabulary-wide scores for every prompt
        # token (about 3 GB at batch 4 x 768 on a 248k vocabulary).
        want = lab[:, 1:]
        keep = (want != -100).any(0).nonzero().squeeze(1)
        logits = model(input_ids=ids, attention_mask=att.long(), logits_to_keep=keep).logits
        loss = torch.nn.functional.cross_entropy(logits.float().flatten(0, 1), want[:, keep].flatten(),
                                                 ignore_index=-100)
        if not torch.isfinite(loss):
            raise SystemExit("loss is %s at step %d: stopping rather than training on it" % (loss.item(), step))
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
               "seed": x.seed, "device": dev, "bits": x.bits, "dtype": x.dtype, "targets": x.targets, "train_sha256": digest, "pairs": len(pairs),
               "seconds": round(time.time() - t0, 1), **stats}, open(os.path.join(x.out, "run.json"), "w"), indent=1)


if __name__ == "__main__":
    main()
