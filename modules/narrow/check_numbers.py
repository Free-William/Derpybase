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


if __name__ == "__main__":
    main()
