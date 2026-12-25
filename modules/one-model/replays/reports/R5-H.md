# R5-A findings

Reproduced from `modules/derpish` with `import derpish as d` and `import json`.

1. **Typed lookup depends on which other keys exist.** In `derpish.py:_pile_map`, a single key falls back to a plain dict. `d.OPS["look_up"](None, d._groups([1], lambda x:x), 1.0)` returns `[1]` instead of a missing hold. This also miscomputes ratios. `list(d.divide_each(d._pile_map([(1,10),(1.0,20)]), {1:2}).items())` gives `[(1,5.0),(1.0,10.0)]` despite no float denominator.
2. **Composite keys still merge.** `list(d._groups([(1,), (1.0,)], lambda x:x).items())` gives one pile containing both tuples. `_groups` checks only the outer tuple type. `count_different` likewise returns 1.
3. **Reports with both numeric types lose their display and JSON output.** Set `g=d._groups([1,1.0],lambda x:x)`. `d.show_any(g)` prints an object address and `json.dumps(d._jsonable(g))` raises TypeError. Both functions handle only dict, bypassing the new mapping.
4. **A missing scan kind aborts the report.** Run `d.run(d.Language(packs=["library-circulation"]), "circulation report", "business/library circulation", {"rows":[dict(loan="A",day="2024-02-01",due="2024-02-22")]})`. The unguarded `scan kind` raises KeyError instead of holding loan A. Adding a valid loan still aborts the entire report.
5. **Library documentation contradicts the new date behavior.** Repeat finding 4 with `kind="out"` and `day="2024-02-30"`. Python returns a per-loan cannot-judge hold, while `packs/library-circulation/README.md` says this feature is still pending.
