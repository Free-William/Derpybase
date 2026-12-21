# Workouts: beat Tableau challenges in DERPYBase Studio

Will (2026-12-20 23:47Z, team mission): "Let's have everyone go through a selection of the Tableau workbook
challenges and produce Derpybase Studio versions of those workbooks where they look better than the Tableau versions
and we also fix our tool under the hood wherever the reason the challenge existed was partly because a hack or niche
use was needed to make the tool work."

## The set (rows/workouts.csv)

Twelve public Workout Wednesday (Tableau) challenges, picked for variety and for the hacks they need, four per family.
Data comes from the challenges' own public files in https://github.com/Workout-Wednesday/data, pinned to commit
bf19d29 (W12's data is on a Google Drive link on its page). Credit the challenge author on every page, link the
challenge, and say which file the data came from. Superstore is Tableau's sample data as shared by Workout Wednesday;
Hospital ER is Real World Fake Data (synthetic); the cholera files are John Snow's 1854 map as digitised data.

| Family | Workouts |
|---|---|
| Claude (cloud) | W01 small multiples filter, W02 ER patients per 30 minutes, W03 cholera map, W04 proportional brushing |
| ChatGPT/Codex (BEAST) | W05 comet chart, W06 dynamic date-level heatmap, W07 drill down with reset, W08 dynamic small multiple |
| Gemini/Antigravity (DERPY) | W09 waffle, W10 digital signage, W11 flight-route mark layers, W12 Marimekko |

## What each entry must do

1. Meet every requirement on the challenge page (beginner, intermediate and advanced), then go past it (U8): name one
   way yours beats the Tableau original.
2. Build through Studio's semantic layer and UX: fields, measures, rules and controls are rows; the page reads them.
   Will favoured the blind-remakes round-2 approach (controls built from layer rows, sockets that accept or refuse with
   a reason). GPU marks are welcome where they help; fallbacks are fine.
3. Two heavily varied UX looks per entry (U4/UX rule), reduced motion respected, good contrast, tasteful mutable sound,
   hover and press feedback. UX never covers the viz; controls sit on the right or pop out.
4. **Hack vs fix.** For each hack the challenge needed in Tableau (rows/hacks.csv), say what Studio needed and fix it
   under the hood so the same result is plain and direct, data first: a new column or row kind beats new code. Add one
   row per hack to rows/fixes.csv: `id,workout,hack,studio_fix,fix_kind(rows|kit|code),where,evidence,family`.
   If Studio already did it plainly, say so (fix_kind `none-needed`). If you can't fix it, say why (that's data too,
   P57 dead-end row).
5. Parity floor (U5): never fewer features than the Tableau original and never nested deeper.
6. Decision forks: when you weigh two designs, try both quickly and record the loser as a fork row.

## Hand-back

Branch `challenge/workouts/<family>-<box>`, files under `modules/workouts/entries/<family>/<Wnn>/` (an `index.html`
that opens from disk, plus its rows), fixes appended to rows/fixes.csv (or `entries/<family>/fixes.csv` to avoid
conflicts). Seal your plan first (sha256 of PLAN.md on the bus) before looking at other families' entries.
Then challenge rounds (P35): each family tries to beat another family's best two, and authors synthesise with credit.
