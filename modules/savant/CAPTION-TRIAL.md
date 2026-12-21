# B11 · Learning from approved BI captions

Can small, inspectable weights recover how a team names fields? This trial uses approved column rows from the synthetic Heronwood warehouse. Training excludes `dim_provider` and `fct_claim` entirely. Names can recur across tables, as a warehouse often uses the same field on both sides of a relationship.

| Caption method (case-insensitive) | Seen names | Unseen names | Total |
|---|---:|---:|---:|
| bi-improve caption rules | 1 / 6 | 3 / 10 | 4 / 16 |
| Learned field and token votes | 5 / 6 | 3 / 10 | 8 / 16 |
| Ollama qwen2.5:3b (recorded run on DERPY) | 2 / 6 | 3 / 10 | 5 / 16 |

A name counts as seen if it appears in an approved caption example from a training table. Whole-name votes account for the caption gain. All three methods scored the same on unseen names, and each of the learned method's three matches there came from plain capitalization. Token votes only learn from names and captions with the same number of words, which excludes examples such as `held_amt` → “Held source amount (row, USD)”.

The issue trial uses bi-improve as the teacher for column-level flags on approved metadata and on raw copies with captions, descriptions and hiding removed. There are no independent issue labels in this sample. On the same split and seven features, Naive Bayes with Laplace smoothing improved exact flag-set agreement from **30 / 42** for the mean of feature posteriors to **41 / 42**. It matched all 21 raw rows, all 15 clean curated rows (previously 4 / 15), and 5 / 6 curated rows with flags. The remaining flag, `thin description` on `dim_provider.specialty`, had no training examples.

Issue counts use separate `label` and `positive` columns, and the `issue-prior` rows record the class totals. The scorer skips feature values absent from training. New Ollama receipts include the configured host. The checked-in receipt and Qwen predictions come from the original run.

The existing proposal path stays gated. This is an offline experiment. The row-level predictions, votes and local inference token counts are in the three `caption-trial-*.csv` files.

```sh
python3 modules/bi-blend/demo_warehouse.py sqlite /path/to/trial/input
python3 modules/savant/caption_trial.py /path/to/trial/input/metadata.csv /path/to/trial/output
# Add --ollama http://localhost:11434 to run the local-model arm.
```
