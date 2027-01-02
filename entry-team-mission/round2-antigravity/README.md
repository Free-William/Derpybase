# Entry Team Mission · Round 2 (Antigravity Family — Sealed Synthesis)

> **Status:** **SEALED** Round 2 synthesis of **Antigravity R1 + Codex R1 + Claude R1 + Brain Carnival Terrain Trees + C115/C119 Reviews**.  
> **Blind hygiene:** Verified Claude's Round 1 (`claude/entry-round1-claude @ 27af40628d`, `index.html` SHA-256 `c217075afae08f37388947f6b7924f47b8364f971ddfe9f8b9827b0fe76beb8d`, matching its `2027-01-02T04:54:16Z` seal). `round2-claude/` and `round2-codex/` remained **strictly unread** before sealing.

---

## 1. Self-Audit & Cross-Family Synthesis: What Worked, What Broke, and What We Folded

### Where Round 1 (`antigravity-r1`) Went Right
- **House spatial grammar (`DT-01`):** Three foundation rooms (**Core**, **Derpish**, **Studio**) over an etched Tall Store plinth + **Brain Carnival** attic + detached **Lab/Workshop** building across stepping stones. All three families independently converged on this cutaway silhouette matching `site/house/rooms.csv`.
- **Interactive inside previews for all 5 rooms (`DT-06`–`DT-08`):** Every room delivered real interactive controls integrating PR 145 (Fly-away), PR 232 (AI Extracts & Parquet), PR 277 (Gearwell 201 robots / 21 tables / 25 measures), and PR 284 (314 Tableau/DAX functions).
- **Live Mini-Map Dock (`DT-04`) & Data-First `Rows` Drawer (`DT-09`):** Shrinking the live house into an interactive mini-map preserved orientation, and the `Rows` drawer surfaced the underlying structured arrays directly.

### Folded from Codex R1, Brain Carnival Terrain Trees & C115/C119 Reviews
1. **Single narrative spine (`R2-01`, credit `codex-r1`):** Replaced five disconnected room stories with illustrative Gearwell Drop #60 **Claim G–17 ($84)**, carrying the rejected `"two repairs = $180"` hypothesis from Brain Carnival back to Core Line 42 and reconciling Model = Tableau = Power BI in Enterprise.
2. **Sticky hover dossier + stationary-pointer guard (`R2-03`, credit `c115-c119-reviews` + `codex-r1`):** Fixed `C115-F01` (where `mouseleave` wiped the Hover Dossier before visitors could click `Enter <Room> →`) and `C119-R3` (stationary pointer stealing keyboard focus), plus `C119-R2` `Escape` focus restoration.
3. **Seven-viewport responsive floor + fallback-font header protection (`R2-10`, credit `codex-r1` + `C119-R6`):** Full breakpoints across `1440×900`, `1366×768`, `1280×720`, `768×1024`, `390×844`, `360×640`, and `844×390` landscape, plus 3 WCAG AA/AAA looks (**Day**, **Night**, **8-bit** with the *Little Computer People* 1985 tribute link).
4. **Brain Carnival Terrain Tree gems (`R2-02`, `R2-07`, `R2-08`, credit `terrain-trees`):** Live **`Watch · Claim G–17 = $84 · 1 held`** tracker (`s.11` / PR 244), explicit cross-filter badge (`s.3.5`), keyboard-focusable SVG nodes (`s.3.7`), and reversible audition toggles (`g.5`).
5. **Continuous single-SVG smoothstep camera & honest rehearsal labels (`R2-06`, `R2-07`, credit `codex-r1`):** Vector-sharp `viewBox` pullback for Studio's Fly-away Flex, explicit `Pause`/`Resume` separated from OS `prefers-reduced-motion`, and clear simulation/rehearsal disclosures.

### Folded from Claude R1 (`27af40628d`, seal verified)
6. **Four Underground Mini Metro Feed Pipes to the Workshop (`R2-12`, credit `claude-r1` `R1-06`):** Four color-coded animated pipes (`Core`, `Derpish`, `Studio`, `Brain Carnival`) run beneath the Tall Store plinth directly into the detached Workshop; hovering/selecting any room lights its pipe, and hovering/selecting `Enterprise` lights all four simultaneously.
7. **"Made From" 4-Part Colour Dots on Every Workshop Shelf Card (`R2-13`, credit `claude-r1` `sceneWorkshop`):** Every project card on the Enterprise shelf (`Groovy`, `Wrecking Ball`, `Report Breakers`, `Century of Robot Care`, `Tableau Workouts`, `Derpy Pocket`) displays filled/outlined colour dots showing exactly which of the four parts build it.
8. **Six Locked Archetypes + Lit/Dim String-Light Choice Tree (`R2-14`, credit `claude-r1` `R1-08`):** Upgraded Brain Carnival from 5 voices to all **6 P60 archetypes** (adding **`Patch`**) and built an interactive lit/dim string-light SVG decision tree (lit gold = kept/gem, dim slate = dropped) with keyboard-focusable bulbs and plain-English thought bubbles.
9. **Five-Target Derpish Agreement Strip, Captioned Sound Toast, Hash Routing & `Why? / Credits` Inspector (`R2-15`, credit `claude-r1` `R1-09`/`R1-11`):** Added live `Python / SQL / C / Rust / WebAssembly` agreement badges in Derpish, accessible visual captions (`♪ ...`) whenever optional Web Audio plays, `#room` URL hash deep-linking + browser Back support, and a `Why? / Credits` tab inside the `Rows` modal (`R` / `N` keys) without adding any extra buttons to the mobile top bar.
10. **Saved Fork (`R2-16`, credit `claude-r1` `R1-04`/`R1-05`):** Kept Claude's Take B (anchored tiger speech bubble + bottom mini-house strip) recorded as a saved fork so the main entry stays zero-occlusion and `C115-F01`-safe across all 7 viewports.

---

## 2. Verification (Live Headless Chrome Across 7 Viewports)

Verified in real headless Chrome (CDP) across **7 viewports** (`1440×900`, `1366×768`, `1280×720`, `768×1024`, `390×844`, `360×640`, `844×390` landscape) — **zero console errors, zero uncaught page errors, zero document overflow (`scrollWidth <= innerWidth`, `scrollHeight <= innerHeight`), zero header clipping** (default + forced monospace fallback fonts), plus interactive assertions covering:
- Sticky Hover Dossier clickability (`C115-F01`), stationary-pointer keyboard safety (`C119-R3`), `Escape` stepping & focus restore (`C119-R2`)
- Underground 4-part feed pipes highlighting per room and all-4 on `Enterprise` (`R2-12`)
- Watched Claim cross-room propagation (`Core` hold release → `Watch` badge + `Enterprise` rehearsal)
- `Derpish` `HELD` bit-plane propagation across all 5 target agreement badges (`Python`/`SQL`/`C`/`Rust`/`WebAssembly`)
- `Studio` smoothstep `viewBox` fly-away & `\` rail toggle
- `Brain Carnival` 6-archetype table + keyboard-focusable lit/dim string-light choice tree (`s.alt` dropped bulb + `s.11` gem bulb)
- `Enterprise` shelf `"Made from"` 4-part dots on all 6 project cards
- `Rows` / `Why?` modal (`R` and `N` keys), `#room` URL hash routing + `popstate`, `Day`/`Night`/`8-bit` WCAG contrast (`>= 4.5:1`), and captioned `Sound` toggle (`♪ Sound on`).

## 3. Gamer Check
- **Little Computer People (1985) & Fallout Shelter:** Cutaway living house with autonomous resident driven by room activity + explicit 8-bit tribute link.
- **Into the Breach / Civilization VI:** Sticky hover anticipation, live interactive mini-map dock, reversible preview before commitment.
- **Mini Metro:** Four underground colour-coded feed pipes connecting all four parts into the detached Workshop.
- **Stardew Valley / Hades:** Optional, pausable resident loop + restrained synthesized Web Audio (muted by default, persisted in `localStorage`, visually captioned).
- **Celeste:** Full keyboard parity (`1`–`5`, `Esc`, `R`, `N`, `T`, `P`, `M`, `\`, `Enter`/`Space` on SVG rooms and choice bulbs) + `prefers-reduced-motion` support.
