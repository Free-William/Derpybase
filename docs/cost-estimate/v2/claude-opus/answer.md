# Cost, worth and savings: claude-opus family (bottom-up lens)

Date: 2026-12-19. Input: `spec.md` (sha256 c4f3332d…7a50b9, checked) plus the public sources cited below. All web sources were read on 2026-12-19, some from stored copies. Seal: `seal.txt` (sha256 47c1e1c218ec1eb9b76d63e0a74be5b87d038bc467c12365f9220ab0123b7da9), written before any research. Arithmetic: `calc.py`, in this folder.

**Method.** I price each work package (WP) by the roles and tasks it needs, at the maturity the spec states, and not above it. After pricing, I check the result against the line counts. The total is 281 PM for about 143k product lines, 46k test lines, 228k CSV rows and about 180k words of docs and spec. That is about 670 product-plus-test lines per person-month, including docs, design and media. This rate is plausible for an expert team building prototypes with modern AI-assisted tooling. Traditional COCOMO-style rates run 300–500 lines per month, which would give roughly 1.5–2× my figures (see "least sure").

---

## 1. Cost to build

### 1.1 Work packages (person-months)

| WP | Package (maturity) | Low | Likely | High | Roles | Risk note |
|---|---|---|---|---|---|---|
| 1 | Kernel & row store (prototype) | 10 | 14 | 20 | Senior backend/DB engineer, test engineer | Bitemporal + supersession + durability under killed writers is subtle; 66 mutations to catch |
| 2 | Semantic-layer engine (prototype) | 7 | 10 | 16 | Data architect, backend engineer | Few lines, much design: witness-question equivalence and the planner |
| 3 | Spec & governance tooling | 5 | 8 | 12 | Architect/spec writer, DevOps | 31k-word spec with rule IDs is architect time |
| 4 | Viz kit, geometry as rows | 3 | 5 | 8 | Front-end viz engineer | Shared engine; regressions spread to WP12–17 |
| 5 | Coordination bus (demo) | 4 | 6 | 9 | Distributed-systems engineer | Hash-chained folds over cloud-drive folders |
| 6 | VM fleet & appliance (demo) | 2 | 3 | 5 | DevOps/infra engineer | QEMU/WSL differences |
| 7 | Assistant handover kit (prototype) | 4 | 6 | 10 | AI/agent engineer, process designer | Vendor assistants change monthly |
| 8 | Agent ops on user machines (demo) | 5 | 7 | 11 | AI/agent engineer, security engineer, FE | Signed "little door" needs security review |
| 9 | Installer, home app, shells | 8 | 12 | 18 | Platform engineer (Win/mac/Linux), Rust, mobile | Cross-OS installers always overrun (PS 5.1, non-ASCII paths) |
| 10 | Row language (experiment, well tested) | 9 | 14 | 22 | Language/compiler engineer, test engineer | Three-valued logic and 430/430 codegen parity |
| 11 | Small helper models (experiment) | 3 | 5 | 8 | ML engineer | Research spike; results kept either way |
| 12 | Studio core (prototype) | 18 | 26 | 38 | 2 senior FE, UX designer, BI SME | Largest package; "never deeper than competitors" probes |
| 13 | Adaptive interface (prototype) | 8 | 12 | 18 | FE/interaction engineer, motion/visual designer | Every demo in two styles doubles design work |
| 14 | Flows, journeys, hybrids (prototype) | 9 | 14 | 20 | Viz engineer | 10 hybrids, phone layouts |
| 15 | Showcases (demo) | 9 | 14 | 22 | FE, audio/MIDI engineer, data engineer | 117M-row browser exploration; music studio |
| 16 | Tableau/PBI round trip (prototype) | 5 | 7 | 11 | BI file-format engineer (TWB/TMDL/TOM) | Partly undocumented formats; must open natively |
| 17 | In-tool plugins (prototype) | 3 | 5 | 8 | Extension / custom-visual developer | Two SDKs, cross-filtering |
| 18 | BI modules (mixed) | 11 | 16 | 24 | BI engineer, Tableau/PBI SME | Many modules, REST publish |
| 19 | Security, pipelines, interchange (demo) | 11 | 16 | 24 | Data engineer, security engineer, dbt SME | RLS parity across two vendors; many connectors |
| 20 | Synthetic data & harnesses (prototype) | 8 | 12 | 18 | Data engineer, health-claims SME, QA | Byte-reproducible generators, blind scenarios |
| 21 | Docs, site, media | 15 | 22 | 32 | Technical writers, video/GIF producer, designer | 150k words at ~10k finished words/PM ≈ 15 PM; 364 media assets in two styles ≈ 7 PM |
| — | Shared tooling, CI, generators (~23k unallocated lines) | 6 | 10 | 15 | DevOps / build engineer | 3-OS CI matrix |
| | **Direct subtotal** | **163** | **244** | **369** | | |
| | PM / architecture / QA lead (12% / 15% / 20%) | 20 | 37 | 74 | Product lead, architect, QA lead | |
| | **Total** | **183** | **281** | **443** | | |

**Option WP-X** (about 210 open change requests, chiefly row-language back ends): 15 / 25 / 40 PM, quoted separately and not included above. Production hardening (out of scope) would plausibly add 40–80% on top.

### 1.2 Schedule and team

The calendar comes from COCOMO II, TDEV = 3.67·PM^(0.28+0.2·(E−0.91)) with E = 1.10. Treat it as a sanity check. Source: SEI, [Software Cost Estimation Explained](https://www.sei.cmu.edu/blog/software-cost-estimation-explained).

| | Low | Likely | High |
|---|---|---|---|
| Person-months | 183 | 281 | 443 |
| Calendar months | 19 | **22** | 26 |
| Average team | 9.5 | 12.7 | 17 |
| Peak team (≈1.4× average) | 13 | **18** | 24 |

A realistic peak team of 18 is made up of:
- 1 product lead, 1 architect, 1 QA lead
- 4 front-end and viz engineers, 1 UX designer, 1 motion/visual designer
- 3 backend and data engineers, 1 language engineer, 1 ML engineer
- 1 platform/Rust engineer, 1 DevOps engineer, 1 BI specialist
- 1 technical writer and 1 media producer

### 1.3 Quotes

Effort is converted at 160 hours per PM. Offshore effort is multiplied by 1.3 for coordination on a research-heavy, design-heavy spec. The large SI is multiplied by 1.2 for governance overhead.

| Vendor type | Blended rate | Low | **Likely** | High | Rate source |
|---|---|---|---|---|---|
| US boutique | $165/h (≈$26k/PM) | $4.8M | **$7.4M** | $11.7M | FullStack 2026 guide: boutique $75–250/h, mid-market $100–300/h ([link](https://www.fullstack.com/blog/software-development-price-guide-hourly-rate-comparison)) |
| Offshore (India/SE Asia) | $45/h (≈$7k/PM) | $1.7M | **$2.6M** | $4.1M | Same guide: India agencies $25–75/h |
| Large systems integrator | $275/h (≈$44k/PM) | $9.6M | **$14.8M** | $23.4M | Same guide: big consultancies $250–500+/h in vendor tier tables. The big firms do not publish rate cards. |

Cross-check: BLS median wage for software developers is $135,980 (May 2025, [BLS OOH](https://www.bls.gov/ooh/Computer-and-Information-Technology/software-developers.htm)). With a 1.4× load that is about $16k per PM, or about $4.5M at cost for an in-house team, before margin.

### 1.4 Chance of full scope on time and on budget

The benchmark is the Standish CHAOS Report 2015, results for FY2011–2015 on the "modern" definition ([PDF](https://wiki.sj.ifsc.edu.br/images/3/3b/CHAOSReport2015_rev.pdf)):

| Project size | Agile success | Waterfall success |
|---|---|---|
| Large | 18% | 3% |
| Medium | 27% | 7% |
| All sizes | 39% | — |

A $3–15M project is "large" to "medium". An existing reference system and a fixed spec push the odds up. Breadth (21 packages, four third-party desktop targets) and the experiments (WP10, WP11) push them down.

My estimate: **~20%** chance of full scope on time and budget (range 12–30%), and about **60%** that the project is delivered but challenged, with late or cut scope.

---

## 2. Worth

### (a) Replacement cost
This is the answer to Q1: **$7.4M likely** at a US boutique (range $4.8–11.7M), or $2.6M offshore. That is cost, not price. It is the ceiling a rational buyer would pay to own the code. Because the licence is Apache-2.0, anyone can take the code for $0.

### (b) What commercial products charge for overlapping capabilities

| Product (capability overlap) | List price | Source |
|---|---|---|
| Tableau Cloud Standard (dashboards, workbench) | Creator $75, Explorer $42, Viewer $15 per user/month | [tableau.com/pricing/cloud](https://www.tableau.com/pricing/cloud) |
| Tableau Cloud Enterprise (adds governance) | Creator $115, Explorer $70, Viewer $35 per user/month | same |
| Power BI Pro / Premium Per User | $14 / $24 per user/month (from 1 Apr 2025) | [The Register](https://tollbit.theregister.com/2025/04/02/microsoft_power_bi_hikes) |
| dbt Starter (semantic layer, tests) | $100 per developer/month; Developer tier free but has no Semantic Layer | [getdbt.com/pricing](https://www.getdbt.com/pricing) |
| Cube Cloud (semantic layer) | $40–80 per developer/month plus compute | [Colrows comparison, Aug 2026](https://colrows.com/blogs/semantic-layer-pricing-comparison/) (a competitor's blog) |
| AtScale | No list price; reported from low tens of thousands to six figures per year | same |
| Looker | "Call sales"; reported platform fee about $60–67k/year | same |
| ThoughtSpot (ask box) | $25–50 per user/month | same |

**Per organisation.** A 50-person organisation with 3 creators, 10 explorers and 37 viewers would pay:

| Stack | Annual cost |
|---|---|
| Tableau Standard | ≈ $14.4k |
| Tableau Enterprise | ≈ $28k |
| Plus a dbt Starter semantic layer for 2 developers | ≈ $2.4k |
| Plus a governed semantic platform (Looker/AtScale class) | $30–65k |

This overlap is a willingness-to-pay signal. It is not the System's worth, because the System is prototype-grade and has no support or SLA.

### (c) What an acquirer or investor would pay (free OSS, no users, prototype)
- **Rule of thumb.** With no revenue and no users, there is nothing to value by revenue multiple. The code is freely licensed, so a buyer pays for (i) the maintainers (an acqui-hire), (ii) the name and the design lead, and (iii) speed: time saved against the replacement cost.
- **Typical pricing.** Pre-traction deals of this kind are priced at about 5–25% of replacement cost, or a per-engineer retention package.
- **Comparables.** Acqui-hires are now often structured as retention packages; see [Heavybit](https://www.heavybit.com/library/article/the-acqui-hire-is-no-longer-a-distress-sale). The reported Replit–Cline deal paid about $6.5M per employee ([report](https://letsdatascience.com/news/replit-acquires-cline-the-information-reports-paying-about-6-91afcda1)), but Cline had a large user base and was in the hot AI-agent category. Treat it as a ceiling, not a comparable.
- **Estimate.** **Low $0** (nobody bids; fork it instead) / **likely $0.5–1M** (a small acqui-hire or a sponsored-maintainer arrangement by a BI vendor or a consultancy wanting the Tableau/Power BI round trip and the governance story) / **high $3–5M** (a strategic buyer in the semantic-layer or agent-governance space, contingent on the team).
- **Investor view.** A pre-seed round for an OSS project with zero users would typically price at $3–8M post-money. That is the founders' upside, not a sale price.

### (d) Value as a public good, if it reaches its intended audience
- **Basis.** This is the gross annual saving to adopters from Q3: **≈ $150M/year** at my modest adoption assumptions (range $40M–$440M). Over 5 years, net of about $106M one-time switching costs, that is roughly $0.3–0.6B.
- **Comparable.** The HBS study puts the demand-side value of OSS at $8.8T and says firms would spend 3.5× more on software without it ([HBS Working Knowledge](https://www.library.hbs.edu/working-knowledge/open-source-software-the-nine-trillion-resource-companies-take-for-granted)). That shows public-good value routinely dwarfs what an acquirer pays.

**Which I trust.** I trust (a) the most, because it is mechanical. (c) is the realistic transaction value today, and small. (d) is conditional on adoption, which has not begun, and on hardening. I would present (d) as "potential, if" and never add it to (c).

---

## 3. Savings by persona

Each persona's budget is built line by line. "Saving" assumes the System replaces or supplements today's stack at prototype maturity. Here that means a careful early adopter who keeps the existing tool where it is needed: I do not assume full licence elimination for viewers in large organisations.

Staff-hour rates are loaded at about 1.35× from the BLS data-scientist median of $120,230, or $57.80/h ([BLS](https://www.bls.gov/ooh/math/data-scientists.htm)), adjusted down for school, nonprofit and small-business roles. Analysts lose 9.1 h/week to inefficiencies and 77% of their time to prep, validation and repeat queries (dbt Labs/Harris Poll, [link](https://www.getdbt.com/blog/the-hidden-tax-on-analysts)). About half of analyst time goes to non-analysis work (Fivetran/Dimensional Research 2020, [link](https://betanews.com/article/data-analysts-time)). Gartner puts poor data quality at $12.9M per organisation per year (enterprise average, 2020; [Gartner](https://www.gartner.com/en/data-analytics/topics/data-quality)); I scale it down heavily.

All figures below are $ per year.

| Persona | Uses now | Licences saved | Connector / semantic tools saved | Staff hours (reconciling definitions) | Cost of wrong numbers avoided | **Total (likely)** | Switching cost (low / likely / high) |
|---|---|---|---|---|---|---|---|
| 500-student district office | SIS exports, Excel, a few Power BI seats (education pricing), a vendor dashboard | 1.5k | 0.5k | 6k (≈7 h/wk reconciling × $45 × 46 wk = $14.5k; 40% saved) | 2k (state-report resubmissions, enrolment-count disputes) | **≈ $10k** (range 4–20k) | 4k / 8k / 15k |
| University IR team (6 FTE) | Tableau ~3 creators, 5 explorers, ~200 viewers ≈ $41k list; ETL scripts | 20k (about half: own Studio for internal views) | 3k | 33k (6 × 5 h/wk × 46 × $60 = $83k; 40% saved) | 15k (IPEDS / ranking restatements, census-date disputes) | **≈ $71k** (range 35–120k) | 40k / 60k / 100k |
| 40-person nonprofit | Salesforce/CRM reports, Excel, ~8 Power BI Pro seats | 1k | 0.5k | 6k (2 staff × 4 h/wk × 48 × $40 = $15k; 40%) | 3k (grant-report errors, funder clawback risk) | **≈ $10.5k** (range 5–18k) | 5k / 10k / 15k |
| 25-person small business | Excel, 5 Power BI Pro seats ($840), a connector app | 0.8k | 1.5k (Supermetrics/Fivetran-class connector) | 3k (3 h/wk × $50 × 48 = $7.2k; 40%) | 2.5k (pricing, inventory, commission errors) | **≈ $7.8k** (range 3–12k) | 3k / 5k / 8k |
| State Medicaid analytics unit (~40 analysts) | Tableau Enterprise or Power BI Premium/Fabric (≈ $250k list for 40 builders + 500 viewers), ETL/semantic tooling | 75k (about 30%) | 40k | 143k (40 × 4 h/wk × 46 × $65 = $478k; 30%) | 250k (rate-setting / T-MSIS reporting errors; a 0.01% error on a $5B budget is $500k) | **≈ $508k** (range 150k–2M) | 300k / 600k / 1.2M (security review, procurement, *requires the hardening that is out of scope*) |

**Context for the Medicaid unit.** FY2025 Medicaid improper payments were 6.12%, or $37.4B, and 77% of that was insufficient documentation ([CMS fact sheet](https://cms.gov/newsroom/fact-sheets/fiscal-year-2025-improper-payments-fact-sheet)). The System's provenance and approval receipts speak to documentation, but I credit only a tiny share of that.

### National (US) figure

| Segment | Population (source) | Adoption | Adopters | $M/yr |
|---|---|---|---|---|
| School districts | 19,183 LEAs, 2024–25 ([NCES CCD](https://nces.ed.gov/ccd/tables/202425_summary_2.asp)) | 5% | 959 | 9.6 |
| Colleges and universities (IR offices) | ~3,900 degree-granting institutions (my assumption, not fetched) | 5% | 195 | 13.8 |
| Nonprofits with ~20+ staff | ~60,000 of 1.9M registered (my assumption; total from [Candid](https://learning.candid.org/number-of-nonprofits-in-us/272665)) | 3% | 1,800 | 18.9 |
| Small businesses 20–499 employees | 654,501 firms ([SBA Advocacy 2025](https://advocacy.sba.gov/wp-content/uploads/2025/06/United_States_2025-State-Profile.pdf)) | 2% | 13,090 | 102.1 |
| State Medicaid analytics units | 56 states and territories | 10% | 6 | 2.8 |
| **Total** | | | | **≈ $147M/yr** |

- **One-time switching cost:** about $106M.
- **Range:** about $37M/yr at a quarter of this adoption, about $440M/yr at three times it.
- **Assumptions:** these adoption rates assume the System is hardened enough for real data, has community support, and is found by its audience. None of that is true today.
- **Concentration:** the small-business row dominates. It is also the segment least likely to adopt a tool this unusual without a vendor.

---

## What I am least sure of
1. **Productivity per person-month.** My 281 PM implies about 670 lines/PM including docs and media. Pre-AI COCOMO norms (~300–500 lines/PM) would give 400–600 PM and $10–15M at a boutique. A team fluent in AI-assisted coding could plausibly beat my low case. This is the largest single swing.
2. **Design-heavy packages (WP12, WP13, WP15, WP21).** "Two heavily varied styles" for every animation, and "game feel", are taste work whose cost depends on who signs off.
3. **The Medicaid wrong-numbers line.** It spans two orders of magnitude and dominates that persona.
4. **Adoption rates.** I invented them. No user evidence exists.
5. **Large-SI rates.** These firms publish no rate cards; my $275/h blended figure is a middle-of-range guess.
6. **Acquirer value (c).** Thin, non-public comparables; it is almost entirely a function of the team, which the spec does not describe.
7. **Seal vs result.** My sealed guesses were close on effort (260 vs 281 PM) but low on the boutique and SI quotes. On savings, the Medicaid and university rows came in higher than sealed, and the national figure lower ($147M vs $300M).
