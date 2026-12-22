# Studio Modular HUD Pass — Gemini Take (`gemini`)

**Branch:** `box/antigravity-derpy/hud-pass`  
**Baseline:** `master` (`1e0b6941a2`) — blind pass (authored without reading `claude/hud-themes`).  
**Folder:** `semantic-layer/ux/hud/takes/gemini/`

---

## 1. Design Philosophy: Tactical Clarity Meets Living Craft

Great game HUDs solve the exact tension business-intelligence tools routinely lose: showing dense, live, multi-dimensional telemetry **without ever stealing the viewport**, and communicating state through **geometry, spatial rhythm, and diegetic cues** instead of nested dialog trees.

This take treats every visual and behavioral dimension of DERPYBase Studio (`semantic-layer/ux/suite`) as an independent row-driven layer—so an analyst can pair a warm editorial color palette with a radial weapon wheel, or a 45-degree chamfered dark cockpit with zero-motion instant cuts and a zero-GPU flat renderer. Every option is pure data (`rows/*.csv`) plus scoped pure CSS (`hud.css`, keyed strictly on `body[data-hud-<layer>=<id>]`), with zero external URLs and zero copyrighted names, logos, art, or sounds.

### Inventory at a Glance

| File | Contents | Count |
|---|---|---:|
| `rows/layers.csv` | Newly proposed orthogonal HUD layers (`playfield`, `menu`, `signal`, `stance`) | 4 new (13 total) |
| `rows/options.csv` | Original modular options across all 13 layers (`take=gemini`) | 52 options (3–5 per layer) |
| `rows/option_vars.csv` | Plain CSS custom properties, chart palettes (`cat`/`seq`), and `feel` sound packs | 192 rows |
| `rows/suggests.csv` | Ranked cross-layer defaults (3 color defaults per shape, plus frame/playfield/menu pairings) | 46 rows |
| `rows/presets.csv` | Complete curated loadouts (3 strictly zero-GPU, 2 light GPU, 1 WebGL2) | 6 loadouts |
| `rows/vocab.csv` | Full HUD-language audit of Studio suite (`has`, `partial`, `new`, `idea`) | 47 Studio parts |
| `hud.css` | Pure-CSS visual effects keyed on `body[data-hud-<layer>=<id>]` with safety guards | 1 stylesheet |

---

## 2. Four Missing Layers Proposed (`rows/layers.csv`)

Beyond the nine core layers (`color`, `shape`, `viz`, `frame`, `type`, `hover`, `motion`, `sound`, `density`), our pass over `semantic-layer/ux/suite` identified **four genuinely orthogonal HUD layers** that games separate cleanly and BI tools either hardcode or omit:

1. **`playfield` (*Map Table*, order 10)** — Governs the ground *behind* the data (`#view`, `.grid`, `.zebra`, `#board`), independent of panel chrome (`frame`) and mark rendering (`viz`).
   - Options: `clean-sheet`, `survey-graticule`, `radar-scope`, `ledger-stripes`.
   - Why separate: An analyst on `cartographer-linen` may want a drafting dot-graticule for scatter alignment or accounting stripes for a wide crosstab without changing mark fills or panel borders.
2. **`menu` (*Weapon Wheel*, order 11)** — Decouples context-menu geometry (`.ctx.list`, `.ctx.radial`) from the `desk` vs `arcade` split.
   - Options: `ranked-list`, `weapon-wheel`, `compass-quad` (2×2 cardinal D-pad/click grid on `.clikely`), `command-strip` (horizontal pill bar).
   - Why separate: Calm daylight themes should be able to use a radial weapon wheel (especially with `pad.js` controllers), and dark tactical themes should be able to run a fast keyboard list or horizontal strip.
3. **`signal` (*Telemetry*, order 12)** — Governs how active filters, synthetic/held provenance tags, tab unread pips, and toasts announce state.
   - Options: `quiet-marginalia`, `tactical-pips`, `glyph-coded` (accessibility-first solid/dashed/double border + stroke double encoding), `broadcast-callout`.
   - Why separate: Colorblind accessibility and screen-shared executive demos need high-clarity status signaling regardless of whether the user chose light parchment or dark phosphor colors.
4. **`stance` (*Pro HUD*, order 13)** — Controls peripheral chrome presence and auto-recede behavior while studying the stage.
   - Options: `full-cockpit`, `pro-hud` (secondary strips gently fade to ghost opacity until pointer hover or keyboard focus), `briefing-spotlight`.
   - Why separate: Keeps the Studio invariant (*the view always visible, right panel always pop-out*) while letting power users reclaim visual calm during deep exploration.

---

## 3. Modular Pairings & Shape-to-Color Defaults (`rows/suggests.csv`)

Every shape theme defines all five required geometry variables (`--r`, `--hud-cut`, `--hud-mark-r`, `--hud-stroke`, `--hud-skew`) and ships **three ranked color defaults** so picking a shape offers immediate harmony without locking the user out of any other color:

| Shape (`layer=shape`) | Rank 1 Color | Rank 2 Color | Rank 3 Color | Suggested Frame (Rank 1) |
|---|---|---|---|---|
| `chamfer-45` (*Cut-Corner*) | `obsidian-telemetry` | `phosphor-radar` | `cartographer-linen` | `corner-reticles` |
| `capsule-orbit` (*Pill Hull*) | `cartographer-linen` | `eclipse-plum` | `obsidian-telemetry` | `frosted-visor` |
| `monolith-rule` (*Hairline Block*) | `vermilion-press` | `cartographer-linen` | `obsidian-telemetry` | `clean-seam` |
| `chevron-sprint` (*Slant Vector*) | `eclipse-plum` | `obsidian-telemetry` | `vermilion-press` | `corner-reticles` |

Additional cross-layer suggestions connect `density=couch-controller` to `menu=weapon-wheel`, `type=stage-poster`, and `signal=broadcast-callout`, and connect `viz=vector-wire` to `playfield=survey-graticule`.

---

## 4. Curated Loadouts (`rows/presets.csv`)

Three of the six loadouts require **zero GPU (`gpu=none` across every single layer option)** so low-power laptops, remote desktops, and headless containers get first-class HUD craft:

| Loadout ID | Name | Base | Max GPU | Sound Pack (off by default) | Archetype |
|---|---|---|---|---|---|
| `surveyor-atlas` | Surveyor's Atlas | `desk` | **`none`** | `mute-silent` (`silent`) | Grand Strategy & Cartography |
| `broadsheet-press` | Broadsheet Press | `desk` | **`none`** | `mute-silent` (`silent`) | Tactical Turn-Based & Editorial |
| `stealth-ops` | Stealth Ops | `arcade` | **`none`** | `mute-silent` (`silent`) | Tactical Stealth & Command Deck |
| `rangefinder-scope` | Rangefinder Scope | `arcade` | `light` | `cockpit-relays` (`relay`) | Flight Sim & Submarine Sonar |
| `living-room-deck` | Living Room Deck | `desk` | `light` | `warm-marimba` (`mallets`) | Couch Co-op & Action-RPG |
| `prism-cockpit` | Prism Cockpit | `arcade` | `webgl2` | `cockpit-relays` (`relay`) | Sci-Fi Racer & Mech HUD |

> **Sound rule:** Studio's sound toggle (`Look › Sound`) stays **off by default** in every loadout. Selecting a pack (`pencil`, `relay`, `mallets` from `semantic-layer/ux/feel/sound_packs.csv`) only configures which acoustic voice plays if the person explicitly opts in; `mute-silent` maps to `silent` for guaranteed quiet.

---

## 5. Contrast, Safety & Invariant Audit

All five color palettes were verified programmatically against WCAG 2.1 relative luminance and exceed every floor in the brief (`--ink` on `--bg` ≥ 7:1; `--sub` on `--bg` and `--card` ≥ 4.5:1; `--acc`/`--acc2` on `--bg` ≥ 3:1; `--bg` on `--acc` ≥ 3:1; first six `cat` swatches on `--bg` ≥ 3:1):

| Palette (`layer=color`) | `--ink` / `--bg` | `--sub` / `--bg` | `--sub` / `--card` | `--acc` / `--bg` | `--acc2` / `--bg` | Min `cat[0..5]` / `--bg` |
|---|---:|---:|---:|---:|---:|---:|
| `cartographer-linen` | **15.27:1** | **7.03:1** | **7.72:1** | **6.98:1** | **5.76:1** | **5.02:1** |
| `vermilion-press` | **17.79:1** | **7.49:1** | **7.82:1** | **6.29:1** | **6.43:1** | **5.52:1** |
| `obsidian-telemetry` | **17.12:1** | **8.59:1** | **7.75:1** | **10.67:1** | **9.33:1** | **6.95:1** |
| `phosphor-radar` | **17.57:1** | **9.60:1** | **8.53:1** | **9.92:1** | **11.42:1** | **6.89:1** |
| `eclipse-plum` | **16.76:1** | **8.56:1** | **7.86:1** | **7.33:1** | **7.06:1** | **7.06:1** |

- **View always visible & panel on the right:** No rule in `hud.css` hides `#stage`/`#view`, moves `#panel` off the right edge, or breaks `body[data-panel=rail]` hover pop-out.
- **Data geometry stays honest:** Even in `shape=chevron-sprint`, `--hud-skew` applies *only* to peripheral UI frames with counter-skewed labels; SVG chart marks and axes remain strictly un-skewed so bar lengths and slopes are never distorted.
- **Reduced motion:** `@media (prefers-reduced-motion: reduce)` and `body[data-calm="1"]` stop `pulse-beacon` animations and `pro-hud`/`briefing-spotlight` transitions; `motion=zero-instant` zeroes all transitions on demand.
- **Forced colors & print:** `@media (forced-colors: active)` and `@media print` strip decorative playfield patterns, corner reticle gradients, drop shadows, and `clip-path` cuts cleanly.
- **Plain CSS values:** Every value in `rows/option_vars.csv` passes strict validation forbidding `;`, `{`, `}`, `<`, `>`, and `url(`.

---

## 6. The Gamer Check

Every layer, interaction state, and HUD vocabulary term in this pass was checked against best-of game interfaces across nine genres:

1. **The Legend of Zelda: Breath of the Wild** (*Pro HUD*) — Checked viewport dominance and calm chrome recession (`stance=pro-hud`), ensuring secondary strips fade quietly while inspecting data and snap back cleanly on hover or keyboard focus without ever hiding core state.
2. **Crusader Kings III** (*Collapsible Outliner & Nested Tooltips*) — Checked `#panel` rail collapse, right-drawer tab economy, and rich hover inspect cards (`#tip .tipcard`), inspiring the `Locked Nested Tooltip` next-wave idea in `vocab.csv`.
3. **Hades** (*Crisp Combat Readability & Restrained Juice*) — Checked action feedback pacing (`motion=crisp-detent`, `motion=spring-kinetic`), hover target isolation (`hover=focus-spotlight`), and unmistakable active-modifier badges (`signal=tactical-pips`) so polish never slows down repeated clicks.
4. **Into the Breach** (*Zero-Ambiguity Grid Legibility*) — Checked flat data-ink clarity (`viz=flat-architect`), sharp architectural framing (`shape=monolith-rule`), and clear coordinate grids (`playfield=survey-graticule`) so dense comparisons read in one glance.
5. **Metal Gear Solid V & Dishonored** (*Weapon Wheel & Tactical Reticles*) — Checked radial invocation decoupling (`menu=weapon-wheel`), pure-CSS corner targeting brackets (`frame=corner-reticles`), and crosshair rangefinding (`hover=sightline-crosshair`).
6. **Factorio** (*High-Scale Inventory & Wiring Clarity*) — Checked scale ergonomics for 300+ fields (`density=tactical-compact`), searchable item lists (`#psearch`), and the diagram wiring canvas (`#board`).
7. **Persona 5 & Splatoon** (*Expressive Silhouette Discipline*) — Checked slanted energy (`shape=chevron-sprint`) and bold hard-offset ink blocks (`frame=hard-offset`), pairing expressive chrome with strict counter-skewed text and upright chart geometry.
8. **The Last of Us Part II & Celeste** (*Modular Accessibility HUDs*) — Checked shape/border double encoding (`signal=glyph-coded`), instant zero-motion mode (`motion=zero-instant`), opt-in-only sound (`sound=mute-silent`), and ten-foot readability (`type=stage-poster`, `density=couch-controller`).
9. **Return of the Obra Dinn & Citizen Sleeper** (*Editorial Ink & Wireframe Optics*) — Checked daylight broadsheet discipline (`color=vermilion-press`, `color=cartographer-linen`) and transparent outline mark rendering (`viz=vector-wire`) for dense overlapping views.

---

## 7. Raising the Floor Past Conventional BI

Tableau and Power BI treat styling as per-chart formatting buried in nested sidebars (or static JSON color themes). By factoring Studio's entire UX into **13 orthogonal row-driven HUD layers** with ranked cross-layer suggestions (`suggests.csv`), zero-GPU fallbacks, double-encoded accessibility signals (`glyph-coded`), decoupled menu geometry (`menu`), swappable chart substrates (`playfield`), and dynamic Pro HUD chrome (`stance`), a person can switch between a 300-field compact monochrome audit workstation and a couch-distance controller briefing in one click—and reset everything safely with `Ctrl+0`.
