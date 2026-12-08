# Savant LoRA, fork 1: bf16, early stopping, v0 captions + LoRA descriptions (BEAST, 2026-12-08)

**Status:** EXPERIMENT. One seed. Run by Claude (interactive session on BEAST) as the first fork from [../results-beast/RESULTS.md](../results-beast/RESULTS.md). No outside review yet.

## What changed from the first run

Same kit, data, LoRA config (r16 on q/k/v/o), lr, batch 8 and seed 0. Same GPU and container. Script: [`../fork1.py`](../fork1.py), run by [`../run_fork1.sh`](../run_fork1.sh).

- **bf16 base, fp32 adapter**, instead of fp32 throughout.
- **Early stopping:** checkpoints at steps 100, 150 and 200. Each is scored on a **validation slice**: `sft_held.jsonl` pairs 200–299, which eval_lora.py never scores, since it takes the first 200. So picking the best checkpoint doesn't touch the test pairs. Pick score = mean(caption word F1, description word F1).
- **A new metric: description word F1** against the truth. The first run's descriptions were rescored from its saved rows with [`../desc_f1_rows.py`](../desc_f1_rows.py), with no regeneration.
- **Three proposers per test set:** the LoRA alone, **combo** (v0's caption plus the LoRA's description), and v0's caption alone.

## Speed

| | First run (fp32) | Fork 1 (bf16) |
|---|---|---|
| Per step | about 10.4 s | **about 0.4 s (25× faster)** |
| Training | 6271 s for 600 steps | **105 s for 200 steps** |
| Whole job, incl. evals | 1 h 52 min | **2 min 38 s** |

fp32 at batch 8 overflowed the 8 GB card. bf16 fits.

## Checkpoints (validation, 100 pairs)

| Step | Train loss | Caption exact | Caption F1 | Description F1 | Pick |
|---|---|---|---|---|---|
| **100** | 0.19 | **0.69** | **0.775** | 0.529 | **0.652** |
| 150 | 0.09 | 0.55 | 0.666 | 0.584 | 0.625 |
| 200 | 0.05 | 0.55 | 0.696 | 0.603 | 0.649 |

Captions peak early, and descriptions keep climbing as the model memorises practice phrasing. Step 100 is picked.

## Test results

v0 numbers are over the **same pairs** (columns that have a truth description). That's why they differ from SV-1's all-column table (held 0.445 / 0.634, Heronwood 0.419 / 0.695).

| Set | Proposer | Caption exact | Caption F1 | Description F1 | JSON | No-add-avg |
|---|---|---|---|---|---|---|
| Held-out (200) | v0 alone | 0.410 | 0.638 | n/a | n/a | n/a |
| | first run, LoRA @600 | 0.605 | 0.687 | **0.650** | 1.00 | 0.87 |
| | **fork 1, LoRA @100** | **0.680** | **0.774** | 0.567 | 1.00 | 0.87 |
| | fork 1 combo (v0 caption) | 0.410 | 0.638 | 0.567 | 1.00 | 0.87 |
| | base model alone | 0.03 | 0.06 | 0.096 | 0.79 | 0.46 |
| Heronwood (30) | **v0 alone** | **0.533** | **0.741** | n/a | n/a | n/a |
| | first run, LoRA @600 | 0.200 | 0.416 | 0.133 | 1.00 | n/a |
| | fork 1, LoRA @100 | 0.333 | 0.584 | 0.130 | 1.00 | n/a |
| | **fork 1 combo (v0 caption)** | **0.533** | **0.741** | 0.130 | 1.00 | n/a |
| | base model alone | 0.00 | 0.09 | 0.122 | 0.80 | n/a |

## What it says

1. **Early stopping helps captions everywhere.** Held-out exact goes from 0.605 to 0.680 and Heronwood from 0.20 to 0.33. Fewer steps means less memorising, and the run costs 2 minutes instead of 2 hours.
2. **On real data, v0 still writes the better captions** (0.741 vs 0.584 F1). So the combo is the right split for a real warehouse: v0 for captions, LoRA for the rest. On practice-like data the LoRA's own captions win. A per-column chooser (v0's caption confidence vs the LoRA's) is the obvious next fork.
3. **Descriptions on real data don't move.** Heronwood description F1 is 0.13 for both LoRA runs and 0.12 for the base model alone. The LoRA adds form (always valid JSON, always 1–2 sentences, 0.87 on the "don't add an average" warning) but no knowledge. Sample combo outputs: `plan_code` → "One row per plan." and `dual_status` → "True when the member has a dual income." Heronwood's truths are team knowledge, so no model trained on practice data can know them.
4. **A correction to the first run's write-up:** it compared the LoRA with SV-1's all-column v0 numbers. Over the same pairs, v0 is 0.410 / 0.638 on held-out and 0.533 / 0.741 on Heronwood. The conclusions don't change: the LoRA wins captions on held-out and v0 wins on Heronwood. If anything, the gap on Heronwood is wider.

## Next forks

- A per-column caption chooser: v0 vs the LoRA by confidence, scored on the same three sets.
- Description targets that carry units and a "what it's for" clause, so the warning checks have something to learn from.
- The "warehouse-family holdouts" the outside reviews asked for, before any bigger model.
- Feeding the LoRA the table's other column names plus v0's caption, so its description can lean on context rather than practice phrasing.

Checkpoint adapters (ckpt-100/150/200) stay on BEAST under `modules/savant/work/fork1/`, uncommitted.
