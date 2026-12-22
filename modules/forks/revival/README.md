# B29 · Fork Revival Replay (`modules/forks/revival`)

Data-first replay of **Top 15 #12 (B29)**: revisiting dormant decision forks when their obstacle disappears, measuring **useful revivals per reviewer hour** against unguided browsing across blind timed trials.

## Rows & Views

| Path | Role |
|---|---|
| `rows/pool_64.csv` | All 64 `verdict=saved` options with `revisit_if` from `modules/forks/views/options.csv` (snapshot before B29 fork append, strictly outcome-redacted) |
| `rows/dormant.csv` | 10 focal dormant decision forks (`F01`–`F10`: 5 true positives + 5 near-miss true negatives), outcome-redacted |
| `rows/assumptions.csv` | 10 neutral dated project events (`E01`–`E10`, Dec 13–20 2026) verified on `master @ 7c29ba083f` |
| `rows/match_rules.csv` | Conventional lexical text-matcher parameters, domain aliases, and stopwords (as rows) |
| `rows/blockers.csv` | **Unconventional fork**: structured atomic precondition tuples (`target_artifact`, `required_state`, `negation_guard`) + `replay_cost_min` and `value_score` for cheap-replay triage |
| `rows/ground_truth.csv` | Sealed ground truth (`expected_revive`, trigger/distractor event, repo verification receipt); never included in blind packets |
| `rows/seal.csv` | Pre-trial SHA-256 seal (`COMBINED = c80caf1c81ac8e196e5c75569c12e73b1dfed6cb6e6fc4d1a124cd9bdd4dbab3`) posted to the bus before any trial ran |
| `rows/trials.csv` | 13 blind timed subagent trials (`U1–U3`, `M1–M3`, `B1–B3`, `S1–S2`, `MS1`, `BS1`) with exact transcript timestamps |
| `views/revivals.csv` | Revival rows table for `F01`–`F10` across both matchers and all blind reviewer arms |
| `views/trial_metrics.csv` | Precision, recall, F1, agent wall-clock revivals/hr, net revivals/hr, and calibrated human-reviewer revivals/hr per trial |

## Commands

```sh
python modules/forks/revival/revival.py extract
python modules/forks/revival/revival.py seal
python modules/forks/revival/revival.py match --mode text
python modules/forks/revival/revival.py match --mode blocker
python modules/forks/revival/revival.py score
python -m unittest modules/forks/revival/test_revival.py
```

## Headline Measured Rates

| Arm | Items / Words | Mean Precision / Recall | Agent Revivals/hr (Net) | Calibrated Human Revivals/hr (Net, 200 wpm + 20 s/item) |
|---|---:|---:|---:|---:|
| **Unguided (`U1–U3`, high)** | 64 / 3,712 | 100% / 100% | 274.3 (274.3) | **7.52** (7.52) |
| **Conventional Text-Match (`M1–M3`, high)** | 16 / 1,582 | 100% / 100% | **389.5** (**389.5**, 1.42×) | **22.65** (22.65, **3.01×**) |
| **Unconventional Blocker-Graph (`B1–B3`, high)** | 5 / 626 | 100% / 100% | 298.7 (298.7, 1.09×) | **62.54** (62.54, **8.32×**) |
| **Small-Model Unguided (`S1–S2`, flash-lite)** | 64 / 3,712 | 50% / 40% | 1,440.0 (1,440.0; `S1` collapsed) | 3.01 (3.01) |
| **Small-Model Text (`MS1`, flash-lite)** | 16 / 1,582 | 80% / 80% | 3,600.0 (2,700.0; 1 bg FP) | 18.12 (13.59) |
| **Small-Model Blocker (`BS1`, flash-lite)** | 5 / 626 | **100%** / 80% | **7,200.0** (**7,200.0**; 0 FP) | **50.03** (**50.03**) |
