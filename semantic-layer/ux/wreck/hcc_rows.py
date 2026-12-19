# SPDX-License-Identifier: Apache-2.0
# DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
"""Write the CMS-HCC V28 rows the page scores patients with:  python hcc_rows.py [--cache DIR]

Reads the public CMS-HCC tables from the Tuva Project (Apache-2.0; tables from CMS), the same files and sha256 sums the
Gearwell example fetches (data/examples/gearwell/metadata/sources.csv), and keeps only what this dashboard's 40
conditions need: rows/hcc_codes.csv (condition -> the ICD-10-CM code its claims carry -> V28 HCC), rows/hcc_factors.csv
(community, non-dual, aged and disabled segments: demographic, disease, interaction and HCC-count coefficients),
rows/hcc_hier.csv (which HCC trumps which) and rows/hcc_sources.csv (file, url, sha256). Payment year 2026 mappings."""
import argparse
import csv
import gzip
import hashlib
import os
import urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
BASE = "https://tuva-public-resources.s3.amazonaws.com/data-marts/cms-hcc/1.0.0/"
FILES = {   # sha256 from data/examples/gearwell/metadata/sources.csv
    "cms_hcc__demographic_factors.csv.gz": "a1975ea42bc10e3bb6a9a1794387391cb8db7434df09dda7cb86d1b54948f215",
    "cms_hcc__disease_factors.csv.gz": "b0960134e1cabc0ceccce06c9456740dfe585e100d53e9eb09182d25be32c4ab",
    "cms_hcc__disease_hierarchy.csv.gz": "797516909f980f761290f869851088fe37e00a9e0daba1e16ed3b167fe11b651",
    "cms_hcc__disease_interaction_factors.csv.gz": "6b7b582fbd15717c559bd0b505262377f8d9917bdbf25584d9e869cf996bed58",
    "cms_hcc__payment_hcc_count_factors.csv.gz": "fa2f537ff70d0e05c538bf0539b444501866ca4d45671b8c60b7e01875c08555",
    "cms_hcc__icd_10_cm_mappings.csv.gz": "406d801147309a9c9e06e0fdbc03734762ebfb95480f3044a4a9553fa6e1d2e2",
}
MODEL, YEAR = "CMS-HCC-V28", "2026"
SEG = {"aged": "Aged", "disabled": "Disabled"}   # orec; community, non-dual, not institutional, continuing enrollee


def fetch(cache):
    os.makedirs(cache, exist_ok=True)
    out = {}
    for f, sha in FILES.items():
        p = os.path.join(cache, f)
        if not os.path.exists(p):
            urllib.request.urlretrieve(BASE + f, p)
        got = hashlib.sha256(open(p, "rb").read()).hexdigest()
        if got != sha:
            raise SystemExit(f"{f}: sha256 {got} is not the recorded {sha}")
        with gzip.open(p, "rt", newline="", encoding="utf-8") as fh:
            out[f.split("__")[1].split(".")[0]] = list(csv.DictReader(fh))
    return out


def seg_ok(r, seg):
    return (r.get("model_version") == MODEL and r.get("enrollment_status", "Continuing") == "Continuing" and r.get("medicaid_status", "No") == "No"
            and r.get("dual_status", "Non") == "Non" and r.get("orec") == SEG[seg] and r.get("institutional_status", "No") == "No")


def write(name, fields, rows):
    with open(os.path.join(HERE, "rows", name), "w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=fields, lineterminator="\n")
        w.writeheader()
        w.writerows(rows)


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--cache", default=os.path.join(os.path.expanduser("~"), ".cache", "wreck-hcc"))
    a = ap.parse_args()
    T = fetch(a.cache)
    with open(os.path.join(HERE, "rows", "dx.csv"), newline="", encoding="utf-8") as fh:
        dx = list(csv.DictReader(fh))
    with open(os.path.join(HERE, "rows", "hcc_codes_in.csv"), newline="", encoding="utf-8") as fh:
        pick = {r["dx"]: r for r in csv.DictReader(fh)}
    mp = {r["diagnosis_code"]: r for r in T["icd_10_cm_mappings"] if r["payment_year"] == YEAR}
    label = {r["hcc_code"]: r["description"] for r in T["disease_factors"] if r["model_version"] == MODEL}
    codes, used = [], []
    for d in dx:
        p = pick[d["dx"]]
        r = mp.get(p["icd10_code"])
        h = r["cms_hcc_v28"] if r and r["cms_hcc_v28_flag"] == "Yes" else ""
        if h and h not in used:
            used.append(h)
        codes.append({"dx": d["dx"], "icd10_code": p["icd10_code"], "icd10_label": p["icd10_label"], "hcc": h, "hcc_label": label.get(h, ""),
                      "why": p["why"] or ("No V28 payment HCC for this code" if not h else "")})
    write("hcc_codes.csv", ["dx", "icd10_code", "icd10_label", "hcc", "hcc_label", "why"], codes)
    fac = []
    for seg in SEG:
        for r in T["demographic_factors"]:
            if seg_ok(r, seg) and r["factor_type"] == "Demographic":
                fac.append({"segment": seg, "kind": "demo", "key": r["gender"], "key2": r["age_group"], "coefficient": r["coefficient"], "label": r["gender"] + " " + r["age_group"]})
        for r in T["disease_factors"]:
            if seg_ok(r, seg) and r["hcc_code"] in used:
                fac.append({"segment": seg, "kind": "disease", "key": r["hcc_code"], "key2": "", "coefficient": r["coefficient"], "label": r["description"]})
        for r in T["disease_interaction_factors"]:
            if seg_ok(r, seg) and r["hcc_code_1"] in used and r["hcc_code_2"] in used:
                fac.append({"segment": seg, "kind": "inter", "key": r["hcc_code_1"], "key2": r["hcc_code_2"], "coefficient": r["coefficient"], "label": r["short_name"] + ": " + r["description"]})
        for r in T["payment_hcc_count_factors"]:
            if seg_ok(r, seg):
                fac.append({"segment": seg, "kind": "count", "key": r["payment_hcc_count"], "key2": "", "coefficient": r["coefficient"], "label": r["description"]})
    write("hcc_factors.csv", ["segment", "kind", "key", "key2", "coefficient", "label"], fac)
    hier = [{"hcc": r["hcc_code"], "excludes": r["hccs_to_exclude"]} for r in T["disease_hierarchy"]
            if r["model_version"] == MODEL and r["hcc_code"] in used and r["hccs_to_exclude"] in used]
    write("hcc_hier.csv", ["hcc", "excludes"], hier)
    write("hcc_sources.csv", ["file", "url", "sha256", "licence"], [{"file": f, "url": BASE + f, "sha256": s, "licence": "Tuva Project public resources (Apache-2.0); CMS-HCC tables from CMS, public"} for f, s in FILES.items()])
    print(len(used), "HCCs;", len(fac), "factors;", len(hier), "hierarchy pairs")


if __name__ == "__main__":
    main()
