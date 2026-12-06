#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
# DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
"""Narrow, then explore, second data set: members as keys, claims as the star's fact. SYNTHETIC.

    python3 modules/narrow/gen_claims.py   -> modules/narrow/data/claims.json   (the workbook's coded columns)
                                            -> modules/narrow/data/claims_raw/{members,claims}.csv (plain rows;
                                               the independent witness reads these; gitignored, rebuilt the same)

12,000 invented members of the three Pinwheel payers (docs/02-the-pinwheel-world.md), 2024-01 to 2025-06, with
seeded random claims. This is NOT the flagship test data (data/stage-a, 160 members): it's a bigger, made-up
population for a demo where the key (member) and the fact (claim) have different grains, which is how the hybrid is
used in population health: narrow the members on the tall side, then sum their claims on the star.

The member dimension of the star keeps payer, plan, age band, sex and ZIP3. Everything else a population health team
knows about a member (conditions, labs, pharmacy classes, social needs, care management, attributed PCP group,
language, risk band, enrollment channel...) is tall-only.

Planted effects, so the stories have something real to find in made-up data (they are the generator's rules, not
findings about the world). Each multiplies a member's monthly rate of ER or inpatient claims: care management x0.75
(both), a transportation barrier x1.6 (ER), CHF x1.5 (ER) and x1.8 (inpatient), COPD x1.5 (ER) and x1.4 (inpatient),
an A1c over 9 x1.5 (inpatient). Measured results differ from the multipliers because members differ in other ways
(age, conditions, payer mix). Deterministic: seed 1206.
"""
import base64
import csv
import gzip
import hashlib
import json
import math
import os
import random

HERE = os.path.dirname(os.path.abspath(__file__))
SEED, N, MONTHS = 1206, 12000, 18
MONTH_LABELS = ["%d-%02d" % (2024 + m // 12, m % 12 + 1) for m in range(MONTHS)]

PAYERS = [("Bluebonnet Mutual", 0.45), ("Heronwood Advantage", 0.25), ("East Calder Medicaid", 0.30)]
PLANS = {"Bluebonnet Mutual": [("PPO", .45), ("HMO", .4), ("Marketplace Silver", .15)],
         "Heronwood Advantage": [("HMO-ADV", .5), ("PPO-ADV", .35), ("D-SNP", .15)],
         "East Calder Medicaid": [("TANF", .45), ("Expansion", .4), ("ABD", .15)]}
AGE_BANDS = ["0-17", "18-34", "35-49", "50-64", "65-74", "75-84", "85+"]
ZIP3 = ["021", "022", "023", "024", "025", "026", "027", "028"]
CONDITIONS = ["Hypertension", "Diabetes", "COPD", "Asthma", "CHF", "CKD", "Depression", "Pregnancy"]
SDOH = ["Housing instability", "Food insecurity", "Transportation barrier", "Social isolation"]
RX = ["Insulin", "Statin", "SSRI", "Inhaler", "Anticoagulant", "Opioid"]
PCP = ["Riverbend Family Practice", "Harbor Street Clinic", "Northgate Primary Care", "Willow Health Partners",
       "Cedar Hill Medical", "Lakeside Community Health", "Maple Grove Physicians", "Summit Internal Medicine",
       "Bayview Pediatrics", "Old Mill Health Center"]
LANG = [("English", .72), ("Spanish", .14), ("Portuguese", .05), ("Vietnamese", .03), ("Haitian Creole", .03), ("Other", .03)]
SETTINGS = ["Office", "Lab", "Pharmacy", "Outpatient", "ER", "Inpatient", "SNF", "Home health"]
SPECIALTY = {"Office": [("Primary care", .55), ("Cardiology", .1), ("Endocrinology", .07), ("Pulmonology", .06),
                        ("Behavioral health", .12), ("OB/GYN", .05), ("Orthopedics", .05)],
             "Lab": [("Laboratory", 1)], "Pharmacy": [("Pharmacy", 1)],
             "Outpatient": [("Radiology", .45), ("Surgery", .3), ("Physical therapy", .25)],
             "ER": [("Emergency medicine", 1)], "Inpatient": [("Hospital medicine", .7), ("Surgery", .3)],
             "SNF": [("Skilled nursing", 1)], "Home health": [("Home health", 1)]}
PAID_MEDIAN = {"Office": 115, "Lab": 38, "Pharmacy": 85, "Outpatient": 760, "ER": 1150, "Inpatient": 13500,
               "SNF": 5800, "Home health": 290}


def pick(rng, pairs):
    x, acc = rng.random(), 0.0
    for v, p in pairs:
        acc += p
        if x < acc:
            return v
    return pairs[-1][0]


def poisson(rng, lam):
    L, k, p = math.exp(-lam), 0, 1.0
    while True:
        p *= rng.random()
        if p <= L:
            return k
        k += 1


def member(rng, i):
    payer = pick(rng, PAYERS)
    if payer == "Heronwood Advantage":
        age = int(rng.triangular(65, 97, 71))
    elif payer == "Bluebonnet Mutual":
        age = int(rng.triangular(0, 64.99, 40))
    else:
        age = int(rng.triangular(0, 64.99, 22))
    plan = pick(rng, PLANS[payer])
    sex = "F" if rng.random() < .53 else "M"
    band = AGE_BANDS[0 if age < 18 else 1 if age < 35 else 2 if age < 50 else 3 if age < 65 else 4 if age < 75 else 5 if age < 85 else 6]
    old = max(0.0, (age - 30) / 60)
    p = {"Hypertension": .05 + .55 * old, "Diabetes": .03 + .28 * old, "COPD": .01 + .14 * old, "Asthma": .09 if age < 40 else .05,
         "CHF": .002 + .12 * old ** 2, "CKD": .01 + .14 * old ** 1.5, "Depression": .12 if payer == "East Calder Medicaid" else .08,
         "Pregnancy": .07 if (sex == "F" and 18 <= age <= 44) else 0}
    conds = [c for c in CONDITIONS if rng.random() < p[c]]
    sd_mult = 2.4 if payer == "East Calder Medicaid" else .7
    sdoh = [s for s, b in zip(SDOH, [.06, .08, .07, .05 + .08 * old]) if rng.random() < b * sd_mult]
    if "Diabetes" in conds:
        r = rng.random()
        a1c = "(not recorded)" if r < .22 else "under 7" if r < .55 else "7 to 9" if r < .82 else "over 9"
    else:
        a1c = "no diabetes"
    rx = []
    if "Diabetes" in conds and rng.random() < .35:
        rx.append("Insulin")
    if ("Diabetes" in conds or "Hypertension" in conds or "CKD" in conds) and rng.random() < .55:
        rx.append("Statin")
    if "Depression" in conds and rng.random() < .6:
        rx.append("SSRI")
    if ("Asthma" in conds or "COPD" in conds) and rng.random() < .75:
        rx.append("Inhaler")
    if "CHF" in conds and rng.random() < .5:
        rx.append("Anticoagulant")
    if rng.random() < .04 + .04 * old:
        rx.append("Opioid")
    score = len(conds) + (1 if age >= 75 else 0) + (1 if "CHF" in conds else 0)
    risk = "low" if score == 0 else "moderate" if score <= 1 else "high" if score <= 3 else "very high"
    cm_offer = .08 + .2 * (risk in ("high", "very high")) + .25 * (risk == "very high")
    r = rng.random()
    cm = "enrolled" if r < cm_offer * .6 else "declined" if r < cm_offer else "not offered"
    pcp = "(no PCP attributed)" if rng.random() < (.22 if payer == "East Calder Medicaid" else .1) else (
        rng.choice(PCP[:8]) if age >= 18 else rng.choice(PCP[6:]))
    lang = pick(rng, LANG)
    channel = {"Bluebonnet Mutual": "Marketplace" if plan == "Marketplace Silver" else pick(rng, [("Employer", .85), ("Broker", .15)]),
               "Heronwood Advantage": pick(rng, [("Broker", .55), ("Direct", .45)]),
               "East Calder Medicaid": "State enrollment"}[payer]
    dual = "yes" if (plan == "D-SNP" or (plan == "ABD" and rng.random() < .3)) else "no"
    portal = "yes" if rng.random() < (.55 if payer == "Bluebonnet Mutual" else .3) else "no"
    start = 0 if rng.random() < .72 else rng.randrange(1, 16)
    end = MONTHS - 1 if rng.random() < .8 else rng.randrange(start, MONTHS)
    return {"member_id": "M%05d" % (i + 1), "payer": payer, "plan": plan, "age_band": band, "sex": sex, "zip3": rng.choice(ZIP3),
            "conditions": conds, "a1c": a1c, "rx": rx, "sdoh": sdoh, "care_mgmt": cm, "pcp_group": pcp, "language": lang,
            "risk_band": risk, "channel": channel, "dual": dual, "portal": portal, "start": start, "end": end, "age": age}


def claims_for(rng, m):
    out = []
    conds, cm = set(m["conditions"]), m["care_mgmt"] == "enrolled"
    base = .35 + .22 * len(conds) + (.25 if m["age"] >= 65 else 0) + (.2 if m["age"] < 5 else 0)
    er_mult = (1.6 if "Transportation barrier" in m["sdoh"] else 1) * (.75 if cm else 1) * (1.5 if ("CHF" in conds or "COPD" in conds) else 1)
    ip_mult = (.75 if cm else 1) * (1.8 if "CHF" in conds else 1) * (1.4 if "COPD" in conds else 1) * (1.5 if m["a1c"] == "over 9" else 1)
    # A member's monthly rate per setting = base rate x the setting's share x its multiplier. The multipliers act on the
    # rate itself (an ER multiplier of .75 means a quarter fewer ER claims, other settings unchanged).
    w = {"Office": 50, "Lab": 16, "Pharmacy": 12 + 6 * len(m["rx"]), "Outpatient": 9, "ER": 4.2, "Inpatient": .9,
         "SNF": .5 if m["age"] >= 75 else .05, "Home health": 1.2 if m["age"] >= 75 else .2}
    tot = sum(w.values())
    rate = {s: base * w[s] / tot * (er_mult if s == "ER" else ip_mult if s == "Inpatient" else 1) for s in SETTINGS}
    lam = sum(rate.values())
    pairs = [(s, rate[s] / lam) for s in SETTINGS]
    for month in range(m["start"], m["end"] + 1):
        for _ in range(poisson(rng, lam)):
            s = pick(rng, pairs)
            spec = pick(rng, SPECIALTY[s])
            med = PAID_MEDIAN[s] * (4.5 if (s == "Pharmacy" and "Insulin" in m["rx"] and rng.random() < .5) else 1)
            paid = int(min(65000, max(5, round(rng.lognormvariate(math.log(med), .6)))))
            out.append({"member_id": m["member_id"], "month": MONTH_LABELS[month], "setting": s, "specialty": spec, "paid": paid})
    return out


def er_band(n):
    return "none" if n == 0 else "1" if n == 1 else "2-3" if n <= 3 else "4+"


# id, label, star, source, meaning, kind ('code' | 'flags'), natural order or None (= by count)
ATTRS = [
    ("payer", "Payer", True, "eligibility.payer", "Health plan (payer)", "code", [p for p, _ in PAYERS]),
    ("plan", "Plan", True, "eligibility.plan_code", "Plan or aid category", "code", None),
    ("age_band", "Age band", True, "eligibility.dob", "Age on 2024-01-01, banded", "code", AGE_BANDS),
    ("sex", "Sex", True, "eligibility.sex", "Sex as recorded", "code", ["F", "M"]),
    ("zip3", "ZIP3", True, "eligibility.zip", "First three digits of the ZIP code", "code", ZIP3),
    ("conditions", "Conditions", False, "registry (synthetic)", "Chronic conditions on file; a member can have several", "flags", CONDITIONS),
    ("a1c", "Latest A1c", False, "lab feed (synthetic)", "Latest HbA1c band, for members with diabetes", "code",
     ["under 7", "7 to 9", "over 9", "(not recorded)", "no diabetes"]),
    ("rx", "Pharmacy classes", False, "pharmacy feed (synthetic)", "Drug classes filled; several per member", "flags", RX),
    ("sdoh", "Social needs", False, "screening (synthetic)", "Social needs from screening; several per member", "flags", SDOH),
    ("care_mgmt", "Care management", False, "care management system (synthetic)", "Care management status", "code", ["enrolled", "declined", "not offered"]),
    ("pcp_group", "Attributed PCP group", False, "attribution (synthetic)", "Primary care group the member is attributed to", "code", None),
    ("risk_band", "Risk band", False, "risk model (synthetic)", "Risk band from conditions and age", "code", ["low", "moderate", "high", "very high"]),
    ("er_band", "ER visits", False, "derived from claims", "ER claims in the window, banded (derived from the fact, kept on the tall side)", "code", ["none", "1", "2-3", "4+"]),
    ("language", "Preferred language", False, "enrollment form (synthetic)", "Preferred language", "code", [l for l, _ in LANG]),
    ("channel", "Enrollment channel", False, "enrollment (synthetic)", "How the member enrolled", "code", None),
    ("dual", "Dual eligible", False, "eligibility (synthetic)", "Medicare and Medicaid both", "code", ["no", "yes"]),
    ("portal", "Uses the member portal", False, "portal logs (synthetic)", "Logged in at least once", "code", ["no", "yes"]),
]
STAR_DIMS = ["month", "setting", "specialty", "payer", "age_band"]


def generate():
    rng = random.Random(SEED)
    members = [member(rng, i) for i in range(N)]
    claims = []
    for m in members:
        cs = claims_for(rng, m)
        m["er_band"] = er_band(sum(1 for c in cs if c["setting"] == "ER"))
        claims.extend(cs)
    return members, claims


def write_raw(members, claims):
    d = os.path.join(HERE, "data", "claims_raw")
    os.makedirs(d, exist_ok=True)
    mcols = ["member_id"] + [a[0] for a in ATTRS] + ["start_month", "end_month"]
    with open(os.path.join(d, "members.csv"), "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(mcols)
        for m in members:
            w.writerow([m["member_id"]] + ["|".join(m[a[0]]) if a[5] == "flags" else m[a[0]] for a in ATTRS] +
                       [MONTH_LABELS[m["start"]], MONTH_LABELS[m["end"]]])
    with open(os.path.join(d, "claims.csv"), "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(["claim_id", "member_id", "month", "setting", "specialty", "paid"])
        for k, c in enumerate(claims):
            w.writerow(["C%07d" % (k + 1), c["member_id"], c["month"], c["setting"], c["specialty"], c["paid"]])


def encode(members, claims):
    blob = bytearray()

    def col(values, width):
        nonlocal blob
        off = len(blob)
        for v in values:
            for b in range(width):
                blob.append((v >> (8 * b)) & 255)
        return off

    attrs = []
    for aid, label, star, src, meaning, kind, order in ATTRS:
        if kind == "flags":
            off = col([sum(1 << order.index(x) for x in m[aid]) for m in members], 1)
            values = order
        else:
            counts = {}
            for m in members:
                counts[m[aid]] = counts.get(m[aid], 0) + 1
            values = [v for v in order if v in counts] if order else sorted(counts, key=lambda v: (-counts[v], v))
            assert set(values) == set(counts), aid
            pos = {v: j for j, v in enumerate(values)}
            off = col([pos[m[aid]] for m in members], 1)
        attrs.append({"id": aid, "label": label, "star": star, "source": src, "meaning": meaning, "kind": kind,
                      "values": values, "width": 1, "offset": off})
    measures = [{"id": "start", "label": "First covered month", "width": 1, "offset": col([m["start"] for m in members], 1),
                 "meaning": "Index into the months"},
                {"id": "end", "label": "Last covered month", "width": 1, "offset": col([m["end"] for m in members], 1),
                 "meaning": "Index into the months, inclusive"}]
    idx = {m["member_id"]: i for i, m in enumerate(members)}
    spec_values = sorted({s for v in SPECIALTY.values() for s, _ in v})
    fcols = [
        {"id": "month", "label": "Service month", "width": 1, "values": MONTH_LABELS,
         "offset": col([MONTH_LABELS.index(c["month"]) for c in claims], 1)},
        {"id": "setting", "label": "Care setting", "width": 1, "values": SETTINGS,
         "offset": col([SETTINGS.index(c["setting"]) for c in claims], 1)},
        {"id": "specialty", "label": "Specialty", "width": 1, "values": spec_values,
         "offset": col([spec_values.index(c["specialty"]) for c in claims], 1)},
        {"id": "paid", "label": "Paid (USD)", "width": 2, "offset": col([c["paid"] for c in claims], 2)},
    ]
    fact = {"id": "claim", "label": "Claims", "rows": len(claims), "key": {"width": 2, "offset": col([idx[c["member_id"]] for c in claims], 2)},
            "cols": fcols}
    gz = gzip.compress(bytes(blob), compresslevel=9, mtime=0)
    return {
        "set": {"id": "claims", "title": "Member claims (synthetic)", "entity": "member", "entity_plural": "members",
                "key_prefix": "M", "key_digits": 5, "rows": len(members), "synthetic": True, "seed": SEED,
                "generator": "modules/narrow/gen_claims.py",
                "blob_sha256": hashlib.sha256(bytes(blob)).hexdigest(), "licence": "Apache-2.0 (generated by the module)",
                "citation": "Synthetic: 12,000 invented members of the three Pinwheel payers, generated with seed 1206. Not the flagship test data.",
                "where": "The Pinwheel world (invented), service months 2024-01 to 2025-06", "months": MONTH_LABELS,
                "star_dims": STAR_DIMS},
        "attrs": attrs, "measures": measures, "facts": [fact], "blob": base64.b64encode(gz).decode("ascii"),
    }


def main():
    members, claims = generate()
    write_raw(members, claims)
    out = encode(members, claims)
    p = os.path.join(HERE, "data", "claims.json")
    with open(p, "w", encoding="utf-8") as f:
        json.dump(out, f, separators=(",", ":"), ensure_ascii=False)
    print("data/claims.json: %d members, %d claims, %d attributes (%d tall only), blob %d KB gz" % (
        len(members), len(claims), len(out["attrs"]), sum(not a["star"] for a in out["attrs"]), len(out["blob"]) * 3 // 4 // 1024))


if __name__ == "__main__":
    main()
