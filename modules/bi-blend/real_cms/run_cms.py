#!/usr/bin/env python3
"""T1 end to end on real data: CMS's Medicare inpatient public use files in Postgres.

    run_cms.py postgresql://user@host:port/db?schema=cms OUT [--files DIR_WITH_CSVS]

1. connect, profile and propose (blend.py connect): a cold start, no semantic layer held for this database
2. a person's rows (person_rows.csv) are appended, and the proposals a person would take are approved
3. publish (blend.py publish): the Tableau files, the receipt, and check numbers computed by the database
4. with --files, the check numbers are recomputed from CMS's CSV files with nothing but Python's csv module, and
   compared: two routes to each number so far (the files and the database), Tableau Desktop the third
"""
import argparse, csv, glob, json, os, re, sys
from decimal import Decimal

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
import blend  # noqa: E402

WITNESS = [("discharges", "dim_year.data_year"), ("payments", "dim_year.data_year"), ("pay_per_discharge", "dim_year.data_year"),
           ("payments", "dim_hospital.state"), ("medicare_share", "dim_hospital.state"), ("hospitals", "dim_year.data_year"),
           ("discharges", "dim_drg.drg_code")]
# proposals a person wouldn't take: four plain sums the person replaced with measures named and described their way
DROP = {"measure:fct_inpatient.covered_charges_total", "measure:fct_inpatient.total_discharges_total",
        "measure:fct_inpatient.total_payments_total", "measure:fct_inpatient.medicare_payments_total"}


def from_files(d):
    """The same groupings straight from CMS's files, sharing nothing with the loader or the module: its own decoding
    (Latin-1: every number and code is ASCII, and names aren't compared), its own parsing, and exact products with no
    rounding. Returns the sums and the number of lines behind each, which bounds what per-line rounding can add up to."""
    sums = {k: {} for k in ("discharges|year", "payments|year", "payments|state", "medicare|state", "discharges|drg")}
    lines = {"year": {}, "state": {}}
    hospitals, states = {}, {}
    for path in sorted(glob.glob(os.path.join(d, "Medicare_Inpatient_Hospital_by_Provider_and_Service_*.csv"))):
        y = re.search(r"_(\d{4})\.csv$", path).group(1)
        with open(path, encoding="latin-1", newline="") as f:
            head = next(csv.reader(f))
            col = {h.lstrip("\xef\xbb\xbf"): i for i, h in enumerate(head)}
            for r in csv.reader(f):
                n = int(r[col["Tot_Dschrgs"]].replace(",", ""))
                pay = Decimal(r[col["Avg_Tot_Pymt_Amt"]].replace("$", "").replace(",", "")) * n
                mcr = Decimal(r[col["Avg_Mdcr_Pymt_Amt"]].replace("$", "").replace(",", "")) * n
                st, ccn, drg = r[col["Rndrng_Prvdr_State_Abrvtn"]], r[col["Rndrng_Prvdr_CCN"]], r[col["DRG_Cd"]]
                states.setdefault(ccn, set()).add(st)
                hospitals.setdefault(y, set()).add(ccn)
                for key, g, v in (("discharges|year", y, n), ("payments|year", y, pay), ("payments|state", st, pay),
                                  ("medicare|state", st, mcr), ("discharges|drg", drg, n)):
                    sums[key][g] = sums[key].get(g, 0) + v
                lines["year"][y] = lines["year"].get(y, 0) + 1
                lines["state"][st] = lines["state"].get(st, 0) + 1
    moved = sorted(c for c, s in states.items() if len(s) > 1)
    if moved:       # the dimension would file such a hospital under one state; grouping by each line's state wouldn't match
        raise SystemExit("hospitals in more than one state across years, so the state check needs a rule: %s" % moved[:5])
    sums["hospitals|year"] = {y: len(v) for y, v in hospitals.items()}
    return sums, lines


def compare(wit, files):
    f, lines = files
    w = {(c["measure"], c["by"]): c["results"] for c in wit["checks"]}
    rows = []

    def one(label, got, want, tol):
        for g in sorted(want):
            r = got.get(g, {})
            if str(r.get("state", "")).startswith("suppressed"):       # the module won't print a group of under 11 lines
                rows.append({"check": label, "group": g, "database": "suppressed", "files": float(want[g]), "match": None})
                continue
            v, t = r.get("value"), tol(g) if callable(tol) else tol
            diff = None if v is None else abs(Decimal(str(v)) - Decimal(want[g]))
            rows.append({"check": label, "group": g, "database": v, "files": float(want[g]), "difference": None if diff is None else float(diff),
                         "allowed": float(t), "match": bool(diff is not None and diff <= t)})
        extra = set(got) - set(want)
        if extra:
            rows.append({"check": label, "group": ",".join(sorted(extra)), "database": "group not in the files", "files": None, "match": False})
    half = Decimal("0.005")          # the database keeps each line's product to the cent: at most half a cent a line
    one("Discharges by year", w[("Discharges", "dim_year.data_year")], f["discharges|year"], 0)
    one("Discharges by DRG code", w[("Discharges", "dim_drg.drg_code")], f["discharges|drg"], 0)
    one("Hospitals reporting by year", w[("Hospitals reporting", "dim_year.data_year")], f["hospitals|year"], 0)
    one("Total payments by year", w[("Total payments", "dim_year.data_year")], f["payments|year"], lambda y: half * lines["year"][y])
    one("Payment per discharge by year", w[("Payment per discharge", "dim_year.data_year")],
        {y: f["payments|year"][y] / f["discharges|year"][y] for y in f["payments|year"]},
        lambda y: half * lines["year"][y] / f["discharges|year"][y])
    one("Total payments by state", w[("Total payments", "dim_hospital.state")], f["payments|state"], lambda s: half * lines["state"][s])
    one("Medicare share of payment by state", w[("Medicare share of payment", "dim_hospital.state")],
        {s: f["medicare|state"][s] / f["payments|state"][s] for s in f["payments|state"]},
        lambda s: 2 * half * lines["state"][s] / f["payments|state"][s])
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
        bad = [r for r in rows if r["match"] is False]
        held = [r for r in rows if r["match"] is None]
        rows = [r for r in rows if r["match"] is not None]
        worst = max((r["difference"] for r in rows if r["check"].startswith("Total payments") and r.get("difference") is not None), default=0)
        json.dump({"note": "Each check number two ways so far: from CMS's CSV files with Python's csv module alone (own decoding, "
                           "exact products, no rounding), and from the database through the published measure's formula. "
                           "Tableau Desktop is the third route. Counts must match exactly; dollars may differ by the half cent "
                           "a line the database's rounding allows.",
                   "checked": len(rows), "matched": len(rows) - len(bad), "not_printed_small_groups": len(held),
                   "largest_dollar_difference": worst, "rows": rows},
                  open(os.path.join(a.out, "files-vs-database.json"), "w"), indent=1)
        print("4. files    %d of %d check numbers match CMS's files (largest dollar difference %.2f; %d small groups not printed)"
              % (len(rows) - len(bad), len(rows), worst, len(held)))
        for r in bad:
            print("   MISMATCH", r)
        return 1 if bad else 0
    return 0


if __name__ == "__main__":
    sys.exit(main())
