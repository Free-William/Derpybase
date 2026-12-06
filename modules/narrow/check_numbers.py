#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
# DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
"""An independent witness for the workbook's numbers: straight from the raw CSV, no coded columns, no engine.

    python3 modules/narrow/check_numbers.py   -> modules/narrow/data/expected.json (read by test_engine.js)

Each case is a key set written as a plain Python predicate over the raw row, plus optional star filters. For each it
writes the key count, the first keys, and the star's measures as measures.csv in data/examples/hotel-bookings
defines them. test_engine.js runs the same cases through the engine on the coded columns and must match exactly
(counts) or to the cent (money). The held-value case is also checked against data/examples/hotel-bookings/holds.csv,
which a different script wrote.
"""
import csv
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, os.path.join(ROOT, "data", "examples"))
import exlib  # noqa: E402
from build_data import RAW_REL, SHA  # noqa: E402


def i(r, f):
    return int(r[f])


def adr_ok(r):
    return 0 <= float(r["adr"]) <= 1000


CASES = [
    ("every booking", [], lambda r: True, {}),
    ("non-refundable", [{"op": "and", "attr": "deposit_type", "values": ["Non Refund"]}],
     lambda r: r["deposit_type"] == "Non Refund", {}),
    ("non-refundable, city hotel only", [{"op": "and", "attr": "deposit_type", "values": ["Non Refund"]}],
     lambda r: r["deposit_type"] == "Non Refund" and r["hotel"] == "City Hotel", {"hotel": "City hotel"}),
    ("families who drove", [{"op": "and", "attr": "children", "values": ["1+"]}, {"op": "or", "attr": "babies", "values": ["1+"]},
                            {"op": "and", "attr": "parking", "values": ["1", "2+"]}],
     lambda r: ((r["children"] != "NA" and i(r, "children") >= 1) or i(r, "babies") >= 1) and i(r, "required_car_parking_spaces") >= 1, {}),
    ("waited then came", [{"op": "and", "attr": "waiting_list", "values": ["1-30 days", "31-90 days", "91+ days"]},
                          {"op": "and", "attr": "status", "values": ["Check-Out"]}],
     lambda r: i(r, "days_in_waiting_list") > 0 and r["reservation_status"] == "Check-Out", {}),
    ("loyal and particular", [{"op": "and", "attr": "repeated_guest", "values": ["yes"]},
                              {"op": "and", "attr": "special_requests", "values": ["2", "3+"]}],
     lambda r: r["is_repeated_guest"] == "1" and i(r, "total_of_special_requests") >= 2, {}),
    ("without an agency, and not Portuguese, Aug 2016", [{"op": "not", "attr": "agent", "values": ["(no agency)"]},
                                                          {"op": "not", "attr": "country", "values": ["PRT"]}],
     lambda r: r["agent"] != "NULL" and r["country"] != "PRT" and r["arrival_date_year"] == "2016" and r["arrival_date_month"] == "August",
     {"arrival_month": "2016-08"}),
    ("long lead or room changed, kept", [{"op": "and", "attr": "lead_band", "values": ["181-365 days", "over a year"]},
                                         {"op": "or", "attr": "room_changed", "values": ["yes"]}],
     lambda r: (i(r, "lead_time") >= 181 or r["reserved_room_type"] != r["assigned_room_type"]) and r["is_canceled"] == "0",
     {"canceled": "Kept"}),
    ("any held value", [{"op": "and", "attr": "held", "values": ["ADR out of range", "No guests", "Children not recorded",
                                                                 "Channel undefined", "Segment undefined"]}],
     lambda r: not adr_ok(r) or (i(r, "adults") + (0 if r["children"] == "NA" else i(r, "children")) + i(r, "babies")) == 0
     or r["children"] == "NA" or r["distribution_channel"] == "Undefined" or r["market_segment"] == "Undefined", {}),
]


def measures(rows):
    b = canc = nights = guests = lead = 0
    rev = 0  # in cents x nights, exact integers
    rev_nights = 0
    for r in rows:
        b += 1
        lead += i(r, "lead_time")
        if r["is_canceled"] == "1":
            canc += 1
            continue
        n = i(r, "stays_in_weekend_nights") + i(r, "stays_in_week_nights")
        nights += n
        guests += i(r, "adults") + (0 if r["children"] == "NA" else i(r, "children")) + i(r, "babies")
        if adr_ok(r):
            rev += int(round(float(r["adr"]) * 100)) * n
            rev_nights += n
    return {"bookings": b, "cancellations": canc, "room_nights": nights, "guests": guests, "lead_sum": lead,
            "revenue_cents": rev, "adr_nights": rev_nights}


def main():
    raw = exlib.read_raw(os.path.join(ROOT, RAW_REL), SHA)
    out = []
    for name, conds, pred, filters in CASES:
        keys = [k for k, r in enumerate(raw) if pred(r)]
        out.append({"name": name, "conds": conds, "filters": filters, "size": len(keys), "first": keys[:5],
                    "measures": measures([raw[k] for k in keys])})
    holds = list(csv.DictReader(open(os.path.join(ROOT, "data/examples/hotel-bookings/holds.csv"), encoding="utf-8")))
    held_keys = sorted({int(h["key"][1:]) - 1 for h in holds})
    p = os.path.join(HERE, "data", "expected.json")
    with open(p, "w", encoding="utf-8") as f:
        json.dump({"raw_sha256": SHA, "cases": out, "holds_csv_keys": len(held_keys), "holds_csv_rows": len(holds)}, f, indent=1)
    for c in out:
        print("%-48s %7d" % (c["name"], c["size"]))
    print("holds.csv: %d rows, %d keys" % (len(holds), len(held_keys)))




# ---------------------------------------------------------------------------------------------------------------
# The synthetic claims set: the same idea, from gen_claims.py's plain CSVs (members.csv, claims.csv), not its coded
# columns. Key sets are predicates over the member row, star filters apply to claims (month, setting, specialty) and
# to the member dimension (payer, age band); member months come from each member's coverage span.
def flags(m, f):
    return set(m[f].split("|")) if m[f] else set()


CLAIM_CASES = [
    ("every member", [], lambda m: True, {}),
    ("care management enrolled, high or very high risk",
     [{"op": "and", "attr": "care_mgmt", "values": ["enrolled"]}, {"op": "and", "attr": "risk_band", "values": ["high", "very high"]}],
     lambda m: m["care_mgmt"] == "enrolled" and m["risk_band"] in ("high", "very high"), {}),
    ("CHF or COPD, without care management, ER only",
     [{"op": "and", "attr": "conditions", "values": ["CHF"]}, {"op": "or", "attr": "conditions", "values": ["COPD"]},
      {"op": "not", "attr": "care_mgmt", "values": ["enrolled"]}],
     lambda m: ({"CHF", "COPD"} & flags(m, "conditions")) and m["care_mgmt"] != "enrolled", {"setting": "ER"}),
    ("diabetes with A1c over 9 or not recorded, Heronwood, 2025-03",
     [{"op": "and", "attr": "a1c", "values": ["over 9", "(not recorded)"]}],
     lambda m: m["a1c"] in ("over 9", "(not recorded)"), {"payer": "Heronwood Advantage", "month": "2025-03"}),
    ("transportation barrier, not on the portal, 65-74",
     [{"op": "and", "attr": "sdoh", "values": ["Transportation barrier"]}, {"op": "not", "attr": "portal", "values": ["yes"]}],
     lambda m: "Transportation barrier" in flags(m, "sdoh") and m["portal"] != "yes", {"age_band": "65-74"}),
    ("not attributed to a PCP, cardiology",
     [{"op": "and", "attr": "pcp_group", "values": ["(no PCP attributed)"]}],
     lambda m: m["pcp_group"] == "(no PCP attributed)", {"specialty": "Cardiology"}),
]


def claim_measures(members, claims, keyset, filters):
    months = ["%d-%02d" % (2024 + k // 12, k % 12 + 1) for k in range(18)]
    fm = filters.get("month")
    ok = {m["member_id"] for m in members if m["member_id"] in keyset
          and all(m[d] == filters[d] for d in ("payer", "age_band") if d in filters)}
    mm = members_n = 0
    for m in members:
        if m["member_id"] not in ok:
            continue
        s, e = months.index(m["start_month"]), months.index(m["end_month"])
        if fm is None:
            mm += e - s + 1
            members_n += 1
        elif s <= months.index(fm) <= e:
            mm += 1
            members_n += 1
    paid = n = er = ip = 0
    claimants = set()
    for c in claims:
        if c["member_id"] not in ok or any(c[d] != filters[d] for d in ("month", "setting", "specialty") if d in filters):
            continue
        n += 1
        paid += int(c["paid"])
        claimants.add(c["member_id"])
        er += c["setting"] == "ER"
        ip += c["setting"] == "Inpatient"
    return {"members": members_n, "member_months": mm, "claims": n, "paid": paid, "er": er, "ip": ip, "claimants": len(claimants)}


def claim_groups(members, claims, keyset, filters):
    """Per value of each star dim: paid, claims and member months, the dim's own filter dropped (as a tile shows it).
    Member months: month tile = members covering that month; payer / age band tile = that group's member months under
    the month filter; setting / specialty tile = every member month (they don't change who is covered)."""
    months = ["%d-%02d" % (2024 + k // 12, k % 12 + 1) for k in range(18)]
    out = {}
    for d in ("month", "setting", "specialty", "payer", "age_band"):
        f = {k: v for k, v in filters.items() if k != d}
        ok = {m["member_id"]: m for m in members if m["member_id"] in keyset and all(m[x] == f[x] for x in ("payer", "age_band") if x in f)}
        g = {}
        for c in claims:
            if c["member_id"] not in ok or any(c[x] != f[x] for x in ("month", "setting", "specialty") if x in f):
                continue
            v = c[d] if d in ("month", "setting", "specialty") else ok[c["member_id"]][d]
            r = g.setdefault(v, {"paid": 0, "claims": 0, "mm": 0})
            r["paid"] += int(c["paid"])
            r["claims"] += 1
        fm = f.get("month")
        for m in ok.values():
            s_, e_ = months.index(m["start_month"]), months.index(m["end_month"])
            span = range(s_, e_ + 1) if fm is None else [months.index(fm)] if s_ <= months.index(fm) <= e_ else []
            if d == "month":
                for k in span:
                    g.setdefault(months[k], {"paid": 0, "claims": 0, "mm": 0})["mm"] += 1
            elif d in ("payer", "age_band"):
                g.setdefault(m[d], {"paid": 0, "claims": 0, "mm": 0})["mm"] += len(span)
        if d in ("setting", "specialty"):
            total = sum(len(range(months.index(m["start_month"]), months.index(m["end_month"]) + 1)) if fm is None else
                        int(months.index(m["start_month"]) <= months.index(fm) <= months.index(m["end_month"])) for m in ok.values())
            for r in g.values():
                r["mm"] = total
        out[d] = g
    return out


def main_claims():
    d = os.path.join(HERE, "data", "claims_raw")
    members = list(csv.DictReader(open(os.path.join(d, "members.csv"), encoding="utf-8")))
    claims = list(csv.DictReader(open(os.path.join(d, "claims.csv"), encoding="utf-8")))
    out = []
    for name, conds, pred, filters in CLAIM_CASES:
        keyset = {m["member_id"] for m in members if pred(m)}
        out.append({"name": name, "conds": conds, "filters": filters, "size": len(keyset),
                    "first": sorted(int(k[1:]) - 1 for k in keyset)[:5], "measures": claim_measures(members, claims, keyset, filters),
                    "groups": claim_groups(members, claims, keyset, filters)})
    with open(os.path.join(HERE, "data", "expected_claims.json"), "w", encoding="utf-8") as f:
        json.dump({"members": len(members), "claims": len(claims), "cases": out}, f, indent=1)
    for c in out:
        print("%-60s %6d members, %7d claims" % (c["name"], c["size"], c["measures"]["claims"]))


if __name__ == "__main__":
    main()
    main_claims()
