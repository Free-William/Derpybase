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
  CLAIMED  the row says Studio is at the floor, but no probe measures it yet (the ratchet accepts it; the gate doesn't);
  OPEN     a depth is not measured yet (not a pass: unproven is not parity).

Probe results are bound to the page they measured (page_sha256); a missing or stale results/probe.json stops the
check rather than letting old numbers pass.

Modes:
  python check_floor.py            report, then ratchet against baseline.json: exit 1 only if a row that met the
                                   floor no longer does, or a new row is not at the floor. Known gaps don't block.
  python check_floor.py --gate     the hard gate: exit 1 unless every row MEETS (CLAIMED and OPEN fail). Use before
                                   any parity claim.
  --baseline PATH                  ratchet against this baseline (CI passes master's copy, so a PR can't add its own
                                   regression); the PR's own baseline.json may only shrink relative to it.
  python check_floor.py --self-test   proves the classifier rejects known-bad rows.
"""
import csv, hashlib, json, os, sys

HERE = os.path.dirname(os.path.abspath(__file__))


def depth(v):
    v = (v or "").strip().lower()
    if v in ("", "-", "n/a"):
        return None          # the tool doesn't have it; it doesn't set the floor
    if v in ("missing", "unmeasured"):
        return v
    return int(v)


def classify(row, probes):
    both = (depth(row["tableau_depth"]), depth(row["powerbi_depth"]))
    if any(isinstance(d, str) for d in both):
        return "OPEN", "a competitor's depth is not measured yet"
    comp = [d for d in both if isinstance(d, int)]
    s = depth(row["studio_depth"])
    if not comp:
        return "MEETS", "no competitor has it"
    floor = min(comp)
    if s == "missing":
        return "MISSING", f"competitor depth {floor}, Studio has none"
    # A row's probes: its own column plus any task probes mapped to it in probe_map.csv (all must pass).
    ids = [x for x in [(row.get("probe") or "").strip()] + list(row.get("_mapped", [])) if x]
    probe = ";".join(ids)
    for one in ids:
        p = probes.get(one)
        if p is None:
            return "OPEN", f"probe {one} has no result"
        if not p["pass"]:
            worst = next((d for d in p["detail"]), {})
            return "FAILED", f"probe {one} failed, e.g. {json.dumps(worst)}"
    measured = [d.get("actions") for one in ids for d in probes[one]["detail"] if isinstance(d.get("actions"), int)]
    if measured and isinstance(s, int) and min(measured) > s:
        return "DEEPER", f"the row claims {s} actions, but its probes took at least {min(measured)}"
    if measured and min(measured) > floor:
        return "DEEPER", f"probes took {min(measured)} actions, competitor {floor}"
    if s == "unmeasured" and measured:
        s = min(measured)
    if s == "unmeasured":
        return "OPEN", "Studio's depth not measured yet"
    if s is None:
        return "MISSING", f"competitor depth {floor}, Studio has none"
    if s > floor:
        return "DEEPER", f"Studio {s} actions, competitor {floor}"
    if not probe:
        return "CLAIMED", f"Studio {s} <= competitor {floor}, as written; no probe measures it yet"
    return "MEETS", f"Studio {s} <= competitor {floor}, and probe {probe} passes"


def load(csv_path, probe_path, allow_stale=False):
    rows = list(csv.DictReader(open(csv_path, newline="", encoding="utf-8")))
    mpath = os.path.join(os.path.dirname(csv_path), "probe_map.csv")
    if os.path.exists(mpath):
        for m in csv.DictReader(open(mpath, newline="", encoding="utf-8")):
            for r in rows:
                if r["id"] == m["row"]:
                    r.setdefault("_mapped", []).append(m["probe"].strip())
    if not os.path.exists(probe_path):
        sys.exit(f"no probe results at {probe_path}: run node testing/usability/probe_workspace.js first")
    res = json.load(open(probe_path))
    page = os.path.join(HERE, "..", "..", res.get("page", ""))
    now = hashlib.sha256(open(page, "rb").read()).hexdigest() if os.path.exists(page) else None
    if res.get("page_sha256") != now and not allow_stale:
        sys.exit(f"probe results are stale: they measured {res.get('page')} at {str(res.get('page_sha256'))[:12]}, "
                 f"the file is now {str(now)[:12]}. Re-run the probe (or pass --allow-stale to read old numbers).")
    return rows, res["probes"]


def self_test():
    ok = True
    def expect(row, probes, want):
        nonlocal ok
        got = classify(row, probes)[0]
        print(("ok  " if got == want else "BAD ") + f"{want:8} <- {row['feature']}")
        ok &= got == want
    base = dict(tableau_depth="1", powerbi_depth="1", studio_depth="1", probe="", feature="")
    expect({**base, "probe": "P", "feature": "equal depth, probe passes: meets"}, {"P": {"pass": True, "detail": [{}]}}, "MEETS")
    expect({**base, "feature": "known-bad: equal depth but nothing measures it"}, {}, "CLAIMED")
    expect({**base, "tableau_depth": "unmeasured", "powerbi_depth": "-", "feature": "known-bad: competitor unmeasured"}, {}, "OPEN")
    expect({**base, "studio_depth": "2", "feature": "known-bad: one action deeper"}, {}, "DEEPER")
    expect({**base, "studio_depth": "missing", "feature": "known-bad: absent"}, {}, "MISSING")
    expect({**base, "studio_depth": "unmeasured", "feature": "known-bad: unmeasured is not a pass"}, {}, "OPEN")
    expect({**base, "probe": "P", "feature": "known-bad: claimed depth but probe failed"}, {"P": {"pass": False, "detail": [{}]}}, "FAILED")
    expect({**base, "probe": "P", "feature": "known-bad: probe never ran"}, {}, "OPEN")
    expect({**base, "probe": "P", "_mapped": ["Q"], "feature": "known-bad: own probe passes, mapped task probe fails"}, {"P": {"pass": True, "detail": [{}]}, "Q": {"pass": False, "detail": [{}]}}, "FAILED")
    expect({**base, "_mapped": ["Q"], "feature": "a mapped task probe alone can make a row MEET"}, {"Q": {"pass": True, "detail": [{}]}}, "MEETS")
    expect({**base, "_mapped": ["Q"], "feature": "known-bad: row claims 1 action, probe needed 2"}, {"Q": {"pass": True, "detail": [{"actions": 2}]}}, "DEEPER")
    expect({**base, "studio_depth": "2", "powerbi_depth": "2", "tableau_depth": "2", "_mapped": ["Q", "R"], "feature": "the shallowest passing path counts"}, {"Q": {"pass": True, "detail": [{"actions": 2}]}, "R": {"pass": True, "detail": [{"actions": 1}]}}, "MEETS")
    expect({**base, "powerbi_depth": "0", "studio_depth": "1", "feature": "known-bad: floor is the SHALLOWEST tool"}, {}, "DEEPER")
    expect({**base, "tableau_depth": "-", "powerbi_depth": "-", "studio_depth": "missing", "feature": "nobody has it: no floor"}, {}, "MEETS")
    # Row-table integrity for P51 principles and self-falsifying fault definitions (C22)
    pf_rows = list(csv.DictReader(open(os.path.join(HERE, "parity_floor.csv"), newline="", encoding="utf-8")))
    pf_ids = {r["id"] for r in pf_rows}
    known_probes = {r["probe"].strip() for r in pf_rows if r.get("probe", "").strip()}
    pm_path = os.path.join(HERE, "probe_map.csv")
    if os.path.exists(pm_path):
        for m in csv.DictReader(open(pm_path, newline="", encoding="utf-8")):
            known_probes.add(m["probe"].strip())
    pr_path = os.path.join(HERE, "floor_principles.csv")
    if os.path.exists(pr_path):
        pr_rows = list(csv.DictReader(open(pr_path, newline="", encoding="utf-8")))
        pr_bad = [r.get("row", "") for r in pr_rows if r.get("row") not in pf_ids or r.get("probe") not in known_probes or r.get("stance") not in ("follows", "bends") or not r.get("why", "").strip() or not r.get("above_floor_how", "").strip()]
        print(("ok  " if not pr_bad and pr_rows else "BAD ") + f"floor_principles.csv ({len(pr_rows)} rows, {len(pr_bad)} bad)")
        ok &= (not pr_bad and bool(pr_rows))
    fl_path = os.path.join(HERE, "floor_faults.csv")
    if os.path.exists(fl_path):
        fl_rows = list(csv.DictReader(open(fl_path, newline="", encoding="utf-8")))
        fl_bad = [r.get("probe", "") for r in fl_rows if r.get("row") not in pf_ids or r.get("probe") not in known_probes or not r.get("find", "").strip() or r.get("find") == r.get("replace")]
        print(("ok  " if not fl_bad and fl_rows else "BAD ") + f"floor_faults.csv ({len(fl_rows)} rows, {len(fl_bad)} bad)")
        ok &= (not fl_bad and bool(fl_rows))
    print("self-test", "passed" if ok else "FAILED")
    return 0 if ok else 1


def main(argv):
    if "--self-test" in argv:
        return self_test()
    rows, probes = load(os.path.join(HERE, "parity_floor.csv"), os.path.join(HERE, "results", "probe.json"), "--allow-stale" in argv)
    out, counts = [], {}
    for r in rows:
        st, why = classify(r, probes)
        counts[st] = counts.get(st, 0) + 1
        out.append((r["id"], st, r["feature"], why))
        print(f"{st:8} {r['id']}  {r['feature']}\n         {why}")
    print("\n" + ", ".join(f"{k} {v}" for k, v in sorted(counts.items())) + f"  ({len(rows)} rows)")
    not_met = {i for i, st, *_ in out if st not in ("MEETS", "CLAIMED")}
    if "--gate" in argv:
        not_met = {i for i, st, *_ in out if st != "MEETS"}
        print("GATE:", "clean" if not not_met else f"{len(not_met)} rows below the floor; no parity claim may be made")
        return 1 if not_met else 0
    own = os.path.join(HERE, "baseline.json")
    bpath = argv[argv.index("--baseline") + 1] if "--baseline" in argv else own
    if not os.path.exists(bpath) or os.path.getsize(bpath) == 0:
        bpath = own          # the first PR that adds the floor has no baseline on master yet
    known = set(json.load(open(bpath))["below_floor"]) if os.path.exists(bpath) else set()
    if bpath != own and os.path.exists(own):
        grown = sorted(set(json.load(open(own))["below_floor"]) - known)
        if grown:
            print("RATCHET: this PR adds known gaps to baseline.json (it may only shrink):", ", ".join(grown))
            return 1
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
