# Gearwell lite

A small cut of the [Gearwell robot health plan](../README.md) for DERPYBase Studio's demos: 400 robot members, 2022 to 2026,
in seven tables that show every part of a complete semantic layer at once.

| Table | Grain | Part of the layer |
|---|---|---|
| `gw-member` | one row per member | the dimension everything hangs off |
| `gw-month` | member × month | the star's fact table: paid by setting, which sums to the total paid |
| `gw-year` | member × year | risk scores and frailty at their own grain, never added to months |
| `gw-stays` | one row per hospital stay | events, with 30-day returns |
| `gw-facts` | member × fact | conditions, risk factors (HCCs), shots and screenings: the tall side |
| `gw-family` | member × relative | relatives who are members too: a network |
| `gw-care` | member × care team | doctors and hospitals shared between members: a second network |

Key flags (`rows/suite/keysets.csv`) such as "a relative in the plan was in hospital" filter every table through the member key.

**All values are synthetic**: robot members of an invented plan, with the algorithm-busting cases the full
build plants. See [how we make synthetic data](../../../docs/33-how-we-make-synthetic-data.md).

**Rebuild.** Build a sample first (from `data/examples/gearwell`):
`python3 fetch_metadata.py --out /tmp/gwlite/meta && python3 build.py --meta /tmp/gwlite/meta --out /tmp/gwlite/gw`, then
`python3 lite/build.py --gw /tmp/gwlite/gw`. The DuckDB steps are rows in `rows/steps.csv`; inputs in `rows/inputs.csv`.
