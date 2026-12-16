#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
# DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
"""CO2 by country and year: raw -> tables/ + holds.csv. Run: python build.py   (standard library only)

Our World in Data's CO2 and greenhouse gas data (CC BY 4.0), countries only, 1900 to the latest year, joined to
Gapminder's country list for world regions, income groups and map positions ("Based on free material from
GAPMINDER.ORG, CC-BY LICENSE"). The OWID file (15 MB) isn't committed: the first build fetches it from a pinned
commit and checks its sha256. Columns OWID takes from the Energy Institute (energy use) are left out, since that
source has its own terms."""
import csv
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
import exlib  # noqa: E402

FIRST_YEAR = 1900
MAN = {m["file"].split("-fetched-")[0]: m for m in csv.DictReader(open(os.path.join(HERE, "raw", "MANIFEST.csv"), encoding="utf-8"))}
SOURCES = ["coal_co2", "oil_co2", "gas_co2", "cement_co2", "flaring_co2", "other_industry_co2"]
KEEP = ["population", "gdp", "co2", "co2_per_capita", "consumption_co2", "share_global_co2", "cumulative_co2",
        "methane", "nitrous_oxide", "total_ghg"] + SOURCES
REGION = {"africa": "Africa", "americas": "Americas", "asia": "Asia", "europe": "Europe"}
INCOME = {"lower_income": "Low income", "lower_middle_income": "Lower middle income",
          "upper_middle_income": "Upper middle income", "high_income": "High income"}


def raw(name):
    m = MAN[name]
    p = os.path.join(HERE, "raw", m["file"])
    return exlib.fetch_raw(p, m["url"], m["sha256"]) if m.get("keep") == "fetch" else exlib.read_raw(p, m["sha256"])


def main():
    H = exlib.Holds()
    geo = {g["iso3166_1_alpha3"].upper(): g for g in raw("gapminder-countries") if g["iso3166_1_alpha3"]}
    rows, countries = [], {}
    for r in raw("owid-co2"):
        iso = r["iso_code"]
        if not iso or iso.startswith("OWID") or int(r["year"]) < FIRST_YEAR:
            continue   # regions, income groups and the world are sums; Studio adds them up from countries
        key = "%s:%s" % (iso, r["year"])
        out = {"country_year": key, "iso3": iso, "year": r["year"]}
        for c in KEEP:
            out[c] = r[c]
        if r["co2"] and float(r["co2"]) < 0:
            out["co2"] = H.hold("fact_country_year", key, "co2", r["co2"], "HOLD-RANGE", "negative fossil CO2")
        parts = [float(r[c]) for c in SOURCES if r[c]]
        if out["co2"] and parts and len(parts) >= 3:
            gap = float(out["co2"]) - sum(parts)
            if abs(gap) > max(0.5, 0.02 * float(out["co2"])):
                out["co2"] = H.hold("fact_country_year", key, "co2", out["co2"], "HOLD-SUM",
                                    "the six sources add up to %.1f Mt but the total says %s Mt" % (sum(parts), out["co2"]))
        rows.append(out)
        if iso not in countries:
            g = geo.get(iso)
            c = {"iso3": iso, "name": r["country"], "region": "", "income_group": "", "latitude": "", "longitude": "",
                 "landlocked": ""}
            if g:
                c.update({"region": REGION.get(g["world_4region"], ""), "income_group": INCOME.get(g["income_groups"], ""),
                          "latitude": g["latitude"], "longitude": g["longitude"],
                          "landlocked": {"landlocked": "1", "coastline": "0"}.get(g["landlocked"], "")})
            else:
                H.hold("dim_country", iso, "region", "", "HOLD-NO-MATCH", "not in Gapminder's country list, so no region")
            countries[iso] = c
    T = os.path.join(HERE, "tables")
    exlib.write(os.path.join(T, "fact_country_year.csv"), list(rows[0]), rows)
    exlib.write(os.path.join(T, "dim_country.csv"), ["iso3", "name", "region", "income_group", "latitude", "longitude",
                                                     "landlocked"], sorted(countries.values(), key=lambda c: c["iso3"]))
    years = sorted({int(r["year"]) for r in rows})
    exlib.write(os.path.join(T, "dim_year.csv"), ["year", "decade", "era"],
                [[y, "%ds" % (y // 10 * 10), "before 1950" if y < 1950 else ("1950-1999" if y < 2000 else "2000 on")]
                 for y in range(years[0], years[-1] + 1)])
    exlib.write(os.path.join(HERE, "holds.csv"), exlib.HOLD_COLS, H.rows)
    print("%d country-years, %d countries, %d-%d, %d holds" % (len(rows), len(countries), years[0], years[-1], len(H.rows)))


if __name__ == "__main__":
    main()
