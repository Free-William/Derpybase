# CO2 by country and year (Our World in Data)

Our World in Data's CO2 and greenhouse gas data, countries only, every year from 1900 to 2025, with Gapminder's world
regions, income groups and map positions joined on the ISO code. CO2 is the most viewed chart on Our World in Data.

| | |
|---|---|
| Rows | 28,098 country-years, 223 countries, 1900-2025 |
| Shape | one fact (country x year) with a country dimension from a second source and a year dimension |
| Holds | 1: Bonaire, Sint Eustatius and Saba isn't in Gapminder's list, so it has no region. A second check, that coal + oil + gas + cement + flaring + other industry add up to the total within 2%, found nothing to hold. |
| Licence | CC BY 4.0. Credit: Our World in Data (Ritchie, Rosado, Roser et al.), from the Global Carbon Project and others; regions "Based on free material from GAPMINDER.ORG, CC-BY LICENSE" |

The OWID file is 15 MB, so it isn't committed. `python build.py` fetches it once from a pinned commit
(`raw/MANIFEST.csv`, `keep=fetch`) and refuses it if the sha256 differs. The Gapminder country list is small and committed.
The energy columns OWID takes from the Energy Institute are left out, because that source has its own terms.

Regions and income groups are summed from countries, so a region's total leaves out international aviation and
shipping (OWID lists those apart). The world total in OWID is a little higher than the sum of countries for that reason.

## Good for

Choropleth or dot maps over time, per person against total (correlation, with population as size), stacked area by
fuel and region, rankings that change across decades, and small multiples by region.
