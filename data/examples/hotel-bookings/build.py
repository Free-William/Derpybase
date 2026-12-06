#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
# DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
"""Hotel bookings: raw -> tables/ + semantic/ + holds.csv. Run: python build.py   (standard library only)

119,390 real bookings at two hotels in Portugal (2015-07 to 2017-08), anonymised by the authors. CC BY 4.0:
Antonio, Almeida and Nunes (2019), Hotel booking demand datasets, Data in Brief 22, 41-49."""
import calendar
import datetime as dt
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
import exlib  # noqa: E402

RAW = os.path.join(HERE, "raw", "hotels-fetched-2026-12-05.csv.gz")
SHA = "7c2ae42a7353905ea136e5c2287f17c92c5435826598bfbb8491c6f0c7b1fc06"
MONTH = {m: i for i, m in enumerate(calendar.month_name) if m}
HOTELS = {"Resort Hotel": ("H1", "Resort hotel", "Algarve (resort region)"), "City Hotel": ("H2", "City hotel", "Lisbon (city)")}
MEALS = {"BB": "Bed and breakfast", "HB": "Half board (breakfast and one other meal)", "FB": "Full board",
         "SC": "No meal package", "Undefined": "No meal package (the authors: Undefined and SC mean the same)"}
SEGMENTS = {"Online TA": "Online travel agent", "Offline TA/TO": "Offline travel agent or tour operator", "Groups": "Groups",
            "Direct": "Direct", "Corporate": "Corporate", "Complementary": "Complimentary stay", "Aviation": "Aviation crew",
            "Undefined": "Not recorded"}
CHANNELS = {"TA/TO": "Travel agent or tour operator", "Direct": "Direct", "Corporate": "Corporate",
            "GDS": "Global distribution system"}
SEASON = {12: "Winter", 1: "Winter", 2: "Winter", 3: "Spring", 4: "Spring", 5: "Spring", 6: "Summer", 7: "Summer",
          8: "Summer", 9: "Autumn", 10: "Autumn", 11: "Autumn"}


def main():
    raw = exlib.read_raw(RAW, SHA)
    H = exlib.Holds()
    fact, dates, countries = [], set(), {}
    for i, r in enumerate(raw, start=1):
        key = "B%06d" % i
        d = dt.date(int(r["arrival_date_year"]), MONTH[r["arrival_date_month"]], int(r["arrival_date_day_of_month"]))
        dates.add(d)
        nights = int(r["stays_in_weekend_nights"]) + int(r["stays_in_week_nights"])
        adr = float(r["adr"])
        children = r["children"]
        if children == "NA":
            children = H.hold("fact_booking", key, "children", "NA", "HOLD-BLANK", "children not recorded in the source")
        if adr < 0:
            adr_v = H.hold("fact_booking", key, "adr", r["adr"], "HOLD-RANGE", "a negative average daily rate")
        elif adr > 1000:
            adr_v = H.hold("fact_booking", key, "adr", r["adr"], "HOLD-RANGE", "over 1000 a night, far outside every other booking (next highest 510)")
        else:
            adr_v = r["adr"]
        guests = int(r["adults"]) + int(children or 0) + int(r["babies"])
        if guests == 0:
            H.hold("fact_booking", key, "adults", r["adults"], "HOLD-NO-GUESTS", "a booking with no adults, children or babies")
        chan = r["distribution_channel"]
        if chan == "Undefined":
            chan = H.hold("fact_booking", key, "distribution_channel", chan, "HOLD-UNKNOWN-CODE", "channel recorded as Undefined")
        seg = r["market_segment"]
        if seg == "Undefined":
            seg = H.hold("fact_booking", key, "market_segment", seg, "HOLD-UNKNOWN-CODE", "segment recorded as Undefined")
        cc = "" if r["country"] == "NULL" else r["country"]
        if cc:
            countries[cc] = countries.get(cc, 0) + 1
        fact.append({
            "booking_id": key, "hotel_id": HOTELS[r["hotel"]][0], "arrival_date": d.isoformat(),
            "lead_time_days": r["lead_time"], "weekend_nights": r["stays_in_weekend_nights"], "week_nights": r["stays_in_week_nights"],
            "nights": nights, "adults": r["adults"], "children": children, "babies": r["babies"], "meal_code": r["meal"],
            "country_code": cc, "market_segment": seg, "distribution_channel": chan, "is_repeated_guest": r["is_repeated_guest"],
            "previous_cancellations": r["previous_cancellations"], "previous_stays": r["previous_bookings_not_canceled"],
            "reserved_room_type": r["reserved_room_type"], "assigned_room_type": r["assigned_room_type"],
            "room_changed": int(r["reserved_room_type"] != r["assigned_room_type"]), "booking_changes": r["booking_changes"],
            "deposit_type": r["deposit_type"], "agent_id": "" if r["agent"] == "NULL" else "A" + r["agent"].zfill(3),
            "company_id": "" if r["company"] == "NULL" else "C" + r["company"].zfill(3),
            "days_on_waiting_list": r["days_in_waiting_list"], "customer_type": r["customer_type"], "adr_eur": adr_v,
            "parking_spaces": r["required_car_parking_spaces"], "special_requests": r["total_of_special_requests"],
            "is_canceled": r["is_canceled"], "reservation_status": r["reservation_status"],
            "status_date": r["reservation_status_date"]})
    T = os.path.join(HERE, "tables")
    cols = list(fact[0])
    exlib.write(os.path.join(T, "fact_booking.csv"), cols, fact)
    exlib.write(os.path.join(T, "dim_hotel.csv"), ["hotel_id", "name", "region", "source_name"],
                [[v[0], v[1], v[2], k] for k, v in HOTELS.items()])
    exlib.write(os.path.join(T, "dim_meal.csv"), ["meal_code", "meaning"], sorted(MEALS.items()))
    exlib.write(os.path.join(T, "dim_market_segment.csv"), ["market_segment", "meaning"], sorted(SEGMENTS.items()))
    exlib.write(os.path.join(T, "dim_channel.csv"), ["distribution_channel", "meaning"], sorted(CHANNELS.items()))
    exlib.write(os.path.join(T, "dim_country.csv"), ["country_code", "bookings"], sorted(countries.items()))
    for r in fact:   # the calendar covers both date roles, so status days join too
        dates.add(dt.date.fromisoformat(r["status_date"]))
    lo, hi = min(dates), max(dates)
    cal = []
    d = lo
    while d <= hi:
        cal.append([d.isoformat(), d.year, "%d-Q%d" % (d.year, (d.month - 1) // 3 + 1), "%d-%02d" % (d.year, d.month),
                    "%d-W%02d" % d.isocalendar()[:2], d.strftime("%A"), int(d.weekday() >= 5), SEASON[d.month]])
        d += dt.timedelta(1)
    exlib.write(os.path.join(T, "dim_date.csv"), ["date", "year", "quarter", "month", "iso_week", "weekday", "is_weekend", "season"], cal)
    exlib.write(os.path.join(HERE, "holds.csv"), exlib.HOLD_COLS, H.rows)
    print("%d bookings, %d days, %d countries, %d holds" % (len(fact), len(cal), len(countries), len(H.rows)))


if __name__ == "__main__":
    main()
