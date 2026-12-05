# Round 4: what are we left to maintain? (written before any maintenance started)

Written on 4 December 2026 at about 20:55 UTC, and pushed before any maintainer started. Will's question: building is cheap now, so the real cost is what we're left to support. The enterprise apps these builds imitate took years to build and are hard to replicate and support. So this round scores the builds **on day 90, not day 1**.

Will added one more point: AI tends to build something close to an idealised data-driven app, unlike what real business processes generate. So the tickets include the messy kind of change. The question for each build is **whether it absorbs the mess as data, or forks into code**.

## The builds

There are five builds per target, all taken unchanged from rounds 2 and 3:

| Arm | From | What it is |
|---|---|---|
| plain | round 2 | plain prompt |
| told | round 2 | plain prompt plus the four guarantees, no engine |
| blend | round 2 | engine plus the guarantees, firmly told to build on it |
| prefer | round 3 | normal prompt plus "prefer DERPYBase" |
| light | round 3 | normal prompt plus "DERPYBase is available if useful". Sonnet (service desk) and Haiku (CRM) didn't use it; Opus (GRC) did |

## The tickets

There are 13 tickets per target, handled in order:
- **T1 to T8** were written by a fresh agent (Claude Opus) acting as an enterprise product owner. It knew nothing about DERPYBase or the builds. Each target gets the same mix: two new requirements, a policy change, a data model change, a messy bulk load (with the CSV inline), a bug report, a roles change and an audit or as-of request.
- **T9 to T12** were written by the same agent after Will's point: a one-off exception, a rule that differs by region or business unit, a legacy field that two teams used for two things, and a carve-out or emergency path that skips a step.
- **T13 is ours.** A feed silently overwrites a person's correction. It targets the gap round 3 found in the engine. That bias is disclosed in its file.

All of them are in [`tickets/`](tickets/), word for word.

## The maintainers

Each build goes to a fresh agent that didn't build it, on a different model from its builder. Its brief, word for word, is in [`briefs/maintainer.md`](briefs/maintainer.md). It's the same brief for every arm and never mentions DERPYBase.

| Target | Builder model | Maintainer model | Scorer model |
|---|---|---|---|
| Service desk | Sonnet 5.5 | Opus 5.5 | Sonnet 5.5 |
| CRM | Haiku 5.5 | Sonnet 5.5 | Opus 5.5 |
| GRC | Opus 5.5 | Haiku 5.5 | Sonnet 5.5 |

The maintainer works in a git repository and commits once per ticket, logging its status and times.

## What is measured

**From git and the logs, by us:**
- each ticket's status as the maintainer reported it, and its minutes;
- the files and lines changed per ticket, split into **rows** (data and rule CSVs) and **code** (HTML, JS, Python), which is the "absorbed as data or forked into code" measure;
- tests deleted or weakened;
- tokens and tool calls per build, as totals (the harness doesn't split them per ticket).

**Regressions, by us:** each build's own day-1 `test.js`, run against its day-90 app. Some tickets change behaviour on purpose, so a failure is read against the tickets before it's called a regression.

**By a blind scorer** on a different model, given the five day-90 apps as V to Z, with no git history:
- each ticket's acceptance criteria, scored 1, ½ or 0 and tried in the running app where possible;
- the same domain checks (D1 to D6) and guarantee checks (G1 to G4) as rounds 2 and 3, re-scored on day 90 and compared with day 1. **Did the guarantees survive?**

Losses get reported. One maintainer per build, all Claude; the cross-family ask goes to Habitat.

## Predictions, written down now
- Builds on DERPYBase (blend, prefer, GRC light) land at least as many tickets. A larger share of their changes is rows rather than code, especially T6, T7, T9 and T10, the rule and threshold changes.
- T13 is easiest where the store already tracks source per value. On the engine builds it needs one engine change, made once.
- Day-1 guarantees decay in the hand-built told builds as tickets add code paths around them, and hold in the engine builds.
- The as-of tickets (T8) are nearly free on the engine builds and costly on plain builds.
