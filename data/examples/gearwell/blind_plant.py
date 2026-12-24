# SPDX-License-Identifier: Apache-2.0
"""Opt-in sample challenge: blind hospital-pair cases from Codex on BEAST (CB) and Codex on DERPY (CD), one row each in
spec/blind_cases.csv. Written without access to the detection rules or generated flags."""
import datetime as dt
import random

import sim


def plant(w, sample):
    rng = random.Random(int(w.s["seed"]) * 101 + 31)
    used = {c["mid"] for c in w.reality}
    start = dt.date(2024, 3, 11)
    used.update(c["mid"] for c in w.claims if c["type"] == "IP" and
                c["from"] <= dt.date(2024, 6, 30) and c["thru"] >= start)
    available = sample - used
    pool = [m for m in w.members if m["mid"] in available and not m["death"]
            and all(w.active(m, (2024, month)) for month in range(3, 7))]
    ledger = []
    for r in sim.rows("blind_cases.csv"):
        group = r["group"]
        eligible = [m for m in pool if group == "any" or (m["sex"] == "2" and (
                    group == "female" or (m["dob"].year < 1944 if group == "old" else m["dob"].year >= 1985)))]
        if not eligible:
            raise ValueError("No eligible sample robot for " + r["scenario"])
        m = rng.choice(eligible)
        pool.remove(m)
        hospitals = rng.sample(w.fac_by_kind["HOSP"], 2)
        ids = []
        for i, side in enumerate(("first", "second")):
            day = start + dt.timedelta(days=i * int(r["offset"]))
            end = day + dt.timedelta(days=4)
            cid = r["scenario"] + str(i + 1)
            ids.append(cid)
            status = "01" if i else r["status"]
            fac = hospitals[i]["fac_id"]
            stay = dict(mid=m["mid"], cid=cid, fac=fac, stay_id="S" + cid,
                        thru=end, status=status, reason="BLIND", via_ed=False, pqi="")
            stay["from"] = day
            w.reality_stays.append(dict(stay, kind="IP", part=1, parts=1))
            w.reality.append(dict(stay, type="IP", dx=r[side + "_dx"].split(),
                                  px=r[side + "_px"].split(), reality=r.get("family") or "CB", bill_type="111",
                                  admit_type="1", admit_src="1", days=4, allowed=8000., paid=8000.,
                                  lines=[("0120", day, 4, 8000.)]))
        ledger.append(dict(scenario=r["scenario"], buster=r.get("family") or "CB", member_id=m["mid"],
                           claims=" ".join(ids), first_day=start.isoformat(),
                           last_day=end.isoformat(), label=r["label"]))
    w.reality_cases.extend(ledger)
    return ledger
