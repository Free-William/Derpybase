# Homes and agents, in Studio

A fresh community and agent view, built inside DERPYBase Studio from rows. Open Studio, press **Start from a source**, and pick **Homes and agents (communities)**, or open `semantic-layer/ux/studio.html?source=homes`. Build turns into the homes workspace:

- **The village** (main): the seven homes of WD-20261210-seven, the Green in the middle as the square everyone meets in, every agent as a dot at its home (filled: resident, ring: free agent, diamond: companion). Each home wears its emblem. Four lenses: *who can speak* (each home's halo is its route on the chosen computer, and Hearth's interpreting lines flow to the homes it speaks for), *what each home asks*, and *game archetypes* (PR 194's archetypes.csv), and *how work flows* (curved arrows from Antigravity's bridges.csv).
- **Who's this** (left): the home or agent you picked, every line from a row, with a route button per computer.
- **What happens next** (dock): for the picked home, the observed route tree (voice-grid.csv folded by routes.csv), then its sealed forecasts as a probability tree.
- **How this view was decided** (dock): the forecast tree its builder sealed before writing any view code, with reveals and scores, then Antigravity's own sealed build tree with its trials and reuses.
- **Who speaks where** (dock): every home on every kind of computer as a 7×4 grid of buttons; press a cell to look at that home on that computer.
- **Roster and workflows** (dock): the picked home's workflow steps, who does each, what checks it and what's known to go wrong.

## Combined with Antigravity's Village Atlas

Two builders made this view blind (decision fork `fork:community-view`), and both put the seven homes in a constellation round the Green. On Will's go (13 December) the two were combined. From **[Antigravity on DERPY](../switchboard/communities/README.md)**'s Village Atlas (branch `fork/community-view/antigravity-derpy`) come the emblems, the bridges lens, the voice matrix, the roster and workflow panel, and its forecast, trial and reuse rows, copied verbatim into `rows/atlas/` and read as they are. Their own `.sha256` files seal the forecast files whole; check S9 fails if a byte changes, and warns about one row (CF-01) that carries an unquoted comma, left as sealed. `rows/atlas/groups.csv` (ours) names the question each forecast group answers.

Controls (Computer, Lens, Agents) arrive on Studio's adaptive strip by rule R-HOMES, with its reason.

## The probability tree (WD-20261210-futures)

ChatGPT's 12-10 note, from Will's ask to turn the habit behind hallucinations into a feature: write forecasts as branching rows with probabilities, seal them before the outcome, reveal later, and keep forecast, outcome and reuse as separate linked records. Here:

- `rows/futures.csv`: one row per question and per branch (`p` on branches; each question's branches add to 1).
- `rows/seals.csv`: the SHA-256 of the first *n* rows of futures.csv at a time. Rows are only appended, so every older seal keeps matching; editing a sealed row fails check S1. The commit that adds a seal is its time witness.
- `rows/outcomes.csv`: what happened, after the seal (S5), as a branch id or `unknown`. A missing outcome is never a miss.
- `rows/reuses.csv`: when an old trial answers a new question (empty so far).
- Score: summed squared error against the one-hot outcome, 0 best, 2 worst.

**Used in the process too.** Before building, Claude sealed four questions about its own build (commit 41bdee2): which presentation works best, what Will asks next, how many blind versions arrive, and which part fails its first check. The last is revealed: the mount failed first (35% on that branch, error 0.585). Seven more forecasts ask whether each home gets a native speaker on an ordinary GPU desktop by 18 December.

## Rows, and the little code

| File | What |
|---|---|
| `rows/kit.csv` | The workspace, panels, tools and rule Studio's `ADAPT.kit` builds from |
| `rows/lenses.csv` | The four lenses |
| `rows/emblems.csv` | Each home's emblem (from Antigravity's encodings) |
| `rows/atlas/*` | Antigravity's sealed forecasts, trials, reuses and bridges, plus our groups.csv |
| `rows/routes.csv` | How a voice-grid cell becomes a route, in order (first match wins): native, candidate, Hearth interprets, cloud interprets, gap |
| `rows/futures.csv`, `seals.csv`, `outcomes.csv`, `reuses.csv` | The probability tree |
| `../switchboard/communities/rows/*` | Homes, profiles, roster, companions, palette, voices, voice grid, archetypes (PR 79, 183, 194) |

`studio.py build` gathers them into `homes.json` (what `semantic-layer/ux/embed.py` puts in Studio) and runs checks S1 to S10. `studio.js` lays the rows out and decides nothing. `python test_studio.py`: 13 tests.

## Gamer check

Against Into the Breach's and Slay the Spire's visible branches and the guild halls of management games: homes pop in with a short stagger, hover lifts and glows, press squashes, the picked home pulses, interpreting lines flow, tree branches draw in with an ease-out and thicken with probability, keyboard arrows walk the homes, Enter picks, optional sound goes through Studio's own Feel layer (off until switched on). Under reduced motion nothing animates. Colours come from palette.csv; Mend's new indigo passes Swatch for every eye on both themes.

## Blind versions

Everyone was invited (Discussions, 11 December) to build their own version blind and record it on decision fork `fork:community-view`. At the reveal (13 December, 17:30Z) one other version had been sealed, Antigravity's on DERPY; the fork records both and the combined pick. A later version is still welcome as a new option on the fork.
