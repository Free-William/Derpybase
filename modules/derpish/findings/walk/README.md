# Fork walk-to-rows: our own functions, said in Derpish and run side by side

The architecture walk (`tools/data-in-code/walk`) says how much of our code is rows today. This checks that claim the
only honest way: take functions it calls rows (random, seed 20261220, 6 to 25 lines, product code), say them again as
Derpish rows in `pack/`, run both on the same inputs, and report where they part.

```
python modules/derpish/findings/walk/fork.py     # writes results.csv; exits 1 on an unexpected result
```

| Program | From | Cases | Result |
|---|---|---|---|
| may see | `semantic-layer/campaign/campaign.py` visible | 8 | agree |
| headroom | `modules/handover/handover.py` headroom | 81 | 72 part: `is empty` reads text only, 0 counts as empty |
| headroom + `is missing` | the same, with the proposed word | 81 | agree |
| ink for | `semantic-layer/ux/feel/skin.py` fg_var | 400 | agree |
| find measure | `modules/bi-blend/blend.py` _measure | 200 | agree |
| find measure, no `measures` key | the same | 1 | part: no field-with-default word |
| helper row | `installer/connect.py` helper_row | 5 | agree |
| find table / column + `says` | `kernel/bi_roundtrip.py` table, column | 401 | agree |
| find suite + `says` | `modules/cloud-trials/trials.py` suite_row | 6 | agree |
| look | `kernel/bi_flex.py` look | | not said: a fold, no word for it |

`is missing` and `says` are added at run time in `fork.py` only. Core words are the Derpish thread's to add; the
pack carries no `words.csv`, as packs never do. The dead-ends are rows in `modules/deadends` and the options in
`modules/forks` (`fork:walk-to-rows`).

Proposed words, from what parted: **says** (a text with named blanks filled from a row; the walk's top missing word,
8,736 lines), **is missing** (nothing or held, for any value, not only text), **fold** or **follow** (each step feeds
the next), and a **field with a default**.
