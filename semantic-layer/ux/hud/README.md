# HUD kit: every theme layer as rows, chosen from dropdowns

Game HUDs turned out to be the right words for Studio's interface: a HUD keeps the world (the data) in full view and
dresses everything around it. This kit makes that dressing modular. Each **layer** is picked on its own from a
dropdown, a **loadout** picks one option per layer, and **suggestions** let one layer bring good partners for another
(a shape brings its own colour defaults, in rank order) without ever overriding a layer you chose yourself.

Open it in the suite with **Look › HUD loadout…** or the **H** key. Links can carry a loadout: `suite.html?hud=bridge`
opens in Bridge without changing what you saved. **Ctrl+0** (Reset › Plain look and layout) still returns to Desk.

## Layers

| Layer | HUD word | What it changes | Options |
|---|---|---|---|
| Colour | palette | page, panels, ink, two accents, the chart palettes | 14 + follow the look |
| Shape | frame geometry | corners, cuts, strokes, bar corners | square, soft, pill, chamfer, bracket, slant, hex, pixel, ornate |
| Visualization | render style | how marks are painted (never the data or scales) | flat, soft, glow, wireframe, ink, pixel, segmented |
| HUD frame | overlay | edges around the view; never takes a click | corner brackets, telemetry ticks, scanlines, map border, glass, vignette |
| Type | font | system fonts only, case and spacing | plain, terminal, tactical, racing, ink, friendly |
| Hover and press | feedback | what reacts to pointer and keyboard focus | lift, glow, reticle, underline, invert |
| Motion | easing | speed and easing of every slide | still, calm, snappy, springy, drift |
| Sound | audio cues | which of Studio's own packs plays (through `../feel/feel.js`) | mallets, clicks, wood, low, relay, chips, pencil, silent |
| Density | UI scale | the panel and menus, never the view | compact, regular, roomy |

Every layer also has **Follow the look**, which leaves the base look (Desk or Arcade) alone. That keeps the old
behaviour as the default and makes each layer safe to add to any page.

## Loadouts (17)

Desk and Arcade (the suite's own), Claude's Bridge, Party, Pit lane and Command, ChatGPT's Slipstream, Highland, Bit
Party and Night Watch, and Gemini's Tactical Vector, Cartographer's Astrolabe, Orbital Holodeck and Kinetic Prism (the
twelve looks from the team-ledger HUD round, carried over to the whole suite and credited in `rows/takes.csv`), plus
Terminal, Clear sight (highest contrast, no motion, big targets) and Colour-safe (Okabe-Ito colours).

## Rows

- `rows/layers.csv` the layers, their order, what each controls.
- `rows/options.csv` one row per option: layer, id, name, HUD word, what it does, how much GPU it wants, whose take.
- `rows/option_vars.csv` what each option sets: CSS custom properties, plus `cat`/`seq` chart palettes and `pack` for sound.
- `rows/suggests.csv` from one option to another, ranked: a shape's colour defaults, a visualization's frame and hover.
- `rows/presets.csv` loadouts: one option per layer, a base look, the genre it nods to, one line about it.
- `rows/takes.csv` whose options and loadouts these are.
- `rows/vocab.csv` **the HUD-language pass over the whole suite**: 30 game terms (loadout, minimap, inventory, hotbar,
  equip slots, radial wheel, reticle, buffs, health bar, XP bar, cooldown, quest log, fog of war, kill feed, damage
  numbers, level select...), each mapped to the part of Studio it names, whether that part exists (`has`, `partial`,
  `new`, `idea`), which layers style it, and the next step.

`python build.py` checks the rows and writes `hud_rows.js`; `hud.js` and `hud.css` are the only code. The checks (each
with a known-bad row in `test_build.py`): every loadout names real options (H1), every layer can follow the look
(H2), colour contrast (H3: body text 7:1, secondary text and text on panels 4.5:1, accents 3:1, page-coloured text on
the accent 3:1, the first six chart colours 3:1 on the page), suggestions point at real options (H4), values are CSS
values and never rules or remote files (H5), at least two loadouts need no GPU (H6; today every option is CSS or an SVG
filter, none needs WebGL), sound packs exist in feel (H7), takes are known (H8), HUD terms use a known state (H9).

## Adding your own options

Add rows, not code: an `options.csv` row with your take's id, its `option_vars.csv` rows, any `suggests.csv` rows,
and a loadout in `presets.csv` if you like. If a new option needs a new effect (a new kind of frame, a new mark
paint), add its selector to `hud.css` keyed on the layer's data attribute (`body[data-hud-frame=yours]`).

## How it plugs into a page

`hud.js` sets variables on `<html>` and one `data-hud-<layer>` attribute per layer on `<body>`, and builds the bench on
demand. A page tells it how to reach it with `HUD.mount({ base, repaint, toast, calm, frameIn, keyTaken })`. The suite
also asks `HUD.palette('cat'|'seq')` for chart colours and adds `HUD.sig()` to its thumbnail cache key. Per-mark
filters (glow, wireframe, ink) step aside past 1,500 marks (`HUD.many()` sets `data-hud-many`).

## Gamer check and accessibility

Designed against (from how these games present their HUDs; no game art, names or sounds are used): Destiny 2 and Halo (loadouts, reticle lock, chamfered tactical plates), Forza and Gran Turismo
(telemetry ticks, slanted broadcast chips), World of Warcraft and Baldur's Gate 3 (party frames, ornate panels,
quest log), StarCraft II and Age of Empires IV (resource bars, compact command cards, minimap), Beat Saber and
Tetris Effect (segmented meters, neon glow), Elite Dangerous and No Man's Sky (glass visors, holographic hex), The
Last of Us Part II (its accessibility menu: high contrast, colour-blind modes, reduced motion as first-class options).

- Reduced motion (system or Look › Reduce motion) always turns the motion layer to 0 ms and stops the hover lift.
- Keyboard focus gets the same cue as hover on every option. The bench is a dialog: H or the menu opens it, focus
  lands on the loadout dropdown, Esc closes it and gives focus back.
- Sound stays off until turned on (Look › Sound), through feel.js's one remembered switch.
- Forced colours (Windows high contrast) hides the frame overlay.
- `test_hud.js` checks the title keeps 4.5:1 in all 17 loadouts.

## Not done yet

- Classic Studio (`studio.html`) and the team-ledger HUD page don't load the kit yet; their own looks map onto the same
  variable names, so the next step is a small mapping row set per page.
- ChatGPT's and Gemini's own blind passes over every layer (their options become rows with their take id).
- Ideas in `rows/vocab.csv` marked `idea` (cooldown sweeps, damage numbers, fog of war, achievement toasts).
