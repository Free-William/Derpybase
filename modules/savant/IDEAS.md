# Three more helper models to try (plan)

**Built and measured:** see [HELPERS.md](HELPERS.md) for the results of all three, plus a tree distilled from the savant.

Will asked on 2026-12-06 for experiments with small custom models used *inside* DERPYBase by the people who run it, not for building it. The semantic layer savant ([README](README.md)) went first. These three come next. They follow the savant's rules:

- **The model proposes rows; a person or a named rule accepts them.** Its weights or adapter are rows or a hashed file named in a row, so they stay visible.
- **Plain rules are the baseline**, and every task where rules match or win is reported the same way as a win.
- **The practice data is rolled from rows** (vocab, styles, cues), with the answers in the same row shape. At least one blind set is labelled and committed before the first run.
- **Small first:** a see-through model on CPU, then a LoRA only where language is the job.

## 2. Questions in plain words → a filter or chart, as rows

*"Which payers grew fastest last year?"* → `view:q1 measure paid`, `group payer`, `filter year in (2025, 2026)`, `sort growth desc`, `chart bar`.

- **Practice data:** question templates (rows) × any semantic layer's fields, captions and synonyms (Ossie's `ai_context.synonyms` are free training words), rendered in several phrasings. The answers are view-spec rows Studio already draws.
- **v0 model:** intent and slot tagging with the savant's logistic machinery, over the layer's own words. That way it only ever names fields that exist, and says "not sure" instead of inventing one.
- **v1:** a LoRA for phrasing it has never seen. The planner checks every spec it proposes, so a wrong field is refused, not drawn.
- **Measures:** exact spec match on held-out phrasings and on a held-out layer, and how often it refuses when the question can't be answered from the layer. A refusal counts as right there.
- **Blind set:** 50 questions written by someone who hasn't seen the templates (another family's agent, or a person).

## 3. Explain a rule, a hold or a diff in plain words

*"This claim chain is held because two payers say they're primary for March, and the precedence rule doesn't cover dual Medicaid."*

- **v0 is templates from rows, not a model.** The kernel already knows a hold's code, rule and rows. That may be enough, and finding that out is data too.
- **v1:** a LoRA that writes for a named reader (a steward, a new analyst, a board member) from the same rows.
- **Faithfulness check, automatic:** every number, name and code in the explanation must appear in the rows it was given. An explanation that adds a fact fails, however good it reads. This check is the main deliverable, because it works for any model, frontier ones included.
- **Measures:** check pass rate, length, and a person's "would you send this?" on a sample.

## 4. Data-quality hunches

*"`paid_amt` on 41 rows is 100× its usual size for that payer: a cents/dollars swap?"*

- **Practice data:** clean practice warehouses with defects planted from a defects table (rows: unit swap, sign flip, future date, orphan key, duplicate row, a code that changed meaning, a frozen value, a timezone shift). The answers are the planted rows.
- **v0 model:** per-column profiles (the savant's value features plus robust ranges per group) and a small scorer that learns which oddities matter.
- **It proposes `hold` rows with the evidence, never edits a value.** A hunch nobody confirms ages out.
- **Measures:** precision and recall on planted defects, the false-alarm rate on clean data (the number that decides whether people keep it switched on), and one real set: the EIA energy tables already in the project files.

## Order and where they run

Idle time before Monday's launch, then a priority after it. Each one gets its own branch and draft PR. The see-through v0 of each runs in a cloud container; LoRAs go to BEAST with a kit like [`lora/`](lora/README.md). Portable Derpy can carry the v0s as rows, which fits local-first: they need no premium agent and no GPU.
