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
