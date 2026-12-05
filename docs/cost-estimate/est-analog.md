# Cost estimate by analogy and risk simulation

**Scope priced:** `spec.md` only (20 work packages, built to the stated maturity: working prototypes and first-pass demos on invented data, nothing production-grade). No repository, history or other file was read.
**Date:** 2026-12-05. **Basis:** conventional human teams, senior-heavy, no assumption about AI-assisted development (see caveat 3).

## 1. Bottom line

| | Low | Likely | High |
|---|---|---|---|
| Effort (person-months, incl. 15-30% PM/design/integration) | 124 | 219 | 417 |
| Calendar months | 12 | 18 | 30 |
| Peak team | 9 | 14 | 20 |

| Way to buy it | Low | Likely (quote) | High | Simulated P50 | Simulated P90 |
|---|---|---|---|---|---|
| Seed-stage startup, in-house | $2.1M | $4.2M | $8.8M | $5.3M | $8.8M |
| US boutique agency | $3.0M | $6.1M | $13.3M | $7.8M | $13.0M |
| Big-4 / large SI | $6.0M | $13.7M | $34.7M | $17.9M | $29.9M |
| Nearshore (scaled, not researched in depth) | $1.2M | $2.9M | $6.9M | $3.7M | $6.1M |
| Offshore (scaled, not researched in depth) | $0.7M | $2.0M | $5.3M | $2.5M | $4.2M |

Simulated duration: P10 15.6, P50 20.7, P90 28.3 months against an 18-month plan.
**Probability of full scope, on time and on budget (each within +10% of the likely quote): about 28%** (26-29% across vendor types). On budget alone 33%; on time alone 42%.

The "likely" column is what a vendor would quote (sum of most-likely values). The simulated P50 is about 28% higher, because every package range is right-skewed and errors correlate across packages. A buyer should budget at P50 to P80, not at the quote.

## 2. Analogues

What the search actually confirmed, and what it did not. Where a source gave no team size or duration, the cell says so; I did not fill gaps from memory.

| Analogue | What it is | Team / time to a comparable early stage (sourced) | Source |
|---|---|---|---|
| Looker (LookML) | Semantic modelling language + BI front end | First code Aug 2011; about 4 people by spring 2012 (founder, co-founder, first engineer, intern); $2M seed summer 2012 with customers and revenue; 20 companies on the platform at stealth exit, Mar 2013. Roughly 12 months and about 40-50 person-months to early paying customers (the person-month figure is my inference). | [First Round](https://review.firstround.com/the-inside-story-of-how-this-startup-turned-a-216-word-pitch-email-into-a-2-6-billion-acquisition/), [TechCrunch 2013](https://techcrunch.com/2013/03/06/looker-takes-2m-from-first-round-and-pivotnorth-to-build-a-sequel-to-sql-for-business-intelligence) |
| Lightdash | Open-source BI on dbt's semantic definitions | Open-source work began May 2021; about 18 months to Oct 2022 public emergence with named adopters; $8.4M seed in total. Team size not stated. | [Datanami](https://www.datanami.com/2022/10/06/lightdash-emerges-to-fix-the-data-analyst-workflow/) |
| Transform (MetricFlow) | Metrics store / semantic layer engine | 3 founders ex-Airbnb; $4.5M seed + $20M Series A; "small beta with a handful of customers" at stealth exit, June 2021. Founding date and headcount not in the source. | [TechCrunch 2021](https://techcrunch.com/2021/06/17/transform-metrics/) |
| Cube | Semantic layer / data API | Core built inside Statsbot (founded 2016) before becoming a product; $6.2M seed Sept 2020. Years, not months, to the engine. | [TechCrunch 2020](https://techcrunch.com/2020/09/29/cube-js-raises-6-5m-for-its-open-source-data-platform/) |
| Omni | BI + semantic model by ex-Looker leaders | Started early 2022; about 16 employees and 5 development partners at launch Aug 2022; $26.9M raised. About 6-8 months with a veteran team: 60-100 person-months to design-partner stage (my inference). | [TechCrunch 2022](https://techcrunch.com/2022/08/16/omni-looks-to-take-on-looker-with-its-cloud-powered-bi-platform/) |
| Evidence | Code-first BI | $2.1M seed Sept 2023, about 2,000 GitHub stars, cloud invite-only. Team and duration not stated. | [Evidence blog](https://evidence.dev/blog/fundraise-and-cloud) |
| Malloy | Semantic modelling/query language | First commit Aug 2021 by a Google Cloud team; still labelled "experimental" with no support nine months later. | [BigDATAwire](https://www.bigdatawire.com/2022/05/03/looker-founder-helps-create-new-data-exploration-language-malloy) |
| Apache Superset | BI front end | Began as one engineer's hackathon project at Airbnb; Apache Incubator 2017. Shows a single strong engineer can reach "demo" quickly; hardening took years and many contributors. | [Wikipedia](https://en.wikipedia.org/wiki/Apache_Superset) |
| Metabase | BI front end | First version built by one CTO inside a studio; dates and headcount not in the source. | [Expa](https://expa.com/news/the-making-of-metabase) |
| DataHub (from WhereHows) | Data catalogue | WhereHows open-sourced 2016; DataHub open-sourced Feb 2020 after "a lot of iterations". Multi-year. | [LinkedIn Engineering](https://engineering.linkedin.com/blog/2020/open-sourcing-datahub--linkedins-metadata-search-and-discovery-p) |
| Amundsen | Data catalogue | Open source "from the get-go", public 2019. No team or duration found. | [Neo4j interview](https://neo4j.com/blog/live-from-lyft/) |
| Power BI custom visual (agency package) | One custom visual with source | Sold as a 2-week fixed implementation for a single visual. | [Microsoft Marketplace, Tallan](https://marketplace.microsoft.com/it-it/product/tallan.tallan-custom-power-bi-visualization?country=US) |

Not found: sourced effort data for Hex, AtScale, OpenMetadata, Tableau extension builds, or VM/workflow provisioning tools. Those packages are priced by judgment.

**What the analogues say.** One focused "semantic layer + BI front end" reaches early-customer stage with roughly 4-16 people in 6-18 months, about 40-100 person-months, on $2M-$8M of seed money. The spec's equivalent core (WP1, 2, 3, 7, 8, 10, 11) is priced here at 87 person-months most-likely before overhead, inside that band: broader surface than any single analogue (it targets both Tableau and Power BI and writes its own chart engine), lower maturity (no users, no scale, no multi-user).

## 3. Work packages mapped to analogues

Person-months, before the 15-30% overhead.

| WP | Nearest analogue | Scaling logic | Low | Likely | High |
|---|---|---|---|---|---|
| 1 Kernel and row store | Bitemporal store / event-sourcing core | Small (1,030 lines) but the most hardened: 43 mutations, 300 kill tests, two OSes | 3 | 5 | 9 |
| 2 Semantic engine | MetricFlow, Cube, LookML planner | Planner with fan-out/chasm refusal and 10 generated surfaces, reference scale only | 5 | 9 | 16 |
| 3 Workbench, chart engine, dashboards | Lightdash / Metabase front end plus a charting library | 19 view types with no library, 26 features, ARIA crosstab, cross-filter. Largest package | 18 | 30 | 50 |
| 4 Flows and journeys | Custom d3-class visualisation work | Morphing Sankey/alluvial/dots, editable nodes | 6 | 10 | 18 |
| 5 Hybrids | Research-grade visualisation gallery | 10 forms + 6 scenes, demo grade | 6 | 10 | 18 |
| 6 Themes and sound | Design-system theming | 14 themes, in-page synthesis, untested | 1.5 | 3 | 5 |
| 7 Pipeline pages | Catalogue/lineage UI (Amundsen, DataHub) | 8 tabs, in-browser gate copy | 4 | 7 | 12 |
| 8 Tableau / Power BI round trip | Format reverse-engineering (TWB XML, TMDL, PBIR) | Must open in the real desktop tools; DAX-as-SVG Sankey | 8 | 14 | 26 |
| 9 In-tool plugins | 4 custom visuals at ~2 weeks each (Tallan) plus shared-engine port | Mock hosts only, so cheap | 2 | 4 | 8 |
| 10 Six BI integration modules | BI tooling vendors (lint, publish, metadata sync) | Six modules, about 100 deliberate-break tests, live Postgres | 9 | 15 | 28 |
| 11 Connectors | dlt / Singer / Airbyte wrappers | 19 built connectors, read-back checks | 4 | 7 | 12 |
| 12 Apps engine and 6 apps | Low-code/internal-tool engine | Engine small; three custom "blend" builds are most of the cost | 6 | 10 | 17 |
| 13 Dossier | App on WP12 | Small | 1.5 | 2.5 | 5 |
| 14 Switchboard | Git-like append-only log, file-based bus | Hash chain, Lamport order, deterministic fold, replay page | 4 | 7 | 13 |
| 15 VM fleet | Vagrant/Multipass-style provisioning | QEMU + WSL, three host OSes | 4 | 7 | 14 |
| 16 Handover kit | Document generator | Small | 1 | 2 | 4 |
| 17 Installer, home app, site | Cross-platform installer work | Private Python on 3 OSes, PowerShell 5.1, non-ASCII paths | 5 | 8 | 14 |
| 18 Governance tooling | Internal dev tooling | Four small tools with heavy tests | 4 | 6 | 10 |
| 19 Benchmark and scenario | Benchmark harness plus synthetic-data design | 55 consistent synthetic files with planted cases need domain knowledge | 4 | 6 | 10 |
| 20 Docs, media, spec, campaign app | Technical writing and demo production | ~130,000 words, 107 GIFs, 13 videos, capture pipeline, one more app | 12 | 20 | 32 |
| **Sum** | | | **108** | **182.5** | **321** |
| **With overhead** (x1.15 / 1.20 / 1.30) | | | **124** | **219** | **417** |

Sanity check against stated size: 219 person-months for about 78,500 dense lines is about 360 lines per person-month all-in (code, tests, docs, media, management). That is high productivity by enterprise norms and ordinary for a senior startup team writing prototype code. Basic COCOMO on line count alone gives roughly 230 person-months for 78 KLOC "organic" (my calculation, not a sourced figure), which agrees.

## 4. Three ways to buy it

Rate inputs: US software developer median wage $135,980, top decile above $214,670 ([BLS, May 2025](https://www.bls.gov/ooh/computer-and-information-technology/software-developers.htm)). Agency rates: boutique/small $75-$250/h, mid-market $100-$300/h, enterprise/Big-4 $250-$500+/h, nearshore LatAm agency $40-$100/h, India $25-$75/h ([FullStack 2026 guide](https://www.fullstack.com/blog/software-development-price-guide-hourly-rate-comparison)); senior contractor rates LatAm $60-$75/h, Asia $31-$41/h, Europe $64-$76/h ([Accelerance 2026](https://www.accelerance.com/blog/2026-outsourcing-rate-trends-asia-europe-latam)); Big-4 overall $300-$1,200/h ([unanswered.io](https://unanswered.io/guide/big-4-consulting-hourly-rates), weak source). Seed benchmarks: median seed $4M, average seed-stage team 6.2 people ([Carta via SaaStr](https://www.saastr.com/the-state-of-seed-today-10-key-learnings-from-cartas-latest-data)). Loaded-cost multipliers and vendor effort multipliers are my assumptions.

**(a) Seed-stage startup.** About $19k per person-month fully loaded (senior salary near $165k, plus about 30% for taxes, benefits, tools; equity excluded). Likely $4.2M over 18 months with 12 average, 14 peak. Needs a raise of $6-7M to cover the simulated P50 ($5.3M) with runway to spare: above the $4M median seed and twice the typical seed headcount. A normal 6-person seed team would take 30-36 months, or would cut scope, which is what real startups do. Low $2.1M, high $8.8M; 12-30 months.

**(b) US boutique agency.** $150-$200/h blended, $24k-$32k per person-month. Likely $6.1M, 18 months; low $3.0M, high $13.3M. Best fit for the visualisation-heavy packages. Few boutiques carry Tableau/Power BI file-format depth and kernel-grade testing at once; expect two firms or a prime with specialists.

**(c) Big-4 / large SI.** $275-$400/h blended, with a 10-30% staffing overhead for pyramid and governance. Likely $13.7M, 20-24 months; low $6.0M, high $34.7M. Poor fit: the scope is novel product engineering, not integration, and a fixed-price bid would carry a heavy risk premium or exclusions.

**Offshore / nearshore** were not researched beyond the two rate guides. Scaled with effort multipliers of 1.4 and 1.2 for communication and domain ramp-up: offshore likely $2.0M, nearshore likely $2.9M. The multipliers are my judgment.

## 5. Risk simulation

Script: `mc/mc.py` (standard library, seeded, 200,000 trials); output `mc/mc_results.json`.

Model: per-package triangular effort; independent log-normal error per package (sigma 0.25); one shared log-normal factor (median 1.05, sigma 0.30); a 12% chance of a fat-tail event drawn from a Pareto with alpha 2.3; overhead triangular 1.15-1.30. Duration scales with effort to the power 0.55 with 12% noise.

Calibration against published data:

| Published | Simulated |
|---|---|
| Large IT projects run 45% over budget and 7% over time on average; 17% exceed 200% overrun ([McKinsey/Oxford 2012](https://www.mckinsey.com/capabilities/tech-and-ai/our-insights/delivering-large-scale-it-projects-on-time-on-budget-and-on-value); "large" means above $15M) | Mean overrun +42% vs quote; 2.5% exceed 200%. Tail deliberately thinner: this scope is a third to a half of their size floor and has no legacy integration |
| 5,392 IT projects: mean actual/estimate 1.8, median 1.0, power-law tail alpha 2.3 ([Flyvbjerg et al. 2022](https://arxiv.org/abs/2210.01573)) | Tail alpha 2.3 used directly. Median 1.28, higher than 1.0 because the baseline is a sum of modes, not a P50 |
| 31% successful, 50% challenged, 19% failed in 2020; small projects about 90% success, large under 10% ([Standish CHAOS summary](https://opencommons.org/CHAOS_Report_on_IT_Project_Outcomes), secondary source) | 28% on time and on budget at full scope |

Results:

| | P10 | P50 | P90 |
|---|---|---|---|
| Effort (person-months) | 183 | 280 | 462 |
| Duration (months) | 15.6 | 20.7 | 28.3 |
| Cost, startup in-house | $3.5M | $5.3M | $8.8M |
| Cost, US boutique | $5.1M | $7.8M | $13.0M |
| Cost, Big-4 / SI | $11.5M | $17.9M | $29.9M |
| Cost, nearshore | $2.4M | $3.7M | $6.1M |
| Cost, offshore | $1.6M | $2.5M | $4.2M |

33% of trials overrun the quote by more than half. The simulation does not model cancellation or scope cuts; in practice a challenged project of this kind ships with packages dropped, so "full scope" is the binding condition.

## 6. What is hard and what is commodity

**Hard (where vendors usually fail)**

1. **WP8 and WP10: files that open in the real Tableau and Power BI.** TWB/TDS XML is only partly documented, TMDL/PBIR are young formats, and "every check sheet matches to the cent in Desktop against live PostgreSQL" is a real acceptance bar. Writing a customer's file back in place without damage is harder than generating a fresh one. The spec itself records a blank Tableau Sankey sheet. Widest ranges in the estimate.
2. **WP2 planner refusals.** Detecting fan-out and chasm traps and refusing wrong joins is the part semantic-layer vendors spent years on. It is tractable here only because it runs on one small schema.
3. **WP3 consistency across 19 view types.** No single chart is hard. Carrying cell states, semantic refusals, cross-filter, keyboard access and suppression uniformly through all of them, without a library, is where teams run out of time. Accessibility is usually the first casualty.
4. **Test discipline (requirement 5).** A known-bad twin for every check and several hundred enumerated mutations, all caught. Agencies rarely price this and SIs rarely do it. It probably adds 25-35% to build effort (my estimate) and is the item most likely to be quietly dropped.
5. **Byte-identical rebuilds and cross-platform determinism** (WP14, WP17, requirement 6), including Windows PowerShell 5.1 and non-ASCII paths.
6. **Coherence.** One capability table feeding exporters, plugins and site; one gate under every app. Twenty packages built by separate squads would not come out this consistent. This is the main reason the Big-4 route is a poor fit.

**Commodity**

- WP11 connectors: thin wrappers over dlt, Singer, pyarrow, DuckDB.
- WP9 plugins at mock-host level: about two weeks per visual at agency rates. Real-host runs, which are out of scope, are where the cost is.
- WP6 themes, WP13 dossier, WP16 handover kit, WP18 tooling: small and conventional.
- WP1 kernel as code: a few hundred lines over SQLite. The design is the valuable part, and the spec hands that over.
- WP15 and WP17: tedious, well-trodden ground (Vagrant, Multipass, pyenv-style installers).
- WP20: large in volume, low in risk.

## 7. Production hardening (separate, not in the figures above)

Order-of-magnitude judgment, not sourced:

- **Commercial core only** (WP1, 2, 3, 8, 10, 11, 17): access control, multi-user concurrency, warehouse scale, security review, real-host plugin runs and certification, signed installers, support tooling. Add 150-300 person-months and 12-18 months; roughly $4M-$9M at boutique rates. This matches the analogues: Looker, Lightdash and Cube each needed a Series A ($16M-$20M class) and 20+ people to go from early product to something enterprises deploy.
- **Everything in the spec:** 2-3 times the prototype effort again (350-700 person-months). No rational buyer would do this; half the packages are demonstrations.

## 8. Caveats, stated plainly

1. **Scope is wide, depth is shallow.** By its own status records nothing is production-grade, about half the packages are "demo / first pass", all data is invented and the largest validated store is about 22,000 rows. The figures above price breadth and test rigour, not a market-ready product. Market value is a different question and is not estimated here.
2. **A commercial buyer would not buy this scope.** About 95 of the 182 most-likely person-months sit in packages no venture-backed BI company would fund early (hybrids, sound themes, switchboard, VM fleet, dossier, campaign app, most of the documentation volume). The commercially relevant core is about 87 person-months before overhead, roughly $2M in-house or $3M at a boutique.
3. **AI-assisted development is not modelled.** The rate and overrun literature predates it. A small senior team using coding assistants heavily could plausibly land well below the low case in labour cost. I have no sourced data to quantify that, so it is not in the numbers.
4. **Analogue evidence is thin on headcount.** Only Looker and Omni gave team sizes; the rest gave funding and dates. Package estimates rest on judgment anchored to those two and to the stated line counts.
5. **Line counts were taken from the spec on trust.** They were used as a sanity check only.
6. **The Standish and Big-4 rate figures come from secondary sources**; the Carta salary report was gated, so the in-house loaded rate rests on BLS data plus an assumed startup premium.
