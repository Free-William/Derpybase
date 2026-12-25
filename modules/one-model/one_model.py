"""One model, not a team: what a single cloud agent, a local box or free tiers could have managed of our month.

Everything here is rows (rows/, replays/); this file only checks them and adds up the replays.

  python one_model.py tally     replay hits per round and arm, held-out and in-sample apart
  python one_model.py check     every reference resolves and every number quoted in rows adds up
"""
import csv
import hashlib
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROWS = os.path.join(HERE, "rows")
REPLAYS = os.path.join(HERE, "replays")
COVERS = os.path.join(HERE, "..", "pocket-kin", "rows", "covers.csv")
POINTS = {"hit": 1.0, "partial": 0.5, "miss": 0.0}
FIT = {"yes", "partly", "no"}


def rows(path):
    with open(path, encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f))


def R(name):
    return rows(os.path.join(ROWS, name + ".csv"))


def truth():
    return rows(os.path.join(REPLAYS, "sealed", "ground-truth.csv"))


def tally():
    """{(round, arm): {"held-out"|"in-sample": [points, items]}} from replays/results.csv."""
    group = {c["case"]: c["in_card"] for c in rows(os.path.join(REPLAYS, "cases.csv"))}
    out = {}
    for r in rows(os.path.join(REPLAYS, "results.csv")):
        g = out.setdefault((int(r["round"]), r["arm"]), {}).setdefault(group[r["case"]], [0.0, 0])
        g[0] += POINTS[r["verdict"]]
        g[1] += 1
    return out


def reviews_of(author):
    """(same-family reviews, holds), (other-family reviews, holds) for one author family."""
    same, other = [0, 0], [0, 0]
    for r in R("review-mining"):
        if r["author_family"] != author:
            continue
        t = same if r["same_family"] == "yes" else other
        t[0] += int(r["reviews"])
        t[1] += int(r["reviews_with_hold_or_changes"])
    return same, other


def check():
    errs = []
    setups = {r["setup"] for r in R("setups")}
    work = {r["work"] for r in R("work")}
    covers = {(r["member"], r["cover"]) for r in rows(COVERS)}
    for r in R("fit"):
        if r["setup"] not in setups:
            errs.append("fit: unknown setup %s" % r["setup"])
        for w in work:
            if r.get(w) not in FIT:
                errs.append("fit %s: %s must be yes, partly or no" % (r["setup"], w))
        for c in filter(None, r["covers"].split("|")):
            if tuple(c.split(":", 1)) not in covers:
                errs.append("fit %s: unknown cover %s" % (r["setup"], c))
    for r in R("strengths"):
        if r["cover"] and tuple(r["cover"].split(":", 1)) not in covers:
            errs.append("strengths %s: unknown cover %s" % (r["id"], r["cover"]))
    fams = {"claude", "openai", "gemini", "all"}
    for r in rows(COVERS):
        if r["learned_from"] not in fams or not r["tested"]:
            errs.append("covers %s/%s: learned_from must be a family and tested must say how far it was tested" % (r["member"], r["cover"]))
    # the sealed ground truth is the one whose hash was posted before any replay ran
    sealed = {l.split()[1]: l.split()[0] for l in open(os.path.join(REPLAYS, "sealed", "ground-truth.sha256")) if l.strip()}
    for name, sha in sealed.items():
        with open(os.path.join(REPLAYS, "sealed", name), "rb") as f:
            if hashlib.sha256(f.read()).hexdigest() != sha:
                errs.append("sealed %s no longer matches its posted hash" % name)
    items = {(t["case"], t["item"]) for t in truth()}
    for r in rows(os.path.join(REPLAYS, "results.csv")):
        if (r["case"], r["item"]) not in items or r["verdict"] not in POINTS:
            errs.append("results: %s %s %s is not a ground-truth item or verdict" % (r["case"], r["item"], r["verdict"]))
    # every (case, arm) that was scored keeps the report it was scored from
    for n, arm in sorted({(r["case"], r["arm"]) for r in rows(os.path.join(REPLAYS, "results.csv"))}):
        if not os.path.exists(os.path.join(REPLAYS, "reports", "%s-%s.md" % (n, arm))):
            errs.append("replays: report %s-%s missing" % (n, arm))
    # repo paths cited in the rows must exist (team-folder paths start with Discussions/ and are not checked)
    repo = os.path.normpath(os.path.join(HERE, "..", ".."))
    cited = [os.path.join(HERE, "rows", f) for f in os.listdir(os.path.join(HERE, "rows")) if f.endswith(".csv")]
    cited.append(os.path.join(repo, "modules", "pocket-kin", "rows", "covers.csv"))
    for path in cited:
        for m in re.finditer(r"(?<![\w/.-])((?:modules|tools|pages)/[\w./-]*\w)", open(path, encoding="utf-8").read()):
            if not os.path.exists(os.path.join(repo, m.group(1))):
                errs.append("%s cites %s, which is not in the repo" % (os.path.basename(path), m.group(1)))
    # numbers quoted in the rows must come from review-mining.csv
    same, other = reviews_of("claude")
    quoted = "%d of %d" % (other[1], other[0])
    if not any(quoted in r["what"] for r in R("strengths")):
        errs.append("strengths N01 must quote other families' holds on Claude PRs as '%s'" % quoted)
    if same[1] != 0 and any("no holds in %d" % same[0] in r["what"] for r in R("strengths")):
        errs.append("strengths N01 says no same-family holds but review-mining has %d" % same[1])
    return errs


if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else "check"
    if cmd == "tally":
        for (rnd, arm), g in sorted(tally().items()):
            print("round %d arm %s: " % (rnd, arm) + "; ".join("%s %.1f of %d" % (k, v[0], v[1]) for k, v in sorted(g.items())))
    else:
        e = check()
        print("\n".join(e) or "one-model rows check: ok")
        sys.exit(1 if e else 0)
