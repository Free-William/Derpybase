# SPDX-License-Identifier: Apache-2.0
# DERPYbase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
"""derpybase_mini v0.2: a small reference kernel for the DERPYbase pattern.

What it is: a readable, dependency-free illustration of the core rules (spec section 2), small enough to read in
one sitting. It is NOT the flagship test's build. It has no ETL view chain, no BI emitters, no access control or
audience filtering, and no performance work. Status: owner-run in the team's sandbox; v0.1 was source-reviewed by
Codex (commons 890) and v0.2 answers that review; independent execution is pending.

What it implements (spec references in brackets), and the limits of each claim:
  C1  One door: values reach the store only through admit(); approvals go through approve(), which records a
      decision first. Both run as one atomic unit each.
  C3  The dictionary is the gate: a value enters only if its attribute has an approved term with a meaning and a
      supported type. The dictionary is itself data ('term:<attr>' rows) admitted through the same gate.
  C5  Relationships are things: a link is an 'edge:' entity with from, kind, to and rule rows; why() lists them.
  C6  Replace and archive: a new value, or the same value with a changed interval or provenance, supersedes the
      current row, which is kept. A second source agreeing within the same unit is recorded as corroboration.
  C7  All or nothing: one admit() call is one admission unit (a SQLite savepoint). A refusal rolls back every
      write of that unit (store rows, dictionary rows, holds, outcomes, the batch marker); its receipt survives.
  C8  One meaning per key: a different meaning under an existing key is refused; a new key is accepted.
  Origin and approval on every row; approved_by names the policy or decision. The DEFAULT policy approves
      observed and supplied rows and leaves inferred rows proposed; a named policy may differ, and says so.
  Holds: undecidable values are held with a named code and their full evidence (source, origin, interval).
      retry_holds() releases a hold only when a recorded decision exists AND that hold's own retried row was
      admitted, atomically with the retry.
  Clocks: recorded time (learned_at) and valid time (valid_from/valid_to). believed() answers "what did we know
      at recorded time T about valid date D?".
  Receipts: every admission attempt (including refusals and empty batches) writes numbered steps; attempts are
      kept separately, never overwritten.
  Spin-off: wiki_pages() renders the dictionary and relationships as Markdown (an invented-data demonstration;
      it does no audience filtering).
"""
import hashlib
import json
import sqlite3

ORIGINS = ("observed", "inferred", "inherited", "supplied", "origin not recorded")
TYPES = ("text", "integer", "decimal", "date", "code")
SEED_TERM_ATTRS = ("meaning", "type", "unit", "allowed", "blank_meaning", "owner", "grain", "period_anchor")
SEED_HASH = hashlib.sha256(json.dumps(SEED_TERM_ATTRS).encode()).hexdigest()
DEFAULT_POLICY = {"name": "default-casual-v1", "auto_approve": ("observed", "supplied")}

SCHEMA = """
CREATE TABLE intake (row_id INTEGER PRIMARY KEY, batch_id TEXT NOT NULL, source_row TEXT NOT NULL,
  entity TEXT NOT NULL, attr TEXT NOT NULL, value TEXT, source TEXT NOT NULL, origin TEXT NOT NULL,
  valid_from TEXT, valid_to TEXT, UNIQUE (batch_id, source_row, entity, attr));
CREATE TABLE store (stmt_id INTEGER PRIMARY KEY, entity TEXT NOT NULL, attr TEXT NOT NULL, value TEXT,
  source TEXT NOT NULL,
  origin TEXT NOT NULL CHECK (origin IN ('observed','inferred','inherited','supplied','origin not recorded')),
  approval TEXT NOT NULL CHECK (approval IN ('proposed','approved','rejected')), approved_by TEXT,
  valid_from TEXT, valid_to TEXT, learned_at TEXT NOT NULL, superseded_at TEXT, superseded_by INTEGER,
  came_from TEXT NOT NULL);
CREATE TABLE holds (hold_id INTEGER PRIMARY KEY, batch_id TEXT NOT NULL, source_row TEXT NOT NULL, entity TEXT,
  attr TEXT, value TEXT, source TEXT, origin TEXT, valid_from TEXT, valid_to TEXT, code TEXT NOT NULL,
  reason TEXT NOT NULL, held_at TEXT NOT NULL, released_by TEXT, released_at TEXT, carried_to INTEGER);
CREATE TABLE outcomes (batch_id TEXT NOT NULL, source_row TEXT NOT NULL, entity TEXT NOT NULL, attr TEXT NOT NULL,
  outcome TEXT NOT NULL, ref INTEGER, PRIMARY KEY (batch_id, source_row, entity, attr));
CREATE TABLE decisions (decision_id TEXT PRIMARY KEY, subject TEXT NOT NULL, choice TEXT NOT NULL,
  reason TEXT NOT NULL, decided_by TEXT NOT NULL, decided_at TEXT NOT NULL);
CREATE TABLE receipts (run_id TEXT NOT NULL, attempt INTEGER NOT NULL, step INTEGER NOT NULL, name TEXT NOT NULL,
  read TEXT, wrote TEXT, check_name TEXT, result TEXT NOT NULL, detail TEXT, PRIMARY KEY (run_id, attempt, step));
CREATE TABLE admitted_batches (batch_id TEXT PRIMARY KEY, run_id TEXT NOT NULL, learned_at TEXT NOT NULL,
  input_hash TEXT NOT NULL, policy TEXT NOT NULL);
CREATE VIEW current AS SELECT * FROM store WHERE superseded_at IS NULL;
CREATE VIEW dictionary AS
  SELECT substr(entity, 6) AS attr,
    MAX(CASE WHEN attr='meaning' THEN value END) AS meaning,
    MAX(CASE WHEN attr='type' THEN value END) AS type,
    MAX(CASE WHEN attr='unit' THEN value END) AS unit,
    MAX(CASE WHEN attr='allowed' THEN value END) AS allowed,
    MAX(CASE WHEN attr='blank_meaning' THEN value END) AS blank_meaning,
    MAX(CASE WHEN attr='owner' THEN value END) AS owner,
    MAX(CASE WHEN attr='grain' THEN value END) AS grain,
    MAX(CASE WHEN attr='period_anchor' THEN value END) AS period_anchor,
    CASE WHEN SUM(approval <> 'approved') = 0 THEN 'approved'
         WHEN SUM(approval = 'rejected') > 0 THEN 'rejected' ELSE 'proposed' END AS approval
  FROM current WHERE entity LIKE 'term:%' GROUP BY entity;
CREATE VIEW relationships AS
  SELECT entity AS edge,
    MAX(CASE WHEN attr='from' THEN value END) AS from_entity,
    MAX(CASE WHEN attr='kind' THEN value END) AS kind,
    MAX(CASE WHEN attr='to' THEN value END) AS to_entity,
    MAX(CASE WHEN attr='rule' THEN value END) AS rule,
    CASE WHEN SUM(approval <> 'approved') = 0 THEN 'approved'
         WHEN SUM(approval = 'rejected') > 0 THEN 'rejected' ELSE 'proposed' END AS approval,
    MAX(origin) AS origin
  FROM current WHERE entity LIKE 'edge:%' GROUP BY entity;
"""


class Refusal(Exception):
    """The whole unit was refused; nothing it would have written remains (C7)."""
    def __init__(self, reasons):
        super().__init__("; ".join(reasons))
        self.reasons = reasons


def connect():
    """A new, empty store in memory."""
    conn = sqlite3.connect(":memory:", isolation_level=None)
    conn.executescript(SCHEMA)
    return conn


def stage(conn, batch_id, rows):
    """Put rows into intake (unvalidated: shape is not trust). Re-staging an identical row is a no-op; staging
    DIFFERENT content under an existing (batch, source_row, entity, attr) key is refused, so a retry can't quietly
    change its input. rows: dicts with source_row, entity, attr, value, source, origin, valid_from, valid_to."""
    for r in rows:
        rec = (batch_id, r["source_row"], r["entity"], r["attr"], r.get("value"), r["source"],
               r.get("origin") or "origin not recorded", r.get("valid_from"), r.get("valid_to"))
        old = conn.execute("SELECT value, source, origin, valid_from, valid_to FROM intake WHERE batch_id=? AND source_row=?"
                           " AND entity=? AND attr=?", rec[:4]).fetchone()
        if old is None:
            conn.execute("INSERT INTO intake (batch_id, source_row, entity, attr, value, source, origin, valid_from, valid_to)"
                         " VALUES (?,?,?,?,?,?,?,?,?)", rec)
        elif tuple(old) != rec[4:]:
            raise Refusal(["%s/%s: different content staged under an existing key; use a new batch" % (batch_id, r["source_row"])])


def _term(conn, attr):
    cur = conn.execute("SELECT * FROM dictionary WHERE attr = ?", (attr,))
    row = cur.fetchone()
    return dict(zip([d[0] for d in cur.description], row)) if row else None


def _type_ok(typ, value):
    if typ not in TYPES:
        return False   # an unsupported type never validates anything
    if typ in ("text", "code"):
        return True
    s = value.strip()
    if typ == "integer":
        return s.lstrip("-").isdigit()
    if typ == "decimal":
        return s.count(".") <= 1 and s.replace(".", "", 1).lstrip("-").isdigit()
    if typ == "date":   # a shape check (YYYY-MM-DD with month 1-12, day 1-31), not a calendar check
        parts = s.split("-")
        return (len(parts) == 3 and len(parts[0]) == 4 and all(p.isdigit() for p in parts)
                and 1 <= int(parts[1]) <= 12 and 1 <= int(parts[2]) <= 31)
    return False


def _receipts(conn, run_id, steps):
    attempt = conn.execute("SELECT IFNULL(MAX(attempt), 0) + 1 FROM receipts WHERE run_id = ?", (run_id,)).fetchone()[0]
    conn.executemany("INSERT INTO receipts VALUES (?,?,?,?,?,?,?,?,?)",
                     [(run_id, attempt, i + 1) + s for i, s in enumerate(steps)])
    return attempt


def _input_hash(rows, policy):
    return hashlib.sha256(json.dumps([list(r[1:]) for r in rows] + [policy["name"], list(policy["auto_approve"])],
                                     default=str).encode()).hexdigest()


def admit(conn, batch_id, learned_at, policy=None, run_id=None):
    """The gate: admit one batch from intake as ONE admission unit (C1, C3, C7).

    Refuses the whole unit (raising Refusal; nothing from the unit remains except its receipt) on: an empty batch,
    an undefined attribute or one whose term is unapproved, lacks a meaning or type, or names an unsupported type;
    a value of the wrong type; a dictionary row outside the seed; a different meaning under an existing key (C8);
    a repeated batch ID whose input or policy differs from the first admission.
    Holds (not refuses) a blank with no declared meaning, a code outside its declared domain, and every row of a key
    on which two sources disagree within the batch. Replaces and archives existing values (C6)."""
    policy = policy or DEFAULT_POLICY
    run_id = run_id or "run:" + batch_id
    rows = conn.execute("SELECT row_id, source_row, entity, attr, value, source, origin, valid_from, valid_to FROM intake"
                        " WHERE batch_id = ? ORDER BY row_id", (batch_id,)).fetchall()
    ihash = _input_hash(rows, policy)
    steps = []

    def step(name, read, wrote, check, result, detail=""):
        steps.append((name, read, wrote, check, result, detail))

    prior = conn.execute("SELECT input_hash FROM admitted_batches WHERE batch_id = ?", (batch_id,)).fetchone()
    if prior:
        same = prior[0] == ihash
        step("check prior admission", "admitted_batches", "", "a retry must match its first input and policy",
             "pass" if same else "fail", "identical retry: nothing to do" if same else "input or policy changed")
        _receipts(conn, run_id, steps)
        if not same:
            raise Refusal(["batch %s was already admitted with different input or policy; use a new batch" % batch_id])
        return {"run_id": run_id, "admitted": 0, "held": 0, "note": "already admitted (identical retry)"}
    step("read intake", "intake[%s]" % batch_id, "", "batch is not empty", "pass" if rows else "fail", "%d rows" % len(rows))
    if not rows:
        _receipts(conn, run_id, steps)
        raise Refusal(["batch %s has no rows" % batch_id])

    conn.execute("SAVEPOINT unit")
    try:
        refusals, admitted, held = [], 0, 0
        term_rows = [r for r in rows if r[2].startswith("term:")]
        data_rows = [r for r in rows if not r[2].startswith("term:")]
        # 1. Dictionary rows first, so data in the same unit can use them (C3 still applies to them).
        for (_rid, srow, ent, attr, value, source, origin, vf, vt) in term_rows:
            if attr not in SEED_TERM_ATTRS:
                refusals.append("%s: '%s' is not a dictionary attribute (seed %s)" % (srow, attr, SEED_HASH[:12]))
                continue
            if attr == "type" and value not in TYPES:
                refusals.append("%s: '%s' is not a supported type %s" % (srow, value, TYPES))
                continue
            if attr == "meaning":
                existing = _term(conn, ent[5:])
                if existing and existing["meaning"] and existing["meaning"] != value:
                    refusals.append("%s: key '%s' already means '%s'; a different meaning needs a different key (C8)"
                                    % (srow, ent[5:], existing["meaning"]))
                    continue
            admitted += _write(conn, batch_id, srow, ent, attr, value, source, origin, policy, vf, vt, learned_at, run_id)
        step("admit dictionary rows", "intake term:*", "store term:*", "seed attributes; supported types; one meaning per key (C8)",
             "fail" if refusals else "pass", "; ".join(refusals))
        # 2. Data rows. Keys on which sources disagree in this batch are held in full: no winner by arrival order.
        by_key = {}
        for r in data_rows:
            by_key.setdefault((r[2], r[3], r[7]), set()).add(r[4])
        conflicted = {k for k, vals in by_key.items() if len(vals) > 1}
        for (_rid, srow, ent, attr, value, source, origin, vf, vt) in data_rows:
            ev = (source, origin, vf, vt)
            if ent.startswith("edge:") and attr in ("from", "kind", "to", "rule"):
                admitted += _write(conn, batch_id, srow, ent, attr, value, source, origin, policy, vf, vt, learned_at, run_id)
                continue
            term = _term(conn, attr)
            if term is None or not term["meaning"] or not term["type"]:
                refusals.append("%s: attribute '%s' has no complete dictionary entry (meaning and type) (C3)" % (srow, attr))
                continue
            if term["approval"] != "approved":
                refusals.append("%s: attribute '%s' is only %s in the dictionary (C3)" % (srow, attr, term["approval"]))
                continue
            if term["type"] not in TYPES:
                refusals.append("%s: attribute '%s' declares an unsupported type '%s'" % (srow, attr, term["type"]))
                continue
            if (ent, attr, vf) in conflicted:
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
            elif not _type_ok(term["type"], value):
                refusals.append("%s: '%s' is not a valid %s for '%s'" % (srow, value, term["type"], attr))
                continue
            if value is not None and term["type"] == "code" and term["allowed"]:
                if value not in [a.strip() for a in term["allowed"].split("|")]:
                    held += _hold(conn, batch_id, srow, ent, attr, value, ev, "HOLD-UNKNOWN-CODE",
                                  "'%s' is outside the declared domain of '%s'" % (value, attr), learned_at)
                    continue
            admitted += _write(conn, batch_id, srow, ent, attr, value, source, origin, policy, vf, vt, learned_at, run_id)
        step("gate data rows", "intake data", "store, holds", "complete approved term; type; domain; conflicts held",
             "fail" if refusals else "pass", "; ".join(refusals))
        if refusals:
            raise Refusal(refusals)
        conn.execute("INSERT INTO admitted_batches VALUES (?,?,?,?,?)", (batch_id, run_id, learned_at, ihash, policy["name"]))
        step("commit admission unit", "", "store", "all or nothing", "pass", "%d admitted, %d held" % (admitted, held))
        _receipts(conn, run_id, steps)   # the success receipt is part of the unit
        conn.execute("RELEASE unit")
    except Exception:
        conn.execute("ROLLBACK TO unit")
        conn.execute("RELEASE unit")
        step("refuse admission unit", "", "", "nothing from the unit remains", "pass", "rolled back")
        _receipts(conn, run_id, steps)   # the refusal receipt survives the rollback
        raise
    return {"run_id": run_id, "admitted": admitted, "held": held}


def _write(conn, batch_id, srow, ent, attr, value, source, origin, policy, vf, vt, learned_at, came_from):
    approved = origin in policy["auto_approve"]
    old = conn.execute("SELECT stmt_id, value, valid_to, source, origin, came_from FROM current WHERE entity=? AND attr=?"
                       " AND IFNULL(valid_from,'')=IFNULL(?,'')", (ent, attr, vf)).fetchone()
    if old and (old[1], old[2], old[3], old[4]) == (value, vt, source, origin):
        conn.execute("INSERT INTO outcomes VALUES (?,?,?,?,?,?)", (batch_id, srow, ent, attr, "unchanged", old[0]))
        return 0   # nothing material changed
    if old and old[5] == came_from and (old[1], old[2]) == (value, vt):
        conn.execute("INSERT INTO outcomes VALUES (?,?,?,?,?,?)", (batch_id, srow, ent, attr, "corroborated", old[0]))
        return 0   # a second source in the same unit agrees: recorded as corroboration, not a new version
    cur = conn.execute("INSERT INTO store (entity, attr, value, source, origin, approval, approved_by, valid_from, valid_to,"
                       " learned_at, came_from) VALUES (?,?,?,?,?,?,?,?,?,?,?)",
                       (ent, attr, value, source, origin, "approved" if approved else "proposed",
                        policy["name"] if approved else None, vf, vt, learned_at, came_from))
    if old:   # C6: replace and archive (a changed value, interval or provenance)
        conn.execute("UPDATE store SET superseded_at=?, superseded_by=? WHERE stmt_id=?", (learned_at, cur.lastrowid, old[0]))
    conn.execute("INSERT INTO outcomes VALUES (?,?,?,?,?,?)", (batch_id, srow, ent, attr, "admitted", cur.lastrowid))
    return 1


def _hold(conn, batch_id, srow, ent, attr, value, ev, code, reason, at):
    source, origin, vf, vt = ev
    cur = conn.execute("INSERT INTO holds (batch_id, source_row, entity, attr, value, source, origin, valid_from, valid_to,"
                       " code, reason, held_at) VALUES (?,?,?,?,?,?,?,?,?,?,?,?)",
                       (batch_id, srow, ent, attr, value, source, origin, vf, vt, code, reason, at))
    conn.execute("INSERT INTO outcomes VALUES (?,?,?,?,?,?)", (batch_id, srow, ent, attr, "held", cur.lastrowid))
    return 1


def decide(conn, decision_id, subject, choice, reason, decided_by, decided_at):
    """Record a decision as a row. Decisions are never edits: what they change goes through the gate or approve()."""
    conn.execute("INSERT INTO decisions VALUES (?,?,?,?,?,?)", (decision_id, subject, choice, reason, decided_by, decided_at))


def approve(conn, entity, decided_by, decision_id, at, attr=None):
    """Approve proposed rows (all of an entity's, or one attribute's) as ONE atomic unit: record the decision, then
    replace each proposed row with an approved copy bound to that decision (C6). Refuses if nothing is proposed or
    the decision ID is already used. The proposed rows stay in history."""
    q = "SELECT stmt_id, attr, value, source, origin, valid_from, valid_to FROM current WHERE entity=? AND approval='proposed'"
    args = (entity,) if not attr else (entity, attr)
    if attr:
        q += " AND attr=?"
    conn.execute("SAVEPOINT approval")
    try:
        rows = conn.execute(q, args).fetchall()
        if not rows:
            raise Refusal(["nothing proposed for %s%s" % (entity, "." + attr if attr else "")])
        if conn.execute("SELECT 1 FROM decisions WHERE decision_id=?", (decision_id,)).fetchone():
            raise Refusal(["decision %s already exists" % decision_id])
        decide(conn, decision_id, entity + ("." + attr if attr else ""), "approve", "approved by %s" % decided_by, decided_by, at)
        for (sid, a, value, source, origin, vf, vt) in rows:
            cur = conn.execute("INSERT INTO store (entity, attr, value, source, origin, approval, approved_by, valid_from, valid_to,"
                               " learned_at, came_from) VALUES (?,?,?,?,?,?,?,?,?,?,?)",
                               (entity, a, value, source, origin, "approved", decision_id, vf, vt, at, decision_id))
            conn.execute("UPDATE store SET superseded_at=?, superseded_by=? WHERE stmt_id=?", (at, cur.lastrowid, sid))
        conn.execute("RELEASE approval")
    except Exception:
        conn.execute("ROLLBACK TO approval")
        conn.execute("RELEASE approval")
        raise


def retry_holds(conn, new_batch_id, learned_at, decision_id, policy=None, codes=("HOLD-UNKNOWN-CODE", "HOLD-BLANK")):
    """After a recorded decision (for example, a code added to a domain through the gate), re-stage unreleased holds
    of the given codes, with their ORIGINAL source, origin and valid interval, and admit them as a new batch. A hold
    is released only if THAT hold's retried row was admitted (or corroborated an admission in the same retry). A row
    held again carries its hold forward (carried_to points at the new hold, which is the open one); a row whose value
    was already stored unchanged keeps its hold open. The retry, releases and carries form one atomic unit; if it is
    refused, its receipt survives. Conflicts (HOLD-CONFLICT) need a decision about which source wins, not a retry."""
    if not conn.execute("SELECT 1 FROM decisions WHERE decision_id=?", (decision_id,)).fetchone():
        raise Refusal(["decision %s is not recorded; record it before retrying holds" % decision_id])
    marks = ",".join("?" * len(codes))
    held = conn.execute("SELECT hold_id, source_row, entity, attr, value, source, origin, valid_from, valid_to FROM holds"
                        " WHERE released_by IS NULL AND carried_to IS NULL AND code IN (%s)" % marks, codes).fetchall()
    run_id = "run:" + new_batch_id
    conn.execute("SAVEPOINT retry")
    try:
        stage(conn, new_batch_id, [{"source_row": "retry-of-hold-%d" % h, "entity": e, "attr": a, "value": v, "source": s,
                                    "origin": o, "valid_from": vf, "valid_to": vt} for (h, sr, e, a, v, s, o, vf, vt) in held])
        result = admit(conn, new_batch_id, learned_at, policy, run_id)
        released = 0
        for (h, sr, e, a, v, s, o, vf, vt) in held:
            out = conn.execute("SELECT outcome, ref FROM outcomes WHERE batch_id=? AND source_row=? AND entity=? AND attr=?",
                               (new_batch_id, "retry-of-hold-%d" % h, e, a)).fetchone()
            if out and out[0] in ("admitted", "corroborated"):
                conn.execute("UPDATE holds SET released_by=?, released_at=? WHERE hold_id=?", (decision_id, learned_at, h))
                released += 1
            elif out and out[0] == "held":
                conn.execute("UPDATE holds SET carried_to=? WHERE hold_id=?", (out[1], h))
        conn.execute("RELEASE retry")
    except Exception:
        kept = conn.execute("SELECT * FROM receipts WHERE run_id=?", (run_id,)).fetchall()
        conn.execute("ROLLBACK TO retry")
        conn.execute("RELEASE retry")
        conn.executemany("INSERT OR IGNORE INTO receipts VALUES (?,?,?,?,?,?,?,?,?)", kept)   # the refusal receipt survives
        raise
    result["released"] = released
    return result


def believed(conn, recorded_at, valid_on=None):
    """Two clocks: rows the store believed at recorded time `recorded_at` (learned by then, not yet superseded by
    then), optionally restricted to facts valid on date `valid_on` (rows without an interval count as always valid)."""
    q = ("SELECT entity, attr, value, approval, origin, valid_from, valid_to, learned_at FROM store WHERE learned_at <= ?"
         " AND (superseded_at IS NULL OR superseded_at > ?)")
    args = [recorded_at, recorded_at]
    if valid_on:
        q += " AND (valid_from IS NULL OR valid_from <= ?) AND (valid_to IS NULL OR valid_to >= ?)"
        args += [valid_on, valid_on]
    return conn.execute(q + " ORDER BY entity, attr, valid_from", args).fetchall()


def as_of(conn, recorded_at):
    """A recorded-time view only (what we knew at `recorded_at`, across all valid times). See believed()."""
    return [r[:5] + (r[7],) for r in believed(conn, recorded_at)]


def values(conn, require_approved=False):
    """The values view. A spin-off that needs approved values refuses proposed ones (habit 11)."""
    rows = conn.execute("SELECT entity, attr, value, approval, origin FROM current WHERE entity NOT LIKE 'term:%'"
                        " AND entity NOT LIKE 'edge:%' ORDER BY entity, attr").fetchall()
    if require_approved:
        pending = [r for r in rows if r[3] != "approved"]
        if pending:
            raise Refusal(["%s.%s is %s, and this spin-off needs approved values" % (r[0], r[1], r[3]) for r in pending])
    return rows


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
