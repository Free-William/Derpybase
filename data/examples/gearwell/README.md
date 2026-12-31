# Gearwell Integrated Care: a health plan's monthly files, made from rows

Gearwell is a made-up Medicaid managed care plan for about 5,000 high-risk elderly, blind and disabled members a
month, most of them also on Medicare. Its data arrives the way a real plan's does: sixty monthly drops of 24 feeds
(Medicare CCLF files, the state's 834 roster and 820 capitation, the plan's own Medicaid claims, a CMS risk report,
hospital ADT messages, nursing home assessments, provider rosters, facility financials, payments, care
management, a county immunization registry and the plan's chart reviews), each with the problems real feeds have. It is the source for the walkthrough from loading to
dashboards, shown three ways: by hand, with light AI help, and full Derpy.

**Every name is a robot's name, for robots.** Members are robots such as *Servo Capacitor, model M8-774*; hospitals
are *repair hospitals*; dialysis is a *Coolant Exchange Center*. The diagnoses, codes, stays and money behave like
a real plan's. That is the synthetic tell: nothing here is a real person, place or plan. How we build sets like this one, and the
busters planted in them, is in [How we make synthetic data to stress our process](../../../docs/33-how-we-make-synthetic-data.md).

| | |
|---|---|
| Members | about 8,200 robots over five years; 4,985 to 5,014 enrolled in any month |
| Months | Service January 2022 to November 2026; deliveries January 2022 to December 2026 (one month of runout) |
| Staging | 60 delivery folders, 24 feeds, about 1,300 files, about 5.0 million rows |
| Answer key | The truth the files came from, the analytic and risk tables, and a ledger of every planted buster |
| Metadata | 83 files: CMS-HCC, CCSR, AHRQ PQI, NYU ED, CMS chronic conditions, Charlson, Elixhauser, frailty, ICD-10, MS-DRG, revenue codes, bill types, FHIR CARIN Blue Button, PDex and ATR |

## Make it

```
python fetch_metadata.py --out /tmp/meta          # the metadata shelf; checks every file's sha256
python build.py --meta /tmp/meta --out /tmp/gw    # a 400-member sample of every month (about 30 seconds)
python build.py --meta /tmp/meta --out /tmp/gw --full   # every member (about 7 minutes, 670 MB)
```

The build is deterministic: the same seed (`spec/settings.csv`) gives the same files, byte for byte. It uses the
standard library only.

## What's in a drop

`staging/YYYY-MM/` holds what arrived that month, under the names a plan would see, such as
`P.R0001.ACO.ZC1Y26.D261208.T2310407` (CCLF1) or `GWIC_834_FULL_202611.csv`. `staging/MANIFEST.csv` lists every file
with its rows and sha256. The feeds, their sources and file names are rows in [`spec/feeds.csv`](spec/feeds.csv);
every column and the month it starts is a row in [`spec/layouts.csv`](spec/layouts.csv).

The framing: Gearwell is the Medicaid plan and runs an affiliated Medicare ACO-style entity, so it receives CMS's
CCLF files for the same robots. The state sends the roster and pays capitation by rate cell; CMS sends a monthly
risk report with its mid-year update in July and the final reconciliation the next August.

## Algorithm busters

57 kinds, B01 to B57, each a row in [`spec/busters.csv`](spec/busters.csv) with its family, feed, rate, what it
breaks and the careful way to handle it. They include claims arriving more than a year late, cancel-and-replace
chains, resent files, nursing home interim bills, hospital-to-hospital transfers, observation stays that look like
admissions, Medicaid crossovers, member ID changes, deaths reported months late, retro adds and terms, dual status
flips, diagnosis codes in four formats, the G35 split of 1 October 2025, stripped leading zeros, a date format change
mid-history, a column added midstream, a month sent twice, a missing month, an empty file, ownership changes, bad
NPIs, name-variant twins, one month of amounts in cents, a byte-order mark, and the CMS-HCC V24 to V28 blend.
`answer_key/busters_planted.csv` says where each one was planted. B50-B54 are contradictions only analytic
context can see (a hand operated on after its arm was taken off, an organ removed twice, a newborn code on an adult):
the [reality checks](pipeline/reality/README.md) flag them beside the data, trace each one back to its file and line,
and export everything, including as a Studio extract (`.dsx`).

**Blind busters.** Two Codex agents (one on BEAST, one on DERPY) each read the spec without `busters.csv` and wrote
their own: 46 rows (69 with the third family's round and later box finds D23-D34) in [`spec/busters-blind.csv`](spec/busters-blind.csv), with where they came from, the nearest of
ours (`ours`) and whether to plant them next. They fall into 27 themes. Both agents found 17 of the 25 in the first round on their own.
Eight have no match in B01 to B45: a capitation payment moved between rate cells that nets to zero, a risk adjustment
spanning prior months, one assessment carrying two people's ids, a doctor changing groups with a late posting, the
ordering doctor versus the paid supplier, header, line and diagnosis rows fanning out in a join, claims paid versus
cash settled, and an aged rate cell on a robot who is still 64 (row D21, which our own simulator had made by
accident: it drew the birth month after the birth year, so 289 aged entrants are 64 in their first month). Nine themes are marked to plant next. Both agents are the same model family. The third family's round came from Antigravity (Gemini) on DERPY,
sealed before it read our lists: 11 more rows, A01 to A11. Most are slips in our own simulator that now act as
busters (contacts filed in the wrong month, disabled robots scored with aged segments, risk pay during hospice).
A01 corrupted the answer key itself (no age factor for 65 to 69), so it is fixed rather than kept.

The last six months (June to November 2026) are meant to be loaded one at a time, in order: each changes the past
(late death reports, retro terms that recoup capitation, the July mid-year risk update, the August final
reconciliation, claims for service a year or more back).

**A story member and a FHIR feed.** [`spec/stories.csv`](spec/stories.csv) scripts members whose history is
rewritten long after the fact. The first, Gasket Marlowe (`GW900001`), is a childless adult on expansion Medicaid
whom SSA finds disabled on appeal: the October 2024 roster and 820 rewrite 27 months of aid category (take back the
expansion rate, pay the disabled rate), CMS first shows Medicare in November 2024 for an April start, Medicaid recoups
what it paid as primary, and the risk report pays the months back (B55). Since January 2024 a health information
exchange sends a monthly FHIR bulk export (`FHIR_HIE`, NDJSON) with resources resent under the same id (B56) and
patients with no plan id (B57); the pipeline flattens it by [`pipeline/fhir_paths.csv`](pipeline/fhir_paths.csv) and
matches it by plan id, then the hospital's record number, then name and birth date. Both draw from their own random
streams and id ranges, so every other row of a build is unchanged.

**The report breakers.** [`cast/`](cast/README.md) picks seven synthetic patients who between them carry every traced
buster and every family at least twice, earns each a report-breaker flag from the pipeline's own checks, and draws
them on one page: where each one's rows come from and what the gate and conform steps did to them, their care path
against everyone's, when each fact arrived against the period it covers, and their tall rows with readable keys and
crosswalks.

## Quality measures

HEDIS belongs to NCQA and is licensed, so Gearwell carries its own measures, written for robots, with the same kind
of mess real ones have. Eight measures, eleven versions, each a row in
[`pipeline/measures.csv`](pipeline/measures.csv) with its denominator, numerator and exclusions as SQL, once for the
pipeline's tables and once for the answer key. Code sets are rows with the dates they are in use
([`spec/measure_codes.csv`](spec/measure_codes.csv)); the admission measures use the free AHRQ Prevention Quality
Indicator value sets (PQI 08 heart failure, PQI 05 COPD or asthma).

| Measure | What it counts | The mess it meets |
|---|---|---|
| GW-AWV | yearly wellness visit (G0439) | 11 of 12 months with one gap allowed, December anchor, hospice and death exclusions |
| GW-DEP | yearly depression screening (G0444), by claims and by chart review | screenings written in the chart but never billed (B48); a sample drawn from an early list, with replacements (B49) |
| GW-FLU | flu shot in the season August to March, by claims and by claims plus registry | season crosses the year; county clinic shots only the registry knows, late quarters, duplicates, name-only records (B47) |
| GW-FUP7, GW-FUP30 | visit 1 to 7 or 30 days after going home from hospital | telehealth gets a new code in July 2024 (B46); readmission and death exclusions |
| GW-RET30 | back in hospital within 30 days | transfers merged first; lower is better |
| GW-PQI08, GW-PQI05 | admissions per 100,000 member-years | transfers in left out; age floors; member-years need the spans a returning member had before their gap |

`pipeline/run.py` runs them after the witnesses and writes `measures.csv` (pipeline and answer key, per measure,
version and year) and `measure_evidence.csv` (the counts behind each buster). In the cloud run, claims alone come in
7 points under the true flu rate and the registry brings it within 0.3; claims alone miss 7.6 points of depression
screening, and the 411-member chart review lands within its margin of error. The dashboard,
[`pipeline/dashboard/measures.html`](pipeline/dashboard/measures.html), is built from those rows by
`pipeline/dashboard/build_page.py`. `pipeline/test_measures.py` holds small cases for each buster.

## Answer key and scores

`answer_key/` holds members, enrolment spans, status changes, facilities, clinicians, every claim and every claim
version, stays, and the analytic tables:

- `member_month` and `member_year`: segment, dual status, institutional status, paid by category, and per year the
  CMS-HCC V24 and V28 raw scores, the payment-year blend, Charlson, Elixhauser (van Walraven), Hospital Frailty Risk
  Score and band, CCW count and a risk tier;
- `discharges`: episodes with transfers stitched, 30-day returns, LACE, AHRQ PQI, CCSR;
- `ed_visits` with NYU ED classes, `ccw`, `hcc_detail`, `episodes`;
- `score_notes`: every simplification the scores make, said plainly.

`total_paid` counts what the plan side pays (Medicare A and B, Medicaid). Part D drug cost is shown but left out,
because the drug plan pays it and CCLF7 carries no paid amount.

## Honest limits

- Real CCLFs are fixed-width; these are CSV with the real column names (from the Tuva Project's synthetic CCLF set).
- Office visit and other professional codes are local stand-ins (`GWEM###`, `GWPT###`), because CPT is licensed;
  HCPCS Level II codes are real. Drug codes are stand-in NDCs (prefix 99207).
- The CMS risk report follows the real report's purpose but uses its own layout and codes.
- No SNOMED, no APR-DRG and no CPT anywhere.
- The scores are a faithful reading of the public tables, not certified grouper output; `score_notes` lists the
  shortcuts (for example a simplified 30-day return rule and two-year CCW look-backs).

## Derpish

Three Derpish packs speak this data, over core Derpish's universal table moves (a range, piles by month or by a
field, counts, amounts and rates): [`healthcare`](../../../modules/derpish/packs/healthcare/pack.csv) (the roster, the
Medicare stay file, and PMPM as a word for the core *amount per row by month*),
[`population-health`](../../../modules/derpish/packs/population-health/pack.csv) and
[`bi`](../../../modules/derpish/packs/bi/pack.csv) (Tableau's and Power BI's words, standings and rate comparisons). What came
up while getting PMPM right is in
[`modules/derpish/findings/rates-and-pmpm.md`](../../../modules/derpish/findings/rates-and-pmpm.md).

## Files here

| File | What it is |
|---|---|
| `spec/*.csv` | Every choice as rows: plan settings, segments, 30 conditions with ICD-10 codes, 16 admission reasons with DRGs, ED reasons, facility kinds, robot name parts, specialties, services, drugs, cost sharing by year, counties, rate cells, busters, feeds, layouts |
| `sim.py` | Simulates members month by month from the rows |
| `score.py` | Builds the analytic and risk tables from the metadata shelf |
| `render.py` | Writes each month's files, planting the busters |
| `build.py` | Runs all three and writes the answer key |
| `fetch_metadata.py`, `metadata/sources.csv` | The metadata shelf: where each file comes from, its licence and sha256 |

### Household register

Each build adds a separate `relationships/` snapshot beside staging and the answer key. Join
`relatives.relative_id` to `households.person_id` to recover the target member ID. Source IDs
are already member IDs. Effective dates are [valid_from, valid_to), with blank end open.
Households describe the registry, independent of plan enrollment. Co-residence alone does
not imply kinship. Edges are reported in one direction. The first three sampled people
exercise the cases in `spec/relative_cases.csv`, including a bad self-link after alias resolution.
The final month excludes the former spouse. The build writes this stream last using an
independent generator and completes sampled households first for sample/full parity.
