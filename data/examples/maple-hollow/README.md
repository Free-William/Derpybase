# Maple Hollow Community Food Bank (invented)

An invented food bank in an invented town, made from rows so its charts show off well and its holds give the gate
real work. Nothing here is real: no sites, gifts or families. Every shape is a row in [`spec/`](spec/), and
[`../synth.py`](../synth.py) only interprets them, with the seed in `spec/settings.csv` (1216). Change a row and run
`python build.py` to get a different food bank.

| | |
|---|---|
| Years | 2023 to 2025, by day |
| Sites | 6 on a 100 x 100 town map (warehouse, church, school, community center, mobile stop, senior center) |
| Facts | household visits per site per day (5,634), volunteer hours per site per week (942), gifts (about 9,850), pounds of food along source > food > program (6,480) |
| Holds | 17, planted on purpose and said so: negative or impossible household counts, blank gift amounts, an unknown donor code, negative hours |

## What each spec row does

- `series.csv`: visits = base x site weight x 7% a year growth x weekday shape x month shape x events x noise.
- `shapes.csv`: busy Mondays, closed Sundays, summer and holiday peaks for visits; year-end giving for gifts.
- `events.csv`: Thanksgiving rushes, an ice storm, a plant closure that brings first-time families for seven weeks,
  a roof repair at one site, Giving Tuesday bursts. Each event's label is on the rows it touched.
- `draws.csv`: gifts per month with skewed amounts (median about $40); foundations give in grants (`amount_scale`).
- `flows.csv` and `tilts.csv`: monthly pounds split from source to food to program; farms give produce, weekend
  backpacks carry shelf-stable food.
- `plants.csv`: the bad values put in on purpose.

## Good for

Calendar heatmaps (closed Sundays, busy Mondays), seasonal lines with growth, an annotated spike (the plant
closure), a long-tail ranking of gifts, part-to-whole by donor type, a three-stage Sankey of food, a map of sites,
and the correlation of volunteer hours with visits.
