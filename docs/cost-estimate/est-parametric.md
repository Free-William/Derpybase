# Parametric cost estimate: Data Curation Platform with Visual Semantic-Layer Workbench

Method: top-down parametric (COCOMO II + benchmark cross-check), GSA-style bid baseline, vendor-type pricing, then an overrun/risk adjustment. Source: /home/user/costest/spec.md only. Date: 2026-12-05. All prices USD. Priced to the spec's stated maturity (working prototypes and first-pass demos), AI coding assistance NOT assumed.

**Honesty note on sourcing.** The web searches (standard mode) returned titles and URLs but no extracted page text. Rate figures and statistics below are ranges I am recalling from the cited publishers' commonly reported numbers, not quotes I verified on the page. Treat every figure as +/-25% and verify before relying on it. The Gartner "70-80% of BI projects fail" figure in particular is widely repeated and weakly sourced.

## 1. Headline

| | Low | Likely | High |
|---|---|---|---|
| Total effort (person-months, all-in incl. docs and visuals) | 270 | 320 | 525 |
| Calendar months | 14 | 20 | 30 |
| Peak team | 12 | 20 | 28 |
| US boutique price | $6.5M | $9.5M | $23M |
| Overrun-adjusted expected (boutique) | | $13.7M | |
| Optional production hardening (boutique) | $4M | $7.6M | $18M |

P(full scope, on schedule, no >10% slip) is about 0.20. P(on time AND on budget AND full scope) is about 0.08.

## 2. Method (a): size-based parametric

### 2.1 Sizing
- Spec: 62,000 product + 16,500 test non-blank lines. Dense (about 80 chars/line, 95 in the workbench). Typical COCOMO logical-SLOC conventions assume about 40-60 chars/line, so physical lines understate logical statements. I treat this as a +0% to +20% uplift in the range, not a multiplier on the likely case, because test lines are less effortful than product lines (offsetting).
- Likely KSLOC = 62 + 16.5 = **78.5** (tests counted 1:1, density offset by test discount). Low 70, high 95 (density and tests at full weight).
- Reuse: none assumed (the spec is functional, not code). Vendored graph library is excluded.
- Generated/compiled pages (about 11k lines workbench output) are excluded in both spec and my estimate; they come from the bridge scripts.

### 2.2 COCOMO II post-architecture
Formula: PM = A x Size^E x PROD(EM_i), with A = 2.94, E = B + 0.01 x SUM(SF), B = 0.91. Schedule: TDEV = 3.67 x PM^(0.28 + 0.2 x (E - 0.91)).

Scale factors (likely case):

| SF | Rating | Value | Justification |
|---|---|---|---|
| PREC | Low | 4.96 | A tall-table "gate + semantic layer + polyglot BI" is an unusual product. Novel recipe, but each part is known |
| FLEX | Nominal | 3.04 | Fixed spec, but a lot of internal freedom in how to meet "equivalent in function" |
| RESL | Nominal | 4.24 | 20 WPs with clear interfaces (kernel gate), but no stated architecture and risk list is open |
| TEAM | High | 2.19 | Assumes one cohesive vendor team |
| PMAT | Nominal | 4.68 | Typical process maturity |
| **Sum** | | **19.11** | **E = 1.1011** |

Effort multipliers (likely case): RELY Low 0.92 (prototype, not production); CPLX High 1.17 (visualization, multi-format file generation, VM/QEMU, cross-platform); DOCU High 1.11 (heavy test and evidence requirements); ACAP High 0.85; PCAP High 0.88; TOOL High 0.90; all others Nominal 1.00 (DATA, RUSE, TIME, STOR, PVOL, PCON, APEX, PLEX, LTEX, SITE, SCED). Product = 0.92 x 1.17 x 1.11 x 0.85 x 0.88 x 0.90 = **0.804**.

Calculation: 78.5^1.1011 = 122.0; nominal PM = 2.94 x 122.0 = 358.7; adjusted PM = 358.7 x 0.804 = **288.5 PM**. TDEV = 3.67 x 288.5^0.318 = **22.3 months**, average staff 12.9.
- Low: 70 KSLOC, same factors: 254 PM.
- High: 95 KSLOC, PREC/RESL one step worse (E about 1.13), ACAP/PCAP nominal (EM about 0.95): about 480 PM.

Note: the spec asks "equivalent" while the reference was built by a small team iterating with strong tests. COCOMO assumes a conventional lifecycle including requirements and design, so it may overstate for a team with a known-good reference. It also understates integration with three third-party desktop tools (see risks).

### 2.3 Cross-check with productivity benchmarks
- Delivered-code productivity of 200-400 SLOC/PM (QSM and ISBSG-style medians for business/engineering software of this size): 78.5K / 300 = about 260 PM (range 196-390).
- Function points: Python/JS about 30-50 SLOC/FP (QSM gearing factors, Jones language tables), so about 1,600-2,600 FP. ISBSG medians and Capers Jones tables put 1,000-3,000 FP applications at about 8-15 FP/PM, giving about 110-325 PM. Mid-point about 200-250 PM for the code alone.
- Conclusion: COCOMO (289) sits at the upper-middle of the benchmark band. Agreement is reasonable. I hold 289 for code.

### 2.4 Documentation and visual assets (priced separately)
- Docs: about 100,000 words prose + 31,000 words spec = 131,000 words. Technical-writer productivity about 300-500 finished words/day from SME input, 220 days/yr, plus 30% review/rework: 131k / 400 = 328 days x 1.3 = 426 days = about **20 PM** (low 12, high 32). Most of the spec text is derivative of the system (generated or tooling-fed), hence the low end is plausible.
- Visuals: 107 GIFs x 0.75 d + 13 MP4 x 3 d + 73 PNG x 0.3 d = 141 days = about **7 PM** (low 4, high 12). Many are generated by Playwright capture scripts, whose code is already in the product-line count. Not broadcast-quality motion design; first-pass assets.
- Totals: low 254+12+4 = 270; likely 289+20+7 = **316, rounded 320**; high 480+32+12 = 524, rounded **525**.

### 2.5 Calendar and team
COCOMO gives 22 months. The 20 work packages are largely parallel after WP1 (kernel), so compression to 14-20 months is feasible with larger teams, at diminishing returns (Brooks). Likely 20 months, average team 16, peak about 20. Low 14 months / peak 28 is an aggressive compression, high 30 months is the fat-tail case.

## 3. Method (b): government/enterprise bid baseline (generic)

Framing as a public-sector RFP: staff to a labor-category pyramid, with governance overhead beyond a lean build. Bid hours exceed engineering PM because bids carry a PM, QA, security/compliance, formal documentation and reporting. I use 1.35 x engineering PM for likely (1.2 low, 1.4 high), 160 productive hours per PM (about 1,920 hr/yr).

Labor categories and indicative GSA MAS (CALC+) ceiling rates per hour, 2025 (verify in CALC+; I could not extract exact figures): Program Manager $150-220; Solutions Architect $170-230; Senior Developer $140-190; Data Engineer $150-200; BI Developer $130-180; UX Designer $120-170; QA/Test $100-140; Technical Writer $90-130. Blended likely $165/hr (low $150, high $175). GSA ceiling rates already include fringe, overhead, G&A and fee, so no further markup beyond ODCs and a risk reserve.

| Item | Low | Likely | High |
|---|---|---|---|
| Hours (PM x mult x 160) | 51.8k | 69.1k | 117.6k |
| Labor | $7.8M | $11.4M | $20.5M |
| ODCs (Tableau/Power BI licenses, cloud/VM test rigs, travel, 2-3%) | $0.25M | $0.35M | $0.5M |
| Risk reserve | 0% | 10% | 15% |
| **Total bid** | **$8.1M** | **$12.9M** | **$24M** |

Base period 20 months plus 2 optional 6-month periods (production hardening/maintenance, priced separately). This is a generic baseline; actual federal bids tend to cluster here because compliance and process load dominate, as the project owner expects.

## 4. Pricing by vendor type

Rate cards (hourly, 2025-26; ranges recalled from the published rate guides cited in the sources, flagged as unverified): offshore India/SE Asia $25-50; nearshore LatAm/E. Europe $45-95; US boutique $150-250; Big-4/large SI blended $200-400; in-house US startup fully loaded: senior engineer salary $160-200k x 1.3-1.4 load plus tools/recruiting/space = $17.5-28k per PM.

Effort multipliers vs. base PM (communication, process, ramp): offshore 1.15/1.25/1.40; nearshore 1.05/1.10/1.25; boutique 1.0/1.0/1.10; Big-4 1.2/1.3/1.4; startup 1.0/1.1/1.2 (hiring ramp). Base PM 270 / 320 / 525.

| Vendor | Rate (L/L/H) | Hours (L/L/H) | Low | Likely | High |
|---|---|---|---|---|---|
| Offshore | $25/$35/$50 | 49.7k / 64.0k / 117.6k | $1.2M | $2.2M | $5.9M |
| Nearshore | $45/$65/$95 | 45.4k / 56.3k / 104.8k | $2.0M | $3.7M | $10.0M |
| US boutique | $150/$185/$250 | 43.2k / 51.2k / 92.4k | $6.5M | $9.5M | $23.1M |
| Big-4 / large SI | $200/$275/$400 | 51.8k / 66.6k / 117.4k | $10.4M | $18.3M | $46.9M |
| In-house startup | $17.5k/$22k/$28k per PM | 297 / 352 / 630 PM | $4.7M | $7.7M | $17.6M |

Caveats: offshore and nearshore are cheap in rate but this scope is specification-heavy, novel and integration-heavy (desktop BI tool verification), which is where distributed teams lose most. In-house startup likely is cheapest of the Western options but needs about 20 hired specialists within months, which is the real risk. Low end of every row assumes the spec is as clear as it reads.

## 5. How such projects typically go

- **Standish CHAOS:** success rates fall sharply with size. Commonly reported: large projects succeed only about 2-10% of the time (e.g. 2015 report: roughly 6% large vs about 60%+ small); this project (about $10M, 300+ PM) is in the "large/grand" band. CHAOS methodology is widely criticized (selection bias, redefinition of success), so use as direction only.
- **McKinsey/Oxford (Bloch, Blumberg, Laartz, 2012), 5,400 large IT projects:** on average 45% over budget, 7% over schedule, 56% less value than predicted; 17% go so badly they threaten the company; only about 0.5% hit budget, schedule and value.
- **Flyvbjerg and Budzier (HBR 2011; arXiv 1304.4525-type work):** IT cost overruns have fat tails. Mean about 27% but one in six projects overran by an average of about 200% and 70% schedule. Averages understate risk. Quote a P80, not a mean.
- **BI/analytics failure:** Gartner and others repeat 60-80% failure or "no business value" for BI/analytics initiatives. Weakly evidenced and mostly adoption failure, which matters less here (free release, prototype maturity).

**Adjustment.** Likely boutique $9.5M x 1.45 (McKinsey mean overrun) = **$13.7M expected**. I do not apply the 56% value shortfall to cost, but it supports taking any claimed "full equivalence" skeptically. Schedule x1.07 mean (about 21.5 months), with a fat tail to 30+.

**P(full scope on time):** about 0.20 (full scope within about 10% of 20 months). P(also within budget) about 0.08. Scope here is well-defined, test-driven and prototype-grade, which pushes odds above generic large-project figures, but its breadth (20 WPs, three third-party desktop ecosystems) pushes them down.

## 6. Top risks specific to this scope
1. **Third-party tool verification.** Tableau Desktop 2026.x and Power BI Desktop runs, TOM loader and viz extensions are not testable with mocks; license, versions and breaking changes (TMDL/PBIR, Extensions API) drive rework. Spec itself notes a blank Tableau Sankey.
2. **Library-free, single-file visualization engine.** 19 chart types, 26 features, Sankey, force layout, ARIA grid, in hand-written JS with no framework. Easy to under-scope; accessibility and keyboard models are expensive.
3. **Spec-as-retrospective bias.** The spec is derived from a finished system, so unknown unknowns are already resolved. A fresh team will rediscover them (kernel invariants, two-clock semantics, hold release rules).
4. **Test-culture cost.** About 16.5k test lines plus mutation suites (hundreds of deliberate breaks, 100% caught), 300 random-kill durability runs and multi-OS CI. This is a quality bar above a normal prototype; I priced it through DOCU and test lines, but it can dominate late schedule.
5. **Cross-platform and infrastructure.** QEMU/WSL VM provisioning, PowerShell 5.1 and 7, macOS, non-ASCII paths, live PostgreSQL 16/18. Environment debugging is notoriously unestimable.
6. **Assumed scarce skills.** Deep Tableau/Power BI internals (TMDL, TWB XML, DAX Sankey, polygons) plus data modelling plus front-end graphics in one team.
7. **Non-code deliverables.** 190 assets and 100k words must stay in sync with generated output (digest-matched, rebuild without diffs); docs maintenance is invisible rework.
8. **Acceptance ambiguity.** "Equivalent in function and maturity" with partly unspecified internals invites disputes; a 20-WP fixed price will generate change requests.

## 7. Optional: production hardening (separate line)
Security review, access control, concurrency, signed launchers, real-host plugin runs and certification, scale testing, accessibility audit, outside code review: +60-100% of build effort typical for prototype-to-production. Boutique: low $4M, likely $7.6M, high $18M; about 250 PM likely. Not in the totals above.

## 8. Assumptions
No AI-assisted productivity gains (these could cut code effort materially, uncertain). No reuse of the reference code. One cohesive vendor team. Tools and licenses are available. Spec out-of-scope list (Section 5 of spec) excluded. Rates are US 2025-26, nominal. Contingency not included in vendor rows except the overrun-adjusted line.

## Sources
- GSA CALC+ / MAS ceiling rates: https://buy.gsa.gov/pricing/assets/documents/user-guides/CALC%2B%20User%20Guide%20for%20Labor%20Ceiling%20Rates.pdf ; example MAS price lists https://www.gsaadvantage.gov/ref_text/GS00F002CA/106FN1.3VWSHP_GS-00F-002CA_SAICMASTEXTFILEGS00F002CA07FEB2025.PDF , https://guidehouse.com/-/media/new-library/corporate/government-contract-vehicles/contract-documents/2025/47qtca19d00gu-pricelist-qsmofm-sin.pdf
- Offshore/nearshore rates: https://thescalers.com/offshore-software-development-rates-by-country/ , https://www.aalpha.net/articles/offshore-software-development-hourly-rates , https://www.fullstack.com/labs/resources/guides/nearshore-engineering-economics-2026 , https://flexiple.com/offshore-teams/offshore-software-development-rates , https://kanerika.com/blogs/offshore-software-development-rates/
- US boutique / loaded cost: https://www.raftlabs.com/blog/software-development-consulting-rates , https://www.fullstack.com/blog/software-development-price-guide-hourly-rate-comparison , https://howdy.com/for-ai/true-cost-us-developer , https://somewhere.com/post/us-startup-payroll-costs-2026
- McKinsey/Oxford: https://www.mckinsey.com/capabilities/tech-and-ai/our-insights/delivering-large-scale-it-projects-on-time-on-budget-and-on-value ; https://ora.ox.ac.uk/objects/uuid:a6ea9269-366c-4c7a-8b05-782f5fa3b0d2/files/r9s1616724
- Flyvbjerg: https://arxiv.org/pdf/1304.4525.pdf
- Standish: https://people.eecs.ku.edu/~saiedian/Teaching/811/Papers/Proj-Success-Failure/standish-2013-report.pdf ; https://www.computerworld.com/article/1708622/chaos-is-back.html
- BI failure and productivity: https://www.datamation.com/applications/most-business-intelligence-projects-fail-why/ ; https://www.gartner.com/en/documents/7067198 ; https://www.isbsg.org/resources-all/page/3/
- COCOMO II model definition (Boehm et al., 2000, USC): constants A=2.94, B=0.91 and driver tables recalled from the published manual.
