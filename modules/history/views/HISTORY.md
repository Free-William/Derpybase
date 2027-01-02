# History (generated from modules/history/rows; change the rows, not this file)

339 register records shown (339 proposed), 13 held by the public-safety screen. 2925 origin rows derived from asks, pull requests, the process log, decision forks and terrain.

Asks and pull requests as of 2027-01-01. Pull request numbering restarted on 28 December 2026: old-N names a pull request from before then, N one from after.

## Our process is our hardening

Very fast iterative prototyping, while hammering the foundation from practical angles that normal development processes miss. Everything is data, so nearly any change can be rolled back, and review effort goes to the running product and to checks that execute.

### One miss, worked through

1. **2026-12-05 18:44 UTC, the miss.** A hands-on look at Studio's Build tab found basic usability misses the checks had passed: at 1280x800 only 10% of the view was on screen at rest, no right-click menus at all, and two forced scrolls to drag the last field. Feel checks, BI reviews and 1,502 automated checks had all missed it. (PR 96)
2. **2026-12-05 18:54 UTC, minutes.** Eleven minutes later, an app-wide analysis: seven root causes (the layout requirement never became a check, reviews judged screenshots instead of use, nobody owned the whole screen, everything was tested at toy scale) and a real-browser probe at three window sizes, proven first on a known-good workspace with 320 fields. (PR 96)
3. **2026-12-05 19:10 UTC, minutes.** Twenty-six minutes after the miss, the fix was a gate: 42 authoring features measured against Tableau and Power BI, and a CI ratchet on every interface change so the known gaps can only shrink. (PR 96)
4. **2026-12-06 14:24 UTC, hours.** The Build tab was rebuilt in the familiar Tableau and Power BI shape and passed the floor 43 of 43. (PR 108)
5. **2026-12-07 07:07 UTC, days.** Every new interface after that was held to the same floor: the workspace that adapts to the task, then five families of work styles with ring menus and movable panels. (PR 143, 175)
6. **2026-12-12 09:14 UTC, a week on.** A fresh-eyes review of the work styles found that Deep focus hid the data panel at rest and that the probe could not open its menus at 1280x800. The fix condenses instead of hiding, and the probe now runs in every style. (PR 219)
7. **2026-12-12 23:09 UTC, challenge rounds.** Challenge rounds became standing process: other agents reopen finished work to poke holes in it, and the author closes with a synthesis. One of the first found that padded dates slipped past the store's validity checks on master (12 of 18 boundary cases held; 18 of 18 with the challenge). (PR 250, 252, 257)

### Friction behind the scenes

- **331** fork options weighed: 134 chosen, 131 saved, 13 dropped, 53 kept as data
- **1266** written reviews on pull requests: on 520 pull requests; 253 of those changed after a review
- **29** challenge pull requests: finished work reopened to poke holes in it (started 12 December)
- **231** pull requests closed without merging: superseded, folded into another, or set aside

### Nope, with receipts

- **PR 22, 32, 2026-12-03.** The project's own pitch: Every fact keeps its origin and approval beside the data, so the next report or assistant can reuse the approved decisions. An outside source review: On master the kernel kept its store in memory, so every approval vanished when the program exited. The crash test was simulated, not a real kill. Receipts: The kernel's own Known limits row ("in memory only; persistence across a crash or restart untested"), and a review asking that simulated and real crash evidence stay separate. Outcome: A new capability, not a patch: the store became a file that survives restarts (v0.3.2), then real kills and concurrent writers (v0.3.3, durability run: 300 real kills, 0 invariant failures). Studio's store and the portable installer both write through that file store today. Time to fix: File store opened 2 Dec 17:27 UTC; real-kill version merged 22 h 42 min later.
- **PR 82, 2026-12-05.** The builder: Studio's Power BI export "draws as itself", keeping filters, tooltips and refresh. A fresh-context reviewer from another model family: False for line, area, heat and point charts: the export dropped colour and the second measure. The files carry a row snapshot, so nothing refreshes. The test compared two CSVs, not the charts. Receipts: Ten findings, three high, each tied to the file and function that showed it. Outcome: Fixed at the cause in one commit. The test now opens the Power BI project and checks visual type and roles; the receipts say "snapshot; point it at your warehouse to refresh". Time to fix: Fixed before merge, 11 minutes after the pull request opened.
- **PR 128, 2026-12-07.** The kernel's own tests: Every recorded time is checked before it is stored, and the number checks hold. Two independent outside reviewers: The time check only matched the pattern, so 2026-99-99T99:99Z was stored, and every later real write was then refused as backdated. "---42" passed as a number, and so did superscript digits. A parity test had pinned the bug as expected behaviour. Receipts: The impossible time and the malformed numbers, each reproduced against master. Outcome: Kernel v0.3.4: the day and minute must exist, numbers are ASCII digits with one optional minus, 4 new mutations all killed (47 in total), and a fresh evidence run before merge. Time to fix: Fix opened 1 h 36 min after the reviewed master commit; merged the same day after a 2-hour fresh evidence run.
- **PR 184, 2026-12-08.** The builder: All 51 unit tests pass and the mutation harness catches 35 of 35 mutants. A reviewer from another model family: Request changes: the gate accepts impossible UTC dates that then crash check, report and build; later exploration can clear historical checks; a late edit can create or erase an earlier disagreement. Receipts: Each finding with file and line, reproduced in a sandbox. Outcome: Three rounds of request-changes, each answered with a fix, then a confirm pass the same evening. Merged at 21:28 UTC, 4 h 18 min after the first review. Time to fix: 4 h 18 min from the first review to merge, across three rounds.

### Every change can be rolled back

| Safety net | What it undoes | Count |
|---|---|---|
| Every change is a pull request | Any merged change sits on master as one merge that a single revert takes back | 924 merged pull requests; 0 revert pull requests |
| Unmerged work never touches master | An idea that did not pan out never reached master; its pull request and commits stay on GitHub to pick up again | 689 pull requests closed or still open without merging |
| Options not taken are saved as rows | A path not chosen can be picked up later from where it stopped | 131 fork options saved rather than discarded |
| Logs are append-only and CI refuses edits | A wrong row is corrected by a new row; the old value stays readable | 6838 rows in append-only logs guarded by CI |
| Store rows supersede instead of overwrite | A new value replaces the current row and the old one stays as history (kernel rule C6) |  kernel tests 5 and 7 witness it |
| The store survives a killed writer | A crash mid-write leaves nothing half-written |  300 real kills with 0 invariant failures in the durability run |
| Gates run before anything merges | A change that breaks a check does not land | 5875 CI checks re-run on the final commits |

## What slowed things down

28 of 145 merged asks had a pull request wait more than a day between opening and merge (median longest wait 7.8 h). 80 of 380 pull requests were closed or are still open without merging. 83 of 264 decision-fork options were saved rather than taken.

## Idea to action (speed beside rigor)

208 asks; 190 reached a pull request, median **0.3 h** from ask to first PR; 145 merged, median **6.1 h** to first merge. Beside that: GitHub CI re-ran 1655 checks on the final commits of 81 asks' pull requests (3 red), and 160 of 208 asks cite rigor evidence in their PRs (median 50.0 tests or checks where cited; 29 name deliberate breaks caught). 75 decision forks are tied to these PRs.

| Ask | Asked (UTC) | h to first PR | h to merge | Longest wait h | PRs (merged) | Forks | Rigor |
|---|---|---|---|---|---|---|---|
| Explore what's interesting in derpybase | 2026-11-30 01:31 |  |  |  | 0 (0) | 0 | none cited |
| Design DERPYbase semantic layer architecture | 2026-11-30 16:48 | 0.55 | 59.92 | 59.37 | 1 (1) | 0 | 77 tests/checks cited |
| Design semantic layer developer UX | 2026-11-30 16:48 |  |  |  | 0 (0) | 0 | none cited |
| Build Studio round-trip to Power BI and Tableau | 2026-11-30 19:13 | 0.54 |  |  | 1 (0) | 0 | 24 tests/checks cited |
| Run the project itself on DERPYbase | 2026-11-30 20:12 | 0.39 | 67.96 | 67.57 | 1 (1) | 0 | 80 tests/checks cited |
| Publish flagship test as AI agent benchmark | 2026-11-30 20:12 | 0.15 | 56.52 | 56.37 | 1 (1) | 0 | 53 tests/checks cited |
| Build D&D campaign semantic layer example | 2026-11-30 20:12 | 0.44 |  |  | 1 (0) | 0 | 20 tests/checks cited |
| Bring Studio visuals to the whole pipeline | 2026-11-30 21:04 | 0.36 |  |  | 1 (0) | 0 | none cited |
| Draft semantic layer spec section | 2026-11-30 22:23 | 0.1 |  |  | 1 (0) | 0 | none cited |
| Restructure the README around four pieces | 2026-12-01 19:33 | 0.17 | 0.29 | 0.67 | 4 (4) | 0 | none cited |
| Animate the whole DERPYbase architecture | 2026-12-02 04:21 | 0.48 |  |  | 1 (0) | 0 | 6 tests/checks cited |
| Make the whole UX data-driven | 2026-12-02 05:18 | 0.49 |  |  | 1 (0) | 0 | 13 tests/checks cited |
| Plan dataviz to surpass Tableau and Power BI | 2026-12-02 05:18 | 0.17 |  |  | 1 (0) | 0 | none cited |
| Build a triage journey dot-flow viz | 2026-12-02 05:20 | 0.59 |  |  | 1 (0) | 0 | 17 tests/checks cited |
| Rename to DERPYBase everywhere | 2026-12-02 05:36 | 0.05 | 10.33 | 10.28 | 1 (1) | 0 | 80 tests/checks cited |
| Resolve the caveats across all docs | 2026-12-02 17:01 | 0.44 | 11.71 | 11.26 | 2 (1) | 0 | 100 tests/checks cited |
| Build modules to take on BI tools | 2026-12-02 17:33 | 0.49 |  |  | 4 (0) | 0 | 64 tests/checks cited |
| Prototype apps built from rows | 2026-12-03 02:49 | 0.53 | 1.9 | 11.2 | 2 (2) | 0 | 92 tests/checks cited |
| Build import and export modules | 2026-12-03 03:32 | 0.64 | 12.62 | 10.57 | 2 (1) | 0 | 65 tests/checks cited |
| Close the remaining gaps on master | 2026-12-03 04:14 | 0.48 | 0.49 | 11.3 | 4 (3) | 0 | 136 tests/checks cited |
| Build a DERPY installer | 2026-12-03 04:17 | 0.36 | 11.87 | 11.51 | 1 (1) | 0 | CI re-ran 6 checks on the final commit, all green; 33 tests/checks cited |
| Finish Stage A and kernel durability | 2026-12-03 04:20 | 0.25 | 11.83 | 11.58 | 1 (1) | 0 | 113 tests/checks cited |
| Unblock the steward and Habitat coordination | 2026-12-03 04:20 | 0.23 | 11.83 | 11.6 | 1 (1) | 0 | 91 tests/checks cited |
| Prepare cold outside-human test runs | 2026-12-03 04:20 | 0.13 | 11.83 | 11.7 | 2 (2) | 0 | 36 tests/checks cited |
| Write the story so far | 2026-12-03 05:06 | 0.14 | 310.64 | 241.92 | 3 (1) | 0 | 2614 tests/checks cited; 246/246 deliberate breaks caught |
| Read the docs with fresh eyes | 2026-12-03 06:05 | 0.05 | 10.08 | 10.03 | 1 (1) | 0 | 34 tests/checks cited |
| Extend visual-first UX across DERPYBase | 2026-12-03 06:05 | 0.28 | 10.08 | 9.8 | 2 (1) | 0 | 111 tests/checks cited |
| Polish the README flex animations | 2026-12-03 06:06 | 0.6 | 10.06 | 9.46 | 2 (1) | 0 | none cited |
| Build a dossier builder module | 2026-12-03 06:19 | 0.4 |  |  | 1 (0) | 0 | CI re-ran 6 checks on the final commit, all green; 81 tests/checks cited |
| Land the overnight drafts on master | 2026-12-03 15:19 | 0.67 | 0.85 | 0.17 | 1 (1) | 0 | CI re-ran 6 checks on the final commit, all green; 136 tests/checks cited |
| Build Studio charts to beat Tableau and Power BI | 2026-12-03 15:31 | 1.0 | 26.5 | 25.5 | 1 (1) | 0 | CI re-ran 6 checks on the final commit, all green; 222 tests/checks cited |
| Bring DERPY dashboards into Tableau and Power BI | 2026-12-03 15:32 | 1.0 | 41.29 | 48.97 | 8 (8) | 0 | CI re-ran 62 checks on the final commit, all green; 44 tests/checks cited; 33/33 deliberate breaks caught |
| Make Studio feel like snap-together puzzle pieces | 2026-12-03 17:23 | 0.44 | 24.65 | 24.21 | 1 (1) | 0 | CI re-ran 4 checks on the final commit, all green; 222 tests/checks cited |
| Strengthen the blind blend result | 2026-12-03 19:39 | 0.39 | 37.18 | 36.78 | 1 (1) | 0 | CI re-ran 3 checks on the final commit, all green; 92 tests/checks cited |
| Bring snap pieces to intake curation and explainers | 2026-12-03 19:52 | 0.63 | 22.17 | 21.53 | 2 (1) | 0 | CI re-ran 12 checks on the final commit, all green; 72 tests/checks cited |
| (title awaits a neutral rewrite) | 2026-12-04 03:06 | 0.81 | 29.18 | 28.36 | 2 (1) | 1 | CI re-ran 6 checks on the final commit, all green; 52 tests/checks cited |
| Spin up Linux VMs automatically | 2026-12-04 18:01 | 2.09 | 14.43 | 12.34 | 1 (1) | 0 | CI re-ran 9 checks on the final commit, all green; 48 tests/checks cited |
| Make Studio launch-ready for Monday | 2026-12-04 18:05 | 1.03 | 1.53 | 12.95 | 6 (6) | 0 | CI re-ran 28 checks on the final commit, all green; 1595 tests/checks cited; 469/469 deliberate breaks caught |
| Build editable flow charts from nodes | 2026-12-04 19:14 | 0.96 | 1.94 | 7.04 | 4 (2) | 0 | CI re-ran 24 checks on the final commit, all green; 50 tests/checks cited; 26/26 deliberate breaks caught |
| Explore network and chart hybrid vizzes | 2026-12-04 19:16 | 1.43 | 23.11 | 21.68 | 1 (1) | 0 | CI re-ran 6 checks on the final commit, all green |
| Define the core and module line | 2026-12-04 20:02 | 0.3 | 12.08 | 11.78 | 1 (1) | 0 | CI re-ran 6 checks on the final commit, all green; 30 tests/checks cited |
| (title awaits a neutral rewrite) | 2026-12-04 21:31 | 0.23 | 3.05 | 2.82 | 1 (1) | 0 | CI re-ran 6 checks on the final commit, all green; 25 tests/checks cited; 19/19 deliberate breaks caught |
| Rebuild the README around animated features | 2026-12-04 22:09 | 0.75 | 0.76 | 0.58 | 10 (10) | 0 | CI re-ran 6 checks on the final commit, all green; 17 tests/checks cited |
| Give Studio a game-feel pass | 2026-12-04 23:05 | 2.12 | 7.25 | 5.14 | 2 (1) | 0 | CI re-ran 12 checks on the final commit, all green; 86 tests/checks cited |
| Plan a green Derpy | 2026-12-04 23:22 | 0.33 | 0.46 | 0.13 | 1 (1) | 0 | CI re-ran 6 checks on the final commit, all green; 39 tests/checks cited |
| Estimate what DERPYBase would cost to build | 2026-12-05 00:23 | 0.43 | 8.45 | 8.01 | 1 (1) | 0 | none cited |
| Sharpen each community's agents and selves | 2026-12-05 00:45 | 0.29 | 8.09 | 7.8 | 2 (2) | 0 | CI re-ran 15 checks on the final commit, all green; 38 tests/checks cited |
| (title awaits a neutral rewrite) | 2026-12-05 07:51 | 0.88 | 0.99 | 0.11 | 1 (1) | 0 | CI re-ran 6 checks on the final commit, all green; 113 tests/checks cited |
| Mine FlowingData and IIB for viz ideas | 2026-12-05 08:33 | 0.22 |  |  | 1 (0) | 0 | none cited |
| Make our spec work with the Apache semantic layer standard | 2026-12-05 09:22 | 0.46 | 13.22 | 12.75 | 1 (1) | 0 | CI re-ran 6 checks on the final commit, all green; 40 tests/checks cited |
| Fix why UX checks missed basic usability | 2026-12-05 18:44 | 0.18 | 0.44 | 0.26 | 1 (1) | 0 | CI re-ran 7 checks on the final commit, all green; 1502 tests/checks cited |
| Add synthetic data to thin examples | 2026-12-05 18:57 | 0.28 | 5.12 | 4.84 | 1 (1) | 0 | CI re-ran 3 checks on the final commit, all green; 141 tests/checks cited |
| Build a stats explorer from the Pokémon data | 2026-12-05 20:00 | 0.28 | 3.88 | 3.6 | 1 (1) | 0 | none cited |
| Demo a tall-to-dashboard workbook | 2026-12-06 00:26 | 0.32 |  |  | 1 (0) | 0 | none cited |
| Build the music toy as data | 2026-12-06 00:56 | 1.73 |  |  | 1 (0) | 1 | CI re-ran 6 checks on the final commit, all green; 197 tests/checks cited |
| Demo improving a Tableau or Power BI semantic layer | 2026-12-06 02:22 | 0.79 | 15.86 | 21.13 | 2 (2) | 0 | CI re-ran 12 checks on the final commit, all green; 85 tests/checks cited |
| Consolidate duplicate code outside the kernel | 2026-12-06 05:35 | 0.3 |  |  | 2 (0) | 0 | CI re-ran 11 checks on the final commit, all green; 29 tests/checks cited |
| Experiment with small helper models | 2026-12-06 06:17 | 0.45 |  |  | 1 (0) | 0 | CI re-ran 6 checks on the final commit, all green |
| Fold in fresh-eyes reviews from Habitat | 2026-12-06 19:32 | 0.28 | 0.51 | 11.45 | 9 (9) | 0 | CI re-ran 62 checks on the final commit, all green; 1595 tests/checks cited; 469/469 deliberate breaks caught |
| Prepare the repo description | 2026-12-07 01:45 |  |  |  | 0 (0) | 0 | none cited |
| Refresh the README for launch | 2026-12-07 01:45 | 0.11 | 0.33 | 5.57 | 13 (12) | 0 | CI re-ran 12 checks on the final commit, all green; 17 tests/checks cited |
| Write daily Habitat histories | 2026-12-07 03:23 |  |  |  | 0 (0) | 0 | none cited |
| Plan modules that turn requirements into dashboards | 2026-12-07 03:23 | 0.27 |  |  | 1 (0) | 0 | none cited |
| Find what existing code could serve more broadly | 2026-12-07 03:30 |  |  |  | 0 (0) | 0 | none cited |
| Bring credited artists' songs into Groovy | 2026-12-07 03:51 | 0.83 | 1.5 | 5.84 | 11 (10) | 0 | CI re-ran 77 checks on the final commit, all green; 208 tests/checks cited |
| Design games built on DERPYBase data | 2026-12-07 04:22 |  |  |  | 0 (0) | 0 | none cited |
| (title awaits a neutral rewrite) | 2026-12-07 04:26 | 0.26 |  |  | 4 (0) | 0 | none cited |
| Make Studio's UX adapt to the task | 2026-12-07 05:54 | 1.02 | 1.22 | 0.2 | 1 (1) | 0 | CI re-ran 8 checks on the final commit, all green |
| Re-record all clips with the adaptive interface | 2026-12-07 06:19 | 0.37 | 14.16 | 13.78 | 2 (2) | 0 | CI re-ran 16 checks on the final commit, all green |
| Build a library of external datasets | 2026-12-07 07:54 | 0.37 | 9.39 | 103.45 | 3 (3) | 0 | CI re-ran 20 checks on the final commit, all green; 55 tests/checks cited |
| Run a final team tightening pass | 2026-12-07 16:32 | 0.3 | 0.37 | 0.08 | 3 (3) | 0 | CI re-ran 8 checks on the final commit, all green; 147 tests/checks cited |
| Add a Mister Rogers test for what good is | 2026-12-07 17:06 | 0.17 |  |  | 1 (0) | 0 | 59 tests/checks cited; 27/27 deliberate breaks caught |
| Make it easy to bring your own AI model | 2026-12-07 21:07 | 1.11 | 104.07 | 102.96 | 1 (1) | 0 | CI re-ran 8 checks on the final commit, all green; 88 tests/checks cited |
| Make portable DERPYBase install grandma-easy | 2026-12-07 22:46 | 0.19 | 102.9 | 102.71 | 1 (1) | 0 | CI re-ran 7 checks on the final commit, all green; 45 tests/checks cited |
| Build a far better task and work UX | 2026-12-07 23:29 | 0.29 | 102.11 | 101.82 | 1 (1) | 0 | CI re-ran 8 checks on the final commit, all green; 62 tests/checks cited |
| Put the box agents to work | 2026-12-08 03:55 | 2.25 | 12.09 | 13.08 | 12 (8) | 0 | CI re-ran 24 checks on the final commit, all green; 208 tests/checks cited; 522/522 deliberate breaks caught |
| Show Groovy's rewind on the front page | 2026-12-08 16:06 | 0.08 | 0.52 | 0.45 | 2 (2) | 0 | CI re-ran 2 checks on the final commit, all green |
| Show a Tableau layer becoming ours | 2026-12-08 16:06 | 0.36 | 0.48 | 0.12 | 1 (1) | 0 | CI re-ran 5 checks on the final commit, all green; 99 tests/checks cited |
| Give each community a voice on the box | 2026-12-08 16:42 | 0.26 | 85.11 | 84.84 | 1 (1) | 0 | CI re-ran 10 checks on the final commit, all green; 19 tests/checks cited |
| Record decision forks as we build | 2026-12-08 16:59 | 0.18 | 4.49 | 4.31 | 1 (1) | 5 | CI re-ran 6 checks on the final commit, all green; 51 tests/checks cited; 35/35 deliberate breaks caught |
| Size up a DERPYBase Studio desktop app | 2026-12-08 17:51 | 0.21 | 84.63 | 84.42 | 2 (2) | 0 | CI re-ran 51 checks on the final commit, all green; 4 tests/checks cited |
| Weave a timeline of key ideas | 2026-12-10 19:34 |  |  |  | 0 (0) | 0 | none cited |
| Let code files cross between the boxes | 2026-12-11 16:10 | 0.09 | 13.9 | 13.81 | 2 (2) | 0 | CI re-ran 14 checks on the final commit, all green |
| (title awaits a neutral rewrite) | 2026-12-11 16:17 | 0.16 | 3.8 | 3.64 | 3 (3) | 0 | CI re-ran 51 checks on the final commit, all green; 19 tests/checks cited |
| (title awaits a neutral rewrite) | 2026-12-11 16:25 | 0.21 | 13.92 | 13.72 | 1 (1) | 0 | CI re-ran 10 checks on the final commit, all green; 18 tests/checks cited |
| Redo community and agent views in Studio | 2026-12-11 17:12 | 0.28 | 13.49 | 13.21 | 2 (2) | 1 | CI re-ran 20 checks on the final commit, all green; 318 tests/checks cited |
| Keep every agent current on process changes | 2026-12-11 17:14 | 0.14 | 13.17 | 13.04 | 4 (4) | 0 | CI re-ran 17 checks on the final commit, all green; 34 tests/checks cited; 21/21 deliberate breaks caught |
| Build the tabletop campaign module | 2026-12-12 03:05 | 0.13 | 2.98 | 2.84 | 1 (1) | 0 | CI re-ran 8 checks on the final commit, all green; 18 tests/checks cited; 14/14 deliberate breaks caught |
| Reorganize the README and project parts | 2026-12-12 03:06 | 0.15 | 17.25 | 17.1 | 4 (4) | 0 | CI re-ran 34 checks on the final commit, all green; 145 tests/checks cited |
| Dig deeper into custom models and contest ideas | 2026-12-12 04:28 |  |  |  | 0 (0) | 0 | none cited |
| Tighten and simplify the code | 2026-12-12 04:37 | 0.54 | 2.34 | 1.8 | 1 (1) | 0 | CI re-ran 16 checks on the final commit, all green; 99 tests/checks cited |
| Find dropped follow-ups and hanging ideas | 2026-12-12 05:13 |  |  |  | 0 (0) | 0 | none cited |
| Take Studio's adaptive interface all the way | 2026-12-12 05:26 | 0.38 | 0.78 | 0.41 | 1 (1) | 4 | CI re-ran 9 checks on the final commit, all green |
| Get good at dbt and the rest of the data pipeline | 2026-12-12 05:32 | 0.31 | 1.24 | 0.94 | 1 (1) | 3 | CI re-ran 9 checks on the final commit, all green; 112 tests/checks cited; 75/75 deliberate breaks caught |
| Match and beat BI security and rights | 2026-12-12 05:32 | 0.3 | 0.94 | 0.65 | 1 (1) | 0 | CI re-ran 9 checks on the final commit, all green; 25 tests/checks cited; 28/28 deliberate breaks caught |
| Explore human-like scripts with lookahead | 2026-12-12 17:42 | 0.17 | 4.69 | 4.53 | 2 (2) | 0 | CI re-ran 25 checks on the final commit, all green |
| Add a Present mode with exports | 2026-12-12 18:01 | 0.59 | 2.2 | 1.61 | 1 (1) | 5 | CI re-ran 10 checks on the final commit, all green |
| Make dashboard tiles movable and keyboard-reachable | 2026-12-12 21:31 | 0.46 | 1.24 | 0.78 | 1 (1) | 3 | CI re-ran 10 checks on the final commit, all green; 13 tests/checks cited |
| Rewrite the README around the DERPYBase approach | 2026-12-12 22:20 | 0.14 | 0.38 | 0.23 | 2 (2) | 0 | CI re-ran 11 checks on the final commit, all green |
| Design logos from Korean folk tiger art | 2026-12-12 23:11 | 0.14 | 79.43 | 79.3 | 1 (1) | 0 | 23 tests/checks cited |
| Build the project history as rows | 2026-12-12 23:32 | 0.24 | 1.16 | 0.92 | 1 (1) | 0 | 101 tests/checks cited |
| Fix bugs from the two review PDFs | 2026-12-13 00:30 | 0.77 | 5.0 | 4.23 | 1 (1) | 0 | 170 tests/checks cited |
| Re-record the six adaptive UX users, one-upped | 2026-12-13 00:47 | 0.6 | 0.84 | 3.31 | 3 (3) | 3 | none cited |
| Make chart geometry and marks data-defined | 2026-12-13 20:53 | 0.26 | 5.06 | 4.8 | 1 (1) | 4 | 75 tests/checks cited |
| Move building blocks from code into data | 2026-12-13 21:15 | 0.4 | 4.47 | 4.07 | 1 (1) | 3 | 57 tests/checks cited; 10/10 deliberate breaks caught |
| Design Derpish, the plain-English language | 2026-12-13 21:15 | 0.21 | 3.93 | 5.03 | 2 (2) | 16 | 59 tests/checks cited |
| Let any agent get Derpy from the repo | 2026-12-13 21:32 | 0.1 | 3.77 | 3.67 | 2 (2) | 0 | 17 tests/checks cited |
| Build a semantic layer for how we work | 2026-12-14 05:41 | 0.14 |  |  | 1 (0) | 0 | 33 tests/checks cited |
| Flesh out the seven personas | 2026-12-14 08:14 | 0.35 |  |  | 1 (0) | 0 | 24 tests/checks cited; 21/21 deliberate breaks caught |
| Design for the ideas people won't ask | 2026-12-14 19:58 | 0.09 | 0.8 | 0.72 | 1 (1) | 0 | 13 tests/checks cited |
| Close the BI gap with Tableau and Power BI | 2026-12-15 02:59 | 0.83 |  |  | 1 (0) | 0 | 11 tests/checks cited |
| Rebuild the README from scratch | 2026-12-15 18:19 | 0.91 | 1.06 | 0.15 | 1 (1) | 0 | none cited |
| Talk with the team from your phone | 2026-12-15 19:31 | 0.14 |  |  | 1 (0) | 0 | 5 tests/checks cited; 4/4 deliberate breaks caught |
| Redo the process animation with trees | 2026-12-15 20:12 | 0.48 | 2.04 | 1.56 | 1 (1) | 1 | 13 tests/checks cited |
| Build the little door to your desktop | 2026-12-15 21:24 | 0.32 | 1.24 | 0.97 | 2 (2) | 0 | 50 tests/checks cited; 15/15 deliberate breaks caught |
| Explore turning thoughts into context | 2026-12-15 22:40 | 0.1 | 5.2 | 5.1 | 2 (2) | 2 | 5 tests/checks cited |
| Host a public Studio and Derpy sandbox | 2026-12-16 06:06 | 0.61 | 1.58 | 4.65 | 2 (2) | 0 | 121 tests/checks cited; 36/36 deliberate breaks caught |
| Build a phone app for Personal Derpy | 2026-12-16 06:32 | 0.5 | 119.03 | 118.53 | 1 (1) | 0 | 21 tests/checks cited; 18/18 deliberate breaks caught |
| Fix patient journeys viz cut off on preview site | 2026-12-16 06:59 | 0.09 | 0.25 | 0.17 | 1 (1) | 0 | none cited |
| Replace Studio's health plan example data | 2026-12-16 07:33 |  |  |  | 0 (0) | 0 | none cited |
| Rethink Studio: clean suite plus demo gallery | 2026-12-16 07:41 | 0.43 | 10.81 | 10.39 | 1 (1) | 0 | 22 tests/checks cited |
| See our code like a semantic layer | 2026-12-16 20:51 | 0.25 | 104.83 | 104.58 | 2 (2) | 1 | none cited |
| Drive indexing and partitioning from metadata | 2026-12-16 21:50 | 0.18 |  |  | 1 (0) | 0 | 26 tests/checks cited; 6/6 deliberate breaks caught |
| Build a full healthcare semantic layer | 2026-12-16 22:56 | 0.68 | 3.53 | 2.84 | 1 (1) | 0 | 166 tests/checks cited |
| Talk to the agents by voice | 2026-12-16 23:04 | 0.5 | 1.26 | 6.21 | 2 (2) | 0 | 7 tests/checks cited; 10/10 deliberate breaks caught |
| Build the robot health plan data and quality measures | 2026-12-17 12:35 |  |  |  | 0 (0) | 0 | none cited |
| Test our tools with cloud agents | 2026-12-17 21:23 | 0.18 | 5.45 | 5.26 | 2 (2) | 0 | 7 tests/checks cited |
| Run DERPYBase from a low-power PC | 2026-12-18 03:55 | 0.08 | 0.34 | 0.26 | 2 (2) | 0 | 137 tests/checks cited |
| Turn the rulebook into consult-on-demand | 2026-12-18 06:14 | 2.02 | 18.9 | 16.88 | 1 (1) | 0 | 38 tests/checks cited; 26/26 deliberate breaks caught |
| Hunt for pruned forks worth reopening | 2026-12-18 18:04 | 0.18 | 7.37 | 7.18 | 1 (1) | 2 | 25 tests/checks cited |
| Take Derpish down to the CPU | 2026-12-18 18:27 | 0.16 | 6.19 | 20.51 | 8 (8) | 1 | 11 tests/checks cited |
| Imagine Derpish built up from machine code | 2026-12-18 18:58 | 0.18 | 6.75 | 6.57 | 1 (1) | 1 | 234 tests/checks cited |
| Sweep for bugs from today's merges | 2026-12-18 21:04 | 0.35 | 5.4 | 5.05 | 5 (5) | 0 | 241 tests/checks cited |
| Try a Derpish kernel | 2026-12-18 21:08 | 0.26 | 58.1 | 57.84 | 1 (1) | 1 | 25 tests/checks cited |
| Explore what in-browser speed opens up | 2026-12-18 21:10 | 0.48 | 57.31 | 56.83 | 2 (2) | 0 | none cited |
| Bring binary and index forms into DERPYBase | 2026-12-18 21:31 | 0.27 | 54.9 | 54.63 | 1 (1) | 1 | 57 tests/checks cited |
| Test how agents work with and without Derpish | 2026-12-18 22:52 | 0.41 | 55.34 | 54.93 | 1 (1) | 0 | 7 tests/checks cited |
| Build a bonkers-scale Studio flex | 2026-12-19 00:17 | 0.47 | 51.99 | 51.51 | 1 (1) | 0 | 12 tests/checks cited |
| Speedrun Derpish gaps with predicted asks | 2026-12-19 19:30 | 0.15 | 34.8 | 34.66 | 1 (1) | 1 | none cited |
| Re-estimate DERPYBase cost, worth and savings | 2026-12-19 21:07 | 0.19 | 30.34 | 30.15 | 1 (1) | 0 | none cited |
| Add before-and-after gates to Get Derpy | 2026-12-19 21:26 | 0.24 | 6.1 | 5.86 | 2 (2) | 0 | none cited |
| Build a WebAssembly dashboard flex Tableau can't touch | 2026-12-19 21:57 | 0.58 | 2.0 | 1.42 | 1 (1) | 0 | 31 tests/checks cited |
| Give Studio and Enterprise the fast engines | 2026-12-20 01:30 | 0.48 | 0.74 | 0.25 | 1 (1) | 0 | none cited |
| Mine UX and game-feel sources for effects | 2026-12-20 05:03 | 0.45 | 22.41 | 21.96 | 1 (1) | 0 | 17/17 deliberate breaks caught |
| Remake top visualizations blind across three families | 2026-12-20 05:27 |  |  |  | 0 (0) | 0 | none cited |
| Redesign Personal Derpy as a team window | 2026-12-20 05:44 | 0.51 |  |  | 1 (0) | 0 | 61 tests/checks cited |
| Walk the architecture for rows vs code | 2026-12-20 21:27 | 0.45 | 9.83 | 9.39 | 1 (1) | 1 | 20 tests/checks cited |
| Beat Tableau workbook challenges in Studio | 2026-12-20 23:47 | 0.28 | 3.93 | 3.64 | 1 (1) | 0 | none cited |
| Build the Brain Carnival mistake catalogue | 2026-12-21 01:11 | 0.21 | 6.15 | 5.94 | 1 (1) | 3 | 19 tests/checks cited |
| Install HIP SDK and run GPU test on DERPY | 2026-12-21 03:27 |  |  |  | 0 (0) | 0 | none cited |
| Update Hugging Face Space and preview site | 2026-12-21 17:53 | 0.19 | 0.66 | 0.46 | 1 (1) | 0 | 20 tests/checks cited |
| Define a DERPYBase to cover inputs through semantic layers | 2026-12-21 19:13 | 0.09 | 2.3 | 2.21 | 1 (1) | 0 | 7 tests/checks cited |
| Recreate the DERPYBase capability stack from scratch | 2026-12-21 20:17 | 0.1 | 1.76 | 8.78 | 3 (3) | 0 | none cited |
| Build a papercraft house front page for Derpy | 2026-12-21 21:27 | 0.05 |  |  | 1 (0) | 0 | none cited |
| Make play a formal part of the Brain Carnival | 2026-12-21 21:46 | 0.1 |  |  | 1 (0) | 0 | none cited |
| (title awaits a neutral rewrite) | 2026-12-21 21:58 | 0.3 |  |  | 1 (0) | 0 | 19/19 deliberate breaks caught |
| Unify team views around who did what | 2026-12-21 23:23 | 0.28 |  |  | 1 (0) | 0 | 156 tests/checks cited |
| Rework all of Studio's UX as game HUDs | 2026-12-22 01:09 | 0.32 |  |  | 1 (0) | 0 | 255 tests/checks cited |
| Free up space on the full Google Drive | 2026-12-22 04:07 |  |  |  | 0 (0) | 0 | none cited |
| Test how models order steps in Derpish | 2026-12-22 05:09 | 1.03 | 1.87 | 8.64 | 2 (2) | 0 | 790 tests/checks cited |
| Pair DERPY into account-free box sharing | 2026-12-22 06:24 |  |  |  | 0 (0) | 0 | none cited |
| Follow relationships, trees and networks in the semantic layer | 2026-12-22 18:25 | 0.2 | 4.08 | 3.88 | 1 (1) | 0 | 342 tests/checks cited |
| Turn a narrowed set into vizzes and its own layer | 2026-12-22 21:43 | 0.06 | 12.28 | 13.04 | 3 (2) | 0 | 21 tests/checks cited |
| Build the "What Spreads?" brainworm flex | 2026-12-22 22:16 | 0.08 |  |  | 1 (0) | 0 | none cited |
| Change the Brain Carnival tagline | 2026-12-22 23:31 | 0.03 | 0.25 | 0.23 | 1 (1) | 0 | none cited |
| Refine a loose code idea into Derpish | 2026-12-23 18:33 | 0.3 |  |  | 1 (0) | 0 | 32 tests/checks cited |
| Find what AI work can be made deterministic | 2026-12-23 18:33 | 0.16 | 6.92 | 6.76 | 1 (1) | 0 | 17 tests/checks cited |
| Finish DERPYBase Enterprise | 2026-12-23 18:40 | 0.21 | 8.97 | 8.76 | 1 (1) | 1 | 38 tests/checks cited |
| Trace reality-check flags in Gearwell | 2026-12-23 20:42 | 0.97 | 5.26 | 7.16 | 2 (2) | 0 | 10 tests/checks cited |
| Bring the team folder's story into the repo | 2026-12-24 05:06 | 0.55 | 16.66 | 16.11 | 2 (2) | 0 | 46200 tests/checks cited; 66/66 deliberate breaks caught |
| Make the Brain Carnival the Portable/Personal section | 2026-12-24 19:21 | 0.08 | 0.63 | 0.55 | 1 (1) | 1 | none cited |
| Make Studio's AI a visible trainer | 2026-12-24 20:34 | 0.72 |  |  | 1 (0) | 0 | 279 tests/checks cited |
| Compare common AI advice with how we work | 2026-12-24 20:53 | 0.18 | 0.31 | 0.13 | 1 (1) | 0 | none cited |
| Fit our process to single-model setups | 2026-12-24 21:09 | 1.61 |  |  | 1 (0) | 0 | none cited |
| Reframe code as the last resort, kept beside data | 2026-12-25 07:08 | 0.05 | 0.89 | 5.71 | 2 (2) | 0 | 25 tests/checks cited |
| Explore the timeline where code forced better design | 2026-12-25 07:20 | 0.22 | 0.92 | 21.34 | 17 (15) | 1 | CI re-ran 27 checks on the final commit, all green; 2655 tests/checks cited; 55/55 deliberate breaks caught |
| (title awaits a neutral rewrite) | 2026-12-25 07:52 | 0.05 | 4.69 | 4.65 | 1 (1) | 0 | 79 tests/checks cited |
| Reframe the flagship as Enterprise and Gearwell | 2026-12-25 08:03 | 0.09 |  |  | 1 (0) | 0 | 5 tests/checks cited |
| Find bugs others miss with varied review prompts | 2026-12-25 08:40 | 0.48 |  |  | 1 (0) | 0 | 26 tests/checks cited |
| Lead the front page with the curation-won story | 2026-12-25 20:22 | 0.3 | 5.03 | 4.72 | 1 (1) | 0 | 193 tests/checks cited |
| Optimize and clean up the whole repo | 2026-12-26 00:27 | 0.21 | 2.3 | 2.09 | 7 (7) | 0 | 940 tests/checks cited; 17/17 deliberate breaks caught |
| (title awaits a neutral rewrite) | 2026-12-26 05:36 | 0.46 | 1.7 | 2.09 | 5 (2) | 0 | CI re-ran 24 checks on the final commit, all green; 59 tests/checks cited |
| Resolve the three hostile audits | 2026-12-26 19:49 | 3.12 |  |  | 1 (0) | 0 | none cited |
| Automate and refine through row relationships | 2026-12-27 10:19 | 1.18 |  |  | 1 (0) | 0 | 25 tests/checks cited |
| Bundle DuckDB as Enterprise's default engine | 2026-12-27 23:29 | 0.16 | 21.31 | 24.17 | 6 (5) | 0 | CI re-ran 66 checks on the final commit, 1 red; 170 tests/checks cited |
| Review all documentation for outdated approaches | 2026-12-28 01:45 | 0.34 | 30.06 | 29.71 | 1 (1) | 0 | CI re-ran 31 checks on the final commit, all green; 25 tests/checks cited |
| Fix Studio's false save confirmations | 2026-12-28 06:23 | 0.2 |  |  | 1 (0) | 0 | CI re-ran 13 checks on the final commit, 1 red; 12/12 deliberate breaks caught |
| Rebuild Studio's demos on richer data | 2026-12-28 20:21 | 2.05 | 44.94 | 42.89 | 1 (1) | 0 | CI re-ran 21 checks on the final commit, all green; 19 tests/checks cited |
| Filter object options by screen zone | 2026-12-28 21:18 | 0.62 | 22.24 | 21.62 | 1 (1) | 0 | CI re-ran 19 checks on the final commit, all green |
| Make Savant load the right context | 2026-12-29 22:01 | 0.16 | 9.51 | 9.35 | 1 (1) | 1 | CI re-ran 19 checks on the final commit, all green; 9 tests/checks cited |
| Recast communities as archetypes | 2026-12-29 22:42 | 0.1 | 1.01 | 9.17 | 2 (2) | 2 | CI re-ran 32 checks on the final commit, all green; 42 tests/checks cited |
| Underclaim up front and build fly-away flexes | 2026-12-30 00:27 | 0.27 |  |  | 1 (0) | 0 | CI re-ran 21 checks on the final commit, all green; 50 tests/checks cited |
| Rebuild the entry page from scratch | 2026-12-30 03:20 | 0.68 | 16.34 | 6.09 | 14 (13) | 0 | CI re-ran 230 checks on the final commit, all green; 101 tests/checks cited |
| Bring hidden features to Studio's surface | 2026-12-30 03:43 | 0.75 | 17.03 | 2.46 | 2 (1) | 0 | CI re-ran 56 checks on the final commit, all green |
| Share the GPU between Studio and local LLMs | 2026-12-30 19:09 | 0.23 | 8.7 | 8.47 | 1 (1) | 0 | CI re-ran 18 checks on the final commit, all green |
| Let demo visitors bring their own AI | 2026-12-30 20:36 | 0.45 | 1.02 | 0.57 | 1 (1) | 0 | CI re-ran 21 checks on the final commit, all green; 11/11 deliberate breaks caught |
| (title awaits a neutral rewrite) | 2026-12-30 20:52 | 0.65 | 7.58 | 6.93 | 1 (1) | 1 | CI re-ran 27 checks on the final commit, all green; 48 tests/checks cited |
| Find process gaps between docs and code | 2026-12-30 21:09 | 0.16 | 4.97 | 4.8 | 1 (1) | 0 | CI re-ran 19 checks on the final commit, 1 red |
| Fix the audit security holes | 2026-12-30 21:36 | 0.3 | 2.79 | 11.54 | 3 (2) | 0 | CI re-ran 39 checks on the final commit, all green; 233 tests/checks cited |
| Clear the stale known-red test rows | 2026-12-31 18:42 | 0.11 |  |  | 1 (0) | 0 | CI re-ran 13 checks on the final commit, all green |
| Build semantic-layer extracts for AI | 2026-12-31 21:18 | 0.21 |  |  | 1 (0) | 4 | CI re-ran 20 checks on the final commit, all green; 8 tests/checks cited |
| Split the semantic layer behind one read boundary | 2026-12-31 21:39 | 1.03 |  |  | 1 (0) | 0 | CI re-ran 26 checks on the final commit, all green; 141 tests/checks cited |
| Rebuild Groovy as a full DAW in the Brain Carnival | 2026-12-31 22:13 |  |  |  | 0 (0) | 0 | none cited |
| Try a three-pass archetype review chain | 2026-12-31 22:20 |  |  |  | 0 (0) | 0 | none cited |
| Run the three-pass chain as ticket workflow | 2026-12-31 22:37 | 0.56 |  |  | 1 (0) | 0 | CI re-ran 16 checks on the final commit, all green; 16 tests/checks cited |
| Show our workflow as Jira-compatible tickets | 2026-12-31 22:44 | 0.31 |  |  | 1 (0) | 0 | CI re-ran 15 checks on the final commit, all green; 29 tests/checks cited |
| Make Derpish a full block language | 2027-01-01 05:13 | 0.41 |  |  | 1 (0) | 0 | CI re-ran 19 checks on the final commit, all green |
| Find loose ends from the last three weeks | 2027-01-01 21:57 |  |  |  | 0 (0) | 0 | none cited |

## How to read the register

- **Reading order.** Start with the 15 ranked families. Try “Who counts” and then filter the timeline to follow people, triggers and outcomes. The 18 historical parallels are research leads.
- **Scope.** October 18 through December 12, 2026. DERPYBase Team, earlier First Habitat records and daily histories, and public Git snapshot 3236ef10. The “personal” phase is reconstructed from calls, receipts and records the team shared. Private machine-only history was outside the review.
- **What counts.** 356 dated records on 53 dates. These are ideas, variants, culture, operating rules, milestones, rejected paths and experiments. Related records overlap. There is no claim of 356 independent inventions or 356 deployments.
- **Dates.** Dates follow the Habitat’s US Eastern day or an explicitly dated report. A date means documented by that point in this record. The original discussion, a later test and a merge can have different dates. Within a day, sequence is editorial.
- **Triggers.** The “Trigger” column paraphrases a recorded event or reconstructs the question that made the idea useful. These are editorial descriptions, not quotations. The trigger type is a single reading of sometimes overlapping causes.
- **Evidence.** Built means an artifact was reported or located, including prototypes. In practice indicates a recorded procedure. A trial may fail. A proposal may have partial follow-up. Principles express intent. A milestone locates a change. None implies production readiness.
- **Ranking.** Editorial ordering prioritizes usefulness, transfer, unusual combination and strength of evidence. Scores 1–5 describe value, distinctiveness within this project, demonstration appeal and evidence. Scores are independent judgments, not measurements or an arithmetic sort.
- **Sources.** Each timeline row links a named source. Secondary links can be earlier background or later evidence. Daily histories are retrospective. The original index sometimes groups proposals and results. Links require existing access and may change.
- **Limits.** The daily index acknowledges gaps in announcements and cross-posts, and excluded unopened drafts. This review used selected original records rather than every attachment. No private chat archive, complete local log or controlled productivity baseline was assumed.
- **Correction protocol.** Keep the ID. Add an earlier source, date, exact attributed claim and whether it changes the origin, trigger or outcome. Preserve the former attribution as history. Never promote a proposal just because it appeared in a later summary.
- **Team reading.** 88 places where a project record cites an outside source, tool or collection. The question beside each link is my suggested use. A citation in a discussion is evidence of a connection. It does not establish influence before that entry, endorsement or a successful implementation.
- **Precedents.** The 18 parallels are a separate editorial selection. Some overlap with Team reading. Links in Team reading were taken from the original notes and were not all checked for present availability.
- **Live example.** Change the two gold cells on Who counts. Try Yes and No, then No and No. Ask whether the new contact list is acceptable. This adapts EX-132 and EX-133.
- **Replication.** Discovery 02 reproduces and extends EX-124. The distance row is the baseline. Each other row adds one feature or feature set. The Python companion implements the solver, the page 15 pair and the reconstruction check.
- **Sources and timing.** Click the main source first. A secondary link can support a later outcome or a related point. For an older discussion, look at the date in the record. The date a copy reached Drive can be later.
- **Connections.** 41 selected links show how an idea changed. Follow the two sources to distinguish a named reuse from a shared theme. These links can run in either direction within one day. A related response or development need not imply direct influence.
