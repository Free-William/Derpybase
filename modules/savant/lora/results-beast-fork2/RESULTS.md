# Savant LoRA, fork 2: a per-column caption chooser (BEAST, 2026-12-08). Negative result

**Status:** EXPERIMENT. One seed, run by Claude (interactive session on BEAST). It follows [fork 1](../results-beast-fork1/RESULTS.md). **The verdict: it does not beat v0 on Heronwood, so this line stops here.**

## What it does

Script: [`../fork2.py`](../fork2.py), run by [`../run_fork2.sh`](../run_fork2.sh). It runs on fork 1's best checkpoint (LoRA @100, bf16), on the same pairs as fork 1. For each column it chooses v0's caption or the LoRA's using two confidence signals:

- **v0 coverage:** the share of the column name's words that v0's word table knows. v0's caption row always says confidence 1.00, so its note is the only signal it gives.
- **LoRA probability:** the geometric mean of the LoRA's token probabilities over its caption.

Rule: use the LoRA's caption when v0 coverage < A and LoRA probability ≥ B, else v0's. A and B are picked **on the validation slice only** (held pairs 200–299) by caption word F1, with ties going to fewer switches. The full grid is in `grid_validation.csv`. Picked: **A = off (coverage ignored), B = 0.762**, which switches 89 of 100 validation columns to the LoRA. Single-signal rules, also picked on validation, and a per-column oracle (the ceiling for any chooser) are reported too.

## Results (caption exact / word F1)

| Proposer | Validation (100) | Held-out (200) | **Heronwood (30)** |
|---|---|---|---|
| v0 alone (= fork 1 combo) | 0.520 / 0.702 | 0.410 / 0.638 | **0.533 / 0.741** |
| LoRA @100 alone | 0.690 / 0.775 | 0.680 / 0.774 | 0.333 / 0.584 |
| **chooser (picked on val)** | 0.700 / 0.790 | 0.680 / **0.784** | 0.367 / 0.617 |
| coverage only | = LoRA alone | = LoRA alone | = LoRA alone |
| oracle (ceiling) | 0.740 / 0.825 | 0.705 / 0.808 | 0.533 / 0.762 |

## Why it fails on Heronwood

- **The signals don't transfer.** The LoRA is just as sure of itself on Heronwood as on practice data: median caption probability is 0.94 on Heronwood vs 0.95 on held-out. It writes "Fiscal year" for `payer_code` at p = 0.76, "Payee" for `payer_code` at 0.77, and "Gender" for `sex` at 0.94. A threshold learned where the LoRA is usually right says "almost always LoRA", and that is wrong on a real warehouse.
- **v0 coverage points the wrong way.** v0's word table knows fewer of Heronwood's words (0.49 vs 0.57 on held-out), yet v0 still wins there. Known words aren't what makes v0 right. Its captions are close copies of the column name, and that is the safe answer on real data.
- **There is little to gain even in principle.** On Heronwood the LoRA beats v0 on only 2 of 30 columns and loses on 7. The oracle reaches 0.762 F1, just 0.02 above v0. On held-out the LoRA is better on 66 columns and worse on 13, so a chooser can only help on practice-like data.

## Verdict

**Fork 2 does not beat v0 on Heronwood (0.617 vs 0.741 caption F1), so this fork stops here.** On real data, v0's captions stand. The LoRA's value is form (valid JSON, 1–2 sentences, the "don't add up an average" warning), not words. The chooser adds 0.01 F1 on held-out, which is not worth a second model in the loop.

What we learned for later:
- A validation slice cut from practice data can't pick a rule meant for real warehouses. Any future chooser needs a real-warehouse validation set, such as one more hand-labelled warehouse kept blind beside Heronwood, as the outside reviews' "family holdouts" asked.
- LoRA token probability is not a usable confidence off-distribution.

Files: `scores.csv`, `grid_validation.csv` (every A × B on validation), `rows.csv` (every column: both captions, both signals, both scores), `run.json` and `run.log`.
