# Sales engineering and account review: where a free, Apache-2.0 data curation platform finds high-value adoption

**Product:** the System described in `/home/user/costest/spec.md` (WP1 to WP20), checked against the repository at `/home/user/derpybase` (README.md, STATUS.md, modules/README.md, docs/).
**Date:** 2026-12-05. **Role:** combined sales engineer and account executive.
**What "opportunity" means here:** the core is free, so value means adoption: segments, partner channels, services around the free core, grants and public programmes, and marquee demos.

---

## 0. Ground truth before any pitch

These facts decide most deals. Every one comes from the spec or the repo's own status records.

| Fact | Source | Effect on deals |
|---|---|---|
| All data is invented: a synthetic claims scenario with 160 members and about 22k store rows | spec §2; STATUS.md | Fine for demos. A buyer's first question, "show me on our data", cannot yet be answered with any reference case. |
| Nothing is production-grade, by the product's own records | spec §1.2 | Deals that need production go-live in the next quarter fail. |
| No access control, audience filtering, signed decisions or multi-user concurrency | spec WP1 known limits, §5 | Kills regulated finance (SOX), PHI-bearing healthcare, government ATO and AI-agent work over sensitive data. |
| Restricted-field suppression (k = 11) is presentation-level only, and the page embeds the store | spec WP3, §4.8 | The page cannot be published publicly as a privacy control. |
| Validated at about 22,000 rows in the browser; no warehouse pushdown | spec §4.11 | Enterprise-scale BI teams will not take this as a runtime layer. |
| Strongest evidence: kernel (4 rounds of external source review, run on a second machine); Tableau blend and improve modules opened in Tableau Desktop 2026.2 with every check sheet matching to the cent; Studio exports opened in Power BI Desktop 2.160 and Tableau 2026.2/2026.3 | STATUS.md rows 14, 25, 26; modules/README.md | This is the proof base to sell from. |
| Weakest evidence: Power BI modules, lint and publish have not been opened in the real tool or site; plugins run only in mocked hosts; no benchmark results | spec WP9, WP10, WP19; STATUS.md row 31 | Do not demo these as working in real hosts. |
| On `master`, `modules/` holds bi-blend, bi-improve, data-io, dossier and green. Power BI modules, lint, publish, plugins and the switchboard sit on the unmerged feature lines the spec counts | `ls /home/user/derpybase/modules`; spec §1.3 | Point evaluators at master only for what master actually holds. |

---

## 1. Market reference prices (what a free product displaces)

| Product | Price evidence | Source |
|---|---|---|
| Tableau Cloud | Creator $75, Explorer $42, Viewer $15 per user per month (Standard); Enterprise $115 / $70 / $35 | https://www.tableau.com/pricing/cloud |
| Tableau on-prem | Legacy on-prem subscriptions up 9 to 33%; about 5% renewal uplifts; no new perpetual licences since 2021 | https://www.ciodive.com/news/salesforces-on-prem-clients-face-cloud-migration-pressure-gartner/692130/ |
| Tableau packaging change | Capacity-based pricing and Tableau Next bundles (announced 2026-09-30) | https://www.tableau.com/blog/tableau-agentic-analytics-pricing-updates |
| Power BI | Pro $10 to $14, PPU $20 to $24 per user per month, from 2025-04-01 | https://theregister.com/2025/04/02/microsoft_power_bi_hikes/ |
| dbt Semantic Layer | About $100 per developer per month (Team) plus about $0.075 per queried metric | https://colrows.com/blogs/semantic-layer-pricing-comparison/ (vendor-authored) |
| Cube | $40 to $80 per developer per month plus compute units; Premium has a $10k annual commit; Core is free | same |
| AtScale | Negotiated; low tens of thousands to six figures a year | same |
| Looker | Vendr average about $150k a year | same |
| ThoughtSpot | Median about $92.5k a year | same |
| Collibra / Atlan | Median about $197k a year (Collibra) and about $50k a year (Atlan), per Vendr deals | https://www.costbench.com/compare/atlan-vs-collibra/ |
| BlackLine (finance close) | Vendr median about $40k a year; over 1,000 employees, about $541k a year on average | https://www.numeric.io/blog/blackline-pricing |
| Monte Carlo (data quality and observability) | Commissioned Forrester TEI: 358% ROI and $2.4M NPV for a composite $6B company | https://tei.forrester.com/go/montecarlo/dataaiobservabilityplatform |

---

## 2. Business requirement lines

Verdict key: **CAN DO NOW** means evidence exists in the spec or repo. **CLOSE** means a small, named gap. **GAP** means something missing that needs real effort. Effort figures are rough engineer-weeks at the product's current maturity, not production hardening.

### R1. "Single governed metric definitions across Tableau and Power BI"
- **Buyer and segment:** a BI centre-of-excellence lead in a mid-market or enterprise organisation that runs both tools, which is common after an acquisition or a partial migration.
- **Value:** the alternatives are commercial semantic layers: AtScale (six figures), Looker (about $150k a year), dbt Semantic Layer (about $100 per developer per month plus metric queries), Cube Premium ($10k commit). A free layer that writes native `.tds/.twb` and `.pbip/TMDL` files with a per-item compatibility receipt avoids a runtime middle tier altogether.
- **Capabilities:** WP2 (measure semantics, ratio-of-sums, planner refusals); WP8 (export plus compatibility receipt, opened in both Desktops); WP10 modules 1 and 5 (metadata on your database for Tableau and Power BI). Repo: `modules/bi-blend/`, STATUS.md rows 25 and 26.
- **Verdict: CLOSE.** Tableau is proven in Desktop against live Postgres. The Power BI module (WP10 #5) is validated only against TOM and has not been opened in Desktop. Shared dimensions across two facts, multi-column keys and Power BI service/Fabric publish are not built (spec §5). Gap: Desktop run of the Power BI modules plus Fabric publish, about 2 to 4 weeks.

### R2. "Audit and improve our existing Tableau data sources; catch misleading workbook calcs"
- **Buyer and segment:** a Tableau admin or analytics engineer at a Tableau shop facing the 9 to 33% on-prem increases and renewal uplifts (CIO Dive). Consulting firms that sell Tableau health checks.
- **Value:** a free first-day win without changing tools. It fits a services play: "we improve your `.tds` in place, with a review file and receipts."
- **Capabilities:** WP10 #2 (improve `.tds/.tdsx` in place: 34 tests, 36 of 36 mutations, opened in Desktop 2026.2 to the cent); WP10 #3 (four lint rules, each with "must not flag" twins). Repo: `modules/bi-improve/`.
- **Verdict: CAN DO NOW** for improve. Lint is a first pass, not run against real workbooks. Gap: a run on a few real, anonymised customer workbooks.

### R3. "Lineage and provenance for every reported number"
- **Buyer and segment:** a data governance lead or CDO office, and regulated reporting teams (insurance, health plans, public statistics).
- **Value:** catalogue and lineage tools cost about $50k (Atlan) to about $197k (Collibra) a year. Here, provenance is per row and per number, not per table, and every tile and export carries a receipt.
- **Capabilities:** WP1 (source, origin, approval, two clocks, supersession on every row); WP7 lineage (file digest → raw cells → gate steps → store rows → every consuming view); §4.2 receipts on every view and export; WP3 field pages.
- **Verdict: CAN DO NOW** for data that passes through the System. **GAP** for lineage across a customer's existing warehouse and dbt estate: reading dbt manifests is "listed only" (WP11, §5), and there is no OpenLineage emitter. About 3 to 5 weeks.

### R4. "Data-quality hold queue with human approval"
- **Buyer and segment:** data operations and stewardship teams in claims, finance and master data.
- **Value:** the commissioned Monte Carlo TEI reports 80 to 90% faster issue resolution and about $1.25M of avoided downtime losses. Most observability tools alert. This one holds the value, keeps it out of totals with a count, and releases it only through a scoped decision.
- **Capabilities:** WP1 holds (code plus reason, released only by a covering decision in the same unit); WP2 build-time holds (reversed spans, orphans, header/line mismatch, source disagreement); WP7 Curate tab (choice cards, in-browser gate checked against the kernel, 9 of 9 agreement); §4.1 honest results.
- **Verdict: CAN DO NOW** for one steward on one machine. **GAP** for team use: no authenticated approvers, no signed decisions, no assignment or notification workflow. That kills any SOX or regulated sign-off. About 6 to 10 weeks for basic auth, roles and signed decisions.

### R5. "BI migration: Tableau to Power BI"
- **Buyer and segment:** IT and finance leaders consolidating onto Microsoft 365 or Fabric. Price spread: Power BI Pro $14 against Tableau Creator $75, Explorer $42 and Viewer $15. Microsoft's marketplace lists many paid Tableau-to-Power BI assessments and accelerators (MAQ Software, WinWire, Avanade, Pomerol, KPI Partners), which is clear evidence of demand.
- **Value:** the costly part of migration is re-deriving and re-validating calculations. The System's X-ray imports `.tds/.twb`, keeps opaque formulas verbatim, flags unresolved items, writes `.pbip/TMDL`, and shows per target which visual cues survive.
- **Capabilities:** WP8 (import X-ray; export; "See what survives" panel; check sheets per expected value); WP10 #2 and #6 (round trips that read files as rows).
- **Verdict: CLOSE** for the semantic-model and validation portion, sold as a migration receipt and check-sheet kit next to an SI. **GAP** for report and dashboard conversion: there is no `.twb` → PBIR report-page translator, and the Tableau dashboard writer is out of scope. About 8 to 12 weeks for a credible first pass.

### R6. "AI-agent-ready governed data (agents must not invent metrics or join wrongly)"
- **Buyer and segment:** a data platform lead piloting LLM analytics.
- **Value:** the GROUND paper (arXiv 2608.26157) measured any-hallucination rates of 0.79 for direct LLMs, 0.54 for schema-RAG, 0.40 for semantic definitions alone, and 0.00 with enforced policy plus validate-and-retry. Cube, Atlan and Strategy all now market MCP access to governed metrics. Ossie YAML carries an `ai_context` section.
- **Capabilities:** WP2 output gate and planner (refuses ambiguous joins, fan-out and chasm traps; excludes immature periods; attaches caveats); WP3 deterministic request box with a visible step log; WP16 assistant handover kit; WP19 benchmark harness.
- **Verdict: CLOSE.** The refusal logic is the differentiator and already exists. Missing: an MCP or HTTP tool server over the output gate, about 2 to 4 weeks. Note that the same paper shows semantics alone do not stop row-level leaks, so the access-control gap (Gap 1 below) blocks anything over sensitive data.

### R7. "Prior-authorization and claims analytics (CMS-0057-F metrics, PMPM, eligibility)"
- **Buyer and segment:** small Medicare Advantage plans, Medicaid MCOs, QHP issuers and state employee health plans. CMS-0057-F requires impacted payers to post prior-authorization metrics publicly every year (the first set was due 2026-03-31) and to build Prior Authorization APIs by 2027-01-01. Delaware's Health Data Warehouse RFP (contract from 2026-07-01; about 130k covered lives; feeds from Highmark, Aetna, CVS Caremark and others) scores per-feed quality review, dashboards and an AI roadmap.
- **Value:** these buyers pay incumbents for warehousing plus analytics. A free, reproducible reference implementation gives TPAs, small plans and state analysts a starting point.
- **Capabilities:** the whole reference scenario is claims (spec §2: 3 payers, eligibility, claim versions, planted anomalies); WP2 PMPM by payer, member-month and chasm-trap refusal; WP12 prior-authorisation app; WP4 patient flows and journeys; WP3 k = 11 suppression (CMS-style).
- **Verdict: CLOSE as a demo or reference kit. GAP for production.** There are no X12 837/835 or FHIR intake connectors, no PHI controls, no access control, and suppression is presentation-only. A HIPAA deal dies at security review. FHIR or 837 intake is about 4 to 6 weeks; a security model is Gap 1.

### R8. "Show what we believed and reported at the time" (bitemporal as-of and restatement)
- **Buyer and segment:** insurance reserving and actuarial teams (claims runout and IBNR), finance restatement, public statistics revision tracking.
- **Value:** auditors and regulators ask "what did you know when you reported X". Few BI tools model two clocks natively.
- **Capabilities:** WP1 `believed(T, D)` with monotonic recorded time; WP3 belief-over-time view and prior-cutoff ghost; WP7 two-clock bars, runout triangle and three-cutoff self-check; WP12 as-of clock with replay.
- **Verdict: CAN DO NOW** on invented data. This is a rare differentiator with strong proof. Caveat: recorded time is caller-supplied (WP1 known limit), so it is not tamper-evident without signing.

### R9. "Offline or air-gapped analytics"
- **Buyer and segment:** defence and intelligence units, field researchers, labs, journalists and NGOs. Demand shows in hyperscalers' air-gapped offerings, for example Google Distributed Cloud air-gapped holding a DoD IL6 authorisation.
- **Value:** the workbench is a single self-contained HTML file with no network calls (§4.7), the home app listens on 127.0.0.1 behind a token, and a one-command local VM appliance exists (WP15).
- **Capabilities:** WP3, WP17 (installers, CI on macOS, Ubuntu and Windows), WP15 personal appliance, §4.7.
- **Verdict: CAN DO NOW** technically. **GAP** for accredited environments: unsigned launchers, no SBOM, STIG or FIPS posture, no access control, and installers use `curl | sh`. About 3 to 6 weeks for signing, SBOM and an offline bundle. Accreditation is a separate, larger effort.

### R10. "Licence-safe data in and out to Postgres, Parquet and Excel, with documented columns"
- **Buyer and segment:** small data teams and public-sector analysts who need repeatable loads with documentation.
- **Value:** replaces hand-written ETL. Every export is read back and compared with the store, and `COMMENT ON` is written for every column.
- **Capabilities:** WP11 (19 connectors built and tested; 65 tests on live Postgres 16; 68 of 68 mutations; dlt, Singer and Airbyte wrapped; licence policy enforced by a test). Repo: `modules/data-io/`.
- **Verdict: CAN DO NOW.** Snowflake and lake destinations are built but untested. SQL Server, Databricks and BigQuery are missing.

### R11. "Our semantic model must use an open standard (Ossie / OSI), not one vendor"
- **Buyer and segment:** enterprises following Snowflake, Salesforce and dbt's Open Semantic Interchange, now Apache Ossie (incubating), YAML spec at `apache/ossie`.
- **Value:** riding a standard gives a free tool distribution through converter lists.
- **Capabilities:** dictionary rows (WP1) already hold meaning, type, unit, grain and owner; WP2 measure semantics map closely to Ossie metrics and relationships.
- **Verdict: GAP.** No Ossie import or export yet. About 2 to 4 weeks for a converter.

### R12. "Publish small-cell-safe aggregates (public health, Medicaid dashboards)"
- **Buyer and segment:** state public-health and Medicaid analytics offices.
- **Capabilities:** WP3 restricted fields (k = 11, complementary suppression on the map, masking in drill and receipts).
- **Verdict: GAP.** The page embeds row-level data, so suppression is cosmetic. A build-time suppressed-aggregate emitter (server-side suppression, out of scope per §5) is needed before anything is published. About 3 to 4 weeks.

### R13. "Self-service app building from tables (trackers, service desk, catalogue, CRM)"
- **Buyer and segment:** operations teams in small organisations; citizen developers.
- **Capabilities:** WP12 engine (an app is about 50 CSV lines; 122 checks; browser and Python agree on 1,290 values; injection and gate-bypass packs blocked); 6 sample apps.
- **Verdict: CAN DO NOW** for single-user prototypes. **GAP** for teams: no concurrent editing, users or permissions. No competitor price evidence was gathered for this line.

### R14. "Audit-ready close for finance"
- **Buyer and segment:** controllers and FP&A at mid-market firms (BlackLine median about $40k a year; about $541k a year above 1,000 employees).
- **Capabilities:** WP12 finance-close pack plus blend build; WP1 replace-and-archive corrections and two clocks; receipts.
- **Verdict: GAP.** Demo only. No ERP or GL connectors, no reconciliation matching engine, no segregation of duties, no signed approvals. Auditors will not accept unsigned, unauthenticated approvals. More than 3 months of work.

### R15. "Benchmark and evaluate AI or automated curation tools on a known answer key"
- **Buyer and segment:** AI vendors, research groups and procurement teams evaluating agents.
- **Capabilities:** WP19 (sealed key, digest commitment, `correlate`, 13 starters, cold-start kit).
- **Verdict: CLOSE.** The harness exists but has **no results**. Owed: actual runs across several model families, about 2 to 3 weeks.

---

## 3. Ranked top 10 (value × fit × proof-ability)

| # | Requirement | Segment | Verdict | Why this rank |
|---|---|---|---|---|
| 1 | Single governed metrics across Tableau and Power BI (R1) | Dual-BI enterprises, BI CoEs | close | Highest dollar displacement (AtScale, Looker, dbt SL); Tableau side already proven in Desktop to the cent |
| 2 | Improve and lint existing Tableau data sources (R2) | Tableau shops facing price rises; Tableau consultancies | can_do | Most proven module; no rip-and-replace; natural services wedge |
| 3 | Tableau to Power BI migration receipt (R5) | Organisations consolidating on Microsoft | close | Large, active SI market; validating calculations is the costly step |
| 4 | Lineage and provenance per number (R3) | Governance and regulated reporting | can_do | Unusual depth (row to number); cheap to prove on the reference build |
| 5 | AI-agent-ready governed data (R6) | Platform teams piloting LLM analytics | close | Hottest budget line; refusal planner exists; MCP wrapper is small |
| 6 | DQ hold queue with human approval (R4) | Data ops and stewardship | can_do | Unique "hold, don't drop" model; blocked at team scale by auth |
| 7 | Bitemporal as-of and restatement (R8) | Insurance reserving, finance, statistics | can_do | Rare differentiator, fully demoable |
| 8 | Claims and prior-auth analytics reference (R7) | Small payers, state health plans, TPAs | close | Reference data is already claims; CMS-0057-F gives a deadline; production blocked by PHI and security |
| 9 | Open-standard semantic interchange (R11) | Ossie adopters | gap | Small effort, large distribution lever |
| 10 | Offline and air-gapped analytics (R9) | Defence, field and research | can_do | Technically strong; accreditation is the blocker |

---

## 4. Three partnerships worth a call

1. **Apache Ossie (incubating; formerly Open Semantic Interchange: Snowflake, Salesforce, dbt Labs and others).** Contribute an Ossie ↔ dictionary-rows converter to `apache/ossie-converters`, plus the honest-result conventions (held counts, ratio-of-sums, chasm-trap refusal) as a proposal. The pitch is that the System is a free reference implementation that writes Ossie models into native Tableau and Power BI files with receipts. Sources: https://ossie.apache.org/ , https://thenewstack.io/snowflake-salesforce-launch-new-standard-to-unify-data-for-ai/
2. **A Microsoft-marketplace Tableau-to-Power BI migration SI** (for example MAQ Software, WinWire, Pomerol or KPI Partners, which all list paid assessments and accelerators). The System gives them a free validation and check-sheet layer, with "what survives" receipts, and they bring real customer workbooks. That closes Gap 3 (real-world proof) through paid services. Sources: https://marketplace.microsoft.com/en-us/product/winwire-1937601.tableau-to-power-bi-migration-services-4-week-poc , https://marketplace.microsoft.com/da-dk/product/maqsoftware.tableaupbibasicmigration
3. **dltHub (dlt, open source).** The System already wraps dlt pipelines and destinations under its licence policy (WP11). A joint "governed landing" recipe (dlt source → gate with holds → Postgres with column comments → Tableau/Power BI files) gives the System dlt's user base, and gives dlt a governance story. Source: spec WP11; repo `modules/data-io/`.

**Programme, not a partner:** NSF **PESOSE** (NSF 26-506): Track 1 up to $300k for one year, Tracks 2 and 3 up to $1.5M for two years, about $40M in total. Deadlines are 2027-03-02 and then every September and March. It requires an eligible US organisation (a university OSPO or a US-owned company), not an individual. Source: https://www.nsf.gov/funding/opportunities/pesose-pathways-enable-secure-open-source-ecosystems/nsf26-506/solicitation

---

## 5. Three marquee demos to build next

1. **"One number, two tools, one receipt."** Governed PMPM (a ratio of sums) and a held-count metric defined once. Export to Tableau and Power BI, open both live against Postgres, show every check sheet matching, plus the compatibility receipt and an Ossie YAML export. Owed first: a Desktop run of the Power BI modules, the Tableau Sankey re-run (spec WP8), and the Ossie converter. Proves R1, R5 and R11.
2. **"The governed agent refuses."** An MCP server over the WP2 output gate. Run it side by side with plain text-to-SQL on the reference scenario: ask "member-months by claim specialty" (a chasm trap) and "PMPM including immature months". Score both with the WP19 harness against the sealed key, GROUND-style. Publish the hash-committed results. Proves R6 and R15, and gives the first real benchmark numbers.
3. **"CMS-0057-F prior-auth metrics kit, synthetic data."** The prior-auth app (WP12) plus a metrics page: approval and denial rates, decision-time percentiles, per-number lineage, and an as-of view showing what was posted on 2026-03-31 against today. Add build-time small-cell suppression so the published artefact contains only aggregates. Label it clearly as synthetic. Proves R7, R8, R3 and R12, and speaks directly to small payers and state analysts.

---

## 6. The five biggest gaps blocking most opportunities

| # | Gap | Blocks | Rough effort |
|---|---|---|---|
| 1 | **No identity, access control or multi-user model:** no auth, roles, row-level security, signed or scoped decisions, or concurrent editing | R4 at team scale, R6 over sensitive data, R7 production, R12, R13 teams, R14, all government ATO | 8 to 12 weeks for a basic, reviewed model; much longer to production |
| 2 | **No real-world proof:** invented data only, no real users, plugins only in mocks, Power BI modules not opened in Desktop, no benchmark results, review mostly within one model family | Every enterprise evaluation ("show me on our data") | 4 to 8 weeks with 2 or 3 design partners; ongoing |
| 3 | **Scale and warehouse reach:** validated at about 22k rows in the browser; no query pushdown; Snowflake untested; SQL Server, Databricks and BigQuery absent | R1, R3 and R5 at enterprise scale; any runtime-layer positioning | 6 to 10 weeks for pushdown to Postgres/DuckDB/Snowflake plus tests |
| 4 | **No interop with incumbents' semantic definitions:** dbt manifest and MetricFlow, LookML and Ossie import; Power BI service/Fabric publish; `.twb` → PBIR report conversion | R1, R3, R5, R11 | 2 to 4 weeks each for Ossie and dbt import; 8 to 12 weeks for report conversion |
| 5 | **No server or API surface and no procurement hardening:** no MCP or HTTP API; unsigned launchers; no SBOM; `curl \| sh` installs; no external security review | R6, R9, government and enterprise security reviews | 2 to 4 weeks for MCP; 3 to 6 weeks for signing, SBOM and review |

---

## 7. Where a deal dies today (say it before the buyer does)

- **"We need it live on PHI or financial data next quarter."** No. There is no security model, and suppression is cosmetic.
- **"Replace our semantic layer for 500 analysts on Snowflake."** No. Scale, pushdown and multi-user are all missing.
- **"Convert our 300 Tableau dashboards to Power BI."** Not the dashboards. The System validates the semantic model and calculations and shows what survives. Pair it with an SI.
- **"Will the Power BI visual run in our tenant?"** Unproven. It ran only in a mocked host, with 11 open lint errors in the hybrid cards.

## Sources

- Tableau pricing: https://www.tableau.com/pricing/cloud
- Tableau agentic and capacity pricing, 2026-09-30: https://www.tableau.com/blog/tableau-agentic-analytics-pricing-updates
- Tableau on-prem price pressure: https://www.ciodive.com/news/salesforces-on-prem-clients-face-cloud-migration-pressure-gartner/692130/
- Power BI price rise: https://theregister.com/2025/04/02/microsoft_power_bi_hikes/
- Semantic layer pricing (vendor-authored): https://colrows.com/blogs/semantic-layer-pricing-comparison/
- Collibra and Atlan pricing: https://www.costbench.com/compare/atlan-vs-collibra/
- BlackLine pricing: https://www.numeric.io/blog/blackline-pricing
- Monte Carlo TEI (vendor-commissioned): https://tei.forrester.com/go/montecarlo/dataaiobservabilityplatform
- GROUND paper: https://arxiv.org/pdf/2608.26157
- Semantic layer for AI agents: https://cube.dev/articles/semantic-layer-for-ai-agents-2026 ; https://atlan.com/know/ai-agent/semantic-layer/mcp-semantic-layer-for-ai-agents/
- CMS-0057-F: https://www.cms.gov/newsroom/fact-sheets/cms-interoperability-prior-authorization-final-rule-cms-0057-f
- Delaware Health Data Warehouse RFP: https://dhr.delaware.gov/benefits/sebc/documents/2025/0729-health-data-warehouse-rfp.pdf
- Apache Ossie / OSI: https://ossie.apache.org/ ; https://thenewstack.io/snowflake-salesforce-launch-new-standard-to-unify-data-for-ai/ ; https://www.snowflake.com/en/blog/open-semantic-interchanges-specs-finalized/
- Tableau-to-Power BI SI offerings: https://marketplace.microsoft.com/en-us/product/winwire-1937601.tableau-to-power-bi-migration-services-4-week-poc ; https://marketplace.microsoft.com/da-dk/product/maqsoftware.tableaupbibasicmigration ; https://marketplace.microsoft.com/en-sa/product/kpipartners.powerbi_migration_accelerator
- Air-gapped demand: https://cloud.google.com/blog/topics/public-sector/google-distributed-cloud-gdc-gdc-air-gapped-appliance-achieve-dod-impact-level-6-il6-authorization
- NSF PESOSE: https://www.nsf.gov/funding/opportunities/pesose-pathways-enable-secure-open-source-ecosystems/nsf26-506/solicitation ; POSE awards: https://www.nsf.gov/tip/updates/nsf-invests-nearly-8-million-inaugural-cohort-open
