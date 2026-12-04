# Green Derpy (module)

Compute, energy, carbon and water as rows, and a green ledger anyone can check. The plan behind it is [doc 30](../../docs/30-green-derpy.md).

| File | What it holds |
|---|---|
| `rows/sources.csv` | S01-S20: every outside figure we use, with link, date, what it says and its limit |
| `rows/factors.csv` | Wh per 1k input and output tokens per model class (low, mid, high), each with its basis and sources |
| `rows/sites.csv` | Where work runs: our two boxes, the premium clouds, and candidate clean sites, with grid and water ranges |
| `rows/commitments.csv` | G1-G6: metric, target, date |
| `rows/gate.csv` | M1-M8: the gate for an occasional new model |
| `rows/gate_results.csv` | Passed gates, written only by `green.py gate --record` (empty: no model has passed) |
| `rows/demo_tasks.csv`, `rows/demo_hours.csv` | An invented week of tasks and an invented grid day, to show the view until real rows arrive |
| `green.py` | check, ledger, route, gate, window, build |
| `page.html` -> `ledger.html` | The green ledger page, drawn from the rows (replay, ranges as core/ring/halo, commitments, gate, sources) |

Checks refuse: a number without a known source, a source without a stated limit, a range out of order, a "clean" site whose high reading passes 100 gCO2/kWh, a CSV row with more fields than its header, non-numbers or negatives, duplicate ids, unknown sites or model classes, more cached input than input, training without a passed gate, and training away from a clean site. The gate refuses a missing step, a check by the builder's own model family, and an M8 not signed by Will.

Status: first pass. 39 tests and 26 of 26 deliberate breaks caught (`python modules/green/mutate.py`) in a cloud container. No real task rows yet. Provider energy figures are estimates, because most providers publish none (S14).
