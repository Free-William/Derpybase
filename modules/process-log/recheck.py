#!/usr/bin/env python3
"""Recheck: memory notes carry where they came from, when they were learned and when to recheck them, and a stale
note is held at session start, not used.

The rows (all data; this file only reads them and checks):
  rows/memory-stores.csv  each store of agent-carried notes in the repository: its path, the columns that name a
                          note, and the column that gives its kind
  rows/recheck.csv        per kind: how many days a note may go before it is rechecked, and why

Every note in a listed store carries three columns: origin (where it was learned), learned_at and recheck_by
(dates, YYYY-MM-DD). recheck_by may be no later than learned_at plus its kind's days. A note is held, with a reason,
when it is past recheck_by (stale), has no dates or origin, has a kind with no recheck row, names a recheck_by
later than its kind allows, names a recheck_by before its learned_at, or names a learned_at after today (nothing is
learned in the future; a future date would also push recheck_by out and keep a note fresh it should not be). The begin gate prints held notes as "stale: recheck before use".

  python recheck.py check [--today YYYY-MM-DD]   exit 1 if a store or note is malformed (stale alone is not malformed:
                                                 time passing is expected, so it is held at session start, never a
                                                 failed build)
  python recheck.py held [--today YYYY-MM-DD]    the held notes, as the begin gate shows them

Stdlib only.
"""
import argparse
import csv
import datetime as dt
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(os.path.dirname(HERE))
ROWS = os.path.join(HERE, "rows")
NOTE_COLUMNS = ("origin", "learned_at", "recheck_by")
STALE = "stale: recheck before use"


def read_csv(path):
    with open(path, encoding="utf-8", newline="") as fh:
        return list(csv.DictReader(fh))


def rules(path=None):
    return {r["kind"]: r for r in read_csv(path or os.path.join(ROWS, "recheck.csv"))}


def stores(path=None):
    return read_csv(path or os.path.join(ROWS, "memory-stores.csv"))


def _date(s):
    try:
        return dt.date.fromisoformat((s or "").strip())
    except ValueError:
        return None


def notes(store_rows=None, repo=None):
    """Every note in every listed store, with its store and name attached."""
    repo, out = repo or REPO, []
    for s in store_rows if store_rows is not None else stores():
        keys = s["key"].split("|")
        for r in read_csv(os.path.join(repo, s["path"])):
            out.append({"store": s["store"], "name": "/".join(r.get(k, "") for k in keys),
                        "kind": r.get(s["kind_column"], ""), "origin": r.get("origin", ""),
                        "learned_at": r.get("learned_at", ""), "recheck_by": r.get("recheck_by", "")})
    return out


def judge(note, rule_rows, today):
    """None when the note may be used today, else the reason it is held."""
    rule = rule_rows.get(note["kind"])
    if rule is None:
        return "no recheck rule for kind %r" % note["kind"]
    learned, by = _date(note["learned_at"]), _date(note["recheck_by"])
    if not note["origin"].strip():
        return "no origin"
    if learned is None or by is None:
        return "undated: needs learned_at and recheck_by"
    if by < learned:
        return "recheck_by %s is before learned_at %s" % (note["recheck_by"], note["learned_at"])
    if by > learned + dt.timedelta(days=int(rule["recheck_after_days"])):
        return "recheck_by later than its kind allows (%s days)" % rule["recheck_after_days"]
    if learned > today:
        return "learned_at %s is in the future (today is %s)" % (note["learned_at"], today.isoformat())
    if today > by:
        return STALE
    return None


def _today():
    return dt.datetime.now(dt.timezone.utc).date()


def held(today=None, note_rows=None, rule_rows=None):
    today = today or _today()
    note_rows = note_rows if note_rows is not None else notes()
    rule_rows = rule_rows if rule_rows is not None else rules()
    out = []
    for n in note_rows:
        why = judge(n, rule_rows, today)
        if why:
            out.append(dict(n, why=why))
    return out


def problems(store_rows=None, rule_rows=None, note_rows=None, repo=None, today=None):
    """Malformed rows: every store readable with the note columns, every rule with days and a why, every note
    judged on something other than time alone (stale is expected; a learned_at after today is not)."""
    repo, today = repo or REPO, today or _today()
    store_rows = store_rows if store_rows is not None else stores()
    rule_rows = rule_rows if rule_rows is not None else rules()
    bad = []
    for k, r in rule_rows.items():
        if not r["recheck_after_days"].isdigit() or int(r["recheck_after_days"]) < 1:
            bad.append("recheck rule %s needs a whole number of days" % k)
        if len(r.get("why", "").split()) < 6:
            bad.append("recheck rule %s needs a why of at least six words" % k)
    for s in store_rows:
        path = os.path.join(repo, s["path"])
        if not os.path.exists(path):
            bad.append("store %s: %s is missing" % (s["store"], s["path"]))
            continue
        with open(path, encoding="utf-8", newline="") as fh:
            head = next(csv.reader(fh), [])
        bad += ["store %s lacks column %s" % (s["store"], c)
                for c in NOTE_COLUMNS + (s["kind_column"],) + tuple(s["key"].split("|")) if c not in head]
        if len(s.get("why", "").split()) < 6:
            bad.append("store %s needs a why of at least six words" % s["store"])
    if bad:
        return bad
    for n in note_rows if note_rows is not None else notes(store_rows, repo):
        why = judge(n, rule_rows, today)
        if why and why != STALE:   # stale alone is time passing, held at session start, never malformed
            bad.append("%s %s: %s" % (n["store"], n["name"], why))
    return bad


def render(held_rows, total):
    if not held_rows:
        return "Memory notes: %d dated, none stale (modules/process-log/rows/recheck.csv).\n" % total
    out = ["Memory notes held, %d of %d: do not use these until rechecked (update learned_at and recheck_by when "
           "you have):" % (len(held_rows), total)]
    for h in held_rows:
        out.append("- %s %s [%s, learned %s from %s, recheck by %s]: %s" % (
            h["store"], h["name"], h["kind"], h["learned_at"] or "?", h["origin"] or "?", h["recheck_by"] or "?",
            h["why"]))
    return "\n".join(out) + "\n"


def gate_text(today=None):
    """What the begin gate prints; never raises, so a broken store cannot stop a session from starting."""
    try:
        ns = notes()
        return render(held(today, ns), len(ns))
    except (OSError, KeyError, ValueError) as e:
        return "Memory notes: could not be read (%s); treat every Self kit note as unchecked.\n" % e


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("cmd", choices=("check", "held"))
    ap.add_argument("--today", default=None)
    a = ap.parse_args(argv)
    today = _date(a.today) if a.today else None
    if a.today and today is None:
        sys.stderr.write("error: --today must be YYYY-MM-DD\n")
        return 1
    if a.cmd == "check":
        bad = problems(today=today)
        print("\n".join(bad) or "ok: %d notes in %d store(s), %d recheck rules" % (
            len(notes()), len(stores()), len(rules())))
        return 1 if bad else 0
    print(gate_text(today), end="")
    return 0


if __name__ == "__main__":
    sys.exit(main())
