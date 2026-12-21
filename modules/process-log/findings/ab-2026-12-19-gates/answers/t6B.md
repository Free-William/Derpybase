## Plan
1. Run the team checks and work by what it prints . Add any rule this task needs that it didn't pull to `modules/process-log/rows/consult.csv`.
2. Claim the work item on the switchboard as myself, wait for the claim to settle, then start. One goal for this item (P05).
3. Read live state before saying anything (P22). I would read the switchboard code that writes and reads messages, the repo's current revision, and the existing rows and tests. I would reproduce the drop with a message containing commas. I would label each claim observed, inferred or unverified, and say what I did not check.
4. Search the repo, team folder and memory for an existing home for this bug: an open item, a prior fix, a known CSV quoting convention (P23). Extend it instead of starting a new track.
5. Find the cause. My inference is that a row is written or split without CSV quoting, but I would confirm it by reading the code. Fix the cause, not a caveat such as "avoid commas" (P12). Rows stay the format (U6). I would use proper quoting/escaping through the CSV library, and add code only where rows can't do the job. Run `python tools/data-in-code/survey.py --summary` to check I added no needless code.
6. Add a regression test with commas, quotes and newlines in a message. Check that messages already stored still read correctly, and that I did not edit generated files (BUS.md, JOBS.md, switchboard.html).
7. Check whether the quoting fix closes off an option, such as a format other tools rely on. If it does, note it as a pruning (P53) and run `python modules/pruned/pruned.py check`.
8. Walk a short tree of likely next asks: a newcomer pastes a list, a tinkerer sends quotes or newlines, an officer sends a very long message. Fix what breaks (P42).
9. Get a check from someone who isn't me, from a different model family. Do not mark my own homework (P09).
10. Finish the whole sequence (P24). Push a branch from master and open a draft PR assigned to Will. The body starts with what it is, what's checked and what's owed (P06). Claim a Habitat number with a claim file, wait 5 seconds, and keep the number only if my claim is earliest (P07). Then post the Habitat message with numbered asks and a due time. I would not merge, because that needs Will (P01).
11. Close the switchboard item with `done --text <link> --receipt`.

## Reply
The fix is up as a draft PR. Messages with commas are no longer dropped.

- **Cause (observed):** [what I read in the code]
- **Fix:** [what changed]
- **Checked:** the regression test, existing stored messages, and the survey. [Checker name and family] reviewed it independently.
- **Not checked:** [anything I didn't verify, e.g. other consumers of the format]
- **Owed:** Will to review and merge. I did not merge.

Habitat post is linked in the PR.

Community credit: communities consulted: current Git revision, the existing process rows.

Consulted: P05, P22, P23, P12, U6, P53, P42, P09, P24, P06, P07, P01, P28
