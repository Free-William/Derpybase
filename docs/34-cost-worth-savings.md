# What it would cost, what it's worth, what it could save (round 2)

DERPYBase is free. This page asks three questions about it on 19 December 2026, 25 days after the spec work began: what a company would quote to build what is here, at the maturity it really has; what it is worth; and what it could save the people it's for. [Round 1](31-what-it-would-cost.md) (5 December) asked only the first. The offering has changed since then: five parts instead of a BI studio with modules, and more than twice the code.

Every estimator worked blind, from [one neutral spec](cost-estimate/v2/spec.md) (no product name, no team, no dates, no mention of how it was built) and public web sources, and sealed its expected numbers before researching. Their answers sit side by side below, each credited, and are **not averaged**.

## The answer

| | Claude Opus (bottom-up) | Claude Sonnet (parametric, COCOMO II) | Claude Fable (analogues + Monte Carlo) | Codex (GPT family) | Gemini run 1 | Gemini run 2 |
|---|---|---|---|---|---|---|
| Person-months (low / **likely** / high) | 183 / **281** / 443 | 330 / **520** / 850 | 193 / **248** / 318 (329 for a conventional team) | **222** | 116 / **182** / 285 | 114 / **188** / 312 |
| Calendar months | **22** (19 to 26) | **28** | **19** planned, 21 after overrun | **22** | **17** | **18** |
| Peak team | 18 | 24 | 18 | 14 | 16 | 14 |
| US boutique quote | **$7.4M** ($4.8M to $11.7M) | **$14.6M** ($9M to $24M) | **$7.5M** ($5.7M to $9.9M) | **$6.2M** | **$5.7M** ($2.9M to $10.9M) | **$6.3M** ($3.3M to $12.2M) |
| Offshore | $2.6M | $4.1M | $2.7M | $1.7M | $2.0M | $2.4M |
| Large systems integrator | $14.8M | $19.9M | $17.2M | $8.3M | $7.7M | $9.4M |
| Chance of full scope on time and budget | about 20% | about 15% | about 16% | about 20% | about 8% | about 12% |
| **Worth:** acquirer or investor today, with no users | $0.5M to $1M (high $3M to $5M) | about $1M ($0.2M to $4M) | about $0.1M likely, $1M mean, $1.9M high | about $0 as a standalone purchase | about $150K ($0 to $1.5M) | about $250K ($0 to $2M) |
| **Worth:** as a public good, if it reaches people | about $147M a year | about $100M a year at 3% adoption; $70M expected | $106M ten-year net present value with traction; $19M weighted by a 15% chance of traction | not separated | $843M five-year net present value if adopted | $1.1B five-year net present value, conditional on hardening |
| **Savings:** US, per year | **$147M** ($37M to $440M) at 2 to 10% adoption | **$100M** ($20M to $400M) | **$56M** ($34M to $91M) at year 10, about 8,900 organisations | **$40M** if adopted, against $49M of one-time switching costs | **$435M** ($34M to $3B) | **$286M** ($20M to $2.2B) |

Their sealed expectations and full answers: [Opus](cost-estimate/v2/claude-opus/answer.md), [Sonnet](cost-estimate/v2/claude-sonnet/answer.md), [Fable](cost-estimate/v2/claude-fable/answer.md). **Codex** ran on the DERPY box (seal `a6a2699c…22519`, recorded before research; files in the team folder at Process/handoffs/2026-12-19-cost-estimate-v2-codex-run-1/); it couldn't launch a separate headless run, so it answered in its own session from the blind inputs only. Its figures above are as the box-agents thread relayed them. **Gemini** ran twice through Antigravity on the DERPY box (seals `de571be3…` and `e6d11479…`, both before research), each with a verification script; the answers and scripts are in the team folder at Process/handoffs/2026-12-19-cost-estimate-v2-gemini-run-1.md and -run-2.md.

**In one line:** a vendor would quote roughly **$6M to $15M and 17 to 28 months** with a team of about 20, and would most likely deliver the core with the breadth cut or late. Nobody would pay much for it today, because nobody uses it yet. If it reaches its audience, the estimators split on the yearly US saving: **$40M to $147M** for Codex and the three Claude models, **$286M to $435M** for the two Gemini runs, which assumed more organisations would switch and priced staff time higher.

## Savings, by who uses it

Yearly saving if each used DERPYBase in place of what it runs now, with the one-time cost of switching in brackets. The Gemini runs sized their personas differently (run 2, for example, has a 40-person nonprofit at $51.6K and a Medicaid unit at $1.25M a year), so they are in their own files rather than this table. Each estimator counted licences, semantic-layer and catalogue tools, staff hours spent reconciling definitions, and the cost of wrong numbers separately; their answers show each line.

| Who | Opus | Sonnet | Fable |
|---|---|---|---|
| School district office (500 students) | $10K ($8K) | $18K ($15K to $40K) | $3.2K ($7.3K) |
| University institutional research team | $71K ($60K) | $123K ($150K to $400K) | $36K ($47K) |
| Nonprofit, 40 people | $10.5K ($10K) | $15K ($10K to $30K) | $4.9K ($6.5K) |
| Small business, 25 people | $7.8K ($5K) | $10K ($8K to $25K) | $6.3K ($6.5K) |
| State Medicaid analytics unit | $508K ($0.6M, needs hardening first) | $520K (about nothing in year 1) | $416K ($506K) |

**Where the savings come from.** Licences are the small part: Power BI Pro is $14 a user a month and Tableau Cloud Creator $75 (each estimator read the vendors' pricing pages). The large part is staff time: a dbt and Harris Poll survey puts it at about nine hours a week per analyst lost to preparing, validating and re-running queries (a vendor survey; Fable assumed DERPYBase recovers 10 to 30% of it). Wrong numbers are the most uncertain line, and the one that dominates the Medicaid figure.

## What changed since round 1

| | Round 1 (5 Dec, 11 days in) | Round 2 (19 Dec, 25 days in) |
|---|---|---|
| Offering | A BI studio, semantic layer and modules | Five parts: Core, Mind Palace, Derpish, Studio, Enterprise |
| Product lines (non-blank) | about 62,000 (main line plus 12 branches) | about 143,000 (main line only) |
| Test lines | about 16,500 | about 46,000 |
| Rows (CSV) | not counted | about 228,000, a third of them behaviour and configuration |
| Long-form docs | about 100,000 words | about 150,000 words, 1.1 million with module guides |
| Pull requests | 73 | about 620 (about 330 merged) |
| Likely person-months | 219 to 320 | 182 to 520 |
| US boutique, likely | $6.1M to $9.5M | $5.7M to $14.6M |

**The estimate did not grow with the code.** Code and tests more than doubled, but the two estimators that price by package and by analogue moved little (Opus: 315 likely person-months in round 1, 281 now). Most of what's new is graded *demo* or *experiment* in the spec (Derpish and its back ends, the helper models, agent operations, the phone and desktop shells), and estimators price experiments as research spikes. Fable also assumed a team that itself uses AI coding tools (0.75 effort) and says so. Only the parametric estimator, which prices from size, roughly doubled (288 to 520). Read the range as a floor that is honest about maturity, not as a measure of how much is here.

## Against what happened

- **The clock** starts on 24 November, when the spec work began (the project owner's rule from round 1). The likely schedules, 17 to 28 months, are about 520 to 850 days against 25: roughly **21 to 34 times faster in calendar time**. Round 1 said 50 to 60 times at 11 days; the ratio fell because the clock kept running and the estimate barely moved, not because the work slowed.
- **Training time, not project time:** mid-September to 24 November was the project owner's first time using AI as a developer, comparable to a vendor's onboarding, which the estimates also leave out.
- **One human,** plus AI agents from three families (Claude for most of the building; ChatGPT/Codex and Gemini/Antigravity for reviews, blind forks, challenge rounds and box work). Our own cost in dollars still isn't measured; the green ledger (doc 30) covers compute, not money.

## What a skeptic should knock

- The spec was written from a finished system by a Claude session that knows it, so the unknowns were already solved. Three of the six answers are Claude; Codex and two Gemini runs are the outside families. Both outside families priced the build lower than Claude did (182 to 222 person-months against 248 to 520), and Gemini gave the lowest odds of finishing on time (8 to 12%).
- Sonnet used recalled, not fetched, labour rates for its quotes and said so; its licence prices were read from the vendors' pages.
- Nothing is production-grade: invented data, no real users, plugins not certified, no hosted service. The Medicaid savings need hardening that none of these quotes include.
- The worth-as-public-good and national savings numbers rest on assumed adoption (2 to 10%, or a 15% chance of traction) and on a vendor-run survey of analyst time. Treat them as orders of magnitude. All three estimators trusted the replacement cost most.
- Line counts are a proxy; the per-package sizes in the spec are approximate allocations of folders.
- About 210 open pull requests (mostly Derpish back ends and cross-family bug-hunt fixes) are outside the counted scope; Opus priced them as an option at 15 to 40 person-months.
