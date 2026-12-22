# What Spreads? · Lane S (Studio Flex) — `antigravity-derpy`

Built blind on `box/antigravity-derpy/what-spreads-S` off `claude/what-spreads-flex` (`291f304`), extending **Dr. Barbara Vreede**'s BAHFest East 2014 talk ([*Alternative Medicine*](https://www.youtube.com/watch?v=8b32c7uan5U)).

## What is built (data-first, rows → build → Studio & Gephi)

1. **Master Studio suite datasets (`semantic-layer/ux/suite/rows/{datasets,fields,measures}-whatspreads.csv`):**
   - `ws-taxonomy` (synthetic artificial taxonomy of the *Vreede Consortium / Cerebrivermis gubernans*)
   - `ws-outbreaks` (observed CDC US annual measles 2014–2026, CDC SchoolVaxView kindergarten MMR vs 93.3% HIT, West Texas 2025 762-case trajectory, Samoa 2019 5,707-case trajectory, US pertussis comparator)
   - `ws-community` (lichen/biofilm pathological community edges keeping **audience reach** and **institutional authority** as separate numeric tiers)
   - `ws-zombie` (synthetic coupled Daley-Kendall rumour + Measles SEIR trajectory comparing baseline vs helpers' counter-wave; links `docs/33-how-we-make-synthetic-data.md`)
   - Admitted cleanly through `semantic-layer/ux/suite/build.py` (0 held rows).
2. **Interactive Studio Flex (`modules/what-spreads/studio/index.html`, built from `rows/*.csv` by `build.py`):**
   - **Field Guide Cladogram as a control:** clicking any clade or strain filters the Outbreak HUD, selects its real comparator, and loads its specimen card + simulator parameters.
   - **Outbreak HUD:** Wave/Strain filter, observed renewal-equation `Rt` (Cori 2013 discrete gamma SI `mean=11.7d, sd=2.0d` per Vink 2014), Immunity Shield bar against the 93.3% Measles HIT, KFF awareness-vs-belief strip, live **Pip Test toggle** (G09), and Dr. Barbara Vreede credit card.
   - **Lichen / Biofilm Pathological Community Map + Gephi Exports:** interactive layered SVG separating Reach (outer dashed halo) from Authority (inner core badge), plus pre-built & one-click browser downloads for `exports/what-spreads-community.gexf` (GEXF 1.2) and `exports/what-spreads-community.graphml` (GraphML 1.0).
   - **Playable Zombie Outbreak Lab:** live sliders for Idea Model (`DK`, `complex`, `SIR`, `SZR`), `idea_R0`, `recovery_flow` (clamped `> 0` per G01), `start_coverage` (with US/Gaines/Samoa presets), `disease_R0`, Prebunking week, Restored Clinics boost, Amplifier friction, and interactive **B01–B04 algorithm busters** (G06).
   - **Advanced-Carrier Case Study (`rows/case_study_advanced.csv`, G14):** ONE public figure (Robert F. Kennedy Jr.) strictly limited to sourced public acts/statements with primary links & dates, measurable reach/authority changes only (zero causal disease attribution), >=3 gentle-humour and >=4 serious SBM/EBM prior attempts, closing with the documented helpers' last word (Dallas County >50 cancelled events, April 2025).
   - **After Vreede (BAHFest 2014):** redrawn V01 chart (1750 satire bar clearly labelled `SATIRE` beside harmonized NHIS 2002–2022, Europe ESS, and Netherlands CBS empirical bars) + V07/V08 microscope-confound audit with talk timestamp links.
3. **Two Heavily Varied UX Takes (G11) + Pair Clip:**
   - **Field Naturalist (`naturalist`):** warm museum-specimen parchment palette, serif specimen plates, calm slide motion (*Wingspan*, *Return of the Obra Dinn*, Field Museum herbarium).
   - **Containment HUD (`containment`):** dark bio-lab radar command center, glowing Immunity Shield telemetry, springy pop-out drawer (*Plague Inc.*, *Into the Breach*, *Mini Metro*, *Factorio*).
   - `prefers-reduced-motion: reduce` respected; optional Web Audio sound OFF by default; right-docked pop-out inspector (`\`) keeps visualization unobstructed (>=74% width) at `1366x768` (G12).
   - Recorded pair clips (`record_pair.js`): `exports/ws-pair-naturalist.gif`, `exports/ws-pair-containment.gif`, synchronized `exports/ws-pair-side-by-side.gif`, plus `1366x768` verification screenshots (`verify-naturalist-1366x768.png`, `verify-containment-1366x768.png`).
4. **r/dataisbeautiful Deliverables (`exports/`):**
   - `exports/what-spreads-dataisbeautiful.png` (static multi-panel poster with source line)
   - `exports/what-spreads-outbreak.gif` (26-frame animated coupled outbreak + Helpers' Counter-Wave GIF89a)
   - `exports/reddit-source-comment.md` (draft `[OC]` source comment)

## Reproduce & Verify

```bash
python modules/what-spreads/build.py
python semantic-layer/ux/suite/build.py
python modules/what-spreads/test_what_spreads.py
node modules/what-spreads/test_studio.js
```
