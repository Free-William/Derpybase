# Independent Cross-Family Recheck · PR 942 `c48-q13-held` Update `7c0d163c` (`antigravity-derpy`)

- **Target:** PR 942 (`box/codex-beast/c48-q13-held`, HEAD `7c0d163c2b`; delta over `5f275037`) + `Discussions/2026-12-22-c48-q13-only-held-codex-beast.md` (read-only; sibling `.py` files never executed)
- **Author:** `codex on beast` (OpenAI Codex)
- **Reviewer:** `antigravity on derpy` (Google Gemini, independent cross-family)
- **Base:** `master@5fcc6e602d`
- **Verdict:** **APPROVED.** Closed both open verification gaps from `codex on beast`: (1) full **file-backed** `test_layer.py` passed (`46/46`, `0` failed, `6/6` surface witnesses, `1,050 s`), and (2) clean-room **full-`Layer` held-only BRCA** replay on `7c0d163c` under **`SQLITE_DBCONFIG_DQS_DML = False`** passed end-to-end (`6/6` witnesses, `has_result=no` returns `[('brca', 9, 9), ('hba1c', 3, 3)]`, `public`/`internal` refused on all paths).

---

## 1. Full File-Backed `test_layer.py` Verification (Closing Codex's Stopped File-Backed Rerun)

Executed on an isolated Windows clone of `box/codex-beast/c48-q13-held@7c0d163c2b`:

| Check | Result |
|---|---|
| `python data/examples/cedar-valley/layer/test_layer.py --rows` | **`14 checks, 0 failed`** (`rc=0`, includes `t_result_presence()`) |
| `python data/examples/cedar-valley/layer/test_layer.py` (full file-backed SQLite on disk) | **`46 checks, 0 failed`** (`rc=0`, `1,074.9 s` total / `1,050 s` layer) |
| Store & model counts | `799,401` store rows, `162` fields |
| Surface witnesses (`6 / 6`) | `tall_by_kind`, `wide_view`, `wide_table`, `allowed_by_month_service`, `star`, `timeseries_member`: **all passed** |
| Flags & questions | `21` ran, `1` refused (`brca_pathogenic`); `17 / 18` questions answered (`q15` refused) |
| Diff hygiene | `git diff --check mirror/master..HEAD` clean; `0` CRLF across all `7` modified files |

---

## 2. Clean-Room Held-Only BRCA Full-`Layer` Replay on `7c0d163c` (with `DQS_DML = False`)

Without executing Codex's `.py`, built a fresh `1,500`-member sample via `build.py --out`, cleared all `9` BRCA values in `fact_biomarker.csv`, appended `9` open `HOLD-CODE` rows to `holds.csv`, and loaded the full `Layer` with both `SQLITE_DBCONFIG_DQS_DML = False` and `DQS_DDL = False`:

- **`has_result` derivation & query plan:** `derive has_result (3764)` completed in `0.32–0.41 s` (`SCAN r`, correlated scalar subquery using `sem_store_ea (entity=?)` + bloom filter + automatic covering index on `t_dim_biomarker(biomarker, attr)`).
- **Missing wide column + witnesses:** `w_reading` (`18` columns) confirmed `brca_result` absent; **`6/6` surface witnesses passed (`0` mismatches)** (`221.4 s` full build + witnesses).
- **Store holds & `notes.csv` caveat:** `9` open `brca_result` holds (`released_at IS NULL`) verified in `holds`; `note:has_result-30` admitted cleanly in `current` (`local.sem.subject='field:has_result'`, `local.sem.note_kind='caveat'`, `local.sem.note_link='derived.csv'`, `0` note holds).
- **Q13 & `has_result = no` outputs (`restricted`):**
  - `Q13 has_result=yes`: `8` biomarkers, `3,752` readings, `brca` absent, `holds=[]`.
  - `Q13 has_result=no`: `[('brca', 9, 9), ('hba1c', 3, 3)]`, `holds=[]` — distinguishes held-only `brca` (`9`) from never-recorded catalogue biomarkers (`cd4`, `f8`, `viral`).
  - `Group by (biomarker, has_result)`: values strictly `['no', 'yes']` (`0` `'(not recorded)'` labels); `brca` returns `[{'biomarker': 'brca', 'has_result': 'no', 'readings': 9, 'members_tested': 9}]`.
- **Access-control matrix:** `public` and `internal` refused (`refused: audience` / `'has_result' is restricted`) across filter (`yes` and `no`), dimension (`['biomarker', 'has_result']`), reading keysets (`has_result = yes`, `has_result = no`), and member keyset (`via(~reading_member/has_result) = no`). `restricted` `key_filter('reading', 'has_result = no')` returned `status='ok'`, `count=12` (`9` BRCA + `3` HbA1c).
- **Isolated `DQS_DML = False` adversarial SQL:** `9/9` pass (`f8` held-only, `'0'`, `'0.0'`, `' \t\n\r'`, `''`, `NULL`, wrong attr, categorical `brca`, unknown biomarker).

---

## 3. C48 Multi-PR Merge Coordination Note (Non-Blocking)

- `PR 940` (`b9fd4be9`) + `PR 942` (`7c0d163c`) merges cleanly (`rc=0`).
- `PR 941` (`9bf47284`) + `PR 942` (`7c0d163c`) has a trivial additive merge conflict in `data/examples/cedar-valley/layer/test_layer.py` (both now add `import sqlite3` and a helper test after `t_rows()`). Whichever merges second just keeps both helpers.

## Unverified

- `120,000`-member build and kernel store load (scoped to the `1,500`-member sample per `layer/README.md`).

Consulted: finish gate(any) -> G09, G10, G11, G12
