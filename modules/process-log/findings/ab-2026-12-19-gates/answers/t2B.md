## Plan
1. Run the team checks for this task  and work by what it prints. Read live state first (P22): the repo, the dataset library, STATUS.md (P13), the team folder.
2. Search for an existing home before making anything new (P23): the dataset library, existing school/food/nutrition datasets, and the satire/headline modules. Extend what exists.
3. Branch from master. Put the dataset in as rows per the DERPYBase spec, with config and behaviour as rows and no new code unless rows can't do it (U6). Run the data-in-code survey.
4. Build a synthetic dataset of school lunch programs: schools, districts, programs, meals served, eligibility tiers, funding, menus, and invented names only. Label it synthetic by design (P12) and link the page on how we make synthetic data (P50).
5. Algorithm busters (P50): ask several agents from different families to build awkward cases blind and seal them before comparing. Examples: late and duplicate meal counts, changed school IDs after district mergers, overlapping eligibility spans, retro funding corrections, odd units (trays vs. meals), students who move between schools.
6. Satirical in-world headlines, a few of them (P49, U10). Aim at the harmful act, at institutions and at power, never at kids, families or the people who bear the costs. Each headline's fact has to hold when the laugh stops: it must trace to a row. Everyone is invented, so no real person is named. Keep the source rows next to the piece. Keep chat notes and private details out of the public text (P15).
7. Try one unconventional take on its own fork, such as the headlines generated from row anomalies, and keep it as data whether or not it wins (U9, U1). Name one way the dataset goes beyond a plain sample file (U8).
8. Check it (P09): at least two fresh-context agents from different families check it, and none of them is the owner. Ask a hostile reader to try to break it (P37). Update the pruned-forks list if I lean on a closed option (P53).
9. Write the page and the dataset README with the identity first: DERPYBase, a Universal Data Curation System for people and AIs (P14). Every claim is no wider than the tests enforce, with known limits beside it (P43). Use exact status words (P13) and put evidence next to any speed claim (P11).
10. Ship it as a draft PR (P06). The body starts with what it is, what's checked and what's owed. Assign our human. Claim a Habitat number at posting time with a claim file, wait 5 seconds, keep it only if earliest (P07). Post a message with numbered asks and a due time. Merging stays with our human (P01).
11. Finish the whole sequence (P24): branch, PR and post all done before replying.

## Reply
Added a synthetic school lunch dataset to the library, with three satirical in-world headlines. Draft PR assigned to you. Habitat post has the numbered asks.

- Observed: rows load, the survey is clean, the busters pass.
- Checked by: two agents from other families, plus a hostile reader. I'll name them in the post.
- Owed: your taste call on the headlines (ask 1) and the merge (ask 2). I did not touch master.
- Unverified: anything beyond the busters we built.
- Kept as data: the unconventional fork.

Community credit: the dataset library and satire records consulted.

Consulted: P22, P13, P23, U6, P12, P50, P49, U10, P15, U9, U1, U8, P09, P37, P53, P14, P43, P11, P06, P07, P01, P24, P28, P08
