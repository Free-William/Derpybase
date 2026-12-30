# Private screen

Keeps private terms out of this public repository. The rules are rows ([`rows/rules.csv`](rows/rules.csv), PS1 to PS5):
the terms themselves live only in a private CSV (columns `id,pattern,reason`) that the environment variable
`DERPY_PRIVATE_SCREEN` names, kept on the team's boxes and, for CI, in the repository secret
`DERPY_PRIVATE_SCREEN_CSV`. They are never written into the repository, its tests, commits or pull requests.

```
DERPY_PRIVATE_SCREEN=/path/to/private-screen.csv python3 tools/private-screen/screen.py [--branches]
```

Every git-tracked text file (generated views, bundles and pages included) and, with `--branches`, every remote
branch name is scanned. A matched path is redacted for every hit. A hit prints path, line and rule id only, so a CI log never repeats a term. The same file
feeds the history module's screen (`modules/history`, `rd('screen')`), so a re-import of the idea register holds any
record that matches, and the handover and process-log tests honour it too.

## Branch roots (PS6)

[`rows/roots.csv`](rows/roots.csv) names this repository's first commit, and
[`rows/replaced.csv`](rows/replaced.csv) lists commits that master no longer has. `roots.py` checks that a ref's
history starts at the first commit and holds none of the replaced ones. The check walks the full history of the ref. Replaced commits outside that history can be absent from the checkout. Shallow or unreadable histories stop verification with exit 2. The `roots` workflow runs it on every push.
An inconclusive check stops without deletion. A confirmed mismatch is deleted, unless it has an open pull request, and the run fails either way. To fix a branch,
start a fresh branch from master and cherry-pick only your own commits onto it. Merging master into it won't help,
because the old commits stay in the branch.

## Branch sweep (PS7)

The `roots` workflow runs from the branch that was pushed, so a branch whose tree lacks that workflow gets past
it. The `branch-sweep` workflow runs from master every five minutes (and on **Run workflow**). It fetches every
branch's commits without their files, and `sweep.py` lists each branch that fails the PS6 check. Branches without
an open pull request are deleted. Branches with one are named in the run summary, so the person's open work is never
closed. The branches in [`rows/protect.csv`](rows/protect.csv) (master) are never touched. GitHub can start a
scheduled run a few minutes late.
