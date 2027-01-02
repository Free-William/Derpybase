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
  CLAIMED  the row says Studio is at the floor, but no probe measures it yet (new claims fail the ratchet and all claims fail the gate);
  OPEN     a depth is not measured yet (not a pass: unproven is not parity).

Probe results are bound to the page they measured (page_sha256); a missing or stale results/probe.json stops the
check rather than letting old numbers pass.

Modes:
  python check_floor.py            report, then ratchet against baseline.json: exit 1 only if a row that met the
                                   floor no longer does, or a new row is not at the floor. Known gaps don't block.
  python check_floor.py --gate     the hard gate: exit 1 unless every row MEETS (CLAIMED and OPEN fail). Use before
                                   any parity claim.
  --baseline PATH                  ratchet against this baseline (CI passes master's copy, so a PR can't add its own
                                   regression); the PR's own baseline.json may only shrink relative to it. A missing
                                   or empty PATH fails rather than falling back to the PR's own copy. When the
                                   baseline lists "claimed" (rows at the floor that no probe measures), that list
                                   ratchets too: no new unprobed claims, and it may only shrink.
  python check_floor.py --self-test   proves the classifier rejects known-bad rows.
"""
import csv, hashlib, json, os, sys
from pathlib import Path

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
    # A probe's depth is its worst window size (every size must be at the floor); the shallowest passing probe counts.
    per = [max(a) for a in ([d.get("actions") for d in probes[one]["detail"] if isinstance(d.get("actions"), int)]
                            for one in ids) if a]
    measured = per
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


def check_inputs(probes, limits):
    """Keep UI work observable even when the script's stated command depth stays constant."""
    problems = []
    for row in limits:
        name = row["probe"]
        details = probes.get(name, {}).get("detail", [])
        if not details:
            problems.append(f"{name}: no task measurements")
        for detail in details:
            events = detail.get("inputs") or {}
            for key, cap in row.items():
                if key == "probe":
                    continue
                n = events.get(key)
                if type(n) is not int or not 0 <= n <= int(cap):
                    problems.append(f"{name}: {key}={n}, expected 0..{cap}")
    return problems


def load(csv_path, probe_path, allow_stale=False):
    with open(csv_path, newline="", encoding="utf-8") as src:
        rows = list(csv.DictReader(src))
    mpath = os.path.join(os.path.dirname(csv_path), "probe_map.csv")
    if os.path.exists(mpath):
        with open(mpath, newline="", encoding="utf-8") as src:
            mappings = list(csv.DictReader(src))
        for m in mappings:
            for r in rows:
                if r["id"] == m["row"]:
                    r.setdefault("_mapped", []).append(m["probe"].strip())
    if not os.path.exists(probe_path):
        sys.exit(f"no probe results at {probe_path}: run node testing/usability/probe_workspace.js first")
    res = json.loads(Path(probe_path).read_text(encoding="utf-8"))
    page = os.path.join(HERE, "..", "..", res.get("page", ""))
    now = hashlib.sha256(Path(page).read_bytes()).hexdigest() if os.path.isfile(page) else None
    if (not now or res.get("page_sha256") != now) and not allow_stale:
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
    expect({**base, "_mapped": ["Q"], "feature": "known-bad: 1 action at one window size, 3 at another (audit3 AG-P0-12e)"}, {"Q": {"pass": True, "detail": [{"actions": 1}, {"actions": 3}]}}, "DEEPER")
    expect({**base, "tableau_depth": "-", "powerbi_depth": "-", "studio_depth": "missing", "feature": "nobody has it: no floor"}, {}, "MEETS")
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
    with open(os.path.join(HERE, "input_limits.csv"), newline="", encoding="utf-8") as src:
        problems = check_inputs(probes, csv.DictReader(src))
    if problems:
        print("Input checks failed:", *problems, sep="\n")
        if "--gate" in argv:
            return 1
    if "--gate" in argv:
        not_met = {i for i, st, *_ in out if st != "MEETS"}
        print("GATE:", "clean" if not not_met else f"{len(not_met)} rows below the floor; no parity claim may be made")
        return 1 if not_met else 0
    claimed = {i for i, st, *_ in out if st == "CLAIMED"}
    own = os.path.join(HERE, "baseline.json")
    if "--baseline" in argv:
        bpath = argv[argv.index("--baseline") + 1]
        if not os.path.exists(bpath) or os.path.getsize(bpath) == 0:
            print(f"RATCHET: no master baseline at {bpath}: refusing to ratchet against this PR's own copy")
            return 1
    else:
        bpath = own
    master = json.loads(Path(bpath).read_text(encoding="utf-8"))
    current = json.loads(Path(own).read_text(encoding="utf-8")) if bpath != own else None
    return ratchet(not_met, claimed, master, current) or int(bool(problems))


def ratchet(not_met, claimed, master, own=None):
    """1 if this run regressed against master's baseline: a row below the floor that isn't a known gap, a row newly
    CLAIMED without a probe (when master lists its claimed rows), or a PR baseline that grows either list."""
    known, known_claimed = set(master["below_floor"]), master.get("claimed")
    if own is not None:
        grown = sorted(set(own["below_floor"]) - known)
        if known_claimed is not None:
            grown += sorted(set(own.get("claimed", [])) - set(known_claimed))
        if grown:
            print("RATCHET: this PR adds known gaps or unprobed claims to baseline.json (it may only shrink):", ", ".join(grown))
            return 1
    regressed = sorted(not_met - known)
    healed = sorted(known - not_met)
    if healed:
        print("Now at the floor, remove from baseline.json:", ", ".join(healed))
    if regressed:
        print("RATCHET: below the floor and not a known gap:", ", ".join(regressed))
        return 1
    if known_claimed is not None:
        new_claims = sorted(claimed - set(known_claimed))
        probed = sorted(set(known_claimed) - claimed)
        if probed:
            print("Now measured by a probe, remove from baseline.json's claimed:", ", ".join(probed))
        if new_claims:
            print("RATCHET: CLAIMED at the floor with no probe, and not on master's list (add a probe):", ", ".join(new_claims))
            return 1
    print(f"RATCHET: no regressions ({len(known & not_met)} known gaps left to close, "
          f"{len(claimed)} rows CLAIMED without a probe)")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
