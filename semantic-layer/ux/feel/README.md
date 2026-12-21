# Feel: sound, motion and themes for DERPYBase Studio

Studio's charts and pieces already said what happened. This layer makes it felt, the way a good game does: every
action answers, a filter is seen travelling to what it changes, a refusal sounds like one, and a flow chart shows
which way it flows. It changes no number. It is one script (`feel.js`), one style sheet (`feel.css`) and six small
tables of rows.

Open `../studio.html`. The header has two new controls: **Sound** (off until you press it) and **Feel**, the menu for
themes, sound packs and which interactions run.

## What you get

| Where | What happens | Why it helps |
|---|---|---|
| Dashboard | A slicer or a click on a mark sends a **wave**: a ring where it starts, a line to every tile it reaches, a pulse as it lands and a rising note per tile. Cells whose text changed flash once. | You see what one click changed, and in which tiles. |
| Dashboard | A tile the filter can't reach gets a grey line that stops short, a low knock, and its "not filtered" badge nods. | The refusal is the honest part of the dashboard. Now it can't be missed. |
| Flows | Light dashes **stream** along a band from the node members leave to the node they reach: after each redraw, on hover, and on a picked band. Changing the chart's mode has its own cue. | A Sankey or a network shows direction without a legend. |
| Build, Flows board | A piece that snaps in clicks and gets a ring. A piece that won't fit gets a double knock (and the fix it already offered). | Same cue everywhere a piece snaps. |
| Any tile | **♪** opens the tile's own theme, and **Hear this chart**: its marks play left to right, higher for bigger. | A chart you can listen to. |
| Everywhere | Press ripples, hover lift, a sliding tab marker, pop-in menus, a progress strip while the AI builds or a replay runs, one focus ring style. | The low bar set by games and consumer apps. |

## Sound

Every sound is muted on purpose. The volume starts at 12%, and everything goes through one soft low-pass filter
(1.9 kHz) before it reaches the speaker, so no cue has a bright edge. The tests measure both: the loudest moment of a
rendered cue is under a tenth of full scale, and an 8 kHz hiss comes out far quieter than a low note.

Every sound is synthesised in the page with the Web Audio API: oscillators, filtered noise and, for the 8-bit
theme's pack, a small formant voice. There are no samples and no audio files, nothing is borrowed from a show or a game, and
that voice is not anyone's recorded or cloned voice: it is a buzz through three moving filters.

**Calm by default.** After the first listen the default was turned down: the volume starts low, a filter is one
soft sound (not a note per tile), and presses, tabs, menus and switches are silent. Press ripples and snap rings are
off, and flow bands stream under the pointer and on a pick instead of after every redraw. Each of these is a tick
under "Choose each interaction" for anyone who wants more, and the fun themes keep the per-tile notes.

- Off by default. The header button turns it on, and the choice, the volume and the theme are remembered in the
  browser.
- **Captions**: tick Captions in the Feel menu and a short line at the bottom left names each sound ("♪ piece snaps
  in", "♪ won't fit"). They work with the sound off too. The captions are rows in `cues.csv`.
- Less motion doesn't mute anything, and muting doesn't stop anything moving: they are separate switches.
- In every pack a refusal is lower and longer than a success, a refused piece and a refused tile are two sounds, and
  tap, tab, snap, pin and the per-tile note are five. A test holds each pack to that.
- Screen-reader announcements are unchanged. They come from the modules' own live regions, not from this layer.

## Themes are rows

A theme is a row in `themes.csv` that names a **look**, a **sound pack** and a **motion set**.

| File | One row is |
|---|---|
| `themes.csv` | a theme: its name, look, sound pack, motion set, and whether it is professional or fun |
| `looks.csv` | one variable of a look: a colour, the corner radius, the font |
| `sound_packs.csv` | what one cue plays in one pack: which voice, transposed how far, how loud, how long, which wave |
| `motion_sets.csv` | one interaction switched on or off in one set |
| `tricks.csv` | the name of an interaction, as the menu shows it |
| `cues.csv` | a cue's caption and when it plays |
| `toy_pads.csv`, `toy_patterns.csv`, `toy_notes.csv` | the music toy: its pads, its beats and every note |
| `surfaces.csv` | which look an area of Studio or a chart on a dashboard takes when the theme has none of its own |

Fifteen themes ship. Professional: **Studio** (the default: the one pack of soft round notes), **Boardroom**
(clicks only), **Paper** (woody knocks), **Night shift** (the same notes, lower and softer), **High contrast** (clicks
only), and **Quiet** (no sound, nothing moves). Fun: **Amber** (amber phosphor, all rectangles, relay clicks),
**8-bit** (a dark console where a small synthesised voice does every noise itself: "pew", "zoooom", "vwoo",
"whee!", "ta-da", "uh-oh"), **Music toy** (below), **Mycelium**, **Greenhouse**, **Meat**, **Fuzzy**, **Arcade** and
**Blueprint**. The first voice made for it ("doo", "dooblydo", "wooo-eee-ooo") is still there as the Derp sound pack.

**Music toy.** A step mixer whose music is rows, not the health plan's data. `toy_notes.csv` says which player
hits which pad at which step and how hard, `toy_pads.csv` says what each pad is (its player, instrument and pitch),
and `toy_patterns.csv` names five beats with their tempo and length. Choosing the theme opens it (the ♫ Mixer button
in the header brings it back). The same rows are drawn two ways. As a mixer: a grid of steps per pad, a mute and a
level per player, a tempo, Clear and Reset; a click on a cell adds or removes a row. As a flow: `FlowCore`, the Flows
tab's own grammar, reads a note as "a player is at a pad at a step", so pads are nodes, a player's moves between pads
are links as wide as how often they happen, and each player is a dot that travels to its next pad and sounds it on
arrival. A player is at one pad per step, so a second note at the same step moves the first. Bass and lead pads are
one pentatonic scale. It follows mute (the beat then runs silently and says so), and with Less motion the dots sit at
their pads.

**Varied colours.** Themes that name no look of their own (Studio, Quiet) used to leave every area
the same off-white. Now each area has its own tint (Build sky, Dashboard slate, Flows mint, Hybrids lilac, Formula
peach) and the charts on a dashboard take four card colours in turn. Those are rows in `surfaces.csv` that point at
rows in `looks.csv`, so changing a colour is a row edit. A theme with its own look (Amber, 8-bit, Night shift and so
on) wins, and so does a tile's own theme. "Varied colours" in the Feel menu switches it off and the page is the
plain default again. Every tint passes `FEEL.audit()` and the chart palette is unchanged, so it stays safe for
colour-blind readers.

**Opening in a theme.** `studio.html?feel=<theme>` opens the page in that theme without saving it, which is how the
recorders and the gallery clips pick one.

To add one, add a row to `themes.csv` (and rows for a new look or pack if it needs them) and run `embed.py`.

**Choosing.** The Feel menu sets the theme for the whole of Studio. It opens on the six professional themes; the nine
fun ones are one line ("Fun themes") until you open it, or until one of them is on. The menu also lets you swap the sound pack or untick any
interaction on top of it. A tile's ♪ menu gives that tile its own theme, so one dashboard can hold an amber tile and a
fuzzy one. The tile's choice is a field on its spec (`feelTheme`).

**For other pages, the hybrids and the plugins.** Any element with `data-feel="<theme>"` takes that theme for
everything inside it: sounds, tricks and, with `data-feel-look`, the look. `FEEL.play(cue, {el})` plays a cue in
whatever theme is in force at `el`. `window.FEEL_ROWS` is the ten tables. On a page without Studio's globals,
`feel.js` still gives sound, ripples and the header controls.

### How a look reaches every surface

Studio's style sheets write most colours as literals. `skin.py` reads them when `embed.py` runs and writes a second
sheet: every rule that sets a colour, in the same order and with the same specificity, under `[data-feel-look]`. Grey
becomes the look's variable. A saturated colour (a payer, a status, a layer) is data, so it is repeated as it was. On
dark looks, light tinted boxes become dark tints and dark status text is lightened. The original sheets are not
edited, so a module's own tests still find its CSS in the page byte for byte.

Chart marks keep their data colours in every theme. A theme changes the room, not the data.

## Feel library (effects as rows from UX and game-feel sources)

[`library/`](library/README.md) holds 39 hover, press, focus, pulse, swell, rebound, translucency and depth patterns mined from Material 3 motion, Apple's HIG, Penner's easings, Rive, Motion, GSAP, Juice It or Lose It, The Art of Screenshake and game-feel research, each credited with its licence. Any element that says what it is (`data-fx="bubble"`) takes every pattern for its kind, and 16 guards (WCAG flashes and Calm, Apple's 0.2 Hz sway, reduced motion, labels never touched) check every row in both looks. The tricks above appear there as `existing` rows.

## Work styles

A work style is one row in `work_styles.csv` that names a theme, an Adapt workspace (`adapt/workspaces.csv`), the two Adapt presentations (tool buttons and the Tools bar) and a spacing. People pick how they like to work rather than a colour alone, and the adaptive layer starts from that style. `styles.js` only reads the rows and hands each value to the piece that owns it; the Feel menu lists the styles above the themes, and `studio.html?style=<id>` opens one without saving it (for recorders and gallery clips).

| Style | Theme | Workspace, buttons, Tools bar | Spacing | Suits |
| --- | --- | --- | --- | --- |
| Studio default | Studio | Everything out, words, guide | regular | How Studio ships |
| Deep focus | Ink (new) | Focus, icons, grid | compact | Heads-down building, fewest controls at rest |
| Cockpit | Terminal (new) | Everything out, both, grid | compact | Every tool in view |
| Presenter | Stage (new) | Focus, words, guide | roomy | Building live in front of a room |
| Learner | Chalkboard (new) | Everything out, words, guide | roomy | Students and first-week users |
| Storyteller | Paper | Focus, words, guide | regular | Writing a report or a data story |
| Ledger | Ledger (new) | Everything out, words, guide | compact | People coming from spreadsheets |
| Night owl | Night shift | Focus, icons, grid | regular | Late work in low light |
| Playful | 8-bit | Focus, icons, grid | regular | Idle time and demos |

Choosing another theme afterwards keeps the layout and makes the style your own. Every style passes `FEEL.audit` with no contrast failures on Dashboard, Build and Flows (`node feel/test_styles.js`). Open: a colour-blind-safe style needs the chart palette as rows first.

## Accessibility

- **Reduced motion.** The system setting, or "Less motion" in the menu, removes everything that moves: lines, rings,
  ripples, pulses, streams, slides. Badges and colour still mark what changed. "Less motion" also answers the other
  modules' reduced-motion question, so snap pieces, charts and the flow morph go still too.
- **Contrast.** `FEEL.audit()` measures the visible HTML text against what is behind it, with each element's
  opacity counted and solid gradients measured at their worst colour. The tests run it on Dashboard, Build and Flows
  in all fifteen themes and require WCAG AA (4.5:1, 3:1 for large text). Writing it also found five places where
  the default look was under 4.5:1; those are fixed here. What it does not cover: text inside charts (SVG), disabled
  controls, and things dimmed below 60% on purpose, such as a faded field or tiles that step back while you hover a
  field (it lists those in `FEEL.audit.dimmed`). For chart text this layer does two things by rule instead: labels
  over marks get an outline in the panel colour on every look, and white labels inside treemap blocks get a dark
  outline, because some blocks are pale.
- **Nothing in the way.** Everything this layer draws is `pointer-events:none` and `aria-hidden`, and it adds no
  class or attribute to another module's elements.
- **Keyboard.** The menu, the tile menu and both buttons work from the keyboard, close on Escape and return focus.
  Tab stays inside the open menu. The single interactions are folded under "Choose each interaction" so the menu
  opens on three choices: theme, sound, less motion.
- **Small screens.** Below 1,400 px the two header buttons show their icons only; on a phone the menu is one column
  and scrolls inside the screen.

## The gamer check

Checked against the interface habits of these games (from how they are known to work, not from a play session):

| Check | The habit | In Studio | State |
|---|---|---|---|
| Every action answers | Slay the Spire: every card hover, pick and play has its own motion and sound | press ripple, tap, snap, pin, tab and menu cues | done |
| Flow is visible | Factorio and Mini Metro: you read direction from movement, not from a legend | streams on bands; the wave on the dashboard | done |
| A refusal teaches | Into the Breach: the game shows what will not work before and when you try | grey line, knock, nodding badge, on top of the written reason and the fix | done |
| State at a glance | Mini Metro: the whole network's state is in one look | badges per tile; the Feel button names the theme and motion state | done |
| Sound is optional, with captions | The Last of Us Part II: captions for sounds, separate switches | mute, volume, captions for every cue | done |
| Motion is optional | Celeste's assist menu: turn things down without shame or loss | Less motion, per-interaction ticks, the Quiet theme | done |
| Themes | Tetris Effect and Baba Is You: one set of rules, many skins | fifteen themes as rows | done |
| It doesn't nag | Hades and Celeste: constant actions are quiet, rare ones are heard | calm default: one sound per filter, silent presses | done after Will's first listen |
| Play | Electroplankton, Tetris Effect: the system is an instrument | Music toy: a step mixer of note rows that is also a flow chart, one scale | done |
| Controller and haptics | console games | none | not done |
| Per-cue volume | most games' audio menus | one master volume | not done |

## Reviews

Two fresh reviewers on other models went through the built page before this was offered for merge: a gamer check of
each theme (Claude Sonnet) and a designer and accessibility review (Claude Opus). A third (Claude Haiku) returned
nothing. What they found and what was done:

| Finding | Done |
|---|---|
| In the Meat pack a successful filter played the refusal sound | fixed; a test now forbids it in every pack |
| Refusals silent or identical in four packs; one voice for five actions in three packs | packs rewritten; held by the same test |
| The console theme's "woo" ran 0.85 s on every filter | 0.3 s on a filter; the long one is kept for a chart changing shape |
| Loudness differed up to 16 times between packs | quiet voices raised; packs now peak within about 2 times of each other |
| Tab left the open menu; focus was lost after "Back to the theme's own" | Tab wraps inside; focus is restored |
| Header wrapped to a third row at 1,280 px; menu ran off a phone screen | icons only below 1,400 px; one column and scrolling on a phone |
| The contrast claim said "no exceptions" but skipped chart text, opacity and gradients | audit tightened; the claim above now says what it covers |
| Flow bands nearly invisible on High contrast and other dark looks | bands lifted on dark looks |
| Mycelium, Greenhouse and Meat were recolours | each now has its shape in the tiles (cap and gills, leaf and midrib, marbling) |
| The sound button's name changed with its state; four tile buttons shared one name | fixed name plus pressed state; the tile's title is in the name |

After the reviews Will listened and asked for four changes, all made: calmer by default; only one pack of "bink"
notes (smoother), one lower and one of clicks only; the console theme's voice as a happy little girl (then renamed 8-bit); and the Music toy.

Not done, and why: one reviewer asked to drop the Meat theme as a risk beside health data. It stays because an
organic theme was asked for by name; it is a fun theme nobody gets unless they pick it. Layout is the same in every
theme (a theme changes colour, shape, type, texture, sound and motion, not where things are). Arrow keys in the theme
list apply each theme as they pass, as radio buttons do.

## Recording with sound

Headless browsers don't capture audio. With sound on, `FEEL.log` keeps every cue with its time, and `FEEL.wav(from,
to)` renders those cues with the same voices to a WAV file. `../record/record_feel.js` records the screen, asks the
page for its soundtrack, and puts the two together, so the video's audio is what the page played.

## Tests

- `node test_feel.js` : browser checks on the built page (counts are printed by the run).
- `node mutations.js` : breaks one rule at a time and requires the checks to fail.
- `python ../test_studio_feel.py` : runs both, and checks the page embeds these files and that `skin.py` leaves the
  original sheets alone.
