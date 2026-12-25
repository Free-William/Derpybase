Run `python3 probe.py` from this folder. All four findings were observed.

1. **Absent typed keys return another group.** In derpish.py, `_pile_map` returns a plain dict when the input has no collisions. Group just `[1]` by identity and call `look_up` with `1.0` or `True`. Both return `[1]` instead of a missing hold. Likewise, `divide_each` on piles `{1: 8}` and `{1.0: 2}` returns `{1: 4.0}` despite no matching denominator.
2. **Mixed receipt keys break output.** Run receipt report with IDs 1 and 1.0, both revision 1, units 2 and 3. The two entries survive internally, but `show_any` prints `<derpish._TypedGroups object at …>` and `json.dumps(dl._jsonable(report))` raises `TypeError: Object of type _TypedGroups is not JSON serializable`. Both paths only recognize dict.
3. **Composite keys still merge.** Repeat the receipt example with IDs `(1,)` and `(1.0,)`. The report contains one `conflict` entry. `_groups` tags only the outer tuple type. Inferred impact depends on whether typed identity should apply recursively.
4. **Invalid date diagnostics discard evidence.** For an out row with day `"2024-02-29\x00x"` and due `"2024-03-01"`, SQLite reports `'2024-02-29' is not a day written iso`. Python includes the invalid suffix. The SQL reason in rows/targets.csv uses SQLite quote(), which truncates at NUL. Both engines hold.

Checklist SHA-256 `841775b8ca11c7a069c44b5d364f538fe545823fae7e44bce44071c882c2080b`. Unverified outside the focused probes and targeted tests. No mutation testing.
Observed test_b35_sql_holds.py via unittest discovery ran 7 tests, all passed, no skips. ResourceWarning for unclosed unsure.csv.
