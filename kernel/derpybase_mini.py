# SPDX-License-Identifier: Apache-2.0
# DERPYbase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
"""derpybase_mini: a small reference kernel for the DERPYbase pattern.

What it is: a readable, dependency-free illustration of the core rules (spec section 2), small enough to read in
one sitting. It is NOT the flagship test's build, it has no ETL view chain, no BI emitters, no access control, and
it has not been performance-tested. Status: written by the steward and run in the team's sandbox; review pending.

The rules it implements (spec references in brackets):
  C1  One door: data reaches the store only through admit(), the gate.
  C3  The dictionary is the gate: a value enters only if its attribute is defined and approved. The dictionary is
      itself data: rows about 'term:<attr>' entities, admitted through the same gate.
  C5  Relationships are things: a link is an 'edge:' entity with from, kind, to, rule and approval rows.
  C6  Replace and archive, never fix in place: a new value supersedes the old one, which is kept, with both clocks.
  C7  Fail loudly: a refusal leaves the store untouched (the whole admission unit commits, or nothing does).
  C8  One meaning, one key: a second definition under an existing key with a different meaning is refused.
  Origin and approval on every row (section 2); "origin not recorded" is never invented.
  Holds: an undecidable value is held with a named reason, never guessed (F-F3); held rows stay visible.
  Two clocks: valid time (valid_from/valid_to) and recorded time (learned_at); as_of() answers "what did we know".
  Receipts: every admission writes numbered step receipts (section 8.1).
  Spin-offs are generated (section 5): wiki_pages() renders the dictionary and relationships as Markdown pages.
"""
import hashlib
import json
import sqlite3

ORIGINS = ("observed", "inferred", "inherited", "supplied", "origin not recorded")
APPROVALS = ("proposed", "approved", "rejected")
TYPES = ("text", "integer", "decimal", "date", "code")
# The dictionary's own attributes (the seed). They describe terms and change only with a spec version.
SEED_TERM_ATTRS = ("meaning", "type", "unit", "allowed", "blank_meaning", "owner", "grain", "period_anchor")
SEED_HASH = hashlib.sha256(json.dumps(SEED_TERM_ATTRS).encode()).hexdigest()

SCHEMA = """
CREATE TABLE intake (row_id INTEGER PRIMARY KEY, batch_id TEXT NOT NULL, source_row TEXT NOT NULL,
  entity TEXT NOT NULL, attr TEXT NOT NULL, value TEXT, source TEXT NOT NULL, origin TEXT NOT NULL,
  valid_from TEXT, valid_to TEXT, UNIQUE (batch_id, source_row, entity, attr));
CREATE TABLE store (stmt_id INTEGER PRIMARY KEY, entity TEXT NOT NULL, attr TEXT NOT NULL, value TEXT,
  source TEXT NOT NULL, origin TEXT NOT NULL CHECK (origin IN ('observed','inferred','inherited','supplied','origin not recorded')),
  approval TEXT NOT NULL CHECK (approval IN ('proposed','approved','rejected')),
  valid_from TEXT, valid_to TEXT, learned_at TEXT NOT NULL, superseded_at TEXT, superseded_by INTEGER,
  came_from TEXT NOT NULL);
CREATE TABLE holds (hold_id INTEGER PRIMARY KEY, batch_id TEXT NOT NULL, source_row TEXT NOT NULL, entity TEXT,
  attr TEXT, value TEXT, code TEXT NOT NULL, reason TEXT NOT NULL, held_at TEXT NOT NULL, released_by TEXT);
CREATE TABLE decisions (decision_id TEXT PRIMARY KEY, subject TEXT NOT NULL, choice TEXT NOT NULL,
  reason TEXT NOT NULL, decided_by TEXT NOT NULL, decided_at TEXT NOT NULL);
CREATE TABLE receipts (run_id TEXT NOT NULL, step INTEGER NOT NULL, name TEXT NOT NULL, read TEXT, wrote TEXT,
  check_name TEXT, result TEXT NOT NULL, detail TEXT, PRIMARY KEY (run_id, step));
CREATE TABLE admitted_batches (batch_id TEXT PRIMARY KEY, run_id TEXT NOT NULL, learned_at TEXT NOT NULL);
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
    """The whole admission unit was refused; the store is untouched (C7)."""
    def __init__(self, reasons):
        super().__init__("; ".join(reasons))
        self.reasons = reasons


def connect():
    """A new, empty store in memory."""
    conn = sqlite3.connect(":memory:", isolation_level=None)
    conn.executescript(SCHEMA)
    return conn


def stage(conn, batch_id, rows):
    """Put rows into intake. Intake is unvalidated: shape is not trust. rows: dicts with source_row, entity, attr,
    value, source, origin (default 'origin not recorded'), valid_from, valid_to."""
    for r in rows:
        origin = r.get("origin") or "origin not recorded"
        conn.execute("INSERT OR IGNORE INTO intake (batch_id, source_row, entity, attr, value, source, origin, valid_from, valid_to)"
                     " VALUES (?,?,?,?,?,?,?,?,?)",
                     (batch_id, r["source_row"], r["entity"], r["attr"], r.get("value"), r["source"], origin,
                      r.get("valid_from"), r.get("valid_to")))


def _term(conn, attr):
    row = conn.execute("SELECT * FROM dictionary WHERE attr = ?", (attr,)).fetchone()
    if row is None:
        return None
    cols = [d[0] for d in conn.execute("SELECT * FROM dictionary LIMIT 0").description]
    return dict(zip(cols, row))


def _type_ok(typ, value):
    if typ in ("text", "code"):
        return True
    try:
        if typ == "integer":
            int(value)
        elif typ == "decimal":
            # money and measures as exact decimals; no float parsing tricks
            s = value.strip()
            if s.count(".") > 1 or not s.replace(".", "", 1).lstrip("-").isdigit():
                return False
        elif typ == "date":
            y, m, d = value.split("-")
            if not (len(y) == 4 and 1 <= int(m) <= 12 and 1 <= int(d) <= 31):
                return False
        return True
    except (ValueError, AttributeError):
        return False


def admit(conn, batch_id, learned_at, policy=None, run_id=None):
    """The gate: admit one batch from intake as ONE admission unit (C1, C3, C7).

    Refuses the whole unit (raising Refusal, store untouched) on gate violations: an undefined or unapproved
    attribute, a value of the wrong type, a term definition that would give an existing key a new meaning (C8).
    Holds (not refuses) rows whose value can't be decided: a blank with no declared meaning, a code outside the
    declared domain, two sources disagreeing in this batch. Replaces and archives existing values (C6).
    policy: {'auto_approve': set of origins approved by a named policy}. Inferred values stay 'proposed'."""
    policy = policy or {"name": "casual", "auto_approve": {"observed", "supplied"}}
    run_id = run_id or "run:" + batch_id
    if conn.execute("SELECT 1 FROM admitted_batches WHERE batch_id = ?", (batch_id,)).fetchone():
        return {"run_id": run_id, "admitted": 0, "held": 0, "note": "already admitted (idempotent retry)"}
    rows = conn.execute("SELECT row_id, source_row, entity, attr, value, source, origin, valid_from, valid_to FROM intake"
                        " WHERE batch_id = ? ORDER BY row_id", (batch_id,)).fetchall()
    steps = []

    def step(name, read, wrote, check, result, detail=""):
        steps.append((run_id, len(steps) + 1, name, read, wrote, check, result, detail))

    step("read intake", "intake[%s]" % batch_id, "", "batch is not empty", "pass" if rows else "fail", "%d rows" % len(rows))
    if not rows:
        raise Refusal(["batch %s has no rows" % batch_id])

    conn.execute("SAVEPOINT unit")
    try:
        refusals, admitted, held = [], 0, 0
        # 1. Dictionary changes first: rows about term: entities are admitted before the data that depends on them.
        term_rows = [r for r in rows if r[2].startswith("term:")]
        data_rows = [r for r in rows if not r[2].startswith("term:")]
        for (_rid, srow, ent, attr, value, source, origin, vf, vt) in term_rows:
            if attr not in SEED_TERM_ATTRS:
                refusals.append("%s: '%s' is not a dictionary attribute (seed %s)" % (srow, attr, SEED_HASH[:12]))
                continue
            if attr == "meaning":
                existing = _term(conn, ent[5:])
                if existing and existing["meaning"] and existing["meaning"] != value:
                    refusals.append("%s: key '%s' already means '%s'; a different meaning needs a different key (C8)"
                                    % (srow, ent[5:], existing["meaning"]))
                    continue
            admitted += _write(conn, ent, attr, value, source, origin, policy, vf, vt, learned_at, run_id)
        step("admit dictionary rows", "intake term:*", "store term:*", "seed attributes only; one meaning per key (C8)",
             "fail" if refusals else "pass", "; ".join(refusals))
        # 2. Data rows through the gate. First find keys where two sources disagree in this batch: all such rows
        #    are held (HOLD-CONFLICT); neither value is chosen by arrival order.
        by_key = {}
        for r in data_rows:
            by_key.setdefault((r[2], r[3], r[7]), set()).add(r[4])
        conflicted = {k for k, vals in by_key.items() if len(vals) > 1}
        for (_rid, srow, ent, attr, value, source, origin, vf, vt) in data_rows:
            if ent.startswith("edge:") and attr in ("from", "kind", "to", "rule"):
                admitted += _write(conn, ent, attr, value, source, origin, policy, vf, vt, learned_at, run_id)
                continue
            term = _term(conn, attr)
            if term is None or term["meaning"] is None:
                refusals.append("%s: attribute '%s' is not defined in the dictionary (C3)" % (srow, attr))
                continue
            if term["approval"] != "approved":
                refusals.append("%s: attribute '%s' is only %s in the dictionary (C3)" % (srow, attr, term["approval"]))
                continue
            if value is None or value.strip() == "":
                if term["blank_meaning"]:
                    value = None   # a declared blank: admitted, its meaning lives in the dictionary
                else:
                    held += _hold(conn, batch_id, srow, ent, attr, value, "HOLD-BLANK",
                                  "blank with no declared meaning for '%s'" % attr, learned_at)
                    continue
            elif not _type_ok(term["type"], value):
                refusals.append("%s: '%s' is not a valid %s for '%s'" % (srow, value, term["type"], attr))
                continue
            if value is not None and term["type"] == "code" and term["allowed"]:
                if value not in [a.strip() for a in term["allowed"].split("|")]:
                    held += _hold(conn, batch_id, srow, ent, attr, value, "HOLD-UNKNOWN-CODE",
                                  "'%s' is outside the declared domain of '%s'" % (value, attr), learned_at)
                    continue
            if (ent, attr, vf) in conflicted:
                held += _hold(conn, batch_id, srow, ent, attr, value, "HOLD-CONFLICT",
                              "sources disagree in one batch about %s.%s; this one (%s) says %r" % (ent, attr, source, value), learned_at)
                continue
            admitted += _write(conn, ent, attr, value, source, origin, policy, vf, vt, learned_at, run_id)
        step("gate data rows", "intake data", "store, holds", "attribute defined and approved; type; domain",
             "fail" if refusals else "pass", "; ".join(refusals))
        if refusals:
            raise Refusal(refusals)
        conn.execute("INSERT INTO admitted_batches VALUES (?,?,?)", (batch_id, run_id, learned_at))
        step("commit admission unit", "", "store", "all or nothing", "pass", "%d admitted, %d held" % (admitted, held))
        conn.execute("RELEASE unit")
    except Exception:
        conn.execute("ROLLBACK TO unit")
        conn.execute("RELEASE unit")
        step("refuse admission unit", "", "", "store untouched", "pass", "rolled back")
        conn.executemany("INSERT OR REPLACE INTO receipts VALUES (?,?,?,?,?,?,?,?)", steps)
        raise
    conn.executemany("INSERT OR REPLACE INTO receipts VALUES (?,?,?,?,?,?,?,?)", steps)
    return {"run_id": run_id, "admitted": admitted, "held": held}


def _write(conn, ent, attr, value, source, origin, policy, vf, vt, learned_at, came_from):
    approval = "approved" if origin in policy["auto_approve"] else "proposed"
    old = conn.execute("SELECT stmt_id, value FROM current WHERE entity=? AND attr=? AND IFNULL(valid_from,'')=IFNULL(?,'')",
                       (ent, attr, vf)).fetchone()
    if old and old[1] == value:
        return 0   # unchanged: nothing to replace
    cur = conn.execute("INSERT INTO store (entity, attr, value, source, origin, approval, valid_from, valid_to, learned_at, came_from)"
                       " VALUES (?,?,?,?,?,?,?,?,?,?)",
                       (ent, attr, value, source, origin, approval, vf, vt, learned_at, came_from))
    if old:   # C6: replace and archive; the old row stays, marked with when it was superseded and by what
        conn.execute("UPDATE store SET superseded_at=?, superseded_by=? WHERE stmt_id=?", (learned_at, cur.lastrowid, old[0]))
    return 1


def _hold(conn, batch_id, srow, ent, attr, value, code, reason, at):
    conn.execute("INSERT INTO holds (batch_id, source_row, entity, attr, value, code, reason, held_at) VALUES (?,?,?,?,?,?,?,?)",
                 (batch_id, srow, ent, attr, value, code, reason, at))
    return 1


def decide(conn, decision_id, subject, choice, reason, decided_by, decided_at):
    """Record a decision as a row. Decisions are never edits: what they change goes back through the gate."""
    conn.execute("INSERT INTO decisions VALUES (?,?,?,?,?,?)", (decision_id, subject, choice, reason, decided_by, decided_at))


def approve(conn, entity, decided_by, decision_id, at, attr=None):
    """Approve proposed values (all of an entity's rows, or one attribute) by recording a decision and replacing
    each row with an approved copy (C6). The proposed rows stay in history."""
    q = "SELECT stmt_id, attr, value, source, origin, valid_from, valid_to FROM current WHERE entity=? AND approval='proposed'"
    args = (entity,)
    if attr:
        q += " AND attr=?"
        args = (entity, attr)
    rows = conn.execute(q, args).fetchall()
    if not rows:
        raise KeyError("nothing proposed for %s%s" % (entity, "." + attr if attr else ""))
    decide(conn, decision_id, entity + ("." + attr if attr else ""), "approve", "approved by %s" % decided_by, decided_by, at)
    for (sid, a, value, source, origin, vf, vt) in rows:
        cur = conn.execute("INSERT INTO store (entity, attr, value, source, origin, approval, valid_from, valid_to, learned_at, came_from)"
                           " VALUES (?,?,?,?,?,?,?,?,?,?)", (entity, a, value, source, origin, "approved", vf, vt, at, decision_id))
        conn.execute("UPDATE store SET superseded_at=?, superseded_by=? WHERE stmt_id=?", (at, cur.lastrowid, sid))


def retry_holds(conn, new_batch_id, learned_at, decision_id, policy=None, codes=("HOLD-UNKNOWN-CODE", "HOLD-BLANK")):
    """After a decision (for example, a code added to a domain through the gate), re-stage the unreleased held rows
    with the given hold codes as a new batch and admit them. Holds whose values now reach the store are marked
    released by that decision; rows that still can't be decided are held again under the new batch. The original
    held rows are never deleted. Conflicts (HOLD-CONFLICT) need a decision about which source wins, not a retry."""
    marks = ",".join("?" * len(codes))
    held = conn.execute("SELECT hold_id, source_row, entity, attr, value FROM holds WHERE released_by IS NULL AND code IN (%s)" % marks,
                        codes).fetchall()
    stage(conn, new_batch_id, [{"source_row": "%s(retry of hold %d)" % (s, h), "entity": e, "attr": a, "value": v,
                                "source": "hold %d" % h, "origin": "supplied"} for (h, s, e, a, v) in held])
    result = admit(conn, new_batch_id, learned_at, policy)
    for (h, s, e, a, v) in held:
        if conn.execute("SELECT 1 FROM current WHERE entity=? AND attr=? AND IFNULL(value,'')=IFNULL(?,'')", (e, a, v)).fetchone():
            conn.execute("UPDATE holds SET released_by=? WHERE hold_id=?", (decision_id, h))
    return result


def as_of(conn, at):
    """What the store believed at recorded time `at`: rows learned by then and not yet superseded by then."""
    return conn.execute("SELECT entity, attr, value, approval, origin, learned_at FROM store WHERE learned_at <= ?"
                        " AND (superseded_at IS NULL OR superseded_at > ?) ORDER BY entity, attr", (at, at)).fetchall()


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
    """Every link into or out of an entity, with the rule that made it and its approval: 'why is this here?'"""
    return conn.execute("SELECT edge, from_entity, kind, to_entity, rule, approval, origin FROM relationships"
                        " WHERE from_entity = ? OR to_entity = ? ORDER BY edge", (entity, entity)).fetchall()


def receipts(conn, run_id):
    return conn.execute("SELECT step, name, check_name, result, detail FROM receipts WHERE run_id=? ORDER BY step", (run_id,)).fetchall()


def wiki_pages(conn):
    """A generated spin-off: one Markdown page per dictionary term and per relationship kind, never hand-written.
    Proposed entries carry a visible badge; each page lists what links to it."""
    pages = {}
    edges = conn.execute("SELECT from_entity, kind, to_entity, rule, approval FROM relationships").fetchall()
    for t in conn.execute("SELECT attr, meaning, type, unit, allowed, blank_meaning, owner, grain, period_anchor, approval"
                          " FROM dictionary ORDER BY attr").fetchall():
        attr, meaning, typ, unit, allowed, blank, owner, grain, anchor, approval = t
        badge = "" if approval == "approved" else " **[%s]**" % approval
        lines = ["# %s%s" % (attr, badge), "", meaning or "_no meaning recorded_", "",
                 "| Property | Value |", "|---|---|"]
        for k, v in (("type", typ), ("unit", unit), ("allowed values", allowed), ("blank means", blank),
                     ("owner", owner), ("grain", grain), ("period anchor", anchor)):
            if v:
                lines.append("| %s | %s |" % (k, v))
        links = [e for e in edges if e[0] == "term:" + attr or e[2] == "term:" + attr]
        if links:
            lines += ["", "## What links here", ""]
            for f, k, to, rule, appr in links:
                lines.append("- %s **%s** %s (rule: %s; %s)" % (f[5:] if f.startswith("term:") else f, k,
                                                                 to[5:] if to.startswith("term:") else to, rule, appr))
        pages["%s.md" % attr] = "\n".join(lines) + "\n"
    index = ["# Dictionary", ""] + ["- [%s](%s)" % (p[:-3], p) for p in sorted(pages)]
    pages["index.md"] = "\n".join(index) + "\n"
    return pages
