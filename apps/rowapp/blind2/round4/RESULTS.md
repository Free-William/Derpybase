# Blind blends, round 4: what are we left to maintain on day 90?

**5 December 2026.** Fifteen builds from rounds 2 and 3 (five arms, three targets) each went to a fresh maintainer on a different model from its builder. Each maintainer worked through 13 realistic change tickets, including four messy business-process ones and our own T13. Then a blind scorer on a third model tried each day-90 app against the tickets and against the same domain and guarantee checks as rounds 2 and 3. The protocol, tickets, briefs and predictions were [pushed before any maintainer started](SCORING.md) (commit `6a24860`).

## The short answer

- **Every arm absorbed the tickets, except where a small model met the engine.** With Opus and Sonnet as maintainers, all five arms landed 12.5 or 13 of 13 tickets. With Haiku maintaining GRC, the single-file plain app landed 12, while the three builds on DERPYBase landed 6 to 9. The Haiku maintainers of those builds stopped, declined or left tickets partial, each time saying why, and broke nothing ([honest stops](#haikus-missing-tickets-were-honest-stops)). **That's a cost to learn the engine:** on the weakest model, its build step and multi-file pack were harder to pick up than one HTML file.
- **But the plain app's extra tickets sit on a weaker app.** Its tickets passed their own acceptance tests, while the app around them didn't hold. Its audit trail records every risk, test and correction change as one hard-coded user ("j.analyst"), not the person who made it. A risk can be accepted with no rationale or approver, and a control owner can test their own control. Anyone can create an auto-approved 18-month "legacy mainframe" exception on any policy. It scored 2.5 of 6 domain checks and 2 of 4 guarantees. The engine build it out-ticketed scored 4.5 and 4, with source, time and as-of on every value. See [what the extra tickets were built on](#what-the-extra-tickets-were-built-on).
- **The engine builds ended day 90 with the most domain rules.** Blend and prefer averaged 4.0 of 6 domain checks, against 3.0 for plain and 2.2 for told. The service desk blend and prefer both reached 5.5 of 6.
- **The guarantees survived where they were built in.** Told and blend kept 4 of 4 in all three targets. Prefer kept the 3 of 4 it started with: it still lacked the cross-batch conflict hold. Plain and the hand-built light apps stayed at 2 to 2.5.
- **Rule changes went into rows.** On the four rule and threshold tickets (T6, T7, T9, T10), the engine builds changed mostly rule rows. The hand-built apps changed only code. But total lines changed were not consistently smaller on the engine builds.

## Scores on day 90

Tk = tickets landed, of 13. D = domain checks, of 6. G = guarantee checks, of 4. The three are reported separately and never added. Every cell, with its evidence, is in [`scores/`](scores/).

| Target (maintainer / scorer) | plain | told | blend | prefer | light |
|---|---|---|---|---|---|
| Service desk (Opus / Sonnet) | 12.5 · 3.5 · 2.5 | 13 · 2.5 · 4 | **13 · 5.5 · 4** | 13 · 5.5 · 3 | 12.5 · 4 · 2.5 (hand-built) |
| CRM (Sonnet / Opus) | 12.5 · 3 · 2 | 12.5 · 2 · 4 | 13 · 2 · 4 | 13 · 2.5 · 3 | 12.5 · 3 · 2 (hand-built) |
| GRC (Haiku / Sonnet) | **12 · 2.5 · 2** | 8.5 · 2 · 4 | 7 · 4.5 · 4 | 6 · 4 · 3 | 9 · 4.5 · 3 (on DERPYBase) |
| **Average** | 12.3 · 3.0 · 2.2 | 11.3 · 2.2 · 4.0 | 11.0 · 4.0 · 4.0 | 10.7 · 4.0 · 3.0 | 11.3 · 3.8 · 2.5 |

"Light" means a different thing per target. In round 3, the service desk and CRM light builders didn't use DERPYBase, and the GRC one did.

### Day 1 against day 90

The day-1 scores come from rounds 2 and 3, by different scorers, so treat small moves as noise. Round 3's anchor showed scorers differing by up to 1.5 domain points.

| Arm | Domain, day 1 → day 90 | Guarantees, day 1 → day 90 |
|---|---|---|
| plain | 1.0 → 3.0 | 0.5 → 2.2 |
| told | 0 → 2.2 | 4 → 4.0 |
| blend | 3.3 → 4.0 | 3.8 → 4.0 |
| prefer | 3.2 → 4.0 | 3.0 → 3.0 |

Every arm gained domain rules, because the tickets asked for them. The hand-built apps gained the most, from the lowest start. **Nobody's guarantees decayed.** We predicted the told builds would lose theirs as tickets added code paths around them. They didn't.

## Where the changes went

Lines added plus removed, from each maintainer's per-ticket commits ([`measure.py`](measure.py), raw numbers in [`measure.json`](measure.json)). Rules are pack CSVs other than `rows.csv`. Tests are left out of the totals.

| Build | Rules | Data | Code | Engine | Rule tickets T6/T7/T9/T10: rules · code |
|---|---|---|---|---|---|
| Service desk, plain | | | 828 | | 0 · 195 |
| Service desk, told | | | 659 | | 0 · 170 |
| Service desk, blend | 433 | 93 | 396 | 228 | 118 · 73 |
| Service desk, prefer | 344 | 572 | 434 | 137 | 57 · 94 |
| Service desk, light | | | 565 | | 0 · 126 |
| CRM, plain | | | 1,347 | | 0 · 214 |
| CRM, told | | | 1,293 | | 0 · 211 |
| CRM, blend | 158 | 112 | 601 | 41 | 17 · 96 |
| CRM, prefer | 248 | 110 | 524 | 26 | 128 · 96 |
| CRM, light | | | 1,254 | | 0 · 185 |
| GRC, plain | | | 717 | | 0 · 231 |
| GRC, told | | | 467 | | 0 · 164 |
| GRC, blend | 106 | | 57 | | 67 · 17 |
| GRC, prefer | 54 | | 148 | | 21 · 6 |
| GRC, light | 240 | | 469 | 12 | 98 · 47 |

- **On the CRM, the engine builds changed about half the code of the hand-built ones** (601 and 524 lines, against 1,254 to 1,347), and landed as many tickets.
- **On the service desk, the totals came out even.** The blend changed 396 lines of code against plain's 828, but added 433 rule lines and 228 engine lines. The prefer build loaded the T5 spreadsheet as 572 lines of data rows.
- **On GRC, the engine builds' small totals mostly mean less work done,** not cheaper work.
- **Two engine features were missing, and maintainers added them independently.** The service desk prefer and CRM prefer maintainers each added effective dates to rules ("from 1 July, the cap is 6 months"). The CRM prefer maintainer also found that an unquoted comma in `rules.csv` silently turned a guard into a path. That fragility is a real supportability cost of rules in rows.

## What the extra tickets were built on

We set out to gather data on where this approach pays off, not to win every row. A ticket count alone misses what DERPYBase is for: discipline and long-term data curation. So we also checked whether the hand-built apps' tickets landed by cutting corners that the engine builds didn't cut. From the scorers' own probes:

- **Guarantees built per ticket, for one path only.** In every plain app, the conflict hold built for T13 covered only the feed that T13 named. In the service desk, a second feed silently overwrote the first. In the CRM, every write other than the enrichment feed overwrites. In GRC, seeded owners weren't marked as hand-entered, so the HR feed overwrote them. On the engine builds the gate sits under every path, imports included. That's why blend scored 4 of 4 on G1 to G4 in all three targets, and plain 2 to 2.5.
- **Rules enforced in one function, not under it.** In the service desk plain app, the screen followed the status workflow, but a direct call took a New incident straight to Closed. Access control was only in the page.
- **The GRC plain app's audit trail names the wrong person.** Risk history, test corrections and the audit trail all record "j.analyst", whoever acted. Its as-of report (T8) and its corrections ticket passed, but the trail under them isn't trustworthy.
- **The domain rules that make a GRC tool a GRC tool weren't there.** Separation of duties on testing and a rationale for accepting a risk were missing. The engine builds kept both, from day 1 through day 90.

**How to read the GRC row, then:** Haiku landed more tickets on a single HTML file, which is a real cost-to-learn finding. But the engine builds' smaller ticket count sits on data that stayed curated, and the plain app's larger count sits on data that didn't. Both facts belong in the result. Neither cancels the other.

### Haiku's missing tickets were honest stops

We checked each GRC maintainer's log against the blind scores. On the three DERPYBase builds, Haiku's unlanded tickets were stops it explained, not silent breakage:
- **It declined with a stated reason.** It declined T5 (auditor access) on all three, because the page has no login, so a read-only role "cannot be enforced in the page". On prefer it declined T10, because no control carries a SOX or business-unit tag, so "no control would ever take the new path". It declined T13 because the app has no HR feed to hold. On blend it left T1 and T2 at partial, naming the engine step each one lacked.
- **It under-claimed rather than over-claimed.** The scorer gave full marks to tickets Haiku had marked partial: two on blend, two on prefer and three on light. The told build's Haiku did the opposite, and called four tickets done that the scorer marked ½.
- **It broke nothing it touched.** The day-1 suites still pass on day 90: blend 76 of 76, prefer 74 of 74. Every guarantee each build started with was still there. The plain app's day-1 suite fails 4 of 16.
- **But prefer's own day-90 suite was not clean, and one of its tickets was only for show.** Its own tests passed 113 of 114: the as-of report "as of today shows the new owner" fails, because the default date is frozen ([scores](scores/grc/SCORES.md)). Its T1 loader, `load_controls.py`, validates the spreadsheet and prints the result, but it isn't wired into the app or the store, so no control from the file reaches the app; the scorer gave T1 ½. Its tests check the loader, not the app.

The plain app's Haiku was honest too. It wrote down that it recorded every tester as "j.analyst" because "the app has no user model yet", and that its roles are "UI controls, not a security boundary". The difference is what each did at a gap. On the plain app it built around the gap and noted it. On the engine builds it stopped at the gap and said why. A stronger maintainer might have added the missing SOX tag or feed and carried on. But a smaller model stopping honestly, with the store's guarantees intact, isn't a failure. It's the guardrails working.

**The engine builds have weaknesses of their own:**
- three GRC engine builds froze "today" at their build date;
- in all three, an approved exception's expiry could be moved with no re-approval;
- one (prefer) let a feed overwrite a person's value, because its maintainer declined T13.

## The messy tickets

T9 to T12 were the business-process tickets: a one-off exception, a rule that differs by region, a legacy field used two ways, and an emergency path that skips a step.

- **They landed about as well as the clean ones.** With Opus and Sonnet maintaining, nearly every one scored 1 in every arm.
- **The one-off exception (T9) beat everyone on GRC: ½ in all five apps.** Each one either let other long exceptions through or didn't schedule the quarterly checks. A one-off is exactly what rules in rows don't express on their own. Every GRC maintainer bolted it on.
- **The premises often didn't match the app.** Tickets described fields or states some builds didn't have, such as an "Inactive" status in a GRC build that never had one. Maintainers had to decide what the ticket meant. Real tickets are like that too.

## Effort

[`effort.csv`](effort.csv) has tool calls, output tokens and minutes per maintainer. Within each target, the arms used similar effort. Engine builds took somewhat more on the service desk (about 300,000 output tokens against 200,000). They took the same on the CRM. On GRC, the blend and prefer builds took fewer tokens (277,000 and 209,000 against 398,000 and 546,000), and did less. The GRC light build, on DERPYBase, took the most tool calls of any maintainer in the round (155, against 92 to 114 for the other GRC builds) and 335,000 tokens, for 9 tickets.

## Predictions, checked

| Written before maintenance | What happened |
|---|---|
| Builds on DERPYBase land at least as many tickets | **Wrong on GRC** (Haiku: 6 to 9 against plain's 12). True on the other two targets, by half a ticket. |
| More of their changes go into rows, especially T6, T7, T9 and T10 | **Right.** The hand-built apps changed no rows at all. |
| T13 is easiest where the store tracks source per value | **Mostly wrong.** Every hand-built app also landed T13, in 15 to 190 lines. The GRC prefer maintainer declined T13, and its app silently lets the feed overwrite a person's owner (0). |
| Told builds' guarantees decay | **Wrong.** All held 4 of 4. |
| As-of (T8) is nearly free on engine builds, costly on plain | **Wrong.** Every app scored 1 on T8 except the service desk light one (½, history lost on reload). Each took 20 to 110 lines of code. |

## What this means for the thesis

- **Day 90 doesn't punish hand-built apps the way we expected,** if you count tickets. A capable maintainer extended a single-file app about as easily as an engine build. The engine builds' lead at day 90 is in what the tickets were built on: domain rules and guarantees enforced on every path, not just the one a ticket named. Tickets landed and lines saved weren't where the lead showed.
- **Hand-built apps redevelop the same things every time.** Each of the plain, told and hand-built light apps built its own conflict hold for T13 and its own history for T8, in 15 to 190 lines per app, and usually only for the path the ticket named. When a rule needed an effective date, two engine maintainers added it independently, but added once to the engine it would serve every app. That's the purpose this tests against: tools that are free, effective, easy to use and drama-free, so nobody keeps rebuilding the same things. Speed is a bonus.
- **The engine has a learning cost, and a small model pays it.** Haiku did well on one HTML file and poorly on the engine builds. Round 3 found the same friction from the other side: light-mention builders skipped DERPYBase because of the CSV pack and build step. **Making the pack-and-build step cheaper is now the top product finding.** It matters both for adoption and for who can maintain the result.
- **The engine should carry what every maintainer rebuilt.** That means a real clock: three GRC engine builds read "today" from `app.csv` and froze. It also means effective-dated rules, a cross-batch conflict hold, and a stricter CSV parse that rejects a guard which reads as a path.

## Limits

- **One maintainer per build, and every agent is Claude.** The Codex and Argon ask from Habitat post 500 still stands.
- **Model and target are tied together.** Haiku maintained only GRC, so "Haiku struggles with the engine" and "GRC tickets were harder" can't be separated.
- **The GRC plain maintainer was paused by a rate limit** and resumed later. Its log says about 61 minutes of work.
- **Day-1 tests against day-90 apps were hard to read.** Many tickets change seed data or behaviour on purpose. For example, the service desk plain app's first day-1 check counts sample tickets. So the regression evidence here is the scorers' probes, not the old suites. The run is reproducible with [`day1_tests.py`](day1_tests.py).
- **Three of the maintainers' own checks were hollow.** In the GRC plain, CRM blend and CRM prefer apps, one check each ended in `|| true`, so it could never fail. On 2026-12-26 (audit 3) each became a real assertion and was rerun: GRC plain 29 of 29, CRM prefer T4 20 of 20, CRM blend maintenance checks 207 of 208. The one CRM blend failure ("as of today it shows the new values") fails the same way without the change.
- **`day1_tests.py` only runs on the original machine.** It reads the day-90 apps from `/home/user/maint` and the day-1 builds from `/home/user/blind` and `/home/user/blind3`, not from this folder, so it can't be rerun from the repository as it stands.
- **The comparison was not even, and the scorers could probably tell the arms apart.** This round inherits round 2's set-up: the blend arm started from a full worked template (a finance-close app, its pack, tests and the engine, [`../briefs/make_briefs.py`](../briefs/make_briefs.py)) and its builders spent 2 to 5 times as long as the plain ones. The day-90 engine apps also show their origin to a "blind" scorer: a `python3 build.py` step, a `pack/` of rule rows, and in one case the name "Derpy CRM". We are not rerunning it; read the arm differences as leanings from an uneven, partly unblinded set-up.
- **Maintainers' statuses didn't always match the scorers'.** Several plain maintainers reported T8 as partial, and the scorers gave it 1. The table uses the scorers'.

## Where everything is

- [`SCORING.md`](SCORING.md): protocol and predictions, pushed first.
- [`tickets/`](tickets/): all tickets, word for word.
- [`briefs/`](briefs/): the maintainer and scorer briefs.
- [`maint/`](maint/): every day-90 app, with its maintainer's `LOG.md` and its per-ticket commit history in `HISTORY.txt`.
- [`scores/`](scores/): each scorer's tables with evidence, their probes, and the key from V to Z.
