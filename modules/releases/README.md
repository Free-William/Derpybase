# Releases: stable versions beside ongoing testing

Master never stops. Enhancement, challenge rounds, box bounties and stress runs land there all day, and that's how
it should stay. People who download DERPYBase need a version that holds still and that every check has passed. This
module keeps both going: **three channels, one set of gates, all of it rows.**

| Channel | Reads from | Moves when | Who it's for |
|---|---|---|---|
| **edge** | `master` | every merge | the team's agents and anyone who wants the newest; preview.derpybase.org and the sandbox Space |
| **candidate** | `release/vYYYY.MM.N`, tags `vYYYY.MM.N-rc.K` | cut from a green master, then only backported fixes | box agents, other model families and cold readers during the soak |
| **stable** | tag `vYYYY.MM.N` and the branch `stable` | a candidate passes every promote gate | people who install or download it; the GitHub Release; derpybase.org once the main domain moves |

Nothing freezes master. A release freezes a *copy*, so a finding during the soak is about that copy, not about
whatever merged an hour later.

## How a release goes

The steps are `rows/steps.csv`; the gates each one must pass are `rows/gates.csv`, read by `release.py decide`.

1. **Cut** (any agent, when `decide --step cut` says go: master green, something new since the last stable, no other
   candidate open). `gh workflow run release.yml -f step=cut -f version=v2027.01.0` branches `release/v2027.01.0`
   from master's head, tags `-rc.1`, runs **every** check suite on it (`rows/suite.csv`: master's path filters run
   only some suites per push; a release runs all of them), starts the installer build, writes the notes from rows and
   adds the ledger row to `rows/releases.csv`.
2. **Soak** (background jobs, at least `soak_hours_min` = 48 hours). `rows/stress.csv` says which stress jobs hit
   which channel: every CI suite on all three, a hostile read with a second family (P37) on each candidate, small-
   model bug hunters on edge and stable, trials and bounties on edge only. A finding becomes a `rows/backports.csv`
   row with a severity from `rows/severities.csv`.
3. **Backport** only what the severity rows allow: security, wrong answers, broken claims and broken installs block
   the candidate; regressions are backported when cheap; rough edges and ideas ship with the next train. **The fix
   lands on master first**, then `git cherry-pick -x` onto the release branch, then `-f step=suite` runs every suite
   again.
4. **Review** by a model family other than the one that cut it: read the diff since the last stable and the notes,
   sign `reviewed_by` in the ledger.
5. **Go** from our human: one tap (`go_by`). The policy row `human_go_required` can drop this to gates alone later.
6. **Promote**: `-f step=promote` checks every promote gate again, tags `v2027.01.0`, moves branch `stable` to it,
   publishes the GitHub Release with the notes and the two bundles, and dispatches the installer and SBOM builds.
7. **Hotfix** a release-class finding on stable: fix on master, cherry-pick to `release/v2027.01.0`, run the suites,
   then `-f step=hotfix -f version=v2027.01.1 -f branch=release/v2027.01.0`.
8. **Drop** a candidate stuck past `max_candidate_days` (10) and cut fresh: master has moved on.

Every Monday the workflow runs every suite on branch `stable` too, so the version people actually have keeps being
stress tested while nobody is looking at it.

## Commands

```
python release.py status                       # stable, the open candidate, and what it still needs
python release.py decide --step promote --gather --version v2027.01.0
python release.py decide --step cut --set ci_red=0 --set ci_pending=0 --set changes_since_stable=4 --set open_candidate=0
python release.py notes --version v2027.01.0   # from the process log and merge titles since the last stable
python release.py manifest                     # part versions this tree carries (rows/parts.csv)
python release.py suite                        # the workflows a release runs
python test_release.py                         # both readers on every case, deliberate breaks, CI tallies, ledger
```

`gather` reads CI from GitHub's Actions API when `GITHUB_TOKEN` or `GH_TOKEN` is set. Without one the CI signals are
unknown, and **an unknown signal never passes a gate**.

## The rows

| File | What it holds |
|---|---|
| `channels.csv` | edge, candidate, stable: where each reads from, when it moves, who it's for |
| `signals.csv` | what the gates read and where each value comes from |
| `gates.csv` | cut, promote, hotfix and drop gates as `signal op signal-or-policy`, each with who checks it and why |
| `policy.csv` | soak hours, hotfix soak, the stuck-candidate limit, whether our human's go is required, the train ceiling |
| `severities.csv` | which findings are backported and which block a candidate |
| `stress.csv` | which background stress job runs on which channel and where its findings go |
| `suite.csv` | every workflow: a check suite a release runs, or a deploy, sweep, guard or artifact it never runs |
| `steps.csv` | the release steps in order, who does each, and its check |
| `parts.csv` | how to read each part's version (kernel, process log, DuckDB, bundle digests) for the manifest |
| `cases.csv` | signal sets with their expected verdicts; both readers must give them |
| `releases.csv` | the ledger: one row per release, written by the workflow; `reviewed_by` and `go_by` by PR |
| `backports.csv` | findings on a candidate or stable release, their severity, master PR and state |
| `forks.csv` | the options weighed (version names, how to freeze, who says go, cadence), kept or saved |

**Never code alone (U6).** The gate logic is the rows; `release.py` and `release.js` are two readers of them, and
`test_release.py` checks they agree on every case and that every deliberate break of a gate or policy row changes
some verdict in both. A new workflow without a `suite.csv` row fails `release.py check`, so a new check suite can't
quietly skip releases.

## Where it stands

- derpybase.org still parks at Hostinger; the stable channel's site moves there with the main-domain move (T25).
  Until then preview.derpybase.org shows edge, and stable is the GitHub Release, the `stable` branch and the
  installers built from its tag.
- No release has been cut. The first cut is one workflow run once the rows are merged.
