# B11 · Learning from approved BI captions

Can small, inspectable weights recover how a team names fields? This trial uses approved column rows from the synthetic Heronwood warehouse. Training excludes `dim_provider` and `fct_claim` entirely. Names can recur across tables, as a warehouse often uses the same field on both sides of a relationship.

| Comparison | Matches |
|---|---:|
| bi-improve caption rules against approved captions, ignoring case | 4 / 16 |
| Learned field and token votes against approved captions, ignoring case | 8 / 16 |
| DERPY Ollama qwen2.5:3b with the same training examples | 5 / 16 |
| Learned issue votes against bi-improve, exact set of flags | 30 / 42 |

Whole-name votes can transfer labels across tables. Token votes can recombine familiar words. The result measures transfer within one warehouse, and related columns can share both name and caption. The issue trial uses bi-improve as the teacher and looks only at column-level flags on the original approved metadata and a caption/description-free copy of each column. It measures agreement with code, with no independent issue labels. Calculation, relationship, folder, and data-pane flags are outside this sample.

The existing proposal path stays gated. This is an offline experiment. The row-level predictions, votes and local inference token counts are in the three `caption-trial-*.csv` files.

```sh
python3 modules/bi-blend/demo_warehouse.py sqlite /path/to/trial/input
python3 modules/savant/caption_trial.py /path/to/trial/input/metadata.csv /path/to/trial/output
# Add --ollama http://localhost:11434 to run the local-model arm.
```
