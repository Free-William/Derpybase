"""Score relate.py's proposals against Gearwell's planted busters (data/examples/gearwell, answer_key/busters_planted).

A proposal touches a buster when one of the records it rests on carries the buster's key (or an id the answer key
says is the same thing: a member's Medicare and Medicaid ids, a clinician's NPI as sent, a facility's CCN) in the
buster's feed, or, for a buster planted on a whole file ('*'), when it rests on that feed's file for that month.
The answer key is read here only, after the run; relate.py never sees it.

    python score.py --staging /tmp/gw/staging --answer /tmp/gw/answer_key --out /tmp/relate
"""
import argparse
import collections
import csv
import gzip
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import relate  # noqa: E402

SPEC = os.path.join(HERE, "..", "..", "data", "examples", "gearwell", "spec")


def gz(path):
    with gzip.open(path, "rt", newline="") as f:
        return list(csv.DictReader(f))


def aliases(answer):
    al = collections.defaultdict(set)
    for m in gz(os.path.join(answer, "members.csv.gz")):
        for c in ("mbi", "previous_mbi", "medicaid_id"):
            if m[c]:
                al[m["member_id"]].add(m[c])
    for c in gz(os.path.join(answer, "clinicians.csv.gz")):
        al[c["clinician_id"]] |= {c["true_npi"], c["npi_as_sent"]} - {""}
    for f in gz(os.path.join(answer, "facilities.csv.gz")):
        al[f["facility_id"]] |= {f["ccn"], f["npi"], f["ccn_after_chow"]} - {""}
    return al


def family(feed):
    return feed.rstrip("0123456789")


def feed_match(buster_feed, feed):
    """The same feed family (CCLF9's member id change shows up in CCLF8)."""
    return bool(feed) and family(feed) == family(buster_feed)


RULES = {"link", "map", "map row", "transform", "rule", "check", "meaning", "see also"}   # rows about metadata, not about records


def score(staging, answer, out):
    feeds = relate.load(staging)
    where = {}
    for feed, recs in feeds.items():
        for r in recs:
            where["%s:%s" % (r["_file"], r["_line"])] = (feed, r)
    al = aliases(answer)
    busters = [b for b in gz(os.path.join(answer, "busters_planted.csv.gz"))]
    by_value = collections.defaultdict(list)
    whole = collections.defaultdict(list)
    # a key that names one thing (a member, a claim) is matched in any month; a code (a diagnosis) only in its month
    entity = [b["key"] in al or (b["key"].isdigit() and len(b["key"]) >= 10) for b in busters]
    for i, b in enumerate(busters):
        if b["key"] == "*":
            whole[b["delivery_month"]].append(i)
        for k in {b["key"]} | al.get(b["key"], set()):
            if k != "*":
                by_value[k].append(i)
    with open(os.path.join(out, "proposals.csv"), newline="") as f:
        props = list(csv.DictReader(f))
    hits = collections.defaultdict(set)          # proposal -> buster rows
    for p in props:
        for ref in [e for e in p["evidence"].split("|") if e]:
            if ref in where:
                feed, rec = where[ref]
                for v in {v for k, v in rec.items() if not k.startswith("_") and v}:
                    for i in by_value.get(v.strip(), ()):
                        month = busters[i]["delivery_month"]
                        if feed_match(busters[i]["feed"], feed) and (month in ("", rec["_drop"]) or entity[i]):
                            hits[p["proposal"]].add(i)
                for i in whole.get(rec["_drop"], ()):
                    if feed_match(busters[i]["feed"], feed):
                        hits[p["proposal"]].add(i)
            else:              # a file named as evidence (drift)
                for i in whole.get(p["drop"], ()):
                    if feed_match(busters[i]["feed"], p["feed"]) and ref.strip():
                        hits[p["proposal"]].add(i)
    # the baseline: how often a record picked at random from the same feeds touches a buster under the same matching
    def touches(feed, rec):
        for v in {v for k, v in rec.items() if not k.startswith("_") and v}:
            for i in by_value.get(v.strip(), ()):
                if feed_match(busters[i]["feed"], feed) and (busters[i]["delivery_month"] in ("", rec["_drop"]) or entity[i]):
                    return True
        return any(feed_match(busters[i]["feed"], feed) for i in whole.get(rec["_drop"], ()))
    base = {feed: sum(touches(feed, r) for r in recs) / max(1, len(recs)) for feed, recs in feeds.items()}
    # a file-level proposal (drift) is matched against whole-file busters, so its chance is per drop, not per record
    drops_of = collections.defaultdict(set)
    for feed, recs in feeds.items():
        for r in recs:
            drops_of[feed].add(r["_drop"])
    base_file = {feed: sum(1 for d in ds if any(feed_match(busters[i]["feed"], feed) for i in whole.get(d, ())))
                 / max(1, len(ds)) for feed, ds in drops_of.items()}

    def by_chance(p):
        """The chance that a proposal touches a buster if its records were picked at random: one minus the chance
        that none of them does, over every record it names, in whichever feed each record is (cross-family review
        review: a k-record proposal was compared with a one-record baseline, and the other feed was ignored)."""
        miss, refs = 1.0, [e for e in p["evidence"].split("|") if e]
        for ref in refs:
            if ref in where:
                miss *= 1 - base.get(where[ref][0], 0)
            else:
                miss *= 1 - base_file.get(p["feed"], 0)
        return 1 - miss if refs else 0.0
    rows = []
    groups = collections.defaultdict(list)
    for p in props:
        groups[(p["relation"], p["action"])].append(p)
    for (rel, act), ps in sorted(groups.items()):
        touched = [p for p in ps if hits[p["proposal"]]]
        kinds = collections.Counter(busters[i]["buster"] for p in ps for i in hits[p["proposal"]])
        rule = act in RULES
        chance = sum(by_chance(p) for p in ps) / len(ps) if ps else 0
        rows.append({"relation": rel, "action": act, "proposals": len(ps), "chance": "" if act in RULES else round(chance, 3),
                     "touch_a_buster": "" if rule else len(touched),
                     "share": "" if rule else round(len(touched) / len(ps), 3),
                     "busters": " ".join("%s:%d" % kv for kv in sorted(kinds.items()))})
    found = collections.defaultdict(set)
    for p in props:
        for i in hits[p["proposal"]]:
            found[busters[i]["buster"]].add("%s/%s" % (p["relation"], p["action"]))
    planted = collections.Counter(b["buster"] for b in busters)
    touched_rows = collections.Counter(busters[i]["buster"] for i in set().union(*hits.values()) if hits) if hits else {}
    labels = {r["id"]: r["label"] for r in csv.DictReader(open(os.path.join(SPEC, "busters.csv"), newline=""))}
    per_buster = [{"buster": b, "label": labels.get(b, ""), "planted": n, "touched": touched_rows.get(b, 0),
                   "recall": round(touched_rows.get(b, 0) / n, 3), "found_by": " ".join(sorted(found.get(b, ())))}
                  for b, n in sorted(planted.items())]
    relate.write(os.path.join(out, "score.csv"), rows)
    members = os.path.join(out, "members.csv")
    if os.path.exists(members):      # decide.py ran: how clean is each decision's set of cases?
        relate.write(os.path.join(out, "score-decisions.csv"), score_decisions(members, hits, busters))
    relate.write(os.path.join(out, "score-busters.csv"), per_buster)
    return rows, per_buster


def score_decisions(members, hits, busters):
    """Per decision: how many of its cases touch a planted buster. A decision is only worth answering whole when its
    cases are alike: all touching (accept is safe), or none (the rule may still be right, its cases are noise)."""
    with open(members, newline="") as f:
        rows_ = list(csv.DictReader(f))
    by = collections.defaultdict(list)
    for m in rows_:
        if m["role"] == "case":
            by[m["decision"]].append(m["proposal"])
    out = []
    for d, ps in sorted(by.items()):
        t = sum(1 for p in ps if hits.get(p))
        share = t / len(ps)
        out.append({"decision": d, "cases": len(ps), "touch_a_buster": t, "share": round(share, 3),
                    "alike": "all" if share >= 0.9 else "none" if share <= 0.1 else "mixed",
                    "busters": " ".join(sorted({busters[i]["buster"] for p in ps for i in hits.get(p, ())}))})
    return out


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--staging", required=True)
    ap.add_argument("--answer", required=True)
    ap.add_argument("--out", required=True)
    a = ap.parse_args(argv)
    rows, per = score(a.staging, a.answer, a.out)
    for r in rows:
        print("%-10s %-14s %6d  touch %5s (%5s, chance %5s)  %s" % (r["relation"], r["action"], r["proposals"],
              r["touch_a_buster"], "" if r["share"] == "" else "%.1f" % (100 * r["share"]),
              "" if r["chance"] == "" else "%.1f" % (100 * r["chance"]), r["busters"][:90]))
    hit = [b for b in per if b["found_by"]]
    print("busters touched: %d of %d kinds" % (len(hit), len(per)))


if __name__ == "__main__":
    sys.exit(main())
