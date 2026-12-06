# SPDX-License-Identifier: Apache-2.0
"""Real data, not invented: writes rows.csv from the curated 2018 Central Park Squirrel Census in
data/examples/squirrel-census (run its build.py first). One batch per sighting session, recorded at the end of the
shift. The entity is the census's own tag, so the five tags the census used twice reach the kernel as one squirrel
with two different stories, and the gate holds them; an age written as '?' is held at the dictionary. Booleans are
recorded only when seen: a blank means not seen."""
import csv
import gzip
import os

HERE = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.join(HERE, "..", "..", "..", "..", "data", "examples", "squirrel-census")
SEEN = ["running", "chasing", "climbing", "eating", "foraging", "kuks", "quaas", "moans", "tail_flags", "tail_twitches",
        "approaches", "indifferent", "runs_from"]
FIELDS = ["age", "primary_fur", "highlight_fur", "location", "height_ft", "specific_location", "color_notes", "other_activities"]


def main():
    path = os.path.join(SRC, "tables", "fact_sighting.csv")
    if not os.path.exists(path):
        raise SystemExit("run data/examples/squirrel-census/build.py first")
    raw = list(csv.DictReader(gzip.open(os.path.join(SRC, "raw", "nyc_squirrels-fetched-2026-12-05.csv.gz"), "rt", encoding="utf-8")))
    facts = list(csv.DictReader(open(path, encoding="utf-8")))
    sessions = {r["session_id"]: r for r in csv.DictReader(open(os.path.join(SRC, "tables", "dim_session.csv"), encoding="utf-8"))}
    grid = {r["hectare"]: r for r in csv.DictReader(open(os.path.join(SRC, "tables", "dim_hectare.csv"), encoding="utf-8"))}
    src = "2018 Central Park Squirrel Census (NYC Open Data)"
    rows = []
    for r, f in sorted(zip(raw, facts), key=lambda p: p[1]["session_id"]):
        s = sessions[f["session_id"]]
        b = "%s-%s" % (s["date"], s["shift"])
        at = s["date"] + ("T13:00" if s["shift"] == "AM" else "T19:00")
        ent = "squirrel:" + r["unique_squirrel_id"]
        vals = [("kind", "sighting"), ("name", r["unique_squirrel_id"]), ("hectare", f["hectare"]),
                ("grid_row", grid[f["hectare"]]["grid_row"]), ("grid_column", grid[f["hectare"]]["grid_column"]),
                ("day", s["date"]), ("shift", s["shift"]), ("lat", f["lat"]), ("long", f["long"]), ("age", "" if r["age"] == "NA" else r["age"])]
        vals += [(k, f[k]) for k in FIELDS[1:]]
        vals += [(k, "yes") for k in SEEN if f[k] == "1"]
        for a, v in vals:
            if v != "":
                rows.append([b, at, ent, a, v, src, "observed", ""])
    with open(os.path.join(HERE, "rows.csv"), "w", newline="", encoding="utf-8") as fh:
        w = csv.writer(fh)
        w.writerow(["batch", "learned_at", "entity", "attr", "value", "source", "origin", "valid_from"])
        w.writerows(rows)
    print(len(rows), "rows")


if __name__ == "__main__":
    main()
