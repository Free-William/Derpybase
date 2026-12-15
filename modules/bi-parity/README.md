# BI parity: every Tableau and Power BI capability as a row, with its receipt

People who look at DERPYBase usually ask one question first: how does it compare with Tableau and Power BI? This
module answers it in rows. Each capability a Tableau or Power BI user reaches for is one row in
[`rows/features.csv`](rows/features.csv): what Tableau does, what Power BI does (each linked to the vendor's own
page), what DERPYBase does, a status, and a **proof**: a file in this repository, optionally with text that must
still be in it (`path::text`). The checker opens every proof on every run, so a claim can't outlive the code it
points at.

**[The scorecard](SCORECARD.md)** is generated from the rows, with the picture below.

![Scorecard by area](scorecard.svg)

## The rows

| File | What it holds |
|---|---|
| [`rows/features.csv`](rows/features.csv) | One row per capability: id, area, feature, tableau, powerbi, status, ours, proof, src_tableau, src_powerbi |
| [`rows/statuses.csv`](rows/statuses.csv) | The status words, what each means, whether it counts as parity, whether it needs a proof, its colour |
| [`rows/areas.csv`](rows/areas.csv) | The fourteen areas and their order |

Two deeper comparisons sit beside this one and are counted from their own rows: security in depth
([`modules/rights/rows/parity.csv`](../rights/rows/parity.csv), 30 rows against the vendors' security docs) and the
usability floor ([`testing/usability/parity_floor.csv`](../../testing/usability/parity_floor.csv): no feature deeper
in menus than theirs, checked by browser probes).

## Run it

```sh
python modules/bi-parity/parity.py            # check every row, then write SCORECARD.md and scorecard.svg
python modules/bi-parity/parity.py --check    # check, and fail if the written files are stale (CI runs this)
python -m unittest modules/bi-parity/test_parity.py
python modules/bi-parity/mutate.py            # deliberate breaks of the checker, each must fail a test
```

## Honest limits

- The competitor columns come from the vendors' documentation, linked per row. Neither tool was timed or scored by
  us, and "meets" means the capability exists and works on our invented data, not that every option of every dialog
  is matched. A row's note says what is missing.
- The links were written from the vendors' documentation sites and are not yet re-read by another model family;
  that is the first task in this module's challenge round.
- Adding a row is how a gap gets named. If you know a capability we left out, add it as `open`.
