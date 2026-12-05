#!/usr/bin/env python3
"""T1 end to end on real data: CMS's Medicare inpatient public use files in Postgres.

    run_cms.py postgresql://user@host:port/db?schema=cms OUT [--files DIR_WITH_CSVS]

1. connect, profile and propose (blend.py connect): a cold start, no semantic layer held for this database
2. a person's rows (person_rows.csv) are appended, and the proposals a person would take are approved
3. publish (blend.py publish): the Tableau files, the receipt, and check numbers computed by the database
4. with --files, the check numbers are recomputed from CMS's CSV files with nothing but Python's csv module, and
   compared: three routes to each number (the files, the database, and next Tableau Desktop)
"""
import argparse, csv, glob, json, os, re, sys
from decimal import Decimal

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
import blend  # noqa: E402

WITNESS = [("discharges", "dim_year.data_year"), ("payments", "dim_year.data_year"), ("pay_per_discharge", "dim_year.data_year"),
           ("payments", "dim_hospital.state"), ("medicare_share", "dim_hospital.state"), ("hospitals", "dim_year.data_year")]
# proposals a person wouldn't take: four plain sums the person replaced with measures named and described their way
DROP = {"measure:fct_inpatient.covered_charges_total", "measure:fct_inpatient.total_discharges_total",
        "measure:fct_inpatient.total_payments_total", "measure:fct_inpatient.medicare_payments_total"}


def from_files(d):
    """The same groupings straight from CMS's files: no database, no DERPYBase code."""
    sys.path.insert(0, HERE)
    from load_cms import decode
    out = {k: {} for k in ("discharges|year", "payments|year", "payments|state", "medicare|state", "hospitals|year")}
    seen = set()
    for path in sorted(glob.glob(os.path.join(d, "Medicare_Inpatient_Hospital_by_Provider_and_Service_*.csv"))):
        y = re.search(r"_(\d{4})\.csv$", path).group(1)
        text, _ = decode(open(path, "rb").read())
        for r in csv.DictReader(text.splitlines()):
            n = int(r["Tot_Dschrgs"].replace(",", ""))
            pay = (Decimal(re.sub(r"[$,]", "", r["Avg_Tot_Pymt_Amt"])) * n).quantize(Decimal("0.01"))
            mcr = (Decimal(re.sub(r"[$,]", "", r["Avg_Mdcr_Pymt_Amt"])) * n).quantize(Decimal("0.01"))
            st = r["Rndrng_Prvdr_State_Abrvtn"]
            out["discharges|year"][y] = out["discharges|year"].get(y, 0) + n
            out["payments|year"][y] = out["payments|year"].get(y, 0) + pay
            out["payments|state|line"] = None
            out.setdefault("_ccn_state", {})[(y, r["Rndrng_Prvdr_CCN"])] = (st, 0)
            out.setdefault("_lines", []).append((y, r["Rndrng_Prvdr_CCN"], pay, mcr))
            if (y, r["Rndrng_Prvdr_CCN"]) not in seen:
                seen.add((y, r["Rndrng_Prvdr_CCN"]))
                out["hospitals|year"][y] = out["hospitals|year"].get(y, 0) + 1
    # a hospital's state is the one in its most recent year, as the dimension holds it
    latest = {}
    for (y, ccn), (st, _) in sorted(out.pop("_ccn_state").items()):
        latest[ccn] = st
    for y, ccn, pay, mcr in out.pop("_lines"):
        st = latest[ccn]
        out["payments|state"][st] = out["payments|state"].get(st, 0) + pay
        out["medicare|state"][st] = out["medicare|state"].get(st, 0) + mcr
    out.pop("payments|state|line")
    return out


def compare(wit, f):
    w = {(c["measure"], c["by"]): c["results"] for c in wit["checks"]}
    rows = []

    def one(label, got, want, tol):
        for g in sorted(want):
            v = got.get(g, {}).get("value")
            ok = v is not None and abs(Decimal(str(v)) - Decimal(want[g])) <= tol
            rows.append({"check": label, "group": g, "database": v, "files": float(want[g]), "match": bool(ok)})
        extra = set(got) - set(want)
        if extra:
            rows.append({"check": label, "group": ",".join(sorted(extra)), "database": "group not in the files", "files": None, "match": False})
    one("Discharges by year", w[("Discharges", "dim_year.data_year")], f["discharges|year"], 0)
    one("Total payments by year", w[("Total payments", "dim_year.data_year")], f["payments|year"], Decimal("0.005"))
    one("Hospitals reporting by year", w[("Hospitals reporting", "dim_year.data_year")], f["hospitals|year"], 0)
    one("Payment per discharge by year", w[("Payment per discharge", "dim_year.data_year")],
        {y: f["payments|year"][y] / f["discharges|year"][y] for y in f["payments|year"]}, Decimal("0.000001"))
    one("Total payments by state", w[("Total payments", "dim_hospital.state")], f["payments|state"], Decimal("0.005"))
    one("Medicare share of payment by state", w[("Medicare share of payment", "dim_hospital.state")],
        {s: f["medicare|state"][s] / f["payments|state"][s] for s in f["payments|state"]}, Decimal("0.00000001"))
    return rows


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("url")
    ap.add_argument("out")
    ap.add_argument("--files")
    a = ap.parse_args(argv)
    blend.main(["connect", a.url, a.out])
    md = os.path.join(a.out, "metadata.csv")
    proposed = sorted({r["subject"] for r in blend.read_rows(md) if r["status"] == "proposed"} - DROP)
    for s in proposed:
        blend.approve(md, s)
    person = blend.add_rows(md, os.path.join(HERE, "person_rows.csv"))
    print("2. person   %d proposals approved, %d left, %d rows typed by a person appended" % (len(proposed), len(DROP), len(person)))
    blend.main(["publish", a.url, md, a.out, "--witness"] + ["%s=%s" % w for w in WITNESS])
    if a.files:
        rows = compare(json.load(open(os.path.join(a.out, "witness.json"))), from_files(a.files))
        bad = [r for r in rows if not r["match"]]
        json.dump({"note": "Each check number three ways: from CMS's CSV files with Python's csv module alone, and from the "
                           "database through the published measure's formula. Tableau Desktop is the third route.",
                   "checked": len(rows), "matched": len(rows) - len(bad), "rows": rows},
                  open(os.path.join(a.out, "files-vs-database.json"), "w"), indent=1)
        print("4. files    %d of %d check numbers match CMS's files" % (len(rows) - len(bad), len(rows)))
        for r in bad:
            print("   MISMATCH", r)
        return 1 if bad else 0
    return 0


if __name__ == "__main__":
    sys.exit(main())
