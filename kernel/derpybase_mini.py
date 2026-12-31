# SPDX-License-Identifier: Apache-2.0
# DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
"""derpybase_mini v0.3.9: a small reference kernel for the DERPYBase pattern.

What it is: a readable, dependency-free illustration of the core rules (spec section 2), small enough to read in
one sitting. It is NOT the flagship test's build. It has no ETL view chain, no BI emitters, no access control or
audience filtering, and no performance work. Status: owner-run in the team's sandbox; source-reviewed by Codex
(v0.1 in commons 890, v0.2 in 894, v0.3 in 927); v0.3.1 answers 927's three edges; v0.3.2 closes three stated limits
(a file store, a calendar date check, no backdated admissions); v0.3.3 makes the file store durable under real
kills and concurrent writers (D1: one write lock per operation, synchronous=FULL, all-or-nothing staging; see
durability.py). v0.3.5 answers the 2026-12-12 blind reviews, v0.3.6 the 2026-12-13 hostile hunt and v0.3.7 the
2026-12-25 cold read's ten breaks, v0.3.8 seven more from review lenses round R1, and v0.3.9 four from a blind read
(kernel/README.md). v0.3.1 to v0.3.9 await review. Since v0.3.7 the kernel's own
rules live as rows in kernel/rows/*.csv (dictionary roles, decision effects, name checks, clock settings), read at
import: data first, code last, never code alone.

What it implements (spec references in brackets), and the limits of each claim:
  C1  One door: values reach the store only through admit(); approvals go through approve(), which records a
      decision first. Both run as one atomic unit each.
  C3  The dictionary is the gate: a value enters only if its attribute has a term whose meaning and type are approved
      (a proposed owner, unit or domain waits beside it and changes nothing), in force on the day the value holds. The
      dictionary is itself data ('term:<attr>' rows) admitted through the same gate; what each term attribute does is
      a row in rows/term-attrs.csv.
  C5  Relationships are things: a link is an 'edge:' entity with from, kind, to and rule rows; why() lists them.
  C6  Replace and archive: a new value, or the same value with a changed interval or provenance, supersedes the
      current row, which is kept. Within one admission unit, rows of a key are taken in a declared authority order
      (policy-approved first, then by source); a later agreeing row is recorded as corroboration, with its own
      evidence, and never changes the stored row's approval.
  C7  All or nothing: one admit() call is one admission unit (a SQLite savepoint). A refusal rolls back every
      write of that unit (store rows, dictionary rows, holds, outcomes, the batch marker); its receipt survives.
  C8  One meaning per key: a meaning that differs from the key's approved meaning is refused; a new key is accepted.
      An AI's draft meaning doesn't claim the key: a person's (policy-approved) definition replaces it.
  Origin and approval on every row; approved_by names the policy or decision. The DEFAULT policy approves
      observed and supplied rows and leaves inferred rows proposed; a named policy may differ, and says so.
  Holds: undecidable values are held with a named code and their full evidence (source, origin, interval).
      retry_holds() needs a recorded decision whose effect releases holds (rows/decision-effects.csv; the free-text
      choice is never read) and whose subject names a scope; it retries only open holds in that
      scope held no later than the decision, and releases a hold only if that hold's own retried row was admitted.
      Releases and carries run inside the admission unit, before its commit receipt.
  Clocks: recorded time (learned_at) and valid time (valid_from/valid_to). believed() answers "what did we know
      at recorded time T about valid date D?". admit() refuses a recorded time earlier than the latest admission, or
      more than a day ahead of the machine's clock (connect(real_clock=False) for simulations). A read at a time that
      is still open says so (Belief.final); connect(same_time='closed') refuses a second store write at one time.
  Storage: connect() opens a store in memory or in a SQLite file; each operation is one transaction under SQLite's
      write lock (BEGIN IMMEDIATE, synchronous=FULL), so a file store keeps every committed unit across a restart or a
      killed process and nothing from an interrupted one, and several processes can write one file in turn.
  Receipts: every admission attempt (including refusals and empty batches) writes numbered steps; attempts are
      kept separately, never overwritten. A success receipt is written only after all of the unit's work.
  Spin-off: wiki_pages() renders the dictionary and relationships as Markdown (an invented-data demonstration;
      it does no audience filtering).
"""
import contextlib
import csv
import datetime
import functools
import hashlib
import json
import math
import os
import re
import sqlite3
import unicodedata

ROWS_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "rows")


def _rows(name):
    """The kernel's own rules kept as rows (kernel/rows/*.csv): read once at import, so the code holds no copy of them
    (data first, code last, never code alone)."""
    with open(os.path.join(ROWS_DIR, name), newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


TERM_ATTRS = _rows("term-attrs.csv")              # every dictionary attribute and what the gate does with it
DECISION_EFFECTS = {r["effect"]: r["releases_holds"] == "yes" for r in _rows("decision-effects.csv")}
NAME_CHECKS = [r["check"] for r in _rows("name-checks.csv")]
SETTINGS = {r["setting"]: r["value"] for r in _rows("settings.csv")}

ORIGINS = ("observed", "inferred", "inherited", "supplied", "origin not recorded")
TYPES = ("text", "integer", "decimal", "date", "code", "name")
SEED_TERM_ATTRS = tuple(r["attr"] for r in TERM_ATTRS)   # same order as before, so SEED_HASH is unchanged
REQUIRED_TERM_ATTRS = tuple(r["attr"] for r in TERM_ATTRS if r["role"] == "required")
TERM_ROLES = {r["attr"]: r["role"] for r in TERM_ATTRS}
BOUND_TERM_ATTRS = tuple(r["attr"] for r in TERM_ATTRS if r["binds"] == "yes")   # C8: fixed once a key has one
FUTURE_ALLOWANCE = datetime.timedelta(minutes=int(SETTINGS["future_allowance_minutes"]))
SEED_HASH = hashlib.sha256(json.dumps(SEED_TERM_ATTRS).encode()).hexdigest()
POLICIES = {r["policy"]: {"name": r["policy"], "auto_approve": tuple(o for o in r["auto_approve"].split("|") if o)}
            for r in _rows("policies.csv")}   # approval policies are rows (blind read SEC-03)
DEFAULT_POLICY = POLICIES["default-casual-v1"]
STRICT_POLICY = POLICIES["strict-v1"]
STORE_VERSION = 4   # PRAGMA user_version of a file store with this schema (v1 to v3 stores are upgraded in place)
BUSY_MS = 10000     # how long a writer waits for another process's unit to finish before giving up
DATE_RE = re.compile(r"\d{4}-\d{2}-\d{2}", re.ASCII)
INT_RE = re.compile(r"-?[0-9]+", re.ASCII)                            # one optional minus, ASCII digits only
DEC_RE = re.compile(r"-?(?:[0-9]+(?:\.[0-9]*)?|\.[0-9]+)", re.ASCII)
TIME_RE = re.compile(r"\d{4}-\d{2}-\d{2}T\d{2}:\d{2}(:\d{2})?Z", re.ASCII)
# a "name": an identifier other code may splice into SQL or markup (a store attribute, an entity kind, a table).
# No quotes, spaces, brackets, semicolons or comment marks, so a stored name can never become code (blind review run 2,
# finding 12).
NAME_RE = re.compile(r"[A-Za-z0-9_@.:|=\-]+", re.ASCII)

SCHEMA = """
CREATE TABLE intake (row_id INTEGER PRIMARY KEY, batch_id TEXT NOT NULL, source_row TEXT NOT NULL,
  entity TEXT NOT NULL, attr TEXT NOT NULL, value TEXT, source TEXT NOT NULL, origin TEXT NOT NULL,
  valid_from TEXT, valid_to TEXT, UNIQUE (batch_id, source_row, entity, attr));
CREATE TABLE store (stmt_id INTEGER PRIMARY KEY, entity TEXT NOT NULL, attr TEXT NOT NULL, value TEXT,
  source TEXT NOT NULL,
  origin TEXT NOT NULL CHECK (origin IN ('observed','inferred','inherited','supplied','origin not recorded')),
  approval TEXT NOT NULL CHECK (approval IN ('proposed','approved','rejected')), approved_by TEXT,
  valid_from TEXT, valid_to TEXT, learned_at TEXT NOT NULL, superseded_at TEXT, superseded_by INTEGER,
  came_from TEXT NOT NULL, admitted_in TEXT NOT NULL);
CREATE TABLE holds (hold_id INTEGER PRIMARY KEY, batch_id TEXT NOT NULL, source_row TEXT NOT NULL, entity TEXT,
  attr TEXT, value TEXT, source TEXT, origin TEXT, valid_from TEXT, valid_to TEXT, code TEXT NOT NULL,
  reason TEXT NOT NULL, held_at TEXT NOT NULL, released_by TEXT, released_at TEXT, carried_to INTEGER, after_stmt INTEGER,
  origin_batch TEXT, origin_hold INTEGER);
CREATE TABLE outcomes (batch_id TEXT NOT NULL, source_row TEXT NOT NULL, entity TEXT NOT NULL, attr TEXT NOT NULL,
  outcome TEXT NOT NULL, ref INTEGER, value TEXT, source TEXT, origin TEXT,
  PRIMARY KEY (batch_id, source_row, entity, attr));
CREATE TABLE decisions (decision_id TEXT PRIMARY KEY, subject TEXT NOT NULL, choice TEXT NOT NULL,
  reason TEXT NOT NULL, decided_by TEXT NOT NULL, decided_at TEXT NOT NULL, effect TEXT, seen_hold INTEGER);
CREATE TABLE store_rules (name TEXT PRIMARY KEY, value TEXT NOT NULL);
CREATE TABLE receipts (run_id TEXT NOT NULL, attempt INTEGER NOT NULL, step INTEGER NOT NULL, name TEXT NOT NULL,
  read TEXT, wrote TEXT, check_name TEXT, result TEXT NOT NULL, detail TEXT, PRIMARY KEY (run_id, attempt, step));
CREATE TABLE admitted_batches (batch_id TEXT PRIMARY KEY, run_id TEXT NOT NULL, learned_at TEXT NOT NULL,
  input_hash TEXT NOT NULL, policy TEXT NOT NULL);
CREATE VIEW current AS SELECT * FROM store WHERE superseded_at IS NULL;
CREATE VIEW authoritative AS
  SELECT * FROM current c WHERE NOT EXISTS (SELECT 1 FROM current o WHERE o.entity = c.entity AND o.attr = c.attr
    AND o.stmt_id <> c.stmt_id AND ((o.approval = 'approved') > (c.approval = 'approved')
      OR ((o.approval = 'approved') = (c.approval = 'approved') AND (IFNULL(o.valid_from, '') > IFNULL(c.valid_from, '')
        OR (IFNULL(o.valid_from, '') = IFNULL(c.valid_from, '') AND o.stmt_id > c.stmt_id)))));
%(dictionary_view)sCREATE VIEW relationships AS
  SELECT entity AS edge,
    MAX(CASE WHEN attr='from' THEN value END) AS from_entity,
    MAX(CASE WHEN attr='kind' THEN value END) AS kind,
    MAX(CASE WHEN attr='to' THEN value END) AS to_entity,
    MAX(CASE WHEN attr='rule' THEN value END) AS rule,
    CASE WHEN SUM(approval <> 'approved') = 0 THEN 'approved'
         WHEN SUM(approval = 'rejected') > 0 THEN 'rejected' ELSE 'proposed' END AS approval,
    MAX(origin) AS origin
  FROM authoritative WHERE entity GLOB 'edge:*' AND attr IN ('from','kind','to','rule') GROUP BY entity;
"""


def _dictionary_view():
    """The dictionary view, written from term-attrs.csv: one column per dictionary attribute. A 'required' attribute
    shows its authoritative row; on an approved term, a 'gate' or 'describes' attribute shows only an approved value,
    so a proposal waits beside the term instead of standing in for it (a draft term shows its draft settings). A term is approved when every required attribute has an approved
    row (cold read 2026-12-25, break 1). Same answer as _term(), which also lists what is pending."""
    req = ",".join("'%s'" % a for a in REQUIRED_TERM_ATTRS)
    seed = ",".join("'%s'" % a for a in SEED_TERM_ATTRS)
    approved = ("COUNT(DISTINCT CASE WHEN attr IN (%s) AND approval='approved' THEN attr END) = %d"
                % (req, len(REQUIRED_TERM_ATTRS)))
    cols = []
    for r in TERM_ATTRS:
        a = r["attr"]
        if r["role"] == "required":
            cols.append("    MAX(CASE WHEN attr='%s' THEN value END) AS %s," % (a, a))
        else:   # an approved term shows only approved settings; a draft term shows its draft
            cols.append("    CASE WHEN %s THEN MAX(CASE WHEN attr='%s' AND approval='approved' THEN value END)"
                        " ELSE MAX(CASE WHEN attr='%s' THEN value END) END AS %s," % (approved, a, a, a))
    return ("CREATE VIEW dictionary AS\n  SELECT substr(entity, 6) AS attr,\n" + "\n".join(cols) + "\n"
            "    CASE WHEN %s THEN 'approved' ELSE 'proposed' END AS approval\n"
            "  FROM authoritative WHERE entity GLOB 'term:*' AND attr IN (%s) GROUP BY entity;\n"
            % (approved, seed))


SCHEMA = SCHEMA % {"dictionary_view": _dictionary_view()}
RELATIONSHIPS = SCHEMA[SCHEMA.index("CREATE VIEW relationships"):].strip().rstrip(";")
LEGACY_RELATIONSHIPS = RELATIONSHIPS.replace(" AND attr IN ('from','kind','to','rule')", "")

# Indexes (blind review run 1: admission scanned the whole store per row, so it slowed quadratically). Kept apart
# from SCHEMA so a v1 store gets them, and the v2 views, when it is opened.
INDEXES = """
CREATE INDEX IF NOT EXISTS store_key ON store (entity, attr, valid_from) WHERE superseded_at IS NULL;
CREATE INDEX IF NOT EXISTS store_learned ON store (learned_at);
CREATE INDEX IF NOT EXISTS holds_open ON holds (released_by, carried_to, code);
CREATE INDEX IF NOT EXISTS outcomes_ref ON outcomes (batch_id, ref);
CREATE INDEX IF NOT EXISTS store_superseded ON store (superseded_at) WHERE superseded_at IS NOT NULL;
CREATE INDEX IF NOT EXISTS batches_learned ON admitted_batches (learned_at);
CREATE INDEX IF NOT EXISTS decisions_at ON decisions (decided_at);
"""
# The latest recorded time anywhere in the store. Every part reads an index (cold read 2026-12-25, break 10: the
# supersession and batch times had none, so a one-row load scanned the whole store: 2 ms at 10k rows, 62 ms at 260k).
LATEST_STORE_TIME_SQL = ("SELECT MAX(t) FROM (SELECT MAX(learned_at) AS t FROM store UNION ALL SELECT MAX(superseded_at)"
                         " FROM store WHERE superseded_at IS NOT NULL UNION ALL SELECT MAX(learned_at) FROM admitted_batches)")
LATEST_TIME_SQL = ("SELECT MAX(t) FROM (SELECT MAX(learned_at) AS t FROM store UNION ALL SELECT MAX(superseded_at)"
                   " FROM store WHERE superseded_at IS NOT NULL UNION ALL SELECT MAX(decided_at) FROM decisions"
                   " UNION ALL SELECT MAX(learned_at) FROM admitted_batches)")
VIEWS = ("current", "authoritative", "dictionary", "relationships")


class Refusal(Exception):
    """The whole unit was refused; nothing it would have written remains (C7)."""
    def __init__(self, reasons):
        super().__init__("; ".join(reasons))
        self.reasons = reasons


class Store(sqlite3.Connection):
    """A store connection, with two clock settings (defaults in settings.csv).
    real_clock: refuse recorded times more than future_allowance_minutes ahead of this machine's clock. A simulation
      with invented future times turns it off with connect(real_clock=False).
    same_time: 'open' lets several writes share one recorded time (one moment, such as a semantic layer built in several
      batches); a read at a time that is still open says so (Belief.final). 'closed' refuses a second write that changes
      the store at a time that already has rows, so "what did we believe at T?" can never change once T has rows."""
    real_clock = True
    same_time = SETTINGS["same_time_rule"]
    approval = SETTINGS["approval_rule"]


class Belief(list):
    """Rows the store believed at a recorded time. final is False while that time is still open: nothing has been
    recorded after it yet, so a later write at the same time could still add to the answer (cold read 2026-12-25,
    break 5: the answer changed from 5 to 6 without a word). Once anything is recorded later, the answer is final."""
    final = True


def connect(path=":memory:", real_clock=True, same_time=None, approval=None):
    """Open a store: a new, empty one in memory by default, or a SQLite file at `path`, created if it's new and
    reopened as it was if not. Each admission unit and approval is one SQLite transaction, so after a crash or
    restart a file store holds every committed unit and nothing from an interrupted one. real_clock and same_time are
    the clock settings described in Store. A store keeps its same-time rule in its own store_rules table, set the
    first time it is opened: opening it again with no same_time uses that rule, and asking for the other one is
    refused (cross-family review of v0.3.7: reopening with the defaults changed what its reads meant).
    approval: 'origin' (the casual policy approves rows by their declared origin) or 'person' (nothing approves itself;
    for a store several actors share, since origin is whatever a caller declares: blind read SEC-03). Kept the same way."""
    if same_time not in (None, "open", "closed"):
        raise Refusal(["same_time must be 'open' or 'closed', not %r" % (same_time,)])
    if approval not in (None, "origin", "person"):
        raise Refusal(["approval must be 'origin' or 'person', not %r" % (approval,)])
    conn = _open(path)
    conn.real_clock = real_clock
    try:
        kept = conn.execute("SELECT value FROM store_rules WHERE name='same_time'").fetchone()
        if kept is not None and same_time is not None and same_time != kept[0]:
            raise Refusal(["%s keeps the same-time rule %r; it can't be opened as %r" % (path, kept[0], same_time)])
        with (_writer(conn) if kept is None else contextlib.nullcontext()):   # write only the first time
            kept = conn.execute("SELECT value FROM store_rules WHERE name='same_time'").fetchone()
            if kept is None:
                conn.execute("INSERT INTO store_rules VALUES ('same_time', ?)", (same_time or SETTINGS["same_time_rule"],))
            elif same_time is not None and same_time != kept[0]:
                raise Refusal(["%s keeps the same-time rule %r; it can't be opened as %r" % (path, kept[0], same_time)])
        conn.same_time = conn.execute("SELECT value FROM store_rules WHERE name='same_time'").fetchone()[0]
        kept = conn.execute("SELECT value FROM store_rules WHERE name='approval'").fetchone()
        if kept is None:   # an older store, or a new one: the rule asked for, or the default
            with _writer(conn):
                conn.execute("INSERT OR IGNORE INTO store_rules VALUES ('approval', ?)", (approval or SETTINGS["approval_rule"],))
        kept = conn.execute("SELECT value FROM store_rules WHERE name='approval'").fetchone()[0]
        if approval is not None and approval != kept:
            raise Refusal(["%s keeps the approval rule %r; it can't be opened as %r" % (path, kept, approval)])
        conn.approval = kept
        # Only migrate the exact earlier v4 view. The transaction also rolls back a failed CREATE.
        view = "SELECT sql FROM sqlite_master WHERE type='view' AND name='relationships'"
        if conn.execute(view).fetchone() == (LEGACY_RELATIONSHIPS,):
            conn.execute("BEGIN IMMEDIATE")
            try:
                if conn.execute(view).fetchone() == (LEGACY_RELATIONSHIPS,):
                    conn.execute("DROP VIEW relationships")
                    conn.execute(RELATIONSHIPS)
                conn.execute("COMMIT")
            except BaseException:
                conn.execute("ROLLBACK")
                raise
    except BaseException:
        conn.close()
        raise
    return conn


def _open(path):
    conn = sqlite3.connect(path, isolation_level=None, timeout=BUSY_MS / 1000, factory=Store)
    conn.real_clock, conn.same_time, conn.approval = True, SETTINGS["same_time_rule"], SETTINGS["approval_rule"]
    conn.execute("PRAGMA busy_timeout = %d" % BUSY_MS)
    conn.execute("PRAGMA synchronous = FULL")   # a committed unit is on disk before commit returns (D1)
    if conn.execute("PRAGMA user_version").fetchone()[0] == STORE_VERSION:
        return conn
    conn.execute("BEGIN IMMEDIATE")   # several processes may create the same new file at once: one wins, the rest reopen
    version = conn.execute("PRAGMA user_version").fetchone()[0]
    if version == STORE_VERSION:
        conn.execute("COMMIT")
        return conn
    if version in (1, 2, 3):   # an older store: same tables plus new columns; new views and indexes, all or nothing
        try:
            for col in ("effect TEXT", "seen_hold INTEGER"):
                if col.split()[0] not in [c[1] for c in conn.execute("PRAGMA table_info(decisions)")]:
                    conn.execute("ALTER TABLE decisions ADD COLUMN " + col)
            for col in ("after_stmt INTEGER", "origin_batch TEXT", "origin_hold INTEGER"):   # v3 (v0.3.7) had none
                if col.split()[0] not in [c[1] for c in conn.execute("PRAGMA table_info(holds)")]:
                    conn.execute("ALTER TABLE holds ADD COLUMN " + col)
            _backfill_hold_order(conn)
            conn.execute("CREATE TABLE IF NOT EXISTS store_rules (name TEXT PRIMARY KEY, value TEXT NOT NULL)")
            for v in reversed(VIEWS):
                conn.execute("DROP VIEW IF EXISTS %s" % v)
            for statement in (SCHEMA[SCHEMA.index("CREATE VIEW current"):] + INDEXES).split(";"):
                if statement.strip():
                    conn.execute(statement)
            conn.execute("PRAGMA user_version = %d" % STORE_VERSION)
            conn.execute("COMMIT")
        except BaseException:
            conn.execute("ROLLBACK")
            conn.close()
            raise
        return conn
    if version != 0 or conn.execute("SELECT 1 FROM sqlite_master").fetchone():
        conn.execute("ROLLBACK")
        conn.close()
        raise Refusal(["%s is not a derpybase_mini store (schema version %d)" % (path, version)])
    try:   # all or nothing
        for statement in (SCHEMA + INDEXES).split(";"):
            if statement.strip():
                conn.execute(statement)
        conn.execute("PRAGMA user_version = %d" % STORE_VERSION)
        conn.execute("COMMIT")
    except BaseException:
        conn.execute("ROLLBACK")
        conn.close()
        raise
    return conn


def _backfill_hold_order(conn):
    """Give holds from an older store the order a v4 store records as it goes (second cross-family re-review of v0.3.8:
    after an upgrade, a hold a retry had carried forward took the retry's time and batch). Walk each carry chain back
    to its first hold: every hold in the chain gets that hold's batch, ID and watermark. The watermark is the statement
    just before the hold's batch stored anything (fourth pass: exact, so a same-minute approval before it stays before).
    A batch that stored nothing leaves no statement to point at: then it is the last statement learned before the
    hold's minute, in a batch admitted earlier in that minute, or by a decision taken before the hold existed (third
    and fourth passes: batch order and each decision's last seen hold break the tie minutes can't).
    Pre-v3 decisions lack seen_hold. For a hold-only batch, resolve an otherwise unknown tie decision first."""
    parent = dict(conn.execute("SELECT carried_to, hold_id FROM holds WHERE carried_to IS NOT NULL").fetchall())
    for (hid, bid, at, after, obatch, ohold) in conn.execute(
            "SELECT hold_id, batch_id, held_at, after_stmt, origin_batch, origin_hold FROM holds ORDER BY hold_id").fetchall():
        if after is not None and obatch is not None:
            continue
        if hid in parent:   # carried here from an older hold, already filled in (hold IDs only grow along a chain)
            after, obatch, ohold = conn.execute("SELECT after_stmt, origin_batch, origin_hold FROM holds WHERE hold_id=?",
                                                (parent[hid],)).fetchone()
        else:
            first = conn.execute("SELECT MIN(stmt_id) FROM store WHERE admitted_in=?", (bid,)).fetchone()[0]
            after = first - 1 if first is not None else conn.execute(   # holds only: earlier minutes, plus batches
                "SELECT IFNULL(MAX(stmt_id), 0) FROM store WHERE learned_at < ? OR (learned_at = ? AND admitted_in IN"
                " (SELECT batch_id FROM admitted_batches WHERE rowid < IFNULL((SELECT rowid FROM admitted_batches"
                " WHERE batch_id = ?), 1e18))) OR (learned_at = ? AND admitted_in IN (SELECT decision_id FROM decisions"
                " WHERE seen_hold IS NULL OR seen_hold < ?))", (at, at, bid, at, hid)).fetchone()[0]   # admitted or decided before it
            obatch, ohold = bid, hid
        conn.execute("UPDATE holds SET after_stmt=?, origin_batch=?, origin_hold=? WHERE hold_id=?", (after, obatch, ohold, hid))


@contextlib.contextmanager
def _writer(conn):
    """One write lock for a whole operation (D1). Outside a caller's transaction, take SQLite's write lock up front
    (BEGIN IMMEDIATE), so the recorded-time check and the unit it guards can't interleave with another process's
    writes; a second writer waits up to BUSY_MS instead of failing. An ordinary error (a Refusal, or a finalize
    failure) commits what the operation chose to keep: its savepoint already rolled the unit back, and its refusal
    receipt stays. Anything else (KeyboardInterrupt, SystemExit) rolls the whole operation back. Inside a caller's
    transaction, the caller owns commit and rollback."""
    if conn.in_transaction:
        yield
        return
    conn.execute("BEGIN IMMEDIATE")
    try:
        yield
    except Exception:
        if conn.in_transaction:
            _commit(conn)
        raise
    except BaseException:
        if conn.in_transaction:
            conn.execute("ROLLBACK")
        raise
    if conn.in_transaction:
        _commit(conn)


def _commit(conn):
    """COMMIT, or roll back if the COMMIT itself fails (another process holding the file past the busy timeout), so a
    failed commit never leaves the transaction open for later writes to join and lose on reopen (review lenses R1,
    finding 4). The error still reaches the caller: the operation did not happen."""
    try:
        conn.execute("COMMIT")
    except BaseException:
        if conn.in_transaction:
            conn.execute("ROLLBACK")
        raise


RETRY_ROW = "retry-of-hold-"   # source rows only retry_holds() stages: _word_pos trusts them to name a hold


def _check_input(row):
    # Check before SQLite can turn a NaN into NULL, a bool into 0/1 or bytes into a BLOB.
    key, value = row.get("source_row"), row.get("value")
    if not isinstance(key, str) or not key.strip() or " (trims #" in key:
        raise Refusal(["invalid or reserved source row %r" % (key,)])
    for field in ("entity", "attr", "source", "origin", "valid_from", "valid_to"):
        if row.get(field) is None and field in ("origin", "valid_from", "valid_to"):
            continue
        if not isinstance(row.get(field), str):
            raise Refusal(["%s: expected text for %s" % (key, field)])
    if (isinstance(value, bool) or isinstance(value, float) and not math.isfinite(value)
            or value is not None and not isinstance(value, (str, int, float))):
        raise Refusal(["%s: expected text, a finite number or null" % key])


def stage(conn, batch_id, rows):
    """Put rows into intake (unvalidated: shape is not trust). Re-staging an identical row is a no-op; staging
    DIFFERENT content under an existing (batch, source_row, entity, attr) key is refused, so a retry can't quietly
    change its input. rows: dicts with source_row, entity, attr, value, source, origin, valid_from, valid_to.
    All rows of one call are staged together or not at all."""
    rows = list(rows)
    for row in rows:
        _check_input(row)
    posing = [r["source_row"] for r in rows if str(r["source_row"]).startswith(RETRY_ROW)]
    if posing:   # second cross-family re-review of v0.3.8: a caller's row could pose as a retried hold's
        raise Refusal(["%s: source rows named %s* are kept for retry_holds(); use another name" % (posing[0], RETRY_ROW)])
    with _writer(conn):
        _stage_all(conn, batch_id, rows)


def _stage_all(conn, batch_id, rows):
    conn.execute("SAVEPOINT staging")
    try:
        _stage_rows(conn, batch_id, rows)
        conn.execute("RELEASE staging")
    except Exception:
        conn.execute("ROLLBACK TO staging")
        conn.execute("RELEASE staging")
        raise


def _stage_rows(conn, batch_id, rows):
    if conn.execute("SELECT 1 FROM decisions WHERE decision_id=?", (batch_id,)).fetchone():
        raise Refusal(["batch %s already names a decision" % batch_id])
    admitted = conn.execute("SELECT 1 FROM admitted_batches WHERE batch_id=?", (batch_id,)).fetchone()
    for r in rows:
        value = r.get("value")
        if isinstance(value, (int, float)):
            value = conn.execute("SELECT CAST(? AS TEXT)", (value,)).fetchone()[0]
        rec = (batch_id, r["source_row"], r["entity"], r["attr"], value, r["source"],
               r.get("origin") or "origin not recorded", r.get("valid_from"), r.get("valid_to"))
        old = conn.execute("SELECT value, source, origin, valid_from, valid_to FROM intake WHERE batch_id=? AND source_row=?"
                           " AND entity=? AND attr=?", rec[:4]).fetchone()
        if old is None and admitted:   # review lenses R1, finding 7: a new row here broke the batch's identical replay
            raise Refusal(["%s/%s: batch %s is already admitted; new rows need a new batch" % (batch_id, r["source_row"], batch_id)])
        if old is None:
            conn.execute("INSERT INTO intake (batch_id, source_row, entity, attr, value, source, origin, valid_from, valid_to)"
                         " VALUES (?,?,?,?,?,?,?,?,?)", rec)
        elif tuple(old) != rec[4:]:
            raise Refusal(["%s/%s: different content staged under an existing key; use a new batch" % (batch_id, r["source_row"])])


def _term(conn, attr, on=None):
    """One dictionary entry, read through the index (the dictionary view groups every term, so filtering it is a
    scan). Per term attribute, the authoritative row: approved first, then the latest valid_from, then the newest row.

    A proposal waits beside the term (cold read 2026-12-25, break 1): the term is approved once every 'required'
    attribute (meaning, type; term-attrs.csv) has an approved row, whatever else is proposed, and then an attribute
    whose role is 'gate' or 'describes' takes only an approved value. A draft term shows its draft settings. 'pending' lists the attributes with a proposal waiting, and
    'proposed' holds those proposals' values. on: a calendar date; only term rows in force that day count, so a change
    dated 2099 governs data valid in 2099, not today's (break 8). Without it, every current row counts (the dictionary
    view's answer)."""
    rows = conn.execute("SELECT attr, value, approval, valid_from, valid_to, stmt_id FROM current WHERE entity = ? AND"
                        " attr IN (%s)" % ",".join("?" * len(SEED_TERM_ATTRS)), ("term:" + attr,) + SEED_TERM_ATTRS).fetchall()
    if on is not None:
        rows = [r for r in rows if (r[3] is None or r[3] <= on) and (r[4] is None or r[4] >= on)]
    if not rows:
        return None
    best, proposed = {}, {}
    for a, value, approval, vf, _vt, sid in rows:
        if approval != "approved" and (a not in proposed or sid > proposed[a][0]):
            proposed[a] = (sid, value)
        rank = (approval == "approved", vf or "", sid)
        if a not in best or rank > best[a][0]:
            best[a] = (rank, value, approval)
    term_approved = all(a in best and best[a][2] == "approved" for a in REQUIRED_TERM_ATTRS)
    if term_approved:   # a proposed domain, blank meaning, owner... waits; it never stands in for the term's value
        best = {a: v for a, v in best.items() if v[2] == "approved" or TERM_ROLES[a] == "required"}
    out = {a: None for a in SEED_TERM_ATTRS}
    out.update({a: v[1] for a, v in best.items()})
    out["attr"] = attr
    out["approval"] = "approved" if term_approved else "proposed"
    out["pending"] = "|".join(sorted(proposed)) or None
    out["approved"] = {a: v[1] for a, v in best.items() if v[2] == "approved"}
    out["proposed"] = {a: v[1] for a, v in proposed.items()}
    return out


def _later_terms(conn, attr, day, end, include_start=False):
    """A closed interval can change only at a start or the day after an end."""
    last = end or LAST_DAY
    days = {day or FIRST_DAY} if include_start or day is None else set()
    day = day or FIRST_DAY
    for start, stop in conn.execute("SELECT valid_from, valid_to FROM current WHERE entity=?", ("term:" + attr,)):
        if start and day < start <= last:
            days.add(start)
        if stop and day <= stop < last:
            days.add(_shift(stop, 1))
    for boundary in sorted(days):
        yield boundary, _term(conn, attr, on=boundary)


def _check_dictionary(conn, attr):
    """An edit must leave existing approved facts valid over their whole spans."""
    rows = conn.execute(
        "SELECT value, valid_from, valid_to FROM current WHERE attr=? AND approval='approved'"
        " AND NOT (entity GLOB 'term:*' AND attr IN (%s))"
        " AND NOT (entity GLOB 'edge:*' AND attr IN ('from','kind','to','rule'))"
        % ",".join("?" * len(SEED_TERM_ATTRS)), (attr,) + SEED_TERM_ATTRS)
    for value, start, end in rows:
        problem = _span_problem(conn, attr, value, start, end, include_start=True)
        if problem:
            return problem


def _span_problem(conn, attr, value, day, end, *, holding=False, include_start=False):
    for boundary, entry in _later_terms(conn, attr, day, end, include_start):
        if not entry or entry["approval"] != "approved" or not entry["meaning"] or not entry["type"]:
            return "no complete approved dictionary entry for '%s' on %s" % (attr, boundary)
        if value is None or not value.strip():
            if not holding and not entry["blank_meaning"]:
                return "no declared blank meaning for '%s' on %s" % (attr, boundary)
        elif entry["type"] not in TYPES or not _type_ok(entry["type"], value):
            return "%r is not a valid %s for '%s' on %s" % (value, entry["type"], attr, boundary)
        elif not holding and entry["type"] == "code" and entry["allowed"] and value not in map(str.strip, entry["allowed"].split("|")):
            return "%r is outside the domain of '%s' on %s" % (value, attr, boundary)


def _type_ok(typ, value):
    if typ not in TYPES:
        return False   # an unsupported type never validates anything
    if typ in ("text", "code"):
        return True
    if typ == "name":
        return bool(NAME_RE.fullmatch(value)) and "--" not in value   # spliced into SQL: no comment (review lenses NB61)
    s = value   # never stripped: " 2026-01-01\n" stored as given would never equal 2026-01-01 (cold read 2026-12-25, break 9)
    if typ == "integer":
        return bool(INT_RE.fullmatch(s))   # not "---42", not "²" (isdigit() took both; int() can't read "²")
    if typ == "decimal":
        return bool(DEC_RE.fullmatch(s))   # not ".-14", not "---3.14"
    if typ == "date":   # YYYY-MM-DD, and a real calendar day (31 February is refused)
        if not DATE_RE.fullmatch(s):
            return False
        parts = s.split("-")
        try:
            datetime.date(int(parts[0]), int(parts[1]), int(parts[2]))
        except ValueError:
            return False
        return True
    return False


@functools.lru_cache(maxsize=65536)   # names repeat across rows and batches; the answer depends only on the name
def _name_problem(what, name):
    """Why an entity ID or attribute name can't be a key, or None, by the checks in name-checks.csv (cold read
    2026-12-25, break 9: a zero-width name, an empty entity ID were admitted)."""
    for check in NAME_CHECKS:
        if check == "not empty" and (name is None or not name.strip()):
            return "the %s is empty" % what
        if name is None:
            return None
        if check == "no surrounding whitespace" and name != name.strip():
            return "the %s %r has surrounding whitespace" % (what, name)
        if check.startswith("category "):
            bad = [c for c in name if unicodedata.category(c) == check[9:]]
            if bad:
                return "the %s %r holds an invisible character %s (%s)" % (
                    what, name, "U+%04X" % ord(bad[0]), unicodedata.name(bad[0], check[9:]).lower())
    return None


def _says_nothing(value):
    """True if a text has nothing visible in it: empty, or only whitespace and invisible characters (format, control
    and separator categories). Cross-family review of v0.3.7: a zero-width meaning was admitted."""
    return value is None or all(c.isspace() or unicodedata.category(c) in ("Cf", "Cc", "Zl", "Zp", "Zs") for c in value)


def _interval_problem(vf, vt):
    """Why a valid interval can't be stored, or None: both ends are calendar dates when given (run 2, finding 4)."""
    # Bounds are stored as supplied and compared lexically, so they must already be canonical: no padding (challenge C30).
    bad = [d for d in (vf, vt) if d is not None and
           (not DATE_RE.fullmatch(d) or not _type_ok("date", d))]
    if bad:
        return "valid interval %r isn't a calendar date (YYYY-MM-DD)" % (bad[0],)
    return None


def _empty_span(vf, vt):
    """Intervals are closed calendar spans, [valid_from, valid_to]: valid_to is the LAST day the fact holds (spec 18.6,
    19.1: the final valid day is inclusive; Will, 2026-12-13). The kernel, the semantic layer and the BI surfaces all
    read them that way (run 2, finding 3). A span ending before it starts holds on no day; flagship decision F-F3
    says such a span is held, not refused with its whole batch. A one-day span has valid_from = valid_to."""
    return vf is not None and vt is not None and vt < vf


def _latest_time(conn):
    """The latest recorded time anywhere in the store: admissions, approvals, supersessions and decisions."""
    return conn.execute(LATEST_TIME_SQL).fetchone()[0]


def _real_time(at):
    """True when a TIME_RE-shaped time names a day and minute that exist (no month 13, no Feb 30, no 25:00).
    Times compare as text, so one impossible time would block every real one after it."""
    try:
        datetime.datetime.strptime(at, "%Y-%m-%dT%H:%M:%SZ" if len(at) == 20 else "%Y-%m-%dT%H:%MZ")
    except ValueError:
        return False
    return True


def _parse_time(at):
    return datetime.datetime.strptime(at, "%Y-%m-%dT%H:%M:%SZ" if len(at) == 20 else "%Y-%m-%dT%H:%MZ")


def _time_problem(conn, at, writes_store=True):
    """Why recorded time `at` can't be used, or None. Times are compared as text, so a store keeps one UTC shape
    (YYYY-MM-DDTHH:MMZ, or with seconds), and a new time may not be earlier than anything already recorded.
    On a store with real_clock on, it may not be more than future_allowance_minutes ahead of this machine's clock
    (settings.csv; cold read 2026-12-25, break 4). writes_store: the write changes stored rows (an admission, an
    approval, a rejection, a retry), so on a store whose same_time is 'closed' it must be later than every stored write,
    and "what did we believe at T?" never changes once T has rows (break 5). A decision alone may share the time."""
    if not isinstance(at, str) or not TIME_RE.fullmatch(at):
        return "recorded time %r isn't a UTC time of the form YYYY-MM-DDTHH:MMZ (or with seconds)" % (at,)
    if not _real_time(at):
        return "recorded time %s has the right shape but isn't a real calendar date and clock time" % (at,)
    if getattr(conn, "real_clock", True):
        limit = datetime.datetime.now(datetime.timezone.utc).replace(tzinfo=None) + FUTURE_ALLOWANCE
        if _parse_time(at) > limit:
            return ("recorded time %s is ahead of this machine's clock by more than %s minutes; one far-future time"
                    " would refuse every later write (open a simulation with connect(real_clock=False))"
                    % (at, SETTINGS["future_allowance_minutes"]))
    latest = _latest_time(conn)
    if latest is None:
        return None
    if len(latest) != len(at):
        return "recorded time %s doesn't match the store's shape (%s); one store keeps one shape" % (at, latest)
    if at < latest:
        return ("recorded time %s is earlier than the latest recorded time (%s); a backdated write would rewrite what"
                " we believed" % (at, latest))
    if writes_store and getattr(conn, "same_time", "open") == "closed" and at == conn.execute(LATEST_STORE_TIME_SQL).fetchone()[0]:
        return ("recorded time %s already has rows in the store; a second write at the same time would change what we"
                " believed at %s, so it needs a later time" % (at, at))
    return None


def _receipts(conn, run_id, steps):
    attempt = conn.execute("SELECT IFNULL(MAX(attempt), 0) + 1 FROM receipts WHERE run_id = ?", (run_id,)).fetchone()[0]
    conn.executemany("INSERT INTO receipts VALUES (?,?,?,?,?,?,?,?,?)",
                     [(run_id, attempt, i + 1) + s for i, s in enumerate(steps)])
    return attempt


def _input_hash(rows, policy, engine_holds=()):
    """What a retry must match: the staged rows, the policy and, when there are any, the engine's holds (an identical
    retry restates them; a changed or missing hold is different input). With no engine holds the hash is the one
    earlier admissions recorded, so their receipts still match."""
    body = [list(r[1:]) for r in rows] + [policy["name"], sorted(policy["auto_approve"])]
    if engine_holds:   # hostile hunt BEAST-DEC13-03: a changed or omitted engine hold was called an identical retry
        body.append(sorted(json.dumps(h, sort_keys=True, default=str) for h in engine_holds))
    return hashlib.sha256(json.dumps(body, default=str).encode()).hexdigest()


def admit(conn, batch_id, learned_at, policy=None, run_id=None, finalize=None, engine_holds=(), retry_of=None):
    """The gate: admit one batch as one admission unit, under one write lock (see _admit and _writer)."""
    with _writer(conn):
        return _admit(conn, batch_id, learned_at, policy, run_id, finalize, engine_holds, retry_of)


def _admit(conn, batch_id, learned_at, policy=None, run_id=None, finalize=None, engine_holds=(), retry_of=None):
    """The gate: admit one batch from intake as ONE admission unit (C1, C3, C7).

    Refuses the whole unit (raising Refusal; nothing from the unit remains except its receipt) on: an empty batch,
    an undefined attribute or one whose term is unapproved, lacks a meaning or type, or names an unsupported type;
    a value of the wrong type; a dictionary row outside the seed; a different meaning under an existing key (C8);
    a repeated batch ID whose input or policy differs from the first admission.
    Holds (not refuses) a blank with no declared meaning, a code outside its declared domain, and every row of a key
    on which two sources disagree within the batch. Replaces and archives existing values (C6). Rows of one key are
    taken in the declared authority order (see _authority), so input order never decides which source is stored.
    `finalize(conn)`, if given, runs inside the unit after the gates and before the commit receipt; if it fails, the
    whole unit is refused and its receipt records the failure (retry_holds uses this for releases and carries).
    `engine_holds`: rows an engine above the kernel held before staging (a row app's transition gate), as dicts with
    source_row, entity, attr, value, source, origin, valid_from, valid_to, code and reason. They are written inside the
    unit, so a refused unit leaves none behind, and a batch may consist of them alone (blind review run 2, finding 8:
    holds written outside the unit survived a refusal, and a held-only batch wrote no receipt).
    `retry_of`: for a retry, {source_row: (sequence, after_stmt)}. Rows of one key with different sequences came from
    different batches, so they aren't a disagreement: they are written in sequence order. A row is never written over
    a word stored after after_stmt (the last statement when it was first held): it goes into history behind that word
    (cross-family review of v0.3.8: a retry picked one hold per key, and compared minutes, not write order)."""
    run_id = run_id or "run:" + batch_id
    if getattr(conn, "approval", "origin") == "person":   # SEC-03: a shared store approves nothing by origin
        if policy and policy["auto_approve"]:
            msg = ("this store approves by a person only (approval='person'); policy %r would approve rows by"
                   " the origin their caller declares" % policy["name"])
            _receipts(conn, run_id, [("check approval policy", "store_rules", "",
                                      "shared store approves by a person only", "fail", msg)])
            raise Refusal([msg])
        policy = STRICT_POLICY
    policy = policy or DEFAULT_POLICY
    retry_of = retry_of or {}

    def seq(srow):
        return retry_of.get(srow, (0, None))[0]
    rows = conn.execute("SELECT row_id, source_row, entity, attr, value, source, origin, valid_from, valid_to FROM intake"
                        " WHERE batch_id = ? ORDER BY row_id", (batch_id,)).fetchall()
    ihash = _input_hash(rows, policy, engine_holds)
    steps = []

    def step(name, read, wrote, check, result, detail=""):
        steps.append((name, read, wrote, check, result, detail))

    if conn.execute("SELECT 1 FROM decisions WHERE decision_id=?", (batch_id,)).fetchone():
        step("check batch identity", "decisions", "", "distinct batch and decision IDs", "fail", batch_id)
        _receipts(conn, run_id, steps)
        raise Refusal(["batch %s already names a decision" % batch_id])
    prior = conn.execute("SELECT input_hash FROM admitted_batches WHERE batch_id = ?", (batch_id,)).fetchone()
    if prior:
        same = prior[0] == ihash
        step("check prior admission", "admitted_batches", "", "a retry must match its first input and policy",
             "pass" if same else "fail", "identical retry: nothing to do" if same else "input or policy changed")
        _receipts(conn, run_id, steps)
        if not same:
            raise Refusal(["batch %s was already admitted with different input or policy; use a new batch" % batch_id])
        return {"run_id": run_id, "admitted": 0, "held": 0, "note": "already admitted (identical retry)"}
    problem = _time_problem(conn, learned_at)
    if problem:   # receipts name this step only when it fails
        step("check recorded time", "store, decisions", "", "one UTC shape; recorded time never moves backwards", "fail", problem)
        _receipts(conn, run_id, steps)
        raise Refusal([problem])
    step("read intake", "intake[%s]" % batch_id, "", "batch is not empty", "pass" if rows or engine_holds else "fail",
         "%d rows" % len(rows) + (", %d held by the engine" % len(engine_holds) if engine_holds else ""))
    if not rows and not engine_holds:
        _receipts(conn, run_id, steps)
        raise Refusal(["batch %s has no rows" % batch_id])

    conn.execute("SAVEPOINT unit")
    try:
        refusals, admitted, held = [], 0, 0
        ordered = []
        for r in sorted(rows, key=_authority(policy, seq)):   # names first: a bad entity or attribute name refuses the unit
            problem = (_name_problem("entity ID", r[2]) or _name_problem("attribute name", r[3])
                       or (r[2][:5] in ("term:", "edge:") and _name_problem("name after %r" % r[2][:5], r[2][5:]))
                       or (r[6] not in ORIGINS and "origin %r isn't one of %s" % (r[6], ORIGINS)))
            if problem:
                refusals.append("%s: %s" % (r[1], problem))
            else:
                ordered.append(r)
        term_rows = [r for r in ordered if r[2].startswith("term:") and r[3] in SEED_TERM_ATTRS]
        data_rows = [r for r in ordered if not (r[2].startswith("term:") and r[3] in SEED_TERM_ATTRS)]
        # 1. Seed dictionary rows first, so data (and extended term metadata) in the same unit can use them (C3).
        # Two sources of the same standing (both approved by the policy, or both proposals) that disagree about one
        # dictionary setting refuse the unit: the authority order would otherwise let sort order pick a term's codes or
        # type (review lenses R1, finding 5). A proposal beside an approved value still waits beside it.
        claims = {}
        for (_rid, srow, ent, attr, value, source, origin, vf, vt) in term_rows:
            claims.setdefault((ent, attr, vf or "", origin in policy["auto_approve"]), {}).setdefault((value, vt), srow)
        disputed = {}
        for (ent, attr, vf, _standing), vals in claims.items():
            if len(vals) > 1:
                disputed.setdefault((ent, attr, vf), []).extend(sorted(vals.items(), key=lambda x: x[1]))
        for standing in (True, False):   # periods that overlap with different values, starting on different days
            same = [r for r in term_rows if (r[6] in policy["auto_approve"]) == standing]
            for (ent, attr, vf, _sq) in _overlaps(same):
                disputed.setdefault((ent, attr, vf or ""), []).extend(
                    ((r[4], r[8]), r[1]) for r in same if (r[2], r[3], r[7]) == (ent, attr, vf))
        for (ent, attr, vf), vals in sorted(disputed.items()):
            refusals.append("%s: sources disagree in one batch about %s.%s (%s); the dictionary takes one answer per batch"
                            % ("/".join(r for _v, r in vals), ent, attr, " vs ".join(repr(v[0]) for v, _r in vals)))
        for (_rid, srow, ent, attr, value, source, origin, vf, vt) in term_rows:
            if (ent, attr, vf or "") in disputed:
                continue
            problem = _interval_problem(vf, vt) or ("valid interval [%s, %s] is reversed" % (vf, vt)
                                                    if _empty_span(vf, vt) else None)
            if problem:   # dictionary rows pass the same interval check as data (run 2, finding 4)
                refusals.append("%s: %s on '%s'" % (srow, problem, attr))
                continue
            if attr not in SEED_TERM_ATTRS:
                refusals.append("%s: '%s' is not a dictionary attribute (seed %s)" % (srow, attr, SEED_HASH[:12]))
                continue
            if attr == "type" and value not in TYPES:
                refusals.append("%s: '%s' is not a supported type %s" % (srow, value, TYPES))
                continue
            if attr == "type":   # a new type must fit every value already stored in its period (run 2, finding 5; C91)
                if conn.execute("SELECT 1 FROM current WHERE entity=? AND attr='type'", (ent,)).fetchone():
                    lo, hi = vf or FIRST_DAY, vt or LAST_DAY
                    misfits = [v for (v,) in conn.execute("SELECT value FROM current WHERE attr = ? AND value IS NOT NULL"
                                                         " AND IFNULL(valid_from, '0001-01-01') <= ?"
                                                         " AND IFNULL(valid_to, '9999-12-31') >= ?"
                                                         " AND NOT (entity GLOB 'term:*' AND attr IN (%s)) AND NOT (entity GLOB 'edge:*' AND attr IN ('from','kind','to','rule'))"
                                                         % ",".join("?" * len(SEED_TERM_ATTRS)),
                                                         (ent[5:], hi, lo) + SEED_TERM_ATTRS) if not _type_ok(value, v)]
                    if misfits:
                        refusals.append("%s: '%s' can't become %s: %d stored value(s) don't fit, such as %r"
                                        % (srow, ent[5:], value, len(misfits), misfits[0]))
                        continue
            if (attr == "meaning" or attr in BOUND_TERM_ATTRS) and _says_nothing(value):   # review of v0.3.9: unit too
                refusals.append("%s: '%s' has an empty %s; it must say something (cold read 2026-12-25, break 9; spaces"
                                " and invisible characters alone say nothing)" % (srow, ent[5:], attr))
                continue
            if attr in BOUND_TERM_ATTRS:   # C8 binds the approved reading (meaning, unit, grain...: term-attrs.csv binds);
                existing = _term(conn, ent[5:])   # a proposal doesn't claim the key (cold read, break 2; blind read BUG-09)
                settled = existing and existing["approved"].get(attr)
                draft = existing and existing["proposed"].get(attr)
                if settled and settled != value:
                    refusals.append("%s: key '%s' already %s '%s'; a different %s needs a different key (C8)"
                                    % (srow, ent[5:], "means" if attr == "meaning" else "has %s" % attr, settled,
                                       attr.replace("_", " ")))
                    continue
                if not settled and draft and draft != value and origin not in policy["auto_approve"]:
                    refusals.append("%s: key '%s' already has a proposed %s '%s'; approve or reject it before"
                                    " proposing another (C8)" % (srow, ent[5:], attr.replace("_", " "), draft))
                    continue
            admitted += _write(conn, batch_id, srow, ent, attr, value, source, origin, policy, vf, vt, learned_at, run_id)
        if not refusals:
            for name in sorted({r[2][5:] for r in term_rows}):
                problem = _check_dictionary(conn, name)
                if problem:
                    refusals.append("term:%s: %s" % (name, problem))
        step("admit dictionary rows", "intake term:*", "store term:*", "seed attributes; supported types; one meaning per key (C8)",
             "fail" if refusals else "pass", "; ".join(refusals))
        # 2. Data rows. Keys on which sources disagree in this batch are held in full: no winner by arrival order.
        by_key = {}
        for r in data_rows:   # value AND end date: same value, different valid_to is a disagreement (run 2, finding 1)
            if _empty_span(r[7], r[8]):
                continue
            by_key.setdefault((r[2], r[3], r[7], seq(r[1])), set()).add((r[4], r[8]))
        conflicted = {k for k, vals in by_key.items() if len(vals) > 1}
        conflicted |= _overlaps(data_rows, seq)
        bad_interval = set()
        for (_rid, srow, ent, attr, value, source, origin, vf, vt) in data_rows:
            ev = (source, origin, vf, vt)
            problem = _interval_problem(vf, vt)
            if problem:   # every data row, links included, before anything else (run 2, finding 4)
                if srow not in bad_interval:   # one reason per source row, naming the first attribute it reached
                    bad_interval.add(srow)
                    refusals.append("%s: %s on '%s'; reported once per source row" % (srow, problem, attr))
                continue
            if ent.startswith("edge:") and attr in ("from", "kind", "to", "rule"):
                if _empty_span(vf, vt):
                    held += _reversed(conn, batch_id, srow, ent, attr, value, ev, vf, vt, learned_at)
                    continue
                if (ent, attr, vf, seq(srow)) in conflicted:
                    held += _hold(conn, batch_id, srow, ent, attr, value, ev, "HOLD-CONFLICT",
                                  "sources disagree in one batch about %s.%s; this one (%s) says %r" % (ent, attr, source, value), learned_at)
                    continue
                admitted += _write(conn, batch_id, srow, ent, attr, value, source, origin, policy, vf, vt, learned_at, run_id,
                                   retry_of.get(srow, (0, None))[1])
                continue
            day = vf or FIRST_DAY   # the dictionary in force on the day the value holds (cold read 2026-12-25, break 8)
            term = _term(conn, attr, on=day)
            if term is None or not term["meaning"] or not term["type"]:
                refusals.append("%s: attribute '%s' has no complete dictionary entry (meaning and type) in force on %s (C3)"
                                % (srow, attr, day))
                continue
            if term["approval"] != "approved":
                refusals.append("%s: attribute '%s' is only %s in the dictionary (C3)" % (srow, attr, term["approval"]))
                continue
            if term["type"] not in TYPES:
                refusals.append("%s: attribute '%s' declares an unsupported type '%s'" % (srow, attr, term["type"]))
                continue
            if value is not None and value.strip() != "" and not _type_ok(term["type"], value):
                # a wrong type refuses the unit even on a key whose sources disagree: the conflict hold never hides it
                # (hostile hunt GEMINI-HH-03: the hold ran first, so the batch committed around a value of the wrong type)
                refusals.append("%s: '%s' is not a valid %s for '%s'" % (srow, value, term["type"], attr))
                continue
            # An existing blank/domain hold still needs fatal dictionary and type checks.
            blank = value is None or not value.strip()
            unknown = not blank and term["type"] == "code" and term["allowed"] and value not in map(str.strip, term["allowed"].split("|"))
            problem = _span_problem(conn, attr, value, vf, vt, holding=unknown or (blank and not term["blank_meaning"]))
            if problem:
                refusals.append("%s: %s" % (srow, problem))
                continue
            if _empty_span(vf, vt):   # after the term and type checks, so it never hides a refusal (review lenses NB60)
                held += _reversed(conn, batch_id, srow, ent, attr, value, ev, vf, vt, learned_at)
                continue
            if (ent, attr, vf, seq(srow)) in conflicted:
                held += _hold(conn, batch_id, srow, ent, attr, value, ev, "HOLD-CONFLICT",
                              "sources disagree in one batch about %s.%s; this one (%s) says %r" % (ent, attr, source, value), learned_at)
                continue
            if value is None or value.strip() == "":
                if term["blank_meaning"]:
                    value = None   # a declared blank: admitted; its meaning lives in the dictionary
                else:
                    held += _hold(conn, batch_id, srow, ent, attr, value, ev, "HOLD-BLANK",
                                  "blank with no declared meaning for '%s'" % attr, learned_at)
                    continue
            if unknown:
                held += _hold(conn, batch_id, srow, ent, attr, value, ev, "HOLD-UNKNOWN-CODE",
                              "'%s' is outside the declared domain of '%s'" % (value, attr), learned_at)
                continue
            admitted += _write(conn, batch_id, srow, ent, attr, value, source, origin, policy, vf, vt, learned_at, run_id,
                               retry_of.get(srow, (0, None))[1])
        keys = {(r[1], r[2], r[3]) for r in rows}
        for h in engine_holds:
            try:
                _check_input(h)
            except Refusal as exc:
                refusals.extend(exc.reasons)
                continue
            key = h["source_row"], h.get("entity"), h.get("attr")
            row, ent, attr = key
            vf, vt = h.get("valid_from"), h.get("valid_to")
            if (row.startswith(RETRY_ROW)
                    or any(not isinstance(x, str) or not x.strip()
                           for x in (ent, attr, h["source"], h.get("code"), h.get("reason")))
                    or key in keys or _name_problem("entity ID", ent) or _name_problem("attribute name", attr)
                    or (ent[:5] in ("term:", "edge:") and _name_problem("name", ent[5:]))
                    or h.get("origin") not in (None, *ORIGINS)
                    or _interval_problem(vf, vt) or (vf and vt and vf > vt)):
                refusals.append("%s: invalid or duplicate engine hold" % row)
                continue
            keys.add(key)
            held += _hold(conn, batch_id, h["source_row"], h["entity"], h["attr"], h.get("value"),
                          (h.get("source"), h.get("origin"), h.get("valid_from"), h.get("valid_to")), h["code"], h["reason"],
                          learned_at)
        step("gate data rows", "intake data", "store, holds", "complete approved term; type; domain; conflicts held",
             "fail" if refusals else "pass", "; ".join(refusals))
        if refusals:
            raise Refusal(refusals)
        conn.execute("INSERT INTO admitted_batches VALUES (?,?,?,?,?)", (batch_id, run_id, learned_at, ihash, policy["name"]))
        if finalize:
            try:
                fin = finalize(conn)
            except Exception as e:
                step("finalize", "outcomes", "holds", "follow-up work succeeds inside the unit", "fail", str(e)[:200])
                raise
            step("finalize", "outcomes", "holds", "follow-up work succeeds inside the unit", "pass", fin)
        commit = ("commit admission unit", "", "store", "all or nothing", "pass", "%d admitted, %d held" % (admitted, held))
        # the success receipt is part of the unit, written after all its work; the commit step lives only in that
        # receipt, so if writing it fails, the refusal receipt below never claims a commit (Codex 927.1)
        _receipts(conn, run_id, steps + [commit])
        conn.execute("RELEASE unit")
    except Exception as e:
        conn.execute("ROLLBACK TO unit")
        conn.execute("RELEASE unit")
        step("refuse admission unit", "", "", "nothing from the unit remains", "pass", "rolled back: %s" % str(e)[:200])
        _receipts(conn, run_id, steps)   # the refusal receipt survives the rollback
        raise
    return {"run_id": run_id, "admitted": admitted, "held": held}


def _overlaps(data_rows, seq=lambda srow: 0):
    """Keys (entity, attr, valid_from) whose rows in this batch claim different values for periods that overlap but
    start on different days (cold read 2026-12-25, break 7: two sources a day apart were both stored as true). Spans
    are closed, [valid_from, valid_to], with a missing end open; rows with a bad or reversed interval are left to their
    own checks. Consecutive periods don't overlap, so a history in one batch still loads."""
    spans = {}
    for (_rid, srow, ent, attr, value, _source, _origin, vf, vt) in data_rows:
        if _interval_problem(vf, vt) or _empty_span(vf, vt):
            continue
        spans.setdefault((ent, attr, seq(srow)), []).append((vf or "", vt or "9999-12-31", value, vf))
    out = set()
    for (ent, attr, sq), rows in spans.items():
        rows.sort(key=lambda r: (r[0], r[1]))
        for i, (a_from, a_to, a_val, a_vf) in enumerate(rows):
            for j in range(i + 1, len(rows)):   # by index: no copy of the tail per row (review of v0.3.7)
                b_from, b_to, b_val, b_vf = rows[j]
                if b_from > a_to:
                    break   # sorted by start: nothing later can overlap this one
                if b_from != a_from and b_val != a_val:
                    out |= {(ent, attr, a_vf, sq), (ent, attr, b_vf, sq)}
    return out


def _outcome(conn, batch_id, srow, ent, attr, outcome, ref, value, source, origin):
    """Every row's fate, with its own evidence, so both sides of a corroboration stay readable without intake."""
    conn.execute("INSERT INTO outcomes VALUES (?,?,?,?,?,?,?,?,?)", (batch_id, srow, ent, attr, outcome, ref, value, source, origin))


def _authority(policy, seq=lambda srow: 0):
    """The declared authority order for rows of one key within one unit: rows the policy approves come before rows it
    leaves proposed, then by source, origin and source row. The first is stored; agreeing rows after it corroborate.
    Input order never decides which source is stored, and corroboration never changes anyone's approval."""
    def key(r):
        _rid, srow, ent, attr, value, source, origin, vf, vt = r
        # Replay approved corrections forward. Pending words then see the actual winners,
        # newest proposal first, without treating still-held inputs as blockers.
        rank = seq(srow)
        automatic = origin in policy["auto_approve"]
        return (ent, attr, (0, rank) if automatic or not rank else (1, -rank), vf or "", 0 if automatic else 1, source, origin, srow)
    return key


def _write(conn, batch_id, srow, ent, attr, value, source, origin, policy, vf, vt, learned_at, came_from, after=None):
    """Store one gated row (C6). A row the policy leaves proposed never replaces an approved one: it waits beside it
    until approve() or reject() decides (blind review run 2, finding 2: an AI proposal used to archive the approved
    value it disagreed with, so approved-only readers lost the fact). A newer proposal replaces an older one.
    after: for a retried hold, the held word's place in write order (see _word_pos). A word stored after it (outside
    this unit) is newer, so the retried row goes into history behind it instead of replacing it or waiting beside it."""
    approved = origin in policy["auto_approve"]
    cur_rows = conn.execute("SELECT stmt_id, value, valid_to, source, origin, admitted_in, approval FROM current"
                            " WHERE entity=? AND attr=? AND IFNULL(valid_from,'')=IFNULL(?,'')"
                            " ORDER BY stmt_id", (ent, attr, vf)).fetchall()
    # A tail trim keeps the stated start. A synthetic head cut cannot replace a whole word.
    cur_rows = [r for r in cur_rows if _stated_start(conn, r[0], r[5]) == (vf or None)]
    appr = [r for r in cur_rows if r[6] == "approved"]
    prop = [r for r in cur_rows if r[6] != "approved"]
    if not approved and appr and (appr[-1][1], appr[-1][2]) == (value, vt):
        a = appr[-1]
        if prop and prop[-1][3] == source and (after is None or _word_pos(conn, prop[-1][0], prop[-1][5]) <= after):
            # This source withdrew its disagreement. Keep another source's proposal pending.
            conn.execute("UPDATE store SET superseded_at=?, superseded_by=? WHERE stmt_id=?",
                         (learned_at, a[0], prop[-1][0]))
        same_unit = a[5] == batch_id or conn.execute("SELECT 1 FROM outcomes WHERE batch_id=? AND ref=? AND"
                                                    " outcome='unchanged'", (batch_id, a[0])).fetchone()
        _outcome(conn, batch_id, srow, ent, attr, "corroborated" if same_unit else "unchanged", a[0], value, source, origin)
        return 0   # a proposal that agrees with the approved value adds nothing to decide
    if approved:
        old = appr[-1] if appr else (prop[-1] if prop else None)
    else:
        old = prop[-1] if prop else None
    if old and (old[1], old[2], old[3], old[4]) == (value, vt, source, origin):
        _outcome(conn, batch_id, srow, ent, attr, "unchanged", old[0], value, source, origin)
        return 0   # nothing material changed
    remaining = [(vf, vt)]
    if after is not None:
        later = [r for r in cur_rows if (r[6] == "approved" or (r is old and not approved))
                 and _word_pos(conn, r[0], r[5]) > after]
        if not later:   # a newer same-start word cut into a piece stays newer (C91, mirrors approve()'s _stated_start)
            later = [r for r in conn.execute(
                "SELECT stmt_id, admitted_in FROM current WHERE entity=? AND attr=? AND (approval='approved' OR ?)"
                " AND " + IS_PIECE + " ORDER BY stmt_id", (ent, attr, not approved))
                if _word_pos(conn, r[0], r[1]) > after and _stated_start(conn, r[0], r[1]) == (vf or None)]
        # A shortening still ended the original span even if it has since been archived.
        if not later and approved:
            later = [r for r in conn.execute(
                "SELECT stmt_id, admitted_in FROM store WHERE entity=? AND attr=? AND source=?"
                " AND approval='approved' AND superseded_at IS NOT NULL AND valid_from IS ? ORDER BY stmt_id",
                (ent, attr, source, vf))
                if _word_pos(conn, *r) > after and _piece_of(conn, *r) is None]
        if not later:
            for newer in conn.execute(
                    "SELECT stmt_id, admitted_in, valid_from, valid_to FROM current"
                    " WHERE entity=? AND attr=? AND (approval='approved' OR ?)",
                    (ent, attr, not approved)):
                if _word_pos(conn, newer[0], newer[1]) > after:
                    reduced = _minus(remaining, newer[2:])
                    if reduced != remaining:
                        blocker = newer[0]
                        remaining = reduced
                    if not remaining:
                        later = [newer]
                        break
        if later:   # the held word is older than this one: history, never current
            cur = conn.execute("INSERT INTO store (entity, attr, value, source, origin, approval, approved_by, valid_from,"
                               " valid_to, learned_at, superseded_at, superseded_by, came_from, admitted_in)"
                               " VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
                               (ent, attr, value, source, origin, "approved" if approved else "proposed",
                                policy["name"] if approved else None, vf, vt, learned_at, learned_at, later[-1][0],
                                came_from, batch_id))
            _outcome(conn, batch_id, srow, ent, attr, "overtaken", cur.lastrowid, value, source, origin)
            # A same-source shortening cannot restore days this intermediate word removed.
            if approved and conn.execute("SELECT 1 FROM store WHERE stmt_id=? AND source=? AND valid_from IS ?",
                                         (later[-1][0], source, vf)).fetchone():
                older = conn.execute("SELECT stmt_id, admitted_in, value, valid_from, valid_to FROM current"
                                     " WHERE entity=? AND attr=? AND source=? AND approval='approved'",
                                     (ent, attr, source)).fetchall()
                for sid, batch, previous, start, end in older:
                    if _word_pos(conn, sid, batch) < after:
                        _trim_days(conn, sid, previous, start, end, [(vf, vt)], cur.lastrowid,
                                   ent, attr, learned_at, batch_id, srow)
            return 1
        if approved and old and old[6] != "approved" and _word_pos(conn, old[0], old[5]) > after:
            old = None   # a proposal written after the held word keeps waiting beside it (fourth pass, Antigravity)
    restated = old and conn.execute("SELECT 1 FROM outcomes WHERE batch_id=? AND ref=? AND outcome='unchanged'",
                                    (batch_id, old[0])).fetchone()
    if old and (old[5] == batch_id or restated) and (old[1], old[2]) == (value, vt):
        # admitted in this unit, or restated unchanged in this unit (Codex 927.3): the winner stays, this is evidence
        _outcome(conn, batch_id, srow, ent, attr, "corroborated", old[0], value, source, origin)
        return 0   # a second source agrees within this same admission unit: corroboration, not a new version
    cur = conn.execute("INSERT INTO store (entity, attr, value, source, origin, approval, approved_by, valid_from, valid_to,"
                       " learned_at, came_from, admitted_in) VALUES (?,?,?,?,?,?,?,?,?,?,?,?)",
                       (ent, attr, value, source, origin, "approved" if approved else "proposed",
                        policy["name"] if approved else None, vf, vt, learned_at, came_from, batch_id))
    if old and remaining != [(vf, vt)]:
        # A partial retry corrects only recovered days, even for a same-start word from another source.
        _trim_days(conn, old[0], old[1], vf, old[2], remaining, cur.lastrowid, ent, attr, learned_at, batch_id, srow)
    elif old:   # C6: replace and archive (a changed value, interval or provenance)
        conn.execute("UPDATE store SET superseded_at=?, superseded_by=? WHERE stmt_id=?", (learned_at, cur.lastrowid, old[0]))
    if approved:
        for pending in prop:
            if (pending is not old and pending[1:4] == (value, vt, source)
                    and (after is None or _word_pos(conn, pending[0], pending[5]) <= after)):
                conn.execute("UPDATE store SET superseded_at=?, superseded_by=? WHERE stmt_id=?",
                             (learned_at, cur.lastrowid, pending[0]))
    _outcome(conn, batch_id, srow, ent, attr, "admitted", cur.lastrowid, value, source, origin)
    if not approved and remaining != [(vf, vt)]:
        # Older pending words yield only the days this retry actually recovered.
        pending = conn.execute("SELECT stmt_id, admitted_in, value, valid_from, valid_to FROM current"
                               " WHERE entity=? AND attr=? AND approval='proposed'", (ent, attr)).fetchall()
        for sid, batch, previous, start, end in pending:
            if _word_pos(conn, sid, batch) >= after:
                continue
            _trim_days(conn, sid, previous, start, end, remaining, cur.lastrowid, ent, attr, learned_at, batch_id, srow)
        # Keep the proposal pending only on uncovered days. A trim must never promote it.
        _replace_with_pieces(conn, cur.lastrowid, value, remaining, blocker, ent, attr, learned_at, batch_id, srow)
    if approved:   # ... and over overlapping periods with other starts (BUG-02)
        _trim_overlaps(conn, cur.lastrowid, ent, attr, value, source, vf, vt, learned_at, batch_id, srow, after)
    return 1


# A trim can create a synthetic start. Only pieces retaining their stated start participate in C6.
IS_PIECE = ("EXISTS (SELECT 1 FROM outcomes o WHERE o.batch_id = current.admitted_in AND o.ref = current.stmt_id"
            " AND o.outcome = 'trimmed')")


def _piece_of(conn, stmt_id, admitted_in):
    """The stored row a trim wrote stmt_id from, or None if stmt_id is a word someone stated."""
    t = conn.execute("SELECT source_row FROM outcomes WHERE batch_id=? AND ref=? AND outcome='trimmed'",
                     (admitted_in, stmt_id)).fetchone()
    return int(t[0].rsplit(" (trims #", 1)[1].split(",", 1)[0]) if t else None


def _approval_boundary(conn, stmt_id, src):
    """Did a decision approve a proposed piece, starting a new write in its trim history?"""
    return conn.execute(
            "SELECT 1 FROM store parent JOIN store child ON child.stmt_id=?"
            " WHERE parent.stmt_id=? AND parent.approval='proposed' AND child.approval='approved'",
            (stmt_id, src)).fetchone() is not None


_NO_STATED_START = object()  # None is a real start for an open-ended interval.


def _stated_start(conn, stmt_id, admitted_in):
    """Follow ordinary trims to the stated start. Approval of a piece covers only
    its reviewed days, with no same-start claim at either the original or cut date."""
    child = stmt_id
    src = _piece_of(conn, stmt_id, admitted_in)
    while src is not None:
        stmt_id, admitted_in = src, conn.execute("SELECT admitted_in FROM store WHERE stmt_id=?", (src,)).fetchone()[0]
        if _approval_boundary(conn, child, stmt_id):
            return _NO_STATED_START
        child = stmt_id
        src = _piece_of(conn, stmt_id, admitted_in)
    return conn.execute("SELECT valid_from FROM store WHERE stmt_id=?", (stmt_id,)).fetchone()[0] or None


def _shift(day, n):
    return (datetime.date.fromisoformat(day) + datetime.timedelta(days=n)).isoformat()


FIRST_DAY, LAST_DAY = "0001-01-01", "9999-12-31"   # the calendar's ends: no period means every day between them


def _minus(spans, cut):
    """The days of spans (closed (from, to) pairs, None for an open end) outside cut."""
    clo, chi = cut[0] or FIRST_DAY, cut[1] or LAST_DAY
    out = []
    for vf, vt in spans:
        lo, hi = vf or FIRST_DAY, vt or LAST_DAY
        if hi < clo or lo > chi:
            out.append((vf, vt))
            continue
        if lo < clo:   # clo > FIRST_DAY here, so the day before it exists (review of v0.3.9: 0001-01-01 overflowed)
            out.append((vf, _shift(clo, -1)))
        if hi > chi:
            out.append((_shift(chi, 1), vt))
    return out


def _trim_overlaps(conn, stmt_id, ent, attr, value, source, vf, vt, at, batch_id, srow, after=None, *, piece=False):
    """C6 over periods (blind read 2026-12-26, BUG-02): the approved value just written (stmt_id) replaces every older
    approved value of the key from the same source whose period overlaps its own with a different start, for the
    overlapping days only; an agreeing value too, so one source never has two approved rows for one day (fourth pass on
    v0.3.9: readers counted two agreeing rows as a conflict). A source's later word about its own earlier statement is a correction; two
    sources disagreeing over overlapping days is a conflict, never won by arrival order (as in one batch, C6): both
    stay, and readers show it (the semantic layer's '(conflict)'). source None (approve(): a person decided) trims
    whatever the overlapped value's source. A trimmed row is archived whole; what's left of it is written again, same
    value and provenance, and keeps the trimmed word's place in write order (_word_pos), so a date never reads two
    approved values. For a retried word (after), every overlapping approved value written after the held word is newer:
    the retried row keeps only the days outside all of them (cross-family review of v0.3.9: it kept the second's).
    Days are closed calendar spans; no period means always."""
    lo, hi = vf or FIRST_DAY, vt or LAST_DAY
    rows = conn.execute("SELECT stmt_id, value, valid_from, valid_to, admitted_in FROM current WHERE entity=? AND attr=?"
                        " AND approval='approved' AND stmt_id <> ? AND (? OR IFNULL(valid_from,'') <> IFNULL(?,'') OR " + IS_PIECE + ")"
                        " AND (? IS NULL OR source = ?)"
                        " AND IFNULL(valid_from,'0001-01-01') <= ? AND IFNULL(valid_to,'9999-12-31') >= ?",
                        (ent, attr, stmt_id, piece, vf, source, source, hi, lo)).fetchall()
    newer = [r for r in rows if after is not None and _word_pos(conn, r[0], r[4]) > after]
    if after is not None and source is not None:
        # Other sources can protect their newer days but this retry cannot trim them.
        newer.extend(r for r in conn.execute(
            "SELECT stmt_id, value, valid_from, valid_to, admitted_in FROM current"
            " WHERE entity=? AND attr=? AND approval='approved' AND source<>?"
            " AND IFNULL(valid_from,'0001-01-01') <= ? AND IFNULL(valid_to,'9999-12-31') >= ?",
            (ent, attr, source, hi, lo)) if _word_pos(conn, r[0], r[4]) > after)
    pieces = [(vf, vt)]
    if newer:   # the retried word keeps the days outside every newer value
        for r in newer:
            pieces = _minus(pieces, (r[2], r[3]))
    # Resolve blockers across all sources before cutting any older evidence.
    for r in rows:
        if r not in newer:
            _trim_days(conn, r[0], r[1], r[2], r[3], pieces, stmt_id, ent, attr, at, batch_id, srow)
    if newer:
        _replace_with_pieces(conn, stmt_id, value, pieces, newer[0][0], ent, attr, at, batch_id, srow)


def _trim_days(conn, sid, value, start, end, cuts, by, ent, attr, at, batch_id, srow):
    """Keep the original row and its identity if no recovered day intersects it."""
    spans = [(start, end)]
    for cut in cuts:
        spans = _minus(spans, cut)
    if spans != [(start, end)]:
        _replace_with_pieces(conn, sid, value, spans, by, ent, attr, at, batch_id, srow)


def _replace_with_pieces(conn, old_id, value, pieces, by, ent, attr, at, batch_id, srow):
    """Archive stored row old_id (superseded by row `by`) and write its remaining days with the original approval, same value
    and provenance; each piece's outcome names the row it comes from, which is how _word_pos finds its place."""
    orow = conn.execute("SELECT source, origin, approved_by, came_from, approval FROM store WHERE stmt_id=?", (old_id,)).fetchone()
    conn.execute("UPDATE store SET superseded_at=?, superseded_by=? WHERE stmt_id=?", (at, by, old_id))
    for n, (pvf, pvt) in enumerate(pieces, 1):
        cur = conn.execute("INSERT INTO store (entity, attr, value, source, origin, approval, approved_by, valid_from,"
                           " valid_to, learned_at, came_from, admitted_in) VALUES (?,?,?,?,?,?,?,?,?,?,?,?)",
                           (ent, attr, value, orow[0], orow[1], orow[4], orow[2], pvf, pvt, at, orow[3], batch_id))
        _outcome(conn, batch_id, "%s (trims #%d, part %d)" % (srow, old_id, n), ent, attr, "trimmed", cur.lastrowid, value,
                 orow[0], orow[1])


def _word_pos(conn, stmt_id, admitted_in):
    """Where a stored word sits in write order: its statement ID, or, for a row a retry stored, the place of the word it
    held (just after the hold's watermark, then by first hold), so an old word stored late still counts as old. A piece
    a trim wrote again sits where the row it comes from sat (cross-family review of v0.3.9)."""
    src = _piece_of(conn, stmt_id, admitted_in)
    # A decision keeps the proposal's interval lineage, but starts a new write.
    # Ordinary trims preserve approval state and still inherit their parent's order.
    if src is not None and _approval_boundary(conn, stmt_id, src):
        return (stmt_id, 0)
    if src is not None:
        return _word_pos(conn, src, conn.execute("SELECT admitted_in FROM store WHERE stmt_id=?", (src,)).fetchone()[0])
    o = conn.execute("SELECT source_row FROM outcomes WHERE batch_id=? AND ref=? AND outcome IN ('admitted', 'overtaken')"
                     " AND source_row GLOB 'retry-of-hold-[0-9]*'", (admitted_in, stmt_id)).fetchone()
    h = o and conn.execute("SELECT after_stmt, IFNULL(origin_hold, hold_id), held_at FROM holds WHERE hold_id=?",
                           (int(o[0][14:]),)).fetchone()
    if not h:
        return (stmt_id, 0)
    after = h[0] if h[0] is not None else conn.execute("SELECT IFNULL(MAX(stmt_id), 0) FROM store WHERE learned_at <= ?",
                                                       (h[2],)).fetchone()[0]
    return (after + 0.5, h[1])


def _reversed(conn, batch_id, srow, ent, attr, value, ev, vf, vt, at):
    return _hold(conn, batch_id, srow, ent, attr, value, ev, "HOLD-REVERSED-SPAN",
                 "valid interval [%s, %s] holds on no day: valid_to (the last valid day) is before valid_from (F-F3)"
                 % (vf, vt), at)


def _hold(conn, batch_id, srow, ent, attr, value, ev, code, reason, at):
    source, origin, vf, vt = ev
    cur = conn.execute("INSERT INTO holds (batch_id, source_row, entity, attr, value, source, origin, valid_from, valid_to,"
                       " code, reason, held_at, after_stmt) VALUES (?,?,?,?,?,?,?,?,?,?,?,?,"
                       " (SELECT IFNULL(MAX(stmt_id), 0) FROM store WHERE admitted_in <> ?))",   # write order, not minutes
                       (batch_id, srow, ent, attr, value, source, origin, vf, vt, code, reason, at, batch_id))
    _outcome(conn, batch_id, srow, ent, attr, "held", cur.lastrowid, value, source, origin)
    return 1


def decide(conn, decision_id, subject, choice, reason, decided_by, decided_at, effect=None):
    """Record a decision as a row. Decisions are never edits: what they change goes through the gate or approve().
    Its time follows the same rule as an admission's: one UTC shape, never earlier than anything already recorded.
    effect: what the decision does, from decision-effects.csv (release, keep, note...); the kernel acts on it, never on
    the free-text choice. retry_holds() acts only on an effect that releases holds (cold read 2026-12-25, break 3).
    None records no effect."""
    with _writer(conn):
        if conn.execute("SELECT 1 FROM intake WHERE batch_id=? UNION ALL SELECT 1 FROM admitted_batches"
                        " WHERE batch_id=?", (decision_id, decision_id)).fetchone():
            raise Refusal(["decision %s already names a batch" % decision_id])
        if effect is not None and effect not in DECISION_EFFECTS:
            raise Refusal(["decision effect %r isn't one of %s (decision-effects.csv)" % (effect, sorted(DECISION_EFFECTS))])
        problem = _time_problem(conn, decided_at, writes_store=False)
        if problem:
            raise Refusal([problem])
        # the holds that exist now, under this write lock: a minute can't order a decision and a hold, a watermark can
        # (cross-family review of v0.3.7: a release covered a hold made later in the same minute)
        conn.execute("INSERT INTO decisions VALUES (?,?,?,?,?,?,?,(SELECT IFNULL(MAX(hold_id), 0) FROM holds))",
                     (decision_id, subject, choice, reason, decided_by, decided_at, effect))


def approve(conn, entity, decided_by, decision_id, at, attr=None, reviewed=None):
    """Approve proposed rows as one atomic unit, under one write lock (see _approve and _writer)."""
    with _writer(conn):
        return _approve(conn, entity, decided_by, decision_id, at, attr, reviewed)


def _approve(conn, entity, decided_by, decision_id, at, attr=None, reviewed=None):
    """Approve proposed rows (all of an entity's, or one attribute's) as ONE atomic unit: record the decision, then
    replace each proposed row with an approved copy bound to that decision (C6). Refuses if nothing is proposed or
    the decision ID is already used. The proposed rows stay in history.
    reviewed: what the person looked at, as statement IDs or a dict (see _unreviewed). If given, what is proposed now
    must be exactly that, so a proposal swapped in after the review is refused, not approved unseen (review lenses R1,
    finding 3). The decision row names the values and statement IDs it approved either way. A proposal written before
    the approved value it waits beside is refused: it is a stale word, and approving it would replace newer approved
    knowledge (review lenses R1, finding 2; by write order since the cross-family review)."""
    q = ("SELECT stmt_id, attr, value, source, origin, valid_from, valid_to, learned_at FROM current WHERE entity=?"
         " AND approval='proposed'")
    args = (entity,) if not attr else (entity, attr)
    if attr:
        q += " AND attr=?"
    conn.execute("SAVEPOINT approval")
    try:
        rows = conn.execute(q, args).fetchall()
        if not rows:
            raise Refusal(["nothing proposed for %s%s" % (entity, "." + attr if attr else "")])
        rows.sort(key=lambda r: _word_pos(conn, r[0], conn.execute(   # write order, never store_key valid_from order (C91)
            "SELECT admitted_in FROM store WHERE stmt_id=?", (r[0],)).fetchone()[0]))
        if conn.execute("SELECT 1 FROM decisions WHERE decision_id=?", (decision_id,)).fetchone():
            raise Refusal(["decision %s already exists" % decision_id])
        if reviewed is not None:
            unseen = _unreviewed(rows, reviewed)
            if unseen:
                raise Refusal(["what is proposed now isn't what was reviewed: %s; review again" % "; ".join(unseen)])
        for (_sid, a, value, _s, _o, _vf, _vt, _l) in rows:
            if entity.startswith("term:") and a in BOUND_TERM_ATTRS:   # C8 holds at approval too, across every start date
                other = conn.execute("SELECT value FROM current WHERE entity=? AND attr=? AND approval='approved'"
                                     " AND value IS NOT ?", (entity, a, value)).fetchone()   # NULL too (review of v0.3.9)
                if other:   # cross-family review of v0.3.7: a dated AI draft was approved beside the person's meaning
                    raise Refusal(["key '%s' already %s %r; approving the proposed %s %r would give it two (C8)."
                                   " Reject the proposal, or use a different key"
                                   % (entity[5:], "means" if a == "meaning" else "has %s" % a.replace("_", " "), other[0],
                                      a.replace("_", " "), value)])
            if entity.startswith("term:") and a == "type":   # values admitted while the type waited must fit it now
                lo, hi = _vf or FIRST_DAY, _vt or LAST_DAY
                misfits = [v for (v,) in conn.execute("SELECT value FROM current WHERE attr = ? AND value IS NOT NULL"
                                                     " AND IFNULL(valid_from, '0001-01-01') <= ?"
                                                     " AND IFNULL(valid_to, '9999-12-31') >= ?"
                                                     " AND NOT (entity GLOB 'term:*' AND attr IN (%s)) AND NOT (entity GLOB 'edge:*' AND attr IN ('from','kind','to','rule'))"
                                                     % ",".join("?" * len(SEED_TERM_ATTRS)),
                                                     (entity[5:], hi, lo) + SEED_TERM_ATTRS) if not _type_ok(value, v)]
                if misfits:   # hostile hunt BEAST-DEC13-02: approval left a stored 12.50 under an integer type
                    raise Refusal(["'%s' can't become %s: %d stored value(s) don't fit, such as %r; the old type and the"
                                   " proposal both stay" % (entity[5:], value, len(misfits), misfits[0])])
        for (_sid, a, value, _s, _o, vf, _vt, learned) in rows:
            mine = _word_pos(conn, _sid, conn.execute("SELECT admitted_in FROM store WHERE stmt_id=?", (_sid,)).fetchone()[0])
            newer = next((r[0] for r in conn.execute(   # write order, not the minute; a retried word sits where it was held
                "SELECT learned_at, stmt_id, admitted_in, valid_from, valid_to FROM current"
                " WHERE entity=? AND attr=? AND approval='approved'",
                (entity, a)) if (_stated_start(conn, r[1], r[2]) == (vf or None)
                                 or ((r[3] or FIRST_DAY) <= (_vt or LAST_DAY)
                                     and (vf or FIRST_DAY) <= (r[4] or LAST_DAY)))
                and _word_pos(conn, r[1], r[2]) > mine), None)
            if newer:
                raise Refusal(["the proposal for %s.%s (%r, learned %s) is older than the approved value written after it"
                               " (learned %s); reject it, or propose again" % (entity, a, value, learned, newer)])
        problem = _time_problem(conn, at)   # approval writes stored rows: the stricter rule, before its decision
        if problem:
            raise Refusal([problem])
        for (_sid, a, value, _s, _o, vf, _vt, _l) in rows:   # recheck effective-day term before approving (C91)
            if ((entity.startswith("term:") and a in SEED_TERM_ATTRS)
                    or (entity.startswith("edge:") and a in ("from", "kind", "to", "rule"))):
                continue
            day = vf or FIRST_DAY
            t = _term(conn, a, on=day)
            if t is None or not t["meaning"] or not t["type"]:
                raise Refusal(["%s.%s cannot be approved on %s: attribute '%s' has no complete dictionary entry"
                               " (meaning and type) in force on %s (C3)" % (entity, a, at[:10], a, day)])
            if t["approval"] != "approved":
                raise Refusal(["%s.%s cannot be approved on %s: attribute '%s' is only %s in the dictionary on %s (C3)"
                               % (entity, a, at[:10], a, t["approval"], day)])
            if t["type"] not in TYPES:
                raise Refusal(["%s.%s cannot be approved on %s: attribute '%s' declares an unsupported type '%s'"
                               % (entity, a, at[:10], a, t["type"])])
            if value is not None and value.strip() != "" and not _type_ok(t["type"], value):
                raise Refusal(["%s.%s (%r) cannot be approved on %s: '%s' is not a valid %s for '%s' on %s"
                               % (entity, a, value, at[:10], value, t["type"], a, day)])
            if (value is None or value.strip() == "") and not t["blank_meaning"]:
                raise Refusal(["%s.%s cannot be approved on %s: blank with no declared meaning for '%s' on %s"
                               % (entity, a, at[:10], a, day)])
            if value is not None and t["type"] == "code" and t["allowed"]:
                if value not in [x.strip() for x in t["allowed"].split("|")]:
                    raise Refusal(["%s.%s (%r) cannot be approved on %s: '%s' is outside the declared domain of '%s' on %s"
                                   % (entity, a, value, at[:10], value, a, day)])
            problem = _span_problem(conn, a, value, vf, _vt)
            if problem:
                raise Refusal([problem])
        named = ", ".join("%s=%r (#%d)" % (a, v, i) for (i, a, v, *_r) in rows)
        decide(conn, decision_id, entity + ("." + attr if attr else ""), "approve", "approved by %s: %s" % (decided_by, named),
               decided_by, at, "approve")
        for (sid, a, value, source, origin, vf, vt, _l) in rows:
            cur = conn.execute("INSERT INTO store (entity, attr, value, source, origin, approval, approved_by, valid_from, valid_to,"
                               " learned_at, came_from, admitted_in) VALUES (?,?,?,?,?,?,?,?,?,?,?,?)",
                               (entity, a, value, source, origin, "approved", decision_id, vf, vt, at, decision_id, decision_id))
            conn.execute("UPDATE store SET superseded_at=?, superseded_by=? WHERE stmt_id=?", (at, cur.lastrowid, sid))
            batch = conn.execute("SELECT admitted_in FROM store WHERE stmt_id=?", (sid,)).fetchone()[0]
            piece = _piece_of(conn, sid, batch) is not None
            if piece:
                _outcome(conn, decision_id, "approval (trims #%d, part 1)" % sid, entity, a,
                         "trimmed", cur.lastrowid, value, source, origin)
            else:   # a cut boundary does not restate the whole same-start value
                # the approved value this proposal waited beside is replaced now, by decision (see _write)
                conn.execute("UPDATE store SET superseded_at=?, superseded_by=? WHERE entity=? AND attr=? AND approval='approved'"
                             " AND superseded_at IS NULL AND IFNULL(valid_from,'')=IFNULL(?,'') AND stmt_id<>?"
                             " AND NOT " + IS_PIECE.replace("current.", "store."), (at, cur.lastrowid, entity, a, vf, cur.lastrowid))
            _trim_overlaps(conn, cur.lastrowid, entity, a, value, None, vf, vt, at, decision_id, "approval", piece=piece)   # a person's call
        if entity.startswith("term:"):
            problem = _check_dictionary(conn, entity[5:])
            if problem:
                raise Refusal([problem])
        conn.execute("RELEASE approval")
    except Exception:
        conn.execute("ROLLBACK TO approval")
        conn.execute("RELEASE approval")
        raise


def _unreviewed(rows, reviewed):
    """What is proposed now but wasn't reviewed. reviewed is either statement IDs (an exact set: any row added, swapped
    or gone since is named), or a dict naming every proposed attribute: {attr: (value, valid_from, valid_to)}, or
    {attr: value} for a proposal with no period. A dict names one row per attribute, so it is refused when an attribute
    has several proposals, and a reviewed attribute with nothing proposed is named too (cross-family review and
    re-review of v0.3.8: a dict bound the words only, and a missing attribute read as the word 'nothing')."""
    if not isinstance(reviewed, dict):
        want, have = set(reviewed), {r[0] for r in rows}
        return ["statement #%d (%s=%r)" % (r[0], r[1], r[2]) for r in rows if r[0] not in want] + \
               ["statement #%d is no longer proposed" % i for i in sorted(want - have)]
    per_attr = {}
    for r in rows:
        per_attr.setdefault(r[1], []).append(r)
    out = ["%s was reviewed, but nothing is proposed for it now" % a for a in sorted(set(reviewed) - set(per_attr))]
    for a, rs in sorted(per_attr.items()):
        if len(rs) > 1:
            out.append("%s has %d proposals; review them by statement IDs" % (a, len(rs)))
            continue
        (_i, _a, v, _s, _o, vf, vt, _l) = rs[0]
        if a not in reviewed:
            out.append("%s=%r wasn't reviewed" % (a, v))
            continue
        want = reviewed[a]
        want = tuple(want) if isinstance(want, (tuple, list)) else (want, None, None)   # one value: no period
        if len(want) != 3:
            out.append("%s: reviewed %r isn't a value or (value, valid_from, valid_to)" % (a, reviewed[a]))
            continue
        if want != (v, vf, vt):
            out.append("%s=%r from %s to %s (reviewed %r from %s to %s)" % (a, v, vf, vt, want[0], want[1], want[2]))
    return out


def reject(conn, entity, decided_by, decision_id, at, attr=None):
    """Reject proposed rows (all of an entity's, or one attribute's) as ONE atomic unit, under one write lock: record
    the decision, then archive each proposed row with a rejected copy bound to that decision. A rejected copy is
    history, never current: whatever stood before the proposal (an approved value, or nothing) stands again. The
    SCHEMA always allowed 'rejected'; this is the step that writes it (blind review run 2, finding 2)."""
    with _writer(conn):
        q = "SELECT stmt_id, attr, value, source, origin, valid_from, valid_to FROM current WHERE entity=? AND approval='proposed'"
        args = (entity,) if not attr else (entity, attr)
        if attr:
            q += " AND attr=?"
        conn.execute("SAVEPOINT rejection")
        try:
            rows = conn.execute(q, args).fetchall()
            if not rows:
                raise Refusal(["nothing proposed for %s%s" % (entity, "." + attr if attr else "")])
            if conn.execute("SELECT 1 FROM decisions WHERE decision_id=?", (decision_id,)).fetchone():
                raise Refusal(["decision %s already exists" % decision_id])
            problem = _time_problem(conn, at)   # rejection writes stored rows: the stricter rule, before its decision
            if problem:
                raise Refusal([problem])
            decide(conn, decision_id, entity + ("." + attr if attr else ""), "reject", "rejected by %s" % decided_by,
                   decided_by, at, "reject")
            for (sid, a, value, source, origin, vf, vt) in rows:
                cur = conn.execute("INSERT INTO store (entity, attr, value, source, origin, approval, approved_by, valid_from,"
                                   " valid_to, learned_at, superseded_at, came_from, admitted_in)"
                                   " VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?)",
                                   (entity, a, value, source, origin, "rejected", decision_id, vf, vt, at, at, decision_id,
                                    decision_id))
                conn.execute("UPDATE store SET superseded_at=?, superseded_by=? WHERE stmt_id=?", (at, cur.lastrowid, sid))
            conn.execute("RELEASE rejection")
        except Exception:
            conn.execute("ROLLBACK TO rejection")
            conn.execute("RELEASE rejection")
            raise


def _decision_scope(subject):
    """Which holds a decision may release, read from its subject: 'term:<attr>' (holds on that attribute) or
    'holds:<id>,<id>' (those holds). Any other subject names no hold scope."""
    if subject.startswith("term:") and len(subject) > 5:
        return ("attr", subject[5:])
    if subject.startswith("holds:"):
        ids = [s.strip() for s in subject[6:].split(",")]
        if ids and all(i.isascii() and i.isdigit() and len(i) <= 19 for i in ids):
            return ("holds", {int(i) for i in ids})
    return None


def _in_scope(scope, hold_id, attr, entity):
    if scope[0] == "attr" and entity.startswith("term:") and attr in SEED_TERM_ATTRS:
        return False
    if scope[0] == "attr" and entity.startswith("edge:") and attr in ("from", "kind", "to", "rule"):
        return False
    return attr == scope[1] if scope[0] == "attr" else hold_id in scope[1]


def retry_holds(conn, new_batch_id, learned_at, decision_id, policy=None, codes=("HOLD-UNKNOWN-CODE", "HOLD-BLANK")):
    """Retry the holds a decision covers, staging and admitting them under one write lock (see _retry_holds)."""
    with _writer(conn):
        return _retry_holds(conn, new_batch_id, learned_at, decision_id, policy, codes)


def _retry_holds(conn, new_batch_id, learned_at, decision_id, policy=None, codes=("HOLD-UNKNOWN-CODE", "HOLD-BLANK")):
    """After a recorded decision (for example, a code added to a domain through the gate), re-stage the open holds
    that decision covers and admit them as a new batch, with their ORIGINAL source, origin and valid interval.

    The decision is bound to its holds: its subject must name a scope ('term:<attr>' or 'holds:<id>,...', see
    _decision_scope), and only open holds of the given codes, inside that scope, held no later than the decision, are
    retried. A decision that covers none is refused. A hold is released only if THAT hold's retried row was admitted
    (or corroborated an admission in the same retry); a row held again carries its hold forward (carried_to points at
    the new, open hold); a row stored unchanged keeps its hold open. Releases and carries run inside the admission
    unit, before its commit receipt, so a failure there refuses the whole retry and its receipt says so. The kernel
    checks the decision's scope and time, not whether its reasoning justifies the release: that is the gate's job, and
    a released row has passed it. Conflicts (HOLD-CONFLICT) need a decision about which source wins, not a retry."""
    dec = conn.execute("SELECT subject, decided_at, effect, choice, seen_hold FROM decisions WHERE decision_id=?",
                       (decision_id,)).fetchone()
    if not dec:
        raise Refusal(["decision %s is not recorded; record it before retrying holds" % decision_id])
    if not DECISION_EFFECTS.get(dec[2]):   # the kernel reads the effect, never the free-text choice (cold read, break 3)
        raise Refusal(["decision %s (choice %r) has effect %s; only a decision recorded with an effect that releases holds"
                       " (%s) can retry them" % (decision_id, dec[3], dec[2] or "none",
                                                 "/".join(e for e, r in DECISION_EFFECTS.items() if r))])
    if not isinstance(learned_at, str):
        raise Refusal([_time_problem(conn, learned_at)])
    if learned_at < dec[1]:
        raise Refusal(["retry at %s is earlier than decision %s (decided %s); a release cannot precede its decision"
                       % (learned_at, decision_id, dec[1])])
    problem = _time_problem(conn, learned_at)
    if problem:
        raise Refusal([problem])   # before staging anything
    if getattr(conn, "approval", "origin") == "person" and policy and policy["auto_approve"]:
        raise Refusal(["this store approves by a person only (approval='person'); policy %r would approve rows by"
                       " the origin their caller declares" % policy["name"]])   # before staging anything (C91)
    if conn.execute("SELECT 1 FROM intake WHERE batch_id=? UNION SELECT 1 FROM admitted_batches WHERE batch_id=?"
                    " UNION SELECT 1 FROM decisions WHERE decision_id=?", (new_batch_id,) * 3).fetchone():   # hostile hunt GEMINI-HH-05: staging into a used batch
        raise Refusal(["batch %s is already used; a retry needs a new batch ID" % new_batch_id])   # broke its replay
    scope = _decision_scope(dec[0])
    if scope is None:
        raise Refusal(["decision %s has subject %r, which names no hold scope ('term:<attr>' or 'holds:<id>,...')"
                       % (decision_id, dec[0])])
    marks = ",".join("?" * len(codes))
    held = conn.execute("SELECT hold_id, source_row, entity, attr, value, source, origin, valid_from, valid_to, held_at,"
                        " IFNULL(after_stmt, (SELECT IFNULL(MAX(s.stmt_id), 0) FROM store s WHERE s.learned_at <= holds.held_at)),"
                        " IFNULL(origin_batch, batch_id), IFNULL(origin_hold, hold_id), code FROM holds WHERE released_by IS NULL AND carried_to IS NULL AND held_at <= ? AND hold_id <= ? AND code IN (%s)"
                        % marks, (dec[1], dec[4] if dec[4] is not None else 2 ** 62) + tuple(codes)).fetchall()
    eligible = [h for h in held if _in_scope(scope, h[0], h[3], h[2])]
    if not eligible:
        raise Refusal(["decision %s (%s) covers no open holds of %s held by %s" % (decision_id, dec[0], "/".join(codes), dec[1])])
    # Every hold is retried; none picks a winner. Holds first made in one batch share a sequence (so rows that
    # disagreed there still disagree); later batches come later. A hold carried forward keeps its first batch, first
    # hold and watermark, so order survives carries and retries split across decisions (cross-family review and
    # re-review of v0.3.8). One side of a conflict can't be retried alone: that would settle it without a decision.
    ids = {h[0] for h in eligible}
    for h in eligible:
        if h[13] == "HOLD-CONFLICT":
            others = [o for (o, vf, vt) in conn.execute(
                "SELECT hold_id, valid_from, valid_to FROM holds WHERE released_by IS NULL AND carried_to IS NULL"
                " AND code='HOLD-CONFLICT' AND IFNULL(origin_batch, batch_id)=? AND entity=? AND attr=?", (h[11], h[2], h[3]))
                if o not in ids and (vf or "") <= (h[8] or "9999-12-31") and (h[7] or "") <= (vt or "9999-12-31")]
            if others:
                raise Refusal(["hold %d disagreed with hold(s) %s when first held; retry them together, or record which"
                               " source wins" % (h[0], ", ".join(map(str, others)))])
    order = {}
    for h in sorted(eligible, key=lambda h: h[12]):
        order.setdefault(h[11], len(order) + 1)
    retry_of = {"retry-of-hold-%d" % h[0]: (order[h[11]], (h[10] + 0.5, h[12])) for h in eligible}
    _stage_all(conn, new_batch_id, [{"source_row": "retry-of-hold-%d" % h[0], "entity": h[2], "attr": h[3], "value": h[4],
                                "source": h[5], "origin": h[6], "valid_from": h[7], "valid_to": h[8]} for h in eligible])
    counts = {"released": 0, "carried": 0, "overtaken": 0}

    def finalize(c):
        for h in eligible:
            out = c.execute("SELECT outcome, ref FROM outcomes WHERE batch_id=? AND source_row=? AND entity=? AND attr=?",
                            (new_batch_id, "retry-of-hold-%d" % h[0], h[2], h[3])).fetchone()
            if out and out[0] in ("admitted", "corroborated", "overtaken", "unchanged"):   # unchanged: already stored
                c.execute("UPDATE holds SET released_by=?, released_at=? WHERE hold_id=?", (decision_id, learned_at, h[0]))
                counts["released"] += 1
                counts["overtaken"] += out[0] == "overtaken"
            elif out and out[0] == "held":   # carried forward, keeping the time of the word it holds
                c.execute("UPDATE holds SET carried_to=? WHERE hold_id=?", (out[1], h[0]))
                c.execute("UPDATE holds SET after_stmt=?, origin_batch=?, origin_hold=? WHERE hold_id=?",
                          (h[10], h[11], h[12], out[1]))
                counts["carried"] += 1
        return "%d released by %s (%d into history behind a newer word), %d carried forward" % (
            counts["released"], decision_id, counts["overtaken"], counts["carried"])

    try:
        result = admit(conn, new_batch_id, learned_at, policy, finalize=finalize, retry_of=retry_of)
    except BaseException:
        # This batch was empty under the same writer lock. Preserve admission's refusal receipt.
        conn.execute("DELETE FROM intake WHERE batch_id=?", (new_batch_id,))
        raise
    result["released"] = counts["released"]
    result["overtaken"] = counts["overtaken"]
    return result


def _read_time(conn, recorded_at):
    """A recorded time to read at, in the store's own shape. Times compare as text, so a seconds time read against a
    minutes store (or the other way) must be brought to the store's shape first: 00:00:30Z on a minutes store reads
    as 00:00Z, the minute it falls in (hostile hunt GEMINI-HH-04: it used to read as before 00:00Z and found nothing).
    A time that isn't a real UTC time is refused rather than read as text."""
    if not isinstance(recorded_at, str) or not TIME_RE.fullmatch(recorded_at) or not _real_time(recorded_at):
        raise Refusal(["recorded time %r isn't a real UTC time of the form YYYY-MM-DDTHH:MMZ (or with seconds)"
                       % (recorded_at,)])
    latest = _latest_time(conn)
    if latest and len(latest) != len(recorded_at):
        return recorded_at[:16] + "Z" if len(latest) == 17 else recorded_at[:16] + ":00Z"
    return recorded_at


def believed(conn, recorded_at, valid_on=None, require_approved=False):
    """Two clocks: rows the store believed at recorded time `recorded_at` (learned by then, not yet superseded by
    then), optionally restricted to facts valid on date `valid_on` (rows without an interval count as always valid).
    Intervals are closed calendar spans, valid_from <= D <= valid_to, as everywhere else (see _empty_span).
    require_approved: the approved view at that time, as values() gives it now: a proposal waiting beside an approved
    value is left out, and a proposal with no approved value beside it refuses (hostile hunt GEMINI-HH-01)."""
    if conn.in_transaction:   # the caller's transaction is already one snapshot
        return _believed(conn, recorded_at, valid_on, require_approved)
    conn.execute("BEGIN")   # rows and finality from one snapshot: another process can't land between them (cross-family
    try:                    # review of v0.3.7: two reads of T both said final with different answers)
        return _believed(conn, recorded_at, valid_on, require_approved)
    finally:
        conn.execute("COMMIT")


def _believed(conn, recorded_at, valid_on, require_approved):
    recorded_at = _read_time(conn, recorded_at)
    if valid_on is not None and not _type_ok("date", valid_on):
        raise Refusal(["valid date %r isn't a calendar date (YYYY-MM-DD)" % (valid_on,)])
    q = ("SELECT entity, attr, value, approval, origin, valid_from, valid_to, learned_at FROM store WHERE learned_at <= ?"
         " AND (superseded_at IS NULL OR superseded_at > ?)")
    args = [recorded_at, recorded_at]
    if valid_on:
        q += " AND (valid_from IS NULL OR valid_from <= ?) AND (valid_to IS NULL OR valid_to >= ?)"
        args += [valid_on, valid_on]
    rows = conn.execute(q + " ORDER BY entity, attr, valid_from, stmt_id", args).fetchall()
    if require_approved:
        rows = _approved_only(rows, lambda r: (r[0], r[1], r[5]), lambda r: r[3], " (as of %s)" % recorded_at,
                              span=None if valid_on else (lambda r: (r[5], r[6])))
    out = Belief(rows)
    latest = conn.execute(LATEST_STORE_TIME_SQL).fetchone()[0]
    out.final = latest is not None and latest > recorded_at   # see Belief
    return out


def as_of(conn, recorded_at):
    """A recorded-time view only (what we knew at `recorded_at`, across all valid times). See believed()."""
    rows = believed(conn, recorded_at)
    out = Belief(r[:5] + (r[7],) for r in rows)
    out.final = rows.final
    return out


def values(conn, require_approved=False):
    """The values view. A spin-off that needs approved values refuses proposed ones (habit 11)."""
    rows = conn.execute("SELECT entity, attr, value, approval, origin, valid_from, valid_to FROM current"
                        " WHERE NOT entity GLOB 'term:*' AND NOT entity GLOB 'edge:*'"
                        " ORDER BY entity, attr, valid_from, stmt_id").fetchall()
    if require_approved:   # the same rule as believed(require_approved=True) (cold read 2026-12-25, break 6)
        rows = _approved_only(rows, lambda r: (r[0], r[1], r[5]), lambda r: r[3], "", span=lambda r: (r[5], r[6]))
    return [r[:5] for r in rows]


def _approved_only(rows, key, approval, when, span=None):
    """The one approved-view rule, for values() and believed() alike. Per key (entity, attribute, valid_from: the key
    a proposal waits beside, see _write), an approved row is read and a proposal beside it is left out; a proposal with
    nothing approved beside it, for any period (including days past an approved row's valid_to, C91), refuses the read,
    because the view would otherwise drop a pending fact without a word. Dictionary and link rows (term:*, edge:*) are
    left out of the refusal: the gate reads them."""
    have = {key(r) for r in rows if approval(r) == "approved"}
    spans = {}
    if span is not None:
        for r in rows:
            if approval(r) == "approved":
                spans.setdefault(key(r), []).append(span(r))

    def uncovered(r):
        if key(r) not in have:
            return True
        if span is None:
            return False
        rem = [span(r)]
        for s in spans.get(key(r), ()):
            rem = _minus(rem, s)
        return bool(rem)

    pending = [r for r in rows if approval(r) != "approved" and uncovered(r) and not r[0].startswith(("term:", "edge:"))]
    if pending:
        raise Refusal(["%s.%s is %s%s, and this view needs approved values" % (r[0], r[1], approval(r), when)
                       for r in pending])
    return [r for r in rows if approval(r) == "approved"]


def why(conn, entity):
    """Every link into or out of an entity, with the rule that made it and its approval."""
    return conn.execute("SELECT edge, from_entity, kind, to_entity, rule, approval, origin FROM relationships"
                        " WHERE from_entity = ? OR to_entity = ? ORDER BY edge", (entity, entity)).fetchall()


def receipts(conn, run_id, attempt=None):
    """Receipt steps for a run: the latest attempt by default."""
    if attempt is None:
        attempt = conn.execute("SELECT MAX(attempt) FROM receipts WHERE run_id=?", (run_id,)).fetchone()[0]
    return conn.execute("SELECT step, name, check_name, result, detail FROM receipts WHERE run_id=? AND attempt=? ORDER BY step",
                        (run_id, attempt)).fetchall()


def wiki_pages(conn):
    """A generated spin-off: one Markdown page per dictionary term, plus an index, never hand-written. Proposed terms
    carry a visible badge; each page lists the links that touch it. An invented-data demonstration: it does no
    audience filtering (the proposed local.wiki module must filter before building any page)."""
    pages = {}
    edges = conn.execute("SELECT from_entity, kind, to_entity, rule, approval FROM relationships").fetchall()
    for t in conn.execute("SELECT attr, meaning, type, unit, allowed, blank_meaning, owner, grain, period_anchor, approval"
                          " FROM dictionary ORDER BY attr").fetchall():
        attr, meaning, typ, unit, allowed, blank, owner, grain, anchor, approval = t
        badge = "" if approval == "approved" else " **[%s]**" % approval
        lines = ["# %s%s" % (attr, badge), "", meaning or "_no meaning recorded_", "", "| Property | Value |", "|---|---|"]
        for k, v in (("type", typ), ("unit", unit), ("allowed values", allowed), ("blank means", blank),
                     ("owner", owner), ("grain", grain), ("period anchor", anchor)):
            if v:
                lines.append("| %s | %s |" % (k, v))
        links = [e for e in edges if e[0] == "term:" + attr or e[2] == "term:" + attr]
        if links:
            lines += ["", "## What links here", ""]
            for f, k, to, rule, appr in links:
                lines.append("- %s **%s** %s (rule: %s; %s)" % (f, k, to, rule, appr))
        pages["%s.md" % attr] = "\n".join(lines) + "\n"
    pages["index.md"] = "\n".join(["# Dictionary", ""] + ["- [%s](%s)" % (p[:-3], p) for p in sorted(pages)]) + "\n"
    return pages
