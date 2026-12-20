# Claude's plan (sealed before building)

Ballot: ../../rows/ballot-claude.csv. Wildcard from my ballot: V02 Layered energy Sankey (built only if time allows).

## One shared viz-making kit, two looks
All my pieces share a small kit (kit/): the semantic layer's field, measure and term rows become **chips** that carry
their source, meaning, unit, grain and sensitivity on hover/focus; **shelves** (Colour, Size, Group, Split, Filter,
Measure) take chips by drag, click-to-place or keyboard; the viz rebuilds live with eased transitions.
- Look A "Drawer": right rail of slide-over drawers (Fields / Shelves / Options), translucent, collapses to an icon
  strip; viz fills the left. Square corners, calm.
- Look B "Pocket": no rail; shelves are inline pills above the viz, fields come from a radial "pocket" menu opened
  with right-click, long-press or the + key; rounded, playful, springier easing.
Both looks share the same rows; the look is a row too.

## Pieces and outside ideas
- **V01 Patient journeys** (semantic layer + UX): dots from journeys.json. Ideas: FlowingData "A Day in the Life of
  Americans" (dots drift between states on a clock) for the state-cluster layout; Gapminder-style trails as faint
  after-images; "follow one patient" story card (game: party member inspect); a stacked "time river" of where people
  are hour by hour (FlowingData time-use streams); the viewer drags Way in / Age band / Payer / Condition onto
  Colour or Group and Allowed $ onto Size.
- **V03 Gapminder world bubbles**: Fast Track lex, gdp_pcap, pop. Ideas: Rosling's Trendalyzer (play year, trails),
  Gapminder's four income levels as background bands, "guess first" (Gapminder's ignorance quiz: draw where you
  think a country is, then reveal), people-as-dots mode (one dot = 10 M people, isotype after Otto Neurath),
  connected scatterplot trails (Kosara/Haroz).
- **V06 Cedar Valley population health**: cv-pop-health. Ideas: funnel plots for comparing county rates fairly
  against volume (Spiegelhalter 2005) so small counties don't shout; tile small multiples; hypothetical outcome plots
  (Hullman, Resnick, Adar 2015) as an uncertainty option; measures are rate rows (numerator, denominator, per).
- **Personal best: "The diabetes care cascade, county by county"** (semantic layer + UX): members -> with diabetes ->
  A1c tested -> preventive visit, drawn as a people-dot cascade (each dot a group of members) that pours stage to
  stage, then splits into county small multiples with funnel-plot honesty bands; the viewer builds the cascade by
  dropping measure chips onto stage slots. Combines dots-that-move (V01), funnel honesty (V06), isotype people (V03),
  and the chips/shelves kit.

## House bar
Games checked against: Factorio (production stats, flow lines), Mini Metro (calm motion, line clarity), Civilization
VI (nested tooltips / Civilopedia links), Hades (press feedback, juice restraint), Slay the Spire (card hover lift).
Sound: tiny WebAudio blips, off by default, mute remembered. prefers-reduced-motion: dots jump, no trails, no pulses.
Principles (P51): Nielsen visibility of state (shelves always show what's placed), recognition over recall (chips
show meaning on hover), Fitts (big drop targets), Hick (radial pocket shows 6 at most then "more"), Gestalt common
fate (dots moving together read as a group). Bends: Look B hides the field list until asked (bends visibility for
space; the pocket's hint chip stays visible).
Synthetic data (V01, V06, personal best) says so on the page and links docs/33-how-we-make-synthetic-data.md.

## Changed after seal (built 2026-12-20)
- The rows decided the third common pick: V06 outscored V02 on my own ballot, so V02 became my wildcard and is not built yet.
- V03 colour: four regions as blue, orange, aqua and a neutral grey, because no four hues of our palette pass the all-pairs colour-blind check for a scatter (validator run); legend, hover and labels carry the region too.
- Personal best stage counts: this pop-health cut stores HbA1c *tests* and primary care *visits*, not tested members, so those stages are capped at the stage before, per group, and the page says how many rows were capped (held for exact tested-member counts from fact_member_year).
- V06 and the personal best read the layer straight from semantic-layer/ux/suite/rows (fields, measures, notes): chips show the layer's expression and notes.
- Not done yet: recorded clips (GIF/MP4), and the V02 wildcard.
- GPU addendum (Will 05:47Z, after seal): kit/gpu.js, a WebGL2 layer of instanced soft points with comet trails faded on the GPU (ping-pong framebuffers). V01 draws every patient as a glowing comet; V03 people-as-dots runs at one dot per million people (about 3,000 dots in 1960, 8,000 today). Without WebGL2 both fall back to the canvas versions automatically (the gpu options are switches too).
