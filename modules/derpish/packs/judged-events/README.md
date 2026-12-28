# Judged events

Load `judged-events` in scope `games/judged events`. Give `checked results`
a list called `rows` with normalized `entry` and `judge` IDs and integer
`mark` values. Each entry needs five submissions from five different
judges. Invalid panels get a hold with a reason. The other entries still
score. An absent entry needs a separate roster to detect.

For marks 0, 2, 2, 9, 10 the score is 13. Subtract exactly one minimum
and one maximum, even for tied marks. The internal `trim panel` helper
assumes a verified panel.

Run `python3 -m unittest test_judged_five` in `modules/derpish`.

## Registration desk

Give `desk audit` a `roster` of entry rows and `rows` of marks. Use nonblank
text IDs exactly as written. The report keeps `scores` and lists `absent`
and `duplicates` once each in first registration order (ordered audit by
Codex on Beast). For C, A, A, C with no marks, both lists read C, A.
The `unexpected` list uses score keys, so five marks count once and a
held panel still counts as present.

Check `review roster` and `review marks` before acting. A row without an
entry field keeps its `name` field and gets a held entry with reason
`missing entry` when a usable name is present, or `missing entry <name>`
without a usable name. Blank, non-text
and held IDs stay unchanged for review. Marks missing judge or mark
also go to review. Only named, complete submissions reach scoring.

Run `python3 -m unittest test_desk_audit` here. SQLite accepts one
table per compiled query. The tests run both SQL paths for panel scores
and use independent SQLite queries to check the two-input desk report.
