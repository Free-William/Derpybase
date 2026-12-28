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

When a record has to leave the history log for privacy, it is listed in
[`modules/history/rows/redactions.csv`](../../modules/history/rows/redactions.csv), the one exception to the log's
append-only check (H1).

## Old history guard (PS6)

On 2026-12-28 the repository's history was rewritten. [`rows/roots.csv`](rows/roots.csv) names the first commit of
the current history and of the retired one. `roots.py` checks a ref against them, and the `old-history` workflow
runs it on every push: a branch built on the retired history is deleted at once and the run fails. If that happens
to you, clone the repository again and copy your changed files onto a fresh branch from master.

## Branch sweep (PS7)

The `old-history` workflow runs from the branch that was pushed, so a branch pushed from an old clone, whose tree
has no such workflow, gets past it. The `branch-sweep` workflow runs from master every five minutes (and on
**Run workflow**). It fetches every branch's commits without their files, and `sweep.py` lists each branch whose
history fails the PS6 check. The workflow then deletes those branches. The branches in
[`rows/protect.csv`](rows/protect.csv) (master) are never deleted. GitHub can start a scheduled run a few minutes
late.

