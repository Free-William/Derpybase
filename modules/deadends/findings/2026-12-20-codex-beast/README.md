# C61 · Comparing Hearth checkpoints after adding character lines

Freeze both sides of the original split before building round two. Combining the four proposed batches moves 24 of 28 original held home/prompt pairs into training. In the other direction, 28 original training pairs become evaluation questions. A new checkpoint could have studied the old test and the old checkpoint could have studied the new test. Neither comparison measures progress on unseen prompts.

This is a harness failure. No model was trained or judged here. The warning came from the earlier Codex CL-3 handoffs, so this replay adds no independent vote.

## Reproduce

Use a checkout of claude/pip-pairing at 628113d5. Export modules/pocket-kin/rows/character-lines.csv from each of 628113d5, 1df08a2b, 0c8a7951, 996f05ab and c4d40a0c into a single directory as <short-commit>.csv. Run from this findings directory with Python 3.

    python replay.py PATH_TO_CHECKOUT PATH_TO_SNAPSHOTS > actual.csv
    diff -u replay.csv actual.csv

The replay verifies each 420-row prefix and appends the suffixes without selecting winners. It runs hearth.character_examples for all seven homes and all fifteen nonempty batch combinations. Each build passes the within-build disjointness check. Every combination moves between six and twenty-four original held pairs into training. The full 2,120-row scenario moves three of Hearth's four, three of Mend's, two of Orchard's and all four each for Workshop, Kite, Lantern and Green.

## Two alternatives

* For a direct comparison, keep the original held prompts and original reference answers as a fixed test. Exclude every new answer to those prompts from training. Score new prompts separately.
* For ongoing additions, preserve original train and held memberships, then assign each unseen prompt independently by SHA-256 modulo five. The replay checks both directions across 105 cases. Zero old assignments move. The resulting held fraction varies, including 19 of 64 for Workshop. This simulation assumes unchanged wording. Bind corrected task text such as D2 to its original ID and group aliases before adopting it.

The replay covers character examples only. Check the final combined training file against the frozen test before a run. The loader and training data are unchanged.
