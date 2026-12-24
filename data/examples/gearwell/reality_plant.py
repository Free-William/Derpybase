#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
# DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
"""Plant the reality busters (B50-B54): claims that pass every row check but contradict the member's own history.

The scenarios are rows: spec/reality_scenarios.csv (who, how many, the story) and spec/reality_events.csv (each
scenario's claims in order, with codes, gaps and length of stay). This file only reads them.

They draw from their own random stream and get their own claim ids (R...), and they live in World.reality, never in
World.claims, so planting them leaves every other row of every feed exactly as it was. Robots are picked from the
committed sample, so the sample and the full build plant the same cases."""
import datetime as dt
import random

import sim

D = dt.date


def _days(m, stays):
    """Days the robot is already in a facility (so a planted stay never overlaps a real one)."""
    busy = set()
    for s in stays.get(m["mid"], []):
        d = s["from"]
        while d <= s["thru"] + dt.timedelta(days=1):
            busy.add(d)
            d += dt.timedelta(days=1)
    return busy


def _covered(m, day):
    if m["death"] and day >= m["death"]:
        return False
    return m["spans"] and any(a <= sim.ym_of(day) and (b is None or sim.ym_of(day) <= b) for a, b in m["spans"])


def plant(w, ids):
    """Fill w.reality (claims), w.reality_stays and w.reality_cases. ids: the sample's member ids, in a fixed order."""
    r = random.Random(int(w.s["seed"]) * 7 + 11)
    scen = sim.rows("reality_scenarios.csv")
    events = sim.rows("reality_events.csv")
    w.reality, w.reality_stays, w.reality_cases = [], [], []
    by_mid = {m["mid"]: m for m in w.members}
    stays = {}
    for s in w.stays:
        stays.setdefault(s["mid"], []).append(s)
    pool = [by_mid[i] for i in sorted(ids)]
    used = set()
    seq = [0]

    def rid(prefix):
        seq[0] += 1
        return "%s%09d" % (prefix, seq[0])

    lo_day, hi_day = sim.month_start(w.first) + dt.timedelta(days=60), sim.month_end(w.last) - dt.timedelta(days=120)
    for sc in scen:
        steps = [e for e in events if e["scenario"] == sc["scenario"]]
        for k in range(int(sc["count"])):
            variant = str(k % 2 + 1) if sc["who"] == "sex" else ""
            mine = [e for e in steps if not e["variant"] or e["variant"] == variant]
            span = sum(int(e["after_hi"]) for e in mine) + 40
            for _try in range(4000):
                m = r.choice(pool)
                if m["mid"] in used:
                    continue
                if sc["who"] == "sex" and m["sex"] != variant:
                    continue
                start_day = lo_day + dt.timedelta(days=r.randint(0, (hi_day - lo_day).days))
                if sc["who"] == "adult" and (start_day - m["dob"]).days < 70 * 365:
                    continue
                if sc["who"] == "stay4":
                    real = [s for s in stays.get(m["mid"], []) if s["kind"] == "IP" and (s["thru"] - s["from"]).days >= 4
                            and _covered(m, s["thru"])]
                    if not real:
                        continue
                    anchor = r.choice(real)
                    start_day = anchor["from"]
                if not (_covered(m, start_day) and _covered(m, start_day + dt.timedelta(days=span))):
                    continue
                plan, day, busy = [], start_day, _days(m, stays)
                ok = True
                for e in mine:
                    day = day + dt.timedelta(days=r.randint(int(e["after_lo"]), int(e["after_hi"])))
                    los = int(e["los"] or 0)
                    if not e["inside_stay"] and any(day + dt.timedelta(days=j) in busy for j in range(los + 1)):
                        ok = False
                        break
                    plan.append((e, day))
                    day = day + dt.timedelta(days=los)
                if ok and day <= hi_day + dt.timedelta(days=75):
                    break
            else:
                raise RuntimeError("no robot fits reality scenario %s" % sc["scenario"])
            used.add(m["mid"])
            claims = []
            for e, day in plan:
                dx = e["dx"].split("|")
                if e["kind"] == "IP":
                    los = int(e["los"])
                    fac = r.choice(w.fac_by_kind["HOSP"])
                    weight = 1.2
                    amt = round(weight * float(w.s["medicare_ip_base_rate"]) * r.uniform(0.9, 1.15), 2)
                    thru = day + dt.timedelta(days=los)
                    c = {"cid": rid("R"), "mid": m["mid"], "type": "IP", "fac": fac["fac_id"], "from": day, "thru": thru,
                         "dx": dx, "lines": [], "paid": amt, "allowed": amt, "drg": e["drg"], "status": "01",
                         "admit_type": "3", "admit_src": "1", "stay_id": rid("RS"), "bill_type": fac["bill_type"][:2] + "1",
                         "reason": "REALITY", "pqi": "", "icu": False, "days": los, "via_ed": False,
                         "px": e["px"].split("|") if e["px"] else [], "reality": sc["buster"]}
                    c["lines"] = [("0120", day, los, round(amt * 0.35, 2)), ("0360", day + dt.timedelta(days=1), 1,
                                  round(amt * 0.40, 2)), ("0250", day, 1, round(amt * 0.15, 2)),
                                  ("0300", day, 1, round(amt * 0.10, 2))]
                    w.reality_stays.append({"stay_id": c["stay_id"], "mid": m["mid"], "kind": "IP", "fac": fac["fac_id"],
                                            "from": day, "thru": thru, "status": "01", "part": 1, "parts": 1,
                                            "cid": c["cid"], "reason": "REALITY", "via_ed": False, "pqi": ""})
                else:
                    s = w.services[e["svc"]]
                    amt = round(float(s["allowed"]) * r.uniform(0.92, 1.08), 2)
                    c = {"cid": rid("R"), "mid": m["mid"], "type": "PB", "fac": None, "from": day, "thru": day, "dx": dx,
                         "lines": [], "allowed": amt, "paid": round(amt * 0.8, 2), "clin": m["pcp"]["clin_id"],
                         "svc": e["svc"], "code": s["code"], "pos": e["pos"] or s["pos"], "units": 1, "ra": True,
                         "fac_ref": None, "reality": sc["buster"]}
                w.reality.append(c)
                claims.append(c)
            w.reality_cases.append({"scenario": sc["scenario"], "buster": sc["buster"], "member_id": m["mid"],
                                    "claims": " ".join(c["cid"] for c in claims),
                                    "first_day": claims[0]["from"].isoformat(), "last_day": claims[-1]["from"].isoformat(),
                                    "label": sc["label"]})
    return w.reality_cases
