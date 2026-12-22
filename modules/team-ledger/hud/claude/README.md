# Claude's four HUD looks (blind round)

Four game heads-up displays over the whole team ledger: the usage band, the task-by-member grid and the side panel.
Each is a set of Studio pieces in `hud.js` (frames, sigils, cell glyphs, gauges, widgets) picked by one row of
`looks.csv`. Nothing is a picture: frames are paths computed for the box's size, avatars are sigils from a hash of the
name, gauges are arcs, orbs and needles from the usage rows, and widgets are drawn from the contributions.

| look | genre | gauge per cloud AI | widget | renderer | no GPU |
|---|---|---|---|---|---|
| Bridge | starship tactical | arc: today against the best day, ticks every 10% | radar: members by kind (angle) and how recently they worked (distance), a sweep lights each blip | WebGL2 | Canvas 2D fallback (`?gpu=0` or no WebGL2) |
| Party | fantasy party frames | sigil portrait, bar of today, fortnight pips, a mana orb of bytes with a sine surface | party: the six most active members, level from tasks, latest quest | SVG | yes |
| Pit lane | racing telemetry | tachometer: needle today against the best day, redline past 85% | laps: each day a lap, tasks touched by each cloud AI | Canvas 2D | yes |
| Command | real-time strategy | resource counter: total use, bytes, a 14-day supply strip | minimap: every task a tile, hue = the cloud AI that did most, brightness = members | WebGL2 | Canvas 2D fallback |

Cells in the grid change shape with the look (hex, shield, diamond, square), filled with the main role and ringed
with a dot per extra role. Keys 0-4 switch looks (0 is the plain ledger), `?hud=party` opens one. Sound is off until
you turn it on, one short synthesized cue per switch. Reduced motion stops the sweep, pulse and wave.

Open `index.html` (it reads the synthetic sample, `../../sample/`). Shots are in `shots/`.
