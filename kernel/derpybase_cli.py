# SPDX-License-Identifier: Apache-2.0
# DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
"""A command line for the reference kernel, on a store file that keeps everything between runs.

Each command opens the store, does one thing through the kernel's own functions, and closes it, so an admission or
an approval made in one run is there in the next (and after a crash, every committed unit is). Example:

    python3 derpybase_cli.py --store my.sqlite stage dict-1 examples/dictionary.csv
    python3 derpybase_cli.py --store my.sqlite admit dict-1 2026-01-01T00:00Z
    python3 derpybase_cli.py --store my.sqlite stage b1 examples/customers.csv
    python3 derpybase_cli.py --store my.sqlite admit b1 2026-01-02T00:00Z
    python3 derpybase_cli.py --store my.sqlite approve cust:birch --by owner --decision D-1 --at 2026-01-03T00:00Z
    python3 derpybase_cli.py --store my.sqlite show --approved

A CSV for `stage` has the header source_row,entity,attr,value,source,origin,valid_from,valid_to (the last three
may be blank). A refusal prints its reasons and exits 2; nothing from the refused unit is kept but its receipt.
"""
import argparse
import csv
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import derpybase_mini as db  # noqa: E402

COLUMNS = ("source_row", "entity", "attr", "value", "source", "origin", "valid_from", "valid_to")


def _table(rows, header):
    print("\t".join(header))
    for r in rows:
        print("\t".join("" if v is None else str(v) for v in r))


def _read_csv(path):
    try:
        with open(path, newline="", encoding="utf-8") as f:
            reader = csv.DictReader(f)
            fields = reader.fieldnames or []
            missing = [c for c in COLUMNS[:5] if c not in fields]
            if missing:
                raise db.Refusal(["%s is missing column(s) %s" % (path, ", ".join(missing))])
            unknown = [c for c in fields if c not in COLUMNS]
            if unknown:
                raise db.Refusal(["%s has unknown column(s) %s" % (path, ", ".join(unknown))])
            rows = []
            for r in reader:
                if None in r or any(r.get(c) is None for c in fields):
                    raise db.Refusal(["%s line %d: malformed CSV row (expected %d columns)"
                                      % (path, reader.line_num, len(fields))])
                blank_req = [c for c in ("source_row", "entity", "attr", "source") if not r[c].strip()]
                if blank_req:
                    raise db.Refusal(["%s line %d: blank required column(s) %s"
                                      % (path, reader.line_num, ", ".join(blank_req))])
                rows.append({c: (r.get(c) or None) if c in ("value", "origin", "valid_from", "valid_to") else r[c]
                             for c in COLUMNS})
            return rows
    except (csv.Error, UnicodeDecodeError) as e:
        raise db.Refusal(["%s: malformed CSV (%s)" % (path, e)])


def run(argv):
    p = argparse.ArgumentParser(prog="derpybase_cli.py", description="The reference kernel on a store file.")
    p.add_argument("--backend", choices=("sqlite", "duckdb"), default="sqlite")
    p.add_argument("--store", required=True, help="the store file (created if it doesn't exist)")
    sub = p.add_subparsers(dest="cmd", required=True)
    s = sub.add_parser("stage", help="put a CSV's rows into intake for a batch (unvalidated)")
    s.add_argument("batch")
    s.add_argument("csv")
    s = sub.add_parser("admit", help="admit a staged batch through the gate, as one unit")
    s.add_argument("batch")
    s.add_argument("at", help="recorded time, UTC: YYYY-MM-DDTHH:MMZ")
    s = sub.add_parser("approve", help="approve an entity's proposed rows, as one unit")
    s.add_argument("entity")
    s.add_argument("--by", required=True)
    s.add_argument("--decision", required=True)
    s.add_argument("--at", required=True)
    s.add_argument("--attr")
    s = sub.add_parser("show", help="current values, or what was believed at a recorded time")
    s.add_argument("--approved", action="store_true", help="refuse if any value is still proposed")
    s.add_argument("--at", help="recorded time for a two-clock view")
    s.add_argument("--valid-on", help="valid date for a two-clock view (with --at)")
    sub.add_parser("holds", help="open holds, with their evidence")
    s = sub.add_parser("receipts", help="receipt steps of a run (latest attempt)")
    s.add_argument("run")
    a = p.parse_args(argv)

    conn = db.connect(a.store, backend=a.backend)
    try:
        if a.cmd == "stage":
            rows = _read_csv(a.csv)
            db.stage(conn, a.batch, rows)
            print("staged %d rows in batch %s" % (len(rows), a.batch))
        elif a.cmd == "admit":
            r = db.admit(conn, a.batch, a.at)
            print("%s: %d admitted, %d held%s" % (r["run_id"], r["admitted"], r["held"],
                                                  " (%s)" % r["note"] if r.get("note") else ""))
        elif a.cmd == "approve":
            db.approve(conn, a.entity, a.by, a.decision, a.at, a.attr)
            print("approved %s%s under %s" % (a.entity, "." + a.attr if a.attr else "", a.decision))
        elif a.cmd == "show":
            if a.valid_on and not a.at:   # hostile hunt OPENAI-HH-01: a lone --valid-on was ignored and showed expired rows
                raise db.Refusal(["--valid-on requires --at (the recorded time to read at)"])
            if a.at:   # --approved holds at a recorded time too (hostile hunt GEMINI-HH-01; kernel believed())
                rows = db.believed(conn, a.at, a.valid_on, require_approved=a.approved)
                _table(rows, ("entity", "attr", "value", "approval", "origin", "valid_from", "valid_to", "learned_at"))
                if not rows.final:   # cross-family review of v0.3.7: the CLI dropped the flag
                    print("(not final: nothing is recorded after %s yet, so a write at that time could still change"
                          " this answer)" % a.at)
            else:
                _table(db.values(conn, require_approved=a.approved), ("entity", "attr", "value", "approval", "origin"))
        elif a.cmd == "holds":
            _table(conn.execute("SELECT hold_id, batch_id, entity, attr, value, code, reason FROM holds"
                                " WHERE released_by IS NULL AND carried_to IS NULL ORDER BY hold_id").fetchall(),
                   ("hold_id", "batch", "entity", "attr", "value", "code", "reason"))
        elif a.cmd == "receipts":
            _table(db.receipts(conn, a.run), ("step", "name", "check", "result", "detail"))
    except db.Refusal as e:
        for reason in e.reasons:
            print("REFUSED " + reason, file=sys.stderr)
        return 2
    finally:
        conn.close()
    return 0


if __name__ == "__main__":
    sys.exit(run(sys.argv[1:]))
