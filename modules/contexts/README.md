# Context packages (`modules/contexts`)

**Status: proposed, first pass (fork `fork:savant-context`).** One package per context: a field (food safety, a health plan's files), a role (a PM, a developer, a tester) or a setting (a tabletop campaign). Our human (2026-12-29): each context should carry its own way of being recognised, sample data to try it on, and Derpish only where it's relevant, with many versions able to share one set of Derpish terms, so the core never grows with every field we add.

## What a package holds

The parts are rows in [`rows/parts.csv`](rows/parts.csv):

| Part | File | What |
|---|---|---|
| Package | `package.csv` | id, title, `variant_of`, `derpish` (the Derpish Dialect pack it binds, or blank), roles |
| Detector | `detect.csv` | `cue` rows (words or phrases that call this context), `not` rows (a near-miss cue and the package to try `instead`), the roles each serves |
| Samples | `samples.csv` | pointers to data for this context: source, kind (real, synthetic, invented), what it shows, state. A package with none has a `gap` row, so the hole is visible |

A router ([`modules/savant/context`](../savant/context/README.md), `context.py detect`) reads only the detectors: about 14 KB for all 29 packages, 2.3% of the bytes in the packs they bind. The full pack loads only when its detector fires. A test checks that no field phrase lives in the router itself.

## What's here

- **25 packages bound one to one to the Derpish Dialect packs.** Their cues were written by one Claude session after it had seen the 30 trial asks, so their score on that set (25 of 30, against 21 for the card score and 7 for word lookup) is contaminated and not evidence. They are scored next on an ask set another model family writes blind.
- **Two variants over the same Derpish terms:** `food-safety-inspector` (inspections, temperature logs) and `healthcare-developer` (file layouts, feeds, staging). Same pack, different cues, roles and samples.
- **Two packages with no Derpish at all:** `pm-status` (what moved, what's blocked, what needs a decision) and `tester-breaks` (known-bad inputs, mutations).
- **Samples:** 14 packages point at real, synthetic or invented data already in the repo (Gearwell, hotel bookings, Groovy's notes, the packs' own case files); 15 show a `gap`.

## Seen so far

- A generic cue in a variant misfires: "column" in `healthcare-developer` pulled the health plan into "add up the numbers in this column". Role-specific cues should be phrases, or count only when the asker's role matches.
- `not` cues fix near-misses between neighbours (healthcare vs population health), but only where someone wrote them. Savant's clash check (`clash.py`) is one source of them.
