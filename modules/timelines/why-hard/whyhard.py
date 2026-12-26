# SPDX-License-Identifier: Apache-2.0
# DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
"""Why-hard: the timeline where every forced piece of code got asked "why can't this be data?". All rows:

  rows/steps.csv   the journey, one row per step (ids match the why-hard tree in modules/terrain/rows/nodes.csv)
  rows/roots.csv   the handful of root reasons code was forced, each owning host-reason kinds and one old answer
  rows/paths.csv   the paths the walk turned up, with a first try, a verdict and whether it was late
  rows/curation_steps.csv, lens.csv, responsible.csv   the curation-won re-walk, the two lenses compared, and what
                   the always-responsible Derpish has that ours doesn't
  rows/documents.csv   every kind of document that holds process or data, and the standards that curate it
  rows/gaps.csv    one row per host reason: what Derpish, architecture or data still lacks to take it over
The code only joins those rows to the architecture walk's measured host lines and checks them.

  python3 whyhard.py build   writes views/roots.csv (host lines per root)
  python3 whyhard.py check   W1-W12 below; exit 1 on any failure"""
import csv
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
WALK = os.path.join(ROOT, "tools", "data-in-code", "walk")
NODES = os.path.join(ROOT, "modules", "terrain", "rows", "nodes.csv")


def rd(path):
    return list(csv.DictReader(open(path, encoding="utf-8")))


def rows(name):
    return rd(os.path.join(HERE, "rows", name + ".csv"))


def kinds(root):
    return [k for k in root["kinds"].split("|") if k]


def roots_view():
    host = rd(os.path.join(WALK, "out", "host.csv"))
    total = sum(int(h["lines"]) for h in host)
    out = []
    for r in rows("roots"):
        n = sum(int(h["lines"]) for h in host if h["kind"] in kinds(r))
        out.append({"root": r["root"], "kinds": r["kinds"], "host lines": n,
                    "share": "%.1f%%" % (100.0 * n / total) if total else "0%", "answer": r["answer"],
                    "first try": r["first_try"]})
    return out, total


def check():
    fails = []
    steps, roots, paths = rows("steps"), rows("roots"), rows("paths")
    step_ids = {s["id"] for s in steps} | {c["id"] for c in rows("curation_steps")} | {"c.25.a"}
    root_ids = {r["root"] for r in roots}
    # W1: every host-reason kind the architecture walk names belongs to exactly one root
    owned = [k for r in roots for k in kinds(r)]
    for k in (h["kind"] for h in rd(os.path.join(WALK, "rows", "host_reasons.csv"))):
        if owned.count(k) != 1:
            fails.append("W1 host reason %r belongs to %d roots (want 1)" % (k, owned.count(k)))
    # W2: every step names a known root and is a node of the why-hard tree
    nodes = {n["id"] for n in rd(NODES) if n["tree"] == "why-hard"}
    for s in steps:
        if s["root"] not in root_ids:
            fails.append("W2 step %s names unknown root %r" % (s["id"], s["root"]))
        if s["id"] not in nodes:
            fails.append("W2 step %s is not in the why-hard tree" % s["id"])
    # W3: every path cites steps that exist and a known root; a late path cites at least two steps
    for p in paths:
        cited = p["from_steps"].split("|")
        missing = [c for c in cited if c not in step_ids]
        if missing:
            fails.append("W3 path %s cites missing steps %s" % (p["id"], missing))
        if p["root"] not in root_ids:
            fails.append("W3 path %s names unknown root %r" % (p["id"], p["root"]))
        if p["late"] == "yes" and len(cited) < 2:
            fails.append("W3 late path %s cites one step: late means it showed only by joining steps" % p["id"])
    # W4: a tried path points at evidence that exists
    for p in paths:
        if p["verdict"] == "tried":
            for e in p["evidence"].split(";"):
                if not os.path.exists(os.path.join(HERE, e.strip())):
                    fails.append("W4 path %s evidence %s is missing" % (p["id"], e.strip()))
    # W5: every root's eras are steps, and its first try is a path
    path_ids = {p["id"] for p in paths}
    for r in roots:
        for e in filter(None, r["eras"].split("|")):
            if e not in step_ids:
                fails.append("W5 root %s cites missing step %s" % (r["root"], e))
        for t in filter(None, r["first_try"].split("|")):
            if t not in path_ids:
                fails.append("W5 root %s first try %s is not a path" % (r["root"], t))
    # W6: every step says both sides of the change (language and hardware) and what our timeline did
    for s in steps:
        for col in ("language_change", "hardware_change", "our_timeline"):
            if not s[col].strip():
                fails.append("W6 step %s has no %s" % (s["id"], col))
    # W7: Will (12-25): anything that can't yet be Derpish, architecture and data is a gap for us to close, never a
    # resting place. Every host-reason kind has an open or closed gap row saying what is missing and which path closes it
    gaps = {g["kind"]: g for g in rows("gaps")}
    for k in (h["kind"] for h in rd(os.path.join(WALK, "rows", "host_reasons.csv"))):
        g = gaps.get(k)
        if not g or not g["missing"].strip() or g["status"] not in ("open", "closed"):
            fails.append("W7 host reason %r has no gap row saying what is missing" % k)
        elif g["path"] and g["path"] not in path_ids:
            fails.append("W7 gap %r names unknown path %r" % (k, g["path"]))
    # W8: the curation re-walk hangs off the curation-won tree
    cnodes = {n["id"] for n in rd(NODES) if n["tree"] == "curation-won"}
    for c in rows("curation_steps"):
        if c["id"] not in cnodes:
            fails.append("W8 curation step %s is not in the curation-won tree" % c["id"])
        if c["differs"] not in ("same", "sharper", "different", "none"):
            fails.append("W8 curation step %s: differs must be same, sharper, different or none" % c["id"])
    # W9: every lens row names a gap kind or a path, and says which lens explains it better
    for r in rows("lens"):
        known = (r["item"] in gaps) if r["kind"] == "gap" else (r["item"] in path_ids)
        if not known:
            fails.append("W9 lens row %s names no %s" % (r["item"], r["kind"]))
        if r["better"] not in ("data", "curation", "both"):
            fails.append("W9 lens row %s: better must be data, curation or both" % r["item"])
    # W10: what the always-responsible Derpish has that ours doesn't is a gap with a first step (Will 12-25 12:12Z)
    for r in rows("responsible"):
        if r["ours_today"] not in ("none", "partly", "yes"):
            fails.append("W10 %s: ours_today must be none, partly or yes" % r["id"])
        if r["ours_today"] != "yes" and not r["first_step"].strip():
            fails.append("W10 %s is a gap with no first step" % r["id"])
        # W11: the to-do list is measurable: each standard says how we'll know it's met, and 'yes' needs evidence
        if not r["measure"].strip() or not r["owner"].strip():
            fails.append("W11 %s has no measure or owner" % r["id"])
        if r["ours_today"] == "yes" and not r["evidence"].strip():
            fails.append("W11 %s is marked met with no evidence" % r["id"])
    # W12: Will (12-25 21:02Z): curation is not just code but any document that holds process or data someone may
    # look up later; every kind of document names standards that exist, and no standard layer is left without one
    std = {r["id"] for r in rows("responsible")}
    for d in rows("documents"):
        ids = [x for x in d["standards"].split("|") if x]
        if not ids or any(x not in std for x in ids):
            fails.append("W12 document kind %r names no known standard" % d["kind"])
        if d["holds"] not in ("process", "data", "both"):
            fails.append("W12 document kind %r: holds must be process, data or both" % d["kind"])
        if d["ours_today"] not in ("none", "partly", "yes"):
            fails.append("W12 document kind %r: ours_today must be none, partly or yes" % d["kind"])
    named = {x for d in rows("documents") for x in d["standards"].split("|")}
    for r in rows("responsible"):
        if r["layer"] == "documents" and r["id"] not in named:
            fails.append("W12 documents standard %s is named by no document kind" % r["id"])
    return fails


def standards_view():
    """The curation-first standards as one to-do list: the always-responsible gaps and the host-reason gaps."""
    out = [{"id": r["id"], "layer": r["layer"], "standard": r["has"], "status": r["ours_today"],
            "measure": r["measure"], "owner": r["owner"], "evidence": r["evidence"]} for r in rows("responsible")]
    out += [{"id": "H-" + g["kind"], "layer": "host code", "standard": g["missing"], "status": g["status"],
             "measure": "the walk counts no host lines of kind %s, or each has a rows twin checked equal" % g["kind"],
             "owner": "any", "evidence": ""} for g in rows("gaps")]
    return out


def build():
    st = standards_view()
    os.makedirs(os.path.join(HERE, "views"), exist_ok=True)
    with open(os.path.join(HERE, "views", "standards.csv"), "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(st[0]), lineterminator="\n")
        w.writeheader()
        w.writerows(st)
    met = sum(r["status"] in ("yes", "closed") for r in st)
    print("  curation-first standards: %d of %d met" % (met, len(st)))
    out, total = roots_view()
    os.makedirs(os.path.join(HERE, "views"), exist_ok=True)
    with open(os.path.join(HERE, "views", "roots.csv"), "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(out[0]), lineterminator="\n")
        w.writeheader()
        w.writerows(out)
    for r in out:
        print("  %-8s %6d  %6s  %s" % (r["root"], r["host lines"], r["share"], r["kinds"]))
    print("  total host lines %d" % total)


if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else "check"
    if cmd == "build":
        build()
    f = check()
    for x in f:
        print("FAIL", x)
    print("why-hard: %d steps, %d roots, %d paths, %s" % (len(rows("steps")), len(rows("roots")), len(rows("paths")),
                                                          "W1-W12 pass" if not f else "%d failures" % len(f)))
    sys.exit(1 if f else 0)
