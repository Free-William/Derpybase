# The savant's language half: a LoRA kit (for BEAST)

The small savant decides structure: roles, links, aggregations. Captions on real names and descriptions take language. This kit fine-tunes a small open model, with only a LoRA adapter trained, to write `{"caption", "description"}` for one column from what the savant sees plus the role it proposed. It then scores that model against the base model alone and against savant v0.

**Status:** pipeline proven end to end in a cloud container with `--smoke`: a tiny random model and a tokenizer built offline (that container can't download model weights). No real base model has been trained yet: that's the BEAST run.

## Run it (BEAST, or any box with Python 3.10+)

```bash
pip install torch transformers peft tokenizers pyyaml numpy
cd modules/savant
python run_all.py --work work                                         # SV-1: rebuilds the savant; prints the score tables
python lora/make_sft.py work/train.jsonl work/sft_train.jsonl --max 6000
python lora/make_sft.py work/held.jsonl  work/sft_held.jsonl  --max 300
python lora/make_sft.py work/heronwood/heronwood.json work/sft_heronwood.jsonl
python lora/train_lora.py work/sft_train.jsonl work/run --smoke --steps 30     # SV-2: proves the pipeline, about 10 s
python lora/train_lora.py work/sft_train.jsonl work/run --steps 600            # SV-3: Qwen/Qwen2.5-0.5B-Instruct
python lora/eval_lora.py work/sft_held.jsonl work/run --base-only              # SV-4: base model alone
python lora/eval_lora.py work/sft_held.jsonl work/run                          # SV-5: with the adapter
python lora/eval_lora.py work/sft_heronwood.jsonl work/run                     # SV-6: real descriptions, unseen domain
```

Each eval writes its own pair of files, named for the model and the eval set (`eval_lora_sft_held.csv`, `eval_lora_sft_heronwood.csv`, ...).

Expected time for SV-3: minutes on a CUDA GPU, a few hours on CPU. `--base` takes any Hugging Face causal model (SmolLM2-360M-Instruct is a smaller try). `run.json` records the base model, its revision, the seed and the training data's SHA-256.

## What the kit guards against (audit3, 2026-12-26)

- **The length limit.** `train_lora.py` used to cut every example to `--max-len` from the right, so a long prompt could
  leave no target token at all (a nan loss) and a long completion lost its end and EOS without a word. Now an example
  with no target left is not trained on, a cut completion is counted, both go into `run.json` (`zero_label`,
  `truncated_completions`, `supervised_tokens`, `max_len`), a run with nothing to learn refuses to start, and a loss
  that isn't finite stops the run.
- **One prompt shape.** Both example shapes (`messages`, from pocket kin, and `prompt`/`completion`, from
  `make_sft.py`) go through the base model's chat template with thinking off when it has one; `run.json` says
  `template`, and `eval_lora.py` uses the same, for the base alone and with the adapter. Before, the pairs went in as
  raw text, so `--base-only` measured an Instruct model without its template.
- **The eval.** It generates up to 256 new tokens (it was 96) and marks a reply that used them all as `cut`; it reads
  the first whole JSON object, fenced or pretty-printed, after any thinking (it read only the first line); and a
  reply that isn't JSON scores 0 on every check that applies to its column, so each check's n is the same for every
  model (failed replies used to drop out, which flattered the model that failed more).

`python -m unittest lora/test_lora_kit.py` checks all of this with a stand-in tokenizer, no torch needed. No real run
had been made, so no stored result changes.

## What to send back

`work/run/run.json`, `train_log.csv`, `eval_base_*.csv`, `eval_lora_*.csv` (one per eval set), and the `eval_rows_*.csv` files: every output beside its truth, so a person can read them.

## What it measures

- **Valid JSON**, and **caption exact / word F1** against the truth (savant v0 on the same held-out set: 0.45 exact, 0.63 F1; on Heronwood 0.42 / 0.69).
- **Three description checks a reader would make:** one or two sentences; names a money unit when the column is money; says not to add up a column whose truth is an average.
- **On Heronwood, descriptions are the team's tribal knowledge** ("an assumed watermark, not proof of completeness"). No small model can know that. The question there is whether its draft is a useful start, so a person should read `eval_rows_lora_sft_heronwood.csv` beside the truth.

## Known limits of the data

The practice set has about 160 distinct descriptions (one per concept in vocab.csv), so the adapter will learn a style more than facts. The held-out domains test whether that style carries over to new words.
