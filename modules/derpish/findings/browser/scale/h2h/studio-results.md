# Studio, Tableau and Power BI on BEAST: the zoom by clicking

2026-12-19, 1 million patients, for [plan.md](plan.md). All three were timed from outside by `watch_screen.py`, with the
0.35% rule in [desktop-results.md](desktop-results.md).

**With motion reduced, Studio was a little quicker than Tableau on three of the six steps and slower on the other three.
After the first time,
both were quicker than Power BI on every step; Power BI's first patient view beat Tableau's. With its zoom animation on, Studio is the slowest of the three, by design.**

## Click to picture, in milliseconds

Each cell is the first, cold time, then the median of the later runs.

| step | Studio, less motion | Studio, with animation | Tableau | Power BI |
|---|---|---|---|---|
| Z1 open a county | 190, 149 | 643, 652 | 290, 173 | 503, 386 |
| Z2 open its cohort | 259, 252 | 689, 688 | 439, 321 | 568, 554 |
| Z3 open one patient | 79, 66 | 654, 648 | 404, 210 | 333, 312 |
| back to the cohort | 257, 250 | 695, 696 | 190, 183 | 403, 388 |
| back to the county | 156, 152 | 645, 655 | 73, 77 | 271, 237 |
| back to every patient | 89, 84 | 661, 664 | 157, 68 | 403, 388 |
| month slider, press to picture (median) | 158 | | 280 | 671 |

Studio is take A. Take B, every low and high, and Studio's own timer are in [runs/zoom-summary.csv](runs/zoom-summary.csv).

- **Studio's own timer agrees.** On the same clicks it reads about 20 to 50 ms lower with less motion, and about 50 ms higher
  with animation in take A.
- **The animation costs about half a second a step.** That is the plan's deliberate 0.6 s zoom.
- **Going back, Tableau seems to redraw a saved picture.** Studio asks its database again, which is why it is slower there.
- **Power BI takes three clicks** (right click, Drill through, the page). Only the last is timed. Back is a page tab.

## What isn't equal

- **The month slider in Studio is new, and easier.** The page had none, so I added one. It redraws the grid already in the
  page, with no query, and follows the drag, so it finishes before you let go. The others wait for release, so compare
  press to picture. My drags were held for about 200 ms in Studio and 125 to 150 ms in the others.
- **Clicks.** Studio's came from a browser driver, the others' from the Windows mouse. Any delay between the Windows mouse
  and Chrome is missing from Studio's times.
- **Counties.** Studio opened C17 every time. The others opened a new county each round, so they couldn't reuse an answer.
  Studio's server keeps no answers, though its data was already in memory.
- **What is drawn.** Tableau and Studio draw every patient in Z1; Power BI samples 3,500 points. Power BI's grids show a
  screenful and scroll. My Z1 group list has patient counts in Tableau but not in Power BI.
- **Windows' file cache was not cleared**, so "first" means first after starting the program or server.

## Two faults in Studio's page, found by clicking

`zoom_bench.js` calls the page's functions, so it could not see these. Both are fixed here.

1. **Breadcrumbs could not be clicked in windows 1,701 to 2,360 pixels wide.** A rule in `feel.css` wraps the header there,
   which put them behind the chart. Other pages with a nav in a fixed-height header may have the same fault.
2. **The cohort view ran off the bottom.** It gave each patient at least one pixel, so only about 1,160 of 1,887 fitted on
   this screen. All now fit, but rows are thinner than a pixel, so a click can open a neighbouring patient.

## Were the answers right?

- **Studio:** all 20 `zoom_bench.js` runs matched `truth.json` at Z1, Z2 and Z3.
- **Tableau:** C17 showed 1,887 patients, 47,863 cells and 89,312,927.49, matching the key.
- **Power BI:** each page showed the right filter, and one patient's claims and checks agreed. Not compared with the key.

## Setup

- Chrome 159 on the RTX 5060 (checked in the page), 1,669 by 1,143 pixel chart area. Tableau's was 1,687 by 1,134.
- 5 runs each way: takes A and B, with and without motion, for each of `zoom_bench.js` and `studio_watch.js`.
- Studio's tables took 64 s to build on top of `snap`: 10.5 s for the fold and 53.9 s for the rolls.
- `desktop_zoom.csv` holds the click-through views as rows; `desktop_build.py` turns them into Tableau filter actions and
  Power BI drill-through pages. Power BI also gets a patient table that links the others.
- Power BI's first data load failed again with the "cyclic reference" error, and worked on the second try.
- `watch_screen.py` now uses a mouse hook. Its older polling missed 11 of 25 clicks when Tableau clicks opened a new sheet.
  The earlier results had every click, so they stand.

## Not done

250,000 and 5 million patients for the zoom, and a second agent's check for a better build.