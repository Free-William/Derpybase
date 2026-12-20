#!/usr/bin/env python3
"""Monte Carlo over per-work-package effort for the spec in ../spec.md.
Stdlib only. Deterministic (seeded). Writes mc_results.json next to itself.

Model
  effort_wp   ~ Triangular(low, mode, high) person-months (estimator's range, competent senior team,
                built to the spec's stated maturity)
  x idio_wp   ~ LogNormal(0, 0.25)          per-package estimation error (independent)
  x common    ~ LogNormal(ln 1.05, 0.30)    programme-wide error (shared: team quality, spec churn)
  x tail      = 1 w.p. 0.88, else 1 + Pareto(alpha=2.3, xm=0.5)  fat-tail event (Flyvbjerg et al. 2022: alpha 2.3)
  x overhead  ~ Triangular(1.15, 1.20, 1.30) PM / design / integration / review
Calibration targets (checked and printed): mean overrun vs. the 'likely' quote ~1.3-1.5; joint
P(on time and on budget) near Standish CHAOS 2020's 31% 'successful'. The simulated MEDIAN overrun comes out
~1.28, above Flyvbjerg 2022's median of 1.0: deliberate, because the quote is the sum of MODES of right-skewed
ranges (how vendors actually quote), not a P50. Mean target sources: (McKinsey/Oxford 2012: +45% large IT; Flyvbjerg mean 1.8
for a much larger/heavier-tailed population), P(overrun > 3x) low single digits (McKinsey: 17% of LARGE
projects >200% over; this scope is roughly a third to a half of their $15M size floor, so we damp it).
Schedule: months = base_months * (effort/base_effort)^0.55 * LogNormal(0, 0.12)  (cost overruns exceed
schedule overruns: McKinsey +45% cost vs +7% time; staffing absorbs part of effort growth).
"""
import json, math, os, random, statistics

random.seed(20261205)
N = 200_000

WPS = {  # low, mode, high person-months
 "WP1 kernel":            (3, 5, 9),
 "WP2 semantic engine":   (5, 9, 16),
 "WP3 workbench/charts":  (18, 30, 50),
 "WP4 flows/journeys":    (6, 10, 18),
 "WP5 hybrids":           (6, 10, 18),
 "WP6 themes/sound":      (1.5, 3, 5),
 "WP7 pipeline pages":    (4, 7, 12),
 "WP8 BI round trip":     (8, 14, 26),
 "WP9 BI plugins (mock)": (2, 4, 8),
 "WP10 BI modules x6":    (9, 15, 28),
 "WP11 connectors":       (4, 7, 12),
 "WP12 apps engine+apps": (6, 10, 17),
 "WP13 dossier":          (1.5, 2.5, 5),
 "WP14 switchboard":      (4, 7, 13),
 "WP15 VM fleet":         (4, 7, 14),
 "WP16 handover kit":     (1, 2, 4),
 "WP17 installer/home":   (5, 8, 14),
 "WP18 governance":       (4, 6, 10),
 "WP19 benchmark/data":   (4, 6, 10),
 "WP20 docs/media/spec":  (12, 20, 32),
}
OVERHEAD = (1.15, 1.20, 1.30)
BASE_PM = sum(m for _, m, _ in WPS.values()) * OVERHEAD[1]     # the 'likely' quote
BASE_MONTHS = 18.0
CONTINGENCY = 1.10          # "on budget / on time" = within quote + 10%

# vendor: (rate $/person-month low, mode, high), effort multiplier (low, mode, high)
VENDORS = {
 "offshore":        ((4800, 6400, 8000),   (1.2, 1.4, 1.6)),
 "nearshore":       ((8800, 11000, 12800), (1.1, 1.2, 1.3)),
 "boutique":        ((24000, 28000, 32000),(1.0, 1.0, 1.0)),
 "big4_si":         ((44000, 52000, 64000),(1.1, 1.2, 1.3)),
 "startup_inhouse": ((17000, 19000, 21000),(1.0, 1.0, 1.0)),
}

def tri(t): return random.triangular(t[0], t[2], t[1])
import os as _os, sys as _sys  # Derpish fork (make_fork.py)
_dhome = [_d for _d in (_os.path.join(_os.path.dirname(_os.path.abspath(__file__)), "..", "..", "..", "modules", "derpish", "findings", "fork-repo"), _os.environ.get("DERPISH_FORK_HOME", "")) if _d and _os.path.isfile(_os.path.join(_d, "dfork.py"))]
if _dhome or _os.environ.get("DERPISH_FORK_STRICT"):
    _sys.path.insert(0, _dhome[0] if _dhome else "")
    import dfork as _dfork
else:
    class _dfork:
        said = staticmethod(lambda program, scope: (lambda f: f))
@_dfork.said("q()", "code/fork/docs/cost-estimate/mc/mc")
def q(xs, p):
    return xs[min(len(xs) - 1, int(p * len(xs)))]

efforts, months, factors = [], [], []
for _ in range(N):
    common = random.lognormvariate(math.log(1.05), 0.30)
    tail = 1.0 if random.random() > 0.12 else 1.0 + 0.5 * random.paretovariate(2.3)
    e = sum(tri(t) * random.lognormvariate(0, 0.25) for t in WPS.values())
    e *= common * tail * tri(OVERHEAD)
    efforts.append(e)
    months.append(BASE_MONTHS * (e / BASE_PM) ** 0.55 * random.lognormvariate(0, 0.12))
    factors.append(e / BASE_PM)

se, sm, sf = sorted(efforts), sorted(months), sorted(factors)
out = {
 "n": N, "base_person_months_likely_quote": round(BASE_PM, 1), "base_months": BASE_MONTHS,
 "effort_pm": {k: round(q(se, p), 0) for k, p in (("p10", .1), ("p50", .5), ("p90", .9), ("p99", .99))},
 "months": {k: round(q(sm, p), 1) for k, p in (("p10", .1), ("p50", .5), ("p90", .9), ("p99", .99))},
 "calibration": {
   "median_overrun_factor": round(q(sf, .5), 2),
   "mean_overrun_factor": round(statistics.fmean(factors), 2),
   "p_overrun_gt_50pct": round(sum(f > 1.5 for f in factors) / N, 3),
   "p_overrun_gt_200pct": round(sum(f > 3.0 for f in factors) / N, 4),
 },
 "vendors": {},
}
for v, (rate, mult) in VENDORS.items():
    random.seed(sum(map(ord, v)))
    quote = BASE_PM * mult[1] * rate[1]
    costs, ok = [], 0
    for e, m in zip(efforts, months):
        c = e * tri(mult) * tri(rate)
        costs.append(c)
        ok += (c <= quote * CONTINGENCY) and (m <= BASE_MONTHS * CONTINGENCY)
    costs.sort()
    out["vendors"][v] = {
      "likely_quote_usd": round(quote, -4),
      "p10_usd": round(q(costs, .1), -4), "p50_usd": round(q(costs, .5), -4), "p90_usd": round(q(costs, .9), -4),
      "p_on_time_on_budget_full_scope": round(ok / N, 3),
    }
out["p_on_budget_only_effort"] = round(sum(f <= CONTINGENCY for f in factors) / N, 3)
out["p_on_time_only"] = round(sum(m <= BASE_MONTHS * CONTINGENCY for m in months) / N, 3)
here = os.path.dirname(os.path.abspath(__file__))
json.dump(out, open(os.path.join(here, "mc_results.json"), "w"), indent=1)
print(json.dumps(out, indent=1))
