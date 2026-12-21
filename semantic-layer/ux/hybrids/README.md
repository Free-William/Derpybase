# Network and chart hybrids

Diagrams that put a network and an ordinary chart in the same interactive space, or connect them directly. Every entry draws from the same rows: Studio's demo claims at the final cutoff (`rows.json`, made by `make_rows.py` from `studio.html`'s model; 785 settled and held chains, voids dropped, dollars). Invented data.

The goal past the gallery: any hybrid here can be built in Studio's UX (snap pieces, the Flows tab, the placement board), and an AI prompt can drive that same UX to build it. So every entry carries a **recipe** in one shared format and the **prompt** a person would type to get it.

## Add an entry

Create one file, `entries/<community-or-agent>-<short-name>.js`, that pushes one object onto `HYBRIDS`. Don't edit other files. Then run `python3 build.py /tmp/gallery.html` and open it.

```js
HYBRIDS.push({
  id: 'ember-care-web',                 // same as the file name
  title: 'Care web',                    // 2 to 5 words
  by: {agent: 'Ember (Claude Sonnet)', community: 'Ember', model: 'claude-sonnet-5-5'},
  finding: 'One sentence the picture shows about these rows, checked against them.',
  prompt: 'The one sentence a person or an AI would type to get this view.',
  recipe: { ... },                      // see below
  needs: ['anything the recipe uses that the format below lacks'],
  height: 420,                          // px for the card's drawing area
  render(el, K) { ... },                // draw into el (a sized div); K is the kit
});
```

## The recipe format

```js
recipe: {
  nodes:  {by: 'provider'},                     // provider | practice | specialty | dx | chapter | payer | member | month | kind
  links:  {via: 'member', min: 1},              // self-join on a key: count of distinct shared values (relate's minW); null = no links
                                                // or {from: 'payer', to: 'provider', of: 'paid'} for a two-sided (bipartite) link
  place:  {x: 'links', y: 'paid'},              // each axis: a measure (paid, patients, claims, avg, links), a key, or 'forces'
                                                // or {layout: 'radial' | 'lanes' | 'bipartite'} for a named layout
  draw:   {mark: 'ring'},                       // ring | dot | spark | bars | card | unit (a dot per member) | lane
  size:   'paid',                               // optional measure for node size
  with:   [{chart: 'bars', by: 'specialty', of: 'paid', join: 'open'}],
                                                // companion charts; join: brush (box-select) | select (click) | open | facet
                                                // | morph | path (follow one member) | filter | remove (knock a node out)
  window: {by: 'month', from: 0, to: 17},       // optional; a window relative to an event goes in needs
}
```

Always write `place` as an object, never a bare string.

Keep to these words where they fit. When a hybrid needs something new (a new mark, a new join, a placement rule), use it in the recipe and list it in `needs`: that list is the to-do for Studio's UX.

## The kit (`K`)

- `K.R`: rows `{p, pr, sp, m, py, mo, day, paid, dx, k, kg, ch, held}` (provider, practice, specialty, member, payer, month index, day, paid dollars, dx, bill kind, bill-kind group, dx chapter, held 0/1). `K.D.dict` holds the names; `K.KEYS` maps recipe key names to columns and labels.
- `K.relate(rows, {node, via, minW, from, to, filter})` returns `{nodes, links}`. A node has `id, key, name, cl (paid claims), held, paid, mem (Set), rows (all, held included), py[3], kind[6], mon[18], deg, nb (Map), mainPy` (-1 when it has only held chains). Held chains count toward claims, patients and links, never toward paid.
- Layout: `K.force`, `K.dodge`, `K.numScale`, `K.band`, `K.tween`. Marks: `K.donut`, `K.payRing`, `K.spark`. Page: `K.stage(el, draw)` makes a resizing svg; `K.tip(e, html)` and `K.hideTip()`.
- Formats and colours: `K.usd`, `K.int`, `K.mLab`, `K.esc`, `K.short`, `K.payCol`, `K.payName`, `K.KCOL`, `K.KNAMES`, `K.CAT`. Page colours are CSS variables: `--ink --ink2 --muted --line --panel --bg --accent --accent-soft --held`.

## Rules

- Draw from `K.R` only; compute every number you show. Escape every name with `K.esc` before it goes into markup.
- Held chains are never drawn or counted as paid.
- No libraries. No network calls. Must work at 400 px wide and in dark mode (use the CSS variables).
- The finding must be true for these rows, and no stronger than the data: say "about" where a count depends on tie order, and don't call a weak correlation a trend.
- Every colour and mark needs a key on the card or a direct label. Labels never overlap or clip at 400 px.

## v2: pieces and prompts

Will asked for every hybrid to be buildable from pieces and from a prompt. An entry is v2 when it adds these fields to v1:

- `slots`: `[{path, label, options}]`. Each slot is one piece. `path` is a dotted path into `recipe`, such as `links.via`. `options` lists the values the piece can take, and it must include the default.
- `fits(recipe, K)`: returns `null` when the recipe can be drawn. Otherwise it returns `{why, fix, label?}`. `why` is one plain sentence. `fix` makes the recipe fit again, and is either one piece change, `{path, value}`, or several at once, `{set: [{path, value}, ...]}`, for when no single change works (a node key that must change together with the key it links by). `label` is an optional button text for the fix, such as "Link by shared patients instead". Applying the fix to the refused recipe must give one that fits. A recipe must also be refused when its network would be empty (no links, so a drawing about links would show none). Refusals leave the board unchanged, as Studio's snap pieces do.
- In a companion chart, `by: 'nodes'` means one bar per node, whatever the nodes are (used by `wick-code-twins`).
- `words`: extra words the prompt planner should match for this form, such as `scatter` or `against`.
- `render(el, K, recipe)`: reads every slot from `recipe`, falling back to `this.recipe`. Each option must draw something different from the default.

Kit helpers for v2:
- `K.get(o, path)` and `K.set(o, path, v)`. `K.set` returns a copy and does not change `o`.
- `K.MEAS`: the measures (paid, patients, claims, avg, links, held), each with `label`, `f(node)`, `fmt` and `log`.
- `K.label(v)`: the human name for a key or measure.
- `K.mount(el, markup)`: mounts markup through DOMParser. Never assign `innerHTML`, because Power BI's certification lint rejects it.
- `K.NP` and `K.payers()`: the payer count and indexes. Never hard-code 3 payers.
- `K.fromRows(objs)`: builds `K` from objects keyed by role, for hosts such as Tableau and Power BI.

Checks:
- `node check_slots.js gallery.html [id]` changes one piece at a time and fails on four things:
  - a render throws,
  - a render draws nothing,
  - a change draws exactly what the default drew,
  - a refusal has no reason, or its fix (single or `set`) is refused too.
  - It also walks two steps (every single change from each accepted one-step recipe, a seeded sample of up to 400 per entry), applies every refusal's fix and requires the result to fit, rejects an accepted recipe that has no links where the form is about links (an entry may define `empty(r, K)`), and fails if a drawing says "0 links" or "0 chords". It renders a sample of the two-step recipes and prints the counts. It runs in about 40 seconds.
- `node test_fromrows.js` checks that `K.fromRows` reproduces `K.init` on rows.json.

### Pieces and prompts in the gallery

The gallery opens with a **Build one yourself** workbench, and each card has an **Open in pieces** button that loads its form there.

- `studio.js` (`HStudio.mount(root, {K, hybrids, start, plan})`) draws the workbench: a form picker, the form's sentence of pieces, the live drawing, the narration and the recipe.
  - Each piece is a slot. Click it, or press Enter, to see its options. An option that won't fit is marked and says why.
  - A refusal leaves the board unchanged. It shows `fits()`'s reason and a button that applies the fix.
  - The per-form sentences are in `SENTENCES`, keyed by entry id. A piece that no sentence names is added at the end under its label.
  - It needs `kit.js`, `plan.js` and the entries loaded first, and it is styled by `tab.css`, which is scoped under `.hstudio` and uses Studio's CSS variables. It doesn't depend on the gallery, so a Studio tab can mount it.
- `plan.js` (`HPlan.plan(ask, hybrids, K, ctx)`) turns a typed ask into `{form, recipe, steps, why}`. It runs in the page, with no network and no language model.
  - It scores each form on the words in its prompt, `words`, title and finding, with synonyms (doctors are providers, codes are diagnoses, spend is paid).
  - It then fills pieces from cues such as "linked by diagnosis", "at least 3", "claims against paid", "drawn as dots", "within 30 days" and "from Jul 2024".
  - Every change passes `fits()`. If it doesn't, the plan applies the fix and says so.
  - Pass `ctx` (the open form and recipe) and "same but ..." keeps the form and changes only the pieces named.
  - The workbench replays the steps about 250 ms apart, with a sentence for each; pieces that keep their defaults fill in together. Esc, a click on the board or Skip to end jumps to the finished recipe. "Show me how" replays the current recipe from empty pieces.
  - To use a real model later, replace `HPlan.plan` with an async function that returns the same shape.
- `studio_rows.js` (`HStudioRows.fromModel(model, cutoff)`) builds rows.json's shape from Studio's in-page model, so the workbench can run on live data. It ports `make_rows.py`.

Checks:
- `node test_plan.js`: each entry's own prompt plans back to that entry with its default recipe. It also checks 26 paraphrases, the reviewers' repros, that all 211 piece options are reachable by typing (`HPlan.askFor`), refusals and both fix forms, and that "Show me how" rebuilds the recipe.
- `node test_studio_rows.js`: on studio.html's model at CUT-FINAL, `fromModel` gives exactly rows.json.
- `NODE_PATH=$(npm root -g) node test_studio.js gallery.html [shots]`: drives the workbench at 1360 and 400 px with the keyboard. It changes a piece, takes a refusal and its fix, runs a prompt replay, opens every card in pieces, and checks there is no sideways scroll.

### Scene forms that draw from pipeline.json

`scene-tower` and `scene-hourglass` redraw the tall-table tower and the architecture hourglass from pieces. They carry `data: 'pipeline'` and read `K.PIPE`, not `K.R`. `build.py` inlines `../pipeline.json` trimmed to the fields they read, as `window.PIPE` (the same shapes as pipeline.json, so the whole file works too), plus the output half of the hourglass as `architecture_bridge.build()` makes it (`PIPE.arch`). Its boot code sets `K.PIPE`.

- `entries/_scene-kit.js` is shared by both. It pushes no form. `K.scene.facts(K.PIPE)` is the one place counts come from (22,388 intake rows, 21,897 tall rows, and so on), the way the two bridges read them.
- Pieces: tower = stack up to (intake rows, tags, tall rows, report columns), coloured by (nothing, source, kind of file, date learned, gate result), grouping (every row, a block per 100, a block per 1000), drawn as (tower, baggage tags, index cards). Hourglass = layers (whole, input half, neck, output half), width shows (rows, fields, sources), the gate shows (only what passes, held rows, held and refused), runs (left to right, top to bottom).
- "Build it" replays the stacking from empty. Nothing animates under `prefers-reduced-motion`.
- Optional entry fields `hint` and `glyph` give the workbench an example ask and a picker icon.

### Scene forms from the README's own visuals (second round)

Four more scene forms redraw visuals from the README and the docs, each from its source data, so each can be built from pieces or typed. Each carries `data: '<name>'` and its own words in a `pl` field (`ph`, `ask`, `say`, `cue`, keyed by slot path, so slot paths must be unique across forms); `plan.js` reads them from the loaded entries, so a new scene form needs no edit to the planner. `build.py` inlines the data as `window.HD`, `window.TWO` and `window.EXPL` (set on `K` as `K.HD`, `K.TWO`, `K.EXPL`); `_scene-kit.js` computes every count from them (`S.starFacts`, `S.layerFacts`, `S.twoFacts`).

- `scene-star` ("Tall to star", `record/hybrid.html`, rows from `record/hybrid-data.js`). Pieces: fold up to (tall rows, member table, star, semantic layer names), centre of the star (member months, claims, both), split out (nothing, payer, plan, age band, heart failure), joined as (star, one big table). One big table of both facts is refused with the computed fan-out (576 rows from 90 months and 32 claims).
- `scene-hybrid` ("Hybrid layer", the same clips' second scene). Pieces: run up to (members, atoms, key set, semi-join, maturity guard, measure), combine 65+ and heart failure with (AND, OR, AND NOT), maturity guard (on, off), PMPM by (payer, everyone). Every number is recomputed from the member sets and the two fact arrays, so OR or no guard gives a real, different answer.
- `scene-same-total` ("Same total, different people", `docs/images/same-total.svg`, rows from `starters/two-meanings.md`). Pieces: show up to (tiles, crosstab, drill, decision card), measures (both, Sales, Support), customers (down, across), drill into (none or any of the ten cells, default Cobalt under Support). The two definitions run as code read from rows R1 and R2.
- `scene-reshape` ("Tall and wide", `explain_app.html`, rows from `explain.html`). Pieces: direction (pivot, unpivot, sideways), one row per (member, claim, claim version), columns (six sets), as of (three dates or everything ever recorded), rows (moving or not). Refusals are the board's own rule, from teeth measured over every claim version.

- `scene-worlds` ("Many worlds, one row shape", `docs/images/src/modules_visual.html`, the README's `modules-many-worlds.gif`). The six worlds are read from that file's own list, the starters' index from `starters/README.md`, the messy-spreadsheet sample from its starter and the claim row from the stage-A inputs (`build.py`'s `worlds_data`, inlined as `window.WORLDS`, set on `K` as `K.WORLDS`; `S.worldFacts`). Pieces: worlds (all, or any one), show up to (raw lines, rows, refusals, what each makes), the shared shape shows as (one table, a table for each world, the four columns only), rows kept (all, approved, proposed, held). A single world with no rows of the kept status is refused with its own statuses. The default draws 12 rows from 6 worlds (6 approved, 3 proposed, 3 held).
Check: `node check_scenes.js` (104 checks) recomputes the expected counts from the repo's own files (the markdown, the clips' data, explain.html, the figure script, the docs' stated numbers) with code that shares nothing with `build.py` or the forms, and compares them with what the forms compute.

## Parts that tuck away (`tuck.csv`, `tuck_looks.csv`, `tuck.js`)

The workbench's extra parts wait in chips and pop out over the page when wanted: the form picker, the tips, the piece key,
the build notes and the tab's intro, plus the forest scene's found cards and key. Each part is a row in `tuck.csv`
(selector, dock, icon, what it is, whether it rests tucked, what else pops it, how long it stays, and why it was
tucked). Esc or a click outside tucks a part back, 📌 keeps one out, and ⤓ tucks it away again. A part you open three
times stays out and says why; a part you tuck yourself is never moved back by learning. A build pops the build notes
out beside the picture and they step back after it ends.

Two looks, as rows in `tuck_looks.csv`, are far apart on purpose, so every demo can be recorded in both: **Right rail**
(tabs on the right edge, glassy drawers that slide over with a slight 3D swing) and **Chips in place** (pills where
each part belongs, solid cards that drop down). The ⇄ button on the board switches looks, and the choice is kept.
In Studio, Ctrl K finds every form, tucked part, look and forest fact (each slice and decision) by name.
