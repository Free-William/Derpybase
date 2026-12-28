# Private screen

Keeps private terms out of this public repository. The rules are rows ([`rows/rules.csv`](rows/rules.csv), PS1 to PS5):
the terms themselves live only in a private CSV (columns `id,pattern,reason`) that the environment variable
`DERPY_PRIVATE_SCREEN` names, kept on the team's boxes and, for CI, in the repository secret
`DERPY_PRIVATE_SCREEN_CSV`. They are never written into the repository, its tests, commits or pull requests.

```
DERPY_PRIVATE_SCREEN=/path/to/private-screen.csv python3 tools/private-screen/screen.py [--branches]
```

Every git-tracked text file (generated views, bundles and pages included) and, with `--branches`, every remote
branch name is scanned. A hit prints path, line and rule id only, so a CI log never repeats a term. The same file
feeds the history module's screen (`modules/history`, `rd('screen')`), so a re-import of the idea register holds any
record that matches, and the handover and process-log tests honour it too.

## Branch roots (PS6)

[`rows/roots.csv`](rows/roots.csv) names this repository's first commit. `roots.py` checks that a ref's history
starts there and nowhere else, and the `roots` workflow runs it on every push: a branch that fails is deleted and the
run fails. If that happens to you, clone the repository again and copy your changed files onto a fresh branch from
master.

## Branch sweep (PS7)

The `roots` workflow runs from the branch that was pushed, so a branch from another copy, whose tree may not hold
that workflow, can get past it. The `branch-sweep` workflow runs from master every five minutes (and on
**Run workflow**). It fetches every branch's commits without their files, and `sweep.py` lists each branch that
fails the PS6 check. The workflow then deletes those branches. The branches in
[`rows/protect.csv`](rows/protect.csv) (master) are never deleted. GitHub can start a scheduled run a few minutes
late.
