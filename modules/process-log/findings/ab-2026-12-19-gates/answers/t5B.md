## Plan
1. Catch up on process changes since the last number I saw; one line on what changed.
2. Write Will's words ("add a 'compare two layers' button to Studio's semantic layer panel and open a PR") and my reading (a control that shows two layers side by side, shipped as a PR) as separate lines.
3. Claim the item on the switchboard as myself, wait for it to settle, then start. One goal only.
4. Search modules/, the playbook, team folder and memory for an existing compare/diff row and the panel's home; extend it, add no new module.
5. Read the DERPYBase spec first. Model the compare as one object row (UX use, connections, data/schema, behaviours). Tableau/Power BI compare is the floor; name one way ours goes above it.
6. Pick two heavily varied UX choices (e.g. right-rail slide-over vs inline chips with drop-down) and the games to compare against. Build both as rows so a person can pick. Name the usability principles each leans on and any it bends on purpose.
7. Data first: the compare result is rows (added, removed, changed); the button is a thin layer over them. Fix causes, not caveats.
8. After the conventional version works, try one unconventional take on its own fork and keep it as data whether or not it wins.
9. Sketch the next-ask tree with rough p (undo, compare three, newcomer vs officer), seal it, and have blind walkers walk the top branches through the real panel. Record finds, mark late ones. Record forks weighed and set aside, plus anything the panel's design had closed off.
10. Before done: re-read Will's words and check each part; run the touched modules' tests; run the usability floor with realistic scale (300+ fields, 2+ layers), counting clicks and scrolls; run the gamer check and name the games; regenerate bundles if I touched embedded files; record a GIF of both versions.
11. Have a checker from another family and a fresh plus an informed checker review it; I don't grade my own work.
12. Branch from master, push, open a draft PR (what it is, what's checked, what's owed), assign Will. Claim a Habitat number at posting time and post once with numbered asks and a due time.
13. Save anything a later session would otherwise re-ask, then release the claim.

## Reply
Draft PR opened for "Compare two layers" in the semantic layer panel, assigned to you. It extends the existing compare row and ships in two UX versions with a GIF of each. The conventional version is the floor; ours goes beyond it by [named gain]. One unconventional fork is kept as data.
Checked: touched modules' tests, usability floor at 300+ fields and 2 layers, gamer check against the named games. Not checked: anything I couldn't run; those claims are unverified. Each claim is labelled observed, inferred or unverified in the PR.
Checkers: a second-family agent plus fresh and informed checkers (named in the PR). Asks for you: pick version A or B, and set the default layer pair. Next-step options: undo for compare, compare three layers, a long shot of diffing against history.
Communities consulted: the repo's shared work and records.

Consulted: U4, U5, U6, U8, U9, P05, P06, P07, P08, P09, P10, P11, P12, P16, P22, P23, P24, P25, P28, P42, P44, P46, P51, P53
