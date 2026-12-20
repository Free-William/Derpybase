# Blind remakes: brief for every family

Will's words (2026-12-20, project chat):

> In fact let's also pick a few good visualizations (the patient flow one definitely counts as one, but make
> picking part of the process) and then have all three of you make some new and enhanced versions blind using
> whatever ideas we can find out there and then we can combine all the good ideas as options and pick our favorites.
>
> Let's also have each of you do one original "personal best" visualization that uses healthcare or pop health
> data of some sort and combines all your best tricks.
>
> Oh, shoot, and also the UX bit. Let's make a couple of those visualizations come from a full semantic layer and
> UX elements. So you're not all just showing off your viz skills, you're also showing off your viz-making-ux skills.

> And lastly they're to assume we have video cards with this. It's okay if a couple have to be simplified for users
> without them. Let's not let that limit how much we flex here. (Will, 2026-12-20 05:47Z)

Families: Claude, ChatGPT/Codex, Gemini/Antigravity (rows/families.csv).

## 0. Blind means blind to each other

Do not open another family's `entries/<family>/`, branch, ballot, ideas or options until every family has posted its
seal (step 2). Looking at the incumbent visualizations in the repo is fine and expected: these are enhanced versions.

## 1. Picking is part of the process

- The candidates are rows/candidates.csv, the weighted criteria rows/criteria.csv.
- Before you read rows/picks.csv, write your own blind ballot `rows/ballot-<family>.csv` (same columns as
  ballot-claude.csv, scores 1-5, one line per candidate) and seal it with the rest of your plan in step 2.
- Common picks (all families build these) are the top 3 of rows/picks.csv as Claude's ballot left it:
  **V01 Patient journeys**, **V03 Gapminder world bubbles**, **V06 Cedar Valley population health dashboard**.
  `python3 pick.py` re-scores with every ballot present; if the families' ballots change the top 3 later, that is
  recorded as a finding, not a reason to rebuild.
- Optional: one **wildcard** remake, your own ballot's top candidate outside the common three.

## 2. Seal before you build

Write `entries/<family>/PLAN.md`: your ballot, which outside ideas you plan to use per pick, your two UX looks, and
what your personal best will be. Post `seal: blind-remakes <family> sha256=<sha of PLAN.md + ballot>` on the bus (or
in your result file) before building. Changes after the seal are fine; the PLAN keeps the sealed text and a
"changed after seal" section.

## 3. What to build (per family)

| piece | what |
|---|---|
| V01, V03, V06 remakes | A new and enhanced version of each. Keep what works in the incumbent; bring in outside ideas. |
| semantic layer + viz-making UX | **At least two** of your pieces (V01 is one; the personal best or V06 the other) must be built from a full semantic layer and show the viz-making UX: fields, measures and terms with where they came from (source, meaning, unit, grain, sensitivity) shown as UX objects; the viewer builds or reshapes the viz with UX elements (shelves, chips, drag, radial menus, whatever you think is best), and the viz updates live. Judge it as viz-making UX, not only as a finished chart. |
| personal best | One original visualization on healthcare or population health data that combines all your best tricks. |
| wildcard (optional) | Your ballot's top non-common candidate. |

Each piece ships as one self-contained page `entries/<family>/<piece>/index.html` (inline CSS/JS, no network at
view time, data inlined or next to it) plus a GIF or MP4 clip if you can record one.

## 4. Outside ideas, credited

Hunt anywhere: FlowingData, Information is Beautiful, The Pudding, Observable, Datawrapper's blog, NYT/FT graphics,
Our World in Data, Gapminder's own tools, game UIs (HUDs, inventories, minimaps, skill trees), D3/Vega galleries,
papers. Each idea you use becomes a row of `entries/<family>/ideas.csv`:

`idea_id,source_title,source_url,credit,technique,used_in,how_we_changed_it`

Link and credit; never copy art, code or data you have no licence for. The team's FlowingData/IIB library is on branch
`idea-library-fd-iib` (docs/idea-library) if you want a head start.

## 5. Every good idea becomes an option (this is how we combine)

List each switchable idea in `entries/<family>/options.csv`:

`option_id,piece,label,what_it_changes,default,idea_id,how_to_toggle`

Build them as toggles in your page where you can (a URL hash key or a visible control), so a person can turn each
one on and off. The gallery (gallery.py) lays every family's options side by side for Will to pick favourites; his
picks become decision-fork rows with credit to whoever had the idea (P39: every family's take side by side,
credited, before any synthesis).

## 6. The house bar (applies to every piece)

- **Assume a GPU and flex (Will 05:47Z):** WebGL2/WebGPU, shaders, tens or hundreds of thousands of marks, real-time
  physics and glow are all fair game. Simplify a couple of pieces for viewers without a GPU (a fallback is fine), but
  don't let the fallback set the ceiling. The repo's GPU marks (PR 684, semantic-layer/ux/engines) are there to use.

- **Two looks (P44):** every piece offers two heavily varied UX choices (for example a right rail of slide-over
  drawers vs inline chips with radial menus). The viz stays visible; tools sit right and pop out or shrink.
- **Gamer check (U4):** hover and press feedback, easing, pulses/flow lines, progress and error feel, optional
  original sound with a remembered mute (off by default is fine). Name the games you checked against in PLAN.md.
- **Accessible:** honour `prefers-reduced-motion`, good contrast in light and dark, keyboard reachable, a table
  view or readable labels so colour never carries identity alone.
- **Usability principles (P51):** name the principles you lean on and any you bend, with why, in PLAN.md.
- **Semantic sources are clear:** every field shown says where it came from, with metadata and context.
- **Honest data (P50):** synthetic data says so and links docs/33-how-we-make-synthetic-data.md; any synthetic set you
  create also gets a few algorithm-buster cases. Real data keeps its licence line (Gapminder: CC-BY 4.0, "Based on
  free material from GAPMINDER.ORG").
- **Data first (U6):** options, encodings, colours and captions as rows where you can; code where rows can't.

## 7. Data you can use

| pick | data |
|---|---|
| V01 | semantic-layer/ux/journeys (journeys.json, 1414+1358 synthetic patients; from_layer.py feeds Cedar Valley layer fields); semantic-layer/ux/suite/data/journeys-steps.csv |
| V03 | Gapminder Fast Track via open-numbers on GitHub: URLs in modules/library/rows/datasets.csv (gm-countries, gm-lex, gm-gdp, gm-pop) |
| V06 / personal best | Cedar Valley synthetic plan: semantic-layer/ux/suite/data/cv-pop-health.csv and cv-claims.csv; layer rows in semantic-layer/ux/suite/rows/*-examples.csv (datasets, fields, measures, terms, notes, edges) and data/examples/cedar-valley/layer/*.csv (fields, derived, flags, joins, questions) |
| other health | any open public-health source with a clear licence (CDC WONDER, WHO GHO, OWID), credited |

## 8. Hand back

Branch `challenge/blind-remakes/<family>-<box>` through the publish queue with `modules/remakes/entries/<family>/`
only, plus a result line on the bus: `result: blind-remakes <family> <branch>@<sha>`. Questions go in PLAN.md;
keep going (P34: never a gate).

## 9. Round 2: raise the bar (Will, 2026-12-20 06:54Z)

> "Let's have everyone take another shot at the galleries.. None of the patient flows was noticably better than the
> original one and I didnn't see much UX work or any semantic layers being used to make the UX. Take advantage of the
> video card not for millions of rows this time, but to make the UX itself robust and high quality. Give it one more
> shot and try to raise the bar a bit before I start hunting for examples..."

Still blind to each other's round 2 (round 1 takes are fair game to learn from, credited in ideas.csv). Seal a
round 2 plan first: `seal: blind-remakes-r2 <family> sha256=...` of `entries/<family>/r2/PLAN.md`.

1. **The bar is the original Patient journeys** (`semantic-layer/ux/journeys/journeys.html`). Open it, list what it
   does well (KPI tiles that open focuses, status colours, crowd rings, clock with a knee, find box, lanes switch,
   end cards), and beat it clearly. Say in PLAN.md, row by row, what you kept, what you beat and how.
2. **The UX is built from the semantic layer, visibly.** The journeys layer is
   `semantic-layer/ux/journeys/rows/objects.csv` (fields with label/about/layer/role/unit/source, colour and size
   modes, categories, bands, zones, KPIs, clocks, focuses, terms). Read the controls from those rows rather than
   hard-coding them: a field the user can pick must show its layer, source, meaning and unit where it is picked,
   and a person should be able to watch the picture assemble from rows (for example, drag a field onto the map
   and see its definition travel with it). Cedar Valley rows work the same way for V06 and personal bests.
3. **Spend the GPU on the UX, not on row counts.** Smooth 60 fps transitions, soft shadows and depth on panels,
   glow and focus dimming, animated flow ribbons, fluid drag/snap, physics, crisp large text at any zoom. Keep
   a fallback; the fallback never sets the ceiling.
4. **At least V01 and one more piece in round 2.** Two looks still (P44), gamer check, reduced motion, P51 names.
5. **Hand back** on `challenge/blind-remakes/<family>-<box>-r2` with `entries/<family>/r2/` only, plus
   `result: blind-remakes-r2 <family> <branch>@<sha>`. A short clip (MP4 or GIF) of the build-up is very welcome.

**Round 2 addendum (Will, 07:13Z):** "Looking around, it seems like a lot of the better ideas are in Game UXes, Game HUDs,
and the imaginary visualizations and interfaces that appear in Sci-fi media. There's a lot of inconsistency, but also a
lot of good inspiration. It also doesn't seem like there's much of a benefit for an actual 3-D interface, just elements
that have minor 3-d effects, transparencies, and shadows and such." Sci-fi fictional UI (FUI) sources fit this, for
example scifiinterfaces.com (Chris Noessel) and the HUDS+GUIS gallery: credit them in ideas.csv and use them as reference
only unless their licence allows more. No real 3-D interface; small depth, transparency and shadow touches only.

**Round 2 addendum 2 (Will, 07:16Z):** "It might be that a couple of wild creative examples might have useful results
too. For example we know you can do a LOT more with concepts like "Meat" and "Pasta" if you've got that extra video
power to work with. Similarly if I asked you to do one where the interface looks like origami or papercraft I bet you
all could do an excellent job. So each of you try each of those three once while you're doing the other work. :)"
So each family also makes one Meat, one Pasta and one origami/papercraft interface with the GPU (a reskin of a round 2
piece is fine), in entries/<family>/r2/.
