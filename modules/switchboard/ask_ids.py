# SPDX-License-Identifier: Apache-2.0
"""Local directed-ask journal. The sender must reuse its ask ID on redelivery."""
import argparse
import csv
from contextlib import closing
from datetime import datetime, timezone
from pathlib import Path
import sqlite3
import subprocess
import sys

FIELDS = ("ask_id", "recipient", "attempt", "state", "at", "result_ref")


class Journal:
    def __init__(self, path):
        self.path = path
        with Path(__file__).with_name("ask-transitions.csv").open(newline="", encoding="utf-8") as table:
            self.moves = {(row["from"], row["event"]): row for row in csv.DictReader(table)}
        with closing(self.connect()) as db, db:
            db.execute("""CREATE TABLE IF NOT EXISTS ask_events (
                sequence INTEGER PRIMARY KEY, ask_id TEXT NOT NULL, recipient TEXT NOT NULL,
                attempt INTEGER NOT NULL, state TEXT NOT NULL, at TEXT NOT NULL,
                result_ref TEXT NOT NULL
            )""")
            db.execute("""CREATE INDEX IF NOT EXISTS ask_history
                          ON ask_events (ask_id, recipient, sequence)""")

    def connect(self):
        return sqlite3.connect(self.path, timeout=15)

    def move(self, ask_id, recipient, event, *, attempt=None, result_ref=""):
        if not ask_id.strip() or not recipient.strip():
            raise ValueError("ask ID and recipient are required")
        with closing(self.connect()) as db, db:
            db.execute("BEGIN IMMEDIATE")
            previous = db.execute(
                """SELECT state, attempt FROM ask_events WHERE ask_id=? AND recipient=?
                   ORDER BY sequence DESC LIMIT 1""", (ask_id, recipient)
            ).fetchone()
            state, current_attempt = previous or ("", 0)
            rule = self.moves.get((state, event))
            if rule is None or (event == "claim" and attempt is None) or (attempt is not None and attempt != current_attempt):
                return None
            if rule["needs_ref"] == "yes" and (attempt is None or not result_ref.strip()):
                raise ValueError("completion requires the claimed attempt and a receipt reference")
            row = (ask_id, recipient, current_attempt + int(rule["next_attempt"]), rule["to"],
                   datetime.now(timezone.utc).isoformat(timespec="seconds"), result_ref)
            db.execute("""INSERT INTO ask_events (ask_id, recipient, attempt, state, at, result_ref)
                          VALUES (?, ?, ?, ?, ?, ?)""", row)
            return dict(zip(FIELDS, row))

    def history(self):
        with closing(self.connect()) as db:
            return db.execute("""SELECT ask_id, recipient, attempt, state, at, result_ref
                                 FROM ask_events ORDER BY sequence""").fetchall()

    def run(self, ask_id, recipient, attempt, worker, result_ref):
        """Start a caller-selected local worker after committing its claim."""
        if not worker or not result_ref.strip():
            raise ValueError("a worker command and a receipt reference are required")
        claim = self.move(ask_id, recipient, "claim", attempt=attempt)
        if claim is None:
            return None
        try:
            exit_code = subprocess.run(worker, stdin=subprocess.DEVNULL, check=False).returncode
        except OSError as error:
            return self.move(ask_id, recipient, "fail", attempt=attempt,
                             result_ref=f"worker startup: {error}")
        if exit_code:
            return self.move(ask_id, recipient, "fail", attempt=attempt,
                             result_ref=f"worker exit {exit_code}: {result_ref}")
        return self.move(ask_id, recipient, "finish", attempt=attempt, result_ref=result_ref)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("database", type=Path)
    commands = parser.add_subparsers(dest="event", required=True)
    commands.add_parser("history")
    for event in ("wait", "ready", "retry", "recover", "finish", "fail", "run"):
        command = commands.add_parser(event)
        command.add_argument("ask_id")
        command.add_argument("recipient")
        if event in ("finish", "fail", "retry", "recover", "run"):
            command.add_argument("attempt", type=int)
        if event in ("finish", "fail", "retry", "recover", "run"):
            command.add_argument("result_ref")
        if event == "run":
            command.add_argument("worker", nargs=argparse.REMAINDER)
    args = parser.parse_args()
    journal = Journal(args.database)
    if args.event == "history":
        writer = csv.writer(sys.stdout)
        writer.writerow(FIELDS)
        writer.writerows(journal.history())
        return 0
    if args.event == "run":
        row = journal.run(args.ask_id, args.recipient, args.attempt, args.worker, args.result_ref)
    else:
        row = journal.move(args.ask_id, args.recipient, args.event,
                           attempt=getattr(args, "attempt", None),
                           result_ref=getattr(args, "result_ref", ""))
    if row is None:
        print("No transition. See history for the current attempt.", file=sys.stderr)
        return 2
    writer = csv.DictWriter(sys.stdout, FIELDS)
    writer.writeheader()
    writer.writerow(row)
    return int(row["state"] == "failed")


if __name__ == "__main__":
    sys.exit(main())
