"""The SQL twin of relate.py: the same counts, written as SQL rows (rows/checks.csv) over tall cells.

relate.py is the code; rows/checks.csv says what each relation counts, in SQL over one tall table of cells (one row
per record and column). check() loads the drops into that table, runs every check row for every rule the engine
proposed, and reports where the two disagree. An empty disagreement list is the twin check (U6: never code alone).
"""
import collections
import csv
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import db  # noqa: E402
import relate  # noqa: E402

CHECKS = {(r["relation"], r["action"]): r["sql"] for r in relate.rows("checks.csv")}
NORMS = {r["normalizer"]: r["sql"] for r in relate.NORMALIZERS if r["kind"] == "sql"}


def tall(feeds):
    conn = db.connect()
    norm = relate.Norm()
    rows = []
    rid = 0
    for feed, recs in feeds.items():
        for r in recs:
            rid += 1
            for c, v in r.items():
                if c.startswith("_"):
                    continue
                rows.append((rid, feed, r["_drop"], c, v, relate.as_day(v, norm.one("shape", v)) if v else None))
    db.table(conn, "rec", [dict(zip(("rid", "feed", "drop_", "col", "value", "day"), r)) for r in rows],
             ["rid", "feed", "drop_", "col", "value", "day"])
    conn.execute("CREATE OR REPLACE TABLE rec AS SELECT CAST(rid AS INTEGER) AS rid, feed, drop_, col, value, "
                 "nullif(day, '') AS day FROM rec")
    return conn


def check(feeds, proposals_path, limit=None):
    with open(proposals_path, newline="") as f:
        props = list(csv.DictReader(f))
    conn = tall(feeds)
    out = []

    def sql(rel, act, **kw):
        q = CHECKS[(rel, act)]
        return conn.execute(q, db.params(q, kw)).fetchone()[0]

    # order: each check row's count of exceptions
    for p in [p for p in props if p["relation"] == "order" and p["action"] == "check"][:limit]:
        got = sql("order", "hold", feed=p["feed"], column=p["column"], other_column=p["other_column"],
                  same=int("same day" in p["value"]))
        out.append(("order", p["feed"], p["column"] + ">" + p["other_column"], int(p["count"]), got))
        # and the holds themselves: a check whose hold rows went missing must fail too
        held = sum(1 for h in props if (h["relation"], h["action"], h["feed"], h["column"], h["other_column"]) == (
            "order", "hold", p["feed"], p["column"], p["other_column"]))
        out.append(("order holds", p["feed"], p["column"] + ">" + p["other_column"], held, got))
    # unique: records under a repeated value
    reps = collections.Counter()
    for p in props:
        if p["relation"] == "unique" and p["action"] in ("resend", "version"):
            reps[(p["feed"], p["column"])] += int(p["count"])
    for p in [p for p in props if p["relation"] == "unique" and p["action"] == "rule"][:limit]:
        got = sql("unique", "repeat", feed=p["feed"], column=p["column"])
        out.append(("unique", p["feed"], p["column"], reps[(p["feed"], p["column"])], got))
    # alias: records carrying each rare spelling
    for p in [p for p in props if p["relation"] == "alias"][:limit]:
        got = sql("alias", "alias", feed=p["feed"], column=p["column"], value=p["value"])
        out.append(("alias", p["feed"], p["column"] + "=" + p["value"], int(p["count"]), got))
        norm = NORMS[p["normalizer"]]
        q = CHECKS[("alias", "rule")].replace("{norm}", norm)
        ok = conn.execute(q, db.params(q, dict(
            feed=p["feed"], column=p["column"], value=p["value"], other_value=p["other_value"],
            ratio=relate.SETTINGS["min_alias_ratio"]))).fetchone()[0]
        out.append(("alias rule", p["feed"], p["column"] + "=" + p["value"], 1, int(bool(ok))))
    # echo: header rows per feed
    echoes = collections.Counter(p["feed"] for p in props if p["relation"] == "echo")
    for feed in feeds:
        out.append(("echo", feed, "", echoes[feed], sql("echo", "hold", feed=feed)))
    # depends: held groups and successions per rule, each counted exactly
    for p in [p for p in props if p["relation"] == "depends" and p["action"] == "rule"][:limit]:
        for act, held in (("hold", 1), ("succession", 0)):
            mine = sum(1 for h in props if (h["relation"], h["action"], h["feed"], h["column"], h["other_column"]) == (
                "depends", act, p["feed"], p["column"], p["other_column"]))
            got = sql("depends", "hold", feed=p["feed"], column=p["column"], other_column=p["other_column"], held=held)
            out.append(("depends " + act, p["feed"], p["column"] + ">" + p["other_column"], mine, got))
    return out


def disagreements(results):
    """Every count must agree exactly (depends used to allow the engine more holds than SQL counted; no longer)."""
    bad = []
    for rel, feed, what, engine, sql in results:
        if engine != sql:
            bad.append((rel, feed, what, engine, sql))
    return bad


if __name__ == "__main__":
    import argparse
    ap = argparse.ArgumentParser()
    ap.add_argument("--staging", required=True)
    ap.add_argument("--out", required=True)
    a = ap.parse_args()
    res = check(relate.load(a.staging), os.path.join(a.out, "proposals.csv"))
    bad = disagreements(res)
    relate.write(os.path.join(a.out, "twin.csv"), [dict(zip(("relation", "feed", "what", "engine", "sql"), r)) for r in res])
    print("%d counts compared, %d disagree" % (len(res), len(bad)))
    for b in bad[:20]:
        print("  ", b)
    sys.exit(1 if bad else 0)
