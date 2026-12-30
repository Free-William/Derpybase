# Pagekit: one way to fill a page

Every page DERPYBase ships opens from disk: a template with its rows, scripts and styles folded in. Each builder used to do the folding its own way, and only some checked that each marker was there. A missing or doubled marker ships a page with no data, or data in the wrong place, and nothing says so.

[`pagekit.py`](pagekit.py) is the one way now:

| Piece | What it does |
|---|---|
| `js(obj, **kw)` | JSON that is safe inside `<script>` |
| `script(text)` | Escapes closing script tags. Refuses `<!--` followed by `<script` in any case across joined sources. Use `js` for data. |
| `fill(page, {marker: text}, name)` | Fills each marker in order. A marker that isn't there exactly once stops the build, naming it |
| `write_data(template, out, data, **options)` | Validates the data slot and writes a self-contained page with UTF-8 and LF line endings. |
| `build(template, slots.csv, fns)` | Fills the markers defined by each row in the page recipe. |

The pipeline and explanation boards share [four slots](../board_slots.csv) for Studio styles, layout and interaction. Their data still comes from each board's own builder.

Studio's page is the first recipe kept as rows: [`../studio_slots.csv`](../studio_slots.csv) lists all 26 slots of `studio.html` and why each is there. Only the slots that compute something are functions in [`../embed.py`](../embed.py).

Built on it: Studio, Groovy and its studio, the blocks demo, decision forks, the dataset library and its world page, and "Your layer in". Each moved builder rebuilt its page byte for byte the same.

It lives with the default viewer because the core's own pages use it, and modules may use the core. The copy check ([`tools/dup-scan`](../../../tools/dup-scan/README.md)) flags a builder that fills a page its own way.

```
python semantic-layer/ux/pagekit/test_pagekit.py
python tools/mutate/run.py semantic-layer/ux/pagekit
```

Standard library only.
