# Three more helper models, and a tree distilled from the savant (results)

These are the three plans in [IDEAS.md](IDEAS.md), built and measured. There is also one fork Will asked about: a readable tree of rows distilled from the savant's weights. The savant's rules apply to all of it:

- The model proposes rows, and a person or a named rule accepts them.
- Plain rules are the baseline.
- Practice data is rolled from rows.
- A blind set is committed before its first run, and every failed blind run is kept beside its fix.

**Status:** EXPERIMENT. Written and run by one Claude session (Opus) on 2026-12-06 in a cloud container, CPU only. No fresh-context review of this part yet. Nothing here is wired into Studio.

| Helper | The model, as rows | Blind result (first run, kept) | After general fixes | Rules baseline |
|---|---|---|---|---|
| [Data-quality hunches](hunches/) | 4 detectors, a kind model and thresholds: 312 rows | EIA, 2 real tables with planted defects: F1 **0.49**. A bug: dotted table names (`T02.02`) broke the cell key | F1 **0.93**, spike recall 0.77 | F1 0.92, spike recall 0.35 |
| [Questions → view spec](questions/) | 2 slot models and 2 thresholds: 54 rows | Heronwood, 24 questions: **12/24** | 15/24 (seen, so not blind); held-out practice 0.90 exact | 12/24; held-out 0.56 |
| [Explaining rows](explain/) | Templates (`explain.csv`) plus a checker whose number words, value words and confidence words are rows (`words.csv`) | 20 hand-written explanations, half with an invented fact: **16/20** judged right | 19/20 | none (the check *is* the deliverable) |
| [Tree from the weights](tree/) | 35 node rows (`tree.csv`) | n/a (it copies the weights; fidelity is the measure) | see below | n/a |

## What each one taught us

**Hunches.**
- With the bug fixed, the model edges the rules overall and doubles spike recall: a lone value off by a factor, which a z-score over 4 misses when the column is wide.
- On the same tables with nothing planted, both raise about 210 alarms. Every one is an annual total (month 13) beside monthly values about 12 times smaller. That is mixed grain, and the fix is a **grain row** on the table, not a smarter model.
- Rules work best as features. The model learns how far to trust each rule, per family, and the thresholds it learns are rows too.

**Questions.**
- The model only ever names fields the layer has, because it picks from them. Refusal is a learned threshold.
- Two of the biggest gains were not new features but numbers that had been hard-coded:
  - the refusal threshold;
  - this session, the threshold for the "by" field, which was fixed at 0.50. Learned on held-back questions it is 0.15, and held-out exact match rose from 0.84 to 0.90.
  Rows that are learned beat constants in code.
- What's left is language: "cost the most" = paid, pay/paid, "diagnoses", and "top 3 products" for *Product name* (a test records it as a known miss). Those are the LoRA layer's job.

**Explaining rows.**
- Templates that only paste values pass the check every time (255 of 255 subjects).
- On planted errors, the check caught 99–100% of each kind: a changed number, an invented percentage, a name from another subject, an invented code, an invented quoted caption.
- The blind misses were each fixed by a rule anyone could read:
  - a number said to be the confidence must be a confidence the rows give, not just any number in them;
  - "thousands" is a number;
  - naming a summary ("count it") when the rows propose none is an invention.
- One known blind spot remains: a true number in a false relation ("100% of values match", when 1.00 was the confidence). Catching that needs the explanation as rows, not words.
- The check doesn't care who wrote the text, so the same gate works for a template, a LoRA or a frontier model.

**The tree (Will's fork).** We grew a CART tree on the role model's *own answers* over the same named features. Results ([`tree/results.csv`](tree/results.csv)):

| Depth | Leaves | Agrees with the weights: practice | Held-out domains | Heronwood | TPC-DS |
|---|---|---|---|---|---|
| 2 | 4 | 0.77 | 0.77 | 0.54 | 0.63 |
| 4 | 13 | 0.91 | 0.91 | 0.52 | 0.72 |
| 6 | 18 | 0.97 | 0.96 | 0.61 | 0.81 |

- Eighteen readable rows copy the weights almost exactly on familiar data. On real warehouses they agree only 60–80% of the time, and that is exactly where an explanation matters most. So **a global tree is not a faithful explanation off-distribution**. The per-decision "why" (the top three features from the weights themselves, already in every proposal's note) stays the honest explanation.
- The tree is still useful as a map. Each leaf's `weights_agree` shows where the weights are unsure: leaf 6, "a fact table's column whose values sit inside another table's key, with few distinct values", has 0.52 agreement in practice. Ten of Heronwood's 14 role misses land in that one leaf. **A low-agreement leaf is a pointer to where a person should look.**
- **Editing:** we played a person changing leaf 6 from `key` to `fk`, and applied the change two ways ([`tree/edit-6-fk.csv`](tree/edit-6-fk.csv)):

  | Set | Weights alone | (a) Tree overrides at that leaf | (b) Practice relabelled, weights refit |
  |---|---|---|---|
  | Heronwood (the edit came from it) | 0.70 | **0.80** | 0.74 |
  | TPC-DS (not used for the edit) | 0.91 | 0.82 | **0.91** |
  | Held-out practice | 0.99 | 0.99 | 0.99 (0.985) |

  An override is blunt: it fixes the warehouse it came from and breaks one it didn't. A refit is gentler: it keeps most of the gain and does no harm elsewhere. So **a person's edit to a tree row works best as training data for the weights, not as a rule over them.** That gives a loop with no code in it: read the tree → edit a row → refit → the tree and the weights agree again.

## The broader point: rows standing in for code

Across the four, the parts that moved results were rows: style rows (TPC-DS), learned thresholds in place of constants, words.csv for the checker, and a grain row the hunches turned out to need. The code stayed a small fixed engine (logistic regression, CART, a regex reader). The next step is to try this on heuristic code already in the repo: bi-improve's caption and issue rules, as weights learned from its own approved rows. We'll measure against the hand-written code.

## Asked for by the outside reviews, not done yet

- Confirmed-useful proposals per review minute, corrections and abstentions, measured against rules with a person timing it (Web ChatGPT, Habitat 569).
- Warehouse-family holdouts before any LoRA run.

## Run it

```
python run_all.py WORK                        # the savant (WORK also feeds the rest)
python hunches/eia_blind.py RAW_DIR OUT       # RAW_DIR = the flows module's EIA raw tables
python questions/questions.py train WORK/train.jsonl
python explain/run_cases.py explain/blind_rows.csv explain/blind_cases.csv
python explain/evaluate_explain.py explain/sample_proposals.csv
python tree/distill.py WORK && python tree/distill.py edit WORK 6 fk
python test_helpers.py && python mutate_helpers.py       # 27 tests; 15 of 15 deliberate breaks caught
```
