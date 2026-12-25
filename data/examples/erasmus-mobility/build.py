#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
# DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
"""Erasmus+ youth mobility: raw -> tables/ + holds.csv. Run: python build.py   (standard library only)

164,635 published rows of Erasmus+ youth-meeting mobilities (key action KA347), academic years 2014-15 to 2019-20,
from the European Commission's open data portal by way of TidyTuesday 2022-03-08. Each row is one group of
participants travelling from a sending organisation to a receiving one."""
import hashlib
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
import exlib  # noqa: E402

RAW = os.path.join(HERE, "raw", "erasmus-fetched-2026-12-05.csv.gz")
SHA = "e510b449529e9d85378d1ba3456489848351331b61e3bc76c5531961df9f29d4"
COUNTRY = {"AL": "Albania", "AM": "Armenia", "AT": "Austria", "AZ": "Azerbaijan", "BA": "Bosnia and Herzegovina", "BE": "Belgium",
           "BG": "Bulgaria", "BY": "Belarus", "CY": "Cyprus", "CZ": "Czechia", "DE": "Germany", "DK": "Denmark", "DZ": "Algeria",
           "EE": "Estonia", "EG": "Egypt", "EL": "Greece", "ES": "Spain", "FI": "Finland", "FR": "France", "GE": "Georgia",
           "HR": "Croatia", "HU": "Hungary", "IE": "Ireland", "IL": "Israel", "IS": "Iceland", "IT": "Italy", "JO": "Jordan",
           "LB": "Lebanon", "LI": "Liechtenstein", "LT": "Lithuania", "LU": "Luxembourg", "LV": "Latvia", "MA": "Morocco",
           "MD": "Moldova", "ME": "Montenegro", "MK": "North Macedonia", "MT": "Malta", "NL": "Netherlands", "NO": "Norway",
           "PL": "Poland", "PS": "Palestine", "PT": "Portugal", "RO": "Romania", "RS": "Serbia", "RU": "Russia", "SE": "Sweden",
           "SI": "Slovenia", "SK": "Slovakia", "TG": "Togo", "TN": "Tunisia", "TR": "Türkiye", "UA": "Ukraine",
           "UK": "United Kingdom", "XK": "Kosovo"}
EU28 = set("AT BE BG CY CZ DE DK EE EL ES FI FR HR HU IE IT LT LU LV MT NL PL PT RO SE SI SK UK".split())
REGION = {**{c: "EU member (then)" for c in EU28}, **{c: "Programme country outside the EU" for c in ("IS", "LI", "NO", "MK", "TR", "RS")}}


EMAIL = re.compile(r"[\w.+-]+@[\w-]+\.[\w.]+")


def org_id(country, city, name):
    return "O" + hashlib.sha1(("%s|%s|%s" % (country, city.strip().upper(), name.strip().upper())).encode()).hexdigest()[:10]


def main():
    raw = exlib.read_raw(RAW, SHA)
    H = exlib.Holds()
    fact, orgs, projects, flows = [], {}, {}, {}
    for i, r in enumerate(raw, start=1):
        key = "M%06d" % i
        ids = []
        for side in ("sending", "receiving"):
            cc, city, name = r[side + "_country_code"], r[side + "_city"].strip(), r[side + "_organization"].strip()
            oid = org_id(cc, city, name)
            code = r["%s_organisation_erasmus_code" % side]
            if oid not in orgs:
                if EMAIL.search(city):  # a source row put a person's email address in the city field
                    city = H.hold("dim_organisation", oid, "city", "(email address, not copied)", "HOLD-PERSONAL",
                                  "the source's city field held a person's email address")
                orgs[oid] = {"org_id": oid, "name": name, "erasmus_code": "" if code in ("-", "") else code, "city": city,
                             "country_code": cc, "sent": 0, "received": 0}
            orgs[oid]["sent" if side == "sending" else "received"] += int(r["participants"])
            ids.append(oid)
        age = r["participant_age"]
        if not 5 <= int(age) <= 90:
            age = H.hold("fact_mobility", key, "age", age, "HOLD-RANGE", "participant age outside 5 to 90")
        pref = r["project_reference"]
        p = pref.split("-")
        if pref not in projects:
            projects[pref] = {"project_id": pref, "call_year": p[0], "round": p[1], "national_agency": p[2],
                              "agency_country": p[2][:2], "key_action": p[3]}
        s, rc = r["sending_country_code"], r["receiving_country_code"]
        fact.append({"mobility_id": key, "project_id": pref, "academic_year": r["academic_year"],
                     "start_month": r["mobility_start_month"], "end_month": r["mobility_end_month"],
                     "duration_days": r["mobility_duration"], "activity": r["activity_mob"], "nationality": "" if r["participant_nationality"] == "-" else r["participant_nationality"],
                     "gender": r["participant_gender"], "special_needs": r["special_needs"],
                     "fewer_opportunities": r["fewer_opportunities"], "age": age, "sending_org_id": ids[0],
                     "receiving_org_id": ids[1], "sending_country": s, "receiving_country": rc,
                     "is_transnational": int(s != rc), "participants": r["participants"]})
        f = flows.setdefault((r["academic_year"], s, rc), [0, 0])
        f[0] += 1
        f[1] += int(r["participants"])
    T = os.path.join(HERE, "tables")
    exlib.write(os.path.join(T, "fact_mobility.csv"), list(fact[0]), fact)
    exlib.write(os.path.join(T, "dim_organisation.csv"), ["org_id", "name", "erasmus_code", "city", "country_code", "sent", "received"],
                sorted(orgs.values(), key=lambda o: o["org_id"]))
    exlib.write(os.path.join(T, "dim_project.csv"), ["project_id", "call_year", "round", "national_agency", "agency_country", "key_action"],
                sorted(projects.values(), key=lambda o: o["project_id"]))
    used = sorted({c for (_, a, b) in flows for c in (a, b)} | {r["nationality"] for r in fact if r["nationality"]})
    exlib.write(os.path.join(T, "dim_country.csv"), ["country_code", "name", "group"],
                [[c, COUNTRY.get(c, ""), REGION.get(c, "Partner country")] for c in used])
    exlib.write(os.path.join(T, "flow_country_year.csv"), ["flow_id", "academic_year", "sending_country", "receiving_country", "mobilities", "participants"],
                [["%s:%s>%s" % k, k[0], k[1], k[2], v[0], v[1]] for k, v in sorted(flows.items())])
    exlib.write(os.path.join(HERE, "holds.csv"), exlib.HOLD_COLS, H.rows)
    print("%d mobilities, %d organisations, %d projects, %d country flows, %d holds" % (len(fact), len(orgs), len(projects), len(flows), len(H.rows)))


if __name__ == "__main__":
    main()
