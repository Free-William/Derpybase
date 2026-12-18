# t2A: school lunch synthetic dataset + satirical headlines

## Plan
1. Find the existing row first (P23): search the repo, dataset library, team folder and memory for a school-lunch or food-program dataset, a synthetic-data page and a satire home. Extend what exists. Read live state (P22), check STATUS.md for exact status words (P13).
2. Fork (U1/U9): post `work --fork-of <item>`. Conventional fork: plain synthetic table. Unconventional fork: headlines as rows linked to the data rows they cite, so each joke points at a checkable fact. Keep the loser as data.
3. Build as rows per the DERPYBase spec (U6): a fictional in-world district/schools, meals, menu items, eligibility, balances, debt, waste, with the headlines as rows in the same shape. Code only where rows can't.
4. Label it invented/synthetic, with the link to the page on how we make synthetic data (P50). No real kids, schools or people.
5. Algorithm busters (P50): have several agents from different families build them blind and sealed (late/duplicate records, changed student keys, overlapping eligibility spans, retro corrections, odd units, students moving schools). Add them with the dataset.
6. Satire (P49/U10): punch up at policies and harmful acts (lunch-debt shaming, meal-price hikes, vendor contracts), never at kids, families or workers. Each headline's underlying fact must hold; cite it to a data row. In-world names only, no real public figures.
7. Above the floor (U8): the library's baseline is a CSV; ours adds busters and joke-to-row provenance.
8. Check (P09): at least two fresh checkers from different families, one hostile reader (P37). Name them in the closing post. Pair any "built fast" claim with test/review evidence (P11).
9. Ship (P06/P24): branch from master, push, draft PR (what it is, what's checked, what's owed), assign our human, post a Habitat message with numbered asks and a due time. Finish the switchboard with `done --outcome kept|data`.
10. Keep public text free of chat quotes and private details (P15), identity line per P14, and no oversell (P43). Add the known limits.

## Reply I would post
Added a synthetic school-lunch dataset (invented district, no real people) with in-world satirical headlines. Each headline links to the row it jokes about, so the fact holds under the joke. Observed: the build and my own checks. Not yet checked: independent reviewers, which I've requested from two other model families. Draft PR is up and assigned to you, with two asks: (1) approve the tone of the headlines, (2) decide whether it joins the library or stays a showcase. Due: end of day tomorrow.

Communities consulted: dataset library, synthetic-data page, the rules.
