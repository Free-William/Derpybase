#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
# DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
"""2018 Central Park Squirrel Census: raw -> tables/ + holds.csv. Run: python build.py   (standard library only)

3,023 squirrel sightings by volunteers over 11 days in October 2018, on Central Park's grid of 339 hectares
(the Squirrel Census, published on NYC Open Data, by way of TidyTuesday 2019-10-29)."""
import collections
import datetime as dt
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
import exlib  # noqa: E402

RAW = os.path.join(HERE, "raw", "nyc_squirrels-fetched-2026-12-05.csv.gz")
SHA = "4d1f479e8b778aab6bfc34640def6f23b64928b475c057cbc681262acb3d6d26"
SEEN = ["running", "chasing", "climbing", "eating", "foraging", "kuks", "quaas", "moans", "tail_flags", "tail_twitches",
        "approaches", "indifferent", "runs_from"]


import os as _os, sys as _sys  # Derpish fork (make_fork.py)
_dhome = [_d for _d in (_os.path.join(_os.path.dirname(_os.path.abspath(__file__)), "..", "..", "..", "modules", "derpish", "findings", "fork-repo"), _os.environ.get("DERPISH_FORK_HOME", "")) if _d and _os.path.isfile(_os.path.join(_d, "dfork.py"))]
if _dhome or _os.environ.get("DERPISH_FORK_STRICT"):
    _sys.path.insert(0, _dhome[0] if _dhome else "")
    import dfork as _dfork
else:
    class _dfork:
        said = staticmethod(lambda program, scope: (lambda f: f))
@_dfork.said("na()", "code/fork/data/examples/squirrel-census/build")
def na(v):
    return "" if v == "NA" else v


def main():
    raw = exlib.read_raw(RAW, SHA)
    H = exlib.Holds()
    tags = collections.Counter(r["unique_squirrel_id"] for r in raw)
    fact, hect, sess = [], {}, {}
    for i, r in enumerate(raw, start=1):
        key = "S%04d" % i
        d = dt.datetime.strptime(r["date"], "%m%d%Y").date()
        tag = r["unique_squirrel_id"]
        if tags[tag] > 1:
            tag = H.hold("fact_sighting", key, "squirrel_tag", tag, "HOLD-CONFLICT",
                         "the same tag is on %d sightings with different details" % tags[tag])
        age = na(r["age"])
        if age == "?":
            age = H.hold("fact_sighting", key, "age", "?", "HOLD-UNKNOWN-CODE", "age recorded as ?")
        height = r["above_ground_sighter_measurement"]
        loc = na(r["location"])
        if height == "FALSE":
            height = ""   # the census writes FALSE for a squirrel on the ground: no height, by design
        elif height == "NA":
            height = ""
        h = r["hectare"]
        m = re.match(r"(\d+)([A-I])$", h)
        hect.setdefault(h, {"hectare": h, "grid_row": int(m.group(1)), "grid_column": m.group(2), "sightings": 0})
        hect[h]["sightings"] += 1
        sid = "%s-%s" % (d.isoformat(), r["shift"])
        sess.setdefault(sid, {"session_id": sid, "date": d.isoformat(), "shift": r["shift"], "weekday": d.strftime("%A"), "sightings": 0})
        sess[sid]["sightings"] += 1
        row = {"sighting_id": key, "squirrel_tag": tag, "session_id": sid, "hectare": h,
               "hectare_squirrel_number": r["hectare_squirrel_number"], "lat": r["lat"], "long": r["long"], "age": age,
               "primary_fur": na(r["primary_fur_color"]), "highlight_fur": na(r["highlight_fur_color"]), "location": loc,
               "height_ft": height, "specific_location": na(r["specific_location"]), "color_notes": na(r["color_notes"])}
        for s in SEEN:
            row[s] = "1" if r[s] == "TRUE" else "0"
        row["other_activities"] = na(r["other_activities"])
        row["other_interactions"] = na(r["other_interactions"])
        fact.append(row)
    T = os.path.join(HERE, "tables")
    exlib.write(os.path.join(T, "fact_sighting.csv"), list(fact[0]), fact)
    exlib.write(os.path.join(T, "dim_hectare.csv"), ["hectare", "grid_row", "grid_column", "sightings"],
                sorted(hect.values(), key=lambda x: (x["grid_row"], x["grid_column"])))
    exlib.write(os.path.join(T, "dim_session.csv"), ["session_id", "date", "shift", "weekday", "sightings"], sorted(sess.values(), key=lambda x: x["session_id"]))
    exlib.write(os.path.join(HERE, "holds.csv"), exlib.HOLD_COLS, H.rows)
    print("%d sightings, %d hectares, %d sessions, %d holds" % (len(fact), len(hect), len(sess), len(H.rows)))


if __name__ == "__main__":
    main()
