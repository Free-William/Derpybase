#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
# DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
"""Measure every eligible surface for every demo question, so the planner can choose on the fly by measured time.

  python measure_surfaces.py [--scale N] [--profile NAME] [--runs N] [--out results/measured-surfaces.csv]

Builds the semantic-layer demo store (kernel/semantic_demo.py: every architecture from one tall store), asks each
question once to learn which surfaces are eligible (meaning, holds and audience are settled first, so only HOW can
change), then forces each eligible surface in turn, best of N runs. A surface's answer must equal the static choice's
answer, or its row is written answers=not_checked and can never decide. Rows use the chooser shape shared with the
Derpish back-end chooser: chooser, subject, option, profile, size, ms, runs, measured_at, answers, receipt.
Then it replans with the rows loaded and prints where the measured choice differs from the static rank."""
import csv
import datetime
import json
import os
import platform
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "..", "kernel"))
import semantic_demo as demo  # noqa: E402
import semantic_layer as sl  # noqa: E402

FIELDS = ["chooser", "subject", "option", "profile", "size", "ms", "runs", "measured_at", "answers", "receipt"]


def questions():
    seen, out = set(), []
    for q in demo.WITNESS_REQUESTS + demo.POLYGLOT_QUESTIONS:
        key = json.dumps(q, sort_keys=True)
        if key not in seen:
            seen.add(key)
            out.append(q)
    return out


def timed(conn, req, runs):
    best, res = None, None
    for _ in range(runs):
        t0 = time.perf_counter()
        res = sl.plan(conn, req, record=False)
        t = (time.perf_counter() - t0) * 1000
        best = t if best is None else min(best, t)
    return res, best


def measure(conn, profile, runs):
    size = conn.execute("SELECT COUNT(*) FROM store").fetchone()[0]
    at = datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%MZ")
    rows, static = [], {}
    for q in questions():
        base = sl.plan(conn, q, record=False)
        if base.get("status") != "answered" or base["served_by"]["surface"] == "stitched":
            continue   # a stitched ratio is two plans, each measured on its own
        subject = sl.request_key(q)
        static[subject] = base["served_by"]["surface"]
        options = [base["served_by"]["surface"]] + [a["surface"] for a in base["alternatives"] if a["eligible"]]
        for opt in options:
            res, ms = timed(conn, dict(q, force_surface=opt), runs)
            same = res.get("status") == "answered" and res["rows"] == base["rows"]
            rows.append({"chooser": "surface", "subject": subject, "option": opt, "profile": profile, "size": size,
                         "ms": round(ms, 3), "runs": runs, "measured_at": at,
                         "answers": "witnessed_equal" if same else "not_checked", "receipt": "measure_surfaces.py"})
    return rows, static


def main(argv):
    opt = {argv[i]: argv[i + 1] for i in range(len(argv) - 1) if argv[i].startswith("--")}
    profile = opt.get("--profile", "%s-%s-%dcpu" % (platform.system().lower(), platform.machine(), os.cpu_count() or 1))
    runs = int(opt.get("--runs", "3"))
    conn, _ = demo.build(scale=int(opt.get("--scale", "1")))
    rows, static = measure(conn, profile, runs)
    out = opt.get("--out")
    if out:
        with open(out, "w", newline="", encoding="utf-8") as f:
            w = csv.DictWriter(f, fieldnames=FIELDS)
            w.writeheader()
            w.writerows(rows)
    sl.use_measured(conn, rows, profile)
    by = {}
    for r in rows:
        by.setdefault(r["subject"], {})[r["option"]] = r["ms"]
    changed, saved, total = 0, 0.0, 0.0
    print("%d questions, %d timings on %s, store of %d rows" % (len(static), len(rows), profile, rows[0]["size"]))
    for q in questions():
        subject = sl.request_key(q)
        if subject not in static:
            continue
        res = sl.plan(conn, q, record=False)
        pick = res["served_by"]["surface"]
        t_static, t_pick = by[subject][static[subject]], by[subject].get(pick, by[subject][static[subject]])
        total += t_static
        if pick != static[subject]:
            changed += 1
            saved += t_static - t_pick
            print("  %-60s static %-34s %7.2f ms -> measured %-30s %7.2f ms" % (subject[:60], static[subject], t_static, pick, t_pick))
    print("measured choice differs on %d of %d questions; %.1f of %.1f ms saved (%.0f%%)"
          % (changed, len(static), saved, total, 100 * saved / total if total else 0))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
