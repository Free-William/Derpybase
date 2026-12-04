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
  links:  {via: 'member', min: 1},              // self-join on a key: count of shared values; null = no links
  place:  {x: 'links', y: 'paid'},              // a measure (paid, patients, claims, avg, links), a key, 'forces', or null
  draw:   {mark: 'ring'},                       // ring | dot | spark | bars | card, or name a new one in needs
  size:   'paid',                               // optional measure for node size
  with:   [{chart: 'bars', by: 'specialty', of: 'paid', join: 'open'}],
                                                // companion charts; join: brush | open | facet | morph | path | filter
  window: {by: 'month', from: 0, to: 17},       // optional
}
```

Keep to these words where they fit. When a hybrid needs something new (a new mark, a new join, a placement rule), use it in the recipe and list it in `needs`: that list is the to-do for Studio's UX.

## The kit (`K`)

- `K.R`: rows `{p, pr, sp, m, py, mo, day, paid, dx, k, kg, ch, held}` (provider, practice, specialty, member, payer, month index, day, paid dollars, dx, bill kind, bill-kind group, dx chapter, held 0/1). `K.D.dict` holds the names; `K.KEYS` maps recipe key names to columns and labels.
- `K.relate(rows, {node, via, minW, from, to, filter})` returns `{nodes, links}`. A node has `id, key, name, cl, held, paid, mem (Set), rows, py[3], kind[6], mon[18], deg, nb (Map), mainPy`. Held chains count toward claims, patients and links, never toward paid.
- Layout: `K.force`, `K.dodge`, `K.numScale`, `K.band`, `K.tween`. Marks: `K.donut`, `K.payRing`, `K.spark`. Page: `K.stage(el, draw)` makes a resizing svg; `K.tip(e, html)` and `K.hideTip()`.
- Formats and colours: `K.usd`, `K.int`, `K.mLab`, `K.esc`, `K.short`, `K.payCol`, `K.payName`, `K.KCOL`, `K.KNAMES`, `K.CAT`. Page colours are CSS variables: `--ink --ink2 --muted --line --panel --bg --accent --accent-soft --held`.

## Rules

- Draw from `K.R` only; compute every number you show. Escape every name with `K.esc` before it goes into markup.
- Held chains are never drawn or counted as paid.
- No libraries. No network calls. Must work at 400 px wide and in dark mode (use the CSS variables).
- The finding must be true for these rows.
