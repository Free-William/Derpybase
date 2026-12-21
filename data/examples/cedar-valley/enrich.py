#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
# DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
"""Cedar Valley, second pass: the rarely seen and the partly measured, made from rows in spec/.

Run after ../claims_synth.py and before memberyear.py (build.py does this): python enrich.py TABLEDIR [--members N]

It reads the base tables and adds, beside them, from these rows only:
  spec/rare_conditions.csv  rare and less common conditions (who can have one, how often, what care and medicine it brings)
  spec/situations.csv       pregnancy, social needs (homelessness, food insecurity, foster care) and status codes
  spec/eligibility.csv      eligibility statuses: retroactive coverage, duals, other coverage first, COBRA, long-term
                            care, hospice, ESRD, grace periods, renewals, presumptive eligibility
  spec/biomarkers.csv       values gathered for only some members (HbA1c, eGFR, BMI, viral load, a genetic test...)
  spec/code_changes.csv     a code that changes on a date (G35 -> G35.A on 2025-10-01)
  spec/plants.csv           the fact_biomarker row: a unit mix-up, held

Its own random stream (seed from spec/settings.csv), so the base tables' rows stay exactly as claims_synth wrote them:
new claim lines (CLX...) and fills (RXX...) are appended, new member-months (retroactive coverage) are put in order,
and dim_condition, dim_dx and dim_member are rewritten with the new rows and counts. New tables:
fact_member_situation, fact_eligibility_status, fact_biomarker, dim_biomarker, dim_situation, dim_eligibility_status.
Standard library only; deterministic for a given member count."""
import csv
import datetime as dt
import math
import os
import random
import sys
from collections import defaultdict

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, ".."))
import exlib  # noqa: E402
from claims_synth import poisson  # noqa: E402  (one shared copy)


def rd(path):
    with open(path, newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def spec(name):
    return rd(os.path.join(HERE, "spec", name))


def month_add(m, n):
    y, mo = divmod(m.year * 12 + m.month - 1 + n, 12)
    return dt.date(y, mo + 1, 1)


def month_end(m):
    return month_add(m, 1) - dt.timedelta(1)


def lifts(text):
    """'MCD:2|MA:1.5' -> {'MCD': 2.0, 'MA': 1.5}"""
    return {k: float(v) for k, v in (p.split(":") for p in (text or "").split("|") if p)}


def main(argv):
    tdir = argv[0]
    S = {r["name"]: r["value"] for r in spec("settings.csv")}
    T = lambda n: os.path.join(tdir, n + ".csv")  # noqa: E731
    members = rd(T("dim_member"))
    n_members = int(argv[argv.index("--members") + 1]) if "--members" in argv else len(members)
    rng = random.Random(int(S["seed"]) * 7919 + n_members * 31 + 2)   # a stream of its own
    start, end = dt.date.fromisoformat(S["start"]), dt.date.fromisoformat(S["end"])
    first_month = start.replace(day=1)
    runout = end + dt.timedelta(int(S["runout_days"]))
    products = {p["product"]: p for p in spec("products.csv")}
    counties = {c["county"]: c for c in spec("counties.csv")}
    bands = spec("age_bands.csv")
    svc = {s["service"]: s for s in spec("services.csv")}
    drugs = {d["drug_class"]: d for d in spec("drugs.csv")}
    base_conds = {c["condition"]: c for c in spec("conditions.csv")}
    rare = spec("rare_conditions.csv")
    sits = spec("situations.csv")
    elig_rows = spec("eligibility.csv")
    bio = spec("biomarkers.csv")
    changes = spec("code_changes.csv")
    plants = {p["make"]: float(p["count_per_10k"]) / 10000 for p in spec("plants.csv") if p["table"] == "fact_biomarker"}
    H = exlib.Holds()

    def code_on(code, day):
        for c in changes:
            if c["old"] == code and day >= dt.date.fromisoformat(c["effective"]):
                return c["new"]
        return code

    def band_of(age):
        return next(b for b in bands if int(b["lo"]) <= age <= int(b["hi"]))["band"]

    providers = rd(T("dim_provider"))
    prov_by = defaultdict(list)
    for p in providers:
        prov_by[(p["county"], p["kind"])].append(p["provider_id"])
        prov_by[("*", p["kind"])].append(p["provider_id"])

    def provider_for(county, kind):
        return rng.choice(prov_by.get((county, kind)) or prov_by[("*", kind)])

    # base facts each member needs
    elig = defaultdict(list)
    elig_cols = None
    with open(T("fact_eligibility"), newline="", encoding="utf-8") as f:
        rdr = csv.DictReader(f)
        elig_cols = rdr.fieldnames
        for r in rdr:
            elig[r["member_id"]].append(r)
    conds = defaultdict(set)
    first_seen = {}
    for r in rd(T("fact_member_condition")):
        conds[r["member_id"]].add(r["condition"])
        first_seen[(r["member_id"], r["condition"])] = r["first_seen"]
    need_service = {b["from_service"] for b in bio if b["from_service"]}
    svc_claims = defaultdict(list)   # member -> [(service, claim_id, from_date)] for the services biomarkers ride on
    with open(T("fact_claim"), newline="", encoding="utf-8") as f:
        claim_cols = csv.DictReader(f).fieldnames
    with open(T("fact_claim"), newline="", encoding="utf-8") as f:
        for r in csv.DictReader(f):
            if r["service"] in need_service and r["status"] == "paid" and not r["adjusts_claim_id"] and r["member_id"] and (
                    r["service"] not in ("pcp", "bh") or ("HTN" if r["service"] == "pcp" else "DEP") in conds[r["member_id"]]):
                svc_claims[r["member_id"]].append((r["service"], r["claim_id"], r["from_date"]))

    C = open(T("fact_claim"), "a", newline="", encoding="utf-8")
    CW = csv.writer(C, lineterminator="\n")
    with open(T("fact_rx"), newline="", encoding="utf-8") as f:
        rx_cols = csv.DictReader(f).fieldnames
    R = open(T("fact_rx"), "a", newline="", encoding="utf-8")
    RW = csv.writer(R, lineterminator="\n")
    out_cond, out_sit, out_status, out_bio = [], [], [], []
    n = {"claims": 0, "fills": 0}

    for mem in members:
        mid = mem["member_id"]
        months = [dt.date.fromisoformat(r["month"] + "-01") for r in elig[mid]]
        if not months:
            continue
        months_set = set(months)
        by = int(mem["birth_year"]) if mem["birth_year"] else months[0].year - 40   # a held birth year: age unknown, use 40
        age0 = months[0].year - by
        prod = products[mem["product"]]
        county = counties[mem["county"]]
        dep = int(county["deprivation"])
        cost_index = float(county["cost_index"]) * float(prod["cost_index"])
        mine = set(conds[mid])

        prov_of = {}

        def claim(service, day, dx1, dx2="", los=0, status=None, paid_on=None, adjusts=""):
            # a reprocessed claim keeps the provider of the claim it adjusts; the draw still happens so later rows stay the same
            s = svc[service]
            n["claims"] += 1
            cid = "CLX%09d" % n["claims"]
            allowed = float(s["median_allowed"]) * math.exp(rng.gauss(0, float(s["sigma"]))) * cost_index
            if service in ("ip", "delivery"):
                allowed *= 0.55 + 0.15 * max(los, 1)
            denied = (rng.random() < float(s["denial_rate"])) if status is None else status == "denied"
            mshare = 0 if denied else allowed * float(prod["member_share_ratio"]) * (0.5 + rng.random())
            paid = 0 if denied else max(0.0, allowed * float(prod["paid_ratio"]) - mshare * 0.5)
            paid_date = paid_on or day + dt.timedelta(los + rng.randrange(12, 75))
            if paid_date > runout:
                n["claims"] -= 1
                return None
            kind = s.get("provider_kind") or {"pcp": "pcp", "specialist": "specialist", "bh": "specialist", "ed": "hospital",
                                              "ip": "hospital", "urgent": "urgent", "lab": "lab", "lab_a1c": "lab",
                                              "lab_kidney": "lab"}.get(service, "specialist")
            prov = mem["pcp_id"] if service in ("pcp", "wellness", "tele") else provider_for(mem["county"], kind)
            if adjusts:
                prov = prov_of[adjusts]
            prov_of[cid] = prov
            CW.writerow([{"claim_id": cid, "member_id": mid, "provider_id": prov, "claim_type": s["claim_type"], "service": service,
                          "pos": s["pos"], "rev_code": s["rev_code"], "service_month": day.isoformat()[:7], "from_date": day.isoformat(),
                          "thru_date": (day + dt.timedelta(los)).isoformat(), "paid_date": paid_date.isoformat(),
                          "dx1": code_on(dx1, day), "dx2": code_on(dx2, day) if dx2 else "", "allowed": "%.2f" % allowed,
                          "paid": "%.2f" % paid, "member_paid": "%.2f" % mshare, "status": "denied" if denied else "paid",
                          "los_days": los if s["service"] in ("ip", "delivery") else "", "adjusts_claim_id": adjusts}.get(c, "")
                         for c in claim_cols])
            return cid

        def spread(per_year, svc_name, dx, months_list, dx2=""):
            for m in months_list:
                days_in = (month_add(m, 1) - m).days
                for _ in range(poisson(rng, per_year / 12)):
                    day = m + dt.timedelta(rng.randrange(days_in))
                    if day > end:
                        continue
                    if svc_name == "ip":
                        claim("ip", day, dx, dx2, los=max(1, int(rng.expovariate(1 / 4.5))))
                    else:
                        claim(svc_name, day, dx, dx2)

        def fills(drug_class, from_day, until):
            d = drugs.get(drug_class)
            if not d:
                return
            adh = min(0.99, max(0.15, rng.gauss(float(d["adherence_mean"]) - 0.03 * (dep - 3), float(d["adherence_spread"]))))
            day, k = from_day, 0
            cap = int(d.get("max_fills") or 0)
            while day <= until and day.replace(day=1) in months_set and (not cap or k < cap):
                n["fills"] += 1
                k += 1
                allowed = float(d["median_allowed"]) * math.exp(rng.gauss(0, float(d["sigma"]) * 0.3))
                RW.writerow([{"fill_id": "RXX%09d" % n["fills"], "member_id": mid, "drug_class": drug_class,
                              "fill_date": day.isoformat(), "days_supply": d["days_supply"], "allowed": "%.2f" % allowed,
                              "paid": "%.2f" % (allowed * float(prod["paid_ratio"]))}.get(c, "") for c in rx_cols])
                day += dt.timedelta(max(7, int(int(d["days_supply"]) / adh + rng.gauss(0, 3))))

        # 1. rare and less common conditions
        for c in rare:
            if c["sex"] and c["sex"] != mem["sex"]:
                continue
            if not int(c["age_lo"]) <= age0 <= int(c["age_hi"]):
                continue
            p = float(c["per_10k"]) / 10000 * lifts(c["product_lift"]).get(mem["product"], 1.0) * (1 + float(c["deprivation_lift"]) * (dep - 3))
            if rng.random() >= p:
                continue
            mine.add(c["condition"])
            seen = months[0] + dt.timedelta(rng.randrange(0, 45))
            first_seen[(mid, c["condition"])] = seen.isoformat()
            out_cond.append({"member_condition": "%s:%s" % (mid, c["condition"]), "member_id": mid, "condition": c["condition"],
                             "icd10": c["icd10"], "first_seen": seen.isoformat()})
            spread(float(c["specialist_per_year"]), "specialist", c["icd10"], months)
            spread(float(c["ed_per_year"]), "ed", c["icd10"], months)
            spread(float(c["admit_per_year"]), "ip", c["icd10"], months)
            if c["service"]:
                spread(float(c["service_per_year"]), c["service"], c["icd10"], months, "Z99.2" if c["service"] == "dialysis" else "")
            if c["drug_class"]:
                fills(c["drug_class"], months[0] + dt.timedelta(rng.randrange(3, 40)), end)

        # 2. situations: pregnancy, social needs, status codes
        my_sits = {}
        for s in sits:
            if s["sex"] and s["sex"] != mem["sex"]:
                continue
            if not int(s["age_lo"]) <= age0 <= int(s["age_hi"]):
                continue
            p = float(s["share"]) * lifts(s["product_lift"]).get(mem["product"], 1.0) * (1 + float(s["deprivation_lift"]) * (dep - 3))
            if rng.random() >= p:
                continue
            span = rng.randint(int(s["months_lo"]), int(s["months_hi"]))
            i0 = rng.randrange(len(months))
            sm = months[i0:i0 + span]
            my_sits[s["situation"]] = sm
            out_sit.append({"member_situation": "%s:%s" % (mid, s["situation"]), "member_id": mid, "situation": s["situation"],
                            "icd10": s["icd10"], "kind": s["kind"], "start_date": sm[0].isoformat(),
                            "end_date": month_end(sm[-1]).isoformat()})
            if s["service"]:
                spread(float(s["service_per_month"]) * 12, s["service"], s["icd10"], sm)
            else:   # a social need shows up as a second diagnosis on one ordinary visit
                day = sm[0] + dt.timedelta(rng.randrange(28))
                if day <= end:
                    claim("pcp", day, "Z00.00" if age0 >= 18 else "Z00.129", s["icd10"])
            if s["end_service"] and month_end(sm[-1]) <= end and len(sm) >= int(s["months_lo"]):
                claim(s["end_service"], month_end(sm[-1]) - dt.timedelta(rng.randrange(20)), "O80", los=rng.choice((1, 2, 2, 3)))

        # 3. eligibility statuses: episodes, and the member-months they add (retroactive coverage)
        retro_months, retro_learned = [], None
        for e in elig_rows:
            if mem["product"] not in e["products"].split("|"):
                continue
            if not int(e["age_lo"]) <= age0 <= int(e["age_hi"]):
                continue
            need = e["needs"]
            if need == "left_early":
                if months[-1] >= month_add(end.replace(day=1), -1):
                    continue
            elif need and not (mine | set(my_sits)) & set(need.split("|")):
                continue
            p = float(e["share"])
            if e["status"] == "dual_full":
                p *= 1 + 0.25 * (dep - 3)
            if rng.random() >= p:
                continue
            k = rng.randint(int(e["months_lo"]), int(e["months_hi"])) if int(e["months_hi"]) else len(months)
            where = e["where_in_enrollment"]
            learned = None
            if where == "before_first":
                if months[0] <= first_month or retro_months:
                    continue
                span = [month_add(months[0], -i) for i in range(k, 0, -1)]
                span = [m for m in span if m >= first_month]
                if not span:
                    continue
                retro_months = span
                learned = retro_learned = months[0] + dt.timedelta(rng.randint(int(e["learned_lag_lo"]), int(e["learned_lag_hi"])))
            elif where == "all":
                span = months
            elif where == "first":
                span = months[:k]
            elif where == "last":
                span = months[-k:]
            else:
                i0 = rng.randrange(len(months))
                span = months[i0:i0 + k]
            if e["status"] == "presumptive" and "PREG" in my_sits:
                span = [m for m in months if m >= my_sits["PREG"][0]][:k] or span
            if e["status"] == "esrd":
                fs = dt.date.fromisoformat(first_seen[(mid, "ESRD")]).replace(day=1)
                span = [m for m in months if m >= fs] or span
            out_status.append({"episode_id": "%s:%s:%s" % (mid, e["status"], span[0].isoformat()[:7]), "member_id": mid,
                               "status": e["status"], "attr": e["attr"], "value": e["value"],
                               "start_month": span[0].isoformat()[:7], "end_month": span[-1].isoformat()[:7],
                               "learned_on": (learned or span[0]).isoformat(), "complex": e["complex"]})
            if e["status"] == "hospice":
                for m in span:
                    claim("hospice", m, "I50.9" if "CHF" in mine else "J44.9" if "COPD" in mine else "N18.6" if "ESRD" in mine else "G12.21" if "ALS" in mine else "G10", "Z51.5")
        # retroactive months: claims first denied (no coverage on file yet), then reprocessed and paid
        for m in retro_months:
            days_in = (month_add(m, 1) - m).days
            for _ in range(poisson(rng, 1.4)):
                service = rng.choices(("pcp", "urgent", "lab", "ed", "wellness"), (5, 2, 3, 1, 1))[0]
                day = m + dt.timedelta(rng.randrange(days_in))
                dx = rng.choice(("J06.9", "J02.9", "R10.9", "N39.0", "R53.83")) if service != "wellness" else ("Z00.129" if age0 < 18 else "Z00.00")
                learned = retro_learned
                first = claim(service, day, dx, status="denied", paid_on=min(learned - dt.timedelta(3), day + dt.timedelta(rng.randrange(14, 40))))
                if first:
                    claim(service, day, dx, status="paid", paid_on=learned + dt.timedelta(rng.randrange(5, 30)), adjusts=first)
        if retro_months:
            for m in retro_months:
                elig[mid].append({"member_month": "%s:%s" % (mid, m.isoformat()[:7]), "member_id": mid, "month": m.isoformat()[:7],
                                  "product": mem["product"], "county": mem["county"], "pcp_id": mem["pcp_id"],
                                  "age_band": band_of(min(99, max(0, m.year - by)))})
            elig[mid].sort(key=lambda r: r["month"])
            mem["first_month"] = elig[mid][0]["month"]

        # 4. biomarkers: gathered for only some members
        claims_by = defaultdict(list)
        for service, cid, day in svc_claims.get(mid, []):
            claims_by[service].append((cid, day))
        for b in bio:
            who = b["who"]
            if who == "adults40":
                ok = age0 >= 40
            elif who == "adultsF30":
                ok = age0 >= 30 and mem["sex"] == "F"
            elif who == "wellness":
                ok = age0 >= 18
            else:
                ok = bool(mine & set(who.split("|")))
            if not ok or rng.random() >= float(b["share_measured"]):
                continue
            dec = int(b["decimals"])
            shift = sum(float(v) for c, v in lifts(b["condition_shift"]).items() if c in mine) + float(b["deprivation_shift"]) * (dep - 3)
            base = rng.gauss(float(b["mean"]) + shift, float(b["sd"]))
            days = []
            if b["from_service"]:
                days += [(cid, dt.date.fromisoformat(d)) for cid, d in claims_by.get(b["from_service"], [])]
            if float(b["per_year"]):
                for m in months:
                    if rng.random() < float(b["per_year"]) / 12:
                        days.append(("", m + dt.timedelta(rng.randrange(28))))
            if b["value_set"]:   # a one-time categorical result
                days = days[:1]
            for i, (cid, day) in enumerate(sorted(days, key=lambda x: x[1])):
                rid = "BIO%s%s%03d" % (mid[1:], b["biomarker"][:3].upper(), i)
                if b["value_set"]:
                    opts = [o.split(":") for o in b["value_set"].split("|")]
                    value = rng.choices([o[0] for o in opts], [float(o[1]) for o in opts])[0]
                else:
                    v = rng.gauss(base, float(b["within_sd"]))
                    if b["scale"] == "log10":
                        v = 10 ** v
                    v = min(float(b["hi"]), max(float(b["lo"]), v))
                    value = ("%." + str(dec) + "f") % v
                    if b["attr"] == "hba1c_pct" and rng.random() < plants.get("unit_mix", 0):   # IFCC mmol/mol sent as %
                        value = H.hold("fact_biomarker", rid, "value", "%.0f" % ((v - 2.15) * 10.929), "HOLD-UNIT",
                                       "an HbA1c reading sent in mmol/mol instead of percent (planted on purpose)")
                out_bio.append({"reading_id": rid, "member_id": mid, "biomarker": b["biomarker"], "taken_on": day.isoformat(),
                                "value": value, "unit": b["unit"], "source": b["source"], "claim_id": cid})
        mem["conditions"] = len(mine & (set(base_conds) | {c["condition"] for c in rare}))

    C.close()
    R.close()
    # rewrite and add tables
    exlib.write(T("fact_eligibility"), elig_cols, [r for m in members for r in elig[m["member_id"]]])
    with open(T("fact_member_condition"), "a", newline="", encoding="utf-8") as f:
        w = csv.writer(f, lineterminator="\n")
        for r in out_cond:
            w.writerow([r["member_condition"], r["member_id"], r["condition"], r["icd10"], r["first_seen"]])
    exlib.write(T("dim_member"), list(members[0]), members)
    exlib.write(T("dim_condition"), ["condition", "label", "icd10", "dx_label", "drug_class", "tier"],
                [dict(c, tier="common") for c in base_conds.values()] + rare)
    dx = rd(T("dim_dx"))
    have = {d["icd10"] for d in dx}
    extra = [(c["icd10"], c["dx_label"]) for c in rare + sits] + [
        ("O80", "Encounter for full-term uncomplicated delivery"), ("Z51.5", "Encounter for palliative care"),
        ("Z99.2", "Dependence on renal dialysis"), ("G35.A", "Relapsing-remitting multiple sclerosis")]
    for code, label in extra:
        if code not in have:
            dx.append({"icd10": code, "label": label})
            have.add(code)
    exlib.write(T("dim_dx"), ["icd10", "label"], dx)
    exlib.write(T("fact_member_situation"), ["member_situation", "member_id", "situation", "icd10", "kind", "start_date", "end_date"], out_sit)
    exlib.write(T("fact_eligibility_status"), ["episode_id", "member_id", "status", "attr", "value", "start_month", "end_month",
                                                "learned_on", "complex"], out_status)
    exlib.write(T("fact_biomarker"), ["reading_id", "member_id", "biomarker", "taken_on", "value", "unit", "source", "claim_id"], out_bio)
    exlib.write(T("dim_biomarker"), ["biomarker", "label", "attr", "unit", "source", "ref_lo", "ref_hi", "watch_above", "watch_below",
                                     "sensitivity", "about"], bio)
    exlib.write(T("dim_situation"), ["situation", "label", "icd10", "dx_label", "kind", "about"], sits)
    exlib.write(T("dim_eligibility_status"), ["status", "label", "attr", "value", "default", "complex", "about"], elig_rows)
    holds = argv[argv.index("--holds") + 1] if "--holds" in argv else os.path.join(HERE, "holds.csv")
    if H.rows:
        with open(holds, "a", newline="", encoding="utf-8") as f:
            w = csv.writer(f, lineterminator="\n")
            for r in H.rows:
                w.writerow([r[c] for c in exlib.HOLD_COLS])
    print("enrich: %d rare conditions, %d situations, %d eligibility episodes, %d biomarker readings, %d claim lines, %d fills, %d holds"
          % (len(out_cond), len(out_sit), len(out_status), len(out_bio), n["claims"], n["fills"], len(H.rows)))


if __name__ == "__main__":
    main(sys.argv[1:])
