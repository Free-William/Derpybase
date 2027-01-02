"""Group relate.py's proposals into decisions: a rule and every case it explains, answered once.

4,606 proposals are too many for a person to read one by one, and most of them are not separate questions: the 259
held records under an order check are held *because of* that check. So each relation names which of its actions is
the rule and which are its cases (rows/decisions.csv), and the grouping, the ask a person reads and the links between
decisions are SQL steps (rows/decide.csv). This file only loads the rows into SQLite and runs the steps in order.

A decision offers three answers: accept (the rule and its cases together), reject (both: the cases exist only because
of the rule) or one by one (open the group and decide each proposal). A decision whose cases read values through a
link between two feeds names the link decisions it waits on (`after`).

    python decide.py --out /tmp/relate          # reads /tmp/relate/proposals.csv, writes decisions.csv, members.csv
"""
import argparse
import csv
import os
import sqlite3
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import relate  # noqa: E402

DECISION_COLUMNS = ["decision", "relation", "feed", "column", "other_feed", "other_column", "rules", "cases",
                    "case_kinds", "records", "after", "domain", "ask", "options", "origin", "approval"]


DOMAIN_COLUMNS = ["domain", "normalizer", "columns", "links", "members", "ask", "options", "origin", "approval"]


def _table(conn, name, rows_, cols):
    conn.execute("CREATE TABLE %s (%s)" % (name, ", ".join('"%s"' % c for c in cols)))
    conn.executemany("INSERT INTO %s VALUES (%s)" % (name, ",".join("?" * len(cols))),
                     [[str(r.get(c, "") if r.get(c) is not None else "") for c in cols] for r in rows_])


def group(proposals):
    """Run the steps in rows/decide.csv over the proposals; return (decisions, members, domains) as lists of dicts."""
    conn = sqlite3.connect(":memory:")
    _table(conn, "p", proposals, relate.PROPOSAL_COLUMNS)
    kinds = relate.rows("decisions.csv")
    _table(conn, "kinds", kinds, list(kinds[0]))
    for step in relate.rows("decide.csv"):
        conn.execute(step["sql"])
    out = []
    for name in ("decisions", "members", "domains"):
        cur = conn.execute("SELECT * FROM %s" % name)
        cols = [c[0] for c in cur.description]
        out.append([dict(zip(cols, r)) for r in cur.fetchall()])
    return out


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--out", required=True, help="the folder relate.py run wrote proposals.csv to")
    a = ap.parse_args(argv)
    with open(os.path.join(a.out, "proposals.csv"), newline="", encoding="utf-8") as f:
        proposals = list(csv.DictReader(f))
    decisions, members, domains = group(proposals)
    relate.write(os.path.join(a.out, "decisions.csv"), decisions, DECISION_COLUMNS)
    relate.write(os.path.join(a.out, "members.csv"), members, ["proposal", "decision", "role"])
    relate.write(os.path.join(a.out, "domains.csv"), domains, DOMAIN_COLUMNS)
    print("%d proposals -> %d decisions (%d with a rule and its cases, %d waiting on a link); %d links -> %d domains" % (
        len(proposals), len(decisions), sum(1 for d in decisions if d["rules"] and d["cases"]),
        sum(1 for d in decisions if d["after"]), sum(1 for d in decisions if d["domain"]), len(domains)))


if __name__ == "__main__":
    sys.exit(main())
