#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
# DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
"""Tree of life to family level: Open Tree Taxonomy families with their lineage and species counts, plus the
Catalogue of Life's estimate of how many living species each family has. Run: python build.py

A rank a lineage skips (bacteria have no kingdom, many families no order) takes its nearest ranked ancestor's name
in brackets, so every family sits on a full five-level path and trees never hang off a blank."""
import csv
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
import exlib  # noqa: E402

RAW = os.path.join(HERE, "raw")
MAN = {r["file"].split("-fetched-")[0]: r for r in csv.DictReader(open(os.path.join(RAW, "MANIFEST.csv"), encoding="utf-8"))}
LEVELS = ["domain", "kingdom", "phylum", "class", "order"]


def raw(name):
    return exlib.read_raw(os.path.join(RAW, MAN[name]["file"]), MAN[name]["sha256"])


def main():
    H = exlib.Holds()
    est = {}
    for r in raw("col-estimates-named"):
        if r["rank"] == "family":
            est.setdefault(r["scientificName"], []).append(r)
    fams, seen = [], {}
    for r in raw("ott-families-lineage"):
        row = {"uid": r["uid"], "family": r["name"]}
        last = ""
        for lv in LEVELS:
            row[lv] = r[lv] or "(%s)" % last.strip("()")
            row[lv + "_ranked"] = int(bool(r[lv]))
            last = row[lv]
        n, ext = int(r["species_count"]), int(r["extinct_species"])
        row.update({"species": n, "extinct_species": ext, "living_species": n - ext, "estimated_living": "", "vernacular": ""})
        if ext > n:
            row["living_species"] = n
            row["extinct_species"] = H.hold("dim_family", r["uid"], "extinct_species", str(ext), "HOLD-RANGE", "more extinct species than species")
        e = est.get(r["name"], [])
        if len(e) == 1:
            row["estimated_living"] = e[0]["estimate"]
            row["vernacular"] = e[0]["vernacularName"]
        seen.setdefault(r["name"], []).append(r["uid"])
        fams.append(row)
    # the same family name twice in OTT (homonyms across kingdoms): the COL estimate can't say which one it means
    for name, uids in seen.items():
        if len(uids) > 1 and name in est:
            for f in fams:
                if f["family"] == name and f["estimated_living"]:
                    f["estimated_living"] = H.hold("dim_family", f["uid"], "estimated_living", f["estimated_living"], "HOLD-AMBIGUOUS",
                                                   "two OTT families share the name %s, so the Catalogue of Life estimate can't be placed" % name)
    for f in fams:
        f["known_share"] = "%.2f" % min(1.0, f["living_species"] / float(f["estimated_living"])) if f["estimated_living"] else ""
    cols = ["uid", "family", "domain", "kingdom", "phylum", "class", "order", "species", "extinct_species", "living_species",
            "estimated_living", "known_share", "vernacular"] + [lv + "_ranked" for lv in LEVELS]
    exlib.write(os.path.join(HERE, "tables", "dim_family.csv"), cols, fams)
    exlib.write(os.path.join(HERE, "holds.csv"), exlib.HOLD_COLS, H.rows)
    print("%d families, %d with a Catalogue of Life estimate, %d holds" % (len(fams), sum(1 for f in fams if f["estimated_living"]), len(H.rows)))


if __name__ == "__main__":
    main()
