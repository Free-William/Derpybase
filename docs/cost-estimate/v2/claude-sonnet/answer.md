# Blind estimate: Sonnet family, PARAMETRIC lens (read 2026-12-19)
Inputs: spec.md only (sha c4f3332d…a50b9 as named in brief) + web pages listed in §Sources. Script: `cocomo.py` (run `python3 -I cocomo.py`). seal.txt sha256 = f998ff8846315a8b854ba215b9d9408800f1a872454d14094d35c142d6e1155b.
Seal vs result: I sealed ~450 PM and $1–3B national savings. COCOMO came out higher on effort (~520 PM) and the national savings far lower (~$100M/yr). I report the later numbers; the seal stays as written.

## 1. Cost to build

### 1.1 COCOMO II post-architecture (A=2.94, B=0.91)
- Size: 143k product + 46k test physical lines. Physical non-blank lines overstate COCOMO logical SLOC for Python/JS/HTML, so I apply 0.8 to product and count test lines at 0.4 weight (tests are cheaper per line, but 66+74 mutation harnesses are real work). Effective size ≈ 109 KSLOC (low 87, high 131). The 228k CSV rows are NOT in SLOC; I price them as extra PM (below).
- Scale factors: PREC low (4.96: novel row-store idea), FLEX nominal 3.04, RESL nominal 4.24, TEAM nominal 3.29, PMAT low 6.24 (prototype maturity, no CMMI). Sum 21.77, so E = 1.128.
- Effort multipliers (product 0.93): RELY low 0.92 (prototype, no production hardening), CPLX high 1.17 (many third-party targets), DOCU high 1.11, APEX 0.95, LTEX 0.91 (Python/JS productive), TOOL 0.90, rest nominal.
- Output: code PM 358 / 542 / 831 (low/likely/high). TDEV = 3.67·PM^(0.28+0.2(E−0.91)) = 24.6 / 28.1 / 32.3 months; average team 14.5 / 19 / 26.
- Not-in-SLOC extras added per WP: ~80 k behaviour/config rows, generators, GIF/MP4/PNG media, a 150k-word doc set (WP21 about 22 PM: roughly 1 technical writer-year + media producer ~0.5 yr, plus recording), vendor-tool learning.
- Maturity discount: Demo/first-pass WPs (5, 6, 8, 15, 19, 18 partly) priced at 0.6–0.85 of prototype effort; Experiments (10, 11) at 0.8–0.9 as research spikes.

### 1.2 Per-WP person-months (likely; low ≈ ×0.65, high ≈ ×1.6)
| WP | Likely PM | Roles | Risk |
|---|---|---|---|
| 1 Kernel/row store | 36 | 2 sr backend/db eng, 1 test eng | concurrency+kill tests, mutation suite; med |
| 2 Semantic engine | 11 | sr eng, analytics eng | planner correctness; med |
| 3 Spec/governance | 12 | tech writer/architect, devops | low |
| 4 Vis kit | 12 | front-end eng, designer | low-med |
| 5 Bus | 12 | distributed-sys eng | demo level; med |
| 6 VM fleet | 5 | devops eng | QEMU/WSL variance |
| 7 Handover/process kit | 15 | agent/prompt eng, writer | vendor churn |
| 8 Agent ops | 13 | eng ×2 | mocked hosts; med |
| 9 Installer/shells | 29 | cross-platform eng, Rust/Tauri, Android | 3 OS, PS5.1 quirks; high |
| 10 Row language | 32 | PL/compiler eng ×2, test eng | cross-vendor bug hunts; high |
| 11 Helper models | 19 | ML eng | research; high variance |
| 12 Studio core | 64 | 3–4 front-end eng, UX, test | largest WP; 43 usability probes; high |
| 13 Adaptive UI | 29 | front-end, UX/game-feel designer | subjective |
| 14 Flows/journeys | 47 | viz eng ×2 | med |
| 15 Showcases | 40 | audio/DSP, viz, data eng | low if "demo"; scope creep |
| 16 Tableau/PBI round trip | 10 | BI-file-format eng | undocumented formats; high |
| 17 Plugins | 7 | TS eng | low-med |
| 18 BI modules | 35 | BI eng, .NET eng | vendor API drift |
| 19 Security/pipelines | 31 | security eng, data eng | 5 of 30 parity rows open |
| 20 Synthetic data/harness | 41 | data scientist, QA | includes 80k rows |
| 21 Docs/media | 22 | writer, video/designer | volume |
| **Total** | **~520** (330–850) | | |
WP-X option (~210 CRs, mostly row-language back ends): +45 PM (25–90), priced separately.

### 1.3 Schedule and team
Calendar ≈ 28 months (25–32) at average team 19; ramp 6 → peak ~24 (front-end and BI-format work parallelises; the kernel, row language and Studio core have serial dependencies). Role mix at peak: 14 engineers, 3 QA/test, 2 UX/design, 2 writers/media, 1 PM/architect, 1 devops.

### 1.4 Quotes (hours = PM × 152 per COCOMO)
Rate bases: GSA CALC median contractor ceiling ≈ $136.58/h and loaded US employee ≈ $94.5/h (axis-intelligence summary of GSA CALC/BLS; BLS May 2025 software dev median $135,980); Stack Overflow 2026 median pay India ≈ $9/h, Poland ≈ $32/h, Brazil ≈ $17/h (same page; employee pay, not billed rates, so offshore billed rates are my markup ×2.5–3 and are not sourced).
| Bidder | Blended rate | Effort basis | Likely quote | Range |
|---|---|---|---|---|
| US boutique | $185/h (senior-heavy, above GSA median, includes 15% margin) | 520 PM | **~$14.6M** | $9–24M |
| Offshore firm (India/E. Europe mix) | $45/h billed | 600 PM (+15% coordination/rework) | **~$4.1M** | $2.6–7M |
| Large SI | $230/h blended (pyramid, partner/PM overhead) | 570 PM (+10% governance) | **~$19.9M** | $13–32M |
Optional WP-X: +$3–4M US boutique.

### 1.5 Probability of full scope on time and budget
Standish (via Computerworld 2011, ~10,000 projects): 37% succeeded, 42% challenged, 21% failed. Standish is known to be a biased benchmark and does not scale by size: large projects (100+ PM) fare much worse. Given a fixed-scope RFP, 520 PM, 20 third-party targets and 3-OS support, I put P(full scope, on time, on budget) at **~15%** (10–25%); P(delivered at some overrun ≤1.5×) ≈ 55%.

## 2. Worth
(a) **Replacement cost**: $14.6M US-boutique (range $4–24M by vendor type). A cost-approach buyer deducts functional obsolescence: no real users, prototype/demo grade, unproven design → book value to an acquirer of ~25–40% = **$4–6M**, and zero if the buyer doesn't adopt the design.

(b) **Commercial overlap (per user/year, list)**: Tableau Cloud Standard Creator $75, Explorer $42, Viewer $15 /user/mo; Enterprise $115/$70/$35 (tableau.com/pricing/cloud, read via fetch tool; stored copy dated 2026-12-18). Power BI Pro $14/user/mo, PPU $24 (microsoft.com power-bi pricing, stored copy 2026-10-27). So a 25-user org pays $4k (Power BI Pro) to $12–26k (Tableau mix)/yr; a 500-user org $84k–$300k+/yr. The System only overlaps: it also needs those tools' desktops for the Tableau/PBI plugin use; its semantic-layer/curation part overlaps tools like dbt Cloud/AtScale/Collibra (not priced here; I did not fetch their pages, so treat my $/yr numbers for these as assumptions).

(c) **Acquirer/investor, free OSS, no users**: valuation rules say little for zero traction. Carta Q3 2026: median post-money SAFE cap for $2.5M+ pre-seed rounds is $40M (carta.com/data/state-of-pre-seed-q3-2026/), but that prices a team with a plan, not a repo; for one maintainer's repo with no users I'd use (i) asset/acquihire value ≈ 6–12 months of the team's loaded cost ($0.3–1.5M), (ii) cost approach with heavy obsolescence ($4–6M ceiling, rarely paid). **Likely $1M; range $0.2–4M.** A funded-team seed round is a different thing and could reach $5–10M pre-money if it is adopted by a few pilot sites. I cite no named OSS acquisition because I did not verify any; Tableau/Salesforce and dbt/Fivetran-type deals were not read.

(d) **Public good if it reaches its audience**: see §3 national figure: ~$100M/yr of avoidable cost at 3% adoption, $20M–$400M range; 10-year PV at 8% ≈ $0.7B; probability of ever reaching 3% adoption for a no-user free tool I put at ~10%, so the expected value is ~$70M. **I trust (c) and (a) as prices; (d) is a conditional that I trust least** (adoption is the whole story).

## 3. Savings (per year, steady state, after year 1)
Method: licence math (§2b) + connector/semantic tools (assumed, unsourced) + staff reconcile hours + wrong-number cost. Reconcile-hours anchor: TDWI/Monte Carlo 2022 survey (300 data pros): ~40% of time spent on data quality, 61 incidents/month × 13 h ≈ 793 h/month/company; Gartner average cost of poor quality $12.9M/yr per org (cited in the same page). These are enterprise-sized, so I scale down: assume 25% of analyst time on definitions/reconciliation and the System removes 30% of that (conservative: prototype, one-person-built).
Loaded cost: $95k/yr (district/nonprofit/SMB analyst), $110k (university), $130k (Medicaid).

| Entity | Licences | Connector/semantic | Reconcile hours | Wrong numbers | **Total/yr** (range) | Switching cost (one-off) |
|---|---|---|---|---|---|---|
| 500-student district office (2 data staff) | $0.8k (5 Power BI Pro) | $2k | $11k (0.45 FTE ×30%) | $4k | **$18k** (5–40k) | $15–40k (0.2 FTE-yr + training) |
| Mid-size univ IR (6 staff) | $13k (replace half of $26k Tableau mix) | $30k (half of $60k) | $50k (1.5 FTE ×30%) | $30k (IPEDS/accreditation/funding formula) | **$123k** (50–250k) | $150–400k |
| 40-person nonprofit | $1.7k (often grant-free, unverified) | $2k | $7k | $4k | **$15k** (4–30k) | $10–30k |
| 25-person small business | $0.8k | $1.5k | $4.8k | $3k | **$10k** (2–25k) | $8–25k |
| State Medicaid analytics unit (40 analysts) | $29k (40 seats mixed) | $45k (30% of $150k governance/catalogue stack) | $195k (1.3M × 15%, lower share because of compliance burden) | $250k (0.05% of a $5B programme, 10% definitional) | **$520k** (150k–1.2M) | $0.3–1M **plus** production hardening, HIPAA/security authorisation, out of scope per spec §4, so realistic first-year saving is ≈ 0 |

**National (US)** (counts are my recall, not fetched: ~13,000 districts, ~1,500 institutions with an IR office, ~60,000 nonprofits of 20–100 staff, ~600,000 employers with 10–49 staff, 51 Medicaid agencies; NCES page I fetched gave schools only (98,577 in 2020–21), not districts):
- districts 13,000 × 3% × $18k = $7M; universities 1,500 × 3% × $123k = $5.5M; nonprofits 60,000 × 3% × $15k = $27M; small business 600,000 × 1% × $10k = $60M; Medicaid 51 × 10% × $520k = $2.7M.
- **Total ≈ $100M/yr** (range $20M at 1% across the board to $400M at 5–8% plus larger savings). Of which licences ≈ 6%, connector/semantic ≈ 12%, reconciling hours ≈ 55%, wrong numbers ≈ 27%. The "wrong numbers" and "hours" columns are assumptions, so the national figure is unreliable by ±5×. Switching total for those adopters ≈ $0.5B one-off, so payback is ~1–3 years per adopter.

## Sources (all read/fetched 2026-12-19 via fetch tool; some pages are the tool's stored copy)
- https://www.tableau.com/pricing/cloud (stored copy 2026-12-18)
- https://www.microsoft.com/en-us/power-platform/products/power-bi/pricing (stored copy 2026-10-27)
- https://www.bls.gov/ooh/computer-and-information-technology/software-developers.htm
- https://axis-intelligence.com/?p=44467 (GSA CALC median, regional pay)
- https://www.computerworld.com/article/1478476/software-development-still-a-risky-business-2.html (Standish 2011)
- https://tdwi.org/articles/2022/08/09/data-engineers-and-bad-data-survey.aspx
- https://carta.com/data/state-of-pre-seed-q3-2026/
- https://nces.ed.gov/fastfacts/display.asp?id=84
- COCOMO II tables (scale factor/EM values) are from my recollection of the Boehm 2000 model, not fetched.

## Least sure of
1. Whether 0.8 physical→logical and 0.4 test weights are right; ±25% on all effort numbers.
2. The offshore billed rate and the boutique/SI rates are my assumptions, not fetched rate cards (only the GSA median is).
3. Every savings input about staffing, connector tool spend and wrong-number cost is assumed; the national count figures are from memory; adoption of a no-user tool is the dominant uncertainty.
4. The "worth to a buyer" for an unused OSS repo has no verified comparable deal.
