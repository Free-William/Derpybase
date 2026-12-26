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
