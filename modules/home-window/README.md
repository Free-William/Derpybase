# Derpy Home: the team window

*Claude's blind take on Personal / Portable Derpy / DERPYBase Home, 2026-12-20. Built without seeing the ChatGPT/Codex or Gemini/Antigravity takes.*

Derpy Home is not another Studio. It's the window you keep open to see **your team of AIs**: who's here and awake, what they're saying, how much of each one's allowance is used, what work is out and with whom, and what's been going on behind the scenes. It runs the **Brain Carnival** (every part on [the Brain Carnival page](../../pages/mind-palace.md) is a ride here), and it uses DERPYBase Studio where Studio is the right tool: any usage, work, backstage or ride table opens in Studio with one press.

Open `index.html` from a checkout (any static server at the repository root; `python -m http.server` is enough). Both grounds are invented, and every invented thing links to [how we make synthetic data](../../docs/33-how-we-make-synthetic-data.md).

| Midway at dusk | Ledger by daylight |
|---|---|
| ![Midway: your AIs as tents and carts around the Green, glowing lights along the paths, rides on an outer ring](midway.png) | ![Ledger: one lane per AI with today's talk on a time ruler, window bars, and the rail as an accordion](ledger.png) |
| **The grounds**: you and the Green in the middle; cloud AIs as tents on the top arc, your boxes' agents on the right, local models as carts, the seven homes on an inner ring with their residents orbiting. Talk and work travel the paths as lights (WebGL2 on your graphics card). The rail is a stack of ticket stubs; right-click opens a **ring** of actions. | **The daybook**: one lane per AI, today's messages on a time ruler joined sender to receiver, each AI's window as a bar, open work as tickets, the Carnival as a strip of rides along the bottom. The rail is an **accordion**; right-click opens a plain **list** of the same actions. Calm motion, serif type, no GPU needed. |

## What's in it

The map is always on screen. A slim rail of six tabs sits on the right; a tab's panel slides out beside the map (the map re-centres, nothing hides under it) and folds away with Esc.

| Tab | What you do there | Rows it reads |
|---|---|---|
| 💬 **Talk** | Ask one AI, a few, or **the room**; answers come back side by side with who was consulted. Send the same thought as raw words, a map or a spec (Carry). Tick *long shot* to log an idea under Ask it anyway. Copy the take-home workflow for any chat outside Derpy. Asleep AIs say so instead of pretending to answer. A local model (Savant at 127.0.0.1) really answers if it's running. | `rows/talk.csv`, `rows/replies.csv`, Studio's ask-box providers (`semantic-layer/ux/byom/providers.csv`) |
| ⏱ **Usage** | Every AI's window and week as a ring, a 7-day sparkline, reset time, and a SPEND / STEADY / HAND OFF verdict (rule P19), from the installer's real meter rows where there are any. Energy in Wh beside token counts from `modules/green` factors. Local share of answers. This week's games from the real `modules/cloud-trials` results. The pledge. | `rows/usage.csv`, `installer/wake-meter.csv`, `modules/green/rows/factors.csv`, `modules/cloud-trials/rows/results.csv` |
| 🎟 **Work** | *Needs you* first (owners who fell asleep, work waiting for a check). Drag any ticket onto an AI **on the map**, or onto a lane: the gate says yes or why not *before* you let go. It's the Tasks module's own `moves.csv`, not a copy. A router suggests who should take each open item: skills, then local first, then headroom. Hand-off returns an asleep owner's work (P31). | `rows/work.csv`, `rows/routes.csv`, `modules/tasks/rows/lanes.csv` and `moves.csv` |
| 🎡 **Carnival** | All 30 rides: the 27 parts of the Brain Carnival page plus its promises, *meet the team* and the green pledge, in five neighbourhoods. Each says what it is (from `pages/rows/things.csv`), how it shows on the grounds, and **where it lives here** (a tab, a map layer or an action), with run, read and open-in-Studio buttons. | `rows/rides.csv`, `rows/hoods.csv`, `pages/rows/members.csv` |
| 🎭 **Backstage** | What actually happened, from the team's real rows: process-log rules, dead-ends, decision forks, long shots, pruned forks and safety stops, with a timeline wall of the last three weeks, filters, and *new since you last looked*. | the rows of `modules/process-log`, `deadends`, `forks`, `ask-anyway`, `pruned` |
| 🌱 **Grow** | Where your grounds are and what opens next. The promise wall (W1-W8 from Get Derpy, each lit when the place it lives is open). What's installed, and that nothing runs unless you say yes. | `rows/growth.csv`, `rows/promises.csv`, `modules/get-derpy/rows/promises.csv` |

## It grows with you

The grounds start as **a tent** (you, one AI; Talk, the front gate's rides and Grow) and grow into **a stall**, **the midway** and **the fairground** as you add AIs, ask questions, run a local model, get a box of your own and take in homes. Unopened rides are drawn as **empty lots** with a sign saying when they open; when a stage is reached the grounds ripple, the lots fill and the new tabs unlock. Nothing is ever locked away: any tab or ride opens early from its menu, and Grow previews every stage. The stages, what each needs and how many lots it opens are rows in `rows/growth.csv`.

Pick *Day three with Derpy* at the top and send two messages to watch a tent become a stall:

![Day three: two questions to the room, the grounds ripple, Usage and Work unlock, nine rides move onto empty lots](grows.gif)

## One action list

Every object (an AI, a ticket, a ride, a message, a backstage event, a tab) takes its actions from one table, `rows/verbs.csv`. Right-click, Shift+F10, the tooltip's first three and the letter keys on a focused object all read the same rows, so they can't disagree. Actions the gate won't allow stay on the menu, greyed, with the reason. Sending a file through the little door is tier `sure`: it always asks.

## Every object says what it is

Hover or focus anything for a card of cues: its kind, family, model, status, window use, open items or residents, and its first actions. **X-ray** (🩻 or Shift+X) writes the row and file behind every object on the map and shows the whole row in the card.

## Feel, sound and access

Effects come from the [feel library](../../semantic-layer/ux/feel/library/README.md) by element kind (`data-fx`), so Midway takes its Arcade gains and springs and Ledger its Desk values; the events that fire them are `rows/cues.csv`. Sound is off until you switch it on, and the switch is remembered. **Calm** (🌙) dims and thins the lights. Under reduced motion the lights are drawn once and never loop; under forced colours the GPU layer is hidden and the SVG carries everything. Without WebGL2 the same lights are drawn on a 2D canvas, fewer of them. Every colour pair in `rows/looks.csv` is checked for 4.5:1 contrast (C09). Gamer check against: Stardew Valley's map and calendar (the grounds and the daybook), Hades' Mirror of Night (locked-but-visible growth), Factorio's alt-mode (X-ray), Overwatch's ping wheel and Mass Effect's power ring (the ring menu), Slay the Spire's map (lots you can see before you reach them), Animal Crossing's town hall notices (Backstage).

## The rows

| File | One row is |
|---|---|
| `rows/tabs.csv` | a rail tab: key, the growth stage it opens at, the map layer it lights |
| `rows/looks.csv` | a look: its stage (grounds or lanes), rail (tickets or accordion), menu (ring or list), corners, motion, colours, the feel-library look it uses |
| `rows/rings.csv` | a ring of the grounds and which kinds of thing it holds |
| `rows/agents.csv` | an AI, home or you, per grounds: kind, family, model, provider, meter, energy factor, skills, status |
| `rows/usage.csv` | one AI's use on one day, with window and week percent and when it was read (invented) |
| `rows/talk.csv`, `rows/work.csv`, `rows/beats.csv` | invented messages, work and behind-the-scenes beats |
| `rows/busters.csv` | the traps the invented data sets on purpose (a meter over 100%, a stale reading, seconds instead of tokens, an owner who fell asleep, a reply nobody asked for, a hold) and what the page must do |
| `rows/routes.csv` | the router's rules, in order, each with its reason |
| `rows/verbs.csv` | an action: what it applies to, its tier (look, do, sure), key and what it does |
| `rows/layers.csv` | a map layer: key, default, what it draws on the GPU and without one |
| `rows/rides.csv`, `rows/hoods.csv` | a Brain Carnival ride and its neighbourhood: the part, where it lives here, how it shows on the grounds, its command and its status file |
| `rows/promises.csv` | where each Get Derpy promise lives here |
| `rows/growth.csv` | a growth stage: what it needs and how many lots it opens |
| `rows/cues.csv`, `rows/families.csv`, `rows/replies.csv`, `rows/notes.csv`, `rows/profiles.csv`, `rows/lanes_order.csv` | feel cues, family colours, demo reply voices, words the page says, the two grounds, lane order |

`python build.py` checks the rows and writes `window_rows.js`; `--check` fails if it's stale. The checks, each with a known-bad row in `test_window.py`:

- **C01** every part on the Brain Carnival page has a ride, and so do its promises, *meet the team* and the pledge (a new part can't join the Carnival without a place here)
- **C02** every Get Derpy promise says where it lives
- **C03** every place a ride, promise or tab names exists, and every command and status file it points at exists
- **C04** day one opens at most three tabs, and every stage needs at least as much and opens more lots than the last
- **C05** one action list: known kinds and tiers, three or more actions per kind, no shared keys, the door always asks
- **C06** agents, usage, talk and work point at things that exist, in Tasks lanes that exist
- **C07** invented rows say so, the synthetic-data page exists, and there are busters
- **C08** effects and looks use the feel library's own names, and the two looks differ in more than colour
- **C09** text contrast at least 4.5:1 in every look

`node test_page.js` (Playwright) drives the page as a person would: both looks, both grounds, every buster, drag-and-drop through the gate, the ring and list menus, growing from a tent to a stall, opening early, the hand-off to Studio, reduced motion and no WebGL. `python ../../tools/mutate/run.py modules/home-window` runs the deliberate breaks in `mutants.csv`.

## Honest limits

- **It's a page over a snapshot**, not wired to a live Derpy Home yet: talk replies are demo voices (they say so) unless a local model is running at its provider address; Run copies the ride's command unless the page is served by Derpy Home; the little door and the tray only exist in Derpy Home and Derpy Desktop. The next step is reading the switchboard bus and `derpy home`'s API instead of `rows/talk.csv` and `rows/work.csv`.
- **Usage numbers are invented**; only the meter thresholds, energy factors and weekly games are real rows.
- **Backstage is real** but frozen at build time; `build.py` reruns to refresh it.
