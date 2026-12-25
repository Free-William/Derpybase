# The twin check: code and process documents that stand alone

Rule U6 (process log #60, Will 2026-12-25): **data first, code last, never code alone.** Code is the last resort,
and when it exists the same logic also lives as rows, held equal by a check. Complex process documents are fine as
documents, as long as the same core information also lives as rows that can reproduce their salient points without
loss. Code with no data backend that can reproduce it is the timeline the field drifted into; this check measures how
far we are from the one that always kept code and data together.

This page answers one question per file: **does it have a rows twin?**

| Status | Meaning |
|---|---|
| `generated` | The file is built from rows (its header says so: "Change the rows, not this file"). The rows are its twin by construction. |
| `twin` | A claim in `rows/claims.csv` says the whole file is mirrored by rows, and names the check that holds the two equal. |
| `partial` | A claim covers part of the file (one symbol, one block), or the header says only one block is drawn from rows. |
| `alone` | No twin yet. |

```
python tools/data-in-code/twins/twins.py                  # out/units.csv + out/summary.csv + the summary
python tools/data-in-code/twins/twins.py --check          # also fail on a broken claim (CI)
python tools/data-in-code/twins/twins.py --alone kernel   # the biggest files with no twin in one layer
python tools/data-in-code/twins/test_twins.py
```

## Data first

Every decision is a row:

- `rows/claims.csv`: one row per twin claim: the file, the symbol it covers (blank for the whole file's named part),
  `whole` yes/no, the rows twin, the check (`path::function`) and what it covers. A claim whose file, twin, check,
  check function or symbol is missing fails `--check`.
- `rows/markers.csv`: the header text that shows a file is drawn from rows (`generated`) or that one block is (`block`).
- `rows/doc_scopes.csv`: which documents count as process documents (globs; `*` stays in one folder, `**/` crosses).
- `rows/settings.csv`: how many header lines a marker may sit in.

Code files and their layers come from the architecture walk (`../walk/out/files.csv`); tests are left out.
Lines are the walk's non-prose lines for code and non-blank lines for documents.

## First reading (2026-12-25, master ce29864)

| Kind | Layer | Files | Lines | Generated | Partial | Alone | Lines alone |
|---|---|---|---|---|---|---|---|
| code | all | 667 | 136,416 | 5 | 3 | 659 | 96.0% |
| code | kernel | 10 | 7,264 | 0 | 3 | 7 | 28.4% |
| code | language | 40 | 7,904 | 1 | 0 | 39 | 99.8% |
| code | studio and viz | 340 | 53,229 | 3 | 0 | 337 | 100.0% |
| doc | all | 124 | 10,322 | 13 | 2 | 109 | 85.7% |
| doc | modules | 72 | 4,749 | 8 | 0 | 64 | 81.8% |
| doc | docs | 35 | 3,482 | 0 | 1 | 34 | 97.4% |

Full table: `out/summary.csv`; every file: `out/units.csv`.

**How to read it.** This is the honest baseline, not a verdict. Much of our code is an engine that *reads* rows (the
walk puts 57% of product lines in reach of rows with adapters), but the engine's own logic still has no rows twin, so
it counts as alone here. The three kernel claims are real and checked:

- `kernel/semantic_layer.py` `TRANSFORMS` (calendar levels) ↔ Derpish `programs.csv`, held equal by `t2_calendar_matches_kernel`.
- `kernel/bi_roundtrip.py` type maps ↔ `semantic-layer/rowkit/typemaps.csv`, held equal by `test_kernel_maps_agree_with_the_rows`.
- `kernel/derpybase_mini.py` `admit` data gate ↔ the Derpish Kernel fork's `gate.csv`, held equal by `test_dkernel.py`
  (same store, holds and receipts on 300 messy batches; dictionary rows, engine holds and retries not covered).

A partial file counts all its lines as partial, so `partial` overstates coverage and `alone` is the floor to watch.

## Next

- Claim the twins that already exist but aren't written down (code-layer cards with a Derpish word, the walk-to-rows fork's agreeing functions).
- Kernel first: the 7 kernel files that stand alone, then language, then the rest by layer order.
- Documents: give the hand-written process docs (docs/, spec/) a rows core they can be drawn from, the way PROCESS.md and MISTAKES.md already are.
