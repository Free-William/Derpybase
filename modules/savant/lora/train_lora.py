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
    if "messages" in p:   # chat examples (pocket kin): the model's own chat template, loss on the last turn only
        if getattr(tok, "chat_template", None):
            prompt = tok.apply_chat_template(p["messages"][:-1], add_generation_prompt=True, tokenize=False,
                                             enable_thinking=False)
        else:   # the offline smoke tokenizer has no template
            prompt = "".join("%s: %s\n" % (m["role"], m["content"]) for m in p["messages"][:-1]) + "assistant: "
        p = {"prompt": prompt, "completion": p["messages"][-1]["content"]}
    a = tok(p["prompt"], add_special_tokens=False)["input_ids"]
    b = tok(p["completion"], add_special_tokens=False)["input_ids"] + [tok.eos_token_id]
    ids = (a + b)[:max_len]
    labels = ([-100] * len(a) + b)[:max_len]
    return ids, labels


def padded(n, to):
    return -(-n // to) * to


def pieces(batch, budget, pad_to=1):
    """The batch, longest first, cut so each piece is at most `budget` tokens once padded (one example is never cut)."""
    out = []
    for e in sorted(batch, key=lambda e: -len(e[0])):
        if out and (not budget or padded(len(out[-1][0][0]), pad_to) * (len(out[-1]) + 1) <= budget):
            out[-1].append(e)
        else:
            out.append([e])
    return out


def answer_loss(model, ids, att, want, chunk=128):
    """Summed cross entropy over the answer tokens only. A big vocabulary (248k words here) makes scores for every
    position cost gigabytes, so only answer positions are scored, `chunk` at a time, and each chunk's scores are worked
    out again on the way back instead of being kept. Same loss and gradient as scoring everything."""
    from torch.utils.checkpoint import checkpoint
    lm = model.get_base_model()
    use = want != -100
    h, y, head = lm.model(input_ids=ids, attention_mask=att).last_hidden_state[:, :-1][use], want[use], lm.get_output_embeddings()

    def part(h, y):
        return torch.nn.functional.cross_entropy(head(h).float(), y, reduction="sum")
    return sum(checkpoint(part, h[i:i + chunk], y[i:i + chunk], use_reentrant=False) for i in range(0, len(y), chunk))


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
    ap.add_argument("--micro-tokens", type=int, default=0,
                    help="split a batch into pieces of at most this many padded tokens, to fit a small card (0: never)")
    ap.add_argument("--pad-to", type=int, default=1,
                    help="round each piece's length up to a multiple of this, so compiled layers meet few shapes")
    ap.add_argument("--gpu-gb", type=float, default=0,
                    help="never hold more than this much card memory: PyTorch then hands back its spare blocks instead of "
                         "spilling into the computer's memory, which Windows allows and which is many times slower")
    ap.add_argument("--save-every", type=int, default=0, help="also write OUT_DIR/adapter and the log every N steps")
    ap.add_argument("--smoke", action="store_true")
    ap.add_argument("--bits", type=int, default=0, help="4: load the base in 4 bits (QLoRA, needs bitsandbytes)")
    ap.add_argument("--dtype", default="fp32", choices=["fp32", "bf16"])
    ap.add_argument("--targets", default="attention", choices=["attention", "all-linear"])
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
    if dev == "cuda" and x.gpu_gb:
        torch.cuda.set_per_process_memory_fraction(min(1.0, x.gpu_gb * 2**30 / torch.cuda.get_device_properties(0).total_memory))
    dtype = torch.bfloat16 if x.dtype == "bf16" else torch.float32
    if x.bits == 4 and not x.smoke:
        from peft import prepare_model_for_kbit_training
        from transformers import BitsAndBytesConfig
        q = BitsAndBytesConfig(load_in_4bit=True, bnb_4bit_quant_type="nf4", bnb_4bit_compute_dtype=dtype)
        model = AutoModelForCausalLM.from_pretrained(base, quantization_config=q, torch_dtype=dtype, device_map={"": 0})
        model = prepare_model_for_kbit_training(model, use_gradient_checkpointing=True)
        if dtype == torch.bfloat16:   # peft raises the frozen word table to 32 bits: 1.2 GB a small card needs
            for name, w in model.named_parameters():
                if w.dtype == torch.float32 and ("embed" in name or "lm_head" in name):
                    w.data = w.data.to(dtype)
            torch.cuda.empty_cache()
    else:
        model = AutoModelForCausalLM.from_pretrained(base, torch_dtype=dtype).to(dev)
    targets = ["q_proj", "k_proj", "v_proj", "o_proj"] if x.targets == "attention" else "all-linear"
    model = get_peft_model(model, LoraConfig(r=16, lora_alpha=32, lora_dropout=0.05, target_modules=targets,
                                             task_type="CAUSAL_LM"))
    data = [encode(tok, p, x.max_len) for p in pairs]
    opt = torch.optim.AdamW([p for p in model.parameters() if p.requires_grad], lr=x.lr)
    log, t0 = [], time.time()
    model.train()

    def save():
        model.save_pretrained(os.path.join(x.out, "adapter"))
        with open(os.path.join(x.out, "train_log.csv"), "w", newline="") as f:
            w = csv.DictWriter(f, fieldnames=["step", "loss", "seconds"], lineterminator="\n")
            w.writeheader()
            w.writerows(log)

    for step in range(1, x.steps + 1):
        batch = random.sample(data, min(x.batch, len(data)))
        # A batch with a long example is run in pieces that fit the card. Each piece's loss is a share of the whole
        # batch's answer tokens, so the gradient is the same mean as running it in one go.
        total, loss = sum(y != -100 for _, l in batch for y in l[1:]), 0.0
        for part in pieces(batch, x.micro_tokens, x.pad_to):
            n = padded(max(len(i) for i, _ in part), x.pad_to)
            ids = torch.tensor([i + [tok.pad_token_id] * (n - len(i)) for i, _ in part], device=dev)
            lab = torch.tensor([l + [-100] * (n - len(l)) for _, l in part], device=dev)
            att = (torch.arange(n, device=dev)[None, :] < torch.tensor([len(i) for i, _ in part], device=dev)[:, None])
            want = lab[:, 1:]
            if not (want != -100).any():   # the cut at --max-len left no answer in this piece
                continue
            part_loss = answer_loss(model, ids, att.long(), want) / total
            part_loss.backward()
            loss += part_loss.item()
        opt.step()
        opt.zero_grad()
        if step % 10 == 0 or step == 1:
            log.append({"step": step, "loss": "%.4f" % loss, "seconds": "%.1f" % (time.time() - t0)})
            print(log[-1], "held %.1f GB" % (torch.cuda.memory_reserved() / 2**30) if dev == "cuda" else "")
        if x.save_every and step % x.save_every == 0:
            save()
    save()
    tok.save_pretrained(os.path.join(x.out, "adapter"))
    digest = hashlib.sha256(open(x.train, "rb").read()).hexdigest()
    rev = getattr(getattr(model, "config", None), "_commit_hash", None)
    json.dump({"base": base, "base_revision": rev, "smoke": x.smoke, "steps": x.steps, "batch": x.batch, "micro_tokens": x.micro_tokens, "pad_to": x.pad_to, "gpu_gb": x.gpu_gb, "max_len": x.max_len, "lr": x.lr,
               "seed": x.seed, "device": dev, "bits": x.bits, "dtype": x.dtype, "targets": x.targets, "train_sha256": digest, "pairs": len(pairs),
               "seconds": round(time.time() - t0, 1)}, open(os.path.join(x.out, "run.json"), "w"), indent=1)


if __name__ == "__main__":
    main()
