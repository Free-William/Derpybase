# What it would cost to have DERPYBase built

*Round 2 (19 December 2026), which also asks what it's worth and what it could save, is [doc 34](34-cost-worth-savings.md).*

DERPYBase is free. This page answers a different question: if a company were asked to build what is here, at the maturity it really has, what would they quote, how long would it take, and how would that project usually go? The work behind it is in [`cost-estimate/`](cost-estimate/), and the visual version is [`cost-estimate/report.html`](cost-estimate/report.html).

## The answer

| | Low | Likely | High |
|---|---|---|---|
| Person-months (three estimators) | 124 to 270 | **219 to 320** | 417 to 525 |
| Calendar months | 12 to 17 | **18 to 22** | 30 |
| Peak team | | 14 to 20 | |
| US boutique quote | $3.0M to $6.5M | **$6.1M to $9.5M** | $13.3M to $23.1M |
| Offshore | $0.7M to $1.3M | $2.0M to $2.4M | $4.8M to $5.9M |
| Big-4 or large SI | $6.0M to $10.4M | $13.7M to $18.3M | $30.1M to $46.9M |
| Chance of full scope on time | | 15% to 28% | |

The likely outcome is "challenged": the core gets delivered and the breadth (hybrids, themes and sound, plugins, VM fleet, media) is cut or late. After typical overruns, the boutique route's expected cost is $7.8M to $13.7M. A government-style bid (labor categories at GSA-like rates) lands at $8.1M / $12.9M / $24M, the generic answer anyone would get.

## How it was estimated

1. A scoping agent read master plus twelve open branches and wrote [a neutral spec](cost-estimate/spec.md): no product name, no mention of AI, no dates, maturity graded per package from STATUS.md. No package is called production-grade.
2. Three fresh-context estimators on different models read only that spec: [bottom-up per package](cost-estimate/est-bottomup.md) (Opus), [parametric COCOMO II and a bid baseline](cost-estimate/est-parametric.md) (Sonnet), and [company analogues with a Monte Carlo](cost-estimate/est-analog.md) (Fable; script in [`mc/`](cost-estimate/mc/)). Each cites its rate cards and benchmarks (Standish CHAOS, McKinsey and Oxford, Flyvbjerg).
3. An SE/AE agent ranked [buyer requirement lines](cost-estimate/se-ae.md) against the spec and the repo.
4. A receipts agent pulled [PRs, commits and rigor counts](cost-estimate/receipts.md) through the GitHub API.
5. Each active thread wrote [its own assessment](cost-estimate/assessments/). Codex, Antigravity and BEAST-Claude are running the same blind estimate on the team bus; their answers will be added beside these, not averaged in.

## Against what happened

- **The project clock** starts on **24 November**, when the DERPYBase spec work began (the eight core rules, C1 to C8, in [doc 22](22-the-story-so-far.md)). Eleven days later all 20 packages exist: 18 to 22 months against 11 days is about **50 to 60 times faster** in calendar time.
- **Training time, not project time:** before mid-September the project owner used AI only for documentation and research. From mid-September to the spec was their first time using AI as a developer, starting from zero: exploratory learning and theory testing, on top of twenty years of BI work. The fair comparison is a vendor's onboarding and upskilling, which the estimates leave out too: they assume a team that is already trained and staffed.
- **Not used for ratios:** the repository's own clock (first commit 29 Nov 21:03 UTC, 5.1 days, 443 commits, 73 PRs) flatters us.
- **One human,** plus AI agents, mostly Claude. Our own cost isn't measured; compute is ledgered only from 4 December (doc 30).

## What a skeptic should knock

- The spec was written from a finished system, so the unknowns were already solved.
- GitHub shows no formal reviews; review findings are recorded in PR bodies and STATUS.md, and most checkers were Claude.
- Nothing is production-grade: invented data, about 22,000 rows at most, no logins, plugins in mock hosts only.
- Line counts are a proxy (plus or minus 5 to 25 percent), and the parametric estimator's rates were recalled rather than read from the pages.
- About half the effort sits in packages a BI startup wouldn't fund early; the commercial core alone is about $3M at a boutique.

## Realization lag

How long the obvious took, from the day the evidence existed to the day someone said it: games as the low bar (21 Nov) to "we should have thought about sound" (4 Dec), 13.9 days; Report Workshop (27 Nov) to "everything maps to business requirements" (5 Dec), 8 days; one tall table for everything (26 Nov) to apps made of rows (3 Dec), 6.9 days; "this is going to be an amazing flex" (30 Nov) to the first priced flex (5 Dec), 4.3 days. A light `insight:<id>` row (evidence_at, named_at, named_by, links) is proposed so the next one is logged the day it lands.
