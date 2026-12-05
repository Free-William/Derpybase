#!/usr/bin/env python3
"""Load the nightly HR feed (control_id,owner_email) without overwriting what a person entered.

Usage: python3 pack/hr_feed_load.py feed.csv [--dry-run]

- A control with no owner yet takes the feed's owner (loads normally, source "HR feed").
- A feed row that agrees with the stored owner is skipped.
- A feed row that disagrees with an owner a person entered is NOT written. It is listed in pack/hr_conflicts.csv
  (both values, and where the stored one came from) for a person to decide with hr_resolve.py.
- Writes a report to out/hr_feed_report.txt. Rows go to pack/hr_load.csv (rows.csv format).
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
REPORT = os.path.join(HERE, "..", "out", "hr_feed_report.txt")
FEED_SOURCE = "HR feed (nightly)"


def current_owner(data, eid):
    rows = [r for r in data["store"] if r["entity"] == eid and r["attr"] == "owner" and not r["superseded_at"]]
    return rows[-1] if rows else None


def main():
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    dry = "--dry-run" in sys.argv
    feed = args[0]
    conn, data = rowapp.build(HERE)
    latest = max(r["learned_at"].rstrip("Z") for r in data["store"])
    base = max(latest, dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M"))
    base = dt.datetime.fromisoformat(base) + dt.timedelta(minutes=1)
    with open(feed, newline="", encoding="utf-8") as f:
        rows = list(csv.DictReader(f))
    existing_conf = set()
    if os.path.exists(CONFLICTS):
        with open(CONFLICTS, newline="", encoding="utf-8") as f:
            existing_conf = {r["control_id"] for r in csv.DictReader(f) if r["status"] == "open"}
    loaded, agreed, conflicts, rejected, new_conf, out_rows = [], [], [], [], [], []
    for n, row in enumerate(rows, start=2):
        cid = row["control_id"].strip()
        feed_owner = row["owner_email"].strip()
        eid = "control:" + cid
        if not any(r["entity"] == eid and r["attr"] == "kind" for r in data["store"]):
            rejected.append("line %d %s: not a control in the tool" % (n, cid))
            continue
        if not feed_owner:
            rejected.append("line %d %s: blank owner in the feed" % (n, cid))
            continue
        cur = current_owner(data, eid)
        if cur is None or cur["value"] == "":
            loaded.append(cid)
        elif cur["value"] == feed_owner:
            agreed.append(cid)
            continue
        else:
            stored_src = cur["source"]
            conflicts.append((cid, cur["value"], stored_src, feed_owner, n))
            if cid not in existing_conf:
                new_conf.append({"control_id": cid, "stored_owner": cur["value"], "stored_source": stored_src,
                                 "feed_owner": feed_owner, "feed_line": n, "status": "open",
                                 "decided_by": "", "decided_on": "", "decision": ""})
            continue
        out_rows.append(["hr-%s-%d" % (base.strftime("%Y%m%d%H%M"), n), "", eid, "owner", feed_owner, FEED_SOURCE,
                         "supplied", ""])
    text = ["HR feed load: %s" % os.path.relpath(feed)]
    text.append("Loaded (%d): %s" % (len(loaded), ", ".join(loaded) or "none"))
    text.append("Agree with the stored owner, skipped (%d): %s" % (len(agreed), ", ".join(agreed) or "none"))
    text.append("Disagree with an owner a person entered, not written, for a decision (%d):" % len(conflicts))
    for cid, have, src, want, n in conflicts:
        text.append("  %s: stored %r (source: %s); feed %r (line %d)" % (cid, have, src, want, n))
    text.append("Rejected (%d):" % len(rejected))
    text.extend("  " + r for r in rejected)
    report = "\n".join(text) + "\n"
    print(report, end="")
    if dry:
        return
    os.makedirs(os.path.dirname(REPORT), exist_ok=True)
    with open(REPORT, "w", encoding="utf-8") as f:
        f.write(report)
    # one batch per recorded minute: all feed rows of this run share one learned_at
    if out_rows:
        learned = base.strftime("%Y-%m-%dT%H:%M")
        for r in out_rows:
            r[1] = learned
        new = not os.path.exists(LOAD)
        with open(LOAD, "a", newline="", encoding="utf-8") as f:
            w = csv.writer(f)
            if new:
                w.writerow(["batch", "learned_at", "entity", "attr", "value", "source", "origin", "valid_from"])
            w.writerows(out_rows)
    if new_conf:
        new = not os.path.exists(CONFLICTS)
        with open(CONFLICTS, "a", newline="", encoding="utf-8") as f:
            w = csv.DictWriter(f, fieldnames=list(new_conf[0].keys()))
            if new:
                w.writeheader()
            w.writerows(new_conf)


if __name__ == "__main__":
    main()
