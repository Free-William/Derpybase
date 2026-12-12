# The core line, checked

What needs only the rows and the spec is **core**. What reaches an outside tool, account or heavy runtime is an **adapter** module. **Packs** are rows, rules and pages on the core. **Workshop** tools are the team's own and never installed. The clauses are in [the candidate spec text](../../spec/candidate-core-and-modules.md); this folder checks them.

![The map builds up: the core in the middle, packs on the left, adapters on the right, Studio as the workbench over all of it, then the red arrows that point the wrong way today, and the known crossings, each with its fix.](../../docs/images/core-line.gif)

| File | What it is |
|---|---|
| [`parts.csv`](parts.csv) | Every path placed on a side (longest prefix wins), with what it needs |
| [`../../modules/*/module.csv`](../../modules/) | Each module's manifest, as `key,value` rows |
| [`check.py`](check.py) | Reads Python imports, the scripts a page loads and module paths named in code, then applies rules R0 to R6 |
| [`baseline.csv`](baseline.csv) | The known crossings, each with its reason and fix. A new crossing fails; a fixed one is reported so its row can go |
| [`build_map.py`](build_map.py) → [`map.html`](map.html) | The picture, drawn from the same rows |
| [`test_check.py`](test_check.py) | 30 tests: every rule with a known-bad input it must catch (each rule disabled in turn makes at least one fail), the real tree on its baseline, and the map |

```
python tools/core-line/check.py          # report; exit 1 on anything new
python tools/core-line/test_check.py
python tools/core-line/build_map.py      # redraw map.html
```

Standard library only. Known limits: it doesn't follow JavaScript `import`/`require`, relative Python imports, packages or `__import__` by a variable; it skips folders named `out`, `dist`, `vendor` and `node_modules`; and the baseline is kept per pair of parts.
