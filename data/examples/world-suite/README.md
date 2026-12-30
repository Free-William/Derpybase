# World suite

Five linked tables about every country with over 100,000 people, built for DERPYBase Studio's demos:

| Table | Grain | What it holds |
|---|---|---|
| `wd-country` | one row per country | regions, income group, sea access, area, neighbours, latest headline values |
| `wd-year` | country × year, 1960 to 2025 | seventeen headline series (the star's fact table) |
| `wd-facts` | country × indicator | latest value of 116 indicators, change since first reported, percentile (the tall side) |
| `wd-indicators` | one row per indicator | what each indicator means, its topic and coverage |
| `wd-borders` | one row per border side | who borders whom, with the life expectancy gap and income ratio across it (the network) |

Key flags (`rows/suite/keysets.csv`) turn the tall facts and the borders into country sets that filter the whole star.

**Credit.** Numbers are based on free material from [GAPMINDER.ORG](https://www.gapminder.org/), CC-BY LICENSE, read from the
[Fast Track](https://github.com/open-numbers/ddf--gapminder--fasttrack) dataset of Open Numbers. Borders, sea access and
subregions come from [mledoze/countries](https://github.com/mledoze/countries) (Mohammed Le Doze, ODbL 1.0).

**Rebuild.** `python3 build.py --cache /tmp/wd-cache` fetches every file in `rows/files.csv` plus one file per indicator in
`rows/indicators.csv`, checks each against its pinned sha256 (`--pin` refreshes them), runs the DuckDB steps in `rows/steps.csv`
and writes the tables and the suite's rows into `semantic-layer/ux/suite`. `--parquet DIR` also writes Parquet. Every number,
cut-off and label is a row (`rows/settings.csv`, `rows/labels.csv`); `v_year`'s columns are the indicators with `star=1`.
