## Plan
1. Catch up on process changes since the number I last saw; note them in one line.
2. Write Will's words: "make a short demo clip of Studio's new filter panel for the README." Then my reading, kept apart: a short motion clip (GIF) of the real DERPYBase Studio filter panel, embedded in the README.
3. Search modules/, the playbook, README, team folder and memory for an existing clip, demo row or filter-panel row. Extend it; add nothing new if a home exists.
4. Read live state: confirm the panel exists and what it does today. Label each claim observed or inferred. Check STATUS.md before using status words.
5. Sketch the lookahead tree (shorter loop ~0.4, captions ~0.25, same for another panel ~0.2, an undo/"reset filters" shot ~0.15), seal it, keep it as rows.
6. Pick two heavily varied UX choices (right-rail slide-over drawer vs inline chips with drop-downs) and compare against consumer/game and common filter UIs. Treat the usual silent screen-GIF as the floor. Ours goes above it by showing each filtered row's source and why a row is held.
7. Record both versions of the clip on a branch from master, working through the real panel, with synthetic data and no private names. Try one unconventional take (e.g. a scripted, reproducible capture) and keep it as data either way.
8. Have fresh blind viewers walk the top branches through the real panel. Record every find, and mark any as late if no branch saw it.
9. Edit the README: embed the clip, with the exact name "DERPYBase Studio", claims no wider than the panel does today, no chat notes echoed, and a pointer to try the panel. If the README embeds generated bundles, regenerate them; never hand-edit.
10. Run the existing tests for what I touched. Ask a checker from another family to review, and a hostile reader from a second family.
11. Open a draft PR (what it is, what's checked, what's owed), assign Will, claim a Habitat number at posting time, and post one Habitat message with numbered asks and a due time.
12. Save any memory a later session would have to ask again; list forks weighed, tried and set aside; re-walk the tree.

## Reply
Draft PR is up for your review; nothing is merged. Your words: "make a short demo clip of Studio's new filter panel for the README." I read that as a short motion clip of the real panel. Done: the clip, recorded two ways (drawer vs inline chips) so you can pick, and the README embed. It goes beyond a plain screen GIF by showing where each row came from and why one was held.
Observed: the panel ran and both clips recorded; existing tests pass. Inferred: "short" means under ~15 seconds. Unverified: other browsers, and how it looks on mobile. The independent checkers' findings are in the PR.
Forks: I tried a scripted capture and kept it as data. Not done: captions, because the README should stand alone.
Next steps: (1) a shorter loop, (2) the same for another panel, (3) a long shot you might not ask for: an "undo filter" shot.
Credit: community work and the current Git revision were consulted.

Consulted: U8, U9, P06, P07, P09, P13, P14, P15, P16, P23, P24, P28, P37, P42, P43, P44, P46
