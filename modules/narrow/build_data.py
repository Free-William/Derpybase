#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
# DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
"""Narrow, then explore: build the workbook's data from the hotel bookings raw file.

    python3 modules/narrow/build_data.py            -> modules/narrow/data/hotels.json
    python3 modules/narrow/build.py                 -> modules/narrow/narrow.html (data inlined)

The raw file is data/examples/hotel-bookings/raw/hotels-fetched-2026-12-05.csv.gz (119,390 real bookings at two
hotels in Portugal, CC BY 4.0, Antonio, Almeida and Nunes 2019). Its sha256 is checked before anything is read.

One key per booking (B000001.. in file order, the same keys as data/examples/hotel-bookings). Every attribute is a
coded column over the keys: the page turns those columns into the tall side (key, attribute, value) and its
attribute -> value -> keys index, and reads the star's measures from the same keys. Each attribute says whether it
is in the star (`star: true`) or only on the tall side. Holds follow data/examples/hotel-bookings/build.py exactly:
a held value is not guessed, it is a value of the metadata attribute `held`, and the measure leaves it out.

Standard library only. Deterministic: the same raw file gives the same bytes.
"""
import base64
import calendar
import datetime as dt
import gzip
import hashlib
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, os.path.join(ROOT, "data", "examples"))
import exlib  # noqa: E402

RAW_REL = "data/examples/hotel-bookings/raw/hotels-fetched-2026-12-05.csv.gz"
SHA = "7c2ae42a7353905ea136e5c2287f17c92c5435826598bfbb8491c6f0c7b1fc06"
MONTH = {m: i for i, m in enumerate(calendar.month_name) if m}
DAY0 = dt.date(2015, 7, 1)
HELD_ADR = 65535


def band(v, edges):
    """edges: [(label, lo, hi_inclusive_or_None)]"""
    for label, lo, hi in edges:
        if v >= lo and (hi is None or v <= hi):
            return label
    raise ValueError(v)


# The tall side's attributes, in the order the picker lists them. star = the attribute is a column in the typical
# star (fact_booking plus its dimensions, as a booking dashboard would keep it). Everything else lives on the tall
# side only: still one row per (key, attribute, value), still filterable, just never made it into the star.
ATTRS = [
    # id, label, star, source field(s), meaning
    ("hotel", "Hotel", True, "hotel", "Which of the two hotels"),
    ("arrival_month", "Arrival month", True, "arrival_date_year + arrival_date_month", "Month the guests were due"),
    ("market_segment", "Market segment", True, "market_segment", "Market segment"),
    ("distribution_channel", "Channel", True, "distribution_channel", "How the booking reached the hotel"),
    ("country", "Guest country", True, "country", "Guest's country of origin (ISO 3166-1 alpha-3)"),
    ("canceled", "Canceled", True, "is_canceled", "The booking was canceled before arrival"),
    ("deposit_type", "Deposit", False, "deposit_type", "Deposit taken"),
    ("customer_type", "Customer type", False, "customer_type", "Kind of booking"),
    ("agent", "Travel agency", False, "agent", "Agency that made the booking (anonymised ID)"),
    ("company", "Paying company", False, "company", "Company or entity that pays (anonymised ID)"),
    ("lead_band", "Lead time", False, "lead_time", "Days between booking and arrival, banded"),
    ("stay_band", "Nights booked", False, "stays_in_weekend_nights + stays_in_week_nights", "Nights booked, banded"),
    ("special_requests", "Special requests", False, "total_of_special_requests", "Twin bed, high floor and so on"),
    ("parking", "Parking spaces", False, "required_car_parking_spaces", "Car parking spaces asked for"),
    ("booking_changes", "Booking changes", False, "booking_changes", "Changes before arrival or cancellation"),
    ("waiting_list", "Waiting list", False, "days_in_waiting_list", "Days on the waiting list, banded"),
    ("repeated_guest", "Repeat guest", False, "is_repeated_guest", "The guest had stayed before"),
    ("prev_cancels", "Earlier cancellations", False, "previous_cancellations", "The guest's earlier canceled bookings"),
    ("prev_stays", "Earlier stays", False, "previous_bookings_not_canceled", "The guest's earlier kept bookings"),
    ("room_changed", "Room changed", False, "reserved_room_type != assigned_room_type", "Room given differs from the one booked"),
    ("reserved_room", "Room booked", False, "reserved_room_type", "Room type booked (codes anonymised by the authors)"),
    ("meal", "Meal package", False, "meal", "Meal package (the authors: Undefined and SC mean the same)"),
    ("adults", "Adults", False, "adults", "Adults on the booking"),
    ("children", "Children", False, "children", "Children on the booking"),
    ("babies", "Babies", False, "babies", "Babies on the booking"),
    ("status", "Last status", False, "reservation_status", "Check-Out, Canceled or No-Show"),
    ("held", "Held (metadata)", False, "(holds.csv)", "Values the gate held instead of guessing; a booking can carry several"),
]
FLAGS = {"held"}   # multi-valued: a bit per value
HOLD_VALUES = ["ADR out of range", "No guests", "Children not recorded", "Channel undefined", "Segment undefined"]


def hold_codes(r):
    """Same tests, same order, as data/examples/hotel-bookings/build.py."""
    out = []
    adr = float(r["adr"])
    if adr < 0 or adr > 1000:
        out.append("ADR out of range")
    children = 0 if r["children"] == "NA" else int(r["children"])
    if int(r["adults"]) + children + int(r["babies"]) == 0:
        out.append("No guests")
    if r["children"] == "NA":
        out.append("Children not recorded")
    if r["distribution_channel"] == "Undefined":
        out.append("Channel undefined")
    if r["market_segment"] == "Undefined":
        out.append("Segment undefined")
    return out


def value_of(a, r):
    nights = int(r["stays_in_weekend_nights"]) + int(r["stays_in_week_nights"])
    if a == "hotel":
        return {"Resort Hotel": "Resort hotel", "City Hotel": "City hotel"}[r["hotel"]]
    if a == "arrival_month":
        return "%s-%02d" % (r["arrival_date_year"], MONTH[r["arrival_date_month"]])
    if a in ("market_segment", "distribution_channel"):
        return "(held: Undefined)" if r[a] == "Undefined" else r[a]
    if a == "country":
        return "(not recorded)" if r["country"] == "NULL" else r["country"]
    if a == "canceled":
        return "Canceled" if r["is_canceled"] == "1" else "Kept"
    if a in ("deposit_type", "customer_type"):
        return r[a]
    if a == "agent":
        return "(no agency)" if r["agent"] == "NULL" else "Agency " + r["agent"].zfill(3)
    if a == "company":
        return "(no company)" if r["company"] == "NULL" else "Company " + r["company"].zfill(3)
    if a == "lead_band":
        return band(int(r["lead_time"]), [("0-7 days", 0, 7), ("8-30 days", 8, 30), ("31-90 days", 31, 90),
                                          ("91-180 days", 91, 180), ("181-365 days", 181, 365), ("over a year", 366, None)])
    if a == "stay_band":
        return band(nights, [("0 nights", 0, 0), ("1 night", 1, 1), ("2-3 nights", 2, 3), ("4-7 nights", 4, 7),
                             ("8+ nights", 8, None)])
    if a == "special_requests":
        return band(int(r["total_of_special_requests"]), [("none", 0, 0), ("1", 1, 1), ("2", 2, 2), ("3+", 3, None)])
    if a == "parking":
        return band(int(r["required_car_parking_spaces"]), [("none", 0, 0), ("1", 1, 1), ("2+", 2, None)])
    if a == "booking_changes":
        return band(int(r["booking_changes"]), [("none", 0, 0), ("1", 1, 1), ("2", 2, 2), ("3+", 3, None)])
    if a == "waiting_list":
        return band(int(r["days_in_waiting_list"]), [("none", 0, 0), ("1-30 days", 1, 30), ("31-90 days", 31, 90),
                                                     ("91+ days", 91, None)])
    if a == "repeated_guest":
        return "yes" if r["is_repeated_guest"] == "1" else "no"
    if a == "prev_cancels":
        return band(int(r["previous_cancellations"]), [("none", 0, 0), ("1", 1, 1), ("2+", 2, None)])
    if a == "prev_stays":
        return band(int(r["previous_bookings_not_canceled"]), [("none", 0, 0), ("1-4", 1, 4), ("5+", 5, None)])
    if a == "room_changed":
        return "yes" if r["reserved_room_type"] != r["assigned_room_type"] else "no"
    if a == "reserved_room":
        return r["reserved_room_type"]
    if a == "meal":
        return r["meal"]
    if a == "adults":
        return band(int(r["adults"]), [("0", 0, 0), ("1", 1, 1), ("2", 2, 2), ("3+", 3, None)])
    if a == "children":
        return "(held: not recorded)" if r["children"] == "NA" else band(int(r["children"]), [("none", 0, 0), ("1+", 1, None)])
    if a == "babies":
        return band(int(r["babies"]), [("none", 0, 0), ("1+", 1, None)])
    if a == "status":
        return r["reservation_status"]
    raise KeyError(a)


ORDERED = {  # natural value orders; others sort by count (most first)
    "lead_band": ["0-7 days", "8-30 days", "31-90 days", "91-180 days", "181-365 days", "over a year"],
    "stay_band": ["0 nights", "1 night", "2-3 nights", "4-7 nights", "8+ nights"],
    "special_requests": ["none", "1", "2", "3+"], "parking": ["none", "1", "2+"],
    "booking_changes": ["none", "1", "2", "3+"], "waiting_list": ["none", "1-30 days", "31-90 days", "91+ days"],
    "repeated_guest": ["no", "yes"], "prev_cancels": ["none", "1", "2+"], "prev_stays": ["none", "1-4", "5+"],
    "room_changed": ["no", "yes"], "adults": ["0", "1", "2", "3+"], "babies": ["none", "1+"],
    "children": ["none", "1+", "(held: not recorded)"], "canceled": ["Kept", "Canceled"],
}


def build():
    raw_path = os.path.join(ROOT, RAW_REL)
    rows = exlib.read_raw(raw_path, SHA)
    n = len(rows)
    attrs, blob = [], bytearray()
    for aid, label, star, src, meaning in ATTRS:
        if aid in FLAGS:
            col = bytearray(n)
            for i, r in enumerate(rows):
                for h in hold_codes(r):
                    col[i] |= 1 << HOLD_VALUES.index(h)
            values, width = HOLD_VALUES, 1
        else:
            vals = [value_of(aid, r) for r in rows]
            counts = {}
            for v in vals:
                counts[v] = counts.get(v, 0) + 1
            if aid in ORDERED:
                values = [v for v in ORDERED[aid] if v in counts]
                assert set(values) == set(counts), (aid, set(counts) - set(values))
            elif aid == "arrival_month":
                values = sorted(counts)
            else:
                values = sorted(counts, key=lambda v: (-counts[v], v))
            pos = {v: j for j, v in enumerate(values)}
            width = 1 if len(values) <= 255 else 2
            col = bytearray(n * width)
            for i, v in enumerate(vals):
                c = pos[v]
                if width == 1:
                    col[i] = c
                else:
                    col[2 * i], col[2 * i + 1] = c & 255, c >> 8
        attrs.append({"id": aid, "label": label, "star": star, "source": src, "meaning": meaning,
                      "kind": "flags" if aid in FLAGS else "code", "values": values, "width": width,
                      "offset": len(blob)})
        blob += col
    # the star's measures, one column each (little-endian)
    meas = []

    def put(mid, label, width, fn, meaning):
        col = bytearray(n * width)
        for i, r in enumerate(rows):
            v = fn(r)
            assert 0 <= v < 256 ** width, (mid, v)
            for b in range(width):
                col[width * i + b] = (v >> (8 * b)) & 255
        meas.append({"id": mid, "label": label, "width": width, "offset": len(blob), "meaning": meaning})
        blob.extend(col)

    def arrival(r):
        return (dt.date(int(r["arrival_date_year"]), MONTH[r["arrival_date_month"]], int(r["arrival_date_day_of_month"])) - DAY0).days

    def adr(r):
        a = float(r["adr"])
        return HELD_ADR if (a < 0 or a > 1000) else int(round(a * 100))

    put("arrival_day", "Arrival day", 2, arrival, "Days since 2015-07-01")
    put("nights", "Nights", 1, lambda r: int(r["stays_in_weekend_nights"]) + int(r["stays_in_week_nights"]), "Nights booked")
    put("adr_cents", "ADR (cents)", 2, adr, "Average daily rate in euro cents; 65535 = held")
    put("guests", "Guests", 1, lambda r: int(r["adults"]) + (0 if r["children"] == "NA" else int(r["children"])) + int(r["babies"]),
        "Adults + children + babies (children not recorded count as 0, as in measures.csv)")
    put("lead", "Lead time", 2, lambda r: int(r["lead_time"]), "Days from booking to arrival")
    put("is_canceled", "Canceled", 1, lambda r: int(r["is_canceled"]), "1 = canceled")
    gz = gzip.compress(bytes(blob), compresslevel=9, mtime=0)
    return {
        "set": {"id": "hotels", "title": "Hotel bookings", "entity": "booking", "entity_plural": "bookings",
                "key_prefix": "B", "rows": n, "raw": RAW_REL, "raw_sha256": SHA,
                "blob_sha256": hashlib.sha256(bytes(blob)).hexdigest(),
                "licence": "CC BY 4.0", "citation": "Antonio N., de Almeida A., Nunes L. (2019). Hotel booking demand datasets. "
                "Data in Brief 22, 41-49. doi:10.1016/j.dib.2018.11.126",
                "where": "Two hotels in Portugal (a resort in the Algarve and a hotel in Lisbon), arrivals 2015-07 to 2017-08",
                "day0": DAY0.isoformat(), "held_adr": HELD_ADR},
        "attrs": attrs, "measures": meas, "blob": base64.b64encode(gz).decode("ascii"),
    }


def main():
    out = build()
    os.makedirs(os.path.join(HERE, "data"), exist_ok=True)
    p = os.path.join(HERE, "data", "hotels.json")
    with open(p, "w", encoding="utf-8") as f:
        json.dump(out, f, separators=(",", ":"), ensure_ascii=False)
    print("%s: %d bookings, %d attributes (%d tall only), blob %d KB gz" % (
        os.path.relpath(p, ROOT), out["set"]["rows"], len(out["attrs"]), sum(not a["star"] for a in out["attrs"]),
        len(out["blob"]) * 3 // 4 // 1024))


if __name__ == "__main__":
    main()
