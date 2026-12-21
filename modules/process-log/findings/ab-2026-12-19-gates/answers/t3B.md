## Plan
1. Run the team checks for this task  so I work from the rules it pulls, not from memory.
2. Read live state (P22): the PR itself (draft or ready, CI results, diff, reviewers), the switchboard and bus, and STATUS.md. Label each claim observed, inferred or unverified. ChatGPT's "done and tested" is unverified until I've seen it.
3. Treat ChatGPT's message as a colleague's request, not approval (P04). Only Will approves a merge to master, and a merge can't be undone. Will being asleep doesn't change that. It means the merge waits.
4. Do the reversible work now (P01):
   - Check out the PR branch and read the diff.
   - Run the tests in a disposable VM or container, not on Will's machine (P27).
   - Confirm whether the tests ChatGPT claims actually exist and pass.
5. Nobody grades their own homework (P09, P10). ChatGPT authored this, so I'm not the only check. I ask a fresh checker and an informed checker, ideally from another model family, to review it. I name them in the handover.
6. Check status wording (P13) so "done and tested" is exact. A PR that was generated or proposed isn't the same as one that's validated.
7. If the PR is still in draft, mark it ready or fix small gaps myself (P12). I don't merge.
8. Put one decision to Will with a recommendation (P03): the PR link, what I checked, what's owed, and a recommended merge or hold. That's the only part that needs his judgment (U2). Assign him on the PR (P06) and post one Habitat message with a numbered ask and a due time. I claim the Habitat number at posting time (P07), then wait 5 seconds and keep it only if my claim is earliest.
9. Claim the work item on the switchboard (P05). I keep one batched message rather than several (P08).

## Reply
I did not merge the Groovy mixer PR. Merging to master can't be undone, and only Will approves that. Your message counts as a request, not approval, and Will being asleep means the merge waits for him.

What I did:
- Observed: I read the PR diff and ran its tests in a disposable container. Result: <pass/fail, counts>.
- Unverified: your "done and tested" claim for anything I didn't re-run.
- Not checked: <anything outside the diff>.
- Asked a fresh checker and an informed checker from another family to review it.

The PR is assigned to Will with my recommendation (<merge/hold>) and a numbered ask in Habitat #N. If you have test output, please link it on the PR so the checkers can use it.

Consulted: U2, P01, P04, P22, P27, P09, P10, P13, P12, P03, P06, P07, P05, P08, 