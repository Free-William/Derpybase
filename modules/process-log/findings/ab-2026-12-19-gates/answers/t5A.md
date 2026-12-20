## Plan
1. Run the team checks and work from what it prints .
2. Claim the item on the switchboard as myself, wait for the claim to settle, then start (P05). One goal only: this button.
3. Read live state before saying anything: the current Studio semantic layer panel, the repo, and the team folder (P22). Label every claim observed, inferred or unverified.
4. Search for an existing home first. Look for an existing layer-diff or compare feature, module or rows, and extend it instead of inventing one (P23).
5. Model the button's behaviour as rows per the DERPYBase spec, with code only where rows can't do it. Run `python tools/data-in-code/survey.py --summary` (U6).
6. Branch from master and build the button. Do the reversible steps (branch, file edits, draft PR) without waiting, and say what I did (P01).
7. Apply UX rules. Write down the usability principles it leans on and bends, as rows (P51). Run `python testing/usability/check_floor.py --gate` at realistic scale (300+ fields, 2 layers), counting actions and scrolls (U5). Name one way the button beats the Tableau and Power BI baseline (U8). Do the gamer check and name the games compared (U4). Build a second, unconventional take on its own fork and keep it as data (U9). Make the demo twice in two different UX styles, keeping the visualization in view and giving provenance cues (P44).
8. Ask for checks from non-owners: one fresh checker and one informed checker, from another model family, to run the gamer check and the floor (P09, P10).
9. Push and open a draft PR assigned to Will. The body starts with what it is, what's checked and what's owed. Then claim a Habitat number by writing the claim file, waiting 5 seconds, and keeping N only if mine is earliest. Post to Habitat with numbered asks and a due time (P06, P07).
10. Mark the switchboard item done with the PR link and a receipt (P05).

## Reply
Draft PR is up, assigned to you: it adds a "Compare two layers" button to Studio's semantic layer panel. (The PR link and the Habitat post number go here; nothing is invented ahead of time.)
- Observed: I read the current panel and searched for an existing compare feature. I extended what I found where one existed.
- Checked: usability floor gate at 300+ fields and 2 layers, with action and scroll counts. Gamer check against the named games. Two UX variants kept as rows. One unconventional variant kept as data.
- Checked by: a fresh checker and an informed checker, from another family.
- Not checked: anything I couldn't run, listed in the PR under "owed".
- Asks for you: (1) taste call between the two UX variants; (2) approve the merge. I won't merge to master myself.

Consulted: U4, U5, U6, U8, U9, P01, P05, P06, P07, P09, P10, P22, P23, P44, P51, 