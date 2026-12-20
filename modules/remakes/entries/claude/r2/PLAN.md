# Claude, round 2: Journey Studio (sealed before building)

Will, 06:54Z: none of the patient flows clearly beat the original, there was little UX work, and no semantic layer
made the UX. Spend the GPU on making the UX robust and high quality.

## What I'm building

**V01 · Journey Studio.** The same 1414 + 1358 synthetic patients as the original, but every control on the page is
made from the journeys layer (`semantic-layer/ux/journeys/rows/objects.csv`, 1295 rows), and you can watch it happen.

1. **The layer deck.** The 35 `field:` rows become cards, grouped by their `layer:` (Care, Finance), each with the
   `kind:` glyph, its role, unit, type, source and the `derived` rule. Rare fields fold under "more".
2. **Sockets on the map.** Colour, Size, Ring, Lanes and Show are sockets drawn on the map itself. What a socket
   accepts is read from the rows: `colors_by`, `sizes_by` and `rings_by` relations, roles and types. Drag a card and
   every socket says yes or no (with the reason) before you drop. Drop and a glowing lineage cable ties the socket to
   its card; the dots take the new colour in a wave that starts at the socket.
3. **Fields without a mode still work.** A dim field with no colour rows (sex, plan, condition…) gets generated
   colours from a validated palette, marked "generated, no rows yet". A row-backed mode uses its `cat:` colours.
4. **Lanes by anything.** The original split lanes only by way in. Here any low-cardinality dim makes the lanes
   (payer, acuity, condition, age band), using `stage:` x positions from rows.
5. **The recipe strip.** The current picture as rows (`encoding,field,layer,source`), two-way: edit a row's field
   and the socket changes; copy as CSV.
6. **Assemble.** A "build it from rows" run starts on an empty canvas: bands, then zones, then patients, then each
   encoding snaps in, with a ticker naming the row that just did it. Then it hands the controls to you.
7. **Patient thread.** Hover a dot: its whole 30-day path lights as a glowing thread with timestamps, and the card
   is made from the `cardrow:` rows, each row tagged with its layer.
8. **Zone focus.** Hover a crowd: only flows in and out of it stay lit; its card shows the zone's `note`, the live
   count, the mix as a donut, and median time there.

## Kept from the original (and how each is beaten)

KPI tiles that open a focus (kept, from `kpi:` rows, plus sparkline of the last day); status colours (kept, rows);
crowd rings showing way-in mix (kept, now any colour mode can be the ring); clock with a knee and ticks (kept, from
`clock:`/`tick:` rows, plus scrubbing with momentum); captions from `beat:` rows (kept, they now also light the
socket or focus they talk about); find box (kept, plus field-aware search: `payer:EC`, `esi:1`); lanes switch
(generalised, above); calendar-week clock (kept, second clock row).

## GPU spent on the UX

WebGL2: instanced SDF dots with soft shadows and rims, colour/size transitions staggered as a wave, flow ribbons
between zones whose width tracks recent flows with moving pulses, glowing patient thread, focus dimming. Spring
physics for every dot (seats re-pack smoothly). CSS compositing for depth: frosted panels, card tilt while dragging,
magnetic snap. Canvas 2D fallback draws the same picture without the effects.

## Two looks (P44)

- **A · Deck:** field-first. Cards sit in a right-side deck; drag a card to a socket on the map.
- **B · Fan:** socket-first. Click a socket and the fields it accepts fan out around it as an arc of cards; hover to
  preview the picture live, click to commit. No side panel at all; the map takes the whole screen.

## Second piece

PB/V06 with the same deck and sockets on Cedar Valley layer rows, if time allows.

## Principles (P51)

Direct manipulation, recognition over recall (accepts/refuses before drop), visibility of system status (ticker,
cables), progressive disclosure (rare fields fold), consistency (same sockets in both looks). Bent: "minimise
motion" is bent for the assemble run (skippable, off under reduced motion).

Games checked against: Factorio (sockets and belts), Slay the Spire (card hover and fan), Mini Metro (calm lines),
Into the Breach (show the outcome before you commit).

## Changed after seal

- 07:13Z Will's addendum (game HUDs, sci-fi FUI; only minor 3-D: depth, transparency, shadows): added thin glowing HUD
  corner brackets on floating cards (R07, reference only), kept every panel flat with frosted transparency and shadows.
- Second piece is **V06 Measure Bench** (Cedar Valley rates in a funnel plot): same sockets, deck and fan, fed by
  fields-examples, measures-examples and notes-examples rows plus round 1's measures-cv.csv.
- 07:16Z Will's addendum 2: one Meat, one Pasta and one origami/papercraft skin, done as GPU skins of Journey Studio (#skin=meat|pasta|paper).

### Added 12-20 18:xx Z (filling the gallery blanks)
- V03 World Bench: Gapminder bubbles with the same bench (deck, sockets, fan) on rows/fields-v03.csv and rows/cats-v03.csv. Size takes only rows that add up.
- PB Cascade Bench: the diabetes care cascade, one GPU dot per synthetic person. Stages are rows/cascade-stages.csv with a `within` column, so a stage socket only takes a row nested in the stage before. Compare dims in rows/dims-pb.csv, busters in rows/busters-pb.csv (P50). Synthetic people are drawn in build_r2.py from the Cedar Valley layer's counts.
