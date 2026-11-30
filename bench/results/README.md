# Pinwheel Bench results (empty: no runs yet)

Each run adds one receipt (copy `RUN-RECEIPT.template.json`) and one score file from `pinwheel_bench.py score --out`. `runs-columns.csv` is the header of the results table that will be generated from them.

**Rules for a results table** (docs/15-pinwheel-bench.md, sections 5.4 and 7):
- the two gates first (no vanished case, no wrong case), then consensus traps, then per-case outcomes, then cells and holds; the composite last;
- every row names its manifest, its model family and model, and its prior exposure;
- open-set (v1) and held-out results are never mixed in one table;
- the team's own builds are development runs, labelled not blind, and never ranked beside open runs;
- a model's row appears only with three or more runs, with the spread shown.
