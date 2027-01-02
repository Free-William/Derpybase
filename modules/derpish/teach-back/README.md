# High Derpish Teach-Back Across Computer Languages (`C52`)

Row-driven teach-back packets that explain stateful computing concepts in High Derpish, lower steps to Core Derpish where possible with an explicit machine-checked gap log, reconstruct standalone executable **Python**, **JavaScript (Node.js)**, and **Pure SQLite SQL** from **one single packet**, and measure accurate first predictions vs. confident errors across word registers and learner packages.

## Rows (Data First, Code Last, Never Code Alone)

| Path | Role |
|---|---|
| `rows/contracts.csv` | Cross-language runtime contracts: ASCII whitespace codepoints (`32,9,13,10,11,12`), strict JSON integer token regex, structured `receipt.request` idempotency equality, exact CSV header width policy, complete-wave manifest policy, SQLite 3.40.1+ decoded data-key map access (`json_each` + `json_object`), and pre-decode embedded-NUL (`U+0000`) domain restriction (`forbid_embedded_nul_u0000`). |
| `rows/ir-ops.csv` | Closed portable IR step vocabulary (guards, computes, atomic writes, emits, returns). |
| `rows/invariants.csv` | Sixteen U6 machine-checked invariants (`TB01`–`TB16`). |
| `rows/packets/ledger_transfer/` | Concept 1: Idempotent Double-Entry Ledger Transfer with Hold & Rollback (17 steps, 9 hold codes, 5 side-effect contracts, 5 logged Core-Derpish gaps, 25 hand-crafted changed/hold/replay cases, 4 learner cards). |
| `rows/packets/token_bucket/` | Concept 2: Monotonic-Clock Fixed-Point Token Bucket Rate Limiter (11 steps, 5 hold codes, 4 side-effect contracts, 4 logged Core-Derpish gaps, 13 hand-crafted changed/hold/side-effect cases, 4 learner cards). |
| `rows/trials/` | Wave 2 preregistered manifest (`2027-01-02-wave2-manifest.csv`), archived exact delivered quiz packets (`wave2-packets/*.json`), verbatim raw cold-reader responses (`wave2-raw/*.json`), and complete-wave scored predictions (`2027-01-02-wave2-predictions.csv`). Historical Wave 1 (`2027-01-02-wave1-predictions.csv`) was invalidated by the R5 CSV column-shift defect and is retained for auditability only. |
| `mutants.csv` / `mutate.csv` | Thirty-six live mutation checks (`C52-M01`–`C52-M36`) verified via `tools/mutate/run.py`. |

## Commands

```bash
# Validate TB01..TB16, 38 changed cases, and 5,184 exhaustive states x 3 languages (15,552 executions)
python modules/derpish/teach-back/teach_back.py check

# Emit standalone Python, JavaScript, or pure SQLite SQL from one packet
python modules/derpish/teach-back/teach_back.py emit ledger_transfer --lang sql

# Render a blinded quiz packet (core_only | high_verbose | high_contract, optional --learner)
python modules/derpish/teach-back/teach_back.py quiz token_bucket --register high_contract --learner

# Score a complete wave against its preregistered manifest (or pass --allow-partial for exploratory partial runs)
python modules/derpish/teach-back/teach_back.py score modules/derpish/teach-back/rows/trials/2027-01-02-wave2-predictions.csv

# Build the standalone offline interactive Teach-Back Workbench HTML
python modules/derpish/teach-back/teach_back.py workbench --out /tmp/teach_back_workbench.html

# Run tests and live mutation suite
python -W error -m unittest -v modules/derpish/teach-back/test_teach_back.py
python tools/mutate/run.py modules/derpish/teach-back
```
