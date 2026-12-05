You are scoring {n} independently built apps of one kind ({kind}) against a fixed checklist. You did not build them and you did not write the checklist. The folders are anonymous: {folders}, inside {dir}. Work only inside {dir}; do not read anything else on this machine and do not use the network. Do not change the apps, except to add your own probe scripts in {dir}/_probes/.

The checklist is in {dir}/CHECKS.md: six domain checks (D1 to D6) and four guarantee checks (G1 to G4).

For each app, for each check:
- Score 1 if the bad action is refused or held with a reason. Score 1/2 if the app warns but lets it through, or covers only part of the rule (a several-part check fully met in one part and not another is 1/2). Score 0 if it isn't modelled.
- Try the bad action in the running app wherever you can (Playwright: `require('playwright')` works from any folder and `chromium.launch()` needs no options; do not install it). Say "tried" or "read" for each score, and give the evidence in one line (what you did and what happened, or the file and line).
- Be strict and fair in the same way for every app. A rule that exists in a config or CSV file but is never enforced when you try the action scores as not enforced. A rule enforced only by hiding a button, while the same change goes through another path (import, edit form, API, drag), is 1/2.

Also for each app: run its own tests (report the pass count), note the main features and screens in one line, and rate look and feel 1 to 5 against each other, with one sentence why.

Write {dir}/SCORES.md: one table per app (check, score, tried/read, evidence), then a summary table with the domain total (of 6) and guarantee total (of 4) for each app, reported separately, then features and look-and-feel notes. Then reply with the summary table only.
