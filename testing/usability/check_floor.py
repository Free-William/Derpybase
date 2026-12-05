# SPDX-License-Identifier: Apache-2.0
# DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
"""The parity floor gate (Will, 2026-12-05): we never have less than the competition, and nothing sits nested more
deeply than it does there.

Reads parity_floor.csv (one row per authoring feature, with where it is and how many actions it takes from rest in
Tableau, in Power BI and in Studio) and the probe's measurements (results/probe.json). A row is:
  MEETS    Studio has it, at a depth no greater than the shallowest competitor, and its probe (if any) passes;
  DEEPER   Studio has it, but it takes more actions than the shallowest competitor;
  MISSING  a competitor has it and Studio doesn't;
  FAILED   the row's probe failed at one or more window sizes (the measurement beats the row's own claim);
  OPEN     Studio's depth is not measured yet (not a pass: unproven is not parity).

Modes:
  python check_floor.py            report, then ratchet against baseline.json: exit 1 only if a row that met the
                                   floor no longer does, or a new row is not at the floor. Known gaps don't block.
  python check_floor.py --gate     the hard gate: exit 1 unless every row MEETS. Use before any parity claim.
  python check_floor.py --self-test   proves the classifier rejects known-bad rows.
"""
import csv, json, os, sys

HERE = os.path.dirname(os.path.abspath(__file__))


def depth(v):
    v = (v or "").strip().lower()
    if v in ("", "-", "n/a"):
        return None          # the tool doesn't have it; it doesn't set the floor
    if v in ("missing", "unmeasured"):
        return v
    return int(v)


def classify(row, probes):
    comp = [d for d in (depth(row["tableau_depth"]), depth(row["powerbi_depth"])) if isinstance(d, int)]
    s = depth(row["studio_depth"])
    if not comp:
        return "MEETS", "no competitor has it"
    floor = min(comp)
    if s == "missing":
        return "MISSING", f"competitor depth {floor}, Studio has none"
    probe = (row.get("probe") or "").strip()
    if probe:
        p = probes.get(probe)
        if p is None:
            return "OPEN", f"probe {probe} has no result"
        if not p["pass"]:
            worst = next((d for d in p["detail"]), {})
            return "FAILED", f"probe {probe} failed, e.g. {json.dumps(worst)}"
    if s == "unmeasured":
        return "OPEN", "Studio's depth not measured yet"
    if s is None:
        return "MISSING", f"competitor depth {floor}, Studio has none"
    if s > floor:
        return "DEEPER", f"Studio {s} actions, competitor {floor}"
    return "MEETS", f"Studio {s} <= competitor {floor}"


def load(csv_path, probe_path):
    rows = list(csv.DictReader(open(csv_path, newline="", encoding="utf-8")))
    probes = json.load(open(probe_path))["probes"] if os.path.exists(probe_path) else {}
    return rows, probes


def self_test():
    ok = True
    def expect(row, probes, want):
        nonlocal ok
        got = classify(row, probes)[0]
        print(("ok  " if got == want else "BAD ") + f"{want:8} <- {row['feature']}")
        ok &= got == want
    base = dict(tableau_depth="1", powerbi_depth="1", studio_depth="1", probe="", feature="")
    expect({**base, "feature": "equal depth meets"}, {}, "MEETS")
    expect({**base, "studio_depth": "2", "feature": "known-bad: one action deeper"}, {}, "DEEPER")
    expect({**base, "studio_depth": "missing", "feature": "known-bad: absent"}, {}, "MISSING")
    expect({**base, "studio_depth": "unmeasured", "feature": "known-bad: unmeasured is not a pass"}, {}, "OPEN")
    expect({**base, "probe": "P", "feature": "known-bad: claimed depth but probe failed"}, {"P": {"pass": False, "detail": [{}]}}, "FAILED")
    expect({**base, "probe": "P", "feature": "known-bad: probe never ran"}, {}, "OPEN")
    expect({**base, "powerbi_depth": "0", "studio_depth": "1", "feature": "known-bad: floor is the SHALLOWEST tool"}, {}, "DEEPER")
    expect({**base, "tableau_depth": "-", "powerbi_depth": "-", "studio_depth": "missing", "feature": "nobody has it: no floor"}, {}, "MEETS")
    print("self-test", "passed" if ok else "FAILED")
    return 0 if ok else 1


def main(argv):
    if "--self-test" in argv:
        return self_test()
    rows, probes = load(os.path.join(HERE, "parity_floor.csv"), os.path.join(HERE, "results", "probe.json"))
    out, counts = [], {}
    for r in rows:
        st, why = classify(r, probes)
        counts[st] = counts.get(st, 0) + 1
        out.append((r["id"], st, r["feature"], why))
        print(f"{st:8} {r['id']}  {r['feature']}\n         {why}")
    print("\n" + ", ".join(f"{k} {v}" for k, v in sorted(counts.items())) + f"  ({len(rows)} rows)")
    not_met = {i for i, st, *_ in out if st != "MEETS"}
    if "--gate" in argv:
        print("GATE:", "clean" if not not_met else f"{len(not_met)} rows below the floor; no parity claim may be made")
        return 1 if not_met else 0
    bpath = os.path.join(HERE, "baseline.json")
    known = set(json.load(open(bpath))["below_floor"]) if os.path.exists(bpath) else set()
    regressed = sorted(not_met - known)
    healed = sorted(known - not_met)
    if healed:
        print("Now at the floor, remove from baseline.json:", ", ".join(healed))
    if regressed:
        print("RATCHET: below the floor and not a known gap:", ", ".join(regressed))
        return 1
    print(f"RATCHET: no regressions ({len(known & not_met)} known gaps left to close)")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
