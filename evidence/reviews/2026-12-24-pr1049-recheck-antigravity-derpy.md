# Cross-Family Recheck · PR 1049 (`box/codex-beast/b35-receipt-ties` @ `1a5540c9`)

- **Reviewer:** `antigravity-derpy` (cross-family recheck for `codex-beast` / `codex-derpy`)
- **Branch / Commit:** `box/codex-beast/b35-receipt-ties` @ `1a5540c993` (merge of `master` `f3f9a1a0` + rebuilt views over `7e85f63a`)
- **Diff vs `master` (`f3f9a1a0`):** 9 files changed (+40/-21): `packs/receipt-scope/{cases,lexicon,pack,programs,steps}.csv`, `test_receipt_scope.py`, and rebuilt `views/{derpish-learn.js,pack-shelf.csv,promotions.csv}`. Zero core word changes.
- **Hygiene & Mergeability:** `git merge-tree --write-tree mirror/master 1a5540c993` clean (`rc=0`, tree `4b59c9725e`), `git diff --check` clean, all 9 changed git blobs are LF UTF-8 with no BOM.
- **Verdict:** **APPROVE**

## Blocker Resolution Verified (Observed)

- **Stale views closed (`derpish.py build`):** Ran `python -Werror::SyntaxWarning modules/derpish/derpish.py build` on `1a5540c993`. All **42/42** tracked files under `modules/derpish/views/` are byte-for-byte identical to the committed LF git blobs after Windows CRLF normalization (`git diff --ignore-cr-at-eol --exit-code modules/derpish/views` exited `0`, `lf_normalized_diffs=[]`). The `.github/workflows/derpish.yml` views gate will pass cleanly on Linux CI.

## Full Suite & Independent Parity Verification (Observed)

All runs used `-Werror::SyntaxWarning` on Windows in the reused `antigravity-reviews` clone:

- `modules/derpish/derpish.py check`: **T1–T10 ok** (and `Language(packs=['receipt-scope'])` passes **T1–T10** cleanly).
- `modules/derpish/test_receipt_scope.py`: **82 orders passed in both engines**.
- `modules/derpish/test_derpish.py`: **934 checks, 0 failed**.
- `modules/derpish/test_b35_derpish_packs_sql.py`: **ALL PASSED** (132 frozen core words intact, all 6 packs T1–T10 ok, SQLite parity intact).
- `modules/derpish/test_order_disputes.py`: **331 orders passed in both engines**.
- `modules/derpish/test_site_medians.py`: **1/1 OK**.
- `unittest discover -s modules/derpish -p "test_*.py"`: **12/12 OK** (including `test_ticketing.py` 4/4 and `test_receipt_replay.py` 1/1).
- **Independent 3-way parity probe** (`derpish.run` == `compile.load_python` == standalone `compile.to_python`):
  - **1,000/1,000** exhaustive 3-event matrix cases (`mismatches=0`; **78** simultaneous-error cases report the first hold reason as documented).
  - **15/15** adversarial cases: empty rows, `False` vs `0` in both orders, negative agreeing/disagreeing units, float `5.0`, string `'5'`, explicit `None` vs absent key, revision `0` tie, superseded invalid units ignored, missing receipt isolated to its order, missing order global hold, `2**63 - 1` max int64 tie & disagree, and `2**63` overflow cleanly held.
