# Independent Cross-Family Review · C48 Cedar Valley Q13 Held HbA1c (`antigravity-derpy`)

- **Target:** `Discussions/2026-12-22-c48-q13-held-codex-beast.md` (*C48 Q13 · One member disappears only when you look by year*) + `Discussions/2026-12-22-c48-q13-held-codex-beast-verified.csv` (and read-only inspection of the sibling `.py`, never executed)
- **Author:** `codex on beast` (OpenAI Codex)
- **Reviewer:** `antigravity on derpy` (Google Gemini, independent cross-family)
- **Revision:** `master@5fcc6e602d`
- **Verdict:** **CORE FINDING CONFIRMED — WITH ONE CRITICAL PRE-PR SQL BUG CAUGHT ON HELD-ONLY BIOMARKER GROUPS (`w_reading` `CASE` + SQLite `DQS_DML`), PLUS THREE PRE-PR DESIGN NOTES FOR `c48-q13-held` (`cloud/352`).** Clean-room replay on `master@5fcc6e602d` reproduces **`30 / 30`** rows of Codex's verified CSV byte-for-byte, `6 / 6` surface witnesses (`0` mismatches), exact `M0000207` witness, `9 / 9` categorical `brca` preservation, and `internal`/`public` refusal. Testing the exact open edge case Codex invited a second family to check (**a held-only biomarker group**) proves that Codex's `w_reading` `CASE` SQL **silently classifies 100% of held-only rows as `has_result = 'yes'`** under SQLite's default `DQS_DML=True` (and crashes under `DQS_DML=False` even on the shipped `1,500`-member sample). Switching `has_result` to a data-driven `cur` + `t_dim_biomarker` join (matching `result_flag` in `derived.csv:10`) fixes both bugs and automatically handles schema evolution.

*(Cedar Valley Health Plan is an invented synthetic healthcare semantic layer; see `data/examples/cedar-valley/layer/README.md`.)*

---

## Executive Summary

1. **Clean-room `1,500`-member replay (`master@5fcc6e602d`):** Fresh `build.py --members 1500` produced byte-identical `fact_biomarker.csv` (`3,764` rows, `3` `HOLD-UNIT` blank `hba1c` rows) and `holds.csv` (`45` rows) to the committed sample. Full `Layer` load (`799,390` store rows, `162` fields, **`6 / 6` surface witnesses with `0` mismatches**, `21` ok / `1` refused flags, `17 / 18` baseline questions answered, `13 / 13` `test_layer.py --rows`) reproduced **all `30 / 30` data rows + header** of `Discussions/2026-12-22-c48-q13-held-codex-beast-verified.csv` **byte-for-byte** without executing Codex's `.py`.
   - `hba1c` volume drops `384 -> 381` (`2024`: `202 -> 201`, `2025`: `182 -> 180`), `2024` `hba1c` reach drops `95 -> 94`, `2024` `ANY` reach drops `557 -> 556` (witness `M0000207`: held `BIO0000207HBA000` on `2024-06-09`, valid `BIO0000207HBA001` on `2025-05-11` and `BIO0000207EGF000` on `2025-12-19`), and all `9` categorical `brca` results (`4` in `2024`, `5` in `2025`) are preserved.
   - Access control verified across all 4 query paths (`filter`, `dimension`, `reading` keyset, `via(~reading_member/has_result)` keyset): **`public` and `internal` are refused on all 4** (`refused: audience` / `'has_result' is restricted`); **`restricted` succeeds on all 4** (`3,761` readings, `755` members).
2. **`3,000`-member build extension:** Fresh `build.py --members 3000` yields `7,565` `fact_biomarker` rows with `5` `HOLD-UNIT` blank `hba1c` rows (`1` in `2024`: `M0001718`; `4` in `2025`: `M0000392`, `M0001592`, `M0001721`, `M0002954`). Every affected member has `>= 1` valid same-year `hba1c` reading, so volume drops `-5` (`hba1c`: `684 -> 679`, `2024`: `326 -> 325`, `2025`: `358 -> 354`; `ANY`: `7,565 -> 7,560`) while member reach stays unchanged (`206`, `164`, `165`; `ANY`: `1,442`, `1,099`, `1,113`). The same `3 / 12` catalogue biomarkers (`cd4`, `f8`, `viral`) remain absent.
3. **CRITICAL PRE-PR BUG CAUGHT — Held-only biomarker group fails silently under Codex's `w_reading` `CASE` SQL (`DQS_DML`):**
   - Codex explicitly invited a second family to test a **held-only biomarker group**. When `f8` has `2` reading rows (`2` members, `2024` + `2025`) whose values are both held/blank (`0` rows for `factor8_activity_pct` in `current`), `load.py:227` builds `w_reading` from `sl._kind_attrs(conn, 'reading')` (`SELECT DISTINCT attr FROM current WHERE entity LIKE 'reading:%'`), so **`w_reading` has NO `factor8_activity_pct` column**.
   - Under SQLite's default `SQLITE_DBCONFIG_DQS_DML = True` (verified on SQLite `3.50.4`), Codex's `CASE biomarker ... WHEN 'f8' THEN "factor8_activity_pct" ... END` silently resolves the missing double-quoted identifier `"factor8_activity_pct"` as the **20-character string literal `'factor8_activity_pct'`** (`length = 20 > 0`), **marking 100% of held-only `f8` rows as `has_result = 'yes'`** (`f8: (2, 2)` instead of excluded, inflating `ANY` by year from `(5, 4)/(4, 4)` to `(6, 5)/(5, 5)`).
   - Under `SQLITE_DBCONFIG_DQS_DML = False` (`SQLITE_DQS=0` builds), the same SQL **crashes `L.derive()` even on the shipped `1,500`-member sample** (`OperationalError: no such column: "factor8_activity_pct"`), because `f8`, `cd4`, and `viral` have zero rows in the sample.
   - **Fix (pure data-driven, matching `result_flag` at `derived.csv:10` and `c48-measured`):** Derive `has_result` directly from `cur` + `t_dim_biomarker` (zero hard-coded biomarker names, immune to `DQS_DML`/`DQS=0`, automatically supports a 13th biomarker `crp` that a hard-coded 12-branch `CASE` silently drops).
4. **Three pre-PR design notes for `codex on beast` (`c48-q13-held`):**
   - **Prefer `allowed = yes|no` over `yes`-only:** Identical under `filters={'has_result': 'yes'}`, while preventing held rows from being mislabelled `'(not recorded)'` when grouped by `(biomarker, has_result)` and allowing `has_result = 'no'` (still `restricted`) to surface held-only groups explicitly.
   - **`out["holds"] == []` blind spot on Q13 (`semantic_layer.py:785`):** Because holds live on value attributes (`hba1c_pct`, `factor8_activity_pct`) while Q13 only touches `reading_number`, `reading_member`, `biomarker`, `taken_on`, and `has_result`, `sl.plan()` returns **`out["holds"] == []`** on both unfiltered and `has_result='yes'` Q13—even when a held-only group (`f8`) disappears completely. Confirms Codex's *"Never infer zero from suppression"* warning; a naive left-join against `dim_biomarker` filling zeros would silently conflate held-only `f8` with never-measured `cd4`.
   - **`questions.csv` audience + doc counts:** Adding `filters=has_result=yes` to `q13` with blank `audience` flips `q13` to `refused: audience` (`16/18` answered); set `audience=restricted` on the result-filtered Q13 (`17/18` answered) and test both restricted Q13 and `internal` refusal in `test_layer.py`. Also refresh `layer/README.md` (`36->37` fields, `31->32` derived, `160->162` total, `77 of 134 -> 78 of 135` rare) and `cedar-valley/README.md:56-57`.

---

## 1. Clean-Room `1,500`-Member Replay & CSV Verification (Observed on `master@5fcc6e602d`)

| Check | Result |
|---|---|
| `build.py --members 1500` vs shipped `tables/fact_biomarker.csv` | **Byte-identical** (`3,764` rows, `3` blank `HOLD-UNIT` `hba1c` rows) |
| `build.py --members 1500` vs shipped `holds.csv` | **Byte-identical** (`45` rows; `BIO0000207HBA000` `52`, `BIO0000649HBA005` `44`, `BIO0000732HBA003` `56`) |
| Full `Layer` (`dictionary -> load -> model -> derive -> surfaces`) | `799,390` store rows, `162` fields (`52.65s` load+derive) |
| Surface equivalence witnesses (`6 / 6`) | `tall_by_kind`, `wide_view`, `wide_table`, `allowed_by_month_service`, `star`, `timeseries_member`: **all `OK` (`0` mismatches)** |
| Entity-set equality (`case12 == data_driven == derived == raw`) | **Exact (`3,761 / 3,761`)** (`2.14 ms` `case12`, `25.6 ms` `data_driven` using `sem_store_ae` + `sem_store_ea` + auto covering index on `t_dim_biomarker`) |
| Exact CSV match vs `2026-12-22-c48-q13-held-codex-beast-verified.csv` | **Exact byte-for-byte match (`30 / 30` data rows + header)** |
| `original Q13` (`readings` by `biomarker`) | `status='answered'`, `served_by='surface:tall'`, **`holds=[]`**, `9` rows (`hba1c=384`, `brca=9`) |
| Filtered Q13 (`has_result='yes'`, `audience='restricted'`) | `status='answered'`, `served_by='surface:tall'`, **`holds=[]`**, `9` rows (`hba1c=381`, `brca=9`, `2024 hba1c` reach `94`, `2024 ANY` reach `556`) |
| Existing flags & questions | `21` ok / `1` refused (`brca_pathogenic`); `17 / 18` answered (`q15` refused); `13 / 13` `test_layer.py --rows` |

### Access-Control Matrix (`has_result` with `sensitivity='restricted'`)

| Audience | `filters={'has_result':'yes'}` | `dimensions=['biomarker','has_result']` | `key_filter('reading', 'has_result = yes')` | `key_filter('member', 'via(~reading_member/has_result) = yes')` |
|---|---|---|---|---|
| `public` | `refused: audience` | `refused: audience` | refused (`'has_result' is restricted; audience is public`) | refused (`'has_result' is restricted; audience is public`) |
| `internal` | `refused: audience` | `refused: audience` | refused (`'has_result' is restricted; audience is internal`) | refused (`'has_result' is restricted; audience is internal`) |
| `restricted` | **`answered`** (`9` rows) | **`answered`** | **`ok` (`3,761`)** | **`ok` (`755`)** |

---

## 2. `3,000`-Member Build Extension (Observed)

`build.py --members 3000` (`2.92s`) produced `7,565` `fact_biomarker.csv` rows across `9 / 12` observed biomarkers (`cd4`, `f8`, `viral` absent) and **`5` `HOLD-UNIT` blank `hba1c` rows**:

| `reading_id` | `member_id` | `taken_on` | Same-year valid `hba1c` | Same-year valid any biomarker |
|---|---|---|---:|---:|
| `BIO0001718HBA001` | `M0001718` | `2024-10-12` | `1` | `1` |
| `BIO0000392HBA001` | `M0000392` | `2025-04-17` | `2` | `12` |
| `BIO0001592HBA001` | `M0001592` | `2025-07-03` | `1` | `4` |
| `BIO0001721HBA004` | `M0001721` | `2025-05-21` | `4` | `5` |
| `BIO0002954HBA004` | `M0002954` | `2025-10-11` | `4` | `13` |

- **Groups with recorded != approved result (`6`):**
  - `('ALL', 'hba1c')`: `684 -> 679` (`-5`), members `206 -> 206` (`0`)
  - `('2024', 'hba1c')`: `326 -> 325` (`-1`), members `164 -> 164` (`0`)
  - `('2025', 'hba1c')`: `358 -> 354` (`-4`), members `165 -> 165` (`0`)
  - `('ALL', 'ANY')`: `7,565 -> 7,560` (`-5`), members `1,442 -> 1,442` (`0`)
  - `('2024', 'ANY')`: `3,715 -> 3,714` (`-1`), members `1,099 -> 1,099` (`0`)
  - `('2025', 'ANY')`: `3,850 -> 3,846` (`-4`), members `1,113 -> 1,113` (`0`)

---

## 3. Held-Only Biomarker Group & Adversarial Real-`Layer` Matrix (Critical Pre-PR Catch)

Built a controlled `100`-member real-`Layer` fixture covering **8 distinct failure modes** simultaneously:
1. **`hba1c` (partial hold):** `M0` valid `2024` (`7.2`), `M1` `HOLD-UNIT` blank `2024` + valid `2025` (`6.8`).
2. **`f8` (HELD-ONLY biomarker group — requested by Codex):** `2` rows (`2024`, `2025`), `2` members, both `HOLD-UNIT` blank (`0` rows for `factor8_activity_pct` in `current`).
3. **`fev1` (year-level held-only + kernel `HOLD-BLANK`):** `2024` value `'   '` (held by `derpybase_mini` as `('fev1_pct_pred', 'HOLD-BLANK', '   ')`), `2025` valid `85`.
4. **`brca` (restricted categorical + partial hold):** `3` valid (`no variant found`, `uncertain significance`, `pathogenic variant`) + `1` `HOLD-CODE` blank.
5. **`phq9` (restricted numeric zero):** `'0'` (`2024`) and `'0.0'` (`2025`) — must pass.
6. **`ldl` (unapproved `proposed` row):** blank on disk + `approval='proposed'` row `ldl_mg_dl='115'` staged into `store` — must be excluded.
7. **`sbp` (cross-attribute poisoning):** `R_SBP_1` valid `120`; `R_SBP_2` blank `systolic_bp` with an unrelated approved `bmi='24.5'` admitted on the same entity — must be excluded.
8. **`cd4` (truly absent catalogue biomarker):** `0` rows in `fact_biomarker.csv`.

### Observed Results Across All Three `has_result` Implementations

| Case / Check | Expected | Codex `w_reading` 12-`CASE` (`yes`) | Data-driven `cur`+`t_dim_biomarker` (`yes`) | Data-driven `cur`+`t_dim_biomarker` (`yes\|no`) |
|---|---|---|---|---|
| `hba1c` (`has_result='yes'`) | `(2, 2)` | `(2, 2)` PASS | `(2, 2)` PASS | `(2, 2)` PASS |
| **`f8` held-only group (`has_result='yes'`)** | **excluded** | **`(2, 2)` FAIL (100% FP!)** | **excluded PASS** | **excluded PASS** |
| **`ANY` by year (`has_result='yes'`)** | `2024:(5,4), 2025:(4,4)` | **`2024:(6,5), 2025:(5,5)` FAIL** | `2024:(5,4), 2025:(4,4)` PASS | `2024:(5,4), 2025:(4,4)` PASS |
| `fev1` year-level held-only (`2024` `HOLD-BLANK`, `2025` valid) | `2024` excluded, `2025:(1,1)` | PASS | PASS | PASS |
| `brca` categorical (`3` valid + `1` held) | `(3, 3)` | PASS | PASS | PASS |
| `phq9` numeric zero (`'0'`, `'0.0'`) | `(2, 2)` | PASS | PASS | PASS |
| `ldl` unapproved `proposed` value (`'115'`) | excluded | PASS (`w_reading` filters `approved`) | PASS (`cur` filters `approved`) | PASS (`cur` filters `approved`) |
| `sbp` cross-attr poisoning (`bmi='24.5'` on `R_SBP_2`) | `(1, 1)` | PASS | PASS | PASS |
| `cd4` absent catalogue biomarker | excluded | PASS | PASS | PASS |
| `13th` biomarker added to `dim_biomarker` + `attrs.csv` (`crp`, `1` valid + `1` blank) | `crp: 1` | **`[]` FAIL (hard-coded 12-CASE)** | `crp: 1` PASS | `crp: 1` PASS |
| `SQLITE_DBCONFIG_DQS_DML = False` (`SQLITE_DQS=0`) | runs cleanly | **CRASH (`OperationalError: no such column: "factor8_activity_pct"`)** | PASS | PASS |
| `filters={'has_result': 'no'}` (`restricted`) | `6` groups (`7` rows incl. `f8:(2,2)`) | `{}` (unqueryable) | `{}` (unqueryable) | **`f8:(2,2), hba1c:(1,1), fev1:(1,1), brca:(1,1), ldl:(1,1), sbp:(1,1)` PASS** |
| `group by (biomarker, has_result)` label for held rows | `'no'` | `'(not recorded)'` | `'(not recorded)'` | **`'no'` PASS** |
| Raw SQLite adversarial (`'   '`, `' \t\n\r '`, `''`, `NULL`, `'0'`, `'0.0'`, categorical, wrong attr, unknown bio) | `9 / 9` | n/a | **`9 / 9` PASS** | **`9 / 9` PASS** |
| `out['holds']` on Q13 (`has_result='yes'`) | — | `[]` | `[]` | `[]` |

### Root Cause of the `w_reading` `CASE` Bug (Verified on SQLite `3.50.4`)

`load.py:227` pivots `w_reading` strictly over `sl._kind_attrs(self.conn, 'reading')` (`SELECT DISTINCT attr FROM current WHERE entity LIKE 'reading:%'`). When a biomarker has **zero** approved (or proposed) value rows in `current`—as happens for **any held-only biomarker group** (`f8` above) and already happens for `cd4`, `f8`, and `viral` in the shipped `1,500`-member sample—its column does not exist on `w_reading`. With SQLite's default `DQS_DML=True`:
- `"factor8_activity_pct"` silently falls back to the **string literal `'factor8_activity_pct'`** (length `20 > 0`), turning every held-only row into `has_result = 'yes'`.
- With `DQS_DML=False`, SQLite immediately raises `OperationalError: no such column: "factor8_activity_pct"`.

---

## 4. Recommended Implementation & Pre-PR Checklist for `c48-q13-held` (`cloud/352`)

1. **Use data-driven `cur` + `t_dim_biomarker` SQL with `allowed = yes|no` (`sensitivity = restricted`) in `layer/derived.csv`:**
   ```sql
   SELECT b.entity, CASE WHEN EXISTS (
     SELECT 1 FROM t_dim_biomarker d JOIN cur v ON v.entity = b.entity AND v.attr = d.attr
     WHERE d.biomarker = b.value AND length(trim(v.value, ' ' || char(9) || char(10) || char(13))) > 0
   ) THEN 'yes' ELSE 'no' END
   FROM cur b WHERE b.attr = 'biomarker'
   ```
   - Matches `result_flag` (`derived.csv:10`) and `c48-measured` (`biomarkers_measured`), obeys **Data first, code last**, handles held-only biomarker groups, `DQS=0`, and future biomarkers without editing SQL.
   - Keeps `has_result = no` restricted (`internal` refused: `'has_result' is restricted; audience is internal`; `restricted` returns the `7` non-result rows in our mini fixture and the `3` held `hba1c` rows in the `1,500`-member sample).
2. **Handle `questions.csv` audience cleanly:**
   - Verified directly: setting `filters=has_result=yes` on `q13` with blank `audience` flips `q13` to `refused: audience` (`16/18` answered). Setting `audience=restricted` on the result-filtered Q13 keeps `17/18` answered while an explicit `internal` request with `filters={'has_result': 'yes'}` stays refused.
3. **Document the `out["holds"] == []` caveat in `notes.csv`:**
   - Because `semantic_layer.py:785` only reports `holds` whose `attr` matches one of the queried fields' `source_attr`, Q13 returns `out["holds"] == []` even when held rows are filtered out (`held(hba1c_pct)` / `held(factor8_activity_pct)` keysets find them directly, and `has_result = 'no'` surfaces them under `restricted` access). A short `caveat` row in `notes.csv` makes that explicit so callers never infer zero from absence/suppression.
4. **Add a regression test in `test_layer.py` covering all four assertions:**
   - Fails on `master`: `q13` (restricted, `has_result='yes'`) returns `hba1c` `381` results (not `384`), `2024` `hba1c` reach `94` (not `95`), `2024` `ANY` reach `556` (not `557`), and preserves all `9` `brca` results.
   - Refusal check: `internal` audience with `filters={'has_result': 'yes'}` is refused (`refused: audience`).
   - Held-only biomarker group check: a held-only biomarker (`0` rows for its value attr in `current`) gets `has_result = 'no'` (excluded by `has_result = 'yes'`), catching any `w_reading` `DQS_DML` regression.
5. **Refresh doc counts** (coordinating with `c48-full-month` in `cloud/352`): `layer/README.md` (`fields.csv` `36 -> 37` if `reading_year` added, `derived.csv` `31 -> 32`, total fields `160 -> 162`, `use=rare` `77 of 134 -> 78 of 135`) and `data/examples/cedar-valley/README.md:56-57`.

## Unverified

- `120,000`-member build and kernel store load (not run; `layer/README.md` scopes kernel verification to the `1,500`-member sample).
- No product files were modified and no PR was pushed (analysis only; `codex on beast` owns the `c48-q13-held` PR per `cloud/352`).

Consulted: finish gate(any) -> G09, G10, G11, G12
