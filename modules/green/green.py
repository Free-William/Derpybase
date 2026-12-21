"""Green Derpy: compute, energy, carbon and water as rows, and a ledger anyone can check (doc 30).

    python modules/green/green.py check                 # rows are sound (every number has a source, low<=mid<=high)
    python modules/green/green.py ledger [--tasks CSV]   # totals, ranges and the commitments, as text
    python modules/green/green.py route --site-kind local|clean|premium --deferrable 1 --est-wh 400 --kind eval
    python modules/green/green.py gate ANSWERS.csv       # an occasional new model: pass or refuse, with reasons
    python modules/green/green.py window HOURS.csv --hours 3   # the cleanest start hour for deferrable work
    python modules/green/green.py build [--out FILE]     # the green ledger page, drawn from the rows

Every estimate is a range (low, mid, high) with a method: measured (a wall meter), metered (watts x seconds on
our own box) or factor (tokens x a sourced factor). Carbon is location-based first. Nothing here is a measurement
of a provider's servers: providers mostly don't publish one (sources S14, S16), so their rows stay wide.
"""
import argparse
import csv
import os
import statistics
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROWS = os.path.join(HERE, "rows")
KINDS = ("local", "clean", "premium")
CLEAN_CEILING_G = 100      # a clean site reads under this many gCO2/kWh, or has hourly CFE of 90% or more
CLEAN_MIN_CFE = 0.90
HEAVY_WH = 50              # deferrable work estimated above this (mid) goes to a clean site and hour


def read(name, rows=ROWS):
    with open(os.path.join(rows, name), newline="", encoding="utf-8") as fh:
        return list(csv.DictReader(fh))


def load(rows=ROWS, tasks=None):
    d = {n: read(n + ".csv", rows) for n in ("sources", "factors", "sites", "commitments", "gate", "gate_results")}
    d["gate_answers"] = d.pop("gate_results")
    d["tasks"] = read(os.path.basename(tasks), os.path.dirname(tasks)) if tasks else read("demo_tasks.csv", rows)
    d["demo"] = not tasks
    return d


def num(v, default=0.0):
    try:
        return float(v)
    except (TypeError, ValueError):
        return default


def triple(row, stem):
    return tuple(num(row[stem + s]) for s in ("_low", "_mid", "_high"))


# ---------------------------------------------------------------- checks (each has a known-bad input in the tests)
def check(d):
    """Return the problems, empty when the rows are sound."""
    bad = []
    src = {s["id"] for s in d["sources"]}
    numeric = {"factors": [k for k in d["factors"][0] if "_wh_" in k or k == "cached_share_of_input_cost"] if d["factors"] else [],
               "sites": [k for k in d["sites"][0] if k.startswith(("grid_", "water_"))] if d["sites"] else [],
               "tasks": ["day", "tokens_in", "tokens_in_cached", "tokens_out", "watts", "seconds", "measured_wh"]}
    for table, cols in numeric.items():
        seen = set()
        for r in d[table]:
            if r.get("id") in seen:
                bad.append("%s %s: duplicate id" % (table, r.get("id")))
            seen.add(r.get("id"))
            for k in cols:
                v = str(r.get(k) or "").strip()
                if v and (num(v, -1) < 0):
                    bad.append("%s %s: %s is not a number of 0 or more (%r)" % (table, r.get("id"), k, v))
    for table in ("sources", "factors", "sites", "commitments", "gate", "tasks"):
        for r in d[table]:
            if None in r:
                bad.append("%s %s: more fields than the header (an unquoted comma?)" % (table, r.get("id")))
    for s in d["sources"]:
        if not s["url"].startswith("https://"):
            bad.append("%s: source has no https link" % s["id"])
        if not s["limit"].strip():
            bad.append("%s: source has no stated limit" % s["id"])
    for table, stems in (("factors", ("in_wh_per_1k", "out_wh_per_1k")),
                         ("sites", ("grid_g_per_kwh", "water_l_per_kwh"))):
        for r in d[table]:
            ids = [x for x in r["sources"].split(";") if x]
            if not ids:
                bad.append("%s %s: no source" % (table, r["id"]))
            for x in ids:
                if x not in src:
                    bad.append("%s %s: unknown source %s" % (table, r["id"], x))
            for stem in stems:
                lo, mid, hi = triple(r, stem)
                if not (0 <= lo <= mid <= hi):
                    bad.append("%s %s: %s is not low <= mid <= high" % (table, r["id"], stem))
    for r in d["sites"]:
        if r["kind"] not in KINDS:
            bad.append("site %s: kind %r is not one of %s" % (r["id"], r["kind"], "/".join(KINDS)))
        if r["kind"] == "clean" and num(r["grid_g_per_kwh_high"]) > CLEAN_CEILING_G:
            bad.append("site %s: called clean but its high reading passes %d g" % (r["id"], CLEAN_CEILING_G))
    sites = {s["id"] for s in d["sites"]}
    classes = {f["model_class"] for f in d["factors"]}
    gated = gate_passes(d)
    for t in d["tasks"]:
        if t["site"] not in sites:
            bad.append("task %s: unknown site %s" % (t["id"], t["site"]))
        if t["model_class"] not in classes:
            bad.append("task %s: unknown model class %s" % (t["id"], t["model_class"]))
        if num(t.get("tokens_in_cached")) > num(t.get("tokens_in")):
            bad.append("task %s: more cached input than input" % t["id"])
        if t.get("kind") == "train" and (not t.get("gate", "").strip() or t["gate"] not in gated):
            bad.append("task %s: training without a passed gate" % t["id"])
        if t.get("kind") == "train" and t["site"] in sites and \
                next(s for s in d["sites"] if s["id"] == t["site"])["kind"] != "clean":
            bad.append("task %s: training away from a clean site" % t["id"])
    return bad


# ---------------------------------------------------------------- estimates
def estimate(t, d):
    site = next(s for s in d["sites"] if s["id"] == t["site"])
    f = next(x for x in d["factors"] if x["model_class"] == t["model_class"])
    if num(t.get("measured_wh"), -1) >= 0 and str(t.get("measured_wh", "")).strip():
        w = num(t["measured_wh"])
        wh, method = (w, w, w), "measured"
    elif str(t.get("watts", "")).strip() and str(t.get("seconds", "")).strip():
        w = num(t["watts"]) * num(t["seconds"]) / 3600.0
        wh, method = (w * 0.8, w, w * 1.25), "metered"      # a software power reading, not a wall meter
    else:
        tin, cached, tout = num(t.get("tokens_in")), num(t.get("tokens_in_cached")), num(t.get("tokens_out"))
        share = num(f["cached_share_of_input_cost"], 1)
        fin, fout = triple(f, "in_wh_per_1k"), triple(f, "out_wh_per_1k")
        wh = tuple(((tin - cached) + cached * share) / 1000 * fin[i] + tout / 1000 * fout[i] for i in range(3))
        method = "factor" if (tin or tout) else "unmetered"
    g = triple(site, "grid_g_per_kwh")
    lw = triple(site, "water_l_per_kwh")
    return {"wh": wh, "g": tuple(wh[i] / 1000 * g[i] for i in range(3)),
            "ml": tuple(wh[i] * lw[i] for i in range(3)), "method": method, "kind": site["kind"]}


def total(ests, key):
    return tuple(sum(e[key][i] for e in ests) for i in range(3))


# ---------------------------------------------------------------- commitments
def metrics(d, ests):
    tasks = d["tasks"]
    n = len(tasks) or 1
    m = {}
    m["method_known"] = sum(1 for e in ests if e["method"] != "unmetered") / n
    m["local_share"] = sum(1 for e in ests if e["kind"] == "local") / n
    mt = [(t, e) for t, e in zip(tasks, ests) if t["model_class"] != "no-model"]
    m["model_local_share"] = (sum(1 for t, e in mt if e["kind"] == "local") / len(mt)) if mt else None
    prem = [(int(num(t["day"])), num(t["tokens_out"])) for t, e in zip(tasks, ests) if e["kind"] == "premium"]
    days = sorted({p[0] for p in prem})
    if len(days) >= 2:
        cut = days[len(days) // 2]
        first = [o for dy, o in prem if dy < cut]
        second = [o for dy, o in prem if dy >= cut]
        m["premium_out_trend"] = (statistics.median(second) / statistics.median(first)) if first and second and statistics.median(first) else None
    else:
        m["premium_out_trend"] = None
    deff = [e for t, e in zip(tasks, ests)
            if str(t.get("deferrable")) == "1" and e["kind"] != "local" and e["wh"][1] >= HEAVY_WH]
    m["deferrable_clean_share"] = (sum(1 for e in deff if e["kind"] == "clean") / len(deff)) if deff else None
    gated = gate_passes(d)
    m["train_without_gate"] = sum(1 for t in tasks if t.get("kind") == "train" and
                                  (not t.get("gate", "").strip() or t["gate"] not in gated))
    m["ranges_shown"] = sum(1 for e in ests if e["method"] and all(e[k][0] <= e[k][1] <= e[k][2]
                                                                  for k in ("wh", "g", "ml"))) / n
    return m


def states(d, m):
    out = []
    for c in d["commitments"]:
        v = m.get(c["metric"])
        if v is None:
            st = "not measured"
        else:
            ok = v >= num(c["target"]) if c["op"] == ">=" else v <= num(c["target"])
            st = "met" if ok else "not yet"
        out.append(dict(c, value=v, state=st))
    return out


# ---------------------------------------------------------------- routing, the window, the gate
import os as _os, sys as _sys  # Derpish fork (make_fork.py)
_dhome = [_d for _d in (_os.path.join(_os.path.dirname(_os.path.abspath(__file__)), "..", "..", "modules", "derpish", "findings", "fork-repo"), _os.environ.get("DERPISH_FORK_HOME", "")) if _d and _os.path.isfile(_os.path.join(_d, "dfork.py"))]
if _dhome or _os.environ.get("DERPISH_FORK_STRICT"):
    _sys.path.insert(0, _dhome[0] if _dhome else "")
    import dfork as _dfork
else:
    class _dfork:
        said = staticmethod(lambda program, scope: (lambda f: f))
@_dfork.said("route()", "code/fork/modules/green/green")
def route(kind, deferrable, est_wh, task_kind="work", gate_ok=False):
    """Where a task should run by default. Portable Derpy's switchboard tiers decide local vs premium;
    this adds the green rules on top. Returns (site kind, why)."""
    if task_kind == "train":
        if not gate_ok:
            return None, "refused: training needs a passed gate (M1-M8)"
        return "clean", "training runs only at a clean site, under its kWh cap"
    if deferrable and est_wh >= HEAVY_WH:
        if kind == "local":
            return "local", "deferrable and heavy (%.0f Wh mid) on our own box: run it in the cleanest hour (window)" % est_wh
        return "clean", "deferrable and heavy (%.0f Wh mid): wait for a clean site and hour" % est_wh
    if kind == "clean":
        return "clean", "asked for a clean site"
    if kind == "premium":
        return "premium", "asked for premium: allowed after local-first escalation (switchboard tier rules)"
    return "local", "local first: our boxes are already on"


def window(hours, length):
    """hours: rows with hour, g_per_kwh. The start hour of the cleanest run of `length` hours (wraps)."""
    hs = sorted(hours, key=lambda r: num(r["hour"], -1))
    if [num(r["hour"], -1) for r in hs] != list(range(len(hs))):
        raise ValueError("hours must be 0 to %d, each once" % (len(hs) - 1))
    if any(num(r["g_per_kwh"], -1) < 0 or not str(r["g_per_kwh"]).strip() for r in hs):
        raise ValueError("every hour needs a reading of 0 or more")
    vals = [num(r["g_per_kwh"]) for r in hs]
    if not vals or length < 1 or length > len(vals):
        raise ValueError("need between 1 and %d hours" % len(vals))
    best = min(range(len(vals)), key=lambda s: (sum(vals[(s + k) % len(vals)] for k in range(length)), s))
    return int(num(hs[best]["hour"])), sum(vals[(best + k) % len(vals)] for k in range(length)) / length


def gate_passes(d):
    return {a["gate_id"].strip() for a in d.get("gate_answers", [])
            if a.get("passed") == "1" and a.get("gate_id", "").strip()}


def gate(answers, questions):
    """answers: rows id, evidence, checker, checker_family, builder_family. Returns (passed, reasons)."""
    got = {a["id"]: a for a in answers}
    why = []
    for q in questions:
        a = got.get(q["id"])
        if not a or not a.get("evidence", "").strip():
            why.append("%s missing: %s" % (q["id"], q["question"]))
            continue
        if not a.get("checker", "").strip():
            why.append("%s has no checker" % q["id"])
        elif q["checker"] == "Will" and a["checker"].strip().lower() != "will":
            why.append("%s must be signed by Will" % q["id"])
        elif q["checker"].startswith("a model family other") and \
                a.get("checker_family", "").strip().lower() == a.get("builder_family", "").strip().lower():
            why.append("%s was checked by the builder's own model family" % q["id"])
    return (not why), why


# ---------------------------------------------------------------- the ledger and the page
def ledger(d):
    ests = [estimate(t, d) for t in d["tasks"]]
    m = metrics(d, ests)
    by = {k: {"n": 0, "wh": [0, 0, 0], "g": [0, 0, 0], "ml": [0, 0, 0]} for k in KINDS}
    for e in ests:
        b = by[e["kind"]]
        b["n"] += 1
        for key in ("wh", "g", "ml"):
            for i in range(3):
                b[key][i] += e[key][i]
    order = sorted(range(len(ests)), key=lambda i: (num(d["tasks"][i]["day"]), i))   # replay in recorded order
    return {"tasks": [dict(d["tasks"][i], est=ests[i]) for i in order], "gates_passed": sorted(gate_passes(d)),
            "total": {k: total(ests, k) for k in ("wh", "g", "ml")}, "by": by,
            "metrics": m, "commitments": states(d, m), "demo": d["demo"]}


@_dfork.said("fmt()", "code/fork/modules/green/green")
def fmt(r, unit):
    return "%.3g-%.3g %s (mid %.3g)" % (r[0], r[2], unit, r[1])


def build(d, out):
    led = ledger(d)
    data = {"ledger": led, "sources": d["sources"], "sites": d["sites"], "factors": d["factors"],
            "gate": d["gate"]}
    sys.path.insert(0, os.path.join(HERE, "..", "..", "semantic-layer", "ux", "pagekit"))
    import pagekit
    pagekit.write_data(os.path.join(HERE, "page.html"), out, data, marker="/*GREEN_DATA*/null")
    return out


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    sub = ap.add_subparsers(dest="cmd", required=True)
    for c in ("check", "ledger", "build"):
        p = sub.add_parser(c)
        p.add_argument("--tasks")
        if c == "build":
            p.add_argument("--out", default=os.path.join(HERE, "ledger.html"))
    p = sub.add_parser("route")
    p.add_argument("--site-kind", default="local", choices=KINDS)
    p.add_argument("--deferrable", type=int, default=0)
    p.add_argument("--est-wh", type=float, default=0)
    p.add_argument("--kind", default="work")
    p.add_argument("--gate-ok", action="store_true", help="the training task has a passed gate")
    p = sub.add_parser("gate")
    p.add_argument("answers")
    p.add_argument("--record", metavar="GATE_ID", help="on a pass, append the result to rows/gate_results.csv")
    p = sub.add_parser("window")
    p.add_argument("hours")
    p.add_argument("--hours", dest="length", type=int, default=3)
    a = ap.parse_args(argv)

    if a.cmd == "route":
        k, why = route(a.site_kind, a.deferrable, a.est_wh, a.kind, a.gate_ok)
        print((k or "refused") + ": " + why)
        return 0 if k else 1
    if a.cmd == "gate":
        ok, why = gate(read(os.path.basename(a.answers), os.path.dirname(os.path.abspath(a.answers))), read("gate.csv"))
        print("PASS: an occasional new model may be trained" if ok else "REFUSED:\n  " + "\n  ".join(why))
        if ok and a.record:
            with open(os.path.join(ROWS, "gate_results.csv"), "a", newline="", encoding="utf-8") as fh:
                csv.writer(fh).writerow([a.record, "1", os.path.basename(a.answers)])
        return 0 if ok else 1
    if a.cmd == "window":
        try:
            h, g = window(read(os.path.basename(a.hours), os.path.dirname(os.path.abspath(a.hours))), a.length)
        except ValueError as e:
            print("refused: %s" % e)
            return 1
        print("start at %02d:00 (mean %.0f gCO2/kWh over %d h)" % (h, g, a.length))
        return 0
    d = load(tasks=a.tasks)
    bad = check(d)
    if a.cmd == "check" or bad:
        print("\n".join(bad) if bad else "ok: %d sources, %d factors, %d sites, %d tasks" % (
            len(d["sources"]), len(d["factors"]), len(d["sites"]), len(d["tasks"])))
        return 1 if bad else 0
    if a.cmd == "ledger":
        led = ledger(d)
        print(("DEMO WEEK (invented tasks)\n" if led["demo"] else "") + "tasks %d" % len(led["tasks"]))
        print("energy  " + fmt(led["total"]["wh"], "Wh"))
        print("carbon  " + fmt(led["total"]["g"], "gCO2e, location-based"))
        print("water   " + fmt(led["total"]["ml"], "mL, on-site"))
        for k in KINDS:
            b = led["by"][k]
            print("  %-8s %3d tasks  %s" % (k, b["n"], fmt(b["wh"], "Wh")))
        for c in led["commitments"]:
            v = c["value"]
            print("%s %-44s %-12s %s" % (c["id"], c["title"], c["state"], "-" if v is None else "%.2f" % v))
        return 0
    print(build(d, a.out))
    return 0


if __name__ == "__main__":
    sys.exit(main())
