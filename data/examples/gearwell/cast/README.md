# The report breakers

Seven synthetic patients from [Gearwell](../README.md) who, between them, carry every kind of data problem the plan's
files plant, each at least twice by family, and a page that follows each of them from the files they arrive in to
the tall rows a semantic layer reads. Every patient keeps one colour and one shape everywhere on the page.

The names are robots' names because the data is synthetic ([how we make it](../../../../docs/33-how-we-make-synthetic-data.md));
the conditions and codes are real.

## How it is made

| Step | Reads | Writes | Rows that drive it |
|---|---|---|---|
| `cast.py` pick | a full build's answer key and staging id maps | `picked/cast.csv`, `picked/grid.csv`, `picked/person_busters.csv` | [`evidence.csv`](rows/evidence.csv) (one SQL per buster, with its scope: person, weather, provider or untraced), [`pick.csv`](rows/pick.csv), [`looks.csv`](rows/looks.csv) |
| `earn.py` flag | the pipeline's `work.db` | `earned.csv` | [`signals.csv`](rows/signals.csv) (13 checks over what the pipeline held, noted, folded and rewrote), [`flag.csv`](rows/flag.csv) (how many signals earn the flag) |
| `export.py` | answer key, `work.db`, metadata shelf | `out/cast.json`, `out/flag.csv` (the flag as a column any chart can join) | [`feed_keys.csv`](rows/feed_keys.csv), [`stages.csv`](rows/stages.csv), [`conformed.csv`](rows/conformed.csv), [`labels.csv`](rows/labels.csv), [`xwalks.csv`](rows/xwalks.csv), [`values.csv`](rows/values.csv), [`acute.csv`](rows/acute.csv), [`flow.csv`](rows/flow.csv) |
| `build_page.py` | `out/cast.json` | `cast.html` (from `page.html` through pagekit) | none: the page only draws what the export says |

The pick takes story members first ([`spec/stories.csv`](../spec/stories.csv)), then adds whoever covers the most
busters not yet carried, weighting rare ones, until every person-scope buster is carried once and every family
twice. Reality busters (B50 to B54) count for their family only. File-level busters (a month sent twice, a missing
month, cents) hit everyone and are shown as weather, not tied to one patient.

The flag is earned, not planted: a patient is a report breaker when the pipeline's own checks raise at least
`min_signals` different signals for them. The page says which cast members the checks catch and which they miss.

## The page

- **The cast**: one card per patient with their busters by family, their signals and the flag.
- **Lineage**: each source (CCLF1 to CCLF9, the 834 roster, 820 capitation, Medicaid claims, the CMS risk report,
  ADT, MDS, FHIR and the rest) through the file, the gate (held or noted), the conformed table and the tall rows.
  Drawn two ways: ribbons across, or a ladder of beads read top to bottom. Click a source for its staged rows with
  file and line.
- **Care path**: every member's ER visits and stays by month in grey, the flagged members' share beneath, and the cast
  in their own colour and shape. Drawn as lanes (the whole cast) or steps (one patient, joined in order).
- **When we knew it**: each row's period against the monthly drop that brought it, with story facts as bands of
  history rewritten at once (the SSA retro rewrites 27 months in one roster).
- **Tall rows, readable**: the attribute key written out ("Diagnosis Code 3"), the value as sent and as cleaned, its
  crosswalk description, acute or chronic (CMS chronic conditions and CMS-HCC V28), and the file and line.

Address options: `?p=GW900001` (a member or slot), `&look=ladder`, `&flow=steps`.

## Run it

```
python ../build.py --meta /tmp/meta --out /tmp/gw --full
python ../pipeline/run.py --staging /tmp/gw/staging --answer /tmp/gw/answer_key --meta /tmp/meta --work /tmp/pw --no-admit
python cast.py --gw /tmp/gw --out picked   # about 3 minutes
python earn.py --work /tmp/pw
python export.py --gw /tmp/gw --work /tmp/pw --meta /tmp/meta
python build_page.py
python test_cast.py
```
