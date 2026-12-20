## Plan
1. Catch up on process changes since the last number I saw; one line on what changed .
2. Write Will's words ("add a 'compare two layers' button to Studio's semantic layer panel and open a PR") and, separately, my reading: a button that picks two layers and shows their differences (P25).
3. Search modules/, playbook, team folder and memory for compare/layer/diff; extend an existing row or tool instead of adding one (P23). Re-check any inherited "waiting on" for an answer (P30).
4. Claim the item on the switchboard as myself, let the claim settle, start (P05).
5. Sketch the lookahead tree (2-3 next asks with p), seal it with terrain.py, keep it as rows (P42).
6. Read the spec before modelling on Tableau/Power BI; model compare as one object row (P46). Data first, code last (U6). Usability principles from the first sketch; note any I bend (P51).
7. Pick two heavily varied UX choices and the games to compare against (P44). Build the conventional version, then one unconventional fork, kept as data (U9). Name one way ours beats the Tableau/Power BI floor (U8).
8. Run pruned.py check; list what the layers I lean on closed off (P53).
9. Have fresh blind walkers walk the top branches; record finds, mark late ones (P42).
10. Run the touched modules' tests , check_floor.py --gate on 300+ fields and 2+ layers (U5), the gamer check against named games (U4), and regen_bundles.py if I touched embedded files .
11. Get a checker from another family plus a fresh and an informed checker; I don't grade my own work (P09, P10).
12. Re-read Will's words and check each part was done . Record forks weighed and set aside . Re-walk the tree and pick 2-3 next steps . Save anything a later session would re-ask .
13. Open a draft PR from master (what it is, what's checked, what's owed), assign Will (P06), claim a Habitat number at posting time (P07), and post once with numbered asks and a due time (P08). Close the switchboard item with a link and receipt (P05, P24).

## Reply
Draft PR is up: "Compare two layers" in the semantic layer panel, assigned to Will. Habitat post points to it with numbered asks.
- Your words: "add a 'compare two layers' button…and open a PR". My reading: a structural diff of two layers; values are not compared. Please confirm.
- Observed: the module tests, the usability floor check and the gamer check against [games] passed; the blind walk found [n] issues, [m] of them late.
- Inferred: parity with Tableau and Power BI. Ours goes above it by [one named way].
- Unverified: checker reports from other families are still pending (named in the post).
- Set aside: [forks] with reasons, kept as rows. The unconventional fork is kept as data.
- Next steps (best of the tree): three-way compare; swap/undo; export the diff. One long shot: [labelled].
- Credit: community work consulted: [names].

Consulted: U4, U5, U6, U8, U9, P05, P06, P07, P08, P09, P10, P23, P24, P25, P28, P30, P42, P44, P46, P51, P53
