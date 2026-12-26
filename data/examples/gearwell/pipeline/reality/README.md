# Reality checks: contradictions the load can't see

Some records are each fine on their own and impossible together. A robot's left arm is taken off in January, and in
February a hospital bills surgery on the left hand. Each claim passes every gate: valid codes, valid dates, a real
member. The contradiction only shows when the two are read side by side, months and files apart, with some
knowledge of what a hand is part of. That is analytic context, so it runs after the load, as its own stage.

**Nothing is deleted or changed.** A check writes a flag beside the data. Each flag can be walked back step by step
to the file and line each piece of evidence came from, and each possible fix says what else it would move.

## What runs

The `reality` stage (order 9 in [../stages.csv](../stages.csv)) runs after the last drop and on `run.py --finish`.
Everything it does is rows in [rows/](rows/):

| Rows | What they say |
|---|---|
| [rules.csv](rows/rules.csv) | the fourteen checks, R01-R14: label, impossible or a question, what each reads, **why the load can't catch it**, plain words, the SQL and **who found it** |
| [parts.csv](rows/parts.csv) | 26 body parts and what each is part of (hand is part of forearm is part of arm; each eye, kidney and ovary on its own side), and the sex a part is usually found in |
| [bodymap.csv](rows/bodymap.csv) | which ICD-10-CM / ICD-10-PCS codes take a part away (amputation, acquired absence, removal) or need it (surgery, a fracture, an ulcer, a cyst). A prefix is a pattern: `S92??2` is every left foot or toe fracture, because the 6th character says the side. `check` matches every pattern against the real code list |
| [ages.csv](rows/ages.csv) | codes that belong in an age band (Z38 liveborn is impossible on an adult; O80 delivery outside 10-60 is impossible, any other O code a question). When two rows match, the longer one wins |
| [repeats.csv](rows/repeats.csv) | events a body can only have so often (a delivery: at least 180 days apart), for R09 |
| [traits.csv](rows/traits.csv) | things that don't change (blood type), for R13 |
| [prep.csv](rows/prep.csv) | the working tables the checks read: every diagnosis the files carry (including the Medicaid claim's two codes and Part B codes 5-12, which conform leaves out), current claims with their member, body-part evidence, age-band evidence, injuries, transplants and dialysis |
| [office_billed.csv](rows/office_billed.csv) | codes billed from the office while the robot is elsewhere, which R05 leaves out |
| [frames.csv](rows/frames.csv) | the 13 steps of a trace, from the raw file line to the flag and the numbers around it |
| [fixes.csv](rows/fixes.csv) | for every check, the fixes an analyst might try, and a query for what each would change (this flag, or every flag like it) |
| [export.csv](rows/export.csv), [suite_datasets.csv](rows/suite_datasets.csv), [suite.csv](rows/suite.csv) | the export's tables and its semantic datasets with labels, units and sources |

| Check | Kind | Example | Found by |
|---|---|---|---|
| R01 a part used after it was taken away | impossible | surgery on the left hand a month after the left arm was amputated | Claude; widened by all three blind families |
| R02 a part the recorded sex doesn't usually have | question | a hysterectomy on a robot every roster file records as male: a person decides, never a verdict | Claude; M/F roster fix by Antigravity |
| R03 care after death | impossible | a doctor's claim running past the earliest death date anyone sent | Claude |
| R04 discharged as expired, then seen again | impossible | a hospital claim with discharge status 20 and later care, counted and summed on one flag | Claude; placeholder end dates by Antigravity |
| R05 in the office while in a hospital bed | impossible | an in-person office visit (place of service 11) inside a merged inpatient stay | Claude; office-billed codes by Antigravity |
| R06 a code outside its age band | impossible / question | a newborn code on a 60-year-old; a delivery at 85 | Claude; pregnancy ages by Antigravity and Codex on BEAST |
| R07 the plan paid while the robot wasn't enrolled | question | Medicaid payments netting above zero in a month the newest roster gives no coverage, counting every month a stay runs through | Claude; net and spanned months by Antigravity |
| R08 in two places at once | impossible | a hospital stay and another hospital or nursing facility stay sharing two or more nights | Antigravity and Codex on BEAST, both blind; nursing facilities (two at once too) by Antigravity |
| R09 a once-only event repeated too soon | impossible | two deliveries 35 days apart | Codex on BEAST |
| R10 weeks of pregnancy don't add up | question | week 34, then week 12 two weeks later; or week 12, then week 34 the next day | Codex on BEAST; the forward jump by Codex on DERPY; same-day and longer windows by Antigravity on DERPY |
| R11 an injury still coded as new months later | question | a hip fracture's initial-encounter code on an office visit 180 days on | Antigravity |
| R12 dialysis after a kidney transplant, no failure code | question | maintenance dialysis 120 days after a transplant with no T861 in between | Antigravity |
| R13 a fixed trait recorded two ways | question | blood type O negative and AB positive on the same day | Codex on DERPY |
| R14 care before birth | impossible | a doctor's visit dated five years before the robot's birth date | Antigravity |

### The blind round

Three other agent families planted cases without seeing the rules or the flags: Codex on BEAST (CB01-CB08, [PR 1039](https://github.com/Free-William/Derpybase/pull/1039)), Antigravity on DERPY (AG01-AG10, [PR 1041](https://github.com/Free-William/Derpybase/pull/1041)) and Codex on DERPY (CD01-CD06 plus a blood-type case, planted here as rows). The rules as they stood caught 6 of 24. The synthesis kept one check per gap that two families found or one family proved, and widened the body map from single codes to patterns, so a toe fracture is caught by side whatever toe it is.

On the 400-robot sample with every case planted (and the generator fix in PR 1040): **all 35 planted cases are caught** (12 by Claude, 8 CB, 5 CD, 10 AG), the control (right foot gone, then a left toe fracture) is not flagged, and every one of the flags is on a planted case. Earlier runs also flagged 9 crossover lines running past death and 1 crossover paid after Medicaid coverage ended, none planted: generator slips, fixed by the generator thread in PR 1040.

Codex on DERPY's blood-type case found something deeper: a Part B claim chain is keyed on robot, dates, doctor and code, so two same-day lines with one code fold into one chain and the second is hidden. R13 reads every original version, so it still counts; the fix for the key itself is the generator and conform stage's to make.

```sh
python build.py --meta META --blind --blind-ag --out SAMPLE
python pipeline/run.py --no-admit --staging SAMPLE/staging --answer SAMPLE/answer_key --meta META --work WORK
python pipeline/reality/reality.py trace --work WORK --answer SAMPLE/answer_key --out TRACE.json
```

`--blind` plants the CB and CD rows in [blind_cases.csv](../../spec/blind_cases.csv); `--blind-ag` runs Antigravity's planter. Both use private random streams, so every other row is byte-identical. The trace marks every planted case from the answer key.

### The second review (C84)

Antigravity on DERPY and Codex on DERPY went after the merged checks looking for false flags on clean rows and contradictions that still slipped through. What they found, all fixed:

- **R06 flagged every valid newborn and pregnancy code.** The age bands were stored as text, and SQLite treats any number as less than any text. The bands are now typed as numbers, ages count calendar birthdays (a delivery on the 10th birthday is fine, the day before is not), and a question row makes a question flag. A rule can return each flag's own kind as a ninth column.
- **Held roster rows leaked.** A death date or sex on a row the gate held still reached the member and R02. Both now read only admitted rows.
- **R13 read only originals**, so a corrected blood-type typo was flagged and a conflict that arrived on an adjustment was missed. It now reads each claim's current version plus the originals of chains that were never adjusted.
- **R11 counted only revenue code 0450** as an emergency visit; every 045x code now counts.
- **Missed:** care before birth (R14), weeks of pregnancy jumping forward (R10), codes carried only on the Medicaid claim or in Part B codes 5-12 (now read through `r_dx`), a removal repeated (every removal procedure now also needs its part), a delivery recorded male (deliveries and weeks of gestation need a uterus), a hospital and a nursing facility at once (R08), and a claim that started before an expired discharge and ran past it (R04).
- **The .dsx reader** in Studio now refuses a file the manifest doesn't list and a name written twice, and opens the rest of an extract when one dataset is empty (a clean load with no flags). `export.py open` checks the same, plus entry order, storage and version.

On the sample with every blind case planted, all 35 planted cases are still caught and all 44 flags are planted ones.

### The deep audit

Antigravity on DERPY then read every rule, prep table, trace frame and fix query line by line (G1-G11). What it found, all fixed, each with a test that fails on the code before:

- **False flags:** R11 read a Part B line the gate had held; R12 let a repeat transplant's own failure code count as "a failure since", and measured from the claim's start rather than the procedure day; R07 flagged a month whose payments net to zero, and flagged care before birth a second time (R14 owns that); R13 dropped an original when a later payment update touched one line.
- **Missed:** a claim sent with a placeholder end date (no end) after death or an expired discharge (R03, R04); R04 now counts every later claim, with what was paid, on one flag per expired discharge; two nursing facilities at once (R08); weeks of pregnancy that disagree on the same day, on the same claim, or further than 60 days apart (R10, still quiet for a new pregnancy); caesarean (O82) and delivery-outcome (Z37) codes; a death only Medicare's beneficiary file sent, and robots only Medicare knows (`r_member`); the admitting diagnosis on the hospital header (`r_dx`).
- **Tidy:** the trace shows the body-map pattern a code matched; R09's fix counts event claims from every diagnosis and procedure; the export's diagnoses table carries the codes conform leaves out; Studio refuses a .dsx of any version but 1; and `run.py` makes an empty table for a feed a first drop lacks with every column from [layouts.csv](../../spec/layouts.csv), so later stages never hit a missing column.

The re-review (Codex and Antigravity on DERPY) found five more, also fixed: R05 now reads each Part B office line on its own (`r_bline`: the line's own service date and place of service, matched to its chain by claim id, rendering doctor, code and first modifier), so a claim that starts before a stay still flags an office line inside it, and a telehealth line on the same claim id no longer borrows the office line's place; R02 takes Medicare's recorded sex as a second source and never reads CMS's 0 (unknown) as a sex; R03 keeps the claim's start as its day when no end date was sent, so the trace and the fix count it; R04's fix sums every later claim, as the flag does; and the export's members include robots only Medicare knows. [test_office_lines.py](test_office_lines.py) runs Codex's six office-line cases through the real pipeline.

[test_deep_audit.py](test_deep_audit.py) runs Antigravity's own reproducer end to end (feed files through `run.py`, then reality, export and Studio's .dsx reader) and expects every finding fixed; [test_reality.py](test_reality.py) holds the small cases.

On the sample with every blind case planted, all 35 planted cases are still caught, the control is clean and all 44 flags are planted ones.

**Flags.** `r_flag` holds one row per flag. Its id is the rule plus the first 10 hex digits of
sha256(rule, robot, first claim, second claim), so it is the same on every run. Status is `open`, `evidence changed`
(a claim was cancelled or a death date corrected; the flag stays) or `answered`. `r_flag_log` records every change.

## Planted cases

Gearwell plants contradictions on purpose (busters B50-B54 in [../../spec/busters.csv](../../spec/busters.csv),
scenarios in [reality_scenarios.csv](../../spec/reality_scenarios.csv) and their claims in
[reality_events.csv](../../spec/reality_events.csv)): two lost arms and one lost leg followed by surgery below them,
two appendixes and one gallbladder removed twice, two office visits inside long stays, two newborn codes on adults,
and two sex-specific procedures framed as questions. They use their own random stream and are written after every
other claim, so every other row of every file stays byte-identical. Where each went is in
`answer_key/reality_planted.csv.gz`. On a 400-robot sample all 12 cases are caught (13 flags).

The checks also find what nobody planted. On the first sample about 90 office visits sat inside hospital stays: a
generator slip, fixed in the generator (PR 1040). Two office-billed codes stay at place of service 11 during stays
for real reasons (chronic care management G0506 and home health certification G0180, busters-blind D35), so R05 leaves
out the codes in [office_billed.csv](rows/office_billed.csv). With both, the sample has 23 flags and R05 holds just
the planted office visits (plus one planted stay that overlaps a real visit).

## Run it

```bash
python reality.py check [--meta META]            # rows refer to each other; with META every code prefix is real ICD-10
python reality.py run --work WORK                # rerun the checks on a saved load (run.py does this for you)
python reality.py trace --work WORK --answer ANSWER_KEY --per-rule 10   # reality.json: every flag, traces for 10 per check + every planted one
python build_page.py                             # reality.html, the viewer
python export.py write --work WORK --answer ANSWER_KEY --out OUT [--formats csv,sqlite,jsonl,xlsx,parquet]
python export.py open OUT/gearwell-reality.dsx   # check every part against its checksum
python test_reality.py                           # a hand-made load: each check fires, ids hold, evidence changes, the extract round-trips
```

Standard library only, except xlsx and parquet (openpyxl and pyarrow, skipped with a note when missing).

## The viewer

[reality.html](reality.html) (committed from a 400-robot sample). The overview shows every flag on a timeline, planted
ones starred, with the list and search on the right. Pick a flag and the trace opens:

- the robot's body, the taken-away part dashed and the needed part pulsing;
- 90 days either side on a timeline;
- two lanes, one per piece of evidence, flowing from file and line through the gate, conform and the member
  lookup to the flag; click a step for its rows and its SQL;
- on the right, why the load can't catch it, the check in plain words and SQL, and the fix cards: what each fix
  would change for this flag, and for every flag like it.

Two looks (Ledger and Night shift, `L`), sound off by default (`S`, remembered), reduced motion respected, `Esc` and the
arrow keys move between flags, `\` folds the panel. Download gives the flags as CSV, or one trace as JSON and CSV.

## Export

`export.py write` sends out 17 tables (members, member months, claims, every claim version, lineage to file and
line, diagnoses, procedures, stays, cost, risk, holds, flags, the flag log, and the knowledge rows) through
`modules/data-io`'s writers, each read back and compared: CSV, SQLite, JSON lines, Excel and Parquet. It also writes
the semantic layer's datasets (`gw-reality-flags`, `gw-claims-flagged`) with every field's label, unit, meaning and
source column, and packs all of it into one Studio extract.

## The Studio extract (.dsx)

A `.dsx` file is a zip whose entries are **stored, not compressed**, with fixed timestamps (2026-01-01), so the same
data always gives the same bytes and a browser can read it without a zip library. Studio opens it with
**File > Open your own data…** (Ctrl+O), or drop it anywhere on the page; any zip reader opens it too.

| Entry | What it holds |
|---|---|
| `extract.json` | first entry. `format` "derpybase-studio-extract", `version` "1", `title`, `synthetic`, `about`, `licence`, `datasets`, and `parts`: every other entry with its `bytes`, `sha256` and, for CSV, `rows` |
| `semantic/rows/datasets.csv` | the dataset rows Studio's suite reads: id, title, blurb, grain, licence, credit, source_url, best_for, file, kind, holds |
| `semantic/rows/fields.csv` | one row per field: dataset, field, kind (time, dimension, label, measure), label, unit, about, source_field, synthetic, agg |
| `semantic/data/*.csv` | each dataset's rows |
| `tables/*.csv` (+ `.csv-metadata.json`) | the plain tables, with CSVW column types |
| `lineage/reality.json` | every flag and the step-by-step traces |
| `rows/*.csv` | the rules, body parts and fixes the flags came from |

A reader must refuse the file if any entry is missing, extra, the wrong size or fails its checksum. Studio checks every
part with the browser's SHA-256 before it shows anything, then uses the extract's own kinds, labels, units and sources
instead of guessing them.

Everything in Gearwell is invented; its members are robots. [How we make synthetic data to stress our
process](../../../../../docs/33-how-we-make-synthetic-data.md).
