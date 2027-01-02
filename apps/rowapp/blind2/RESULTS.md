# Blind blends, round 2: results

**3 December 2026.** Ten blind builds on four targets, each scored by a model that didn't build it, against checks written by a third agent that knew nothing about DERPYBase. The protocol, checks and briefs were [pushed before any builder started](SCORING.md) (commit `59001fc`, 19:42 UTC). Round 1 is in [`../baseline/RESULTS.md`](../baseline/RESULTS.md).

> **Round 4 is in [`round4/RESULTS.md`](round4/RESULTS.md).** It scored the builds on "day 90", after fresh maintainers worked 13 change tickets each. Every arm landed nearly all tickets with Opus or Sonnet maintaining. The engine builds kept the most domain rules, and the guarantees held where built in. Haiku landed 6 to 9 tickets on the engine builds against 12 on the plain app, but the plain app's tickets sat on a broken audit trail and missing separation of duties.
>
> **Round 3 is in [`round3/RESULTS.md`](round3/RESULTS.md).** It gave a normal prompt plus "use DERPYBase" in four wordings. "Prefer it" was enough to get about three times the plain prompt's domain rules. A light "it's there if useful" was used by Opus but skipped by Sonnet and Haiku. Builds that weren't told the guarantees got 3 of 4, because the engine still doesn't hold cross-batch conflicts on its own.

## The short answer

**The blend was the only arm that got both halves.** In all four targets it enforced the store's guarantees and more of the domain's own rules than any other arm. Building by hand, you got one half or the other:

- **Plain prompts got neither.** Their domain rules averaged 1.1 of 6 and their guarantees 0.5 of 4.
- **Told builds got the guarantees and dropped the domain.** Builders given the four guarantees as requirements, with no engine, built all four every time. Every one of them then scored **0 of 6** on the domain rules. The guarantees took the whole effort.
- **Blends got both.** Domain rules averaged 3.25 of 6 and guarantees 3.9 of 4.

**The code-size claim did not hold up in this round.** In round 1 the blends took about 40% of the plain builds' code. In round 2 the plain builders stopped after 4 to 10 minutes of a 30 to 45 minute budget. They built small apps (134 to 525 lines), so the blends (313 to 405 lines of screens, plus rule rows) were *larger*. Read honestly, this round shows **more rules for the code** written, not less code.

## Scores

D = the six domain checks, written blind ([SCORING.md](SCORING.md)). G = our four guarantee checks. Both are reported separately and never added together. Each build was scored by trying the bad action in the running app where possible; the evidence for every cell is in [`scores/`](scores/).

| Target | Builder | Scorer | Plain: D / G | Told: D / G | Blend: D / G |
|---|---|---|---|---|---|
| IT service desk | Sonnet 5.5 | Opus 5.5 | 0.5 / 0.5 | 0 / 4 | **4 / 3.5** |
| Sales CRM | Haiku 5.5 | Sonnet 5.5 | 1.5 / 1 | 0 / 4 | **1.5 / 4** |
| GRC | Opus 5.5 | Sonnet 5.5 | 1 / 0 | 0 / 4 | **4.5 / 4** |
| Work tracking | Opus 5.5 (blend); round 1 plain, model not recorded | Sonnet 5.5 | 1.5 / 0.5 | not run | **3 / 4** |

### Size, time and look

Lines are non-blank, counted by [`count_lines.py`](count_lines.py). Tests, sample-data generators and data rows are left out. For a blend, "screens" is its `app/` folder. "Rules" is its pack CSVs other than `rows.csv`. "Engine" is lines added or removed against the template engine it started from. Look and feel is the scorer's 1 to 5, rated against the other builds of the same target.

| Build | Code | Builder's time | Own tests | Look |
|---|---|---|---|---|
| Service desk, plain | 134 (14 KB) | about 8 min | 22 asserts | 3 |
| Service desk, told | 204 (23 KB) | about 10 min | 14 / 14 | 2 |
| Service desk, blend | 405 screens + 151 rules + 68 engine | about 40 min | 92 / 92 | **5** |
| CRM, plain | 525 (28 KB) | about 4 min | 13 / 13 | 3 |
| CRM, told | 697 (42 KB) | about 2 to 6 min | 8 / 8 | 3 |
| CRM, blend | 340 screens + 80 rules + 37 engine | about 8 min | 46 / 46 | **4** |
| GRC, plain | 470 (40 KB) | about 4 min | 16 / 16 (once 13 / 16) | 4 |
| GRC, told | 403 (32 KB) | about 4 min | 15 / 15 | 3 |
| GRC, blend | 369 screens + 171 rules + 107 engine | about 13 min | 76 / 76 | 4 |
| Work tracking, plain (round 1) | 1,305 (127 KB) | 30 to 45 min | 44 / 44 | **5** |
| Work tracking, blend | 313 screens + 87 rules + 83 engine | about 9 min | 58 / 58 | 3 |

## What each target showed

**Service desk.** The blend refused or held most of the change and incident rules with a reason. The scorer then found four real gaps by trying them:
- a change approved at Low risk could be raised to High and implemented on one approval;
- resolution notes could be blanked after resolving;
- a change could be implemented after its window closed;
- any free-text hold reason was accepted.

It also scored ½ on G1, because status, risk, assignee and windows take the last write rather than being held. The plain build enforced its state rule only by hiding buttons.

**CRM (Haiku).** This was the weakest blend on domain rules. It tied the plain build at 1.5, and neither built leads, quotes or permissions. The blend did hold a lost deal with no reason, and a big deal signed off by its own rep. The told build had all four guarantees but no domain rule at all: the same account saved twice with no warning.

**GRC (Opus).** This was the clearest result. The blend held D1 to D4 with reasons, including through its import path:
- risk acceptance needs an approver other than the owner;
- a passed test needs evidence, and a tester who isn't the control owner;
- a failed test raises an issue;
- an issue can't be closed by the person who fixed it.

It missed exceptions with expiry dates, and a mapped control could be retired. The plain build had the richest GRC screens and no guards.

**Work tracking.** This was a loss on looks and features. The round 1 plain build is far richer: drag and drop, JQL, backlog, roadmap, reports. The scorer gave it 5 against the blend's 3. The blend won on rules (3 against 1.5) and guarantees (4 against 0.5).

## What this means for the thesis

- **The store's value isn't that nobody thinks of the guarantees.** Told builders built all four, every time, in a few minutes. The value is that **with the store underneath, the guarantees cost nothing, so the effort goes to the domain.** Without it, the guarantees ate the whole effort: 0 of 6 domain rules in every told build.
- **Rules as rows get enforced on every path.** The scorers' most common finding in the hand-built apps was a rule enforced only by hiding a button, or by a dropdown, while the same change went through another way. In the blends, the gate sat under every path, import included. The gaps the scorers found in the blends were mostly rules nobody had written, such as no guard on editing resolution notes after resolving, rather than a written rule being bypassed.
- **Code size depends on how hard the plain builder tries.** It isn't a stable result yet. Round 1's plain builders used their full budget and wrote 900 to 1,400 lines. Round 2's stopped early. A fair code comparison needs builders held to the same time, or the same feature list.

## What is still weak (said plainly)

- **Every builder and scorer is Claude.** Three models, one family. The Habitat ask for Codex and Argon to re-score the ten builds, and to build one blind target of their own, is drafted and waiting for Will's go.
- **The scorers could probably tell which build was the blend** from its folder layout, even under the anonymous names. The blend builds carry a `python3 build.py` step and a `pack/` of rule rows, and one later build calls itself "Derpy CRM". So the scoring was not fully blind.
- **The blend got an example and the others didn't.** The blend arm got a worked example of rules in rows (finance close). The told arm got no example of anything. Some of the blend's domain lead may come from seeing what a rules file looks like, not from the engine itself. A told-with-example arm would separate the two. The blend builders also used 2 to 5 times as long as the plain and told builders (8 to 40 minutes against 2 to 10, table above). The briefs gave every arm the same budget, but the plain builders stopped early. More time, plus a full template, is a confound we did not control, and we are not rerunning the round to remove it.
- **There was one build per arm per target.** A single unlucky build can swing a row.
- **The builders' times are self-reported.** Two builders said the machine clock looked unreliable.
- **Work tracking compares across rounds.** Its plain build is round 1's, by a model that wasn't recorded, built with a full budget.

## Engine changes the blends needed

Every blend independently made the same first change. The engine held two sources disagreeing only *within one batch*, so a later batch from another source silently replaced the value. All four builders added a cross-batch conflict hold and a way for a person to resolve it. That's now the top of the engine's to-do list. The full lists are in each build's `CHANGES.txt`:
- [service desk](builds/service-desk-blend/CHANGES.txt)
- [CRM](builds/crm-blend/CHANGES.txt)
- [GRC](builds/grc-blend/CHANGES.txt)
- [work tracking](builds/work-tracking-blend/CHANGES.txt)

## Where everything is

- [`SCORING.md`](SCORING.md): the protocol and checks, pushed before any build.
- [`briefs/`](briefs/): every builder's and scorer's brief, word for word, plus the script that made them.
- [`builds/`](builds/): all ten builds. Each runs with `node test.js`; a blend rebuilds first.
- [`scores/`](scores/): each scorer's full tables with evidence, their probe scripts, and the key from X, Y and Z to the arms.
