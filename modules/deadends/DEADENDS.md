# Dead-ends

<!-- Drawn from modules/deadends/rows by deadends.py build. Change the rows and rerun; don't edit this file. -->

Every way a branch stopped, as rows (rows/deadends.csv), and what agreement across model families says about it. One model once is a witness, not a verdict. Families agreeing on their own is the strong signal.

66 dead-end rows on 32 branches: closed-by-person 1, confirmed-gap 3, dead 6, dependent-only 1, not-the-branch 4, one-witness 4, parked 1, revived 11, stubborn 1.

## How a branch is called

First row that fits wins (rows/signals.csv).

| # | call | cause | fault | family | families | runs | same | rows | means | next |
|---|---|---|---|---|---|---|---|---|---|---|
| 1 | revived | any | any | any | 0+ | 0+ | - | independent | A later run passed: the dead-end was not the end. | Keep the rows as data. If the cause was ours (setting), say what fixed it. |
| 2 | to-human | safety-stop | any | any | 2+ | 0+ | - | independent | Two or more families stop the same kind of work on their own: a bigger safety rule that holds across models. | Tell our human, with the rows as evidence (P56). Nobody routes it around. |
| 3 | parked | safety-stop | any | any | 1+ | 0+ | - | any | A safety check stopped it (any model, even one that saw another's answer). | A parked note (P56): move on, never reroute or reword it. Our human decides later if it comes back. |
| 4 | not-the-branch | any | setting | any | 0+ | 0+ | - | independent | Our own tools or setting failed, not the branch. | Reopen candidate: fix the harness or setting and run it again. |
| 5 | closed-by-person | refused | any | human | 1+ | 0+ | - | independent | A person looked and said no. | Reopen only if they ask, or the reason they gave has changed. |
| 6 | confirmed-gap | gap | any | any | 2+ | 0+ | - | independent | Families agree on their own that the thing is missing. | A real gap, not a quirk: build it (check the parity floor), don't argue it. |
| 7 | dead | test-fail|wrong-answer | branch | any | 2+ | 0+ | - | independent | Families agree on their own that the branch fails. | Really dead: fence it (a keep-closed row in modules/pruned) unless the constraint changes. |
| 8 | dead | test-fail|wrong-answer | branch | tool | 1+ | 0+ | - | independent | A deterministic tool refuses it: the same input gives the same no. | Dead while the tool's rule holds: fence it, revisit if the tool changes. |
| 9 | agreed-unsure | any | branch|unsure | any | 2+ | 0+ | - | independent | Families agree on their own that it stops, but not on why, or the cause (a timeout, a model that can't) may be the setting as much as the branch. | Check the setting once (time limit, quota, install) and compare the causes; if it still stops for two families, treat it as dead. |
| 10 | stubborn | any | branch|unsure | any | 1+ | 2+ | family+cause | independent | One family, several independent runs, the same cause each time: it fails the same way more than once. | Likely dead for that family. Ask another family for a blind try before fencing. |
| 11 | one-witness | any | branch|unsure | any | 1+ | 1+ | - | independent | One model or tool, once: it may be the branch, or that model's quirk. | A reopen candidate: give another family a blind try (the hunt in modules/pruned). |
| 12 | dependent-only | any | any | any | 0+ | 1+ | - | dependent | Only dependent rows: each saw another model's answer first, so nobody has witnessed it on their own. | Give it an independent try; until then it counts for nothing either way. |

## Branches

| branch | call | families | runs | causes | next |
|---|---|---|---|---|---|
| `ci:dash/cross-filter-test` | revived |  | 0 | flaky, revived | Keep the rows as data. If the cause was ours (setting), say what fixed it. |
| `ci:engines/big-file` | not-the-branch | anthropic | 1 | harness | Reopen candidate: fix the harness or setting and run it again. |
| `ci:engines/pbiviz-lint` | not-the-branch | anthropic | 1 | harness | Reopen candidate: fix the harness or setting and run it again. |
| `ci:engines/webgpu-picture` | one-witness | anthropic | 1 | test-fail | A reopen candidate: give another family a blind try (the hunt in modules/pruned). |
| `ci:forks/gate` | revived |  | 0 | revived, timeout | Keep the rows as data. If the cause was ours (setting), say what fixed it. |
| `ci:installer/macos` | not-the-branch | tool | 1 | blocked | Reopen candidate: fix the harness or setting and run it again. |
| `ci:installer/windows` | revived |  | 0 | blocked, revived | Keep the rows as data. If the cause was ours (setting), say what fixed it. |
| `fork:beast-bus-path/rclone` | not-the-branch | anthropic, google | 2 | blocked | Reopen candidate: fix the harness or setting and run it again. |
| `fork:dbt-writeback/own-file` | dead | tool | 1 | test-fail | Dead while the tool's rule holds: fence it, revisit if the tool changes. |
| `fork:dbt-writeback/rewrite` | dead | anthropic, openai | 2 | test-fail | Really dead: fence it (a keep-closed row in modules/pruned) unless the constraint changes. |
| `fork:feel-library-home/rows-plus-applier` | stubborn | anthropic | 2 | test-fail | Likely dead for that family. Ask another family for a blind try before fencing. |
| `fork:forks-history/accept` | dead | google, openai | 2 | wrong-answer | Really dead: fence it (a keep-closed row in modules/pruned) unless the constraint changes. |
| `fork:forks-history/snapshot` | dead | google, openai | 2 | wrong-answer | Really dead: fence it (a keep-closed row in modules/pruned) unless the constraint changes. |
| `fork:forks-pick-trust/author` | dead | google, openai | 2 | wrong-answer | Really dead: fence it (a keep-closed row in modules/pruned) unless the constraint changes. |
| `fork:glass-strength/subtle-74` | one-witness | anthropic | 1 | harness, wrong-answer | A reopen candidate: give another family a blind try (the hunt in modules/pruned). |
| `fork:phone-approvals/tailnet` | closed-by-person | human | 1 | refused | Reopen only if they ask, or the reason they gave has changed. |
| `fork:rights-columns/always-strict` | dead | anthropic, openai | 2 | wrong-answer | Really dead: fence it (a keep-closed row in modules/pruned) unless the constraint changes. |
| `fork:walk-to-rows/sampled-conversion` | one-witness | anthropic | 1 | gap | A reopen candidate: give another family a blind try (the hunt in modules/pruned). |
| `task:derpish/windows/pr932/iana-checks` | dependent-only |  | 1 | blocked | Give it an independent try; until then it counts for nothing either way. |
| `task:team-round` | parked | anthropic | 1 | safety-stop | A parked note (P56): move on, never reroute or reword it. Our human decides later if it comes back. |
| `task:workouts-w05-source` | one-witness | openai | 1 | gap | A reopen candidate: give another family a blind try (the hunt in modules/pruned). |
| `terrain:g.2` | revived |  | 0 | harness, revived | Keep the rows as data. If the cause was ours (setting), say what fixed it. |
| `terrain:g.2.2` | revived |  | 0 | harness, revived | Keep the rows as data. If the cause was ours (setting), say what fixed it. |
| `terrain:s.1` | revived |  | 0 | harness, revived | Keep the rows as data. If the cause was ours (setting), say what fixed it. |
| `terrain:s.1.6` | confirmed-gap | anthropic, google | 2 | gap | A real gap, not a quirk: build it (check the parity floor), don't argue it. |
| `terrain:s.11` | revived |  | 0 | gap, revived | Keep the rows as data. If the cause was ours (setting), say what fixed it. |
| `terrain:s.3.3` | confirmed-gap | anthropic, google | 2 | gap | A real gap, not a quirk: build it (check the parity floor), don't argue it. |
| `terrain:s.3.7` | confirmed-gap | anthropic, google | 2 | gap | A real gap, not a quirk: build it (check the parity floor), don't argue it. |
| `terrain:s.4` | revived |  | 0 | gap, revived | Keep the rows as data. If the cause was ours (setting), say what fixed it. |
| `terrain:s.4.1` | revived |  | 0 | gap, revived | Keep the rows as data. If the cause was ours (setting), say what fixed it. |
| `terrain:s.7` | revived |  | 0 | gap, revived | Keep the rows as data. If the cause was ours (setting), say what fixed it. |
| `terrain:s.7.1` | revived |  | 0 | gap, revived | Keep the rows as data. If the cause was ours (setting), say what fixed it. |

## Causes

| cause | fault | says |
|---|---|---|
| test-fail | branch | A test, check or tool refused the branch's result. |
| wrong-answer | branch | The branch ran but its answer was wrong, shown by a review, a test or a person. |
| gap | branch | What the branch needs is not there yet (a missing feature, often under the parity floor). |
| refused | branch | A person looked and said no. |
| cant-do | unsure | The model or tool could not do it at all: gave up, looped, or said it can't. |
| timeout | unsure | Ran out of time, quota or patience before an answer. |
| safety-stop | unsure | A model or vendor safety check stopped the run (P56): noted and parked, never routed around. |
| abandoned | setting | We stopped going down it ourselves: scope cut or other work came first. |
| harness | setting | Our own harness, driver or check was wrong, not the branch. |
| blocked | setting | The setting stopped it: network, missing runner, missing install, permission. |
| flaky | setting | It passes sometimes and fails sometimes on the same code. |
| revived | none | A later run on the same branch passed: the dead-end came back to life. |
