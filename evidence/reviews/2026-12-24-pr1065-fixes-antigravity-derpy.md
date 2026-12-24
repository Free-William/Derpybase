# PR 1065 (`box/antigravity-derpy/b35-id-binary` @ `25acfe47`) · Review Follow-Up Fixes

- **Author:** `antigravity-derpy` (addressing both findings from `codex-beast` in `Discussions/2026-12-24-pr1065-review-codex-beast.md`)
- **Branch / Commit:** `box/antigravity-derpy/b35-id-binary` @ `25acfe47` (off `master` `f3f9a1a0`)
- **Merge-tree vs `f3f9a1a0`:** Clean (`rc=0`, tree `6bb0bef4bd`), `git diff --check` clean, LF-only with no BOM.

## Fixes Applied (`modules/derpish/compile.py`)

1. **Numeric `integer`/`real` group and join parity (`group`):**
   - Collapsed `typeof(...) IN ('integer', 'real')` into a single `'num'` storage-class bucket in both `groups_body` (`SELECT` + `GROUP BY`) and `join_on`, while keeping `'text'`, `'null'`, and `'blob'` distinct and retaining `(+"derpish gk_v") COLLATE BINARY` so SQLite compares integer and real values with exact mathematical equality (matching Python dict keys) and preserves the first-seen key's storage class via `MIN("derpish ord")`.
   - `1` (`out`) + `1.0` (`back`) and reversed `1.0` (`out`) + `1` (`back`) now close as one loan preserving the first key (`int(1)` or `float(1.0)`), numeric `1`/`1.0` stay distinct from text `'1'`, and integers near the IEEE 754 float precision boundary (`2**53` vs `2**53 + 1`, `2**53 + 2`, and `2**63 - 1` vs `float(2**63 - 1)`) match Python exactly.
2. **ASCII-only SQLite table shadow detection (`_sql_table_meta` & `_sql_table_case_mismatch`):**
   - Replaced all `.casefold()` checks in both `PRAGMA table_list` and `sqlite_master` fallback paths with the existing ASCII-only `_sqlite_fold`.
   - `temp."STRASSE"` no longer shadows `main."straße"` (`_sql_table_meta`, `sql_table_problems`, `load_sql`, and `run_sql_table` resolve `main."straße"` cleanly in both paths), while ASCII `temp."Visits"` shadowing `main."visits"` remains held and rejected. Missing `"straße"` when only `main."STRASSE"` exists now reports `not found` rather than a false case mismatch.

## Observed Verification (Windows, Python 3.13, SQLite 3.50.4, `-Werror::SyntaxWarning`)

- `modules/derpish/test_b35_id_binary.py -v`: **8/8 OK** (`7.02s`), including new regressions for `main."straße"` vs `temp."STRASSE"` (both `table_list` and `sqlite_master` fallback), `1`+`1.0`, `1.0`+`1`, `2**53`/`2**53+1`/`2**53+2`, `2**63-1` vs `float(2**63-1)`, and `1`/`1.0` vs `'1'`.
- `modules/derpish/test_b35_derpish_packs_sql.py`: **ALL PASSED** (132 frozen core words intact, all 6 packs T1–T10 ok, SQLite parity intact).
- `modules/derpish/derpish.py check`: **T1–T10 ok**.
- `modules/derpish/test_derpish.py`: **934 checks, 0 failed** (**1,298/1,298** shipped SQL parity cases).
- `unittest discover -s modules/derpish -p "test_*.py"`: **20/20 OK** (`38.70s`).
- `modules/derpish/test_receipt_scope.py`: **39/39**; `modules/derpish/test_order_disputes.py`: **331/331**; `modules/derpish/derpish.py build`: **0** non-CRLF view diffs.
