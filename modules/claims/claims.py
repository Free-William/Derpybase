# SPDX-License-Identifier: Apache-2.0
# DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
"""Claims: independent checks by default, scaled to the claim's stakes (standard Q2).

A claim is one row: what was said, where (with an exact quote that must still be there), its stakes kind and the model family that made it. The rules are rows too:
rules/stakes.csv gives each stakes kind a number and the independent checks it needs, rules/policy.csv holds the
threshold, rules/families.csv says which family is an agent, a person or a tool, rules/needs.csv says which kinds of
checker each need accepts. Code only reads the rows, adds the check rows the rules ask for, reruns reproduction
recipes and counts what is still unchecked.

  python modules/claims/claims.py plan          add a pending check row for every need of every claim at or above
                                                the threshold that has none yet (append only)
  python modules/claims/claims.py reproduce     rerun rows/reproduce.csv; fill pending reproduction checks
  python modules/claims/claims.py sign CLAIM NEED FAMILY VERDICT EVIDENCE
                                                record an independent check; refuses the maker's own family
  python modules/claims/claims.py check         CL1-CL10; exit 1 on an error or on any unchecked claim
  python modules/claims/claims.py check --stops pass only if the unchecked claims are exactly rows/stops.csv

Stdlib only.
"""
import csv
import datetime
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
CHECK_COLS = ["claim", "need", "refuse_family", "checked_by", "verdict", "evidence", "date"]
DONE = ("stands", "wrong")


def read(path):
    with open(path, newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def write(path, rows, cols):
    with open(path, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=cols, lineterminator="\n")
        w.writeheader()
        w.writerows(rows)


def load(here=HERE):
    d = {}
    for name in ("policy", "stakes", "families", "needs", "ops"):
        d[name] = read(os.path.join(here, "rules", name + ".csv"))
    for name in ("claims", "reproduce", "checks", "stops"):
        d[name] = read(os.path.join(here, "rows", name + ".csv"))
    return d


def threshold(d):
    for r in d["policy"]:
        if r["key"] == "threshold":
            return int(r["value"])
    return None


def needs_for(claim, d):
    """The independent checks a claim needs: none below the threshold or for an unknown kind."""
    t = threshold(d)
    kind = {r["kind"]: r for r in d["stakes"]}.get(claim["stakes_kind"])
    if t is None or kind is None or int(kind["stakes"]) < t or kind["needs"] in ("", "none"):
        return []
    return kind["needs"].split("|")


def plan(d, today=None):
    """Add a pending check row for every need without one. Returns the new rows (also appended to d['checks'])."""
    today = today or datetime.date.today().isoformat()
    have = {(c["claim"], c["need"]) for c in d["checks"]}
    new = []
    for cl in d["claims"]:
        for need in needs_for(cl, d):
            if (cl["claim"], need) not in have:
                new.append({"claim": cl["claim"], "need": need, "refuse_family": cl["made_by"], "checked_by": "",
                            "verdict": "pending", "evidence": "", "date": today})
                have.add((cl["claim"], need))
    d["checks"].extend(new)
    return new


def run_recipe(r, root=ROOT):
    rows = read(os.path.join(root, r["file"]))
    if r["where_column"]:
        rows = [x for x in rows if x.get(r["where_column"]) == r["where_value"]]
    if r["op"] == "count":
        return str(len(rows))
    if r["op"] == "sum":
        return str(sum(int(x[r["column"]]) for x in rows))
    if r["op"] == "value":
        return rows[0][r["column"]] if rows else ""
    raise ValueError("unknown op " + r["op"])


def reproduce(d, today=None, root=ROOT):
    """Rerun every recipe and fill pending reproduction checks. Returns [(claim, got, expect)]."""
    today = today or datetime.date.today().isoformat()
    out = []
    recipes = {r["claim"]: r for r in d["reproduce"]}
    for c in d["checks"]:
        r = recipes.get(c["claim"])
        if c["need"] != "reproduction" or r is None:
            continue
        got = run_recipe(r, root)
        out.append((c["claim"], got, r["expect"]))
        if c["verdict"] == "pending":
            c.update(checked_by="tool", verdict="stands" if got == r["expect"] else "wrong",
                     evidence="rows/reproduce.csv %s %s: got %s, claim says %s" % (r["op"], r["file"], got,
                                                                                  r["expect"]), date=today)
    return out


def sign(d, claim, need, family, verdict, evidence, today=None):
    """Record an independent check on a pending row. Raises ValueError when the rules refuse it."""
    fams = {f["family"]: f for f in d["families"]}
    kinds = {n["need"]: n["checker_kinds"].split("|") for n in d["needs"]}
    if family not in fams:
        raise ValueError("unknown family %s" % family)
    if verdict not in DONE:
        raise ValueError("verdict must be stands or wrong")
    if not evidence:
        raise ValueError("a check needs evidence")
    row = next((c for c in d["checks"] if c["claim"] == claim and c["need"] == need), None)
    if row is None:
        raise ValueError("no check row for %s %s (run plan first)" % (claim, need))
    if family == row["refuse_family"]:
        raise ValueError("refused: %s made %s, so %s cannot check it" % (family, claim, family))
    if fams[family]["kind"] not in kinds.get(need, []):
        raise ValueError("refused: %s needs a checker of kind %s, %s is a %s" % (
            need, "|".join(kinds.get(need, [])), family, fams[family]["kind"]))
    row.update(checked_by=family, verdict=verdict, evidence=evidence,
               date=today or datetime.date.today().isoformat())
    return row


def unchecked(d):
    """(claim, need) pairs at or above the threshold without a finished check row."""
    done = {(c["claim"], c["need"]) for c in d["checks"] if c["verdict"] in DONE}
    return sorted((cl["claim"], n) for cl in d["claims"] for n in needs_for(cl, d) if (cl["claim"], n) not in done)


def check(d, root=ROOT, stops=False):
    """Return [(code, where, message)] errors."""
    e = []
    t = threshold(d)
    if t is None:
        e.append(("CL1", "rules/policy.csv", "no threshold row: every claim would slip through unchecked"))
    for name, key in (("policy", "key"), ("stakes", "kind"), ("families", "family"), ("needs", "need"),
                      ("ops", "op"), ("reproduce", "claim"), ("stops", "claim")):
        for r in d[name]:
            if not (r.get("why") or "").strip():
                e.append(("CL2", name, "%s has no why" % r[key]))
    kinds = {r["kind"]: r for r in d["stakes"]}
    fams = {f["family"]: f for f in d["families"]}
    need_kinds = {n["need"]: n["checker_kinds"].split("|") for n in d["needs"]}
    for r in d["stakes"]:
        for n in r["needs"].split("|"):
            if n != "none" and n not in need_kinds:
                e.append(("CL3", "stakes " + r["kind"], "need %s is not in rules/needs.csv" % n))
    claims = {}
    for cl in d["claims"]:
        claims[cl["claim"]] = cl
        if cl["stakes_kind"] not in kinds:
            e.append(("CL3", cl["claim"], "stakes kind %s is not in rules/stakes.csv" % cl["stakes_kind"]))
        if cl["made_by"] not in fams:
            e.append(("CL3", cl["claim"], "maker family %s is not in rules/families.csv" % cl["made_by"]))
        path = os.path.join(root, cl["where"])
        if not os.path.exists(path):
            e.append(("CL10", cl["claim"], "where %s does not exist" % cl["where"]))
        elif not cl["quote"] or cl["quote"] not in open(path, encoding="utf-8").read():
            e.append(("CL10", cl["claim"], "the quote is no longer in %s: the doc changed, so recheck the claim"
                      % cl["where"]))
    have = {(c["claim"], c["need"]) for c in d["checks"]}
    for cl in d["claims"]:
        for n in needs_for(cl, d):
            if (cl["claim"], n) not in have:
                e.append(("CL4", cl["claim"], "needs a %s check row and has none (run plan)" % n))
    for c in d["checks"]:
        cl = claims.get(c["claim"])
        if cl is None:
            e.append(("CL5", c["claim"], "check row for a claim that is not in rows/claims.csv"))
            continue
        if c["refuse_family"] != cl["made_by"]:
            e.append(("CL5", c["claim"], "refuse_family %s is not the maker %s" % (c["refuse_family"], cl["made_by"])))
        if c["verdict"] in DONE:
            if c["checked_by"] == cl["made_by"]:
                e.append(("CL6", c["claim"], "checked by the maker's own family %s" % cl["made_by"]))
            elif fams.get(c["checked_by"], {}).get("kind") not in need_kinds.get(c["need"], []):
                e.append(("CL6", c["claim"], "%s check by %s, a checker kind it does not accept" % (
                    c["need"], c["checked_by"] or "nobody")))
            if not c["evidence"]:
                e.append(("CL6", c["claim"], "a finished check has no evidence"))
        if c["verdict"] == "wrong":
            e.append(("CL7", c["claim"], "the check found the claim wrong: fix the doc, then the claim row"))
    for r in d["reproduce"]:
        if r["op"] not in {o["op"] for o in d["ops"]}:
            e.append(("CL8", r["claim"], "unknown op %s" % r["op"]))
            continue
        c = next((x for x in d["checks"] if x["claim"] == r["claim"] and x["need"] == "reproduction"), None)
        if c and c["verdict"] == "stands" and c["checked_by"] == "tool":
            got = run_recipe(r, root)
            if got != r["expect"]:
                e.append(("CL8", r["claim"], "no longer reproduces: got %s, claim says %s" % (got, r["expect"])))
    left = unchecked(d)
    if stops:
        listed = sorted((s["claim"], s["need"]) for s in d["stops"])
        for p in sorted(set(left) - set(listed)):
            e.append(("CL9", p[0], "unchecked %s and not in rows/stops.csv" % p[1]))
        for p in sorted(set(listed) - set(left)):
            e.append(("CL9", p[0], "in rows/stops.csv but its %s check is done or not needed: drop the stop" % p[1]))
    else:
        for claim, need in left:
            e.append(("CL9", claim, "unchecked: its %s check is still open" % need))
    return e


def save(d, here=HERE):
    write(os.path.join(here, "rows", "checks.csv"), d["checks"], CHECK_COLS)


def main(argv):
    if not argv:
        print(__doc__)
        return 2
    d = load()
    cmd = argv[0]
    if cmd == "plan":
        new = plan(d)
        save(d)
        print("plan: %d new pending check rows" % len(new))
        return 0
    if cmd == "reproduce":
        out = reproduce(d)
        save(d)
        bad = [o for o in out if o[1] != o[2]]
        print("reproduce: %d recipes, %d match, %d differ" % (len(out), len(out) - len(bad), len(bad)))
        for claim, got, want in bad:
            print("  %s: got %s, claim says %s" % (claim, got, want))
        return 1 if bad else 0
    if cmd == "sign":
        try:
            sign(d, *argv[1:6])
        except (ValueError, TypeError) as x:
            print("sign: %s" % x)
            return 1
        save(d)
        print("sign: recorded")
        return 0
    if cmd == "check":
        stops = "--stops" in argv
        errs = check(d, stops=stops)
        above = [c for c in d["claims"] if needs_for(c, d)]
        left = unchecked(d)
        print("claims: %d, at or above threshold %s: %d, check rows: %d, unchecked: %d (%d claims)" % (
            len(d["claims"]), threshold(d), len(above), len(d["checks"]), len(left), len({c for c, _ in left})))
        for code, where, msg in errs:
            print("%s %s: %s" % (code, where, msg))
        return 1 if errs else 0
    print(__doc__)
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
