"""Synthetic members and diagnosis claims for the bit-flag fork, from the Gearwell robot health plan's own
rows (data/examples/gearwell/spec: segments, condition prevalence, ICD-10 codes). All members are robots.

Each member gets an enrollment start, the Gearwell conditions its segment draws, and 1-3 claims per
condition inside the lookback window. MS codes follow buster B18 (G35 until 2025-09-30, then G35A/G35D).
A few members get a stray code from a flag's family that no mapping row covers, so the gate holds that flag.
"""
import datetime as dt
import os
import random
import sys

GW = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "data", "examples", "gearwell")
sys.path.insert(0, GW)
import sim  # noqa: E402

AS_OF = "2026-11-30"
STRAY_CODES = ["I5020", "E1169", "J440", "N183", "F0391"]  # real ICD-10-CM codes in a flag's family, unmapped


def build(n=8000, seed=1217, as_of=AS_OF, robots=None):
    """robots: an optional list that gets (entity, sim member dict) for profile()."""
    w = sim.World(seed=seed)
    w.build_providers()
    rng = random.Random(seed + 1)
    end = dt.date.fromisoformat(as_of)
    members, claims, cid = {}, [], 0
    for i in range(n):
        m = w.new_member(w.first, initial=True)
        e = "GW%07d" % (i + 1)
        if robots is not None:
            robots.append((e, m))
        back = rng.choice([1, 2, 3, 4, 5, 8, 12, 24, 36, 48, 60]) if rng.random() < 0.85 else rng.randint(0, 5)
        since = dt.date(end.year, end.month, 1)
        for _ in range(back):
            since = (since - dt.timedelta(days=1)).replace(day=1)
        members[e] = since.isoformat()
        span = max(1, min((end - since).days, 360))
        for c in m["conds"]:
            codes = w.cond_by[c]["icd10"].split("|")
            for _ in range(rng.choice([1, 2, 2, 3])):
                day = end - dt.timedelta(days=rng.randrange(span))
                if c == "MS":
                    code = "G35" if day < dt.date(2025, 10, 1) else rng.choice(["G35A", "G35D"])
                else:
                    code = rng.choice(codes)
                cid += 1
                claims.append((e, day.isoformat(), code, "C%08d" % cid))
        if rng.random() < 0.02:
            cid += 1
            claims.append((e, (end - dt.timedelta(days=rng.randrange(span))).isoformat(), rng.choice(STRAY_CODES),
                           "C%08d" % cid))
    return members, claims


def profile(robots, seed=1217):
    """Tall rows for the 'profile' set: segment, county, sex, entitlement reason, dual status, leap-day flag.
    Injected on purpose: 1% county held (ZIP doesn't match the county), 3% dual status not on the latest file,
    2% dual status proposed (one file only)."""
    rng = random.Random(seed + 2)
    zip3 = {c["fips"]: c["zip3"] for c in sim.rows("counties.csv")}
    tall, holds = [], []

    def put(e, f, v, approval="approved", src="eligibility file"):
        tall.append(dict(entity=e, attr="profile:" + f, value=v, approval=approval, came_from=src))

    for e, m in robots:
        put(e, "SEG", m["seg"])
        if rng.random() < 0.01:
            other = rng.choice([z for z in zip3.values() if z != zip3[m["county"]]])
            holds.append(dict(entity=e, attr="profile:COUNTY", code="Z1",
                              reason="ZIP %s%s does not sit in county %s" % (other, m["zip"][3:], m["county"])))
        else:
            put(e, "COUNTY", m["county"])
        put(e, "SEX", m["sex"])
        put(e, "OREC", m["orec"])
        x = rng.random()
        if x < 0.03:
            pass  # not on the latest file: not recorded
        elif x < 0.05:
            put(e, "DUAL", m["dual"], "proposed", "one monthly file only")
        else:
            put(e, "DUAL", m["dual"])
        put(e, "LEAPDAY", "yes" if (m["dob"].month, m["dob"].day) == (2, 29) else "no")
    return tall, holds
