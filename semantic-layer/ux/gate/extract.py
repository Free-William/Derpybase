#!/usr/bin/env python3
"""Copy what one Gearwell load did at the gate into rows/ (run.csv, drops.csv, held.csv, witness.csv, timing.csv).

    python ../../../data/examples/gearwell/pipeline/run.py --staging /tmp/gw/staging --answer /tmp/gw/answer_key \
        --meta /tmp/meta --work /tmp/gwp/s400 --box cloud
    python extract.py --work /tmp/gwp/s400

Every held or noted row keeps its feed, drop, file and line; what it said comes from the raw row itself, with the
columns named in rows/said.csv. Gearwell is invented data: see docs/33-how-we-make-synthetic-data.md.
"""
import re
import argparse, csv, os, sqlite3, subprocess

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(os.path.dirname(os.path.dirname(HERE)))


def rows(name):
    with open(os.path.join(HERE, "rows", name), newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def save(name, head, body):
    with open(os.path.join(HERE, "rows", name), "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f, lineterminator="\n"); w.writerow(head); w.writerows(body)


def check_feed(feed):
    if not re.fullmatch(r"[A-Za-z_][A-Za-z0-9_]*", feed):
        raise ValueError("invalid feed name %r" % feed)


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--work", required=True); a = ap.parse_args()
    db = sqlite3.connect(os.path.join(a.work, "work.db"))
    said = {r["feed"]: r for r in rows("said.csv")}
    feeds = [n[4:] for (n,) in db.execute("SELECT name FROM sqlite_master WHERE type='table' AND name LIKE 'raw_%' ORDER BY 1")]
    drops = []
    for f in feeds:
        check_feed(f)
        for d, n, h in db.execute("SELECT _drop, count(*), sum(_held IS NOT NULL) FROM raw_%s GROUP BY 1" % f):
            drops.append((d, f, n, h or 0))
    notes = {}
    for f, d, n in db.execute("SELECT feed, drop_month, count(*) FROM holds WHERE level='note' GROUP BY 1, 2"):
        notes[(d, f)] = n
    drops = sorted((d, f, n, h, notes.get((d, f), 0)) for d, f, n, h in drops)
    save("drops.csv", ["drop", "feed", "staged", "held", "noted"], drops)

    held = []
    def said_of(feed, r, cols):
        s = said.get(feed) or {}
        show = [c for c in (s.get("show") or "").split("|") if c]
        if not show: show = [c for c in cols if not c.startswith("_")][:5]
        get = lambda c: r[cols.index(c)] if c in cols else ""
        return (get(s["key"]) if s.get("key") else get(cols[0]), get(s["paid"]) if s.get("paid") else "",
                "; ".join("%s %s" % (c, get(c)) for c in show if get(c) != ""))
    for feed, d, file, line, check, code, reason, level in db.execute("SELECT * FROM holds ORDER BY drop_month, feed, line"):
        check_feed(feed)
        cols = [c[1] for c in db.execute("PRAGMA table_info(raw_%s)" % feed)]
        q = ("SELECT * FROM raw_%s WHERE _drop=? AND _held=? AND _file=?" % feed, (d, code, file)) if level == "file" else \
            ("SELECT * FROM raw_%s WHERE _drop=? AND _file=? AND _line=?" % feed, (d, file, line))
        for r in db.execute(*q):
            key, paid, s = said_of(feed, r, cols)
            held.append((d, feed, r[cols.index("_file")], r[cols.index("_line")], check, code, level, key, paid, s))
    save("held.csv", ["drop", "feed", "file", "line", "check", "code", "level", "key", "paid", "said"], held)
    for n in ("witness.csv", "timing.csv"):
        with open(os.path.join(a.work, n), newline="") as f: body = list(csv.reader(f))
        save(n, body[0], body[1:])
    paid = {src: v for src, v in db.execute("SELECT src, round(sum(paid), 2) FROM c_claim GROUP BY 1")}
    commit = subprocess.run(["git", "rev-parse", "--short", "HEAD"], cwd=REPO, capture_output=True, text=True).stdout.strip()
    members = db.execute("SELECT count(*) FROM c_member").fetchone()[0]
    save("run.csv", ["what", "value"], [("commit", commit), ("members", members), ("drops", len({d for d, *_ in drops})),
         ("feeds", len(feeds)), ("staged", sum(r[2] for r in drops)), ("paid_A_B_D_M", round(sum(paid.get(s, 0) for s in "ABDM"), 2))])
    print("rows written: %d drop-feeds, %d held or noted rows" % (len(drops), len(held)))


if __name__ == "__main__":
    main()
