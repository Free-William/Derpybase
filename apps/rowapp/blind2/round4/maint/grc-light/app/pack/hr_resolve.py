#!/usr/bin/env python3
"""Decide an HR feed disagreement: keep the person's owner, or take the feed's owner.

Usage: python3 pack/hr_resolve.py CONTROL keep|feed --by person:ID

Records who decided and when (owner_decision, owner_decided_by, owner_decided_on). Taking the feed's owner writes
the owner as a new value sourced to the resolution. Nothing else changes.
"""
import csv
import datetime as dt
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "engine"))
import rowapp  # noqa: E402

LOAD = os.path.join(HERE, "hr_load.csv")
CONFLICTS = os.path.join(HERE, "hr_conflicts.csv")


def main():
    cid, decision = sys.argv[1], sys.argv[2]
    by = sys.argv[sys.argv.index("--by") + 1]
    if decision not in ("keep", "feed"):
        raise SystemExit("decision must be keep or feed")
    conn, data = rowapp.build(HERE)
    if not any(r["entity"] == by and r["attr"] == "kind" and r["value"] == "person" for r in data["store"]):
        raise SystemExit("%s is not a person in the tool" % by)
    with open(CONFLICTS, newline="", encoding="utf-8") as f:
        rows = list(csv.DictReader(f))
    conf = [r for r in rows if r["control_id"] == cid and r["status"] == "open"]
    if not conf:
        raise SystemExit("no open HR feed disagreement for %s" % cid)
    c = conf[0]
    latest = max(r["learned_at"].rstrip("Z") for r in data["store"])
    now = dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M")
    when = (dt.datetime.fromisoformat(max(latest, now)) + dt.timedelta(minutes=1)).strftime("%Y-%m-%dT%H:%M")
    today = when[:10]
    eid = "control:" + cid
    batch = "hrres-%s-%s" % (when.replace("-", "").replace(":", "").replace("T", ""), cid)
    src = "HR feed conflict resolved by %s" % by
    out = [[batch, when, eid, "owner_decision", decision, src, "supplied", ""],
           [batch, when, eid, "owner_decided_by", by, src, "supplied", ""],
           [batch, when, eid, "owner_decided_on", today, src, "supplied", ""]]
    if decision == "feed":
        out.append([batch, when, eid, "owner", c["feed_owner"], src, "supplied", ""])
    new = not os.path.exists(LOAD)
    with open(LOAD, "a", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        if new:
            w.writerow(["batch", "learned_at", "entity", "attr", "value", "source", "origin", "valid_from"])
        w.writerows(out)
    for r in rows:
        if r is c:
            r.update(status="resolved", decision=decision, decided_by=by, decided_on=today)
    with open(CONFLICTS, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        w.writeheader()
        w.writerows(rows)
    print("%s: owner %s, decided by %s on %s" % (cid, "taken from the feed" if decision == "feed" else "kept", by, today))


if __name__ == "__main__":
    main()
