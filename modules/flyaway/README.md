# That's the bar chart: a fly-away flex made of rows

Advertise one ordinary feature, the kind Tableau, Power BI or Excel also have. Then pull the camera back: it is one
small live piece of everything else that runs today. Playbook rule P73 (process log #67).

**What a person sees.** "Make a bar chart of absences by school." The chart is the real Studio suite on the invented
Grand Bend school district. Press **Fly away** and the camera pulls back ring by ring: the whole tool; what it keeps
(the Sunday absences it holds instead of counting, every field's source, the engine it picked, the other datasets);
six more live apps (patient journeys, rebuilt Tableau workouts, the mistake catalogue, Derpy Pocket, talk by voice, a
million bills in the tab); two heavy giants that run on a click (Wrecking Ball, A century of robot care); and the
receipts, a strip of underclaim headlines, each with the measured figure that beats it and a link to where it was
measured. Then: "That's it. That's the bar chart." Click any piece to go in and use it; Esc or the Back button comes out.

## Made of rows

| Rows | What they hold |
|---|---|
| `rows/flyaways.csv` | each fly-away: the ordinary ad, what it equals elsewhere, the caption, its look, its receipts, who designed it |
| `rows/rings.csv` | the rings the camera passes, in order |
| `rows/layers.csv` | every piece: ring, kind (`start`, `frame` live, `card`, `launch` on click, `receipts`), where it runs, where it sits, its receipt |
| `rows/cameras.csv` | the two cameras |
| `rows/forks.csv` | every option from the blind round, by family: kept, saved or dropped, and why |
| `rows/forks.csv` | every option from the blind round, by family: kept, saved or dropped, and why |
| `../../tools/doc-truth/rows/headlines.csv` | the receipts strip (doc-truth checks each floor is beaten 2x-1000x and that its receipt still says so, DT17) |

The cards' numbers are counted by `build.py` from Studio's own rows (holds, fields, datasets, demos), so a card
can't drift from the tool. `python3 build.py` writes `index.html` from `flyaway.html` and the rows; edit those, never
`index.html`. The site serves it as `flyaway/` beside the apps it frames (`site/apps.csv`).

## Two cameras, two ways apart (U5/P44)

| | Dolly out | Powers of Ten |
|---|---|---|
| Move | one continuous pull-back, log-scale zoom, slow start and settle | a jump per ring with an overshoot-and-settle, then a hold |
| Ring names | pills that light as each ring enters | a scale bar with ticks |
| Receipts strip | slides up with a spring | steps up in four frames |
| Sound (Feel kit, off until turned on, remembered) | `morph` once, a `tick` per ring, `done` | a `tick` per step, `done` |

Reduced motion (the system setting or Feel's own switch): no camera move at all; the whole board shows and the rings
cross-fade in one after another. Keys: Space flies, 1 or 2 picks the camera, Esc skips or backs out. `?cam=powers`,
`?auto=1` for recordings.

**Gamer check** (U4), against the pull-back reveals in Powers of Ten, the zoom-out map transitions in Civilization VI
and Spore's stage pull-backs, and the trailer "camera keeps going" shot: every piece glows on hover and gives on press;
flow lines draw from the tool to each piece as its ring enters; state at a glance from the ring ladder; the controls
fold to one button on the right so the board always has the room; contrast holds on the light board and the dark
posters.

## Tests

`python3 test_flyaway.py`: every live piece points at an app the site publishes, every receipt exists, nothing
overlaps, the opening shot sits inside the tool, the cards' facts come from Studio's rows, the cameras differ, the
headlines pass doc-truth, `index.html` is the build of the rows, and the page's script parses. CI: `flyaway.yml`.

## The blind round and its synthesis

Will asked (2026-12-30) for fly-aways and underclaim headlines as blind team challenges. Each family sealed its take
(SHA-256) before seeing the others; all seals were checked against the files before synthesis.

| Family | Fly-away | Caption | Cameras | Headlines |
|---|---|---|---|---|
| Claude | Wide: an attendance bar chart pulls back to the whole tool, what it keeps, six live apps, two giants, receipts | "That's it. That's the bar chart." | dolly out; Powers of Ten jumps | 7 |
| Codex (BEAST) | Deep, "One country, twice": one bar, the observations behind it, Region to Country, the same rows through time and per region, the gallery | "We needed one bar." | overhead dolly with the first chart kept in a corner; a still lens with paper masks lifted off a monitor | 7 |
| Antigravity (DERPY) | "Click a bar to filter": one click ripples out through the engine room, the datasets, bills and Wrecking Ball, the Power BI and Tableau round trip, the gate, voice and phone | "Anyway, click a bar to filter." | continuous strategic zoom; an exploded isometric stack where layer 1 stays full size | 9 |

What the synthesis kept, with credit (every option is a row in `rows/forks.csv`, kept, saved or dropped with a why):

- **Two fly-aways, picked in the panel:** Wide (Claude's) and Deep (Codex's "One country, twice", on the real Gapminder
  rows with Codex's caption and its honest line that each window is its own view, not one shared filter).
- **"Where we started" stays readable in a corner** while the camera pulls back: Codex and Antigravity both asked for
  it blind; in Claude's take the first shot shrank to a speck.
- **Five more headlines** from the other two families (`by` column in `headlines.csv`): the 1,840 breaks caught
  across the suites, the 300-kill durability run, single-row admission time, the full NYC 311 set, and compiled
  targets agreeing with the interpreter. Each fly-away picks its own seven for the receipts strip.
- **Saved for later:** Antigravity's click-to-filter ripple (needs a filter that crosses apps), its isometric stack and
  Codex's paper-mask camera (the next variant pair), and the Power BI / Tableau round-trip layer (runs in the Desktop
  tools, so it belongs on a card).
- **Dropped:** a compiler-coverage headline (reads as "only a quarter") and a semantic-check count that `truth.py
  --sync` rewrites whenever the suite grows.
