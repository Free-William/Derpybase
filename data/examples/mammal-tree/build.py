#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
# DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
"""Every mammal species as a tree: raw -> tables/ + holds.csv. Run: python build.py   (standard library only)

The Mammal Diversity Database (American Society of Mammalogists, CC BY 4.0): 6,904 living and recently extinct
species with their path subclass > order > family > genus. The file (9 MB) is fetched once from a pinned commit."""
import csv
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
import exlib  # noqa: E402

IUCN = {"LC": "Least concern", "NT": "Near threatened", "VU": "Vulnerable", "EN": "Endangered", "CR": "Critically endangered",
        "EW": "Extinct in the wild", "EX": "Extinct", "DD": "Data deficient", "NE": "Not evaluated"}


def main():
    m = next(csv.DictReader(open(os.path.join(HERE, "raw", "MANIFEST.csv"), encoding="utf-8")))
    H = exlib.Holds()
    rows = []
    for r in exlib.fetch_raw(os.path.join(HERE, "raw", m["file"]), m["url"], m["sha256"]):
        key = r["id"]
        code, _, older = r["iucnStatus"].partition(" (as ")   # "CR (as Lepilemur jamesorum)": assessed under an older name
        status = IUCN.get(code, "")
        if code and not status:
            status = H.hold("dim_species", key, "iucn_status", r["iucnStatus"], "HOLD-UNKNOWN-CODE", "not an IUCN category")
        if r["extinct"] == "1" and code not in ("EX", "EW", "NE", "DD"):
            status = H.hold("dim_species", key, "iucn_status", r["iucnStatus"], "HOLD-CONFLICT",
                            "marked extinct, but its IUCN status is %s" % IUCN.get(code, code))
        realms = [x for x in r["biogeographicRealm"].split("|") if x]
        rows.append({"species_id": key, "scientific_name": r["sciName"].replace("_", " "), "common_name": r["mainCommonName"],
                     "subclass": r["subclass"], "order": r["order"].title(), "family": r["family"].title(),
                     "genus": r["genus"], "iucn_status": status, "iucn_assessed_as": older.rstrip(")"), "extinct": r["extinct"], "domestic": r["domestic"],
                     "realm": realms[0] if len(realms) == 1 else ("Several" if realms else ""), "realms": len(realms),
                     "year_described": r["authoritySpeciesYear"] if r["authoritySpeciesYear"].isdigit() else "",
                     "decade_described": "%ds" % (int(r["authoritySpeciesYear"]) // 10 * 10) if r["authoritySpeciesYear"].isdigit() else "",
                     "threatened": int(code in ("VU", "EN", "CR"))})
    exlib.write(os.path.join(HERE, "tables", "dim_species.csv"), list(rows[0]), rows)
    exlib.write(os.path.join(HERE, "holds.csv"), exlib.HOLD_COLS, H.rows)
    print("%d species, %d orders, %d families, %d genera, %d holds" % (
        len(rows), len({r["order"] for r in rows}), len({r["family"] for r in rows}), len({r["genus"] for r in rows}), len(H.rows)))


if __name__ == "__main__":
    main()
