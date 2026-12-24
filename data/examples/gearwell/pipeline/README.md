# Gearwell load path: 60 monthly drops to the semantic layer, timed

This folder loads Gearwell's staging drops ([../README.md](../README.md)) the way a plan would, one month at a time in
delivery order, and times every stage. It reads only the staging files. The answer key is used once, at the end,
for the witness checks.

```
python run.py --staging /tmp/gw/staging --answer /tmp/gw/answer_key --meta /tmp/meta --work /tmp/gwp/full --box cloud
python run.py ... --no-admit                 # the plain ETL route: no kernel gate
python run.py ... --drops 57                 # stop after 57 drops (a saved load)
python run.py ... --resume --last 3          # carry on from a saved load: the last 3 drops, live
python run.py ... --finish                   # rerun only the witnesses and outputs on a finished load
python timing.py runs                        # runs/summary.csv: every box, every stage
```

Standard library only. `--meta` is the folder `fetch_metadata.py` writes (it enables the risk stage).

## The stages

Each stage is a row in [stages.csv](stages.csv). What it does is rows too: the code only interprets them.

| Stage | Rows | What it does |
|---|---|---|
| land | (manifest) | checks every file against `MANIFEST.csv` (rows, bytes, sha256). A byte-identical resend in the same drop, or an unchanged snapshot, isn't staged again. A feed that didn't come is noted |
| stage | | copies each file as text into `raw_<feed>`, with its drop, file and line. A byte-order mark and repeated header lines are counted and skipped. A column added midstream becomes a new column |
| gate | [checks.csv](checks.csv) | one SQL condition per check. A failing row is **held** with a code and reason and stays out of conform; a `note` is recorded and the row goes on; a `file` check holds a whole file (one month of Medicaid claims in cents) |
| conform | [conform.csv](conform.csv) | members and coverage from each member's newest roster file (plus earlier spans that ended before a gap), the Medicare id crosswalk (CCLF9), member months, every claim version, then each touched claim chain rebuilt from its newest version (cancels remove it) |
| admit | [attrs.csv](attrs.csv) | the drop's changed members and claims go through the DERPYBase kernel gate, learned at the drop's date. A retro change archives the old value, so what we believed before can still be read |
| analytic | | cost by member and month, stays (interim bills and transfers merged), ED visits that didn't become admissions |
| risk | | CMS-HCC V24/V28 blended score for each member-year whose diagnoses changed, once CMS has sent the member's status, beside the score CMS reported |
| reality | [reality/rows](reality/README.md) | after the last drop: checks for records that are fine alone and impossible together (a part used after it was taken away, care after death, an office visit inside a hospital stay). Flags sit beside the data in `r_flag`, never change it, and keep their id across runs; [reality/](reality/README.md) traces each to its file and line and exports everything |
| layer | [witness.csv](witness.csv) | the dictionary (at the start); the witnesses against the answer key (at the end) |

## Timings

Runs are in [runs/](runs/), one folder per box, each with `hardware.csv` (CPU, memory, OS, Python, SQLite) beside
`timing.csv` (seconds per stage per drop), `witness.csv` and `holds.csv`. [runs/summary.csv](runs/summary.csv) puts
them side by side, with how many monthly drops each run covered, whether it admitted into the store, and any
container limits. Read `cloud-live` as three months on a restored 57-drop save, not a full load.

DERPY's run (Codex on DERPY) was in a Docker sandbox limited to 2 CPUs and 4 GiB of memory, with the workspace on a
Windows mount: 6 h 57 min for the full route, against about 19 minutes on BEAST. Its row counts, holds and witnesses
match BEAST and the cloud box exactly. Codex on BEAST reviewed it: 78% of the extra time is the kernel admit, slower in
all 60 months, so the gap points at storage under those limits rather than the processor. Codex on DERPY then replayed January 2026
from the same December snapshot under the same limits, once with the databases on the Windows mount and once on
container-local disk ([runs/io-trial-derpy.csv](runs/io-trial-derpy.csv)): 528 s against 101 s, with the admit at 402 s
against 70 s, and identical facts, receipts, holds and store hashes. One pair, cache effects not controlled, but it
supports the storage reading: keep work.db and store.db on local disk. The DERPY build ran
out of the container's memory once and was rerun with compressed render buffers (306 s).

## What the gate and conform handle, and what they don't yet

Handled: cancel/replace chains and resent rows (B02, B03), interim SNF bills and transfers merged into one stay
(B04, B05), ED rolled into an admission (B06), observation kept out of stays (B07), replaced Medicare ids (B11), late
deaths (B12), retro adds and terms through the newest roster (B13, B14), diagnosis forms (B17), dropped leading zeros
(B19), date formats (B20), a new column (B21), a resent month (B22), a missing month (B23, noted), an empty file
(B24), dates out of order and negative paid on originals (B25, B26, held), placeholder dates (B33), the V24/V28
blend (B36), one month in cents (B40, held as a file), off-roster facilities and Medicare secondary payer (B41, B45,
noted), a byte-order mark and repeated header (B43).

Stays and ED visits are rebuilt for every member a touched claim chain ever belonged to, and for every member whose
claims changed owner through the id crosswalk, so a void or a reassignment leaves nothing stale; a full run matches a
clean rebuild row for row. An ED visit joins an admission (`via_ed`) only one-to-one: on the admit day or the day
before, at the first hospital or sent from another (status 02). A visit two admissions could claim, or an admission
with two candidate visits, stays a standalone visit. Codex on BEAST and DERPY found these gaps (B35, 2026-12-18) and
their probe is [test_analytic.py](test_analytic.py). The committed runs predate the fix: rerun on the plain route
after it, stays are 17,641, SNF stays 7,076 and standalone ED visits 39,171; the other witnesses are unchanged.

Not yet: the lag tail is loaded but not estimated (no completion factors, B01); planned readmissions aren't excluded
(B08); ICD-10 codes outside their valid window aren't checked (B18); overlapping stays and hospice overlap aren't
flagged (B27, B39); a facility's new CCN after a change of ownership isn't linked (B28); the same robot under a name
variant isn't merged (B31); ADT, MDS and Part D aren't used yet (B37, B38, B44).
