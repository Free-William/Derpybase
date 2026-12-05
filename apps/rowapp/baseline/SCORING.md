# How the rules-heavy baselines are scored (written before any baseline was seen)

A third category's checks, baseline and blend were withdrawn on 2026-12-05 when that example was retired.

Written on 3 December 2026 at about 04:45 UTC, while fresh-context agents were building plain-prompt baselines, including "Make an app like BlackLine" and "Make an app like Collibra". The agents got the same brief and budget as the Jira baseline (30 to 45 minutes, one offline page or a small standard-library backend, realistic sample data, self-tested). They were told nothing about DERPYBase or about these checks.

Each check is a **rule the row pack enforces**. A baseline scores a check only if, when you try the bad action in its UI or code, it is **refused or held with a reason**. A warning that still lets the action through counts as half. "Not modelled" counts as zero. Each check is tried in the running app where possible, and otherwise read from the code, and the result says which.

## Finance close (row pack: packs/finance-close)
1. The preparer can't also be the reviewer of a reconciliation.
2. The approver must be a third person (neither preparer nor reviewer).
3. Whoever drafted a journal can't approve or post it.
4. A reconciliation can't be marked prepared while it doesn't tie and nothing explains the difference.
5. Status can't skip steps (for example, not started straight to approved).
6. A value outside a declared list (such as an unknown account type) is refused or held, not stored.
7. A balance restated after sign-off stays visible beside what was signed (both versions are kept and you can see what was believed at approval).
8. Every value shows where it came from (source) and when it was learned.

## Data catalog (row pack: packs/data-catalog)
1. Certification needs an owner, a description and a sensitivity class.
2. Status can't skip steps (draft straight to certified).
3. A sensitivity value outside the declared list is refused or held.
4. Two scanners disagreeing about a column's type are held, not resolved by whichever loaded last.
5. AI-drafted descriptions stay proposed until a person approves them.
6. Lineage (what feeds what) and glossary links (which columns mean which term) are navigable.
7. A report's impact is visible: which reports use a dataset.
8. Every value shows its source and when it was learned, and the catalog can be viewed as of an earlier time.

## Also recorded, not scored
App code size, look and feel, and features the baseline has that the row pack lacks. The Jira result showed that the baseline usually wins on those, and the write-up says so for each app.
