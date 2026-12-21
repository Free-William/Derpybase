# Cost, worth and savings — claude-fable (analogues + Monte Carlo)

Blind estimate, 2026-12-19. Inputs: `spec.md` and public web pages only. All web sources were read on 2026-12-19. The model is `mc.py` (run `python3 -I mc.py`; output saved in `mc-output.txt`; fixed seed, 40,000 draws, beta-PERT inputs). Low / likely / high below are the model's P10 / P50 / P90 unless marked otherwise.

## Headline

| Question | Low | Likely | High |
|---|---|---|---|
| 1. Effort, AI-assisted professional team | 193 PM | **248 PM** | 318 PM |
| 1. Effort, conventional team | 269 PM | 329 PM | 402 PM |
| 1. Calendar (plan) / peak team | 18 mo / 15 | **19 mo / 18** | 21 mo / 22 |
| 1. US boutique quote | $5.7M | **$7.5M** | $9.9M |
| 1. Offshore quote | $1.9M | $2.7M | $3.9M |
| 1. Large SI quote | $12.6M | $17.2M | $23.2M |
| 1. Chance of full scope, on time, on budget | | **about 16%** | |
| 2c. Price an investor or acquirer pays today | $0 | **$0.1M** (mean $1.0M) | $1.9M |
| 2d. Public good, 10-year net NPV if it reaches its audience | $55M | **$106M** | $188M |
| 2d. Same, weighted by a 15% chance of reaching it | | **$19M** | |
| 3. US saving per year at year 10, if it gets traction | $34M | **$56M** | $91M |

## 1. Cost to build

### Method

Bottom-up effort per work package at the stated maturity, checked against three analogues, then a Monte Carlo with a shared estimating-error term and a reference-class overrun.

**Analogue check.** The System is five prototype-grade products sharing one store, not one production product.

- Metabase: 6 full-time core staff about 3.5 years after its October 2015 launch, when it raised its Series A. That is roughly 250 PM for one production BI tool, plus 140 outside contributors. Source: https://www.metabase.com/blog/they-grow-up-so-fast
- Lightdash: about 17 months from first commit to public cloud beta with about seven named team members, roughly 100–120 PM for one dbt-coupled BI tool at early production. Source: https://lightdash.com/blogpost/lightdash-raises-seed-round
- Apache Superset: hackathon project at Airbnb, incubated 2017, top-level 2021, so four-plus years with several companies contributing. Source: https://en.wikipedia.org/wiki/Apache_Superset

The Studio (WP12–15, about 41,000 product lines) at working-prototype level is somewhat less than a Lightdash-at-beta; I put it at 76 PM conventional. The rest (kernel, language, agent kit, BI integration, docs) is four more products of similar or smaller size at lower maturity. Sum: about 330 PM conventional. That is 570 counted lines (product plus test) per person-month, a plausible rate for tested prototype code with third-party file formats to reverse-engineer.

**AI-assisted delivery.** The spec shows the reference was built with coding agents (cross-vendor bug hunts, about 620 change requests). Any 2026 bidder would use them too. I apply a factor of 0.55 / 0.75 / 1.00 on effort. This factor is my assumption, not a cited benchmark.

### Work packages (conventional person-months: low / likely / high)

| WP | PM | Roles | Risk note |
|---|---|---|---|
| 1 Kernel and row store | 9 / 14 / 22 | Senior back-end, database engineer, test engineer | Durability under killed writers and 66 mutation kills is the cost, not the line count |
| 2 Semantic-layer engine | 6 / 10 / 18 | Data modeller, back-end | Witness-question equivalence across seven surface shapes is novel design |
| 3 Spec and governance tooling | 5 / 8 / 13 | Technical writer-architect, tooling engineer | 31,000-word spec needs a senior author |
| 4 Visualisation kit | 4 / 7 / 12 | Front-end graphics engineer | No framework; geometry as rows |
| 5 Coordination bus | 6 / 9 / 15 | Distributed-systems engineer | Hash-chained folds over cloud-drive folders; sync edge cases |
| 6 VM fleet | 3 / 5 / 9 | DevOps engineer | QEMU and WSL on three operating systems |
| 7 Handover and process kit | 5 / 8 / 14 | Agent-workflow engineer, writer | Mostly rows and prose; vendor behaviour changes under you |
| 8 Agent operations | 6 / 10 / 17 | Back-end, security engineer, front-end | Signed mail slot needs a security review even at demo level |
| 9 Installer, home app, shells | 10 / 16 / 27 | Release engineer, Rust/Tauri, Android | Windows PowerShell 5.1 and non-ASCII paths are slow to get right |
| 10 Row language | 10 / 16 / 28 | Language engineer, test engineer | 430-of-430 codegen parity; widest spread |
| 11 Helper models | 4 / 7 / 13 | ML engineer | Small models; benchmarks against local LLM tiers take time |
| 12 Studio core | 20 / 30 / 48 | 3 front-end, designer, QA | Largest package; 43 click-depth probes against competitors |
| 13 Adaptive interface | 9 / 14 / 24 | Front-end, interaction designer | Every demo in two styles doubles media work |
| 14 Flows, journeys, hybrids | 10 / 16 / 27 | Visualisation engineers | Ten hybrids, phone layouts |
| 15 Showcases | 10 / 16 / 28 | Front-end, audio engineer, data engineer | Music studio and 117M-line browser view are spikes |
| 16 Tableau and Power BI round trip | 6 / 9 / 16 | BI file-format specialist | Files must open natively; vendor formats shift each release |
| 17 In-tool plugins | 4 / 6 / 11 | Extension developer | Two vendor SDKs |
| 18 BI modules | 10 / 16 / 27 | BI engineers (Tableau, TMDL) | Mixed maturity; scarce skills |
| 19 Security, pipelines, interchange | 9 / 15 / 26 | Data engineer, security engineer | Many connectors, each shallow |
| 20 Synthetic data and harnesses | 7 / 11 / 18 | Data engineer, healthcare claims SME | Needs claims-domain knowledge |
| 21 Docs and media | 12 / 18 / 28 | 2 technical writers, media producer | 150,000 words, 211 GIFs, 22 videos |
| Shared tooling, CI, generators | 6 / 10 / 16 | Build engineer | About 23,000 lines not allocated to packages |
| Management, architecture, QA lead | +10% / 15% / 22% | Delivery lead, architect | |

Sum of likely values: 271 PM plus overhead, about 312 PM. The model's median is 329 PM because the ranges skew high. WP-X (the open feature lines) is not included; as an option I would add 15–30 PM, more than half of it row-language back ends.

### Totals

- **Effort:** 193 / 248 / 318 PM AI-assisted; 269 / 329 / 402 PM conventional.
- **Calendar:** 18 / 19 / 21 months planned, using the COCOMO II nominal schedule shape (3.67 × PM^0.30). After reference-class overrun: 16 / 21 / 31 months.
- **Peak team:** 15 / 18 / 22.

### Quotes (160 hours per person-month)

| Firm | Blended rate | Effort multiplier | Low | Likely | High |
|---|---|---|---|---|---|
| US boutique | $150 / $185 / $250 per hour | 1.0 | $5.7M | **$7.5M** | $9.9M |
| Offshore (India to Eastern Europe) | $30 / $50 / $85 | 1.1 / 1.3 / 1.6 | $1.9M | **$2.7M** | $3.9M |
| Large systems integrator | $225 / $300 / $425 | 1.2 / 1.4 / 1.7 | $12.6M | **$17.2M** | $23.2M |

Rate sources: US boutique $150–300/hr, Big 4 and tier-1 $300–500/hr, India $25–75/hr, Eastern Europe $50–120/hr (https://www.raftlabs.com/blog/software-development-consulting-rates); boutique $75–250/hr, India agency $25–75/hr, large consultancy $250–500+/hr (https://www.fullstack.com/blog/software-development-price-guide-hourly-rate-comparison). My SI blend sits below the $300–500 card because integrators staff part of the team offshore. The effort multipliers are my assumptions for coordination and scarce Tableau, TMDL and language-design skills.

Outturn after overrun, boutique: $4.7M / $7.3M / $18.9M. The high end is the black-swan tail.

### Chance of full scope, on time and on budget: about 16%

- Flyvbjerg and Budzier, 1,471 IT projects: mean cost overrun 27%; one in six is a black swan with 200% cost overrun and almost 70% schedule overrun (https://arxiv.org/abs/1304.0265). The model reproduces the 27% mean with that mixture.
- Standish CHAOS 2012: 39% of all projects succeed; about 76% of small projects (under $1M labour) and about 10% of large ones (over $10M) (https://people.eecs.ku.edu/~saiedian/Teaching/811/Papers/Proj-Success-Failure/standish-2013-report.pdf). The fetch tool noted the large-project split was read from a slide whose labels were unclear.

A $7.5M, 22-package build with eight third-party targets sits between Standish's overall and large classes. I set the chance of delivering every package at 55% (my assumption). The model gives 16.5%. I would quote 10–20%.

## 2. Worth

### (a) Replacement cost

$7.5M likely ($5.7M–$9.9M) at US boutique rates; $2.7M offshore; $17.2M through a large integrator. This buys a prototype. Production hardening is out of scope and commonly costs more than the prototype.

### (b) What commercial products charge for the overlapping capabilities

| Capability | Product | List price | Source |
|---|---|---|---|
| Dashboards and workbench | Tableau Cloud Standard | Creator $75, Explorer $42, Viewer $15 per user per month, annual | https://www.tableau.com/pricing/cloud |
| | Tableau Cloud Enterprise | $115 / $70 / $35 | same |
| | Power BI | Pro $14, Premium Per User $24 per user per month | https://www.microsoft.com/en-us/power-platform/products/power-bi/pricing |
| Semantic layer | dbt Cloud | Starter $100 per seat per month; Enterprise typically $200–400; metered queried metrics | https://www.paradime.io/guides/dbt-cloud-pricing |
| | Cube Cloud | $40–80 per developer per month; Premium $10K per year commit | https://colrows.com/blogs/cube-pricing/ |
| Catalog and governance | Atlan | median contract about $50K per year (43 Vendr deals) | https://www.costbench.com/compare/alation-vs-atlan/ |
| | Alation | median about $581K per year (4 deals only) | same |
| Connectors | Fivetran | free to 500K monthly active rows; small three-connector example about $900 per year | https://blog.coupler.io/fivetran-pricing/ |

Per organisation: a 10-person team pays about $1,700 a year on Power BI Pro, or about $4,200 on Tableau Standard (2 Creators, 3 Explorers, 5 Viewers). Adding a paid semantic layer and a catalog takes a mid-size data team to $60K–$100K a year. The agent-workflow kit and the row language have no priced equivalent I could find.

### (c) What an acquirer or investor might pay today: likely about $0.1M, mean about $1M, high about $2M

Comparable open-source data tools all had users or a commercial plan when they were priced:

- Evidence: $2.1M seed, founded 2021, Y Combinator, cloud waitlist (https://techcrunch.com/2023/09/13/evidence-business-intelligence-open-source-code).
- Lightdash: $2.4M first round, then $6M led by Accel, with named customers and one query every 30 seconds (https://lightdash.com/blogpost/lightdash-raises-seed-round).
- Cube: $6.2M seed with an established open-source user base (https://techcrunch.com/2020/09/29/cube-js-raises-6-5m-for-its-open-source-data-platform/).
- Metabase: $8M Series A at 14,000 GitHub stars and 10 million Docker pulls (https://www.metabase.com/blog/they-grow-up-so-fast).
- Valuation rule: Carta's 2025 median post-money SAFE cap is about $10M for $250K–$1M pre-seed rounds (https://carta.com/data/state-of-pre-seed-2025/).

None of these priced code. They priced a team, a market and early adoption. The System is Apache-2.0, free at every tier, has no users and no revenue plan, and anyone can fork it without paying. So the model is a mixture: 70% no bid or a token sum; 22% an acqui-hire or grant-style backing of the maintainers at $0.3M–$3M; 8% a pre-seed company formed around it at a $3M–$15M cap. The mixture weights are my judgement.

### (d) Public-good value if it reaches its intended audience

From the section 3 model: gross US saving of $34M / $56M / $91M per year by year 10, and a 10-year net present value (7% discount, switching costs subtracted) of $55M / $106M / $188M. That is conditional on traction. Most open-source projects never get it; I put the chance at 15% (my assumption), which gives an expected value of about $19M.

For scale, Hoffmann, Nagle and Zhou value all widely used open source at $4.2B to rebuild and $8.8T to its users, with 5% of developers producing over 90% of the value (https://www.library.hbs.edu/working-knowledge/open-source-software-the-nine-trillion-resource-companies-take-for-granted). Value is that concentrated: a typical project is worth little and a few are worth a great deal.

### Which I trust

- **(a)** most. It rests on rate cards and reference classes.
- **(c)** as a price: low, and I am fairly confident it is low. It is not a measure of value, because the licence gives the value away by design.
- **(d)** is the right frame for a free tool, but it is a conditional range driven by two guesses, adoption and the chance of traction. I trust its order of magnitude (tens of millions, not billions and not zero) and nothing finer.

(c) and (d) must not be added. (c) is what a buyer captures; (d) is what users keep.

## 3. Savings

### Assumptions that apply to every persona

- The System is prototype-grade. These savings assume it has been hardened enough to hold real data. That work is out of scope in the spec and is not costed here.
- Small organisations mostly run spreadsheets and their line-of-business system's built-in reports, so licence savings are small. The larger saving is hours.
- Hours: dbt Labs and The Harris Poll report analysts lose 9.1 hours a week, $21,613 a year each, to preparation, validation and repeated queries (https://www.getdbt.com/blog/the-hidden-tax-on-analysts; vendor survey, sample size not stated). I assume the System recovers 10–30% of that.
- Wrong numbers: Gartner's "at least $12.9M a year" (https://www.gartner.com/en/data-analytics/topics/data-quality) is an enterprise average and I do not scale it down. I use small expected-loss figures of my own and label them as assumptions.

### Per persona (likely values by component; totals from the model)

| Persona | Licences | Connector and semantic-layer tools | Reconciling hours | Cost of wrong numbers | Annual saving: low / likely / high | Switching cost: low / likely / high |
|---|---|---|---|---|---|---|
| School district office, 500 students | $150 | $0 | $1,600 (40 h at $40) | $500 | $1.8K / **$3.2K** / $5.0K | $3.8K / $7.3K / $12.1K |
| University IR team (5 staff) | $6,000 | $1,500 | $20,000 (330 h at $60) | $2,000 | $24K / **$36K** / $49K | $26K / $47K / $75K |
| Nonprofit, 40 people | $300 | $300 | $2,200 (50 h at $45) | $500 | $3.1K / **$4.9K** / $7.2K | $3.4K / $6.5K / $11.3K |
| Small business, 25 people | $800 | $500 | $1,600 (30 h at $55) | $1,000 | $3.9K / **$6.3K** / $9.3K | $3.1K / $6.5K / $11.5K |
| State Medicaid analytics unit (30 analysts) | $25,000 | $20,000 | $92,000 (1,310 h at $70) | $100,000 | $234K / **$416K** / $683K | $263K / $506K / $869K |

The component columns are modes and sum to less than the model's median, because every range has a long right tail.

Notes per persona:

- **District.** A 500-student office has perhaps three Power BI seats at most. The saving is state-reporting reconciliation time. The district is in the 300–599 band, 1,891 of 13,349 regular districts (https://nces.ed.gov/programs/digest/d21/tables/dt21_214.20.asp). Payback is over two years, which is weak.
- **University IR.** List price for 4 Creators, 10 Explorers and 50 Viewers on Tableau Standard is about $17,600 a year. I assume a third is dropped, since the System's own design keeps Tableau and Power BI in place. Federal reporting definitions are where the hours go.
- **Nonprofit and small business.** Five Power BI Pro seats are $840 a year at list. Switching needs someone comfortable with a command line; I price 60–120 hours.
- **Medicaid unit.** 30 Tableau Enterprise Creators are about $41,000 a year. A state would not drop its incumbent tools quickly, and a prototype cannot hold protected health data without a security programme, which dominates the switching cost. For wrong numbers: Medicaid improper payments were $37.39B in FY2025 (6.12%), 77% from insufficient documentation (https://cms.gov/newsroom/fact-sheets/fiscal-year-2025-improper-payments-fact-sheet). That is about $670M per programme. Most of it is eligibility paperwork an analytics tool does not touch; I credit 0.015% of it, $100,000. This is the softest number in the table.

### National (US), year 10

| Segment | Population | Source | Size factor vs persona | Adoption at year 10: low / likely / high |
|---|---|---|---|---|
| School districts | 13,349 | NCES, link above | 2.5 (average district is far larger than 500 students) | 0.5% / 2.5% / 8% |
| Degree-granting colleges | 3,931 | https://nces.ed.gov/fastfacts/display.asp?id=1122 | 0.7 | 1% / 4% / 10% |
| Nonprofit establishments | 299,457 (average 42 staff) | https://www.bls.gov/opub/mlr/2024/article/nonprofits-a-look-at-national-trends-in-establishment-size-and-employment.htm | 1.0 | 0.2% / 1% / 4% |
| Firms with 20–499 employees | 654,501 | https://advocacy.sba.gov/wp-content/uploads/2025/06/United_States_2025-State-Profile.pdf | 1.0 | 0.1% / 0.5% / 2% |
| Medicaid programmes | 56 | my count: states, DC, territories | 1.0 | 1% / 5% / 15% |

The 5.7 million firms with 1–19 employees are left out: most have no reporting function to replace.

Results, given traction:

- Adopting organisations at year 10: 5,500 / 8,900 / 13,200. Metabase reached 10 million Docker pulls in 3.5 years, so 9,000 organisations in ten years is a modest success, not a breakout.
- **Gross saving per year at year 10: $34M / $56M / $91M.** Split by component at likely values: reconciling hours about 55% ($31M), cost of wrong numbers about 20% ($11M), licences about 15% ($9M), connector and semantic-layer tools about 10% ($5M).
- By segment at likely values: small business about 45%, nonprofits about 35%, colleges about 10%, districts about 7%, Medicaid about 3%.
- Ten-year net NPV at 7%: $55M / $106M / $188M. Unconditional expectation at 15% chance of traction: $19M.
- Ceiling at 100% adoption and likely values: $3.7B a year. No tool gets there.

## How this compares with my seal

Written before reading the spec: 220 PM, 20 months, peak 14, boutique $5.5M, 12% on time; investor $0.5M; public good $40M; national $250M a year. The build cost came out higher ($7.5M), because the scope is broader than I guessed. Per-persona savings for the small organisations came out a third to a half of my priors, and the national figure about a quarter, once I priced what those organisations actually pay today.

## What I am least sure of

1. **Adoption and the 15% chance of traction.** These two guesses move the public-good figure by a factor of ten. Nothing in the spec shows a single outside user.
2. **The AI-assistance factor (0.75).** It moves every cost figure by a quarter and I have no cited benchmark for it. If the reference was built by one or two people with agents, a like-for-like rebuild could cost far less than any firm would quote.
3. **Cost of wrong numbers**, especially the Medicaid $100,000. It is my assumption and could be zero.
4. **Whether prototype maturity can deliver any saving.** Every saving assumes hardening that the spec excludes and I did not price.
5. **Standish by project size.** The source slide was ambiguous, and Standish's method is disputed.
6. **Hours recovered.** The 9.1 hours a week comes from a vendor survey with no stated sample size.
