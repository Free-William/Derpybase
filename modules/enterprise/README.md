# Gearwell Monthly Close (`modules/enterprise`)

End-to-end monthly close for **Gearwell Integrated Care** (invented robot Medicaid managed care plan), built as rows from the process document down to the exception tracker, rights rules, and semantic-layer PMPM view.

## What's here

| File | Role |
|---|---|
| [`PROCESS.md`](PROCESS.md) | Short Gearwell monthly close process doc (invented robot staff: Clara Gear, Owen Latch, Bolt Mercer `CM01`–Toggle Vance `CM04`, Kestrel Audit, Piston Root, Rust Stray, Triage Bot) |
| [`rows/steps.csv`](rows/steps.csv) | Ordered close steps (`task_kind,step,order,does,can_do,done_by,tool,check,known_bad`) |
| [`rows/handoffs.csv`](rows/handoffs.csv) | Optional one-row handoffs (`person` ↔ `tool`/`agent`, gated by `can_do`) |
| [`rows/terms.csv`](rows/terms.csv) | Kernel dictionary terms for `ticket.*` and `close_step.*` |
| [`rows/rights.csv`](rows/rights.csv) | `modules/rights` principals, groups, row rules, column masks, grants, and evaluation settings |
| [`pack/`](pack/) | `apps/rowapp` service-desk + dossier `docs.csv` pack (`app.csv`, `dictionary.csv`, `rules.csv`, `computed.csv`, `views.csv`, `docs.csv`) compiling to a self-contained HTML tracker + Close Brief |
| [`runner.py`](runner.py) | Generic row-driven step runner: executes registered tools, pauses at `person` steps by writing a waiting `close_step:*` row in the kernel store, resumes with approval, refuses illegal handoffs |
| [`enterprise.py`](enterprise.py) | Monthly close pipeline tools (`receive_manifest`, `load_834_roster`, `reconcile_820`, `emit_exceptions`, `enforce_rights`, `refresh_pmpm`) and CLI |
| [`test_enterprise.py`](test_enterprise.py) | Acceptance tests for runner, zero-vanish accounting, `modules/rights` zero-leak verification, and semantic-layer PMPM — each with known-bad inputs that must fail |

## Run it

```sh
# Built-in deterministic robot demo drop (all buster/mismatch classes)
python modules/enterprise/enterprise.py --demo --sign-off --out /tmp/gw-demo

# Against a 400-member Gearwell build (data/examples/gearwell/build.py)
python modules/enterprise/enterprise.py --staging /path/to/gw-sample/staging --month 2026-11 --sign-off --out /tmp/gw-400

# Acceptance test suite (11 tests, including known-bad failure checks)
python -m unittest modules/enterprise/test_enterprise.py -v
```

## Verified 400-member Gearwell build results (`data/examples/gearwell/build.py`)

Verified across seven delivery months of the deterministic 400-member Gearwell sample build (`staging/MANIFEST.csv` + `GWIC_834_FULL_*.csv` + `GWIC_820_*.csv` + `GWIC_CARE_MGMT_*.csv`), with **0 vanished anomalies** and **0 rights leaks** across all 10 principals in every month:

| Month | Files verified | 834 rows | 820 rows | Anomalies -> Tickets | Buster classes observed | Active MM | Reconciled Capitation | Semantic PMPM |
|---|---:|---:|---:|---:|---|---:|---:|---:|
| `2022-07` | 22 | 258 | 257 | 2 -> 2 | `late_death_b12` (1), `missing_820` (1) | 258 | $722,109.14 | $2,798.87 |
| `2023-06` | 21 | 261 | 258 | 1 -> 1 | `negative_recoupment` (1) | 257 | $769,711.80 | $2,994.99 |
| `2024-03` | 21 | 260 | 261 | 5 -> 5 | `negative_recoupment` (4), `missing_820` (1) | 258 | $801,717.02 | $3,107.43 |
| `2025-10` | 22 | 244 | 242 | 0 -> 0 | *(clean)* | 242 | $839,887.70 | $3,470.61 |
| `2026-06` | 21 | 244 | 242 | 3 -> 3 | `late_death_b12` (2), `negative_recoupment` (1) | 241 | $864,425.16 | $3,586.83 |
| `2026-09` | 21 | 239 | 236 | 2 -> 2 | `late_death_b12` (1), `missing_820` (1) | 237 | $865,172.97 | $3,650.52 |
| `2026-11` | 21 | 239 | 238 | 2 -> 2 | `missing_820` (1), `retro_adjustment` (1) | 238 | $879,336.19 | $3,694.69 |

`2026-11` semantic-layer PMPM breakdown (`kernel/semantic_layer.plan()` stitched ratio `capitation_paid / member_months`, receipt `query-0003`):

| Rate cell | Member-Months | Capitation Paid | PMPM |
|---|---:|---:|---:|
| `EBD-NF` | 51 | $397,471.56 | $7,793.56 |
| `EBD-AGED-HCBS` | 35 | $166,695.55 | $4,762.73 |
| `EBD-DIS-COMM` | 66 | $161,660.40 | $2,449.40 |
| `EBD-AGED-COMM` | 74 | $130,944.48 | $1,769.52 |
| `EBD-BLIND` | 12 | $22,564.20 | $1,880.35 |

## What's real vs what's invented

| Part | Status | Details |
|---|---|---|
| **Kernel gate, holds & receipts** | **Real** | Every dictionary term, step waiting row, ticket, hold (`engine_holds`), and semantic query receipt runs through `kernel/derpybase_mini.py`. |
| **Row-driven runner & `can_do` handoffs** | **Real** | `runner.py` reads `rows/steps.csv`, stops at `person` steps as kernel store rows, enforces `can_do`, and proves one-row `person` ↔ `tool` equivalence. |
| **Tracker app (`apps/rowapp`)** | **Real** | `enterprise.py` emits `rows.csv` into `pack/` and compiles a self-contained interactive `app.html` (board, table, bars, PMPM table, and `docs.csv` Close Brief) via `apps/rowapp/rowapp.py`. |
| **Row & column security (`modules/rights`)** | **Real** | `rows/rights.csv` is admitted with four-eyes approval (`user:owen_latch` proposes, `user:piston_admin` approves) and verified against `rights.Rights` and `rights.read` for all 10 principals (0 leaks). |
| **PMPM semantic layer** | **Real** | `kernel/semantic_layer.plan()` stitches `capitation_paid / member_months` across conformed `rcdim` (`rate_cell`) and role-playing `coverage_month` with recorded receipts. |
| **Gearwell plan, members, rates & staff** | **Invented** | Gearwell Integrated Care, all robot members, Medicaid IDs, capitation amounts, and staff names (`Clara Gear`, `Owen Latch`, `CM01`–`CM04`, `Kestrel Audit`, `Piston Root`, `Rust Stray`) are synthetic. |
| **Care-manager fallback assignment** | **Invented / simplified** | Uses `GWIC_CARE_MGMT_{ym}.csv` `care_manager_id` when present; members without a contact in the drop are assigned deterministically to `user:cm01`–`user:cm04` by SHA-256 hash so every ticket has an owner. |
| **Live multi-user persistence** | **Not built** | Runs in-memory per close invocation and emits static HTML (`app.html`, `pmpm_view.html`); production persistence and interactive sign-off UI belong in Derpy Home / Studio. |
