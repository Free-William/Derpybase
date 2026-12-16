#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
# DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
"""Make an invented health plan's members, eligibility, claims and pharmacy fills from rows.
Run: python claims_synth.py SETDIR [--members N] [--out DIR]   (standard library only, deterministic for a given N)

Everything about the plan is a row in SETDIR/spec/: products (share, ages, churn, paid ratio), counties (share,
deprivation, cost index), age bands (mix per product, how much care each uses), conditions (ICD-10 code, prevalence
per age band, how each lifts visits, ED use, admissions, which medicine and which test it brings, readmission risk),
services (claim type, place of service, yearly rate, cost, denial rate, season), a diagnosis pool, drug classes
(adherence), providers per 10,000 members, and plants (bad values put in on purpose, which become holds). This file
only interprets the rows. There is nothing about prior authorization anywhere: on purpose.

Writes tables/ (or --out): dim_member, dim_provider, dim_county, dim_product, dim_condition, dim_service,
fact_eligibility (one row per member-month), fact_member_condition, fact_claim, fact_rx; and holds.csv."""
import csv
import datetime as dt
import math
import os
import random
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import exlib  # noqa: E402


def rd(path):
    with open(path, newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def months(start, end):
    y, m = start.year, start.month
    out = []
    while (y, m) <= (end.year, end.month):
        out.append(dt.date(y, m, 1))
        m += 1
        if m == 13:
            y, m = y + 1, 1
    return out


def poisson(rng, lam):
    if lam <= 0:
        return 0
    if lam > 30:
        return max(0, int(round(rng.gauss(lam, math.sqrt(lam)))))
    k, p, L = 0, 1.0, math.exp(-lam)
    while True:
        p *= rng.random()
        if p <= L:
            return k
        k += 1


class Writer:
    """Streams rows to CSV so a 100K-member run never holds every claim in memory."""

    def __init__(self, path, cols):
        os.makedirs(os.path.dirname(path), exist_ok=True)
        self.f = open(path, "w", newline="", encoding="utf-8")
        self.w = csv.writer(self.f, lineterminator="\n")
        self.cols = cols
        self.w.writerow(cols)
        self.n = 0

    def row(self, r):
        self.w.writerow([r.get(c, "") for c in self.cols])
        self.n += 1

    def close(self):
        self.f.close()


def main(argv):
    setdir = argv[0]
    spec = lambda n: rd(os.path.join(setdir, "spec", n))  # noqa: E731
    S = {r["name"]: r["value"] for r in spec("settings.csv")}
    n_members = int(argv[argv.index("--members") + 1]) if "--members" in argv else int(S["members"])
    out = argv[argv.index("--out") + 1] if "--out" in argv else os.path.join(setdir, "tables")
    holds_path = os.path.join(out if "--out" in argv else setdir, "holds.csv")
    rng = random.Random(int(S["seed"]) * 1000003 + n_members)
    start, end = dt.date.fromisoformat(S["start"]), dt.date.fromisoformat(S["end"])
    MONTHS = months(start, end)
    runout = end + dt.timedelta(int(S["runout_days"]))

    products = spec("products.csv")
    counties = spec("counties.csv")
    bands = spec("age_bands.csv")
    conds = spec("conditions.csv")
    services = spec("services.csv")
    svc = {s["service"]: s for s in services}
    dxpool = spec("dx_pool.csv")
    seasons = {r["season"]: [float(r[str(m)]) for m in range(1, 13)] for r in spec("seasons.csv")}
    drugs = {d["drug_class"]: d for d in spec("drugs.csv")}
    provkinds = spec("providers.csv")
    plants = spec("plants.csv")
    H = exlib.Holds()
    dx_by_service = {s["service"]: [(d["icd10"], float(d["weight"])) for d in dxpool if s["service"] in d["services"].split("|")]
                     for s in services}
    valid_dx = {d["icd10"] for d in dxpool} | {c["icd10"] for c in conds}

    # providers: per 10k members per county, scaled; hospitals at least one per non-rural county
    providers, prov_by = [], {}
    pid = 0
    for c in counties:
        cm = n_members * float(c["share"])
        for k in provkinds:
            n = max(1 if (k["kind"] != "hospital" or c["rural"] == "0") else 0, int(round(cm / 10000 * float(k["per_10k_members"]))))
            for i in range(n):
                pid += 1
                p = {"provider_id": "PRV%05d" % pid, "kind": k["kind"], "name": "%s %s %d" % (c["label"].replace(" County", ""), k["label"], i + 1),
                     "specialty": k["specialty"], "county": c["county"]}
                providers.append(p)
                prov_by.setdefault((c["county"], k["kind"]), []).append(p["provider_id"])
    hospitals_any = [p["provider_id"] for p in providers if p["kind"] == "hospital"]

    def provider_for(county, kind):
        lst = prov_by.get((county, kind)) or (hospitals_any if kind == "hospital" else
                                               [p for (cc, kk), v in prov_by.items() if kk == kind for p in v])
        return rng.choice(lst)

    kind_of = {"pcp": "pcp", "wellness": "pcp", "tele": "pcp", "bh": "specialist", "specialist": "specialist",
               "urgent": "urgent", "ed": "hospital", "ip": "hospital", "op_surg": "hospital", "imaging": "hospital",
               "lab": "lab", "lab_a1c": "lab", "lab_kidney": "lab"}
    for s in services:   # a service row may name its provider kind; otherwise the table above
        if s.get("provider_kind"):
            kind_of[s["service"]] = s["provider_kind"]

    E = Writer(os.path.join(out, "fact_eligibility.csv"), ["member_month", "member_id", "month", "product", "county", "pcp_id", "age_band"])
    C = Writer(os.path.join(out, "fact_claim.csv"), ["claim_id", "member_id", "provider_id", "claim_type", "service", "pos",
                                                     "rev_code", "service_month", "from_date", "thru_date", "paid_date", "dx1", "dx2",
                                                     "allowed", "paid", "member_paid", "status", "los_days", "adjusts_claim_id"])
    R = Writer(os.path.join(out, "fact_rx.csv"), ["fill_id", "member_id", "drug_class", "fill_date", "days_supply", "allowed", "paid"])
    MC = Writer(os.path.join(out, "fact_member_condition.csv"), ["member_condition", "member_id", "condition", "icd10", "first_seen"])
    members_out = []
    claim_no = fill_no = 0
    plant_rate = {p["make"]: float(p["count_per_10k"]) / 10000 for p in plants}

    def band_of(age):
        return next(b for b in bands if int(b["lo"]) <= age <= int(b["hi"]))

    for i in range(n_members):
        mid = "M%07d" % (i + 1)
        prod = rng.choices(products, [float(p["share"]) for p in products])[0]
        pb = [b for b in bands if float(b[prod["product"]]) > 0]
        band = rng.choices(pb, [float(b[prod["product"]]) for b in pb])[0]
        age0 = rng.randint(int(band["lo"]), int(band["hi"]))
        birth_year = start.year - age0
        sex = rng.choice("FM")
        county = rng.choices(counties, [float(c["share"]) for c in counties])[0]
        dep = int(county["deprivation"])
        pcp = provider_for(county["county"], "pcp")
        # enrollment: some members already in at the start, others join later; each month may churn out
        joined = 0 if rng.random() > 0.18 else rng.randrange(1, len(MONTHS))
        enrolled, active, rejoin = [], True, None
        for k, m in enumerate(MONTHS):
            if k < joined:
                continue
            if k > joined and active and rng.random() < float(prod["monthly_churn"]):
                active = False   # some come back after a gap: churn and re-enrollment
                rejoin = k + rng.randrange(2, 9) if rng.random() < float(prod["rejoin_share"]) else None
            if not active and rejoin is not None and k >= rejoin:
                active = True
            if active:
                enrolled.append(m)
        if not enrolled:
            enrolled = [MONTHS[joined]]
        # conditions
        conditions = []
        for c in conds:
            p = float(c[band["band"]]) * (1 + float(c["deprivation_lift"]) * (dep - 3))
            if rng.random() < p:
                conditions.append(c)
        util = float(band["util"]) * math.exp(rng.gauss(0, 0.45))   # people differ: a heavy tail of high users
        for c in conditions:
            util *= float(c["util_lift"]) ** 0.5
        ed_lift = math.prod(float(c["ed_lift"]) for c in conditions) * (1 + 0.08 * (dep - 3)) * float(prod["ed_lift"])
        ip_lift = math.prod(float(c["admit_lift"]) for c in conditions)
        bh_lift = 3.0 if any(c["condition"] == "DEP" for c in conditions) else 1.0
        cost_index = float(county["cost_index"]) * float(prod["cost_index"])
        for c in conditions:
            first = enrolled[0] + dt.timedelta(rng.randrange(0, 60))
            MC.row({"member_condition": "%s:%s" % (mid, c["condition"]), "member_id": mid, "condition": c["condition"],
                    "icd10": c["icd10"], "first_seen": first.isoformat()})
        members_out.append({"member_id": mid, "birth_year": birth_year, "sex": sex, "product": prod["product"],
                            "county": county["county"], "pcp_id": pcp, "conditions": len(conditions),
                            "first_month": enrolled[0].isoformat()[:7], "last_month": enrolled[-1].isoformat()[:7]})
        enrolled_set = set(enrolled)
        for m in enrolled:
            age = m.year - birth_year
            E.row({"member_month": "%s:%s" % (mid, m.isoformat()[:7]), "member_id": mid, "month": m.isoformat()[:7],
                   "product": prod["product"], "county": county["county"], "pcp_id": pcp, "age_band": band_of(min(age, 99))["band"]})

        def claim(service, day, dx1, dx2="", los=0, adjusts="", member=None):
            nonlocal claim_no
            s = svc[service]
            claim_no += 1
            cid = "CLM%09d" % claim_no
            allowed = float(s["median_allowed"]) * math.exp(rng.gauss(0, float(s["sigma"]))) * cost_index
            if service == "ip":
                allowed *= 0.55 + 0.15 * los
            denied = rng.random() < float(s["denial_rate"])
            mshare = 0 if denied else allowed * float(prod["member_share_ratio"]) * (0.5 + rng.random())
            paid = 0 if denied else max(0.0, allowed * float(prod["paid_ratio"]) - mshare * 0.5)
            paid_date = day + dt.timedelta(los + rng.randrange(12, 75))
            row = {"claim_id": cid, "member_id": mid if member is None else member, "provider_id": pcp if service in ("pcp", "wellness") else provider_for(county["county"], kind_of[service]),
                   "claim_type": s["claim_type"], "service": service, "pos": s["pos"], "rev_code": s["rev_code"],
                   "service_month": day.isoformat()[:7], "from_date": day.isoformat(), "thru_date": (day + dt.timedelta(los)).isoformat(), "paid_date": paid_date.isoformat(),
                   "dx1": dx1, "dx2": dx2, "allowed": "%.2f" % allowed, "paid": "%.2f" % paid, "member_paid": "%.2f" % mshare,
                   "status": "denied" if denied else "paid", "los_days": los if service == "ip" else "", "adjusts_claim_id": adjusts}
            # plants: bad values on purpose, held, so the gate has real work
            r = rng.random()
            acc = 0.0
            for make in ("negative_allowed", "bad_dx", "paid_before_service"):
                acc += plant_rate.get(make, 0)
                if r < acc:
                    if make == "negative_allowed":
                        row["allowed"] = H.hold("fact_claim", cid, "allowed", "-" + row["allowed"], "HOLD-RANGE", "a negative allowed amount on an original claim (planted on purpose)")
                    elif make == "bad_dx":
                        row["dx1"] = H.hold("fact_claim", cid, "dx1", "Q99.X9", "HOLD-UNKNOWN-CODE", "a diagnosis code not in our code list (planted on purpose)")
                    else:
                        row["paid_date"] = H.hold("fact_claim", cid, "paid_date", (day - dt.timedelta(9)).isoformat(), "HOLD-ORDER", "paid before the service happened (planted on purpose)")
                    break
            if paid_date <= runout or row["paid_date"] == "":
                C.row(row)
                if rng.random() < 0.025 and not denied and row["allowed"] and not row["allowed"].startswith("-"):   # an adjustment: reverse, then replace with a corrected amount
                    claim_no += 1
                    rev = dict(row, claim_id="CLM%09d" % claim_no, allowed="-" + row["allowed"], paid="-" + row["paid"],
                               member_paid="-" + row["member_paid"], status="reversed", adjusts_claim_id=cid,
                               paid_date=(paid_date + dt.timedelta(30)).isoformat())
                    C.row(rev)
                    claim_no += 1
                    fix = float(row["allowed"] or 0) * (0.85 + rng.random() * 0.25)
                    C.row(dict(row, claim_id="CLM%09d" % claim_no, allowed="%.2f" % fix, paid="%.2f" % (fix * float(prod["paid_ratio"])),
                               status="paid", adjusts_claim_id=cid, paid_date=(paid_date + dt.timedelta(31)).isoformat()))
                if rng.random() < plant_rate.get("duplicate", 0):
                    claim_no += 1
                    dup = dict(row, claim_id="CLM%09d" % claim_no)
                    C.row(dict(dup, allowed=""))
                    H.hold("fact_claim", dup["claim_id"], "allowed", row["allowed"], "HOLD-DUPLICATE",
                           "the same member, service, day and amount as %s under a new claim number (planted on purpose)" % cid)
            return row

        def dx_for(service):
            s = svc[service]
            if conditions and rng.random() < float(s["dx_from_condition"]):
                c = rng.choice(conditions)
                return c["icd10"]
            pool = dx_by_service.get(service) or dx_by_service["pcp"]
            if service == "wellness":
                return "Z00.129" if m.year - birth_year < 18 else "Z00.00"
            return rng.choices([p[0] for p in pool], [p[1] for p in pool])[0]

        for m in enrolled:
            days_in = (dt.date(m.year + (m.month == 12), m.month % 12 + 1, 1) - m).days
            for s in services:
                base = float(s["base_per_year"])
                if base == 0:
                    continue
                lam = base / 12 * util * (seasons[s["season"]][m.month - 1] if s["season"] else 1)
                if s["service"] == "ed":
                    lam *= ed_lift / max(util, 0.3) * float(band["util"])
                elif s["service"] == "ip":
                    lam *= ip_lift / max(util, 0.3) * float(band["util"])
                elif s["service"] == "bh":
                    lam *= bh_lift
                elif s["service"] == "wellness":
                    lam = base / 12 * (1.2 if conditions else 0.9)
                for _ in range(poisson(rng, lam)):
                    day = m + dt.timedelta(rng.randrange(days_in))
                    if day > end:
                        continue
                    if s["service"] == "ip":
                        los = max(1, int(rng.expovariate(1 / (3.2 + 1.5 * len(conditions)))))
                        claim("ip", day, dx_for("ip"), los=los)
                        risk = max((float(c["readmit_30d"]) for c in conditions), default=0.06)
                        if rng.random() < risk:   # readmission within 30 days of discharge
                            back = day + dt.timedelta(los + rng.randrange(2, 30))
                            if back <= end and back.replace(day=1) in enrolled_set:
                                claim("ip", back, dx_for("ip"), los=max(1, int(rng.expovariate(1 / 4.0))))
                    else:
                        claim(s["service"], day, dx_for(s["service"]))
            for c in conditions:   # condition tests (the care-gap measures count these)
                if c["test_service"] and rng.random() < float(c["test_per_year"]) / 12 * (0.75 if dep >= 4 else 0.95):
                    claim(c["test_service"], m + dt.timedelta(rng.randrange(days_in)), c["icd10"])
        # pharmacy: monthly fills per condition's drug class, with this member's own adherence
        for c in conditions:
            d = drugs.get(c["drug_class"])
            if not d:
                continue
            adh = min(0.99, max(0.15, rng.gauss(float(d["adherence_mean"]) - 0.03 * (dep - 3), float(d["adherence_spread"]))))
            day = enrolled[0] + dt.timedelta(rng.randrange(0, 40))
            while day <= end and day.replace(day=1) in enrolled_set:
                fill_no += 1
                allowed = float(d["median_allowed"]) * math.exp(rng.gauss(0, float(d["sigma"]) * 0.3))
                R.row({"fill_id": "RX%09d" % fill_no, "member_id": mid, "drug_class": d["drug_class"], "fill_date": day.isoformat(),
                       "days_supply": d["days_supply"], "allowed": "%.2f" % allowed, "paid": "%.2f" % (allowed * float(prod["paid_ratio"]))})
                day += dt.timedelta(int(int(d["days_supply"]) / adh + rng.gauss(0, 3)))
        # a claim in a month the member wasn't enrolled (planted)
        if rng.random() < plant_rate.get("outside_eligibility", 0) * 12:
            gaps = [m for m in MONTHS if m not in enrolled_set]
            if gaps:
                H.hold("fact_claim", "CLM%09d" % (claim_no + 1), "member_id", mid, "HOLD-NO-ELIGIBILITY",
                       "service date in a month the member wasn't enrolled (planted on purpose)")
                claim("pcp", rng.choice(gaps) + dt.timedelta(rng.randrange(28)), dx_for("pcp"), member="")
        if rng.random() < plant_rate.get("old_birth", 0):
            members_out[-1]["birth_year"] = H.hold("dim_member", mid, "birth_year", str(start.year - 112), "HOLD-RANGE",
                                                   "a birth year that makes the member over 110 (planted on purpose)")
        if (i + 1) % 20000 == 0:
            print("  %d members ..." % (i + 1), file=sys.stderr)

    for w in (E, C, R, MC):
        w.close()
    exlib.write(os.path.join(out, "dim_member.csv"), list(members_out[0]), members_out)
    exlib.write(os.path.join(out, "dim_provider.csv"), ["provider_id", "kind", "name", "specialty", "county"], providers)
    exlib.write(os.path.join(out, "dim_county.csv"), ["county", "label", "zip3", "rural", "deprivation", "x", "y", "about"], counties)
    exlib.write(os.path.join(out, "dim_product.csv"), ["product", "label", "about"], products)
    exlib.write(os.path.join(out, "dim_condition.csv"), ["condition", "label", "icd10", "dx_label", "drug_class"], conds)
    exlib.write(os.path.join(out, "dim_service.csv"), ["service", "label", "claim_type", "pos", "pos_label", "rev_code", "about"], services)
    exlib.write(os.path.join(out, "dim_dx.csv"), ["icd10", "label"],
                [{"icd10": d["icd10"], "label": d["label"]} for d in dxpool] +
                [{"icd10": c["icd10"], "label": c["dx_label"]} for c in conds if c["icd10"] not in {d["icd10"] for d in dxpool}])
    exlib.write(holds_path, exlib.HOLD_COLS, H.rows)
    print("%d members, %d member-months, %d claims, %d fills, %d member conditions, %d providers, %d holds"
          % (len(members_out), E.n, C.n, R.n, MC.n, len(providers), len(H.rows)))
    return valid_dx


if __name__ == "__main__":
    main(sys.argv[1:])
