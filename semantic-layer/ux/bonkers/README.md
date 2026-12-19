# Bonkers: a century of robot care

A Studio flex at a deliberately absurd scale: **100 years** of invented claims (1926–2025, and any span works),
up to **117 million claim lines** for 3 million robots on a 4-core container, read on one page where:

- **charts inside tooltips are filters.** Hover any condition, procedure, pairing, care setting, flow link, year or
  cluster and the tooltip holds a sparkline over the century and bar charts. Click a bar to filter by it; drag across
  the sparkline to pick years (a click picks that decade). Tableau's viz-in-tooltip shows a chart you can't click.
- **the patient flow drives a Gephi-style map.** Click a care setting or a link in the flow (ED → Hospital stay,
  Nursing facility → ED…) and the map of conditions × procedures re-forms for just those robots: pairings weighted by
  how often they occur and by lift, clusters found again by Louvain community detection, named and coloured after
  their biggest condition group, nodes gliding to their new places. Hover a node and every other line fades.
  The map downloads as a `.gexf` for Gephi, positions and clusters included.
- **time has its history in rows.** Diagnosis codes change from words to ICD-9-CM (1979) to ICD-10-CM (October
  2015); sanatoria close, ICUs and hospice arrive; TB and polio fall, HIV, opioids and COVID-19 rise; laparoscopic
  gallbladder surgery replaces open surgery in a few years. All of it is rows (`rows/`), not code.

Everything is **synthetic**: the members are robots (the tell), while conditions, procedures, code systems and the
years things arrived are real in shape only, each with its source note. How and why we make data like this:
[docs/33](../../../docs/33-how-we-make-synthetic-data.md).

## Run it

```
pip install duckdb
python gen.py --scale 1                     # 10,000 robots, ~0.4M lines, a few seconds  (out/bonkers.duckdb)
python export.py --scale 1                  # rolls -> out/data.js, plus CSVs for Tableau / Power BI in out/rolls/
python build.py                             # out/bonkers.html, one self-contained page
python bench.py --scale 1 10 100 --fresh    # time the whole road at each scale -> runs/<box>-s<scale>-y100.json
python bench.py --scale 300 --memory 9GB --keep && python export.py --db out/bench-s300.duckdb --scale 300
python test_bonkers.py                      # 12 checks, including 15 in a real browser when Playwright is installed
```

`--years 60` or `--years 150` changes the span; `--end` moves it.

## How it's made

| Step | File | What it does |
|---|---|---|
| World | `rows/*.csv` | 13 settings, 41 conditions with ICD-9/10 codes, 71 procedures with arrival years, 121 pairings, 62 flow transitions (some per condition group), trend anchors, eras, events, busters |
| Generate | `gen.py` | DuckDB SQL, every value from `hash(key, salt)`: same data on any machine. Robots join as the plan grows; episodes come with age; each walks the flow until home or death; each setting gets 1–6 lines |
| Read | `rolls.py` | Lines carry codes, never conditions. A **dated crosswalk** built from the rows turns codes into conditions; what can't be read honestly is **held** with its buster id |
| Roll | `rolls.py` | `steps` (year, age, condition, from, at, next) and `procs` (+ procedure): each measure summed once per grain, so any filter adds up without double counting |
| Ship | `export.py` | Columns as dictionary codes and narrow integers, gzipped and base64'd into the page (artifacts don't serve binary files) |
| Page | `bonkers.html/.js/.css`, `slots.csv`, `build.py` | Built with `pagekit`; sound through the shared `feel.js` (off until pressed) |

**Busters** (`rows/busters.csv`, more coming blind from the team, P50): words before 1979 with 2% misspelt (held), a
lost quarter in 1987 (shown as missing, not as less care), claims after death (held), resent lines (counted once),
the October 2021 split of back pain M54.5 (old code held after the date), one month sent in cents (read as cents),
the 2015 code switch mid-year, settings and procedures that come and go.

**Correctness.** 0 of every read line decodes to the wrong condition (checked against the generator's answer key,
which the rolls never read). A crosswalk without dates is caught reading invalid M54.5 lines. Every page question in
`rows/questions.csv` is answered twice, live on the lines and from the rolls, and must match exactly.

## Results on the cloud container (4 cores, 15 GB, no GPU)

| scale | robots | claim lines | generate | roll | peak RAM | flow, 1966–2025 (ms live / rolled) | map for ED → hospital | the century's paid from raw lines through the crosswalk |
|---|---|---|---|---|---|---|---|---|
| 1 | 10,000 | 0.39M | 1.7 s | 0.7 s | 391 MB | 12 / 2.3 | 2.4 / 2.1 | 34 / 1.6 |
| 10 | 100,000 | 3.9M | 7.5 s | 2.4 s | 2.0 GB | 83 / 2.7 | 10 / 2.7 | 318 / 1.7 |
| 100 | 1,000,000 | 39M | 69 s | 21 s | 11.3 GB | 832 / 5.2 | 81 / 4.8 | 3,771 / 2.7 |
| 300 | 3,000,000 | 117M | 360 s | 144 s | 9.3 GB (limit 9 GB) | 3,286 / 8.6 | 341 / 7.1 | 12,801 / 3.4 |

All rolled answers matched live. The scale-300 page (2.6M roll rows over 117M lines) is 10 MB, opens in about 1 s in
headless Chrome here, and a pick (a link, a year range, clearing) redraws in 50–105 ms, of which ~85 ms is adding up
the rolls. Headless Chrome on this container draws on the CPU, so real machines with a GPU should draw faster;
DERPY and BEAST runs are the team's (bus C-bonkers, CB3).

**Honest limits.** Distinct robots are exact only per year (the rolls hold counts and money, which add; distinct
counts don't). Paid in the page is whole dollars per roll row. "Live" here is DuckDB on a decoded staging table, the
same box; an enterprise warehouse would be faster live and still slower than reading a roll. No Tableau or Power BI
timing yet.

## Against Tableau and Power BI Desktop (CB4, BEAST, 12-19)

Codex drove both desktop tools by hand on BEAST (branch `box/claude-beast/cb4-desktop-counts`,
`tools/bi-check/cb4-desktop/`). Every total matched. Building the three took 48 actions in Tableau and 50 in Power BI.

| Task | Tableau | Power BI | This page (`rows/cb4_ours.csv`) |
|---|---|---|---|
| Filter from a chart inside a tooltip | blocked: the tip's chart can't be clicked, and it ignores a picked path | blocked: the tip closes as the pointer moves to it | 1 hover + 1 click; drag the sparkline for years |
| Care path filters the pairs | 1 click, on a plain grid; ribbons and communities need an extension | the same | 1 click on a flow ribbon; the map re-clusters |
| Era or year range | 1 click / 1 drag | 1 click / slider | 1 drag (click = decade); eras drawn behind |

One run by hand with no timings. A follow-up found Power BI's tooltip does open by keyboard (with the chart selected: Ctrl+Right past the axis labels, Enter, an arrow to a bar, Ctrl+H), an easy sequence to miss; Ctrl+Space adds bars one at a time (the three-year total was right). Our side is checked by `test_page.js` in a browser, not by the same person on the
same box,. The timeline takes the keyboard too: arrows move a year, Shift+arrows stretch a range, Enter picks.

## Forks weighed

`rows/forks.csv`: shipping every roll row (chosen) vs coarser rolls or DuckDB-WASM over raw lines (saved);
whole-dollar paid (chosen) vs floats; money only on the procedure roll; ASOF picks (2 GB peak) vs range joins
(6 GB); free layout fitted to the view vs clamping; refusing Home as a filter with a note.

## Gamer check (U4) and usability (U5, P51)

Checked against Factorio's production-statistics tooltips, Civilization VI's nested hover tooltips, Path of Exile's
held item tooltip, and Slay the Spire's map. Every action answers: a dot flies from what you clicked to the filter bar,
chips pop in, nodes glide, the picked link glows and the others dim, return loops stream, refusals get a note and a
knock. Sound is off until pressed and shares Studio's one remembered switch. Undo with `z`, `Esc` closes, every
setting, link and node is reachable by keyboard (focus shows the same tooltip; Enter picks), and the timeline picks
years by keyboard (arrows, Shift+arrows for a range, Page Up/Down for decades, Enter). Reduced motion turns
every animation off. Two heavily varied looks: **Night lab** (dark, glowing, tooltips float by the pointer, curved
links) and **Field notebook** (paper, serif, tooltips dock on the right with a leader line, squared links).
