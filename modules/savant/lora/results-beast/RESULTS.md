# Savant LoRA kit: first real run (BEAST, 2026-12-08)

**Status:** EXPERIMENT. One run, one seed. Run by Claude (interactive session on BEAST) for tonight's job 2. No outside review yet.

## Setup

| | |
|---|---|
| Base model | Qwen/Qwen2.5-0.5B-Instruct, fp32, LoRA rank 16 on q/k/v/o |
| Data | 6000 training pairs (`train_sha256` fb2edd0d…), 300 held-out pairs (200 scored), 30 Heronwood pairs |
| Recipe | the kit unchanged: 600 steps, batch 8, lr 2e-4, seed 0 |
| Hardware | NVIDIA GeForce RTX 5060 (8 GB), driver 617.14, through Docker `pytorch/pytorch:2.9.1-cuda12.8-cudnn9-runtime` with `--gpus all` |
| Stack | torch 2.9.1+cu128, transformers 5.27.0, peft 0.22.0 |
| Training time | **6271 s (1 h 44 min)** for 600 steps (about 10 s a step) |
| Evals | about 7 min for all four |
| Whole run | `lora/run_beast.sh`, 05:45Z to 07:38Z |

Training was slower than the README's "minutes": fp32 at batch 8 used 7.7 of the card's 8.1 GB, so it probably spilled into shared memory. On an 8 GB card, bf16 or batch 4 with gradient accumulation should be several times faster. Not tried.

## Results

> **Correction (fork 1):** the v0 column below is SV-1's all-column table. Over the same pairs the LoRA was scored on (columns with a truth description), v0 is 0.410 / 0.638 on held-out and 0.533 / 0.741 on Heronwood. The conclusions hold, and v0's lead on Heronwood is wider. See [../results-beast-fork1/RESULTS.md](../results-beast-fork1/RESULTS.md).

Caption scores; v0 is the small savant, from SV-1 in this same run:

| Eval set | Metric | Base alone | **LoRA** | Savant v0 |
|---|---|---|---|---|
| Held-out (120 new-domain warehouses) | valid JSON | 0.79 | **1.00** | n/a |
| | caption exact | 0.03 | **0.605** | 0.445 |
| | caption word F1 | 0.06 | **0.687** | 0.634 |
| | 1–2 sentences | 0.755 | **1.00** | n/a |
| | names a money unit (n=12–15) | 0.00 | 0.067 | n/a |
| | says not to add an average (n=13–15) | 0.46 | **0.867** | n/a |
| Heronwood (real, unseen domain, n=30) | valid JSON | 0.80 | **1.00** | n/a |
| | caption exact | 0.00 | 0.20 | **0.419** |
| | caption word F1 | 0.09 | 0.416 | **0.695** |
| | 1–2 sentences | 0.80 | **1.00** | n/a |

## What it says

- **The adapter learns the format completely:** 100% valid JSON and the right length, from 79–80% for the base model.
- **On held-out practice domains it beats v0 on captions:** +16 points exact, +5 F1. It also learns the "don't add up an average" warning (0.87).
- **On Heronwood it is worse than v0:** about half its exact and 0.42 vs 0.69 F1. Its descriptions are generic practice-set phrasing, e.g. `member_id` → "One row per member of a team." and `payer_code` → caption "Payee". Training loss ended at 0.003, so the adapter memorised the roughly 160 distinct practice descriptions, as the README warned. It learned a style, not facts, and the style doesn't carry over to a real warehouse.
- **Money units almost never appear** (1 of 15). The practice descriptions rarely name a unit, so the target data has to carry them.
- Read `eval_rows_lora_sft_heronwood.csv` beside the truth: none of the drafts are usable as a start for tribal-knowledge descriptions.

## Next forks worth trying

1. Fewer steps or early stopping on a held-out loss (around 100–150 steps; the training loss was 2.43 at step 1, 0.19 at 100, 0.09 at 150 and under 0.05 from 200 on), to cut memorisation.
2. Keep v0's caption and have the LoRA write only the description: v0 wins captions on real data.
3. More varied description targets: paraphrases, unit-bearing variants, and family holdouts as the outside reviews asked.
4. bf16 or a smaller batch on 8 GB cards (speed only).

The adapter (20 MB) stays on BEAST at `C:\Users\lears\DERPYBase\tonight\savant-lora\modules\savant\work\run\adapter`; it isn't committed.
