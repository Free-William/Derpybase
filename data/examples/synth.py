#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
# DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
"""Make an invented example set from rows. Run: python synth.py SETDIR   (standard library only, deterministic)

Everything a set looks like is in SETDIR/spec/*.csv; this file only interprets the rows:
  dims.csv    members of each dimension table (key, label, three free attributes, weight)
  shapes.csv  named shapes: a factor per weekday (week) or per month (year, give ...)
  series.csv  count series: base x member weight x growth x weekday shape x month shape x events x noise, per grain
  draws.csv   record draws: N records per period (shaped, growing), each picks a member by weight and an amount
              from a distribution (pareto or lognormal)
  flows.csv   a total per period split across a chain of dimensions by their weights (for Sankey and alluvial)
  events.csv  date ranges that multiply a series (optionally for one member only), with a label people can see
  plants.csv  bad values put in on purpose (they become holds, so the gate has something real to stop)
  settings.csv  seed and set name
The seed is a row, so the same rows always make the same tables. Holds name every planted value and its cell is blank."""
import csv
import datetime as dt
import math
import os
import random
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import exlib  # noqa: E402

DOW = ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"]


def rd(path):
    if not os.path.exists(path):
        return []
    with open(path, newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def periods(grain, start, end):
    d, e = dt.date.fromisoformat(start), dt.date.fromisoformat(end)
    if grain == "week":
        d -= dt.timedelta(d.weekday())
    if grain == "month":
        d = d.replace(day=1)
    while d <= e:
        yield d
        if grain == "day":
            d += dt.timedelta(1)
        elif grain == "week":
            d += dt.timedelta(7)
        else:
            d = (d.replace(day=28) + dt.timedelta(4)).replace(day=1)


def main(setdir):
    spec = lambda n: rd(os.path.join(setdir, "spec", n))  # noqa: E731
    settings = {r["name"]: r["value"] for r in spec("settings.csv")}
    rng = random.Random(int(settings["seed"]))
    dims = {}
    for r in spec("dims.csv"):
        r["attrs"] = dict(kv.split("=", 1) for kv in r["attrs"].split("|")) if r["attrs"] else {}
        dims.setdefault(r["table"], []).append(r)
    tilts = spec("tilts.csv")
    shapes = {}
    for r in spec("shapes.csv"):
        shapes.setdefault(r["shape"], {})[r["slot"]] = float(r["factor"])
    events = spec("events.csv")
    t0 = None

    def growth(d, start, rate):
        years = (d - dt.date.fromisoformat(start)).days / 365.25
        return (1 + float(rate or 0)) ** years

    def shape(name, d, grain):
        f = 1.0
        if not name:
            return f
        for n in name.split("+"):
            s = shapes[n]
            if "Mon" in s:
                f *= s[DOW[d.weekday()]] if grain == "day" else sum(s.values()) / 7
            else:
                f *= s[str(d.month)]
        return f

    def event(series, d, key):
        f, labels = 1.0, []
        for e in events:
            if e["series"] == series and e["start"] <= d.isoformat() <= e["end"] and e["only"] in ("", key):
                f *= float(e["factor"])
                labels.append(e["label"])
        return f, "; ".join(labels)

    tables, units = {}, {}
    for s in spec("series.csv"):
        rows = tables.setdefault(s["fact"], [])
        for d in periods(s["grain"], s["start"], s["end"]):
            for m in dims[s["by"]]:
                mean = float(s["base"]) * float(m["weight"]) * growth(d, s["start"], s["trend_per_year"]) \
                    * shape(s["week_shape"], d, s["grain"]) * shape(s["year_shape"], d, s["grain"])
                if mean == 0:
                    continue
                ef, why = event(s["series"], d, m["key"])
                v = mean * ef * math.exp(rng.gauss(0, float(s["noise_sd"])))
                rows.append({"%s_id" % s["fact"].split("_", 1)[1]: "%s:%s" % (m["key"], d.isoformat()),
                             "date": d.isoformat(), "%s_id" % s["by"].split("_", 1)[1]: m["key"],
                             s["measure"]: round(v) if s["unit"] != "hours" else round(v, 1), "event": why})
    for s in spec("draws.csv"):
        rows = tables.setdefault(s["fact"], [])
        members = dims[s["pick"]]
        weights = [float(m["weight"]) for m in members]
        n = 0
        for d in periods(s["grain"], s["start"], s["end"]):
            count = float(s["per_period"]) * growth(d, s["start"], s["trend_per_year"]) * shape(s["period_shape"], d, "month")
            for _ in range(int(round(count * math.exp(rng.gauss(0, 0.08))))):
                day = d + dt.timedelta(rng.randrange(28))
                why = event(s["draw"], day, "")[1]
                m = rng.choices(members, weights)[0]
                lo = float(s["minimum"])
                if s["amount"] == "pareto":
                    amt = lo * rng.paretovariate(float(s["alpha"]))
                else:
                    amt = lo * math.exp(rng.gauss(0, float(s["alpha"])))
                amt *= float(m["attrs"].get("amount_scale", 1))
                n += 1
                rows.append({"gift_id": "G%06d" % n, "date": day.isoformat(), "donor_type_id": m["key"],
                             "amount_usd": "%.2f" % amt, "event": why})
            for e in events:   # event days get their own burst of gifts
                if e["series"] == s["draw"] and d.isoformat()[:7] == e["start"][:7]:
                    for _ in range(int(float(s["per_period"]) * 0.05 * float(e["factor"]))):
                        m = rng.choices(members, weights)[0]
                        n += 1
                        rows.append({"gift_id": "G%06d" % n, "date": e["start"], "donor_type_id": m["key"],
                                     "amount_usd": "%.2f" % (float(s["minimum"]) * math.exp(rng.gauss(0, float(s["alpha"])))
                                                               if s["amount"] != "pareto" else float(s["minimum"]) * rng.paretovariate(float(s["alpha"]))),
                                     "event": e["label"]})
        rows.sort(key=lambda r: (r["date"], r["gift_id"]))
    for s in spec("flows.csv"):
        rows = tables.setdefault(s["fact"], [])
        stages = s["stages"].split(">")
        for d in periods(s["grain"], s["start"], s["end"]):
            total = float(s["total"]) * growth(d, s["start"], s["trend_per_year"]) * shape(s["year_shape"], d, "month")
            for a in dims[stages[0]]:
                for b in dims[stages[1]]:
                    for c in dims[stages[2]]:
                        ids = {"%s_id" % st.split("_", 1)[1]: m["key"] for st, m in zip(stages, (a, b, c))}
                        attrs = dict(a["attrs"], **b["attrs"], **c["attrs"], **ids)
                        tilt = 1.0   # first tilt row matching each "when" applies; specific rows go first
                        seen = set()
                        for tl in tilts:
                            k, v = tl["when"].split("=")
                            mk, mv = tl["match"].split("=")
                            if tl["flow"] == s["flow"] and attrs.get(k) == v and attrs.get(mk) == mv and tl["when"] not in seen:
                                tilt *= float(tl["factor"])
                                seen.add(tl["when"])
                        share = float(a["weight"]) * float(b["weight"]) * float(c["weight"]) * tilt
                        rows.append({"flow_id": "%s:%s:%s:%s" % (d.isoformat()[:7], a["key"], b["key"], c["key"]),
                                     "month": d.isoformat()[:7], "source_id": a["key"], "food_id": b["key"],
                                     "program_id": c["key"], "_share": share, "_total": total})
        by_month = {}
        for r in rows:
            by_month[r["month"]] = by_month.get(r["month"], 0) + r["_share"]
        for r in rows:
            r["pounds"] = round(r["_total"] * r["_share"] / by_month[r["month"]] * math.exp(rng.gauss(0, 0.05)))
            del r["_share"], r["_total"]

    H = exlib.Holds()
    for p in spec("plants.csv"):
        rows = tables[p["table"]]
        key = list(rows[0])[0]
        for r in rng.sample(rows, int(p["count"])):
            bad = {"negative": "-" + str(r[p["field"]]).lstrip("-"), "huge": "2%d40" % rng.randrange(10, 99),
                   "blank": "", "unknown": "D9"}[p["make"]]
            r[p["field"]] = H.hold(p["table"], r[key], p["field"], bad, p["code"], p["reason"] + " (planted on purpose)")

    T = os.path.join(setdir, "tables")
    for table, members in dims.items():
        idc = "%s_id" % table.split("_", 1)[1]
        extra = []
        for m in members:
            extra += [k for k in m["attrs"] if k not in extra and k != "amount_scale"]
        out = [dict({idc: m["key"], "name": m["label"]}, **{k: m["attrs"].get(k, "") for k in extra}) for m in members]
        exlib.write(os.path.join(T, table + ".csv"), [idc, "name"] + extra, out)
    for table, rows in tables.items():
        exlib.write(os.path.join(T, table + ".csv"), list(rows[0]), rows)
    days, d = [], dt.date.fromisoformat(settings["calendar_start"])
    while d <= dt.date.fromisoformat(settings["calendar_end"]):
        days.append([d.isoformat(), d.year, "%d-Q%d" % (d.year, (d.month - 1) // 3 + 1), d.isoformat()[:7],
                     DOW[d.weekday()], int(d.weekday() >= 5)])
        d += dt.timedelta(1)
    exlib.write(os.path.join(T, "dim_date.csv"), ["date", "year", "quarter", "month", "weekday", "is_weekend"], days)
    exlib.write(os.path.join(setdir, "holds.csv"), exlib.HOLD_COLS, H.rows)
    print(", ".join("%s %d" % (t, len(r)) for t, r in tables.items()) + ", %d holds" % len(H.rows))


if __name__ == "__main__":
    main(sys.argv[1])
