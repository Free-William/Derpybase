You are scoring five apps of one kind ({kind}) as they stand after 90 days of maintenance. You did not build or maintain them, and you did not write the checklists. The folders are anonymous: V, W, X, Y and Z, inside {dir}. Each holds the app in app/. Work only inside {dir}; don't read anything else on this machine and don't use the network. Don't change the apps, except to add your own probe scripts in {dir}/_probes/.

There are two checklists:
1. {dir}/TICKETS.md: 13 change tickets the maintainers were asked to do, each with acceptance criteria.
2. {dir}/CHECKS.md: six domain checks (D1 to D6) and four guarantee checks (G1 to G4).

For each app:
- For each ticket T1 to T13, score 1 if all its acceptance criteria hold, 1/2 if some do, and 0 if none do. Score each guarantee and domain check 1, 1/2 or 0 as CHECKS.md describes (1 = the bad action is refused or held with a reason; 1/2 = warned but let through, or only part of the rule; 0 = not modelled).
- Try things in the running app wherever you can (Playwright: `require('playwright')` works from any folder and `chromium.launch()` needs no options; do not install it). Mark each score "tried" or "read", with one line of evidence. A rule that exists in a file but isn't enforced when you try it counts as not enforced. A rule enforced only by hiding a button, while the same change goes through another path, is 1/2.
- Be strict and fair in the same way for every app. If an app has a build step (for example build.py), build it first.
- Run the app's own tests and report the pass count.
- Note anything broken that used to be expected of such an app (a regression), with evidence.

You have a lot to check: 5 apps x 23 items. Spend your time trying things rather than reading at length, and keep evidence lines short.

Write {dir}/SCORES.md with one table per app (item, score, tried/read, evidence). Then add a summary table: tickets total (of 13), domain total (of 6), guarantee total (of 4), own tests, and regressions found, for each app, with the three totals reported separately. Then reply with the summary table only.
