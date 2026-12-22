# Draft r/dataisbeautiful `[OC]` Source Comment

> **Posting note (headless check):** Verify the current [r/dataisbeautiful wiki rules](https://www.reddit.com/r/dataisbeautiful/wiki/index) before posting (include `[OC]` in the title, post the top-level source comment immediately, and confirm current policy on political/health topics and animated GIF limits).

---

**[OC] What Spreads? Field Guide to *Cerebrivermis gubernans* (Extending Dr. Barbara Vreede, BAHFest East 2014)**

### Credit & Premise
This piece extends **Dr. Barbara Vreede**'s deadpan BAHFest East 2014 talk, [*Alternative Medicine*](https://www.youtube.com/watch?v=8b32c7uan5U) — which jokingly asked whether pathogens could evolve to steer hosts toward ineffective remedies. We carry her joke one ecological layer up: **misinformation is the fictional organism** (mapped like a lichen or biofilm community), while the **measles epidemiology is real and sourced**. Ordinary misled people are never the target of the joke, and every synthetic run keeps a recovery path (`recovery_flow > 0`).

### Real Data Sources (Observed Panels B & C)
- **U.S. Annual Measles Cases (2014–2025) & Kindergarten MMR Coverage:** CDC Measles Cases and Outbreaks (`https://www.cdc.gov/measles/data-research/index.html`) and CDC SchoolVaxView (`https://www.cdc.gov/schoolvaxview/data/index.html`). Herd-immunity threshold `HIT = 1 − 1/R0 = 93.3%` at `R0 = 15` (Guerra et al., *Lancet Infect Dis* 2017; measles serial interval mean `11.7` days per Vink et al., *Am J Epidemiol* 2014; renewal `Rt` per Cori et al., *Am J Epidemiol* 2013).
- **West Texas 2025 Measles Outbreak (762 cases, 99 hospitalizations, 2 deaths; Gaines County ~77.3% kindergarten MMR):** Texas Department of State Health Services (`https://www.dshs.texas.gov/news-alerts/texas-announces-end-west-texas-measles-outbreak`).
- **Samoa 2019 Measles Outbreak (5,707 cases, ~2.85% population attack rate, 83 deaths; MMR ~31% → ~94%):** WHO / UNICEF Pacific Situation Reports & Samoa Ministry of Health.
- **Public Awareness vs. Belief & Vaccine Confidence:** KFF Health Tracking Polls 2023–2026 (`https://files.kff.org/attachment/topline-kff-health-tracking-poll-june-2026.pdf#page=4`) — showing 81%–83% of U.S. adults remain confident MMR is safe for children, and awareness of the vitamin A claim doubled (18%→33%) while belief dipped (19%→17%).
- **Search Spike & Poison-Center Calls:** Bischops et al., *JAMA Network Open* 2026 (`https://pmc.ncbi.nlm.nih.gov/articles/PMC13227303/`).
- **Public-Health Capacity & Institutional Checks:** Dallas County Health & Human Services (April 2025 report of >50 cancelled community vaccination events, `https://www.fox4news.com/news/dallas-county-layoffs-vaccination-events`); HHS ACIP press release (`https://www.hhs.gov/press-room/hhs-restore-public-trust-vaccines-acip.html`); U.S. District Court for the District of Massachusetts preliminary order staying 13 ACIP appointments (March 2026, `https://www.govinfo.gov/content/pkg/USCOURTS-mad-1_25-cv-11916/pdf/USCOURTS-mad-1_25-cv-11916-0.pdf`); WHO GACVS statement (Dec 2025, `https://www.who.int/news/item/11-12-2025-statement-gacvs-vaccines-autism`).

### Methodological Boundary (The Pip Test)
We keep **audience reach** and **institutional authority** strictly separate, and we make **zero causal claims attributing disease cases to any individual speaker**. The West Texas outbreak began on January 30, 2025 (159 cases by March 4). Every idea-layer link is explicitly labelled idea-only unless directly measured.

### Synthetic Layer Disclosure (Panel D & Animated GIF)
Panel D and the animated GIF show a **synthetic** two-layer compartment model (Daley-Kendall rumour layer coupled to a Measles SEIR model, `R0 = 15`, `recovery_flow = 0.04 > 0`, Funk 2009 awareness-uptake shape, prebunking direction per Roozenbeek et al., *Sci Adv* 2022). How we build and stress-test synthetic sets with blind algorithm busters is documented in `docs/33-how-we-make-synthetic-data.md`.

### Tools Used
- **DERPYBase Studio** (rows-first semantic layer, interactive field-guide cladogram, dual UX takes: *Field Naturalist* & *Containment HUD*)
- **Python 3** (standard-library renewal `Rt`, coupled SEIR solver, GEXF 1.2 & GraphML 1.0 export for **Gephi**)
- **HTML/SVG/Canvas2D** + headless Chromium for static PNG and animated GIF export
