#!/usr/bin/env python3
"""Monte Carlo for cost, worth and savings. Run: python3 -I mc.py   (stdlib only, fixed seed)"""
import random, math, statistics as st
random.seed(20261219); N = 40000
def tri(lo, ml, hi):
    """Beta-PERT draw (mode weighted x4), so long right tails do not swamp the 'likely' value."""
    if hi <= lo: return lo
    a = 1 + 4*(ml-lo)/(hi-lo); b = 1 + 4*(hi-ml)/(hi-lo)
    return lo + (hi-lo)*random.betavariate(a, b)
def pct(xs, p): xs = sorted(xs); return xs[min(len(xs)-1, int(p/100*len(xs)))]
def show(name, xs, unit="", scale=1.0, nd=1):
    print(f"{name:<46} P10 {pct(xs,10)/scale:>10,.{nd}f}  P50 {pct(xs,50)/scale:>10,.{nd}f}  P90 {pct(xs,90)/scale:>10,.{nd}f} {unit}")

# ---------- Q1 effort: person-months (low, likely, high) per work package, conventional team ----------
WP = {
 "WP1 kernel+store": (9,14,22), "WP2 semantic engine": (6,10,18), "WP3 spec+governance": (5,8,13),
 "WP4 viz kit": (4,7,12), "WP5 coordination bus": (6,9,15), "WP6 VM fleet": (3,5,9),
 "WP7 handover/process kit": (5,8,14), "WP8 agent ops": (6,10,17), "WP9 installer+shells": (10,16,27),
 "WP10 row language": (10,16,28), "WP11 helper models": (4,7,13), "WP12 studio core": (20,30,48),
 "WP13 adaptive UI": (9,14,24), "WP14 flows/journeys": (10,16,27), "WP15 showcases": (10,16,28),
 "WP16 Tableau/PBI round trip": (6,9,16), "WP17 plugins": (4,6,11), "WP18 BI modules": (10,16,27),
 "WP19 security/pipelines/interchange": (9,15,26), "WP20 synthetic data+harness": (7,11,18),
 "WP21 docs+media": (12,18,28), "Shared tooling/CI/generators": (6,10,16),
}
OVERHEAD = (0.10, 0.15, 0.22)      # PM, architect, QA lead on top
AI = (0.55, 0.75, 1.00)            # 2026 AI-assisted delivery factor on effort (assumption)
conv, eff = [], []
for _ in range(N):
    common = random.lognormvariate(0, 0.15)          # shared estimating error across packages
    base = sum(tri(*v) for v in WP.values()) * common * (1 + tri(*OVERHEAD))
    conv.append(base); eff.append(base * tri(*AI))
print("== Q1 effort (person-months) =="); show("conventional team", conv, "PM", nd=0); show("AI-assisted team (headline)", eff, "PM", nd=0)
sched = [3.67 * e**0.30 for e in eff]                # COCOMO II nominal schedule shape
peak = [1.4 * e/s for e, s in zip(eff, sched)]
show("calendar months (plan)", sched, "mo"); show("peak team", peak, "people", nd=0)
H = 160
bout = [e*H*tri(150,185,250) for e in eff]
offs = [e*tri(1.1,1.3,1.6)*H*tri(30,50,85) for e in eff]
si   = [e*tri(1.2,1.4,1.7)*H*tri(225,300,425) for e in eff]
show("quote US boutique", bout, "$M", 1e6, 2); show("quote offshore", offs, "$M", 1e6, 2); show("quote large SI", si, "$M", 1e6, 2)

# ---------- reference-class overrun (Flyvbjerg & Budzier: mean +27%, 1 in 6 black swans at +200% cost / +70% time) ----------
ok = 0; outturn = []; outs = []
for i in range(N):
    z1 = random.gauss(0,1); z2 = 0.6*z1 + 0.8*random.gauss(0,1)
    if random.random() < 1/6:
        c = 3.0*math.exp(0.35*z1 - 0.35**2/2); s = 1.7*math.exp(0.25*z2 - 0.25**2/2)
    else:
        c = 0.90*math.exp(0.22*z1);            s = 1.05*math.exp(0.20*z2)
    full_scope = random.random() < 0.55      # 22 packages, 8 third-party targets: scope usually trimmed
    outturn.append(bout[i]*c); outs.append(sched[i]*s)
    if c <= 1.0 and s <= 1.0 and full_scope: ok += 1
cs = [o/b for o, b in zip(outturn, bout)]
print(f"mean cost overrun factor {st.mean(cs):.2f}; P(full scope, on time, on budget) = {ok/N:.1%}")
show("boutique outturn after overrun", outturn, "$M", 1e6, 2); show("calendar months outturn", outs, "mo")

# ---------- Q3 savings per persona: (licences, connector/semantic, reconciling hours, wrong numbers), switching ----------
P = {  # each: lo, likely, hi in $/yr
 "district (500 students)": [(0,150,600),(0,0,300),(0,1600,5000),(0,500,5000),(2000,6000,20000)],
 "university IR team":      [(0,6000,18000),(0,1500,10000),(5000,20000,50000),(0,2000,15000),(15000,40000,120000)],
 "nonprofit (40 staff)":    [(0,300,2500),(0,300,1200),(500,2200,8000),(0,500,5000),(2000,5000,20000)],
 "small business (25)":     [(0,800,4200),(0,500,3000),(0,1600,6000),(0,1000,10000),(1500,5000,20000)],
 "Medicaid analytics unit": [(0,25000,125000),(0,20000,150000),(20000,92000,400000),(0,100000,1000000),(150000,400000,1500000)],
}
print("== Q3 persona annual saving / switching cost ==")
draw = {}
for k, v in P.items():
    s = [sum(tri(*c) for c in v[:4]) for _ in range(N)]; sw = [tri(*v[4]) for _ in range(N)]
    draw[k] = (s, sw); show(k+" saving/yr", s, "$", nd=0); show(k+" switching", sw, "$", nd=0)

# ---------- national: population, segment-average multiplier on persona saving, year-10 adoption share ----------
SEG = {  # persona key, population, size multiplier (lo, ml, hi), adoption at year 10 given traction (lo, ml, hi)
 "district (500 students)": (13349, (1.5,2.5,4.0), (0.005,0.025,0.08)),   # avg district is ~3,700 students
 "university IR team":      (3931,  (0.4,0.7,1.0), (0.01,0.04,0.10)),
 "nonprofit (40 staff)":    (299457,(0.6,1.0,1.4), (0.002,0.010,0.04)),
 "small business (25)":     (654501,(0.7,1.0,1.5), (0.001,0.005,0.02)),
 "Medicaid analytics unit": (56,    (0.5,1.0,1.5), (0.01,0.05,0.15)),
}
P_TRACTION = 0.15; DISC = 0.07; YEARS = 10
nat10, npv_c, npv_u, orgs = [], [], [], []
for i in range(N):
    y10 = 0; sw = 0; n = 0
    for k, (pop, mult, ad) in SEG.items():
        a = tri(*ad); m = tri(*mult)
        y10 += pop*a*m*draw[k][0][i]; sw += pop*a*m*draw[k][1][i]; n += pop*a
    # S-shaped ramp to year 10; switching cost paid in the year each adopter joins
    npv = 0; prev = 0
    for t in range(1, YEARS+1):
        share = 1/(1+math.exp(-(t-6)*0.9)); share /= 1/(1+math.exp(-(10-6)*0.9))
        npv += (y10*share - sw*(share-prev)) / (1+DISC)**t; prev = share
    nat10.append(y10); npv_c.append(npv); orgs.append(n)
    npv_u.append(npv if random.random() < P_TRACTION else npv*0.02)
print("== national ==")
show("adopting organisations, year 10 (if traction)", orgs, "", nd=0)
show("US gross saving/yr at year 10 (if traction)", nat10, "$M", 1e6, 1)
show("10-yr net NPV @7% (if traction)", npv_c, "$M", 1e6, 1)
print(f"expected 10-yr net NPV with P(traction)={P_TRACTION:.0%}: ${st.mean(npv_u)/1e6:,.1f}M")
ceiling = sum(pop*mult[1]*sum(c[1] for c in P[k][:4]) for k, (pop, mult, ad) in SEG.items())
print(f"100%-adoption ceiling at likely values: ${ceiling/1e9:,.2f}B/yr")

# ---------- Q2c: what an investor/acquirer pays today (free, Apache-2.0, no users) ----------
val = []
for _ in range(N):
    r = random.random()
    if r < 0.70:   val.append(tri(0, 0, 0.3e6))            # no bid, or token asset/sponsorship
    elif r < 0.92: val.append(tri(0.3e6, 1.0e6, 3.0e6))    # acqui-hire / grant-style backing of the maintainers
    else:          val.append(tri(3e6, 8e6, 15e6))         # pre-seed company formed around it (post-money cap)
show("Q2c price today", val, "$M", 1e6, 2); print(f"Q2c mean ${st.mean(val)/1e6:.2f}M")
