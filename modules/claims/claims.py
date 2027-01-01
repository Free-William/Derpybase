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
                                                record an independent check (stands, wrong or refused, with the
                                                evidence or reason); refuses the maker's own family; append only:
                                                it fills a pending row or adds a new one, never overwrites a verdict
  python modules/claims/claims.py check         CL1-CL11; exit 1 on an error or on any unchecked claim
  python modules/claims/claims.py check --stops pass only if the unchecked claims are exactly rows/stops.csv

Stdlib only.
"""
import csv
import datetime
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
CHECK_COLS = ["check", "claim", "need", "refuse_family", "checked_by", "verdict", "evidence", "date"]
DONE = ("stands", "wrong")
VERDICTS = DONE + ("refused",)
KEYS = (("policy", ("key",)), ("stakes", ("kind",)), ("families", ("family",)), ("needs", ("need",)),
        ("ops", ("op",)), ("claims", ("claim",)), ("checks", ("check",)), ("reproduce", ("claim",)),
        ("stops", ("claim", "need")))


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


def next_id(d):
    """The next check id: K plus one more than the highest number used so far."""
    nums = [int(c["check"][1:]) for c in d["checks"] if c.get("check", "")[1:].isdigit()]
    return "K%d" % (max(nums, default=0) + 1)


def plan(d, today=None):
    """Add a pending check row for every need without one. Returns the new rows (also appended to d['checks'])."""
    today = today or datetime.date.today().isoformat()
    have = {(c["claim"], c["need"]) for c in d["checks"]}
    new = []
    for cl in d["claims"]:
        for need in needs_for(cl, d):
            if (cl["claim"], need) not in have:
                new.append({"check": next_id(d), "claim": cl["claim"], "need": need, "refuse_family": cl["made_by"], "checked_by": "",
                            "verdict": "pending", "evidence": "", "date": today})
                have.add((cl["claim"], need))
                d["checks"].append(new[-1])
    return new


def source(root, name):
    base = os.path.realpath(root)
    path = os.path.realpath(os.path.join(base, name))
    if os.path.isabs(name) or os.path.commonpath([base, path]) != base or not os.path.isfile(path):
        raise ValueError("missing or outside repository: " + name)
    return path


def run_recipe(r, root=ROOT):
    with open(source(root, r["file"]), newline="", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        where = r["where_column"].split("|")
        values = r["where_value"].split("|") if len(where) > 1 else [r["where_value"]]
        if len(where) != len(values):
            raise ValueError("filter column/value count mismatch")
        for key in where + [r.get("column")]:
            if key and key not in (reader.fieldnames or []):
                raise ValueError("missing column " + key)
        rows = list(reader)
    if r["where_column"]:
        rows = [x for x in rows if all(x[k] == v for k, v in zip(where, values))]
    if r["op"] == "count":
        return str(len(rows))
    if r["op"] == "sum":
        return str(sum(int(x[r["column"]]) for x in rows))
    if r["op"] == "value":
        if len(rows) != 1:
            raise ValueError("value requires exactly one row")
        return rows[0][r["column"]]
    raise ValueError("unknown op " + r["op"])


def reproduce(d, today=None, root=ROOT):
    """Rerun every recipe and fill pending reproduction checks. Returns [(claim, got, expect)]."""
    today = today or datetime.date.today().isoformat()
    out = []
    for r in d["reproduce"]:
        got = run_recipe(r, root)
        out.append((r["claim"], got, r["expect"]))
        for c in d["checks"]:
            if c["claim"] != r["claim"] or c["need"] != "reproduction" or c["verdict"] != "pending":
                continue
            c.update(checked_by="tool", verdict="stands" if got == r["expect"] else "wrong",
                     evidence="rows/reproduce.csv %s %s: got %s, claim says %s" % (r["op"], r["file"], got,
                                                                                  r["expect"]), date=today)
    return out


def sign(d, claim, need, family, verdict, evidence, today=None):
    """Record an independent check. Append only: it fills the pending row the plan made, or adds a new row when that
    check already has a verdict; it never overwrites a verdict. Raises ValueError when the rules refuse it."""
    fams = {f["family"]: f for f in d["families"]}
    kinds = {n["need"]: n["checker_kinds"].split("|") for n in d["needs"]}
    if family not in fams:
        raise ValueError("unknown family %s" % family)
    if verdict not in VERDICTS:
        raise ValueError("verdict must be stands, wrong or refused")
    if not evidence.strip():
        raise ValueError("a check needs evidence (for a refusal, the reason)")
    rows = [c for c in d["checks"] if c["claim"] == claim and c["need"] == need]
    if not rows:
        raise ValueError("no check row for %s %s (run plan first)" % (claim, need))
    row = next((c for c in rows if c["verdict"] == "pending"), None)
    maker = next((cl for cl in d["claims"] if cl["claim"] == claim), None)
    if not maker or not maker["quote"].strip() or any(c["refuse_family"] != maker["made_by"] for c in rows):
        raise ValueError("missing claim, blank quote or inconsistent maker")
    if family == maker["made_by"]:
        raise ValueError("refused: %s made %s, so %s cannot check it" % (family, claim, family))
    if fams[family]["kind"] not in kinds.get(need, []):
        raise ValueError("refused: %s needs a checker of kind %s, %s is a %s" % (
            need, "|".join(kinds.get(need, [])), family, fams[family]["kind"]))
    if row is None:
        row = {"check": next_id(d), "claim": claim, "need": need, "refuse_family": rows[0]["refuse_family"]}
        d["checks"].append(row)
    row.update(checked_by=family, verdict=verdict, evidence=evidence,
               date=today or datetime.date.today().isoformat())
    return row


def verdicts(d):
    """{(claim, need): [verdict, ...]} over every row of every check, pending rows left out."""
    out = {}
    for c in d["checks"]:
        if c["verdict"] != "pending":
            out.setdefault((c["claim"], c["need"]), []).append(c["verdict"])
    return out


def unchecked(d):
    """(claim, need) pairs at or above the threshold not yet settled: settled means at least one verdict and every
    verdict row agrees on stands or on wrong. A refusal or a disagreement keeps the check open."""
    done = {k for k, v in verdicts(d).items() if len(set(v)) == 1 and v[0] in DONE}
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
    for name, cols in KEYS:
        seen = set()
        for r in d[name]:
            k = tuple(r.get(c, "") for c in cols)
            if k in seen:
                e.append(("CL11", name, "duplicate %s %s: an id must name one row" % ("/".join(cols), "/".join(k))))
            seen.add(k)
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
        try:
            path = source(root, cl["where"])
        except ValueError:
            e.append(("CL10", cl["claim"], "where %s does not exist" % cl["where"]))
        else:
            if cl["quote"].strip() and cl["quote"] in open(path, encoding="utf-8").read():
                continue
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
        if c["verdict"] not in VERDICTS + ("pending",):
            e.append(("CL6", c["claim"], "unknown verdict %s" % c["verdict"]))
        if c["verdict"] in VERDICTS:
            if c["checked_by"] == cl["made_by"]:
                e.append(("CL6", c["claim"], "checked by the maker's own family %s" % cl["made_by"]))
            elif fams.get(c["checked_by"], {}).get("kind") not in need_kinds.get(c["need"], []):
                e.append(("CL6", c["claim"], "%s check by %s, a checker kind it does not accept" % (
                    c["need"], c["checked_by"] or "nobody")))
            if not c["evidence"].strip():
                e.append(("CL6", c["claim"], "a %s check has no evidence or reason" % c["verdict"]))
        if c["verdict"] == "wrong":
            e.append(("CL7", c["claim"], "the check found the claim wrong: fix the doc, then the claim row"))
    recipes = {r["claim"] for r in d["reproduce"]}
    for cl in d["claims"]:
        if cl["stakes_kind"] == "number-in-docs" and cl["claim"] not in recipes:
            e.append(("CL8", cl["claim"], "a number in docs with no recipe in rows/reproduce.csv: it cannot be rerun"))
    for c in d["checks"]:
        if c["need"] == "reproduction" and c["checked_by"] == "tool" and c["verdict"] in VERDICTS \
                and c["claim"] not in recipes and c["claim"] in claims:
            e.append(("CL8", c["claim"], "signed by tool with no recipe to rerun"))
    for r in d["reproduce"]:
        if r["claim"] not in claims:
            e.append(("CL8", r["claim"], "recipe for a claim that is not in rows/claims.csv"))
        if r["op"] not in {o["op"] for o in d["ops"]}:
            e.append(("CL8", r["claim"], "unknown op %s" % r["op"]))
            continue
        if any(x["claim"] == r["claim"] and x["need"] == "reproduction" and x["verdict"] == "stands"
               for x in d["checks"]):
            try:
                got = run_recipe(r, root)
            except (OSError, ValueError, KeyError, TypeError, csv.Error) as err:
                e.append(("CL8", r["claim"], str(err)))
                continue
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
            sign(d, *argv[1:5], " ".join(argv[5:]))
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
        for c in d["checks"]:
            if c["verdict"] == "refused":
                print("refused %s %s by %s (%s): %s" % (c["claim"], c["need"], c["checked_by"], c["date"],
                                                        c["evidence"]))
        for code, where, msg in errs:
            print("%s %s: %s" % (code, where, msg))
        return 1 if errs else 0
    print(__doc__)
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
