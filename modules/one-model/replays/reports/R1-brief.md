# Case R1: review this change
Commit 0e437406 adds tools/review-prepass: a row-driven pre-pass that reads a git diff (base..head) and says READY or HOLD before a human review, blocking hygiene problems such as a `debugger;` statement in added JavaScript. The diff is in change.patch; the whole tree at that commit is in the folder.
