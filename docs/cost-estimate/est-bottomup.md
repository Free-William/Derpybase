# Bottom-up Cost Estimate: Data Curation Platform with Visual Semantic-Layer Workbench

**Basis:** `/home/user/costest/spec.md` only (fixed-scope functional spec, 20 work packages).
**Prepared:** 2026-12-05. **Method:** bottom-up per work package, then explicit overheads, then rate cards by vendor type, then benchmark-based risk adjustment.
**Maturity priced:** the stated maturity of each package (working prototype or demo/first pass, invented data, no real users). Production hardening is a separate optional line (section 6).

---

## 1. Headline numbers

| Item | Low | Likely | High |
|---|---|---|---|
| Total effort (person-months, incl. overheads) | **220** | **315** | **470** |
| Calendar duration (months) | 17 | 22 | 30 |
| Peak team size | | **16** | |
| Boutique (US/UK) cost | $3.9M | **$7.3M** | $13.9M |
| Boutique, overrun-adjusted expected cost | | **~$9.9M** | |
| Probability full scope delivered on the original schedule | | **~15%** | |

Totals are rounded from the per-line sums (218 / 313 / 473 PM).

---

## 2. Key assumptions (stated up front)

1. **Conventional human delivery team**, contemporary tooling, normal use of coding assistants as autocomplete. No assumption of an agent-driven build. (If the client accepts an agent-heavy process, effort could be much lower, but vendors do not quote that way yet and I have no reliable benchmark to price it.)
2. **Code size is a sanity check, not a target.** The reference is ~62,000 product lines and ~16,500 test lines, but dense: ~80 characters per non-blank line (95 in the workbench) vs. ~45-50 for typical Python/JS. In "normal-density" terms that is **~100,000 product lines and ~26,000 test lines**. The workbench alone (764 KB) is ~16,000-17,000 normal lines.
3. **Construction productivity assumed:** ~450 dense lines (~720 normal-density lines) of product+test per developer-month inside work packages, including design, unit/witness/mutation tests and rework. That is mid-range for novel, design-heavy code.
4. **The spec counts the developer-written witness tests, known-bad cases and mutation suites inside each WP.** Independent QA is a separate overhead.
5. **1 person-month = 160 billable hours.** Rates are blended across the whole team (engineers, design, QA, PM).
6. **The client supplies the spec's acceptance numbers as the definition of done.** Vendors reproduce the "known limits" and do not fix them.
7. **Reference data (55 synthetic CSVs, planted anomalies, 1,414 patients and so on) must be re-created.** It is priced in WP19 and WP20.
8. **Third-party licences** (Power BI Desktop is free; Tableau Desktop/Server/Cloud developer seats; hosted CI minutes for macOS and Windows) are a small pass-through, about $20k-60k. They are not included in the totals below.
9. **No real-host plugin runs, no marketplace certification, no signed launchers.** These are excluded per spec section 5.
10. **The ~100,000 words of prose docs and ~31,000 words of spec are re-authored, not copied.** They are priced as technical writing plus architect time.

---

## 3. Bottom-up effort by work package (construction, person-months)

| WP | Name | Roles | PM low | PM likely | PM high | Rationale (spec requirements; reference size) |
|---|---|---|---|---|---|---|
| 1 | Core curation kernel and row store | Senior data/backend architect, senior Python dev | 4 | 6 | 9 | Small code (1,030 product / 720 test lines, core ~570) but the hardest semantics: bitemporal `believed(T,D)`, all-or-nothing gate, holds released only by scoped decisions, replace-and-archive. Durability acceptance (300 writer kills, 6 processes × 40 batches) and 43/43 mutations on Linux and Windows. Design time dominates. |
| 2 | Polyglot semantic layer engine | Senior data engineer/semantic-modelling expert, Python dev | 7 | 10 | 15 | 2,960 lines (213 KB) / 390 tests. Ten generated surfaces, each with a coverage contract and a witness. A planner that refuses fan and chasm traps, stitches cross-grain ratios and carries ratio-of-sums. Exact recomputation acceptance (160→52/14→8, PMPM). Few people can build this well. |
| 3 | Studio workbench: chart engine, dashboards | 3 front-end/dataviz engineers, 1 a11y-aware FE, lead | 20 | 28 | 40 | Largest package: 8,250 lines at 95 chars (764 KB ≈ 16-17k normal lines) / 2,900 tests. Library-free engine: 19 view types incl. time-layered Sankey, force network, treemap, hex map; 9 calculations with semantic refusals; 26 features. ARIA-grid crosstab, k=11 complementary suppression, snap-piece builder on the join graph, cross-filter on every mark, scripted request box with animated pointer and replay, exports with receipts. |
| 4 | Flows tab and patient journeys | 2 FE/dataviz engineers | 8 | 11 | 16 | 3,330 / 720. Grammar morphing map→bubbles→network→Sankey→alluvial→moving dots. Visit derivation rules, editable node rows with undo, hybrids, journeys page with swim-lanes, phone layout and generator. Animation morphs are slow to get right. |
| 5 | Network-and-chart hybrids | 2 FE/dataviz engineers | 7 | 10 | 14 | 4,200 dense lines in 17 form files / 780 tests. 10 hybrid forms plus 6 explainer scenes, each with slots, `fits()` refusals with machine-applicable fixes, and a finding checked against rows. Own force/scale kit, 400 px and dark mode. Demo maturity reduces polish, not breadth. |
| 6 | Theming and sound / game-feel | FE engineer, plus sound/motion designer (design counted in section 4) | 2.5 | 4 | 6 | 800 lines plus 440 CSV, no tests. 14 themes, 13 sound packs synthesised with WebAudio (no files), 12 motion tricks, skin generator that keeps data colours. Engineering is small; the acceptance bar is subjective. |
| 7 | "Whole road" staging, gate and curation pages | 1.5 FE, 0.5 Python | 6 | 8 | 12 | 2,470 lines (229 KB, ~93 chars) / 130 tests. In-browser copy of the gate that must agree with kernel runs (9/9), mapping canvas with rename detection by value shape and quartiles, drop-a-file profiler, outcome Sankey, two-clock bars, lineage trace. |
| 8 | Tableau and Power BI round trip, Sankey export | Power BI/TMDL/DAX specialist, Tableau XML specialist, Python dev, .NET dev (part) | 9 | 13 | 19 | 4,400 / 860. PBIP/TMDL plus TDS/TWB export with check sheets, compatibility receipt, browser import X-ray of .bim/.tmdl/.tds/.twb, "what survives" panel. A DAX measure must render the Sankey SVG byte for byte. Tableau polygon Sankey, XSD/PBIR/TOM validators, and verification in Desktop 2.160 and 2026.2/2026.3. Specialist rates and scarce skills. |
| 9 | In-tool plugins (2 Tableau extensions, 2 Power BI visuals) | FE engineer with Power BI visuals SDK and Tableau Extensions API | 3 | 4.5 | 7 | 950 / 890. Reuses the WP3/WP5 engine. Selection back to host, 30k-row windowed fetch, certification-clean code (no eval/fetch). Mocked hosts only. The test-to-code ratio is high. |
| 10 | BI integration modules (6) | Tableau specialist, Power BI specialist, 1-2 Python devs | 12 | 16 | 24 | 6,280 lines (398 KB) / 2,430. Six modules on a connect→drift→approve→publish pipeline: Tableau blend with drift detection and multi-fact, .tds improve-in-place, workbook lint with must-not-flag twins, REST publish with version step-down, Power BI PBIP generation and TMDL improve-in-place. Acceptance: 54+34+9+18 tests and ~100 deliberate breaks; Desktop against live Postgres "to the cent". |
| 11 | Import/export connectors | Data engineer ×1.5 | 6 | 8 | 12 | 2,440 / 870. 19 built connectors (CSV/CSVW, JSONL, Parquet/Arrow, XLSX, SQLite, Postgres, Singer, Airbyte, dlt), read-back verification, mapping plan with policy approvals, licence-policy test. 65 tests against live PG16, 68/68 mutations. Well-trodden tech, but many formats. |
| 12 | Row-defined apps engine and 6 sample apps | 1 Python, 1.5 FE, part designer | 9 | 13 | 19 | Engine 1,020 / 230; generators 680; blend builds 2,340 / 480; ~300 lines CSV. Expression language that must agree in Python and browser on 1,242 values. 11 view kinds, as-of replay, in-browser gate, adversarial packs. Six apps (Jira-like, service desk, catalogue, CRM, equipment loans, finance close) plus two custom blend builds. |
| 13 | Personal dossier builder | FE/Python dev | 2 | 3 | 4.5 | 660 / 260 plus 300 CSV. Rides on WP12. Traceable resume/cover-letter generation from approved rows, "blueprint" ranking. 65 checks. |
| 14 | Switchboard (multi-machine bus) | Senior distributed-systems dev, FE (part) | 5 | 7 | 11 | 1,890 / 840 plus 105 CSV. Hash-chained per-writer files, Lamport ordering, deterministic byte-identical fold, ordered gates, work model with escalation and claim settlement under sync lag. Animated village page with sound, plus a 1080p recorder with offline audio. Distributed edge cases are slow to test. |
| 15 | VM fleet and personal appliance | Infra/DevOps engineer, Python dev | 5 | 7 | 11 | 1,850 / 580. QEMU with pinned images and cloud-init, WSL with locked-down rootfs, reconcile loop, in-VM worker. Real QEMU end-to-end and WSL on a hosted Windows runner in CI. Infrastructure work has long, flaky tails. |
| 16 | Assistant handover kit | Python dev | 1.5 | 2.5 | 4 | 520 / 320. Generated briefing, kit folder, digest manifest, incremental rebuild, budget advisor. 29 tests, 22/22 mutations. |
| 17 | Installer, home app, demo site, CI | DevOps/release engineer, Python dev, FE (part) | 6 | 8 | 12 | 3,590 (installer ~2,500) / 360. curl\|sh, irm\|iex and zips with a private Python, shortcuts on 3 OSes. Localhost app with token and Host check, drop-a-file through the gate, static site built from the suites. CI matrix incl. PowerShell 5.1/7 and a non-ASCII path. Cross-platform installers are notoriously costly per line. |
| 18 | Governance, evidence, conformance tooling | Python dev, FE (part) | 5 | 7 | 10 | 2,600 / 1,680 (high test ratio). Evidence ladder, leases and receipts, import-graph conformance checker with baseline, sustainability ledger with sourced factors and a replay page. |
| 19 | Benchmark, reference scenario, usability harness | Data engineer with healthcare-claims domain knowledge, Python dev, UX researcher (part) | 5 | 7 | 10 | 1,900 / 270 plus the 55-file synthetic claims data set with planted anomalies and digests. Packet/validate/commit/score/correlate CLI with sealed key, 24 known-bad controls, usability kit, 13 doorway starters with blind-run logs. Synthetic claims data with realistic planted cases needs domain time. |
| 20 | Docs, galleries, animated explainers, campaign workbench, spec | Tech writer ×1, architect (part), FE/motion dev, video producer (part) | 20 | 27 | 38 | Explainers, recording and figure scripts: 5,270 / 360 lines (~8 PM). Campaign workbench: 1,500 / 170 (~3 PM). ~100k words of docs (~400 pages at ~4 h/page ≈ 10 PM writer time). ~31k-word design spec and clause sets (~4 PM architect). 107 GIFs, 13 MP4s and 73 PNGs through a ~20-script Playwright pipeline plus editing (~2 PM). |
| | **Construction subtotal** | | **143** | **200** | **293.5** | |

**Cross-check:** 200 likely construction PM against ~78,500 dense lines works out to ~390 dense (~630 normal) lines per PM across all packages, including prose-heavy WP20. That is plausible for novel code with mutation testing.

---

## 4. Overheads (person-months)

| Overhead | Low | Likely | High | Basis |
|---|---|---|---|---|
| Discovery and architecture (domain model, two-clock semantics, planner rules, capability table, core/adapter boundary) | 6 | 9 | 14 | Spec is detailed, but the concepts are unusual. A wrong kernel or semantic-layer decision ripples into all 20 WPs. |
| Project/delivery management (PM plus part-time product owner liaison) | 15 | 22 | 32 | ~10-11% of construction over 22 months. |
| Independent QA (Playwright browser suites on built pages, cross-OS, in-tool verification in Power BI/Tableau Desktop, exploratory) | 18 | 26 | 40 | ~13% on top of developer-written tests. Many acceptance criteria require manual opening in desktop BI tools. |
| UX/visual design (product designer, motion designer, sound designer, illustration for explainers, 14 themes, a11y review) | 12 | 18 | 28 | Visual bar is high: animated explainers, morphing flow views, game-feel layer, 14 themes, 53-feature gallery. |
| DevOps/CI (macOS/Ubuntu/Windows matrix, QEMU and WSL runners, Pages, reproducible byte-identical builds, digests) | 4 | 6 | 9 | |
| BI specialist integration premium (version testing across Desktop releases, file-format reverse-engineering, TOM/.NET) | 3 | 5 | 8 | On top of WP8-10 build effort. Scarce skills; partial allocation. |
| Independent code/claims review (spec 4.5 requires separate fresh reviews) | 3 | 5 | 8 | |
| Coordination overhead for team size (Brooks: communication paths at ~12-16 people) | 14 | 22 | 40 | ~10-14% of construction. The single shared capability table and single store make cross-WP coupling high. |
| **Overhead subtotal** | **75** | **113** | **179** | ≈ 52-61% of construction |
| **Total effort** | **218 → 220** | **313 → 315** | **472.5 → 470** | |

Documentation is carried inside WP20, not double-counted here.

**Parametric sanity check (COCOMO):** ~100 KSLOC normal-density gives ~300 PM (Basic COCOMO, organic) to ~470-520 PM (COCOMO II nominal / semi-detached) for production-oriented full lifecycle. Discounting 25-40% for prototype maturity lands at ~200-390 PM, consistent with the 315 PM bottom-up likely value. COCOMO's nominal schedule for 315 PM is 2.5 × 315^0.38 ≈ 22 months, which matches the staffing plan below.

---

## 5. Staffing plan and calendar

| Phase | Months (likely) | Headcount | Composition |
|---|---|---|---|
| 0. Discovery and architecture | 1-2 | 5-6 | Architect, lead backend, lead FE/dataviz, product designer, PM, BI specialist (part) |
| 1. Foundations | 3-7 | 10-11 | Plus Python ×2, FE ×2, QA ×1. Kernel (WP1), semantic layer (WP2), chart-engine core (WP3), connectors (WP11), CI |
| 2. Breadth (peak) | 8-17 | **16** | Architect 1, PM 1, FE/dataviz 5, Python/data 3, Power BI specialist 1, Tableau specialist 1, DevOps/infra 1, QA 2, designer 1 (+ motion/sound contractor 0.5), tech writer 0.5-1 |
| 3. Integration, docs, media, acceptance | 18-22 | 8-10 | FE ×3, Python ×2, QA ×2, writer, PM, architect (part) |

- Average loaded headcount is ~14 over 22 months (≈ 310 PM).
- Low case: 17 months at ~13 average. High case: 30 months at ~16 average, or a longer tail.
- Compressing below ~16 months by adding people is not advisable. The kernel and semantic layer gate everything downstream, and Brooks' law applies.

---

## 6. Optional: production hardening (not in totals)

**Effort:** **100 / 160 / 260 PM.** At boutique rates that is **$1.8M / $3.7M / $7.7M**.

**Scope:** security review and pen test, accessibility audit (the scanner hook is unused today), performance beyond 22k rows, real-host plugin runs, signed installers, multi-user concurrency, operational runbooks, second-reviewer passes on WP2/WP3, and support/SLAs.

**Not included:** features the spec lists as out of scope (access control, audience filtering, Power BI service publish and others), which are new scope.

---

## 7. Cost by vendor type

Formula: cost = total PM × vendor effort factor × 160 h × blended rate.

**Effort factors and why:**
- **Offshore, ×1.15:** time-zone distance and domain ramp on unusual semantics.
- **Nearshore, ×1.05.**
- **Big-4/SI, ×1.25:** pyramid staffing, governance and onboarding.
- **In-house startup, ×1.05:** hiring ramp.

The low column multiplies optimistic effort by optimistic rates, so treat it as a floor, not a target.

| Vendor type | Blended rate basis (USD/h) | Low | Likely | High |
|---|---|---|---|---|
| Offshore (India / Eastern Europe) | $32 / $42 / $55. India ~$20-50/h (avg low $30s); Ukraine/Romania $25-60; Poland $55-90 (Full Scale). Clutch: India/Ukraine $25-49, Poland $50-99. FullStack: India agencies $25-75. Blended up for specialists, design and PM. | **$1.30M** | **$2.43M** | **$4.76M** |
| Nearshore (LatAm) | $45 / $58 / $75. LatAm mid $40-70, senior $70-100+ (South). Agency billing $40-100, senior contractors $60-75 (FullStack). | **$1.66M** | **$3.07M** | **$5.92M** |
| US/UK boutique dev shop | $110 / $145 / $185. Boutique agencies $75-250, mid-market firms $100-300 (FullStack). The Clutch median US listing of $50-99 skews to small generalist shops that would struggle with this scope. | **$3.87M** | **$7.31M** | **$13.91M** |
| Big-4 / large SI | $180 / $240 / $320 blended with offshore leverage. Enterprise consultancies $250-500+ (FullStack); Big-4 overall $300-1,200/h (unanswered.io). Big-4 revenue per consultant $300-400k/yr (Consulting.us). | **$7.92M** | **$15.12M** | **$30.08M** |
| In-house US product startup (fully loaded) | Loaded cost per FTE-year of $170k / $210k / $260k (≈ $14.2k / $17.5k / $21.7k per PM). Senior SWE avg base $157.9k, total comp $180.7k (Built In); comparable US hire fully loaded $165-175k (FullStack); add ~25-40% for benefits, tax, equipment and space. Plus recruiting $0.15M / $0.25M / $0.4M. | **$3.42M** | **$6.04M** | **$11.09M** |

**Notes**
- The in-house figure excludes the 3-6 months needed to hire a 16-person team with Power BI/TMDL, Tableau-XML and library-free dataviz specialists. Realistically that pushes calendar time to 25-28 months.
- Offshore and nearshore figures assume a vendor with genuine Tableau/Power BI file-format and WebAudio/animation skills. Many lower-cost vendors lack these, and the usual result is rework (see risks).
- At this size, a Big-4/SI bid will be governance-heavy. These firms rarely accept a fixed price for novel R&D without large contingency, often +20-30% on top of the figures above.

---

## 8. How projects like this typically go

### 8.1 Benchmarks

**Standish CHAOS (2013 report, 2012 data):**
- Small projects (<$1M labour): 76% successful, 20% challenged, 4% failed.
- Large projects (>$10M labour): ~10% successful, 52% challenged, 38% failed.
- Overall 2004-2012: 29-39% successful, 42-53% challenged, 18-24% failed.

**Standish CHAOS 2015 (2011-2015 data) by size,** as widely reproduced (I could not retrieve the primary PDF in this session, so treat these as unverified):

| Size | Successful | Challenged | Failed |
|---|---|---|---|
| Grand | 6% | 51% | 43% |
| Large | 11% | 59% | 30% |
| Medium | 12% | 62% | 26% |
| Moderate | 24% | 64% | 12% |
| Small | 61% | 32% | 7% |

At a likely boutique cost of ~$7M, this project sits in Standish's "large" band ($6-10M). At offshore prices it would be "moderate" to "medium".

**McKinsey and Oxford (5,400+ IT projects):**
- Large IT projects (>$15M) run on average **45% over budget** and **7% over time**, and deliver **56% less value** than predicted.
- **17%** go so badly they threaten the company. Overruns above 200% are classed as black swans.
- Software projects carry the highest overrun risk.

**Flyvbjerg and Budzier (1,471 IT projects):**
- Mean cost overrun **27%**.
- **One in six** projects is a black swan, with an average cost overrun of **200%** and a schedule overrun of **~70%**.
- The distribution is fat-tailed, so the mean understates the risk.

**BI/analytics failure rates:**
- Gartner-cited study: "70-80% of BI projects fail". Datamation's analyst is explicitly sceptical of the figure.
- Gartner (Heudecker, 2017): ~85% of big-data projects fail (TechRepublic).
- These mostly measure organisational adoption and value failure, which matters less for a build-to-spec prototype on invented data. They do signal that BI integration is where expectations and reality diverge.

**Cone of uncertainty (McConnell/Construx):**
- Initial concept: 0.25x-4x.
- Approved product definition: 2-4x.
- After UI design is complete: about ±25%.

This spec is unusually concrete. It has acceptance counts and a reference implementation, which puts it around "requirements complete": roughly ±1.5-2x. My low/high band (0.70x / 1.50x of likely) is consistent with that, and arguably a little narrow on the high side.

### 8.2 Overrun-adjusted expected cost (boutique row)

- My "likely" is a modal estimate. Means of software cost distributions sit well above the mode.
- Applying a **+35% expected overrun** (between Flyvbjerg's 27% mean and McKinsey's 45% for large projects) gives **$7.31M × 1.35 ≈ $9.9M expected**.
- **P80** is about **+60% (~$11.7M)**.
- A black-swan outcome (1 in 6, +200%) is about **$22M**, or abandonment.
- **Schedule:** expect ~24-26 months rather than 22. In a black-swan case, expect ~37 months.

### 8.3 Probability of full scope on time

**About 15%.**

**Why:**
- Standish "large"-band success is ~10-11%.
- There are mitigating factors: no legacy integration, no data migration, no real users, invented data, and an unusually precise spec with a reference implementation to compare against. These lift the odds somewhat.
- They are offset by extreme breadth (20 WPs, 3 BI ecosystems, 3 OSes), novel semantics, and a subjective visual/game-feel bar.

**Other outcomes:**
- Probability of delivering ≥80% of scope within +30% budget: ~45-55%.
- The most likely outcome is "challenged": core (WP1-3, WP7, WP11) delivered, while breadth packages (WP5, WP6, WP9, WP14-16, the WP20 media) are cut, thinned, or late.

---

## 9. Top 8 risks specific to this scope

1. **Library-free chart engine breadth (WP3/4/5).** It covers 19 views, a time-layered Sankey, force layout, hex map, morphing flow views, an ARIA-grid crosstab, and cross-filter on every mark. The dense code (95 chars/line) hides ~1.6x the apparent volume, and front-end is the single biggest cost line. Vendors will want to use D3/ECharts, which the technology envelope forbids.
2. **Semantic-layer correctness (WP2).** Chasm/fan-trap refusal, ratio-of-sums totals, cross-grain stitching, and "every architecture answers identically" across 10 surfaces are subtle. Few engineers have built a semantic planner, and errors surface late as acceptance mismatches.
3. **Tableau/Power BI format fidelity and churn (WP8-10).** TMDL/PBIR and Tableau XML formats are partly undocumented and change between Desktop releases. The pinned versions (2.160, 2026.2/2026.3) will be superseded mid-project. The byte-for-byte DAX SVG Sankey and "to the cent" Desktop checks are brittle, and specialists are scarce.
4. **Dual implementations that must agree.** The in-page gate must match the kernel, browser and Python must agree on 1,242 computed values, and the chart engine must run in both the browser and Node. Divergence bugs multiply, and every kernel change forces changes in two places.
5. **Cross-platform installer and VM long tail (WP15/17).** PowerShell 5.1 vs 7, non-ASCII paths, private Python on 3 OSes, WSL lock-down, and QEMU in CI. Each failure is environment-specific, and CI on macOS/Windows is slow. This typically overruns 1.5-2x.
6. **Subjective visual acceptance (WP6, WP20, Studio polish).** Fourteen themes, 13 synthesised sound packs, motion tricks, animated explainers and 193 media assets have no objective "done". They invite iteration loops between client and vendor, and the reference has no automated tests for WP6.
7. **Testing-culture mismatch.** Mutation suites with several hundred enumerated breaks, known-bad twins for every check, byte-identical rebuilds and digests are rare in vendor practice. Either the cost rises (as estimated) or the vendor quietly under-delivers and disputes arise at acceptance.
8. **Integration coupling and key-person risk.** Everything derives from one tall store and one capability table read by exporters, plugins and the site. A change to either ripples through all 20 WPs. The conceptual model (two clocks, holds, gates, evidence ladder) lives in one or two heads. Losing the architect, or a vendor rotating staff, is a top cause of black-swan outcomes here.

**Also notable:**
- Plugins may behave differently in real hosts than in mocks.
- Licence-policy compliance applies to wrapped GPL/LGPL/Elastic tools.
- "Maturity" acceptance is ambiguous ("working prototype" vs "demo"). The contract should define it with the spec's numeric acceptance criteria.

---

## 10. Honest bottom line

- Rebuilding this System's functions at the same prototype maturity is a **~$7M, ~2-year, ~16-person job** for a competent US/UK boutique. It is **$2.4-3.1M** offshore or nearshore, at higher delivery risk, and **~$15M** through a Big-4/SI.
- Benchmarks say to budget **~$10M expected** at boutique rates, with a real (1-in-6) chance of something far worse.
- The breadth is the expensive part, not any one module. Twenty packages spanning a bitemporal kernel, a semantic planner, a library-free visual workbench, three BI ecosystems, cross-platform installers, VMs and a ~100k-word documentation set is the scope of a small product company's first two years.

---

## Sources

- Full Scale, offshore developer rates by country: https://fullscale.io/offshore-developer-rates-by-country/
- Clutch, software development pricing: https://clutch.co/developers/pricing
- FullStack, 2026 software development price guide: https://www.fullstack.com/blog/software-development-price-guide-hourly-rate-comparison
- FullStack, nearshore engineering economics 2026: https://www.fullstack.com/resources/nearshore-engineering-economics-2026
- South, nearshore development rates 2026: https://www.hireinsouth.com/post/nearshore-development-rates
- Consulting.us, consulting fees and rates: https://www.consulting.us/consulting-industry/fees-rates
- Unanswered.io, Big-4 consulting hourly rates: https://unanswered.io/guide/big-4-consulting-hourly-rates
- Built In, senior software engineer salary (US): https://builtin.com/salaries/us/senior-software-engineer
- McKinsey and Oxford, delivering large-scale IT projects: https://www.mckinsey.com/capabilities/tech-and-ai/our-insights/delivering-large-scale-it-projects-on-time-on-budget-and-on-value
- Flyvbjerg and Budzier, "Why Your IT Project Might Be Riskier Than You Think": https://arxiv.org/abs/1304.0265
- Standish CHAOS 2013 report: https://people.eecs.ku.edu/~saiedian/Teaching/811/Papers/Proj-Success-Failure/standish-2013-report.pdf
- Standish CHAOS (reproduction): https://simpleisbetterthancomplex.com/media/2016/10/chaos-report.pdf
- Datamation, why most BI projects fail: https://www.datamation.com/applications/most-business-intelligence-projects-fail-why/
- TechRepublic, 85% of big data projects fail: https://www.techrepublic.com/article/85-of-big-data-projects-fail-but-your-developers-can-help-yours-succeed/
- Construx, cone of uncertainty white paper: https://www.construx.com/wp-content/uploads/2019/02/CxWhitePaper_ConeOfUncertainty.pdf
- Wikipedia, cone of uncertainty: https://www.Wikipedia.org/wiki/Cone_of_uncertainty
