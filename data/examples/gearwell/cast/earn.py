"""The report-breaker flag, earned: run each signal (rows/signals.csv, SQL over the pipeline's own work.db) and
flag the members where at least rows/flag.csv min_signals different signals fire. Nothing here knows which members
are in the cast: the point is to see whether our checks find them on their own.

    python earn.py --work ../pipeline/out --out out
"""
import argparse, csv, os, sqlite3, sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "pipeline"))


def rows(name):
    with open(os.path.join(HERE, "rows", name), newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def connect(work):
    import run    # the pipeline registers its SQL helpers (nd, ulower, lpad, ...) on a connection
    db = sqlite3.connect(os.path.join(work, "work.db"))
    for name in ("nd", "nx", "ulower", "num", "lpad"):
        fn = getattr(run, name, None)
        if fn:
            db.create_function(name, fn.__code__.co_argcount, fn)
    return db


def earn(db):
    hit = {}
    counts = []
    for s in rows("signals.csv"):
        try:
            ms = {r[0] for r in db.execute(s["sql"]) if r[0]}
        except sqlite3.OperationalError as e:
            raise SystemExit("signal %s: %s" % (s["signal"], e))
        counts.append((s["signal"], len(ms)))
        for m in ms:
            hit.setdefault(m, set()).add(s["signal"])
    return hit, counts


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--work", required=True)
    ap.add_argument("--out", default=os.path.join(HERE, "out"))
    a = ap.parse_args()
    os.makedirs(a.out, exist_ok=True)
    need = int({r["key"]: r["value"] for r in rows("flag.csv")}["min_signals"])
    hit, counts = earn(connect(a.work))
    with open(os.path.join(a.out, "earned.csv"), "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["medicaid_id", "signals", "n", "report_breaker"])
        for m in sorted(hit, key=lambda m: (-len(hit[m]), m)):
            w.writerow([m, " ".join(sorted(hit[m])), len(hit[m]), int(len(hit[m]) >= need)])
    for s, n in counts:
        print("%s %6d members" % (s, n))
    print("report breakers (>= %d signals): %d" % (need, sum(1 for v in hit.values() if len(v) >= need)))


if __name__ == "__main__":
    main()
