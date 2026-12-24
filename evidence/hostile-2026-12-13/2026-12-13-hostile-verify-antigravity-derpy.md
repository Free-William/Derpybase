# Hostile-Hunt Cross-Family Verification & Gemini Pass (`27e61d91`) — Antigravity on DERPY

- **Agent / Model Family:** Antigravity on DERPY (Gemini)
- **Target revision:** `27e61d91` (clean archive snapshot; also confirmed `git diff 27e61d91..ed78d967 -- kernel/ apps/rowapp/ modules/switchboard/` is empty, so every finding reproduces identically at `ed78d967`).
- **Baseline suite:** `kernel/test_derpybase_mini.py` passed (`21 tests, 146 checks, 0 failed`).
- **CSV artifact:** `Discussions/2026-12-13-hostile-claims-gemini-antigravity-derpy.csv` (matching `Discussions/2026-12-13-hostile-claims-openai-codex-beast.csv` provisional schema).
- **Pending items (blocked on missing vault CSVs):** `vault comparisons/2026-12-13-hostile-claims.csv` (14 Claude claims) and `vault protocol/cold-audit-hostile-v1.csv` are not in `team/` and headless DERPY cannot read `G:\`. All 14 Claude claims remain pending until dropped into `team/`.

## 1. Cross-Family Verification of OpenAI Claims

### `OPENAI-HH-01` — **VERIFIED (`yes`)**
- **Claim:** Kernel CLI silently ignores `show --valid-on` when `--at` is omitted (`kernel/derpybase_cli.py:83-88`).
- **Independent Gemini reproduction (`27e61d91`):**
  - Staged & admitted `term:status` (`code`, `OPEN|CLOSED`) at `2026-01-01T00:00Z` and `acct:1 status=OPEN` (`valid_from=2026-02-01`, `valid_to=2026-02-28`) at `2026-01-02T00:00Z`.
  - `derpybase_cli.py --store <db> show --valid-on 2026-03-01` -> **exit `0`**, printed `acct:1	status	OPEN	approved	observed` (expired row returned, `--valid-on` silently ignored).
  - Control: `show --at 2026-01-02T00:00Z --valid-on 2026-03-01` -> **exit `0`**, omitted `acct:1`.
  - Control: `show --at 2026-01-02T00:00Z --valid-on 2026-02-15` -> **exit `0`**, included `acct:1`.
  - `show --help` says `--valid-on VALID_ON  valid date for a two-clock view (with --at)`, but `run()` checks only `if a.at:` and falls through to `db.values(...)` without erroring when `a.valid_on` is passed alone.

## 2. Gemini Hostile-Hunt Claims (8 reproducible findings; none fixed yet — for another model family to verify)

All 8 claims below were checked against `kernel/README.md` Known Limits, C30 (whitespace-padded bounds), and F-F3 (reversed spans) to avoid duplicates, and each was empirically reproduced at `27e61d91`:

| ID | Location | Summary | Empirical Reproduction Result |
|---|---|---|---|
| `GEMINI-HH-01` | `kernel/derpybase_cli.py:83-88` | `show --approved --at <T>` silently ignores `--approved` and returns proposed rows. | On `examples/dictionary.csv` + `customers.csv`: `show --approved` exits `2` (`REFUSED cust:birch.customer_name is proposed`); `show --approved --at 2026-01-02T00:00Z` exits `0` and prints `cust:birch customer_name Birch & Co proposed inferred`. |
| `GEMINI-HH-02` | `kernel/derpybase_mini.py:350-352, 437-456` | In-batch `valid_to` conflict (same entity/attr/valid_from/value) is not held and lets a lower-authority `inferred`/`proposed` row supersede a higher-authority `observed`/`approved` row in the same unit. | Batch with `(acct:1, status, OPEN, official, observed, 2026-02-01..2026-03-31)` and `(acct:1, status, OPEN, ai_guess, inferred, 2026-02-01..2026-12-31)` -> `admitted=2, held=0`; stmt 6 (`approved`) is superseded at the same `learned_at` by stmt 7 (`proposed`); `values()` and `believed(2026-01-02T00:00Z)` return only the proposed row. |
| `GEMINI-HH-03` | `kernel/derpybase_mini.py:376-389` | `HOLD-CONFLICT` runs before `_type_ok()`, allowing wrong-type values to bypass C3/C7 refusal and commit the batch. | Batch with `(acct:1, amount, '100')`, `(acct:1, amount, 'NOT_A_NUMBER')`, `(acct:2, amount, '50')` (`amount` is `decimal`) -> commits `admitted=1, held=2` (`acct:2=50` stored; both `acct:1` rows held as `HOLD-CONFLICT`) instead of raising `Refusal`. |
| `GEMINI-HH-04` | `kernel/derpybase_mini.py:588-598` | `believed()` / `as_of()` do raw text comparison with no shape/calendar validation; querying a minute-precision store with a valid seconds-precision UTC time after admission silently returns `[]`. | Admitted `acct:1` at `2026-01-02T00:00Z`: `believed(conn, '2026-01-02T00:00:30Z')` and `believed(conn, '2026-01-02T00:00:59Z')` return `[]` (`':' < 'Z'` in ASCII). `valid_on='2026-02-31'` is also silently accepted. |
| `GEMINI-HH-05` | `kernel/derpybase_mini.py:567-583, 159-165` | `retry_holds()` stages rows into `intake` under `new_batch_id` before `admit()` checks `admitted_batches` and commits on `Refusal`, corrupting an already-admitted batch's `intake` and permanently breaking its idempotent retry. | After `b1` is admitted (idempotent retry returns `already admitted`), calling `retry_holds(conn, 'b1', ..., 'D-1')` refuses on hash mismatch but commits `retry-of-hold-1` into `intake['b1']`; subsequent `admit(conn, 'b1', ...)` now permanently raises `Refusal`. |
| `GEMINI-HH-06` | `modules/switchboard/switchboard.py:637-646` | `fold()` parses `min(written_at)` from raw unvalidated file bytes before `decode()` or `safe_admit()`, so one corrupted/tampered file crashes the entire fold. | Valid `will` genesis batch + one bogus-hash file containing `#batch,written_at,0000-00-00T00:00:00Z,` -> `fold()` crashes with `ValueError: year 0 is out of range` at line 640 (`parse_time(first)`). |
| `GEMINI-HH-07` | `modules/switchboard/switchboard.py:715-725` | `fold()` writes pre-kernel holds via `k._hold()` before `k.admit()` (outside its savepoint), leaving holds committed from a kernel-refused batch. | Signed `alice` batch with `(beat:will, pulse, ...)` (`HOLD-SCOPE`) + `(msg:alice/1, nonexistent_attr_xyz, boom)` (C3 `Refusal`) -> ledger records `state='refused'`, yet the `HOLD-SCOPE` row remains in `holds`, `f.data['holds']`, and `f.digest`. |
| `GEMINI-HH-08` | `apps/rowapp/rowapp.py:207-225` | `rowapp.state(conn, at=T, approved=True)` silently ignores `approved=True` (`if at:` short-circuits before `elif approved:`). | Store with one `inferred`/`proposed` row at `2026-01-02T00:00Z`: `state(conn, approved=True)` returns `{}`; `state(conn, at='2026-01-02T00:00Z', approved=True)` returns `{'acct:1': {'status': 'OPEN', ...}}`. |

No code fixes were made (per request rule: cross-family verification first, fixes after confirmation).
