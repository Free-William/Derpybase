# SPDX-License-Identifier: Apache-2.0
# DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
"""semantic_layer v0.2 (DRAFT): a minimal output-side semantic layer on the reference kernel.

Design: docs/12-the-semantic-layer.md. Status: proposed; written and run by the steward only; not reviewed.

What it is: the smallest working version of the "second middle" on the output side.
  * The semantic model is ordinary store rows, admitted through the kernel's gate: `field:` entities carry
    local.sem.* rows (role, label, aggregation, additivity, sensitivity, ...); `note:` entities carry per-field and
    per-dimension-value context (how to use, caveats, what breaks, demos); `dimval:` entities describe code values;
    `folder:` entities give nested display paths; pairings (use_with, needs, avoid_with) and joins are `edge:` rows.
    Core meaning (meaning, type, unit, grain, period_anchor, owner) stays on the core `term:` rows (C8).
  * Surfaces: the same facts in every physical shape, all generated from the one tall store (polyglot, section 20 of
    the design): tall copies per entity kind, a transposed wide view, a materialised wide table, a star, a snowflake,
    one big table, a member-month time series, rollups (no cubes), and for key sets and drill-down a graph of keys, an
    inverted index and claim documents; plus intake for exploration only. Each has a coverage contract stored as rows
    on a `surface:` entity and serves only after a witness against S0 passes for its build.
  * stitch(): a ratio of measures on different kinds (PMPM), each part on its own surface, joined on conformed or
    role-played dimensions.
  * plan(): the output gate. Joints Q1-Q9 (resolve, admit, bind time, path, pairings, filter, choose surface,
    compile and run, receipt). Meaning, holds and audience are settled before a surface is chosen, so the planner can
    change HOW a question is answered, never WHAT the answer is. Every plan writes a kernel receipt.
  * compile_formula(): a tiny typed-operator vocabulary with grain, unit and additivity checks.
  * propose() / accept_proposal(): edits from an interface come home as proposed rows on `proposal:` entities; the
    approved value stays current until a decision accepts the change.

Limits (stated, not hidden): one fact kind per aggregate (ratios stitch two); joins are many-to-one or one-to-one
chains, and a second route is refused; operator filters on S0; generated tables are rebuilt whole, for one audience;
no small-count suppression; integrity level 'exact' only; SQLite only.
"""
import hashlib
import itertools
import uuid
from copy import deepcopy
import json
import re
import calendar
import contextlib
import csv
import datetime
import functools
import inspect
import threading
from pathlib import Path

from decimal import Decimal, ROUND_HALF_EVEN, localcontext

import derpybase_mini as k

_SCOPE_HOOK = None   # audience_scope.install() sets it: the read boundary on the connection (prototype)
_OUTPUT = threading.local()   # the output pass's call depth, and its memo while it runs (NB63 round 7)
_GATES = threading.local()   # the gate calls in progress on this thread (NB63 round 14)


def _gate_cycle(fn):
    """The one cycle guard of the audience gates (NB63 round 14, Antigravity R13-B1). The gates call one another through
    what the store says (a flag's keys, an edge's endpoints, a note's or proposal's subject, a mart's scope), so the store
    can make them call themselves: a flag holding itself, or a mart scoped on a flag that holds the mart. Round 13 carried
    a `seen` tuple through _listable, _entity_readable and _gate_reading, and not through _flag_readable, which recursed
    without end. Every gate that can call another carries this guard instead (t92_nb63r14_b1 reads the call graph): a gate
    asked again, with the same arguments, inside its own reading is a cycle, and closed (False)."""
    @functools.wraps(fn)
    def run(conn, *args, **kwargs):
        on = getattr(_GATES, "on", None)
        if on is None:
            on = _GATES.on = set()
        key = (fn.__name__, id(conn), repr(args), repr(sorted(kwargs.items())), _widened_on())
        if key in on:
            return False
        on.add(key)
        try:
            return fn(conn, *args, **kwargs)
        finally:
            on.discard(key)
    return run


def _widened_on():
    """Is a pending row's gate being read (PR136-AG-03, _widened)?"""
    return bool(getattr(_GATES, "widen", False))


@contextlib.contextmanager
def _widened():
    """The pending gate's reading of everything it reaches (PR136-AG-03, Antigravity). A pending row is shown only where
    the entity could be after any batch, so every gate it reaches reads every value each gate attribute ever held, pending
    ones included (_gate_readings widen="*", _flag_readable widen, pending fields in _attr_sensitivity), not only the
    entity's own: a batch restricting field:paid showed pending rows of a note, value page, mart, flag and proposal about
    the field, and of edges whose join key or term or flag endpoint it gates, each read through the field's approved
    gate. The output memo (kind and surface readings) is set aside while it runs: it holds approved readings."""
    was, memo = _widened_on(), getattr(_OUTPUT, "memo", None)
    _GATES.widen, _OUTPUT.memo = True, None
    try:
        yield
    finally:
        _GATES.widen, _OUTPUT.memo = was, memo


P = "local.sem."
SEM_TERMS = {
    # attr: (meaning, type, allowed)
    "role": ("semantic role of a field", "code", "dimension|attribute|measure|filter"),
    "label": ("label shown to people for a field, folder or value", "text", None),
    "entity_kind": ("entity kind (key prefix) whose rows a field reads", "name", None),
    "source_attr": ("store attribute a field reads", "name", None),
    "transform": ("typed transform applied to source_attr for a dimension: a calendar level (day, week starting Monday, month,"
                  " quarter, year), the first three characters, or parent (the value's parent code, read from dimval: rows)",
                  "code", "none|day|week|month|quarter|year|left3|parent"),
    "group_of": ("for a transform=parent field: the field whose dimension values name this field's value in their parent_value"
                 " row (code -> subgroup -> group chains one group_of per level)", "name", None),
    "parent_value": ("on a dimval: row, the parent field's value this code rolls up to (one parent per code)", "text", None),
    "aggregation": ("how a measure aggregates source_attr; ratio stitches two measures on their shared dimensions; min, max and avg"
                    " run over recorded facts at fact grain (avg with a locality row runs over distinct locality rows);"
                    " percentile computes a continuous rank at fact grain", "code",
                    "sum|count_distinct|ratio|min|max|avg|percentile"),
    "percentile_of": ("for a percentile measure: rank strictly between 0 and 100 (e.g. 50 for median, 90 for p90)", "decimal", None),
    "locality": ("on a measure row: entity kind whose distinct rows this measure aggregates over (aggregate locality across joins)", "name", None),
    "ratio_of": ("for a ratio measure: numerator field|denominator field, each answered on its own surface, then stitched", "text", None),
    "series_on": ("on a kind: row, the attribute whose validity span makes an entity count in a calendar month", "name", None),
    "series_window": ("on a kind: row, the calendar window of its time series, YYYY-MM|YYYY-MM", "name", None),
    "additivity": ("how a measure adds up across dimensions", "code", "additive|semi_additive|non_additive"),
    "period_rule": ("for a semi_additive measure: how values combine across time within each group (last, first, avg)", "code", "last|first|avg"),
    "hierarchy_parent": ("field this field rolls up to when shown as a tree (each child value has one parent value); pipe-separated"
                         " when it rolls up more than one way (a day rolls up to its week and to its month)", "text", None),
    "role_play": ("role-playing group: fields that play one role (e.g. month) from different dates", "text", None),
    "sensitivity": ("audience level needed to read a field", "code", "public|internal|restricted"),
    "source_family": ("which source system a field's values come from", "text", None),
    "subject": ("entity a note or proposal is about", "text", None),
    "note_kind": ("kind of context note", "code", "how_to_use|caveat|breaks|demo|template|example"),
    "note_text": ("text of a context note", "text", None),
    "note_link": ("link from a context note to a demo, template or source", "text", None),
    "dim_field": ("field a dimension value belongs to", "text", None),
    "dim_value": ("the code value itself", "text", None),
    "value_meaning": ("what a dimension value means", "text", None),
    "join_from": ("attribute on the from-kind holding the key of the to-kind", "name", None),
    "cardinality": ("cardinality of a join edge, from side to to side", "code", "many_to_one|one_to_one|one_to_many|many_to_many"),
    "tier": ("surface tier (A: auxiliary, serves key sets and drill rather than aggregates)", "code", "S0|S1|S2|S3|S4|X|A"),
    "form": ("physical form of a surface", "code", "tall|tall_partitioned|wide_view|materialized|star|snowflake|obt|timeseries|rollup|graph|document|inverted_index|type3|intake"),
    "sql_object": ("SQLite table or view behind a surface", "name", None),
    "covers": ("pipe-separated attributes (or fields, for a rollup) a surface can answer", "text", None),
    "covers_kinds": ("pipe-separated entity kinds a surface holds", "text", None),
    "built_at": ("data revision a surface was built from, or 'live'", "text", None),
    "clocks": ("which clocks a surface can answer", "code", "both|current"),
    "approval_filter": ("which rows a surface holds", "code", "approved|approved_and_proposed|unvalidated"),
    "keeps_holds": ("whether held facts stay visible in a surface", "code", "yes|no"),
    "audience": ("widest audience a surface was built for", "code", "public|internal|restricted"),
    "assumes": ("pipe-separated shape tokens a surface baked in: kind.* (one value per entity and attribute), kind.~spans (shared validity spans), kind.~once (one value per entity and attribute on any day), kind.undated (no validity spans)", "text", None),
    "witness": ("last equivalence witness against S0", "code", "proposed|passed|failed"),
    "witness_of": ("the build a witness verdict belongs to: built_at|distinct answered request count[|grain-v1 for verified rollups]", "text", None),
    "comparison_days": ("prior and current type 3 calendar days separated by a pipe", "text", None),
    "star_anchor": ("the fact attribute whose date chose each fact row's dimension row when a star or one big table was built", "name", None),
    "mart_subject": ("on a mart: row, the subject area a data mart serves, in words", "text", None),
    "mart_fields": ("on a mart: row, pipe-separated fields the mart publishes; a question outside them is refused, never widened", "text", None),
    "mart_surfaces": ("on a mart: row, pipe-separated surfaces the mart may answer from (list surface:tall to allow the tall store)", "text", None),
    "mart_scope_kind": ("on a mart: row, the entity kind its scope key set filters", "name", None),
    "mart_scope": ("on a mart: row, a key set (the mart's saved key flag) applied to every question asked in the mart", "text", None),
    "flag_label": ("on a flag: row, human-readable label for a governed key-list flag", "text", None),
    "flag_kind": ("on a flag: row, the entity kind whose keys a governed key-list flag filters", "name", None),
    "flag_sensitivity": ("on a flag: row, audience level needed to read or evaluate a governed key-list flag (deny by default)", "code", "public|internal|restricted"),
    "flag_keys": ("on a flag: row, governed list of fully-qualified entity keys (pipe-separated or JSON array) for a marks-only key flag", "text", None),
    "flag_revision": ("on a flag: row, store data revision a marks snapshot was bound at; when set, a changed revision refuses until refreshed", "integer", None),
    "flag_fields": ("on a flag: row, optional pipe-separated fields or source attributes read when narrowing the flag (checked by audience and mart Q1c)", "text", None),
    "flag_from_view": ("on a flag: row, view or surface a narrowing key flag came from", "text", None),
    "flag_made_by": ("on a flag: row, who saved a narrowing key flag", "text", None),
    "status": ("build status of a field", "code", "built|not_built|exploration|deprecated"),
    "formula": ("a field's formula as shown to people, in the typed-operator vocabulary or the interface's notation", "text", None),
    "deprecated_by": ("field that replaces a retired field", "text", None),
    "came_from": ("document, rule or decision a semantic row was drafted from", "text", None),
    "additivity_note": ("how a measure adds up, in words, beside the additivity code", "text", None),
    "display_type": ("datatype as shown to people (money, ratio, month...), beside the core type", "text", None),
    "review": ("a reviewer's rejection of a drafted row, kept beside it (the kernel has no reject step)", "code", "rejected"),
    "layer": ("layer of an entity kind: source, intake, store, derived or reference", "text", None),
    "entity_grain": ("grain of an entity kind, in words", "text", None),
    "entity_form": ("physical form an entity kind is served in", "text", None),
    "rel_keys": ("pipe-separated keys a relationship joins on", "text", None),
    "rel_cardinality": ("cardinality or kind of flow of a relationship, as drawn (1:N, copies, derives...)", "text", None),
    "rel_role": ("role a role-playing relationship plays (service month, paid month...)", "text", None),
    "rel_inactive": ("whether a role-playing relationship is inactive by default", "code", "yes|no"),
    "proposed_attr": ("attribute a proposal would change", "text", None),
    "proposed_value": ("value a proposal would set", "text", None),
    "proposed_by": ("who proposed a change", "text", None),
}
AUDIENCE = {"public": 0, "internal": 1, "restricted": 2}
COST = {"rollup": 1, "timeseries": 2, "obt": 3, "star": 4, "snowflake": 5, "materialized": 6, "wide_view": 7, "tall_partitioned": 8,
        "tall": 9, "intake": 20, "graph": 50, "document": 50, "inverted_index": 50, "type3": 50}   # NB63 round 9: a type3 surface is weighed like the other aux forms (plan raised KeyError after a type 3 build)
AUX_FORMS = ("graph", "document", "inverted_index", "type3")   # generated for key sets and drill, never for an aggregate
NON_DATA = ("surface", "note", "folder", "dimval", "proposal", "mart", "flag")   # bookkeeping kinds
_seq = {"n": 0}


def kind_glob(kind):
    """The one rule for "entities of this kind": `entity GLOB kind_glob(kind)`, an exact, case-sensitive key prefix.
    Never a like pattern on '<kind>:' (NB64, C97-01): it folds case and reads '_' as a wildcard, so kind hw_x read hwax:
    and HW_X: rows. The public name of _kind_glob below, for the modules that read the store (ossie_bridge)."""
    return _kind_glob(kind)


def _next(prefix, conn=None):
    """The next ID for prefix. Blind review BUG-01: the counter is per process, so with a connection the number also
    passes every one the store already used for this prefix (a batch, a decision or a proposal entity), and a new
    process on a saved store never reuses surfaces-0001 or proposal:p-0001."""
    n = _seq["n"] + 1
    if conn is not None:
        lo, hi = prefix + "-", prefix + "."   # '.' sorts right after '-': an index range, never a pattern
        used = [r[0] for r in conn.execute(
            "SELECT DISTINCT batch_id FROM intake WHERE batch_id >= ? AND batch_id < ? UNION "
            "SELECT decision_id FROM decisions WHERE decision_id >= ? AND decision_id < ? UNION "
            "SELECT DISTINCT substr(entity, 10) FROM store WHERE entity >= ? AND entity < ?",
            (lo, hi, lo, hi, "proposal:" + lo, "proposal:" + hi))]
        n = max([n] + [int(u[len(lo):]) + 1 for u in used if u[len(lo):].isdigit()])
    _seq["n"] = n
    return "%s-%04d" % (prefix, n)


# ---------------------------------------------------------------- writing rows through the gate

def admit_rows(conn, batch, rows, learned_at, origin="supplied", source="semantic-model", policy=None, finalize=None):
    """Stage and admit (entity, attr, value[, valid_from, valid_to]) tuples as one admission unit. local.sem.* keys
    may be given without the prefix. `finalize(conn)` runs inside the unit (see k.admit)."""
    staged = []
    for i, r in enumerate(rows):
        ent, attr, value = r[0], r[1], r[2]
        if attr in SEM_TERMS:
            attr = P + attr
        staged.append({"source_row": "%s-%d" % (batch, i), "entity": ent, "attr": attr, "value": value,
                       "source": source, "origin": origin, "valid_from": r[3] if len(r) > 3 else None,
                       "valid_to": r[4] if len(r) > 4 else None})
    k.stage(conn, batch, staged)
    return k.admit(conn, batch, learned_at, policy=policy, finalize=finalize)


def install(conn, learned_at):
    """Admit the dictionary entries for the local.sem.* meta-keys, then create the sem_* views."""
    rows = []
    for attr, (meaning, typ, allowed) in SEM_TERMS.items():
        rows += [("term:" + P + attr, "meaning", meaning), ("term:" + P + attr, "type", typ),
                 ("term:" + P + attr, "owner", "semantic layer (local.sem)")]
        if allowed:
            rows.append(("term:" + P + attr, "allowed", allowed))
        if attr in ("note_link", "transform", "assumes", "covers"):
            rows.append(("term:" + P + attr, "blank_meaning", "none"))
    admit_rows(conn, "sem-install", rows, learned_at)
    conn.executescript(VIEWS)
    # S0 is the reference, not a speed tier; still, (entity, attr) and (attr, entity) indexes keep it usable.
    conn.execute("CREATE INDEX IF NOT EXISTS sem_store_ea ON store (entity, attr)")
    conn.execute("CREATE INDEX IF NOT EXISTS sem_store_ae ON store (attr, entity)")
    conn.execute("CREATE INDEX IF NOT EXISTS sem_intake_ea ON intake (entity, attr)")
    conn.execute("CREATE TABLE IF NOT EXISTS sem_usage (run_id TEXT NOT NULL, field TEXT NOT NULL)")
    conn.execute(USAGE_INDEX)


# sem_fields counts each field's uses per row it reads; without this every plan scanned the whole history (NB70)
USAGE_INDEX = "CREATE INDEX IF NOT EXISTS sem_usage_field ON sem_usage (field)"


def _pivot(prefix, attrs, extra=""):
    cols = ",\n    ".join("MAX(CASE WHEN attr='%s%s' THEN value END) AS %s" % (P, a, a) for a in attrs)
    return ("SELECT entity,\n    %s,\n    CASE WHEN SUM(approval <> 'approved') = 0 THEN 'approved' ELSE 'proposed' END AS approval%s\n"
            "  FROM authoritative a WHERE entity GLOB '%s*' AND (approval = 'approved' OR NOT EXISTS ("
            "SELECT 1 FROM current c WHERE c.entity = a.entity AND c.approval = 'approved')) GROUP BY entity" % (cols, extra, prefix))


def hold_closed_at(h="h"):
    """SQL: when hold `h` (a row of the kernel's holds table) closed: its release, or, when retry_holds carried it
    forward, the moment its successor opened (NB67). The one rule for open holds: sem_holds is built from it, and it
    reads only the kernel's holds table, so a store without the semantic layer uses it too (hold_open)."""
    return "COALESCE(%s.released_at, (SELECT n.held_at FROM holds n WHERE n.hold_id = %s.carried_to))" % (h, h)


def hold_open(h="h", known_at=None):
    """SQL: hold `h` is open now or, given `known_at` (SQL: a placeholder or a quoted time; it appears twice), as known
    then. A carried hold is one hold, not two, and a released one is not open (NB67)."""
    closed = hold_closed_at(h)
    if known_at is None:
        return "%s IS NULL" % closed
    return "(%s.held_at <= %s AND (%s IS NULL OR %s > %s))" % (h, known_at, closed, closed, known_at)


VIEWS = """
CREATE VIEW sem_field_rows AS %s;
CREATE VIEW sem_notes AS %s;
CREATE VIEW sem_dimvals AS %s;
CREATE VIEW sem_surfaces AS %s;
CREATE VIEW sem_proposals AS %s;
CREATE VIEW sem_edges AS
  SELECT r.edge, r.from_entity, r.kind, r.to_entity, r.rule,
    CASE WHEN r.approval = 'approved' AND IFNULL(e.approval, 'approved') = 'approved' THEN 'approved'
         WHEN r.approval = 'rejected' THEN 'rejected' ELSE 'proposed' END AS approval,
    e.join_from, e.cardinality
  FROM relationships r LEFT JOIN (%s) e ON e.entity = r.edge;
CREATE VIEW sem_holds AS
  SELECT h.*, %s AS closed_at
  FROM holds h;
CREATE VIEW sem_fields AS
  SELECT substr(f.entity, 7) AS field, f.entity AS field_entity, f.label, f.role, f.entity_kind, f.source_attr, f.transform, f.aggregation,
    f.percentile_of, f.locality, f.additivity, f.period_rule, f.role_play, f.sensitivity, f.source_family, f.hierarchy_parent,
    f.group_of,
    CASE WHEN f.hierarchy_parent IS NOT NULL OR EXISTS (SELECT 1 FROM current c WHERE c.entity GLOB 'field:*'
      AND c.attr = '%shierarchy_parent' AND instr('|' || c.value || '|', '|' || substr(f.entity, 7) || '|') > 0)
      THEN 1 ELSE 0 END AS hierarchy_capable,
    d.meaning, d.type AS datatype, d.unit, d.grain, d.period_anchor, d.owner,
    (SELECT origin FROM current WHERE entity = 'term:' || substr(f.entity, 7) AND attr = 'meaning') AS origin,
    CASE WHEN f.approval = 'approved' AND d.approval = 'approved' THEN 'approved' ELSE 'proposed' END AS approval,
    (SELECT COUNT(*) FROM sem_usage u WHERE u.field = substr(f.entity, 7)) AS usage_count,
    (SELECT COUNT(*) FROM sem_notes n WHERE n.subject = f.entity AND n.note_kind IN ('caveat','breaks')) AS caveat_count,
    (SELECT COUNT(*) FROM sem_holds h WHERE h.attr = f.source_attr AND h.closed_at IS NULL
      AND substr(h.entity, 1, instr(h.entity, ':') - 1) = f.entity_kind) AS hold_count
  FROM sem_field_rows f LEFT JOIN dictionary d ON d.attr = substr(f.entity, 7);
CREATE VIEW sem_display_paths AS
  SELECT edge, substr(from_entity, 7) AS field, substr(to_entity, 8) AS path, approval FROM relationships
  WHERE kind = '%sin_folder';
CREATE VIEW sem_context AS
  SELECT entity AS note, subject, note_kind AS kind, note_text AS text, note_link AS link,
    (SELECT valid_from FROM current c WHERE c.entity = n.entity AND c.attr = '%snote_text') AS valid_from,
    (SELECT valid_to FROM current c WHERE c.entity = n.entity AND c.attr = '%snote_text') AS valid_to, approval
  FROM sem_notes n;
CREATE VIEW sem_pairings AS
  SELECT edge, substr(from_entity, 7) AS from_field, substr(kind, %d) AS kind, substr(to_entity, 7) AS to_field,
    rule AS reason, approval FROM relationships WHERE kind IN ('%suse_with','%sneeds','%savoid_with');
CREATE VIEW sem_relationships AS
  SELECT edge, substr(from_entity, 6) AS from_kind, substr(to_entity, 6) AS to_kind, join_from, 'entity' AS join_to,
    cardinality, NULL AS role, NULL AS lives_in, rule, approval FROM sem_edges WHERE kind = '%sjoins'
  UNION ALL
  SELECT 'roleplay:' || field, entity_kind, 'calendar.' || role_play, source_attr, transform, 'many_to_one',
    field, entity_kind, 'role-playing dimension: ' || field || ' plays ' || role_play, approval
  FROM sem_fields WHERE role_play IS NOT NULL;
""" % (_pivot("field:", ("label", "role", "entity_kind", "source_attr", "transform", "aggregation", "percentile_of", "locality", "additivity", "period_rule",
                         "role_play", "sensitivity", "source_family", "hierarchy_parent", "group_of")),
       _pivot("note:", ("subject", "note_kind", "note_text", "note_link")),
       _pivot("dimval:", ("dim_field", "dim_value", "label", "value_meaning", "parent_value")),
       _pivot("surface:", ("tier", "form", "sql_object", "covers", "covers_kinds", "built_at", "clocks",
                           "approval_filter", "keeps_holds", "audience", "assumes", "witness", "star_anchor", "comparison_days", "witness_of")),
       _pivot("proposal:", ("subject", "proposed_attr", "proposed_value", "proposed_by")),
       # edge attributes the planner reads follow the same rule as every pivot (NB62): an approved row is authoritative and
       # a pending one waits beside it as a proposal; it never steers a join or the fan-out check
       _pivot("edge:", ("join_from", "cardinality")),
       hold_closed_at("h"), P, P, P, P, len(P) + 1, P, P, P, P)


# ---------------------------------------------------------------- reading

def _qi(name):
    """A generated identifier (a table, view or index name built from a kind) as SQL text: always double-quoted, with
    '"' doubled. One rule for every builder and reader, so a kind like 'pay--x' stays one name whatever the 'name'
    type admits (NB61: unquoted, 'DROP TABLE IF EXISTS sx_tall_pay--x' dropped sx_tall_pay and commented out the rest)."""
    return '"' + str(name).replace('"', '""') + '"'


def _qs(text):
    """A value spliced into SQL text as a string literal (a kind inside a GLOB pattern): single-quoted, with "'" doubled."""
    return "'" + str(text).replace("'", "''") + "'"


def _kind_glob(kind):
    """The GLOB pattern for every entity of a kind, and only that kind. Never a like pattern: its '_' matches any one character
    and it ignores case, so kind pay_a read the rows and holds of pay-a, pay1a and PAY_A too (C97-01). GLOB is exact
    and case-sensitive; its own metacharacters in a kind are bracketed."""
    return re.sub(r"([*?\[])", r"[\1]", str(kind)) + ":*"


def _kind_like(kind):
    """_kind_glob as a quoted literal, spliced after GLOB."""
    return _qs(_kind_glob(kind))


def _rows(conn, sql, args=()):
    cur = conn.execute(sql, args)
    names = [d[0] for d in cur.description]
    return [dict(zip(names, r)) for r in cur.fetchall()]


def covers_day(alias, day, day2=None):
    """SQL: the span on `alias` covers calendar day `day`. One interval contract everywhere (spec 18.6, 19.1; Will,
    2026-12-13): valid_from and valid_to are calendar days and both are included, so a span is read against calendar
    rows, never by end arithmetic. Open ends cover every day. A time finer than a day (an anchor like
    2024-03-31T10:00) is read as its calendar day, so it counts on the last valid day too: spans are day-grain.
    `day2` repeats the placeholder for positional '?'."""
    return ("(%svalid_from IS NULL OR %svalid_from <= substr(%s, 1, 10)) AND (%svalid_to IS NULL OR substr(%s, 1, 10)"
            " <= %svalid_to)" % (alias, alias, day, alias, day2 or day, alias))


def month_end(month_start):
    """SQL: the last calendar day of the month starting on `month_start`, included. December ends on the 31st without
    date arithmetic, so 9999-12 ends on 9999-12-31: date('9999-12-01', '+1 month') is NULL in SQLite (NB65)."""
    return ("(CASE WHEN substr(%s, 6, 2) = '12' THEN substr(%s, 1, 4) || '-12-31' ELSE date(%s, '+1 month', '-1 day') END)"
            % (month_start, month_start, month_start))


def _month_end(month):
    """month_end in Python, for a calendar month YYYY-MM: its last day, included (never the next month's first day,
    which for 9999-12 is 10000-01-01 and sorts before 9999 as text: NB65)."""
    import calendar
    y, m = int(month[:4]), int(month[5:7])
    return "%04d-%02d-%02d" % (y, m, calendar.monthrange(y, m)[1])


def covers_month(alias, month_start):
    """SQL: the span on `alias` covers at least one day of the calendar month starting on `month_start` (a month
    dimension row): it starts on or before the month's last day (month_end) and ends on or after its first day."""
    return ("(%svalid_from IS NULL OR %svalid_from <= %s) AND (%svalid_to IS NULL OR"
            " %svalid_to >= %s)" % (alias, alias, month_end(month_start), alias, alias, month_start))


def _cutoff(conn, known_at=None):
    """The one knowledge cutoff every reader compares recorded times with. A given time is read the kernel's way
    (k._read_time): brought to the store's shape, and refused when it isn't a real UTC time. No time means now: the
    end of time in the store's own shape, so nothing recorded, even at 9999-12-31T23:59Z, sorts after it. Times compare
    as text, so a cutoff of the wrong shape leaked a row learned 00:00:30Z into 00:00Z, or lost one (NB66). Idempotent."""
    if known_at is None:   # only None: "" or False is not a time, and is refused below, never read as now
        latest = k._latest_time(conn)
        return "9999-12-31T23:59Z" if latest and len(latest) == 17 else "9999-12-31T23:59:59Z"
    return k._read_time(conn, known_at)


def data_revision(conn, known_at=None):
    """The store revision that answers can depend on: the newest data or definition row learned by known_at, plus the
    number of holds opened and released by then (a held-only batch writes no store row, yet changes how an answer is
    labelled). Monotone in known_at, and it moves on every event. Bookkeeping entities (surfaces, notes, folders, value
    pages, proposals) don't count."""
    k_ = _cutoff(conn, known_at)
    q = "SELECT IFNULL(MAX(stmt_id), 0) FROM store WHERE learned_at <= ? AND " + " AND ".join("entity NOT GLOB '%s'" % _kind_glob(p) for p in NON_DATA)
    rows = conn.execute(q, (k_,)).fetchone()[0]
    held = conn.execute("SELECT (SELECT COUNT(*) FROM holds WHERE held_at <= ?) + (SELECT COUNT(*) FROM holds WHERE released_at <= ?)",
                        (k_, k_)).fetchone()[0]
    return rows + held


def hold_counts(conn, known_at, valid_on=None, kinds=None, by_kind=False):
    """Open holds per attribute as known at `known_at` (and, if given, for facts valid on `valid_on`), limited to the
    entity kinds a question reads when `kinds` is given. by_kind also splits them per entity kind, the grain the audience
    gate reads (an audience-taking caller reads them through _gated(conn, "hold_counts", ...), never directly)."""
    known_at = _cutoff(conn, known_at)
    kind = "substr(entity, 1, instr(entity, ':') - 1)"
    q = ("SELECT %sattr, code, COUNT(*) AS n FROM sem_holds WHERE held_at <= ? AND (closed_at IS NULL OR closed_at > ?)"
         % (kind + " AS kind, " if by_kind else ""))
    args = [known_at, known_at]
    if kinds:
        q += " AND (" + " OR ".join("entity GLOB ?" for _ in kinds) + ")"
        args += [_kind_glob(kk) for kk in sorted(kinds)]
    if valid_on:
        q += " AND " + covers_day("", "?", "?")
        args += [valid_on, valid_on]
    return _rows(conn, q + " GROUP BY %sattr, code ORDER BY attr, code" % ("kind, " if by_kind else ""), args)


def field(conn, name):
    # by field_entity, which the planner can push into the field rows' GROUP BY (a filter on the substr() can't be)
    r = _rows(conn, "SELECT * FROM sem_fields WHERE field_entity = ?", ("field:" + name,))
    if not r:
        return None
    r[0].pop("field_entity", None)
    f = r[0]
    if f["transform"] == "parent":
        # code -> subgroup -> group: walk group_of down to the field that reads the stored code, so the value can be looked
        # up one dimval: level at a time. Anything that doesn't close (no group_of, a loop, a link reading another
        # attribute or kind) is a problem the planner refuses on, never a guess.
        chain, seen, cur = [], {name}, f
        while cur and cur["transform"] == "parent" and not f.get("_chain_problem"):
            nxt = cur["group_of"]
            if not nxt:
                f["_chain_problem"] = "%s is a parent level with no group_of row" % cur["field"]
            elif nxt in seen:
                f["_chain_problem"] = "group_of loops back to %s" % nxt
            else:
                seen.add(nxt)
                chain.append(nxt)
                cur = _rows(conn, "SELECT * FROM sem_fields WHERE field_entity = ?", ("field:" + nxt,))
                cur = cur[0] if cur else None
                if cur is None:
                    f["_chain_problem"] = "group_of names %s, which isn't a field" % nxt
                elif (cur["entity_kind"], cur["source_attr"]) != (f["entity_kind"], f["source_attr"]):
                    f["_chain_problem"] = "%s reads %s:%s, not %s:%s" % (nxt, cur["entity_kind"], cur["source_attr"],
                                                                          f["entity_kind"], f["source_attr"])
                elif cur["approval"] != "approved":
                    f["_chain_problem"] = "%s in the group_of chain is %s" % (nxt, cur["approval"])
        f["_chain"] = chain
        f["_leaf_transform"] = cur["transform"] if cur and not f.get("_chain_problem") else "none"
    return f


# Calendar and code levels. Each is the formula for one level of the date dimension (day, week starting Monday, month,
# quarter, year) or a code level; which fields use which level, and how levels nest, are rows (transform,
# hierarchy_parent, group_of). A week nests in its year-of-Monday, never in a month: a week can straddle two months.
TRANSFORMS = {
    "none": "%s",
    "day": "substr(%s,1,10)",
    "week": "date(substr(%s,1,10),'-6 days','weekday 1')",
    "month": "substr(%s,1,7)",
    "quarter": "(substr(%s,1,4) || '-Q' || ((CAST(substr(%s,6,2) AS INTEGER) + 2) / 3))",
    "year": "substr(%s,1,4)",
    "left3": "substr(%s,1,3)",
}
# (child level, parent level) pairs that really nest on the same date: a hierarchy_parent row claiming another pair
# (week inside month) is refused rather than drawn as a tree whose widths don't add up.
CALENDAR_NESTS = {("day", "week"), ("day", "month"), ("day", "quarter"), ("day", "year"), ("month", "quarter"),
                  ("month", "year"), ("quarter", "year"), ("none", "day"), ("none", "week"), ("none", "month"),
                  ("none", "quarter"), ("none", "year")}


def _guard_state(raw, expr):
    """Leave typed state blobs untouched by any dimension transform."""
    if raw == "?":
        return "(SELECT CASE WHEN typeof(_v) = 'blob' THEN _v ELSE %s END FROM (SELECT ? AS _v))" % expr.replace("?", "_v")
    return "(CASE WHEN typeof(%s) = 'blob' THEN %s ELSE %s END)" % (raw, raw, expr)


def transform_sql(f, raw):
    """SQL for a dimension's value from its raw column: the calendar or code level, or, for a parent level, the chain of
    dimval: lookups (code -> subgroup -> group). State blobs pass through every transform untouched. An unmapped code
    emits state X'04' ('(ungrouped)'), and two distinct approved parents emit state X'05' ('(conflict)')."""
    t = f.get("transform") or "none"
    if t != "parent":
        return raw if t == "none" else _guard_state(raw, TRANSFORMS[t].replace("%s", raw))
    lt = f.get("_leaf_transform") or "none"
    e = raw if lt == "none" else _guard_state(raw, TRANSFORMS[lt].replace("%s", raw))
    for link in reversed(f.get("_chain") or []):
        e = ("(CASE WHEN typeof(%s) IN ('null', 'blob') THEN %s ELSE"
             " (SELECT CASE WHEN COUNT(DISTINCT dv.parent_value) > 1 THEN X'05'"
             " WHEN COUNT(DISTINCT dv.parent_value) = 1 THEN MIN(dv.parent_value)"
             " ELSE X'04' END FROM sem_dimvals dv"
             " WHERE dv.dim_field = %s AND dv.dim_value = %s AND dv.approval = 'approved') END)"
             % (e, e, _qs(link), e))
    return e


# ---------------------------------------------------------------- surfaces

def _kind_attrs(conn, kind):
    return [r[0] for r in conn.execute("SELECT DISTINCT attr FROM current WHERE entity GLOB ? ORDER BY attr", (_kind_glob(kind),))]


def build_surfaces(conn, fact_kind, dim_kind, rollup, learned_at, audience="internal"):
    """Generate the physical surfaces and register their coverage contracts (as proposed: a witness must pass first).
    rollup: (name, measure_field, [dimension fields]). dim_kind may be a list: every kind gets its own tall partition,
    and the first is the one the wide surfaces pivot beside the fact."""
    rev = data_revision(conn)
    all_dims = [dim_kind] if isinstance(dim_kind, str) else list(dim_kind)
    dim_kind = all_dims[0]
    fa, da = _kind_attrs(conn, fact_kind), _kind_attrs(conn, dim_kind)
    other = [a for kk in all_dims[1:] for a in _kind_attrs(conn, kk)]
    for kind in [fact_kind] + all_dims:
        t = "sx_tall_" + kind
        conn.execute("DROP TABLE IF EXISTS " + _qi(t))
        conn.execute("CREATE TABLE %s AS SELECT * FROM store WHERE entity GLOB %s" % (_qi(t), _kind_like(kind)))
        conn.execute("CREATE INDEX %s ON %s (attr, entity)" % (_qi(t + "_ae"), _qi(t)))
        conn.execute("CREATE INDEX %s ON %s (entity, attr)" % (_qi(t + "_ea"), _qi(t)))
    for kind, attrs, dated in ((fact_kind, fa, False), (dim_kind, da, True)):
        # The fact kind pivots to one row per entity; the dimension kind to one row per entity and validity span
        # (a dated, "type 2" shape), which is only right while every attribute of an entity shares its spans.
        cols = ", ".join("MAX(CASE WHEN attr=%s THEN value END) AS %s" % (_qs(a), _qi(a)) for a in attrs)
        span = ", valid_from, valid_to" if dated else ""
        conn.execute("DROP VIEW IF EXISTS " + _qi("sv_wide_" + kind))
        conn.execute("CREATE VIEW %s AS SELECT entity%s, %s FROM current WHERE entity GLOB %s AND approval='approved'"
                     " GROUP BY entity%s" % (_qi("sv_wide_" + kind), span, cols, _kind_like(kind), span))
    for kind in (fact_kind, dim_kind):
        conn.execute("DROP TABLE IF EXISTS " + _qi("sm_wide_" + kind))
        conn.execute("CREATE TABLE %s AS SELECT * FROM %s" % (_qi("sm_wide_" + kind), _qi("sv_wide_" + kind)))
    conn.execute("CREATE INDEX %s ON %s (entity)" % (_qi("sm_wide_%s_e" % dim_kind), _qi("sm_wide_" + dim_kind)))
    # C97R2-02: a wide row picks one value per dimension attribute and span (MAX), so two valid on one day break it
    single = "%s.*|%s.~once|%s.~spans|%s.undated" % (fact_kind, dim_kind, dim_kind, fact_kind)
    both = "%s|%s" % (fact_kind, dim_kind)
    surf = [
        ("surface:tall", "S0", "tall", "store", "*", "*", "live", "both", "approved", "yes", "restricted", "", "passed"),
        ("surface:tall_by_kind", "S1", "tall_partitioned", "|".join("sx_tall_" + kk for kk in [fact_kind] + all_dims),
         "|".join(fa + da + other), "|".join([fact_kind] + all_dims), str(rev), "both", "approved", "yes", audience, "", "proposed"),
        ("surface:wide_view", "S2", "wide_view", "sv_wide_%s|sv_wide_%s" % (fact_kind, dim_kind), "|".join(fa + da), both,
         "live", "current", "approved", "yes", audience, single, "proposed"),
        ("surface:wide_table", "S3", "materialized", "sm_wide_%s|sm_wide_%s" % (fact_kind, dim_kind), "|".join(fa + da), both,
         str(rev), "current", "approved", "yes", audience, single, "proposed"),
        ("surface:intake", "X", "intake", "intake", "*", "*", "live", "current", "unvalidated", "no", "restricted", "", "passed"),
    ]
    name, measure, dims = rollup
    surf.append(("surface:" + name, "S4", "rollup", "sr_" + name, "|".join([measure] + dims), fact_kind, str(rev), "current",
                 "approved", "yes", audience, "%s.*" % fact_kind, "proposed"))
    rows = []
    keys = ("tier", "form", "sql_object", "covers", "covers_kinds", "built_at", "clocks", "approval_filter", "keeps_holds",
            "audience", "assumes", "witness")
    for s in surf:
        rows += [(s[0], kk, v) for kk, v in zip(keys, s[1:])]
    admit_rows(conn, _next("surfaces", conn), rows, learned_at, origin="observed", source="surface-generator")
    # The rollup is built through the planner on S0, so it inherits the same meaning, holds and labels.
    res = plan(conn, {"measures": [measure], "dimensions": dims, "known_at": learned_at, "audience": "restricted",
                      "force_surface": "surface:tall"}, record=False, _unrounded=True)
    if res["status"] != "answered":
        raise k.Refusal(["rollup %s could not be built: %s" % (name, res["status"])])
    conn.execute("DROP TABLE IF EXISTS " + _qi("sr_" + name))
    conn.execute("CREATE TABLE %s (%s, m_decimal TEXT)" % (_qi("sr_" + name), ", ".join('"%s"' % d for d in dims)))
    conn.executemany("INSERT INTO %s VALUES (%s)" % (_qi("sr_" + name), ",".join("?" * (len(dims) + 1))),
                     [tuple(_dimension_key(r[d]) for d in dims) + (str(r[measure]) if r[measure] is not None else None,) for r in res["rows"]])
    _record_build(conn, "surface:wide_table", rev, learned_at, fact_kind)
    _record_build(conn, "surface:" + name, rev, learned_at, fact_kind)
    return rev


MIN_WITNESS = 2   # a surface-wide verdict needs at least this many applicable requests


def set_witness(conn, surface, result, learned_at, built_at=None, applicable=0, grain_checked=False):
    """Record a verdict bound to the build it checked (Codex 928): a rebuilt surface's old verdict no longer counts."""
    rows = [(surface, "witness", result)]
    if built_at is not None:
        rows.append((surface, "witness_of", "%s|%d%s" % (built_at, applicable, "|grain-v1" if grain_checked else "")))
    admit_rows(conn, _next("witness", conn), rows, learned_at, origin="observed", source="witness")


def _witness_note(s):
    """What a surface's witness showed, in words (blind review BUG-07): a pass is a spot check on the requests it
    matched for this build, at least MIN_WITNESS of them, not a proof that the surface equals S0 on every question."""
    if s["form"] in ("tall", "intake"):
        return "the reference (S0), not witnessed" if s["form"] == "tall" else "not witnessed: exploration only"
    of = (s.get("witness_of") or "|0").split("|")
    return "spot-check witness %s: matched S0 on %s requests for build %s (at least %d needed); not a proof of equivalence" % (
        s["witness"], of[1], of[0] or "none", MIN_WITNESS)


def _not_an_output(fn):
    """What `fn` returns goes to the steward who runs it, not to an audience (a witness compares two answers), so it
    has no output pass of its own; the audience functions it calls each return at their own audience (NB63 round 8).
    The gates' readings of kinds are remembered for its length, as for an audience function."""
    @functools.wraps(fn)
    def run(*args, **kwargs):
        depth = getattr(_OUTPUT, "depth", 0)
        _OUTPUT.depth = depth + 1
        if not depth:
            _OUTPUT.memo = {}
        try:
            return fn(*args, **kwargs)
        finally:
            _OUTPUT.depth = depth
            if not depth:
                _OUTPUT.memo = None
    return run


@_not_an_output
def witness(conn, surface, requests, learned_at):
    """Spot-check witness (blind review BUG-07: a sample, not a proof): each request answered on S0 and forced onto
    `surface` must match on rows and holds. Records passed (at least MIN_WITNESS distinct answered requests, all matching),
    proposed (fewer) or failed on the surface's contract, and returns the mismatches."""
    contract = _rows(conn, "SELECT built_at, form, covers, audience FROM sem_surfaces WHERE entity = ?", (surface,))[0]
    bad, seen = [], set()

    def compare(req, grain=False):
        a = plan(conn, dict(req, force_surface="surface:tall"), record=False, _unrounded=grain)
        b = plan(conn, dict(req, force_surface=surface), record=False, _witness=True, _unrounded=grain)
        if not grain and b["status"] == "refused: no eligible surface":
            return False
        answered = b["status"] == "answered" and b["served_by"]["surface"] == surface
        mismatch = (a["status"], a.get("rows"), a.get("holds")) != (b["status"], b.get("rows"), b.get("holds"))
        if grain and (mismatch or not answered):
            # Never return unsampled, unfiltered cells in the diagnostic.
            bad.append({"request": req, "s0": a["status"], "surface": "full-grain comparison failed"})
        elif mismatch:
            bad.append({"request": req, "s0": a.get("rows"), "surface": b.get("rows") or b["status"]})
        if answered and not grain:
            seen.add(b["_witness_question"])
        return answered

    for req in requests:
        compare(req)

    # build_surfaces writes covers as measure|dimension|... . Check every cell before display rounding,
    # independently of the caller's sample. Opposite errors can cancel in every supplied subtotal.
    grain_checked = False
    if contract["form"] == "rollup" and seen:
        measure, *dims = contract["covers"].split("|")
        # The verdict is recorded today, but the physical cells belong to the build's snapshot.
        marker = conn.execute("SELECT built_on FROM sem_builds WHERE entity=? AND revision=?",
                              (surface, contract["built_at"])).fetchone()
        grain_checked = compare({"measures": [measure], "dimensions": dims, "known_at": marker[0] if marker else learned_at,
                                 "audience": contract["audience"]}, grain=True)
    verdict = "failed" if bad else ("passed" if len(seen) >= MIN_WITNESS else "proposed")
    set_witness(conn, surface, verdict, learned_at, built_at=contract["built_at"], applicable=len(seen),
                grain_checked=grain_checked and not bad)
    return bad


# ---------------------------------------------------------------- the output gate

SHAPES = ("*", "undated", "~spans", "~once")


def _shape_tokens(value):
    """The one reader of a surface's assumes (NB63 round 16, Antigravity R15-B4): its '|' parts as written (_ref_parts),
    empty ones left out, each 'pre_summed', (kind, shape) for '<kind>.<shape>' with a shape of SHAPES, or None for a part
    that is neither. _assumption_broken checks the (kind, shape) tokens; the reference gate (refers_to shape) shows a value
    only where every part reads."""
    out = []
    for part in _ref_parts(value):
        if not part:
            continue
        kind, dot, shape = part.partition(".")
        out.append(part if part == "pre_summed" else (kind, shape) if dot and kind and shape in SHAPES else None)
    return out


def _assumption_broken(conn, assumes, audiences=(), keep=None):
    """Check the shape a surface baked in against the store now. 'kind.*': one value per entity and attribute.
    'kind.~spans': every attribute of an entity shares the same validity spans, so a dated wide row is exact.
    'kind.~once': no entity holds two approved values of one attribute valid on a common day (C97R2-02).
    'kind.undated': no row of the kind carries a validity span. Returns the first break as parts, never as text (NB63
    round 15, Antigravity R14-B1): {kind, shape, entity, attrs, count}, or None. _shape_text writes it for a reader's
    audience. NB63 round 16, Antigravity R15-B3: `attrs` is every attribute the break involves (a ~spans break: every
    attribute of the entity; `odd` the ones off the others' span count), and `seen` holds, for each audience in
    `audiences`, the first break among the attributes that audience reads on the kind alone (_shape_keep), or None: the
    reason a narrower audience reads is worded from what it can read, so it never varies with what it can't. `keep`
    (kind, attr) -> bool looks among those attributes only."""
    for tok in _shape_tokens(assumes):
        if not isinstance(tok, tuple):
            continue
        kind, what = tok
        got = None
        if what == "*":
            sql = ("SELECT entity, attr, COUNT(*) FROM current WHERE entity GLOB ? AND approval='approved'"
                   " GROUP BY entity, attr HAVING COUNT(*) > 1")
            for e, a, n in conn.execute(sql + (" ORDER BY entity, attr" if keep else " LIMIT 1"), (_kind_glob(kind),)):
                if keep is None or keep(kind, a):
                    got = {"kind": kind, "shape": what, "entity": e, "attrs": [a], "count": n}
                    break
        elif what == "undated":
            sql = ("SELECT entity, attr FROM current WHERE entity GLOB ? AND approval='approved'"
                   " AND (valid_from IS NOT NULL OR valid_to IS NOT NULL)")
            for e, a in conn.execute(sql + (" ORDER BY entity, attr" if keep else " LIMIT 1"), (_kind_glob(kind),)):
                if keep is None or keep(kind, a):
                    got = {"kind": kind, "shape": what, "entity": e, "attrs": [a], "count": None}
                    break
        elif what == "~once":
            # C97R2-02 (Antigravity): no entity holds two approved values of one attribute valid on a common day (open
            # ends cover every day, as covers_day reads them), so a wide row's MAX() per entity and span picks the one
            # value; spans that follow each other are fine
            sql = ("SELECT a.entity, a.attr FROM current a JOIN current b ON b.entity = a.entity AND b.attr = a.attr"
                   " AND b.stmt_id > a.stmt_id AND b.approval = 'approved'"
                   " WHERE a.entity GLOB ? AND a.approval = 'approved'"
                   " AND (a.valid_from IS NULL OR b.valid_to IS NULL OR a.valid_from <= b.valid_to)"
                   " AND (b.valid_from IS NULL OR a.valid_to IS NULL OR b.valid_from <= a.valid_to)")
            for e, a in conn.execute(sql + (" ORDER BY a.entity, a.attr" if keep else " LIMIT 1"), (_kind_glob(kind),)):
                if keep is None or keep(kind, a):
                    got = {"kind": kind, "shape": what, "entity": e, "attrs": [a], "count": None}
                    break
        elif what == "~spans":
            spans = {}
            for ent, attr, vf, vt in conn.execute("SELECT entity, attr, valid_from, valid_to FROM current WHERE entity GLOB ?"
                                                  " AND approval='approved'", (_kind_glob(kind),)):
                if keep is None or keep(kind, attr):
                    spans.setdefault(ent, {}).setdefault(attr, set()).add((vf, vt))
            for ent, by_attr in sorted(spans.items()):
                if len({frozenset(v) for v in by_attr.values()}) > 1:
                    low = min(len(x) for x in by_attr.values())
                    got = {"kind": kind, "shape": what, "entity": ent, "attrs": sorted(by_attr),
                           "odd": sorted(a for a, v in by_attr.items() if len(v) != low), "count": None}
                    break
        if got:
            if audiences:
                got["seen"] = {aud: _assumption_broken(conn, assumes, keep=_shape_keep(conn, aud)) for aud in audiences}
            return got
    return None


def _shape_keep(conn, audience):
    """The attributes `audience` reads on a kind, for the break it is told of (NB63 round 16, Antigravity R15-B3: round 15
    asked the term gate only, which an unmapped term or an attribute read on another kind passes): the attribute gate on
    that kind (_readable) and the term gate."""
    seen = {}

    def keep(kind, a):
        if (kind, a) not in seen:
            seen[(kind, a)] = _readable(conn, a, kind, audience) and _listable(conn, "term:" + a, audience)
        return seen[(kind, a)]
    return keep


# One sentence per shape for a break the audience is told of but can't read (NB63 round 16): the kind and nothing else,
# not even a placeholder, so the words are the same whatever attribute, entity, count or date broke it
SHAPE_FIXED = {"*": "assumes one value per %(kind)s attribute, but some attribute now holds more than one",
               "undated": "assumes %(kind)s rows carry no validity spans, but some row now has one",
               "~spans": "assumes each %(kind)s's attributes share validity spans, but some %(kind)s's attributes changed on their own dates",
               "~once": "assumes one value per %(kind)s attribute on any day, but some attribute now holds two on one day"}
# The audiences a stored break is worded for besides the widest, each from what it reads (_record_build)
SHAPE_AUDIENCES = tuple(a for a in sorted(AUDIENCE, key=AUDIENCE.get) if a != max(AUDIENCE, key=AUDIENCE.get))


def _shape_text(conn, broken, audience):
    """A shape break (_assumption_broken's parts) in words for `audience`. The widest audience reads the break itself.
    Below it (NB63 round 16, Antigravity R15-B3) the words come from the break among the attributes the audience reads
    (`seen`): that break, its entity and count, named where every attribute in it still passes the attribute and term
    gates on its kind and the entity is listable. With no such break the words are one fixed sentence for the kind and
    shape (SHAPE_FIXED): no entity, no count, no attribute, nothing that varies with what the audience can't read. A kind the audience
    reads nothing of is a placeholder. A stored issue that isn't parts (a store written before round 15) names nothing,
    nor does one with no attributes (Antigravity's note: it raised IndexError)."""
    if not isinstance(broken, dict) or broken.get("shape") not in SHAPES or not isinstance(broken.get("kind"), str):
        return "the shape it baked in no longer holds"
    widest = audience == max(AUDIENCE, key=AUDIENCE.get)
    view = broken if widest else (broken.get("seen") or {}).get(audience)
    named = _shape_named(conn, view, audience) if isinstance(view, dict) and view.get("shape") in SHAPES else None
    if named:
        return named
    kind = broken["kind"]
    if not widest and not _kind_readable(conn, kind, audience):
        kind = _placeholder("kind:x", audience)
    if not broken.get("attrs"):
        return "the shape it baked in no longer holds"
    return SHAPE_FIXED[broken["shape"]] % {"kind": kind}


def _shape_named(conn, view, audience):
    """One break's words naming its attributes, entity and count, or None where `audience` can't read every one of them
    (_shape_keep on the break's kind, _named on the entity) or the parts are incomplete."""
    kind, shape, ent, attrs = view.get("kind"), view["shape"], view.get("entity"), list(view.get("attrs") or [])
    if not isinstance(kind, str) or not isinstance(ent, str) or not attrs or not all(isinstance(a, str) for a in attrs):
        return None
    keep = _shape_keep(conn, audience)
    if audience != max(AUDIENCE, key=AUDIENCE.get) and (not all(keep(kind, a) for a in attrs) or _named(conn, ent, audience, "")):
        return None
    if shape == "*":
        return "assumes one %s per %s, but %s has %d" % (attrs[0], kind, ent, view.get("count") or 0)
    if shape == "undated":
        return "assumes %s rows carry no validity spans, but %s's %s now has one" % (kind, ent, attrs[0])
    if shape == "~once":
        return "assumes one %s per %s on any day, but %s has two on one day" % (attrs[0], kind, ent)
    return "assumes each %s's attributes share validity spans, but %s's %s changed on its own date" % (
        kind, ent, ", ".join(view.get("odd") or []) or "attributes")


FACT_STATS = ("min", "max", "avg")


def _record_build(conn, entity, revision, learned_at, fact=None):
    """Only the physical builders advance this marker, even on a same-revision rebuild. A shape the build already broke
    is kept as parts (JSON), never as words: whoever reads it later names it for their own audience (_shape_text)."""
    conn.execute("CREATE TABLE IF NOT EXISTS sem_builds (entity TEXT PRIMARY KEY, revision TEXT,"
                 " built_on TEXT, through_stmt INTEGER, shape_issue TEXT)")
    # C97R2-01/02 (Antigravity): a snapshot of its own cutoff skips _assumption_broken in _eligible, so the build records
    # every shape token the surface assumes (its newest assumes row), not fact.undated alone: a dated or multi-span
    # dimension, or two values on one dimension attribute, broke star, wide_table and snowflake answers unseen.
    # PR125-AG-01 (Antigravity, Codex): only the approved assumes in effect at the build's own cutoff counts;
    # a proposed 'claim.*' row learned later sat at a higher stmt_id and silently dropped the '~spans' shape check
    k_ = _cutoff(conn, learned_at)
    r = conn.execute("SELECT value FROM store WHERE entity = ? AND attr = ? AND approval = 'approved' AND learned_at <= ?"
                     " AND (superseded_at IS NULL OR superseded_at > ?) ORDER BY stmt_id DESC LIMIT 1",
                     (entity, P + "assumes", k_, k_)).fetchone()
    tokens = [t for t in ((r[0] if r else "") or "").split("|") if t] + ([fact + ".undated"] if fact else [])
    broken = _assumption_broken(conn, "|".join(dict.fromkeys(tokens)), audiences=SHAPE_AUDIENCES) if tokens else None
    conn.execute("INSERT OR REPLACE INTO sem_builds SELECT ?, ?, ?, MAX(stmt_id), ? FROM store",
                 (entity, str(revision), learned_at, json.dumps(broken, sort_keys=True) if broken else None))


def _snapshot_issue(conn, surface, known_at, audience=None):
    """Compare the physical build to the requested cutoff and the current model. A shape issue stored at build time is
    named for `audience` (_shape_text); with no audience it names nothing."""
    if not conn.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name='sem_builds'").fetchone():
        return "no physical build record"
    marker = conn.execute("SELECT through_stmt, built_on, shape_issue FROM sem_builds WHERE entity=? AND revision=?",
                          (surface["entity"], surface["built_at"])).fetchone()
    if not marker or (known_at is not None and marker[1] > _cutoff(conn, known_at)):
        return "no matching build at or before the knowledge cutoff"
    if marker[2]:
        try:
            broken = json.loads(marker[2])
        except ValueError:
            broken = None
        return "shape changed: " + _shape_text(conn, broken if audience else None, audience)
    if conn.execute("SELECT 1 FROM store WHERE stmt_id > ? AND (" + MODEL_ROWS + ") LIMIT 1",
                    (marker[0],)).fetchone():
        return "model definitions changed since this build"
    return None


def _eligible(conn, s, req, fields, rev_k, rev_now, need_attrs):
    """Why a surface can or can't answer this request, from its coverage contract alone (computed, never declared). The
    reason is an audience output (plan's alternatives): every attribute and field in it is named through _named (NB63
    round 9, R8-B6: 'doesn't cover birth_date' named an attribute the audience can't list)."""
    term = lambda a: a if a is None else _named(conn, "term:" + a, req["audience"], a)
    if req.get("_typed_filters") and s["entity"] != "surface:tall":
        return "answer filters require a matching S0 witness"
    keys = req.get("keyset") or {}
    if (keys.get("valid_on") and keys["kind"] == fields[req["measures"][0]]["entity_kind"]
            and s["form"] not in ("tall", "tall_partitioned", "intake")):
        return "dated fact selection requires validity spans"
    if req.get("_stats") and s["entity"] != "surface:tall":
        return "M4 needs individual facts until this surface has a statistic witness"
    if any(fields[m]["aggregation"] == "percentile" for m in req["measures"]):
        if s["form"] == "rollup" or "pre_summed" in (s.get("assumes") or "").split("|"):
            return "pre-summed surface cannot compute non-additive percentiles; fact-grain rows required"
        if s["entity"] != "surface:tall":
            return "non-additive percentiles require fact-grain rows on S0 (or a matching percentile witness)"
    if "window" in req and s["entity"] != "surface:tall":
        return "monthly windows require a matching S0 witness"
    if any(fields[m]["additivity"] == "semi_additive" for m in req["measures"]):
        if s["form"] == "rollup" or "pre_summed" in (s.get("assumes") or "").split("|"):
            return "semi-additive balances cannot be summed across periods by a rollup"
        if s["entity"] != "surface:tall":
            return "semi-additive measures require S0 (or a matching semi-additive witness)"
    if req.get("_inner") and s["entity"] != "surface:tall":
        return "inner grain requires a matching S0 witness"
    if any(fields[m].get("locality") for m in req["measures"]):
        if s["form"] == "rollup" or "pre_summed" in (s.get("assumes") or "").split("|"):
            return "pre-summed surface cannot evaluate aggregate locality"
        if s["entity"] != "surface:tall":
            return "aggregate locality requires S0 (or a matching locality witness)"
    if s["approval"] != "approved":
        return "contract not approved"
    if s["form"] in AUX_FORMS:
        return "a %s surface serves key sets and drill-down, not aggregates" % s["form"]
    if s["form"] == "intake":
        return None if req.get("explore") else "intake is unvalidated: exploration only, never a governed answer"
    if req.get("explore"):
        return "exploration requests read intake only"
    if not req.get("_witness"):
        if s["witness"] != "passed":
            return "no passing equivalence witness against S0 (witness: %s)" % s["witness"]
        if s["form"] != "tall":   # S0 is the reference; every other surface's verdict must belong to this build
            of = (s.get("witness_of") or "|0").split("|")
            if of[0] != s["built_at"]:
                return "its witness checked build %s, not this build (%s)" % (of[0] or "none", s["built_at"])
            if s["form"] == "rollup" and of[2:] != ["grain-v1"]:
                return "recheck this rollup against S0 at its full grain"
            if int(of[1]) < MIN_WITNESS:
                return "its witness had %s applicable requests; at least %d are needed" % (of[1], MIN_WITNESS)
    if AUDIENCE[req["audience"]] > AUDIENCE[s["audience"]]:
        return "built for audience '%s', narrower than '%s'" % (s["audience"], req["audience"])
    if s["keeps_holds"] != "yes":
        return "doesn't keep held facts visible"
    if s["built_at"] == "live":
        if s["clocks"] == "current" and rev_k != rev_now:
            return "current-only, and the request asks about an earlier knowledge cutoff"
    else:
        built = int(s["built_at"])
        if s["clocks"] == "both" and rev_k > built:
            return "built at revision %d; the request needs revision %d" % (built, rev_k)
        if s["tier"] in ("S3", "S4"):
            issue = _snapshot_issue(conn, s, req.get("known_at"), req["audience"])
            if issue:
                return issue
        if (s["clocks"] == "current" or s["tier"] in ("S3", "S4")) and rev_k != built:
            return "built at revision %d; the request needs revision %d (stale for this cutoff)" % (built, rev_k)
    snapshot_of_cutoff = s["built_at"] != "live" and rev_k == int(s["built_at"])
    broken = None if snapshot_of_cutoff else _assumption_broken(conn, s["assumes"], audiences=(req["audience"],))
    if broken:
        return "shape changed: " + _shape_text(conn, broken, req["audience"])
    covers = set((s["covers"] or "").split("|"))
    if s["form"] == "rollup" and req.get("_keyset"):
        return "a rollup has no keys, so a key set can't filter it"
    series_req = any((f["source_attr"] or "").startswith("@") for f in fields.values())
    if series_req and s["form"] not in ("tall", "tall_partitioned", "timeseries"):
        return "not a time series: it has no entity-month rows"
    if s["form"] == "timeseries" and not series_req:
        return "a time-series surface answers entity-month questions only"
    held_kinds = set((s["covers_kinds"] or "*").split("|"))
    if "*" not in held_kinds and not req.get("_kinds", set()) <= held_kinds:
        return "doesn't hold %s rows" % ", ".join(sorted(req["_kinds"] - held_kinds))
    if s["form"] in ("star", "obt") and any(f["entity_kind"] != fields[req["measures"][0]]["entity_kind"] for f in fields.values()):
        anchor = fields[req["measures"][0]]["period_anchor"]
        if s.get("star_anchor") != anchor:
            return "%s picked each dimension row on %s; this measure is dated by %s" % (s["form"], term(s.get("star_anchor")), term(anchor))
    if s["form"] == "rollup":
        m = fields[req["measures"][0]] if len(req["measures"]) == 1 else None
        need = set(req["measures"]) | set(req.get("dimensions", [])) | set(req.get("filters", {}))
        if m is None or m["additivity"] != "additive":
            return "a rollup can only re-aggregate one additive measure"
        if any(fields[f]["role"] == "measure" for f in req.get("filters", {})):
            return "a rollup holds pre-summed rows and cannot filter individual fact values"
        if not need <= covers:
            return "doesn't cover %s" % ", ".join(_named(conn, "field:" + f, req["audience"], f) for f in sorted(need - covers))
        if not conn.execute("SELECT 1 FROM pragma_table_info(?) WHERE name='m_decimal'", (s["sql_object"],)).fetchone():
            return "rebuild this legacy cents rollup from exact observations"
        return None
    if s["covers"] != "*":
        need = set(need_attrs)
        if not need <= covers:
            return "doesn't cover %s" % ", ".join(term(a) for a in sorted(need - covers))
    return None


def _flag_key_items(raw):
    """A stored flag_keys value as the list it holds, read the one way every reader reads it (NB63 round 11, Antigravity
    R10-B3): a JSON array, or a '|' list. None where it holds no list (empty, not text, a JSON value that isn't an array
    or doesn't parse). The evaluator (_parse_flag_keys), the flag gate (_flag_readable) and the value gate (_ref_shown)
    all read it here."""
    if raw is None or not isinstance(raw, str) or not raw:
        return None
    if raw.lstrip().startswith("["):   # NB63 round 12, R11-B2: JSON is JSON with or without leading whitespace
        try:
            items = json.loads(raw)
        except ValueError:
            return None
        if not isinstance(items, list):
            return None
    else:
        items = _ref_list(raw)   # NB63 round 13: the one '|' list reader
    return items or None


def _parse_flag_keys(raw, kind):
    """Parse governed flag_keys (JSON array or pipe-separated) and verify every key is a non-empty kind:id string."""
    items = _flag_key_items(raw)
    if not items:
        return None
    prefix = kind + ":"
    seen, out = set(), []
    for item in items:
        if not isinstance(item, str) or not item.startswith(prefix) or len(item) <= len(prefix):
            return None
        if item not in seen:
            seen.add(item)
            out.append(item)
    return out


def _flag_store_rows(conn, name, known_at=None, valid_on=None, versions=None):
    """Read one applicable approved version per attribute. Ambiguity fails closed."""
    ent = name if name.startswith("flag:") else "flag:" + name
    args = {"e": ent, "k": _cutoff(conn, known_at), "v": valid_on}
    span = " AND " + covers_day("", ":v") if valid_on else ""
    rows, periods = {}, {}
    for attr, val, start, end in conn.execute(
            "SELECT attr, value, valid_from, valid_to FROM store WHERE entity = :e AND approval = 'approved'"
            " AND learned_at <= :k AND (superseded_at IS NULL OR superseded_at > :k)" + span, args):
        if attr in rows:
            return ent, {}
        rows[attr] = val
        periods[attr] = (start, end)
    if versions is not None and P + "flag_keys" in rows:
        # Content and validity identify the same version across independently ordered admissions.
        content = json.dumps([rows, periods], sort_keys=True).encode()
        versions[ent] = {"valid_on": valid_on, "period": periods[P + "flag_keys"],
                         "sha256": hashlib.sha256(content).hexdigest()}
    return ent, rows


def _flag_detail(ks):
    versions = ks.get("flag_versions")
    return " flags " + json.dumps(versions, sort_keys=True) if versions else ""


def key_flag(conn, name, known_at=None, valid_on=None):
    """Return the unique approved flag at the requested knowledge and validity cutoffs."""
    ent, rows = _flag_store_rows(conn, name, known_at, valid_on)
    kind = rows.get(P + "flag_kind")
    sens = rows.get(P + "flag_sensitivity")
    if not kind or kind not in _kinds_declared(conn) or sens not in AUDIENCE:
        return None
    keys = _parse_flag_keys(rows.get(P + "flag_keys"), kind)
    if not keys:
        return None
    rev_raw = rows.get(P + "flag_revision")
    rev = None
    if rev_raw is not None:
        try:
            rev = int(rev_raw)
        except ValueError:
            return None
    split = lambda v: [x for x in (v or "").split("|") if x]
    return {"entity": ent, "label": rows.get(P + "flag_label"), "kind": kind, "sensitivity": sens, "keys": keys,
            "count": len(keys), "revision": rev, "fields": split(rows.get(P + "flag_fields")),
            "from_view": rows.get(P + "flag_from_view"), "made_by": rows.get(P + "flag_made_by")}


def mart(conn, name, known_at=None):
    """A data mart from its rows: subject, published fields, the surfaces it answers from and its scope key set."""
    ent = name if name.startswith("mart:") else "mart:" + name
    cutoff = _cutoff(conn, known_at)
    rows = dict(conn.execute("SELECT attr, value FROM store WHERE entity = ? AND approval = 'approved'"
                             " AND learned_at <= ? AND (superseded_at IS NULL OR superseded_at > ?)"
                             " ORDER BY stmt_id", (ent, cutoff, cutoff)))
    if not rows.get(P + "mart_fields"):
        return None
    split = lambda v: [x for x in (v or "").split("|") if x]
    return {"entity": ent, "subject": rows.get(P + "mart_subject"), "fields": split(rows[P + "mart_fields"]),
            "surfaces": split(rows.get(P + "mart_surfaces")), "scope_kind": rows.get(P + "mart_scope_kind"),
            "scope": rows.get(P + "mart_scope")}


def _series(conn, kind):
    """A kind's time-series declaration on its kind: row: which attribute makes an entity count in a month, and the
    calendar window. Read by every surface, so the tall table and a generated series agree on what a month is."""
    r = {x["attr"][len(P):]: x["value"] for x in _rows(conn, "SELECT attr, value FROM current WHERE entity = ? AND approval = 'approved'",
                                                        ("kind:" + kind,))}
    if "series_on" not in r:
        return None
    first, _, last = (r.get("series_window") or "").partition("|")
    a, b = _month_index(first), _month_index(last)
    if not (a is not None and b is not None and a <= b   # real calendar months, in order (NB65)
            and k.NAME_RE.fullmatch(r["series_on"])):   # spliced into SQL text by _compile (run 2, finding 12)
        raise k.Refusal(["kind:%s has a series window or attribute that isn't YYYY-MM|YYYY-MM (real months, first <= last)"
                         " and a plain name" % kind])
    return {"on": r["series_on"], "first": first, "last": last}


def join_paths(conn, start, goal, max_hops=4):
    """Every chain of approved join edges from one entity kind to another that visits no kind twice (a star is one
    hop, a snowflake several). All of them, not only the shortest: a second route of any length is an ambiguity the
    planner must refuse, never a tie it breaks by length. Each hop: from, to, join_from (the attribute on `from` that
    names the `to` entity) and cardinality."""
    edges = _rows(conn, "SELECT from_entity, to_entity, join_from, cardinality FROM sem_edges WHERE kind = ? AND approval = 'approved'",
                  (P + "joins",))
    found = []

    def walk(here, pth, seen):
        if len(pth) >= max_hops:
            return
        for e in edges:
            to = e["to_entity"][5:]
            if e["from_entity"] == "kind:" + here and to not in seen:
                hop = {"from": here, "to": to, "join_from": e["join_from"], "cardinality": e["cardinality"]}
                if to == goal:
                    found.append(pth + [hop])
                else:
                    walk(to, pth + [hop], seen | {to})
    walk(start, [], {start})
    return sorted(found, key=len)


def _resolve(conn, name):
    """Q1: a name, label or role-playing group to one field; several matches are held, never guessed."""
    if isinstance(name, str) and name.startswith("field:"):
        return [name[6:]] if field(conn, name[6:]) else []
    return [r[0] for r in conn.execute(
        "SELECT DISTINCT field FROM sem_fields WHERE field = ? OR lower(label) = lower(?)"
        " OR lower(role_play) = lower(?) ORDER BY field", (name, name, name))]


def _candidates(conn, name, audience, allow_proposed=False):
    """Keep singleton diagnostics, but never let hidden alternatives change dispatch."""
    allh = _resolve(conn, name)
    if len(allh) < 2:
        return allh
    return [h for h in allh if _readable_field(conn, h, audience)
            and (allow_proposed or field(conn, h)["approval"] == "approved")]


def _field_id(name):
    return name[6:] if isinstance(name, str) and name.startswith("field:") else name


def _duplicate_alias(names, mapping):
    """First target (in sorted target order) named more than once -> sorted input names, else None."""
    by_target = {}
    for name in names:
        by_target.setdefault(mapping[name], []).append(name)
    for target in sorted(by_target):
        if len(by_target[target]) > 1:
            return sorted(by_target[target])
    return None


def _dup_detail(names, kind, extra=""):
    uniq = sorted(set(names))
    if len(uniq) == 1:
        lead = "'%s' is listed more than once as a %s" % (uniq[0], kind)
    elif len(uniq) == 2:
        lead = "'%s' and '%s' name the same %s" % (uniq[0], uniq[1], kind)
    else:
        lead = "%s and '%s' name the same %s" % (", ".join("'%s'" % n for n in uniq[:-1]), uniq[-1], kind)
    return "%s%s. Ask for each %s once." % (lead, extra, kind)


def _answer_filter(f, row):
    """Validate one operator row before compiling any SQL. Scalars keep legacy equality."""
    import math
    from datetime import date
    if not isinstance(row, dict):
        if isinstance(row, list):
            raise ValueError
        return "=", [row], False
    op, value = row.get("op"), row.get("value")
    if set(row) != {"op", "value"} or op not in ("=", "<", "<=", ">", ">=", "between", "in"):
        raise ValueError
    values = value if op in ("between", "in") else [value]
    if not isinstance(values, list) or not values or (op == "between" and len(values) != 2):
        raise ValueError
    level = f["transform"]
    if level == "none" and f["source_attr"] == "@month":
        level = "month"
    numeric = f["datatype"] in ("decimal", "integer")
    for v in values:
        if numeric:
            if type(v) not in (int, float) or not math.isfinite(v) or (f["datatype"] == "integer" and type(v) != int):
                raise ValueError
            if type(v) == int and not -(2**63) <= v < 2**63:
                raise ValueError
        elif not isinstance(v, str):
            raise ValueError
        elif level in ("year", "quarter"):
            pattern = r"[0-9]{4}-Q[1-4]" if level == "quarter" else r"[0-9]{4}"
            if not re.fullmatch(pattern, v) or v.startswith("0000"):
                raise ValueError
        elif level == "month":
            if date.fromisoformat(v + "-01").isoformat()[:7] != v:
                raise ValueError
        elif level in ("day", "week") or f["datatype"] == "date":
            if date.fromisoformat(v).isoformat() != v:
                raise ValueError
        elif op not in ("=", "in"):
            raise ValueError
    if op == "between" and values[0] > values[1]:
        raise ValueError
    return op, values, numeric


# Status keys are SQLite blobs. Recorded values stay text, even if spelled like
# a status. Escape reserved labels and leading backslashes only at the API edge.
_DIM_STATES = ("(held)", "(not recorded)", "(none on anchor date)", "(ungrouped)", "(conflict)")


def _dimension_label(value):
    if isinstance(value, bytes):
        return _DIM_STATES[value[0] - 1]
    if isinstance(value, str) and (value in _DIM_STATES or value.startswith("\\")):
        return "\\" + value
    return value


def _dimension_key(label):
    """Restore the SQLite grouping key from a public label, including for materialized rollups."""
    if label in _DIM_STATES:
        return bytes([_DIM_STATES.index(label) + 1])
    if isinstance(label, str) and label.startswith("\\") and (label[1:] in _DIM_STATES or label[1:].startswith("\\")):
        return label[1:]
    return label


def _predicate(column, i, spec, args):
    op, values, numeric = spec
    params = []
    for j, value in enumerate(values):
        key = "f%d_%d" % (i, j)
        value = _dimension_key(value)
        if isinstance(value, bytes):
            params.append("X'%s'" % value.hex())
        else:
            args[key] = value
            params.append(":" + key)
    if numeric or op not in ("=", "in"):
        # Display labels have no calendar position and must never cast to zero.
        operand = "CAST(%s AS NUMERIC)" % column if numeric else column
        column = "CASE WHEN typeof(%s) <> 'blob' AND %s NOT LIKE '(%%' THEN %s END" % (column, column, operand)
    rhs = ("(" + ", ".join(params) + ")" if op == "in" else " AND ".join(params))
    return "%s %s %s" % (column, op, rhs)


def _source_type(conn, attr):
    """Approved dictionary datatype of a field's source_attr (or None if missing/unapproved)."""
    r = _rows(conn, "SELECT type, approval FROM dictionary WHERE attr = ?", (attr,))
    return r[0]["type"] if r and r[0]["approval"] == "approved" else None


def _decimal_cmp(a, b):
    """-1, 0 or 1 comparing two numbers written as text, exactly (blind review BUG-05: SQLite REAL made 2**53 + 1
    equal 2**53). NULL when either side isn't a number, so a non-number never matches."""
    try:
        a, b = Decimal(str(a)), Decimal(str(b))
        return (a > b) - (a < b) if a.is_finite() and b.is_finite() else None
    except (ArithmeticError, ValueError, TypeError):
        return None


def _decimal_add(a, b):
    # Allow every significant place plus a carry even under a small caller context.
    a, b = Decimal(str(a)), Decimal(str(b))
    with localcontext() as ctx:
        ctx.prec = max(a.adjusted(), b.adjusted()) - min(a.as_tuple().exponent, b.as_tuple().exponent) + 2
        return a + b


class _DecimalSum:
    """SQLite aggregates can return text losslessly. NULL means no observations."""
    def __init__(self):
        self.total = None

    def step(self, value):
        if isinstance(value, bytes):   # a conflict marker: the planner refuses the answer (see "_conflict" in _compile)
            return
        if value is not None:
            self.total = _decimal_add(self.total or 0, value)

    def finalize(self):
        return str(self.total) if self.total is not None else None


def _mean(total, count):
    with localcontext() as ctx:
        ctx.prec = max(28, len(total.as_tuple().digits) + len(str(count)) + 12)
        return total / count


class _DecimalAvg(_DecimalSum):
    count = 0

    def step(self, value):
        super().step(value)
        self.count += value is not None and not isinstance(value, bytes)   # C97R2-03: a conflict marker is no observation

    def finalize(self):
        return str(_mean(self.total, self.count)) if self.count and self.total is not None else None


def _decimal_sum(values):
    acc = _DecimalSum()
    for value in values:
        acc.step(value)
    return acc.total


def _money(value):
    # Convert only the finished answer to the existing numeric wire format.
    with localcontext() as ctx:
        ctx.prec = max(28, value.adjusted() + 4)
        rounded = value.quantize(Decimal("0.01"), rounding=ROUND_HALF_EVEN)
    number = float(rounded)
    return number if Decimal(str(number)) == rounded else rounded


def _output(value, unit):
    """Only USD and USD rates in this model have a cents contract."""
    if (unit or "").partition(" per ")[0] == "USD":
        return _money(value)
    number = float(value)
    return number if Decimal(str(number)) == value else value


def _is_currency_unit(unit):
    u = (unit or "").strip().upper()
    return u == "USD" or u.startswith(("USD ", "USD/", "$"))


_SENTINEL_LABELS = frozenset({"(conflict)", "(held)", "(not recorded)", "(none on anchor date)", "(ungrouped)"})


def _percentile_val(values, pct):
    """Continuous linear-interpolated percentile (R-7 / PERCENTILE_CONT) in exact Decimal arithmetic."""
    from decimal import Decimal
    nums = sorted(Decimal(str(v)) for v in values if v is not None)
    if not nums:
        return None
    if len(nums) == 1:
        return nums[0]
    rank = Decimal(str(pct))
    with localcontext() as ctx:
        ctx.prec = (max(x.adjusted() for x in nums) - min(x.as_tuple().exponent for x in nums)
                    + len(str(len(nums))) + len(rank.as_tuple().digits) + 8)
        pos = rank / 100 * (len(nums) - 1)
        lo = int(pos)
        hi = min(lo + 1, len(nums) - 1)
        return nums[lo] + (pos - lo) * (nums[hi] - nums[lo])


def _compute_percentiles(raw_rows, dims, meas, fields):
    """Aggregate fact-grain S0 rows when any measure is a percentile (non-additive)."""
    groups = {}
    for row in raw_rows:
        key = tuple(row[d] for d in dims)
        groups.setdefault(key, []).append(row)
    if not dims and not groups:
        groups[()] = []
    out = []
    for key, grp in groups.items():
        row = dict(zip(dims, key))
        for m in meas:
            agg = fields[m]["aggregation"]
            vals = [r[m] for r in grp if r[m] is not None]
            if agg == "percentile":
                row[m] = _percentile_val(vals, fields[m]["percentile_of"])
            elif agg == "avg":
                row[m] = _mean(_decimal_sum(vals), len(vals)) if vals else None
            elif agg in ("min", "max"):
                row[m] = (min if agg == "min" else max)(map(Decimal, vals)) if vals else None
            elif agg == "sum":
                row[m] = _decimal_sum(vals) if vals else None
            else:
                row[m] = len(set(vals))
        out.append(row)
    return out


def _window_ok(req, fields):
    win = req["window"]
    if not isinstance(win, dict) or req.get("shape", "table") != "table":
        return False
    order, parts = win.get("order"), win.get("partition", [])
    if not isinstance(order, str) or not isinstance(parts, list) or not all(isinstance(d, str) for d in parts):
        return False
    dims = req["dimensions"]
    if sorted(dims) != sorted(parts + [order]) or len(set(dims)) != len(dims):
        return False
    if fields[order]["transform"] != "month" or any(fields[d]["role"] != "dimension" for d in dims):
        return False
    if any(fields[m]["aggregation"] != "sum" or fields[m]["additivity"] != "additive" for m in req["measures"]):
        return False
    if set(win) - {"order", "partition", "frame", "periods"}:
        return False
    return ((win.get("frame") == "running" and "periods" not in win) or
            (win.get("frame") == "last" and type(win.get("periods")) == int and win["periods"] > 0))


def _monthly_window(rows, win, measures):
    """Densify within each partition's observed bounds. Keep exact amounts through the frame."""
    from collections import deque
    from datetime import date
    groups = {}
    order, parts = win["order"], win.get("partition", [])
    for row in rows:
        month = row[order]
        if not isinstance(month, str) or date.fromisoformat(month + "-01").isoformat()[:7] != month:
            raise ValueError("window needs recorded months")
        groups.setdefault(tuple(row[d] for d in parts), {})[month] = row
    result = []
    for key, observed in groups.items():
        history = deque()
        totals = dict.fromkeys(measures, 0)
        for month in _months(min(observed), max(observed)):
            row = dict(zip(parts, key))
            row[order] = month
            values = observed.get(month, {})
            expired = {}
            if win["frame"] == "last":
                history.append(values)
                if len(history) > win["periods"]:
                    expired = history.popleft()
            for m in measures:
                totals[m] = _decimal_add(_decimal_add(totals[m], values.get(m) or 0),
                                         Decimal(expired.get(m) or 0).copy_negate())
                row[m] = totals[m] if values.get(m) is not None else None
            result.append(row)
    return result


class _BadAnchorDate(ValueError):
    """Raised when a semi-additive fact row has a missing or invalid period_anchor date."""


class _NamedRefusal(ValueError):
    """A _compile refusal whose message names entities (NB63 round 10, Antigravity R9-B2: they named a restricted anchor
    or join key raw). It keeps its template and the entities each slot names (one, or a list); plan() names them at the
    question's audience through _named. _compile itself takes no audience."""

    def __init__(self, template, *slots):
        self.template, self.slots = template, slots
        super().__init__(template % tuple(", ".join(e.split(":", 1)[1] for e in self._ents(x)) for x in slots))

    @staticmethod
    def _ents(slot):
        return slot if isinstance(slot, (list, tuple)) else [slot]

    def named(self, conn, audience):
        return self.template % tuple(", ".join(_named(conn, e, audience, e.split(":", 1)[1]) for e in self._ents(x)) for x in self.slots)


class _SQL(str):
    """Generated SQL with the entities its builder spliced into it (NB63 round 11, Antigravity R10-B1, Codex): `refs`,
    each a field (field:x, a column the question asked) or an attribute (term:x, a stored attribute it reads). The builder
    records them as it writes the text; nothing reads the text for names. A store column (entity, attr, valid_from...), a
    surface column (dim_sk, month), a literal ('approved') or an alias is not a reference, by construction."""

    def __new__(cls, text, refs):
        obj = super().__new__(cls, text)
        obj.refs = tuple(sorted(set(refs)))
        return obj


class _AmbiguousAnchor(_NamedRefusal):
    """Raised when an intermediate kind under locality has multiple declared date period_anchors."""


class _ConflictingLink(_NamedRefusal):
    """Raised when a single-owner reverse link has overlapping approved targets on the anchor date."""


def _compute_semi_additive(raw_rows, dims, meas, fields):
    """Sums across non-time dimensions, applies period_rule (last, first, avg) across period_anchor dates within each group."""
    from datetime import date
    from decimal import Decimal
    groups = {}
    for row in raw_rows:
        for m in meas:
            if fields[m]["additivity"] == "semi_additive":
                raw_day = row.get("_anchor_" + m)
                day = str(raw_day)[:10] if raw_day is not None else ""
                if not re.fullmatch(r"\d{4}-\d{2}-\d{2}", day):
                    raise _BadAnchorDate("missing or invalid period_anchor date for %s" % m)
                try:
                    date.fromisoformat(day)
                except ValueError:
                    # one fixed reason, never the stored text nor the date error (Antigravity, Morning Terrain 12-28, and
                    # SIB-06 on PR 87: 'year 0 is out of range' told which kind of bad text a restricted anchor held)
                    raise _BadAnchorDate("missing or invalid period_anchor date for %s" % m)
        groups.setdefault(tuple(row[d] for d in dims), []).append(row)
    if not dims and not groups:
        groups[()] = []
    out = []
    for key, grp in groups.items():
        row = dict(zip(dims, key))
        for m in meas:
            f = fields[m]
            agg = f["aggregation"]
            if f["additivity"] != "semi_additive":
                vals = [r[m] for r in grp if r[m] is not None]
                row[m] = (_decimal_sum(vals) if vals else None) if agg == "sum" else len(set(vals))
                continue
            by_day = {}
            for r in grp:
                day = str(r["_anchor_" + m])[:10]
                by_day.setdefault(day, []).append(r[m])
            if not by_day:
                row[m] = 0 if agg == "count_distinct" else None
                continue

            def day_val(vs):
                nn = [v for v in vs if v is not None]
                if not nn:
                    return 0 if agg == "count_distinct" else None
                if agg == "sum":
                    return _decimal_sum(nn)
                return len(set(nn))

            rule = f["period_rule"]
            if rule in ("last", "first"):
                picked = max(by_day) if rule == "last" else min(by_day)
                dv = day_val(by_day[picked])
                row[m] = dv
            else:
                daily = [day_val(vs) for _, vs in sorted(by_day.items())]
                daily = [x for x in daily if x is not None]
                if not daily:
                    row[m] = 0 if agg == "count_distinct" else None
                elif agg == "sum":
                    row[m] = _mean(_decimal_sum(daily), len(daily))
                else:
                    row[m] = round(float(sum(Decimal(x) for x in daily) / Decimal(len(daily))), 4)
        out.append(row)
    return out


def _nested(conn, req, record):
    """Average governed sums at extra grain keys within each outer group."""
    from decimal import Decimal
    spec = req["nested"]
    grain = spec.get("grain") if isinstance(spec, dict) else None
    out = {"request": req, "steps": []}

    def finish(status, detail):
        out["steps"].append({"joint": "Q8 nested", "result": "pass" if status == "answered" else "refused",
                             "detail": detail, "read": "inner result", "check": "average of governed sums"})
        out["status"] = status
        return _finish(conn, out, record)

    if "window" in req:
        return finish("refused: nested with window is not supported yet",
                      "cannot combine nested aggregate with window until outer windowing is built")
    if (not isinstance(grain, list) or not grain or not all(isinstance(d, str) for d in grain)
            or set(spec) != {"grain", "aggregation"} or spec["aggregation"] != "avg"
            or req.get("shape", "table") != "table" or len(req.get("measures", [])) != 1):
        return finish("refused: invalid nested request", "need one measure, extra grain keys and avg")
    child = dict(req, dimensions=req["dimensions"] + grain)
    del child["nested"]
    inner = plan(conn, child, record=record, _inner=True)
    out["inner_receipt"] = inner["receipt"]
    out["part_hashes"] = [inner["versions"]["receipt_hash"]]
    for key in ("served_by", "alternatives", "fields", "holds", "holds_scope", "caveats", "mart", "keyset"):
        if key in inner:
            out[key] = inner[key]
    detail = "avg by %s from inner receipt %s" % (req["dimensions"], inner["receipt"])
    if inner["status"] != "answered":
        return finish(inner["status"], detail + " " + inner["status"])
    dims = inner["inner_dimensions"][:-len(grain)]
    measure = inner["inner_measure"]
    groups = {}
    for row in inner["rows"]:
        values = groups.setdefault(tuple(row[d] for d in dims), [])
        if row[measure] is not None:
            values.append(Decimal(str(row[measure])))
    if not dims:
        groups.setdefault((), [])
    out["rows"] = []
    for key, values in groups.items():
        row = dict(zip(dims, key))
        row[measure] = _output(_mean(_decimal_sum(values), len(values)), field(conn, measure)["unit"]) if values else None
        out["rows"].append(row)
    return finish("answered", detail)


def _compute_locality(raw_rows, dims, meas, fields):
    """Aggregate measures over distinct locality entities per output group, preventing fan-out across one-to-many joins."""
    from decimal import Decimal
    groups = {}
    for row in raw_rows:
        groups.setdefault(tuple(row[d] for d in dims), []).append(row)
    if not dims and not groups:
        groups[()] = []
    out = []
    for key, grp in groups.items():
        row = dict(zip(dims, key))
        for m in meas:
            f = fields[m]
            agg = f["aggregation"]
            by_loc = {}
            for r in grp:
                lk = r["_loc_key"]
                val = r[m]
                if val in ("(conflict)", b"\x05"):
                    raise ValueError("conflicting %s values for %s" % (m, lk))
                if lk in by_loc and by_loc[lk] != val:
                    raise ValueError("multiple %s values for %s in one group" % (m, lk))
                by_loc[lk] = val
            vals = [v for v in by_loc.values() if v is not None]
            if not vals:
                row[m] = 0 if agg == "count_distinct" else None
            elif agg == "avg":
                row[m] = _mean(_decimal_sum(vals), len(vals))
            elif agg == "sum":
                row[m] = _decimal_sum(vals)
            else:
                row[m] = len(set(vals))
        out.append(row)
    return out


def _temp_keysets(conn):
    return {r[0] for r in conn.execute("SELECT name FROM sqlite_temp_master WHERE type = 'table' AND name GLOB 'ks_[0-9]*'")}


def _drop_keyset(conn, ks):
    """Blind review BUG-04: a key set's temp table lives only while its caller reads it."""
    if ks.get("table"):
        conn.execute("DROP TABLE IF EXISTS %s" % ks["table"])


def _drops_its_keysets(fn):
    """Blind review BUG-04: the key set tables a call makes (its own, its mart's, a nested plan's) are dropped when it
    returns or raises, so a long-lived connection doesn't collect one temp table per question. Tables that were
    there before the call (an outer plan's) are left alone."""
    def run(conn, *args, **kwargs):
        before = _temp_keysets(conn)
        try:
            return fn(conn, *args, **kwargs)
        finally:
            for t in _temp_keysets(conn) - before:
                conn.execute('DROP TABLE IF EXISTS temp."%s"' % t)
    run.__name__, run.__qualname__, run.__doc__, run.__wrapped__ = fn.__name__, fn.__qualname__, fn.__doc__, fn
    return run


def _audience_output(fn):
    """The output pass (NB63 rounds 7 and 8): an audience-facing function (a 'redact' row in
    kernel/rows/audience-outputs.csv) returns through _redact() at its own audience, at any depth: a public sample plan
    inside an internal export is redacted for public (Antigravity R7-B5). An audience that isn't one of AUDIENCE is
    refused before anything runs (R7-B6): a function that answers with a dict says so in its status, a page in its text,
    any other raises the kernel's Refusal. No audience (None, or '' or None in a request) is refused the same way, in every
    function, before anything runs (round 9, R8-B3), unless the function's row says `passthrough` in no_audience: Ossie's
    import round trip, whose return is then the file itself."""
    sig = inspect.signature(fn)
    name = ("ossie_bridge." if fn.__module__ == "ossie_bridge" else "") + fn.__name__
    returns = AUDIENCE_OUTPUT_RETURNS.get(name)
    none_is = AUDIENCE_OUTPUT_NONE.get(name)   # NB63 round 9, R8-B3: what no audience means, by row; refused unless a row says

    @functools.wraps(fn)
    def run(conn, *args, **kwargs):
        bound = sig.bind(conn, *args, **kwargs)
        bound.apply_defaults()
        a = bound.arguments
        if "audience" in a:
            aud = a["audience"]
        else:   # NB63 round 9, R8-B3: a request's audience is read as given ('' and None are refused); only a missing key is internal
            req = a.get("req") if isinstance(a.get("req"), dict) else {}
            aud = req["audience"] if "audience" in req else "internal"
        if aud is None and none_is == "passthrough":   # no audience (Ossie's import round trip): the file for whoever holds it
            return fn(conn, *args, **kwargs)
        if not isinstance(aud, str) or aud not in AUDIENCE:
            why = "refused: unknown audience %r (one of %s)" % (aud, ", ".join(sorted(AUDIENCE, key=AUDIENCE.get)))
            if returns == "dict":
                return {"status": why}
            if returns == "text":
                return "_%s_\n" % why
            raise k.Refusal([why])
        depth = getattr(_OUTPUT, "depth", 0)
        _OUTPUT.depth = depth + 1
        if not depth:
            _OUTPUT.memo = {}   # the gates' readings of kinds, remembered for the call: the store holds still while it runs
        try:
            with (_SCOPE_HOOK(conn, aud) if _SCOPE_HOOK and not depth else contextlib.nullcontext()):
                return _redact(conn, fn(conn, *args, **kwargs), name, aud)   # the gates it asks may plan a key set: still inside the call
        finally:
            _OUTPUT.depth = depth
            if not depth:
                _OUTPUT.memo = None
    return run


def _audience_outputs_rows():
    """kernel/rows/audience-outputs.csv: what each audience function returns (dict, text or other), for its refusal, and
    what it does with no audience (NB63 round 9: refused, unless its row says `passthrough`)."""
    with Path(__file__).with_name("rows").joinpath("audience-outputs.csv").open(encoding="utf-8") as f:
        return list(csv.DictReader(f))


AUDIENCE_OUTPUT_RETURNS = {r["function"]: r.get("returns") for r in _audience_outputs_rows()}
AUDIENCE_OUTPUT_NONE = {r["function"]: r.get("no_audience") for r in _audience_outputs_rows()}


@_audience_output
@_drops_its_keysets
def plan(conn, req, record=True, _witness=False, _gate_only=False, _allow_proposed=False, _inner=False, _unrounded=False):
    """The output gate. req: measures, dimensions, filters {field: value}, known_at, audience, and optionally preview,
    explore, force_surface. Returns a JSON-ready dict with steps, served_by, alternatives, rows, holds and receipt."""
    req = dict(req)
    req.setdefault("measures", [])
    req.setdefault("dimensions", [])
    req.setdefault("filters", {})
    req.setdefault("audience", "internal")
    known_at = _cutoff(conn, req.get("known_at"))   # an impossible cutoff is refused, never read as text (NB66)
    steps = []
    req.pop("witnessing", None)
    for k2 in [k2 for k2 in req if k2.startswith("_")]:
        req.pop(k2)   # internal keys are set by the planner, never read from a caller
    if req.pop("preview", None):   # Codex 928: a preview is never an answer; it has its own entry point
        out = {"request": dict(req), "steps": [{"joint": "Q2 admit", "result": "refused", "read": "", "check": "preview is not an answer",
                                                "detail": "use synthetic_preview() for proposed definitions"}]}
        out["status"] = "refused: previews use synthetic_preview()"
        return _finish(conn, out, record)
    if "nested" in req:
        if "offset" in req:
            why = "nested with period offset requires independent grouping of both periods"
            return _finish(conn, {"request": req, "status": "refused: " + why,
                                  "steps": [{"joint": "Q2 admit", "result": "refused", "read": "",
                                             "check": "nested period comparison", "detail": why}]}, record)
        if _gate_only or _allow_proposed or _witness:
            return _finish(conn, {"request": req, "steps": [], "status": "refused: nested answers are live only"}, record)
        return _nested(conn, req, record)
    if _inner:
        req["_inner"] = True
    if _witness:
        req["_witness"] = True   # internal only: set by the witness runner, never read from a caller's request
    out = {"request": {k2: v for k2, v in req.items() if not k2.startswith("_")}, "steps": steps}
    if _witness:
        out["witness_run"] = True

    def step(joint, result, detail, read="", check=""):
        steps.append({"joint": joint, "result": result, "detail": detail, "read": read, "check": check})

    def stop(status):
        out["status"] = status
        return _finish(conn, out, record)

    # Q1 resolve: unapproved fields and fields with no sensitivity never resolve in governed queries (deny by default).
    # Measures resolve and pass audience/approval first so ratio existence never leaks before the audience check.
    resolved, notes = {}, []

    def _sens_ok(h):   # the field gate's own readings (NB63 round 3), never the pivot's sensitivity
        sens = _field_sensitivity(conn, h)
        if sens is None or AUDIENCE[sens] > AUDIENCE[req["audience"]]:
            return False
        # C100-02 (Antigravity): a parent level reads its group_of fields' dimension values; each passes the gate too
        # (field() walks the whole chain, loops cut, so each link is checked on its own gate only)
        # PR136-R2-02: and every link it ever held (_chain_readable), so plan and the listing agree
        return all(_field_sensitivity(conn, x) is not None and AUDIENCE[_field_sensitivity(conn, x)] <= AUDIENCE[req["audience"]]
                   for x in (field(conn, h) or {}).get("_chain") or []) and _chain_readable(conn, "field:" + h, req["audience"])

    def _resolve_one(name):
        allh = _resolve(conn, name)
        infos = {h: field(conn, h) for h in allh}
        hits = [h for h in allh if infos[h] and infos[h]["approval"] == "approved" and _sens_ok(h)]
        if not hits and _allow_proposed:
            hits = [h for h in allh if infos[h] and _sens_ok(h)]
        if allh and not hits:
            # C100-08d (Antigravity): an approved field the audience can't read never changes what it's told about one it can
            appr_any = [h for h in allh if infos[h] and infos[h]["approval"] == "approved" and _sens_ok(h)]
            prop_ok = [h for h in allh if infos[h] and infos[h]["approval"] != "approved" and _sens_ok(h)]
            pool = appr_any or allh
            gate_sens = {h: _field_sensitivity(conn, h) for h in pool if infos[h]}
            has_over_aud = any(x is not None and AUDIENCE[x] > AUDIENCE[req["audience"]] for x in gate_sens.values())
            has_no_sens = any(x is None for x in gate_sens.values())
            if prop_ok and not appr_any:
                step("Q2 admit", "refused", "'%s' is %s; only a labelled synthetic preview may use it"
                     % (name, infos[prop_ok[0]]["approval"]), "sem_fields", "approved meaning")
                return None, "refused: unapproved definition"
            if has_no_sens and not has_over_aud:
                step("Q1b audience", "refused", "'%s' has no sensitivity: deny by default" % name, "sem_fields", "spec 4.3")
                return None, "refused: unresolved sensitivity"
            step("Q1 resolve", "refused", _placeholder("field:" + name, req["audience"]), "sem_fields", "audience before diagnostics")
            return None, "refused: audience"
        if not hits and AUDIENCE[req["audience"]] < max(AUDIENCE.values()):
            # NB63 round 8, R7-B1: a name no field answers to reads exactly as one the audience can't read; only the widest
            # audience, which reads every field, is told a name is unknown
            step("Q1 resolve", "refused", _placeholder("field:" + name, req["audience"]), "sem_fields", "audience before diagnostics")
            return None, "refused: audience"
        if len(hits) != 1:
            step("Q1 resolve", "held" if hits else "refused",
                 "'%s' matches %s" % (name, " and ".join(hits) if hits else "no field"), "sem_fields", "one name, one field (C8)")
            out["choices"] = hits
            return None, ("held: ambiguous name" if hits else "refused: unknown name")
        return hits[0], None

    for name in req["measures"]:
        hit, err = _resolve_one(name)
        if err:
            return stop(err)
        resolved[name] = hit
    resolved_measures = [resolved[m] for m in req["measures"]]
    if "offset" not in req and any((field(conn, m) or {}).get("aggregation") == "ratio" for m in resolved_measures):
        if _gate_only or _allow_proposed or _witness or _inner or "window" in req:
            step("Q2 admit", "refused", "a stitched ratio is answered live only, never previewed or witnessed", "", "stitched ratios")
            return stop("refused: stitched ratios are answered live only")
        return stitch(conn, req, record, _ratio_id=resolved_measures[0])

    extra_names = []
    if isinstance(req.get("window"), dict):
        win = req["window"] = dict(req["window"])
        if isinstance(win.get("order"), str):
            extra_names.append(win["order"])
        if isinstance(win.get("partition"), list):
            extra_names += [d for d in win["partition"] if isinstance(d, str)]
    if isinstance(req.get("offset"), dict) and isinstance(req["offset"].get("field"), str):
        req["offset"] = dict(req["offset"])
        extra_names.append(req["offset"]["field"])
    for name in req["dimensions"] + list(req["filters"]) + extra_names:
        if name in resolved:
            continue
        hit, err = _resolve_one(name)
        if err:
            return stop(err)
        resolved[name] = hit
    if isinstance(req.get("window"), dict):
        win = req["window"]
        if isinstance(win.get("order"), str):
            win["order"] = resolved[win["order"]]
        if isinstance(win.get("partition"), list):
            win["partition"] = [resolved[d] if isinstance(d, str) else d for d in win["partition"]]
    if isinstance(req.get("offset"), dict) and isinstance(req["offset"].get("field"), str):
        req["offset"]["field"] = resolved[req["offset"]["field"]]
    # Duplicate resolved measures otherwise re-run cents->money scaling per entry (100x under-reporting);
    # duplicate resolved dimensions bypass multi-dimension shape checks and emit duplicate SQL aliases.
    dup = _duplicate_alias(req["measures"], resolved)
    if dup:
        step("Q1 resolve", "held", _dup_detail(dup, "measure"), "sem_fields", "one measure per field")
        return stop("held: duplicate measure")
    if not _inner:
        dup = _duplicate_alias(req["dimensions"], resolved)
        if dup:
            step("Q1 resolve", "held", _dup_detail(dup, "dimension"), "sem_fields", "one dimension per field")
            return stop("held: duplicate dimension")
    req["measures"] = resolved_measures
    req["dimensions"] = [resolved[d] for d in req["dimensions"]]
    if _gate_only:
        out["_resolved_measures"] = list(req["measures"])
        out["_resolved_dimensions"] = list(req["dimensions"])
    # A field key and its display label can otherwise overwrite each other before Q2 validation.
    filter_names = {}
    for name in req["filters"]:
        target = resolved[name]
        if target in filter_names:
            step("Q1 resolve", "held", "'%s' and '%s' filter the same field. Use one filter per field." %
                 tuple(sorted((filter_names[target], name))), "sem_fields", "one filter per field")
            return stop("held: duplicate filter")
        filter_names[target] = name
    req["filters"] = {target: req["filters"][name] for target, name in filter_names.items()}
    fields = {n: field(conn, n) for n in req["measures"] + req["dimensions"] + list(req["filters"])}
    out["fields"] = sorted(fields)
    step("Q1 resolve", "pass", ", ".join(sorted(fields)), "sem_fields", "one name, one field (C8)")
    # Q1c mart: a data mart is rows (subject, published fields, its surfaces, a scope key set); a question asked in a
    # mart stays inside it: a field it doesn't publish is refused, never answered from the wider layer
    mart_rows, mine_ks = None, None
    if req.get("mart"):
        mart_rows = mart(conn, req["mart"], req.get("known_at"))
        if not mart_rows or _mart_denied(conn, mart_rows, req["audience"], req.get("known_at")):
            # NB63 round 8, R7-B1: a mart the audience can't read reads exactly as a missing one (the kind is the caller's own)
            step("Q1c mart", "refused", "no approved mart: %s" % _placeholder("mart:x", req["audience"]), "mart rows", "a mart is approved rows")
            return stop("refused: unknown mart")
        outside = sorted(set(fields) - set(mart_rows["fields"]))
        if outside:
            step("Q1c mart", "refused", "%s publishes %s; not %s" % (req["mart"], ", ".join(
                _names(conn, "field:", mart_rows["fields"], req["audience"])), ", ".join(outside)),
                 "mart rows", "a mart answers inside its subject")
            return stop("refused: outside the mart")
        if mart_rows["scope"] and not mart_rows["scope_kind"]:
            step("Q1c mart", "refused", "%s has a scope without mart_scope_kind" % req["mart"],
                 "mart rows", "a mart scope names its entity kind")
            return stop("refused: mart scope missing kind")
        if mart_rows["scope"] and req.get("keyset") and req["keyset"]["kind"] != mart_rows["scope_kind"]:
            step("Q1c mart", "refused", "the mart is scoped on %s keys; this key set is on %s" % (mart_rows["scope_kind"],
                 req["keyset"]["kind"]), "mart rows", "one key kind per question")
            return stop("refused: key set and mart scope on different kinds")
        if req.get("keyset") and req["keyset"].get("expr"):
            # Round A (Antigravity) + C08: evaluate the caller's key set at known_at/valid_on before adding mart scope;
            # every data attribute must be a published (entity_kind, source_attr), every via() hop must stay on unique
            # paths between published kinds, and unreadable/invalid key sets fail closed here.
            mine_ks = keyset(conn, req["keyset"]["expr"], req["keyset"]["kind"],
                             known_at=known_at, audience=req["audience"], valid_on=req["keyset"].get("valid_on"))
            if mine_ks["status"] != "ok":
                step("Q1c mart", "refused", mine_ks["status"], "store", "a mart's key sets stay inside its subject")
                return stop("refused: key set (%s)" % mine_ks["status"])
            pub_pairs, hop_pairs, mart_kinds = _mart_attrs(conn, mart_rows, req["audience"])
            unpublished = sorted(
                {"%s.%s" % p for p in set(mine_ks["data_pairs"]) - pub_pairs}
                | {"%s.%s" % p for p in set(mine_ks["hop_pairs"]) - (pub_pairs | hop_pairs)}
                | {"kind:%s" % tk for tk in set(mine_ks["via_targets"]) - mart_kinds}
            )
            if unpublished:
                step("Q1c mart", "refused", "the key set reads %s, which %s doesn't publish" % (", ".join(unpublished), req["mart"]),
                     "mart rows", "a mart's key sets stay inside its subject")
                return stop("refused: outside the mart")
        if mart_rows["scope"]:
            scope_ks = keyset(conn, mart_rows["scope"], mart_rows["scope_kind"], known_at=known_at, audience=req["audience"])
            if scope_ks["status"] != "ok":
                # NB63 round 7, R6-B1: the scope's own status names what the scope reads (its flag). A mart that publishes a
                # field the audience can't list hides it (the placeholder); otherwise the diagnostic stays (a flag to refresh),
                # and every name in it passes the output pass
                step("Q1c mart", "refused", "%s scope is not readable by '%s'" % (_named(conn, mart_rows["entity"], req["audience"]),
                     req["audience"]), "mart rows", "audience before diagnostics")
                return stop("refused: audience" if ("audience is" in scope_ks["status"] or "deny by default" in scope_ks["status"])
                            else "refused: key set (%s)" % _named(conn, ["field:" + x for x in mart_rows["fields"]], req["audience"],
                                                                  scope_ks["status"]))
            mine = req.get("keyset") or {}
            req["keyset"] = dict(mine, kind=mart_rows["scope_kind"], expr="(%s) and (%s)" % (mart_rows["scope"], mine["expr"])
                                 if mine.get("expr") else mart_rows["scope"])
        out["mart"] = _mart_out(conn, mart_rows, req["audience"])
        step("Q1c mart", "pass", "%s (%s)%s" % (_named(conn, mart_rows["entity"], req["audience"]),
                                                _named(conn, mart_rows["entity"], req["audience"], mart_rows["subject"]),
                                                ", scoped by " + _named(conn, mart_rows["entity"], req["audience"], mart_rows["scope"])
                                                if mart_rows["scope"] else ""), "mart rows", "a mart answers inside its subject")
    # Q1b audience: before Q2 to Q5 say anything about definitions, paths or pairings (Codex 928)
    for n, f in fields.items():
        if _field_sensitivity(conn, n) is None:
            step("Q1b audience", "refused", "%s has no sensitivity: deny by default" % n, "sem_fields", "spec 4.3")
            return stop("refused: unresolved sensitivity")
    step("Q1b audience", "pass", "every field readable by '%s'" % req["audience"], "sem_fields", "audience before diagnostics")
    # Q2 admit
    if not req["measures"]:
        step("Q2 admit", "refused", "a question needs at least one measure", "sem_fields", "measure required")
        return stop("refused: no measure")
    for n, f in fields.items():
        if f["approval"] != "approved" and not _allow_proposed:
            step("Q2 admit", "refused", "%s is %s; only a labelled synthetic preview may use it" % (n, f["approval"]), "sem_fields", "approved meaning")
            return stop("refused: unapproved definition")
        if not f["meaning"]:
            step("Q2 admit", "refused", "%s has no meaning" % n, "dictionary", "approved meaning")
            return stop("refused: no meaning")
        if f["role"] == "measure" and not (f["grain"] and f["period_anchor"] and f["additivity"] and f["entity_kind"]):
            step("Q2 admit", "refused", "measure %s needs grain, period anchor, additivity and entity kind" % n, "dictionary", "spec 5")
            return stop("refused: incomplete measure")
        if f.get("_chain_problem"):
            step("Q2 admit", "refused", _named(conn, ["field:" + x for x in [n] + f["_chain"]], req["audience"], f["_chain_problem"]),
                 "sem_fields", "group_of chain")
            return stop("refused: broken group_of chain")
        if f["role"] != "measure" and n in req["measures"]:
            step("Q2 admit", "refused", "%s is a %s, not a measure" % (n, f["role"]), "sem_fields", "role")
            return stop("refused: not a measure")
        if f["role"] == "measure" and n in req["dimensions"]:
            step("Q2 admit", "refused", "%s is a measure, not a dimension" % n, "sem_fields", "role")
            return stop("refused: measure cannot be a dimension")
    measure_kinds = sorted({fields[m]["entity_kind"] for m in req["measures"]})
    if len(measure_kinds) > 1:
        step("Q2 admit", "refused", "measures span multiple entity kinds (%s); ask separately for each kind, or use stitch() for a ratio"
             % ", ".join(measure_kinds), "sem_fields", "one fact kind per aggregate")
        return stop("refused: measures span multiple entity kinds")
    try:
        req["_predicates"] = [_answer_filter(fields[n], v) for n, v in req["filters"].items()]
    except (ValueError, OverflowError):
        step("Q2 answer filters", "refused", "invalid operator, type or bounds", "filters", "typed operands")
        return stop("refused: invalid answer filter")
    if any(isinstance(v, dict) for v in req["filters"].values()):
        req["_typed_filters"] = True
        step("Q2 answer filters", "pass", ", ".join(n + " " + pred[0] for n, pred in
             zip(req["filters"], req["_predicates"])), "filters", "typed operands")
    stats = [fields[m] for m in req["measures"] if fields[m]["aggregation"] in FACT_STATS and not fields[m].get("locality")]
    for stat in stats:
        source = k._term(conn, stat["source_attr"])
        if (not source or source["approval"] != "approved" or source["type"] not in ("decimal", "integer")
                or stat["datatype"] not in ("decimal", "integer") or stat["additivity"] != "non_additive"
                or any(fields[m]["entity_kind"] != stat["entity_kind"] or fields[m]["source_attr"].startswith("@")
                       for m in req["measures"])):
            step("Q2 M4", "refused", "needs non-additive numeric statistics at one fact grain")
            return stop("refused: invalid fact statistic")
        step("Q2 M4", "pass", "%s of recorded %s at %s" % (stat["aggregation"], _named(conn, "term:" + stat["source_attr"], req["audience"],
                                                                                    stat["source_attr"]), stat["grain"]))
    req["_stats"] = bool(stats)
    m0 = fields[req["measures"][0]]
    for n, f in fields.items():
        if (f["source_attr"] or "").startswith("@") and not ((m0["source_attr"] or "").startswith("@") and f["entity_kind"] == m0["entity_kind"]):
            step("Q2 admit", "refused", "%s is a calendar key of the %s time series; %s isn't a time-series measure of that kind"
                 % (n, f["entity_kind"], _named(conn, "field:" + m0["field"], req["audience"], m0["field"])), "sem_fields",
                 "series keys need a series measure")
            return stop("refused: series key without a series measure")
    pct_measures = [n for n in req["measures"] if fields[n]["aggregation"] == "percentile"]
    if pct_measures:
        for n in pct_measures:
            f = fields[n]
            p_raw = f.get("percentile_of")
            try:
                p_val = float(p_raw) if p_raw is not None else float("nan")
            except ValueError:
                p_val = float("nan")
            if f["additivity"] != "non_additive":
                step("Q2 percentile", "refused", "%s must be non_additive, not %s" % (n, f["additivity"]), "sem_fields", "non-additive")
                return stop("refused: percentile must be non-additive")
            src_type = _source_type(conn, f["source_attr"])
            if f["datatype"] not in ("decimal", "integer") or src_type not in ("decimal", "integer"):
                step("Q2 percentile", "refused", "%s (%s) reading %s (%s): percentile needs a numeric type" % (
                     n, f["datatype"], _named(conn, "term:" + f["source_attr"], req["audience"], f["source_attr"]), src_type), "dictionary", "numeric type")
                return stop("refused: percentile needs numeric type")
            if not (p_val == p_val and 0.0 < p_val < 100.0):
                step("Q2 percentile", "refused", "%s needs percentile_of strictly between 0 and 100 (got %r)" % (n, p_raw),
                     "sem_fields", "percentile_of")
                return stop("refused: invalid percentile_of")
        for n in req["measures"]:
            if fields[n]["aggregation"] == "sum":
                f = fields[n]
                src_type = _source_type(conn, f["source_attr"])
                if f["datatype"] not in ("decimal", "integer") or src_type not in ("decimal", "integer"):
                    step("Q2 percentile", "refused", "%s (%s) reading %s (%s): sum needs a numeric type" % (
                         n, f["datatype"], _named(conn, "term:" + f["source_attr"], req["audience"], f["source_attr"]), src_type), "dictionary", "numeric type")
                    return stop("refused: percentile needs numeric type")
        step("Q2 percentile", "pass", ", ".join("%s (p%s)" % (n, fields[n]["percentile_of"]) for n in pct_measures),
             "sem_fields", "non-additive fact-grain percentile")
    if "window" in req and not _window_ok(req, fields):
        step("Q2 window", "refused", "need monthly order, exact partitions and additive sums", "window", "frame")
        return stop("refused: invalid window")
    semi_measures = [n for n in req["measures"] if fields[n]["additivity"] == "semi_additive"]
    if semi_measures:
        for n in semi_measures:
            f = fields[n]
            if f.get("period_rule") not in ("last", "first", "avg"):
                step("Q2 semi-additive", "refused",
                     "%s is semi_additive without a valid period_rule (last, first, avg); summing a balance across time is refused" % n,
                     "sem_fields", "period_rule")
                return stop("refused: semi-additive measure needs period_rule")
            if f["aggregation"] not in ("sum", "count_distinct"):
                step("Q2 semi-additive", "refused", "%s uses %s; semi-additive supports sum or count_distinct" % (n, f["aggregation"]),
                     "sem_fields", "semi-additive aggregation")
                return stop("refused: unsupported semi-additive aggregation")
            if (f["source_attr"] or "").startswith("@"):
                step("Q2 semi-additive", "refused", "%s is a time-series measure; semi-additive needs a fact period_anchor date" % n,
                     "sem_fields", "period_anchor")
                return stop("refused: semi-additive needs period_anchor")
            if f["aggregation"] == "sum":
                src_type = _source_type(conn, f["source_attr"])
                if f["datatype"] not in ("decimal", "integer") or src_type not in ("decimal", "integer"):
                    step("Q2 semi-additive", "refused", "%s (%s) reading %s (%s): sum needs a numeric type" % (
                         n, f["datatype"], _named(conn, "term:" + f["source_attr"], req["audience"], f["source_attr"]), src_type), "dictionary", "numeric type")
                    return stop("refused: semi-additive needs numeric type")
        for n in req["measures"]:
            if n not in semi_measures and fields[n]["aggregation"] == "sum":
                f = fields[n]
                src_type = _source_type(conn, f["source_attr"])
                if f["datatype"] not in ("decimal", "integer") or src_type not in ("decimal", "integer"):
                    step("Q2 semi-additive", "refused", "%s (%s) reading %s (%s): sum needs a numeric type" % (
                         n, f["datatype"], _named(conn, "term:" + f["source_attr"], req["audience"], f["source_attr"]), src_type), "dictionary", "numeric type")
                    return stop("refused: semi-additive needs numeric type")
        step("Q2 semi-additive", "pass", ", ".join("%s (%s on %s)" % (n, fields[n]["period_rule"], _named(
             conn, "term:%s" % fields[n]["period_anchor"], req["audience"], fields[n]["period_anchor"])) for n in semi_measures),
             "sem_fields", "sums across dimensions, picks within time")
    if pct_measures and semi_measures:
        step("Q2 semi-additive", "refused", "percentiles and semi-additive balances in one request are not combined yet",
             "sem_fields", "one non-additive rule per request")
        return stop("refused: percentile with semi-additive")
    if _inner:
        dims = req["dimensions"]
        if (len(set(dims)) != len(dims) or any(fields[d]["role"] != "dimension" for d in dims)
                or m0["aggregation"] != "sum" or m0["additivity"] != "additive"):
            step("Q2 inner grain", "refused", "need distinct dimensions and an additive sum", "nested", "grain")
            return stop("refused: invalid inner grain")
        out["inner_dimensions"], out["inner_measure"] = dims, req["measures"][0]
        step("Q2 inner grain", "pass", ", ".join(dims), "nested", "group before averaging")
    loc_measures = [n for n in req["measures"] if fields[n].get("locality")]
    if loc_measures:
        declared = _kinds_declared(conn)
        if len({fields[m]["entity_kind"] for m in req["measures"]}) != 1:
            step("Q2 locality", "refused", "all measures in a locality query must share one entity_kind", "sem_fields", "one fact kind")
            return stop("refused: mixed entity kinds with locality")
        for n in loc_measures:
            f = fields[n]
            loc = f["locality"]
            if loc not in declared:
                step("Q2 locality", "refused", "%s names locality '%s', which is not a declared entity kind" % (n, loc),
                     "sem_fields", "declared locality kind")
                return stop("refused: unknown locality kind")
            if loc != f["entity_kind"]:
                step("Q2 locality", "refused", "%s measures %s rows; locality '%s' must name the measure's entity kind" % (n, f["entity_kind"], loc),
                     "sem_fields", "locality matches entity_kind")
                return stop("refused: locality must match entity_kind")
            if f["additivity"] != "non_additive":
                step("Q2 locality", "refused", "%s has locality '%s' and must be non_additive (groups across one-to-many joins overlap)" % (n, loc),
                     "sem_fields", "non-additive locality")
                return stop("refused: locality measure must be non-additive")
            if f["aggregation"] not in ("sum", "avg", "count_distinct"):
                step("Q2 locality", "refused", "%s uses %s; locality supports sum, avg or count_distinct" % (n, f["aggregation"]),
                     "sem_fields", "locality aggregation")
                return stop("refused: unsupported locality aggregation")
            if f["aggregation"] in ("sum", "avg"):
                src_type = _source_type(conn, f["source_attr"])
                if f["datatype"] not in ("decimal", "integer") or src_type not in ("decimal", "integer"):
                    step("Q2 locality", "refused", "%s (%s) reading %s (%s): %s needs a numeric type" % (
                         n, f["datatype"], _named(conn, "term:" + f["source_attr"], req["audience"], f["source_attr"]), src_type,
                         f["aggregation"]),
                         "dictionary", "numeric type")
                    return stop("refused: locality numeric type")
        for n in req["measures"]:
            if n not in loc_measures and fields[n]["aggregation"] in ("sum", "avg"):
                f = fields[n]
                src_type = _source_type(conn, f["source_attr"])
                if f["datatype"] not in ("decimal", "integer") or src_type not in ("decimal", "integer"):
                    step("Q2 locality", "refused", "%s (%s) reading %s (%s): %s needs a numeric type" % (
                         n, f["datatype"], _named(conn, "term:" + f["source_attr"], req["audience"], f["source_attr"]), src_type,
                         f["aggregation"]),
                         "dictionary", "numeric type")
                    return stop("refused: locality numeric type")
        step("Q2 locality", "pass", ", ".join("%s over distinct %s" % (n, fields[n]["locality"]) for n in loc_measures),
             "sem_fields", "aggregate locality")
    if loc_measures and (pct_measures or semi_measures or "window" in req or _inner):
        step("Q2 locality", "refused", "aggregate locality is not combined with percentiles, semi-additive balances, windows or nesting yet",
             "sem_fields", "one non-additive rule per request")
        return stop("refused: locality with another non-additive rule")
    shape = req.get("shape", "table")
    if shape in ("tree", "flow"):
        m = fields[req["measures"][0]]
        if len(req["measures"]) != 1 or m["additivity"] != "additive":
            step("Q2 admit", "refused", "a %s needs one additive measure, because its widths must add up; %s is %s"
                 % (shape, _named(conn, "field:" + m["field"], req["audience"], m["field"]), m["additivity"]), "sem_fields", "additivity")
            return stop("refused: %s needs an additive measure" % shape)
        if len(req["dimensions"]) < 2:
            step("Q2 admit", "refused", "a %s needs at least two dimensions" % shape, "", "shape")
            return stop("refused: too few dimensions for %s" % shape)
        if shape == "tree":
            for parent, child in zip(req["dimensions"], req["dimensions"][1:]):
                if parent not in (fields[child]["hierarchy_parent"] or "").split("|"):
                    step("Q2 admit", "refused", "%s doesn't roll up to %s (no hierarchy_parent row)" % (child, parent), "sem_fields", "hierarchy")
                    return stop("refused: not a hierarchy")
                problem = nest_problem(fields[child], fields[parent])
                if problem:
                    step("Q2 admit", "refused", problem, "sem_fields", "hierarchy")
                    return stop("refused: levels don't nest")
    step("Q2 admit", "pass" if not _allow_proposed else "preview", "definitions complete and %s" %
         ("approved" if not _allow_proposed else "possibly proposed (synthetic preview only)"), "sem_fields, dictionary", "C3, spec 4.3")
    if "offset" in req:
        offset = req["offset"]
        cal = _field_id(offset.get("field")) if isinstance(offset, dict) else None
        lag = offset.get("lag_months") if isinstance(offset, dict) else None
        month = req["filters"].get(cal) if isinstance(cal, str) else None
        if (not isinstance(month, str) or not re.fullmatch(r"[0-9]{4}-(0[1-9]|1[0-2])", month)
                or set(offset) != {"field", "lag_months"} or type(lag) is not int or lag < 1
                or fields[cal]["role"] != "dimension" or fields[cal]["transform"] != "month"
                or fields[cal]["source_attr"] != m0["period_anchor"] or cal in req["dimensions"]
                or len(req["measures"]) != 1 or m0["aggregation"] not in ("sum", "count_distinct")
                or shape != "table" or "prior" in req["dimensions"] + req["measures"]
                or _gate_only or _witness or _allow_proposed or req.get("explore")):
            step("Q2 M7", "refused", "use one month filter on the anchor, a positive month lag and one live measure")
            return stop("refused: invalid period offset")
        year, zero_month = divmod(int(month[:4]) * 12 + int(month[5:]) - 1 - lag, 12)
        if year < 1:
            step("Q2 M7", "refused", "offset precedes the calendar")
            return stop("refused: invalid period offset")
        prior = "%04d-%02d" % (year, zero_month + 1)
        if req.get("force_surface") not in (None, "surface:tall"):
            step("Q7 M7", "refused", "no offset witness for this surface")
            return stop("refused: no eligible surface")
        # Restart before mart expansion so each child applies the original scope exactly once.
        child = dict(out["request"], measures=["field:" + m for m in req["measures"]],
                     dimensions=["field:" + d for d in req["dimensions"] + [cal]], force_surface="surface:tall")
        del child["offset"]
        parts = []
        for period in (month, prior):
            filters = {"field:" + f: v for f, v in req["filters"].items()}
            filters["field:" + cal] = period
            part = plan(conn, dict(child, filters=filters), record=record)
            step("M7 period", "pass" if part["status"] == "answered" else "refused",
                 "%s via %s: %s" % (period, part["receipt"], part["status"]))
            if part["status"] != "answered":
                return stop(part["status"])
            parts.append(part)
        dims, measure = req["dimensions"], m0["field"]
        now, before = [{tuple(row[d] for d in dims): row[measure] for row in part["rows"]} for part in parts]
        # A grouped empty month has no keys. Preserve the union, including prior-only groups.
        keys = sorted(set(now) | set(before), key=str) if dims else [()]
        rows = [{**dict(zip(dims, key)), measure: now.get(key), "prior": before.get(key)} for key in keys]
        # Definitions are current even for old cutoffs. Conservatively flag revisions since the earlier month.
        subjects = {"field:" + n for n in fields} | {"term:" + n for n in fields}
        subjects.update("term:" + f["source_attr"] for f in fields.values() if f["source_attr"])
        changed = any(conn.execute("SELECT 1 FROM store WHERE entity=? AND superseded_at >= ? LIMIT 1",
                                   (subject, prior + "-01")).fetchone() for subject in subjects)
        out["part_hashes"] = [part["versions"]["receipt_hash"] for part in parts]
        out.update(rows=rows, parts=parts, prior_period=prior, definition_changed=changed,
                   served_by=parts[0]["served_by"])
        for key in ("holds", "caveats"):   # reviewer note: a part's holds and caveats belong to the whole answer
            lifted = []
            for part in parts:
                for item in part.get(key) or []:
                    if item not in lifted:
                        lifted.append(item)
            if lifted:
                out[key] = lifted
        step("M7 stitch", "warning" if changed else "pass",
             "current definitions revised since " + prior if changed else "aligned by dimension values, missing periods blank")
        return stop("answered")
    # Q3 bind time
    rev_k, rev_now = data_revision(conn, known_at), data_revision(conn)
    step("Q3 bind time", "pass", "known at %s = data revision %d (now %d)" % (known_at, rev_k, rev_now), "store", "two clocks")
    # Q4 path
    kinds = {f["entity_kind"] for f in fields.values()}
    fact = fields[req["measures"][0]]["entity_kind"]
    if req.get("keyset"):
        kinds.add(req["keyset"]["kind"])   # a key set on another kind needs the same single, non-fanning path
    joins, paths = {}, {}
    for kind in sorted(kinds - {fact}):
        found = join_paths(conn, fact, kind)
        if len(found) != 1:
            step("Q4 path", "refused", "%d approved paths from %s to %s%s" % (len(found), fact, kind, ": " + "; ".join(
                " -> ".join("%s on %s" % (_named(conn, "kind:" + h["to"], req["audience"], h["to"]),
                                          _named(conn, "term:" + h["join_from"], req["audience"], h["join_from"])) for h in pth)
                for pth in found) if found else ""), "sem_edges", "exactly one path")
            return stop("refused: no single join path")
        if any(h["cardinality"] not in ("many_to_one", "one_to_one") for h in found[0]):
            bad = [h for h in found[0] if h["cardinality"] not in ("many_to_one", "one_to_one")][0]
            can_local = (all(fields[m].get("locality") == fact for m in req["measures"])
                         and all(h["cardinality"] in ("many_to_one", "one_to_one", "one_to_many") for h in found[0]))
            if not can_local:
                step("Q4 path", "refused", "%s to %s is %s: it would fan out the measure (declare a locality row to aggregate per distinct %s)" % (
                     _named(conn, "kind:" + bad["from"], req["audience"], bad["from"]), _named(conn, "kind:" + bad["to"], req["audience"],
                     bad["to"]), bad["cardinality"], fact), "sem_edges", "fan and chasm traps")
                return stop("refused: fan-out")
        paths[kind] = found[0]
        joins[kind] = found[0][0]["join_from"]   # the fact's own attribute that starts the path
    req["_paths"] = paths
    req["_kinds"] = kinds | {h["to"] for pth in paths.values() for h in pth}   # every kind a path passes through is read
    step("Q4 path", "pass", "; ".join("%s -> %s" % (fact, " -> ".join("%s on %s" % (
        _named(conn, "kind:" + h["to"], req["audience"], h["to"]), _named(conn, "term:" + h["join_from"], req["audience"], h["join_from"]))
        for h in pth)) for pth in paths.values()) or "one entity kind", "sem_edges", "fan and chasm traps")
    # Q5 pairings
    names = set(fields)
    for p in _rows(conn, "SELECT * FROM sem_pairings WHERE approval = 'approved'"):   # every approved rule applies (raw_in)
        # every approved rule applies; its text, and any field it names that the question didn't, show only where the
        # pairing edge itself is listable (NB63 round 4 for avoid_with; round 5, R4-B3, for needs)
        aud = req["audience"]
        if p["kind"] == "avoid_with" and p["from_field"] in names and p["to_field"] in names:
            step("Q5 pairings", "refused", "%s avoid_with %s: %s" % (_named(conn, "field:" + p["from_field"], aud, p["from_field"]),
                 _named(conn, "field:" + p["to_field"], aud, p["to_field"]), _named(conn, p["edge"], aud, p["reason"])),
                 "sem_pairings", "the field page's rule")
            out["refusal_reason"] = _named(conn, p["edge"], aud, p["reason"])
            return stop("refused: pairing")
        if p["kind"] == "needs" and p["from_field"] in names and p["to_field"] not in names:
            step("Q5 pairings", "refused", "%s needs %s: %s" % (_named(conn, "field:" + p["from_field"], aud, p["from_field"]),
                 _named(conn, p["edge"], aud, p["to_field"]), _named(conn, p["edge"], aud, p["reason"])),
                 "sem_pairings", "the field page's rule")
            return stop("refused: pairing")
    step("Q5 pairings", "pass", "no avoid_with or unmet needs", "sem_pairings", "the field page's rule")
    # Q5b key set: a Boolean filter evaluated on the tall side, carried into whichever surface answers
    if req.get("keyset"):
        ks = keyset(conn, req["keyset"]["expr"], req["keyset"]["kind"], known_at=known_at, audience=req["audience"],
                    valid_on=req["keyset"].get("valid_on"),
                    _use="tall" if loc_measures or _inner or semi_measures or req.get("_typed_filters") or stats or pct_measures or "window" in req or req.get("force_surface") == "surface:tall" else None)   # S0 is the reference all the way down
        if ks["status"] != "ok":
            step("Q5b key set", "refused", ks["status"], "store", "Boolean key filter")
            return stop("refused: key set (%s)" % ks["status"])
        kind = req["keyset"]["kind"]
        if ks.get("exploration") and not req.get("explore"):
            step("Q5b key set", "refused", "the key set reads proposed provenance: exploration only", "store", "governed universe")
            return stop("refused: key set is exploration only")
        req["_keyset"] = {"kind": kind, "table": ks["table"], "via": None if kind == fact else joins[kind]}
        shown = ks   # a mart's scope is folded in only for a mart the audience lists (NB63 round 8: any other is refused at Q1c)
        out["keyset"] = {k2: shown[k2] for k2 in ("kind", "expr", "count", "of", "atoms", "attrs", "flags", "flag_versions")}
        out["keyset"]["keys_hash"] = _keys_hash(conn, ks["table"])
        out["keyset"]["valid_on"] = req["keyset"].get("valid_on")
        # NB63 round 7, R6-B2: the key it is applied on is an attribute, named under the term gate
        out["keyset"]["applied_as"] = "keyset semi-join on %s" % ("the fact key" if kind == fact else _named(conn, "term:" + joins[kind],
                                                                                                              req["audience"], joins[kind]))
        step("Q5b key set", "pass", "%d %s keys match %s" % (ks["count"], kind, shown["expr"]) + _flag_detail(shown), "store (tall)", "Boolean key filter")
    if _witness:
        # Count resolved questions at the data revision they actually read. Presentation order,
        # empty routing options and different timestamps within one revision add no evidence.
        question = {key: req[key] for key in ("mart", "window", "offset") if req.get(key)}
        question.update(measures=sorted(req["measures"]), dimensions=sorted(req["dimensions"]),
                        filters=req["filters"], audience=req["audience"], data_revision=rev_k)
        if req.get("keyset"):
            # Equivalent expressions and dates can select exactly the same keys.
            question["keyset"] = {k: out["keyset"][k] for k in ("kind", "keys_hash")}
        out["_witness_question"] = _receipt_hash(question)
    # Q6 filter: settled at Q1b, before any field was described, path drawn or key counted
    step("Q6 filter", "pass", "every field readable by '%s' (checked at Q1b)" % req["audience"], "sem_fields", "audience before surface")
    if _gate_only:
        out["resolved"] = resolved
        return stop("gate passed (no surface chosen, nothing read)")
    # Q7 choose surface
    need_attrs = ({f["source_attr"] for f in fields.values()} | {h["join_from"] for pth in paths.values() for h in pth}
                  | {fields[req["measures"][0]]["period_anchor"]})
    need_attrs = {a for a in need_attrs if a and not a.startswith("@")}   # '@' sources are calendar keys, not attributes
    alts = []
    for s in _rows(conn, "SELECT * FROM sem_surfaces"):
        if not _listable(conn, s["entity"], req["audience"]):   # NB63 round 8, R7-B7: never weighed, never listed, never chosen
            continue
        why = _eligible(conn, s, req, fields, rev_k, rev_now, need_attrs)
        alts.append({"surface": s["entity"], "tier": s["tier"], "form": s["form"], "eligible": why is None,
                     "reason": why or "eligible", "cost": COST[s["form"]]})
    forced = req.get("force_surface")
    if mart_rows:   # a mart answers only from its own surfaces
        for a in alts:
            if a["eligible"] and a["surface"] not in mart_rows["surfaces"]:
                a["eligible"], a["reason"] = False, "not one of %s's surfaces" % _named(conn, mart_rows["entity"], req["audience"])
    pool = [a for a in alts if a["eligible"] and (not forced or a["surface"] == forced)]
    if not pool:
        step("Q7 choose surface", "refused", "no eligible surface" + (" (forced %s)" % forced if forced else ""), "sem_surfaces", "coverage")
        out["alternatives"] = alts
        return stop("refused: no eligible surface")
    best = min(pool, key=lambda a: a["cost"])
    s = _rows(conn, "SELECT * FROM sem_surfaces WHERE entity = ?", (best["surface"],))[0]
    out["served_by"] = {"surface": _named(conn, s["entity"], req["audience"]), "tier": s["tier"], "form": s["form"], "built_at": s["built_at"],
                        "keyset": out["keyset"]["applied_as"] if req.get("_keyset") else None,
                        "why": "cheapest eligible surface" + (" (forced)" if forced else ""),
                        "label": "exploration (unvalidated)" if s["form"] == "intake" else "governed",
                        "witness": _witness_note(s)}
    out["alternatives"] = [a for a in alts if a["surface"] != s["entity"]]
    step("Q7 choose surface", "pass", "%s (%s)" % (_named(conn, s["entity"], req["audience"]), s["form"]), "sem_surfaces",
         "coverage contract, computed")
    # Q8 compile and run
    # NB63 round 11, Antigravity R10-B4: an anchor the request names is read by the compiler when it exists, so below the
    # widest audience one the audience can't list, missing or restricted, is one refusal before anything is compiled
    if req.get("anchor") and AUDIENCE[req["audience"]] < max(AUDIENCE.values()) and not _listable(conn, "term:%s" % req["anchor"], req["audience"]):
        step("Q8 compile and run", "refused", "the anchor asked is %s" % _placeholder("term:x", req["audience"]), "sem_fields", "deny by default")
        return stop("refused: audience")
    unsafe = _unsafe_names(s, req, fields, joins)
    if unsafe:   # every stored name spliced into SQL must be a plain identifier (blind review run 2, finding 12)
        # SIB-07 on PR 87: below the widest audience the names aren't quoted (one can be a restricted period_anchor)
        widest = AUDIENCE[req["audience"]] >= max(AUDIENCE.values())
        step("Q8 compile and run", "refused", "not a plain identifier, so it can't be spliced into SQL%s" % (
             ": " + ", ".join(repr(x) for x in unsafe[:3]) if widest else ""), "sem_fields, sem_surfaces", "names are identifiers, never code")
        return stop("refused: unsafe name in the semantic rows")
    try:
        sql, args = _compile(conn, s, req, fields, joins, known_at)
    except _AmbiguousAnchor as exc:
        step("Q8 compile and run", "refused", exc.named(conn, req["audience"]), "sem_fields", "unambiguous intermediate date anchor")
        return stop("refused: ambiguous date anchor")
    except _ConflictingLink as exc:
        step("Q8 compile and run", "refused", exc.named(conn, req["audience"]), "store", "single-owner reverse link")
        return stop("refused: conflicting single-owner reverse link")
    # NB63 round 10, R9-B2: below the widest audience, a question whose SQL reads an attribute the audience can't list is
    # answered only when the question's own fields define it: a field's source, a measure's period anchor or time-series
    # attribute (each follows the field's gate: the source_attr divergence row of audience-gaps.csv, which t36 holds), or
    # a key its path joins on (Q4, by design); its SQL is then not shown. Anything else the compiler reaches (a locality
    # child's date anchor on another kind) would answer from an attribute no field asked gives the audience: refused,
    # naming none of it. Round 11 (R10-B1): what the SQL reads is the list the compiler recorded as it wrote it (_SQL.refs),
    # never a name read back from its text.
    unlisted = {e.split(":", 1)[1] for e in _sql_closed(conn, sql, req["audience"])}
    given = (set(need_attrs) | {fields[m]["period_anchor"] for m in req["measures"]}
             | ({(_series(conn, fact) or {}).get("on")} if any((fields[m]["source_attr"] or "").startswith("@") for m in req["measures"]) else set())
             | ({req["_keyset"]["via"]} if req.get("_keyset") and req["_keyset"]["via"] else set()))
    if unlisted - given and AUDIENCE[req["audience"]] < max(AUDIENCE.values()):
        step("Q8 compile and run", "refused", "the question reads %s, which no field it asked gives '%s'" % (
             _placeholder("term:x", req["audience"]), req["audience"]), "sem_fields", "deny by default")
        return stop("refused: audience")
    conn.create_aggregate("decimal_avg", 1, _DecimalAvg)
    conn.create_aggregate("decimal_sum", 1, _DecimalSum)
    cur = conn.execute(sql, args)
    names_out = [d[0] for d in cur.description]
    raw_rows = [dict(zip(names_out, r)) for r in cur.fetchall()]
    if any([r.pop("_conflict", None) for r in raw_rows]):   # a list: every row loses the flag column
        step("Q8 compile and run", "refused", "a measure has two values valid on its anchor day", s["sql_object"], "one value per fact")
        return stop("refused: conflicting measure values")
    for row in raw_rows:
        for dim in req["dimensions"]:
            row[dim] = _dimension_label(row[dim])
    if pct_measures:
        from decimal import InvalidOperation
        try:
            rows = _compute_percentiles(raw_rows, req["dimensions"], req["measures"], fields)
        except (ValueError, InvalidOperation) as exc:
            step("Q8 percentile", "refused", "non-numeric source value in percentile: %s" % exc, s["sql_object"], "numeric values")
            return stop("refused: non-numeric value")
        step("Q8 percentile", "pass", "continuous percentile (R-7) over %d fact rows (%s)" % (
             len(raw_rows), ", ".join("%s=p%s" % (m, fields[m]["percentile_of"]) for m in pct_measures)),
             s["sql_object"], "non-additive percentile at fact grain")
    elif semi_measures:
        try:
            rows = _compute_semi_additive(raw_rows, req["dimensions"], req["measures"], fields)
        except _BadAnchorDate as exc:
            step("Q8 semi-additive", "refused", str(exc), s["sql_object"], "recorded period_anchor dates")
            return stop("refused: invalid period_anchor date")
        except (ValueError, ArithmeticError) as exc:
            step("Q8 semi-additive", "refused", "non-numeric source value in semi-additive sum: %s" % exc, s["sql_object"], "numeric values")
            return stop("refused: non-numeric value")
        step("Q8 semi-additive", "pass", ", ".join("%s (%s on %s)" % (m, fields[m]["period_rule"], _named(
             conn, "term:%s" % fields[m]["period_anchor"], req["audience"], fields[m]["period_anchor"])) for m in semi_measures),
             s["sql_object"], "sums across dimensions, picks within time")
    elif loc_measures:
        from decimal import InvalidOperation
        try:
            rows = _compute_locality(raw_rows, req["dimensions"], req["measures"], fields)
        except InvalidOperation as exc:
            step("Q8 locality", "refused", "non-numeric source value in locality: %s" % exc, s["sql_object"], "numeric values")
            return stop("refused: non-numeric value")
        except ValueError as exc:
            step("Q8 locality", "refused", str(exc), s["sql_object"], "distinct locality values")
            return stop("refused: conflicting locality values")
        step("Q8 locality", "pass", "distinct %s (%s)" % (fact, ", ".join("%s=%s" % (m, fields[m]["aggregation"]) for m in loc_measures)),
             s["sql_object"], "aggregate locality")
    else:
        rows = raw_rows
        for row in rows:
            for m in req["measures"]:
                if fields[m]["aggregation"] in ("sum", "avg") and row[m] is not None:
                    row[m] = Decimal(row[m])
    if "window" in req:
        try:
            rows = _monthly_window(rows, req["window"], req["measures"])
        except ValueError:
            step("Q8 window", "refused", "missing or invalid calendar month", "S0", "monthly order")
            return stop("refused: unordered period")
        step("Q8 window", "pass", json.dumps(req["window"], sort_keys=True), "S0", "blank gaps occupy periods")
    # NB63 round 8: the SQL is shown only where the audience may list everything it reads; round 11 (R10-B1) reads that
    # from the compiler's own references (_sql_shown), as the output pass does at every `sql` position
    out["rows"], out["sql"] = rows, _sql_shown(conn, sql, req["audience"])
    if shape in ("tree", "flow"):
        out["graph"] = _graph(rows, req["dimensions"], req["measures"][0], shape, fields[req["measures"][0]]["unit"])
        if out["graph"].get("conflicts"):
            step("Q8 compile and run", "held", "tree conflicts: %s" % out["graph"]["conflicts"][:3], "", "each child has one parent")
            return stop("held: hierarchy conflict")
    if not (_inner or _unrounded):
        for row in rows:
            for m in req["measures"]:
                if isinstance(row[m], Decimal):
                    row[m] = _output(row[m], fields[m]["unit"])
    step("Q8 compile and run", "pass", "%d rows from %s" % (len(rows), _named(conn, s["entity"], req["audience"], s["sql_object"])),
         s["sql_object"], "typed operators only")   # the table a listable surface owns
    # C97R2-08 (Antigravity): holds are matched by (kind, attribute), never by attribute alone: member.tier_code's holds
    # aren't claim.tier_code's. Each kind is gated on its own, then shown per (attribute, code) as before
    merged = {}
    for kk in sorted(kinds or ()):
        attrs = {f["source_attr"] for f in fields.values() if f.get("entity_kind") == kk}
        for h in _gated(conn, "hold_counts", req["audience"], known_at=known_at, kinds=[kk]):
            if h["attr"] in attrs:
                merged[(h["attr"], h["code"])] = merged.get((h["attr"], h["code"]), 0) + h["n"]
    hc = [{"attr": a, "code": c, "n": n} for (a, c), n in sorted(merged.items())]
    out["holds"] = hc
    out["holds_scope"] = ("open holds on %s for the fields asked, as known at the cutoff; not yet narrowed to filters, key sets "
                          "or validity windows, so treat the held slice as possibly wider than this question" % ", ".join(sorted(kinds)))
    caveats = _gated(conn, "sem_context", req["audience"], "SELECT note, subject, kind, text FROM sem_context WHERE approval='approved'"
                     " AND kind IN ('caveat','breaks') AND subject IN (%s)" % ",".join("?" * len(fields)), ["field:" + n for n in fields])
    out["caveats"] = [{c: x[c] for c in ("subject", "kind", "text")} for x in caveats]
    return stop("answered")


def _graph(rows, dims, measure, shape, unit=None):
    """Nodes and weighted edges from the same governed rows: a flow (Sankey) links each dimension to the next; a tree
    also checks each child value has exactly one parent value."""
    nodes, edges, parents, no_result = {}, {}, {}, 0
    for r in rows:
        w = r[measure]
        for i in range(1, len(dims)):  # the hierarchy is a fact about the members, whatever the measure says
            parents.setdefault("%s=%s" % (dims[i], r[dims[i]]), set()).add("%s=%s" % (dims[i - 1], r[dims[i - 1]]))
        if w is None:  # no eligible result: left out of the shape and counted, never drawn as a zero-weight flow
            no_result += 1
            continue
        for i, d in enumerate(dims):
            nid = "%s=%s" % (d, r[d])
            n = nodes.setdefault(nid, {"id": nid, "field": d, "value": r[d], "level": i, "weight": 0})
            n["weight"] = _decimal_add(n["weight"], w)
            if i:
                pid = "%s=%s" % (dims[i - 1], r[dims[i - 1]])
                e = edges.setdefault((pid, nid), {"source": pid, "target": nid, "weight": 0})
                e["weight"] = _decimal_add(e["weight"], w)
    for collection in (nodes, edges):
        for item in collection.values():
            item["weight"] = _output(item["weight"], unit)
    out = {"shape": shape, "nodes": list(nodes.values()), "edges": list(edges.values()), "no_eligible_result": no_result}
    if shape == "tree":
        out["conflicts"] = sorted("%s has parents %s" % (n, sorted(p)) for n, p in parents.items() if len(p) > 1)
    return out


@_audience_output
def model_graph(conn, audience="restricted"):
    """The semantic model itself as a graph for the interface: fields, folders and entity kinds as nodes; folder
    membership, joins, pairings, hierarchies and role-play as edges. Built from relationship rows, never by hand. A
    field the audience can't list is left out, with every edge that names it (NB63 round 3); every row comes through
    _gated(), so an edge is drawn only when its own gate passes too (NB63 round 4)."""
    nodes, edges, seen = {}, [], {}

    def ok(entity):
        if entity not in seen:
            seen[entity] = _listable(conn, entity, audience)
        return seen[entity]
    for f in _gated(conn, "sem_fields", audience, "SELECT field, field_entity, label, role, entity_kind, approval FROM sem_fields"):
        nodes["field:" + f["field"]] = {"id": "field:" + f["field"], "type": "field", "label": f["label"], "role": f["role"],
                                        "group": f["entity_kind"], "approval": f["approval"]}
        nodes.setdefault("kind:" + f["entity_kind"], {"id": "kind:" + f["entity_kind"], "type": "entity_kind", "label": f["entity_kind"]})
        edges.append({"source": "kind:" + f["entity_kind"], "target": "field:" + f["field"], "kind": "has_field"})
    for p in _gated(conn, "sem_display_paths", audience, "SELECT edge, field, path FROM sem_display_paths"):
        parts = p["path"].split("/")
        for i in range(len(parts)):
            fid = "folder:" + "/".join(parts[:i + 1])
            nodes.setdefault(fid, {"id": fid, "type": "folder", "label": parts[i]})
            if i:
                e = {"source": "folder:" + "/".join(parts[:i]), "target": fid, "kind": "contains"}
                if e not in edges:
                    edges.append(e)
        edges.append({"source": "folder:" + p["path"], "target": "field:" + p["field"], "kind": "contains"})
    for e in _gated(conn, "sem_edges", audience, "SELECT edge, from_entity, kind, to_entity, rule, approval FROM sem_edges WHERE kind <> ?",
                    (P + "in_folder",)):
        edges.append({"source": e["from_entity"], "target": e["to_entity"], "kind": e["kind"].replace(P, ""), "rule": e["rule"],
                      "approval": e["approval"]})
    for f in _gated(conn, "sem_fields", audience, "SELECT field, field_entity, hierarchy_parent, role_play FROM sem_fields"):
        if f["hierarchy_parent"] and ok("field:" + f["hierarchy_parent"]):
            edges.append({"source": "field:" + f["hierarchy_parent"], "target": "field:" + f["field"], "kind": "rolls_up_from"})
        if f["role_play"]:
            nodes.setdefault("role:" + f["role_play"], {"id": "role:" + f["role_play"], "type": "role", "label": f["role_play"]})
            edges.append({"source": "role:" + f["role_play"], "target": "field:" + f["field"], "kind": "played_by"})
    return {"nodes": list(nodes.values()), "edges": edges}


class Joints:
    """The ordered-joint runner shared by the output-side gates (plan, key_filter): each joint cites what it read and
    what it checked; a refusal or hold stops the run; the receipt is always written, in the kernel's receipts table and
    step format, with the versions the answer depended on. Follow-up 12: the kernel's admit() is the next user, once
    Codex's review of the kernel (927) settles; until then the two gates share the receipt writer and format only."""

    def __init__(self, conn, prefix, record=True, final="Q9 receipt"):
        self.conn, self.prefix, self.record, self.final = conn, prefix, record, final
        self.steps = []

    def step(self, joint, result, detail, read="", check=""):
        self.steps.append({"joint": joint, "result": result, "detail": detail, "read": read, "check": check})
        return result not in ("refused", "held")

    def finish(self, out, status, versions):
        # A process counter starts over after reopening a saved store. Nor should
        # an internal result ever name a stored run, even after receipt deletion.
        run_id = "%s%s-%s" % ("" if self.record else "internal-", self.prefix, uuid.uuid4().hex)
        out.update(status=status, receipt=run_id, versions=versions, steps=self.steps)
        if self.record:
            k._receipts(self.conn, run_id, [(st["joint"], st["read"], "", st["check"], st["result"], st["detail"]) for st in self.steps] +
                        [(self.final, "", "receipts", "never skipped", "pass", "%s; %s" % (status, json.dumps(versions, sort_keys=True)))])
        self.steps.append({"joint": self.final, "result": "pass" if self.record else "not recorded (internal)",
                           "detail": status, "read": "", "check": "never skipped"})
        return out


def _versions(conn, known_at, audience):
    kat = _cutoff(conn, known_at)
    return {"data_cutoff": known_at or "now", "data_revision": data_revision(conn, kat), "definition_revision": definition_revision(conn),
            "definitions_read": "current (draft limit)", "definitions_after_cutoff": definitions_after(conn, known_at),
            "holds_as_of": known_at or "now", "audience": audience}


def definitions_after(conn, known_at):
    """How many dictionary and model rows were learned or replaced after known_at. Definitions are read as they are now
    (the draft limit), so a nonzero count says a historical answer may use definitions it couldn't have had then
    (blind read 2026-12-26, BUG-03); 0 for a question about now. The cutoff is read the one way every reader reads it
    (_cutoff: the store's shape, and a non-time refused; second pass on v0.3.9, Antigravity)."""
    if known_at is None:
        return 0
    kat = _cutoff(conn, known_at)
    return conn.execute("SELECT COUNT(*) FROM store WHERE (" + DEFINITION_ROWS + ") AND (learned_at > ? OR superseded_at > ?)",
                        (kat, kat)).fetchone()[0]


MODEL_ROWS = " OR ".join("entity GLOB '%s'" % _kind_glob(kind) for kind in ("term", "field", "edge", "kind", "dimval"))
# what a receipt's definitions are: the model plus annotations, surface contracts, marts and flags (one list for
# definition_revision and definitions_after; cross-family review of v0.3.9 found the count missing the last four)
DEFINITION_ROWS = MODEL_ROWS + " OR " + " OR ".join("entity GLOB '%s'" % _kind_glob(k) for k in ("note", "surface", "mart", "flag"))


def definition_revision(conn):
    """Current dictionary, model, annotations, surface contracts, marts and flags for receipts."""
    return conn.execute("SELECT IFNULL(MAX(stmt_id), 0) FROM store WHERE " + DEFINITION_ROWS).fetchone()[0]


def _receipt_hash(payload):
    raw = json.dumps(payload, sort_keys=True, separators=(",", ":"), default=str)
    return hashlib.sha256(raw.encode("utf-8")).hexdigest()


def _keys_hash(conn, table):
    # JSON strings escape newlines. Stream in key order, independent of the query plan.
    digest = hashlib.sha256()
    for entity, in conn.execute("SELECT entity FROM %s ORDER BY entity" % table):
        digest.update((json.dumps(entity) + "\n").encode("utf-8"))
    return digest.hexdigest()


def _finish(conn, out, record):
    j = Joints(conn, "query", record)
    j.steps = out["steps"]
    req = out["request"] = deepcopy(out["request"])
    versions = _versions(conn, req.get("known_at"), req.get("audience", "internal"))
    if (req.get("keyset") or {}).get("valid_on"):
        versions["valid_on"] = req["keyset"]["valid_on"]
    versions["receipt_hash"] = _receipt_hash({
        "request": req, "versions": versions, "mart": out.get("mart"), "keys": out.get("keyset"),
        "fields": out.get("fields"), "surface": out.get("served_by"),
        "parts": out.get("part_hashes"), "status": out["status"]})
    j.finish(out, out["status"], versions)
    if record:
        conn.execute(USAGE_INDEX)   # a store installed before the index gets it on its next recorded plan
        conn.executemany("INSERT INTO sem_usage VALUES (?,?)", [(out["receipt"], f) for f in out.get("fields", [])])
    return out


def _unsafe_names(s, req, fields, joins):
    """Every stored or requested name that _compile splices into SQL text, which fails the kernel's 'name' type.
    The 'name' type already gates these rows at admission; this is the same check at the point of use, for stores
    admitted before the type existed (defence in depth: the store's dictionary is data, and data can be old)."""
    names = [s.get("sql_object")] + list(req["dimensions"]) + list(req["measures"]) + list(req.get("filters") or {})
    for f in fields.values():
        names += [f.get("entity_kind"), f.get("source_attr"), f.get("period_anchor"), f.get("locality")] + list(f.get("_chain") or [])
    names += list(joins.values()) + [h.get(x) for pth in (req.get("_paths") or {}).values() for h in pth
                                     for x in ("from", "to", "join_from")]
    return [x for x in names if x is not None and not k.NAME_RE.fullmatch(str(x))]


def nest_problem(child, parent):
    """Why a declared child -> parent roll-up can't be drawn as a tree, or None. Same stored date: the calendar levels
    must really nest (a week can straddle two months). A code level: the parent must be the field whose group_of names
    the child, so each child value has one parent value by construction."""
    same = (child["entity_kind"], child["source_attr"]) == (parent["entity_kind"], parent["source_attr"])
    ct, pt = child["transform"] or "none", parent["transform"] or "none"
    if pt == "parent":
        if parent.get("group_of") != child["field"]:
            return "%s isn't the group_of of %s" % (child["field"], parent["field"])
        return None
    if same and pt in TRANSFORMS and pt not in ("none", "left3") and (ct, pt) not in CALENDAR_NESTS:
        return "a %s doesn't nest inside a %s (%s -> %s)" % (ct, pt, child["field"], parent["field"])
    return None


def _dim_expr(f, raw, entity_expr, elsewhere=None, hold_span=""):
    """A dimension's value with the same labels on every surface: '(conflict)' when two values are valid on the anchor
    date, '(held)' when the value is held, '(none on anchor date)' when the entity has the attribute only at other
    times, and '(not recorded)' otherwise. Nothing is guessed."""
    t = f["transform"] or "none"
    e = transform_sql(f, raw)
    if raw.startswith("(CASE WHEN"):
        e = raw if t == "none" else e
    other = " WHEN EXISTS (%s) THEN X'03'" % elsewhere if elsewhere else ""
    return ("COALESCE(%s, CASE WHEN EXISTS (SELECT 1 FROM sem_holds h WHERE h.entity = %s AND h.attr = %s AND h.held_at <= :k"
            " AND (h.closed_at IS NULL OR h.closed_at > :k)%s) THEN X'01'%s ELSE X'02' END)"
            % (e, entity_expr, _qs(f["source_attr"]), hold_span, other))


def _compile(conn, s, req, fields, joins, known_at):
    """Q8: SQL for one surface. Every form produces the same columns and the same labels for held and missing values.
    Returns the SQL as _SQL, carrying every field and attribute spliced into it (NB63 round 11): each attribute name passes
    use() where it is written, each field the question asks is a column."""
    args = {"k": known_at}
    dims, meas = req["dimensions"], req["measures"]
    reads = {"field:" + f for f in list(dims) + list(meas) + list(req["filters"])} | {s["entity"]}
    # C100-02 (Antigravity): a parent level splices each group_of link's name into its dimval: lookups
    reads |= {"field:" + x for f in list(dims) + list(req["filters"]) for x in (fields[f].get("_chain") or [])}

    def use(a):   # an attribute written into the SQL: recorded where it is written
        if a and not str(a).startswith("@"):
            reads.add("term:" + a)
        return a

    def done(sql):
        return _SQL(sql, reads), args
    if s["form"] == "rollup":
        sel = ['"%s" AS "%s"' % (d, d) for d in dims] + ['decimal_sum(m_decimal) AS "%s"' % meas[0]]
        where = [_predicate('"%s"' % f, i, req["_predicates"][i], args)
                 for i, f in enumerate(req["filters"])]
        sql = "SELECT %s FROM %s%s%s ORDER BY %s" % (", ".join(sel), _qi(s["sql_object"]), " WHERE " + " AND ".join(where) if where else "",
                                                    " GROUP BY " + ", ".join('"%s"' % d for d in dims) if dims else "",
                                                    ", ".join('"%s"' % d for d in dims) or "1")
        return done(sql)
    fact = fields[meas[0]]["entity_kind"]
    anchor_attr = fields[meas[0]]["period_anchor"]
    paths = req.get("_paths") or {kk: [{"from": fact, "to": kk, "join_from": v, "cardinality": "many_to_one"}] for kk, v in joins.items()}
    series = _series(conn, fact) if any((fields[m]["source_attr"] or "").startswith("@") for m in meas) else None
    special = {}   # '@' sources: the calendar month and the entity-month key of a time-series fact
    fact_day = None   # the tall read's anchor day for the fact's own attributes (NB68)
    rev_conflict_checks = []
    if s["form"] in ("tall", "tall_partitioned", "intake"):
        if s["form"] == "intake":
            # Round A (Antigravity): exploring the raw middle keeps the knowledge clock. Intake rows carry no time of
            # their own, so a past cutoff sees only rows whose batch was admitted by then; still-staged rows are "now",
            # never any cutoff sorting after the text '9999-12-31' (NB66). Only None means now (C97-07): any explicit
            # known_at, even the end of time _cutoff gives for now, is a point in time, and staged rows are never known
            # at a point in time. The flag is read from the caller's own known_at, so no time a caller passes can mean now
            args["now"] = 1 if req.get("known_at") is None else 0
            base = ("(SELECT entity, attr, value, valid_from, valid_to FROM intake WHERE :now = 1 OR batch_id IN"
                    " (SELECT batch_id FROM admitted_batches WHERE learned_at <= :k))")
            fbase = mbase = base
        else:
            asof = "learned_at <= :k AND (superseded_at IS NULL OR superseded_at > :k) AND approval = 'approved'"
            if s["form"] == "tall":
                fsrc = msrc = "store"
            else:   # one table per kind, named sx_tall_<kind>: the fact's own, and the rest unioned for hops
                by_kind = {t[len("sx_tall_"):]: t for t in s["sql_object"].split("|")}
                fsrc = _qi(by_kind[fact])
                msrc = "(%s)" % " UNION ALL ".join("SELECT * FROM %s" % _qi(t) for kk, t in sorted(by_kind.items()) if kk != fact)
            fbase = "(SELECT * FROM %s WHERE %s)" % (fsrc, asof)
            mbase = "(SELECT * FROM %s WHERE %s)" % (msrc, asof)
        keys = req.get("keyset") or {}
        if keys.get("valid_on") and keys["kind"] == fact:
            args["fact_day"] = keys["valid_on"]
            fbase = "(SELECT * FROM %s WHERE %s)" % (fbase, covers_day("", ":fact_day"))

        def _kind_date_anchor(base_kind):
            # C100-03a (Antigravity): only the anchors of fields the audience reads: a restricted measure's anchor made a
            # public locality question ambiguous, and named the anchor in the refusal. PR136-AG-01 (Antigravity): and only an
            # anchor no field the audience can't read reads on this kind (_anchor_open): a public measure anchored on
            # event.ref_date, which a restricted field reads, chose it, so a public member.ref_date in the question let Q8's
            # attribute-name check pass while the join read the restricted date (and its conflicts and ambiguity answered
            # for it). Every field reading it counts, approved or not (an incomplete restricted definition still says the
            # attribute is restricted; fail closed). PR136-R2-01 (Antigravity): and an anchor no field reads on this kind is
            # closed too (deny by default): all() over no fields was True, so a public measure anchored on an unmapped
            # event.ref_date made the join read it (rows that moved with it, a conflict and an ambiguity oracle), even with
            # no date in the question. Closed below the widest audience, as an unknown name is (the widest keeps the
            # steward's conflict and ambiguity diagnostics). A field still being defined counts as a reader, as above, so
            # a restricted audience keeps the anchor its own incomplete restricted field reads. This is an intermediate
            # kind's anchor only: the fact's own anchor stays the measure's, as Q8 gives it.
            aud = req["audience"]
            widest = aud == max(AUDIENCE, key=AUDIENCE.get)

            def _anchor_open(a):
                # PR136-R3-01 (Antigravity): every reader still counts against the anchor (fail closed), but only an
                # approved one opens it: a proposed public field on an unmapped anchor opened it for public
                readers = conn.execute("SELECT field, approval FROM sem_fields WHERE entity_kind = ? AND source_attr = ?",
                                       (base_kind, a)).fetchall()
                return ((widest or any(ap == "approved" for _n, ap in readers))
                        and all(_readable_field(conn, n, aud) for n, _ap in readers))
            mod_anchors = sorted({r[0] for r in conn.execute(
                "SELECT DISTINCT period_anchor, field FROM sem_fields WHERE entity_kind = ? AND approval = 'approved'"
                " AND period_anchor IS NOT NULL", (base_kind,))
                if r[0] and _source_type(conn, r[0]) == "date" and _readable_field(conn, r[1], aud) and _anchor_open(r[0])})
            chosen = req.get("anchor")
            if chosen and _source_type(conn, chosen) == "date" and _anchor_open(chosen) and conn.execute(
                    "SELECT 1 FROM sem_fields WHERE entity_kind = ? AND approval = 'approved'"
                    " AND (source_attr = ? OR period_anchor = ?) LIMIT 1", (base_kind, chosen, chosen)).fetchone():
                return chosen
            if len(mod_anchors) == 1:
                return mod_anchors[0]
            if len(mod_anchors) > 1:   # NB63 round 10, R9-B2: plan names the anchors under the term gate
                raise _AmbiguousAnchor("ambiguous date anchor on %s (%s); specify anchor", "kind:" + base_kind,
                                       ["term:" + a for a in mod_anchors])
            return None

        def _attr_has_dated(kind_name, attr_name):
            src = fbase if kind_name == fact else mbase
            return bool(conn.execute(
                "SELECT 1 FROM %s WHERE entity GLOB :pat AND attr = :a"
                " AND (valid_from IS NOT NULL OR valid_to IS NOT NULL) LIMIT 1" % src,
                dict(args, pat=_kind_glob(kind_name), a=attr_name)).fetchone())

        has_loc = any(fields[m].get("locality") for m in meas)
        fact_date_anchor = anchor_attr if (anchor_attr and not series and (not has_loc or _source_type(conn, anchor_attr) == "date")) else None
        joined = {fact: "f"}
        joined_at = {}
        joined_conflicts = {fact: []}
        joined_elsewhere = {fact: []}

        if series:
            # A time-series fact: one row per entity and calendar month in which it holds the series attribute.
            cal = ("(WITH RECURSIVE cal(m) AS (SELECT '%s-01' UNION ALL SELECT date(m, '+1 month') FROM cal WHERE m < '%s-01')"
                   " SELECT m FROM cal)" % (series["first"], series["last"]))
            over = covers_month("x.", "c.m")
            frm = ("(SELECT DISTINCT entity FROM %s WHERE entity GLOB %s) f JOIN %s c ON EXISTS (SELECT 1 FROM %s x WHERE"
                   " x.entity = f.entity AND x.attr = '%s' AND %s)" % (fbase, _kind_like(fact), cal, fbase, use(series["on"]), over))

            def fcol(a):
                cond = "FROM %s x WHERE x.entity = f.entity AND x.attr = '%s' AND %s" % (fbase, use(a), over)
                return "(CASE WHEN (SELECT COUNT(*) %s) > 1 THEN X'05' ELSE (SELECT value %s) END)" % (cond, cond)
            special = {"@month": "substr(c.m, 1, 7)", "@entity_month": "f.entity || '|' || substr(c.m, 1, 7)"}
        else:
            def fcol(a):
                # One rule for the fact's own attributes (NB68): the rows valid on the fact's anchor day (every row
                # when it has no anchor day), and two of them are a conflict, never one picked by a bare scalar subquery.
                cond = "FROM %s x WHERE x.entity = f.entity AND x.attr = '%s'" % (fbase, use(a))
                two_days = "0"
                if fact_day and a != fact_date_anchor:
                    cond += " AND (%s IS NULL OR %s)" % (fact_day, covers_day("x.", fact_day))
                    # no anchor day reads every row; two anchor days are no day at all, so a conflict, never every
                    # row: _single_attr's NULL for both let an expired 2025 value answer a 2026 claim (C97-05)
                    two_days = ("(SELECT COUNT(*) FROM %s x WHERE x.entity = f.entity AND x.attr = '%s') > 1"
                                % (fbase, use(fact_date_anchor)))
                return ("(CASE WHEN %s OR (SELECT COUNT(*) %s) > 1 THEN X'05' ELSE (SELECT value %s) END)"
                        % (two_days, cond, cond))

            def _single_attr(tbl, ent_sql, attr_name):
                cond = "FROM %s x WHERE x.entity = %s AND x.attr = '%s'" % (tbl, ent_sql, use(attr_name))
                return "(CASE WHEN (SELECT COUNT(*) %s) = 1 THEN (SELECT value %s) END)" % (cond, cond)

            frm = "(SELECT DISTINCT entity FROM %s WHERE entity GLOB %s) f" % (fbase, _kind_like(fact))
            joined_at[fact] = _single_attr(fbase, "f.entity", fact_date_anchor) if fact_date_anchor else None
            fact_day = joined_at[fact] if fact_date_anchor and _source_type(conn, fact_date_anchor) == "date" else None
            for pth in paths.values():
                last_o2m = max((i for i, hh in enumerate(pth) if hh["cardinality"] == "one_to_many"), default=-1)
                if last_o2m < 0:
                    continue
                for h in pth[:last_o2m + 1]:
                    if h["to"] in joined:
                        continue
                    # NAME_RE kinds may hold - . : | = @, none legal in a bare SQL alias (C97-08): keep word
                    # characters and number the alias so 'claim-line' and 'claim_line' never share one.
                    al = "j%d_%s" % (len(joined), re.sub(r"\W", "_", h["to"], flags=re.ASCII))
                    prev_al = joined[h["from"]]
                    prev_at = joined_at.get(h["from"])
                    if h["cardinality"] == "one_to_many":
                        child_at = prev_at
                        if _attr_has_dated(h["to"], h["join_from"]):
                            by_ent = {}
                            for ent, val, vf, vt in conn.execute(
                                    "SELECT entity, value, valid_from, valid_to FROM %s"
                                    " WHERE entity GLOB :pat AND attr = :jf" % mbase,
                                    {"k": known_at, "pat": _kind_glob(h["to"]), "jf": h["join_from"]}):
                                by_ent.setdefault(ent, []).append((val, vf, vt))
                            conflict_by_ent = {
                                ent: spans for ent, spans in by_ent.items()
                                if any(v1 != v2
                                       and (vf1 is None or vt2 is None or vf1 <= vt2)
                                       and (vf2 is None or vt1 is None or vf2 <= vt1)
                                       for i, (v1, vf1, vt1) in enumerate(spans)
                                       for v2, vf2, vt2 in spans[i + 1:])
                            }
                            child_anchor = _kind_date_anchor(h["to"])
                            if child_anchor:
                                if not k.NAME_RE.fullmatch(str(child_anchor)):
                                    raise ValueError("unsafe anchor %r" % (child_anchor,))
                                frm += (" LEFT JOIN (SELECT DISTINCT l.entity, l.value AS _fk FROM %s l"
                                        " JOIN %s ad ON ad.entity = l.entity AND ad.attr = '%s'"
                                        " WHERE l.entity GLOB %s AND l.attr = '%s' AND %s) %s"
                                        " ON %s._fk = %s.entity"
                                        % (mbase, mbase, use(child_anchor), _kind_like(h["to"]), use(h["join_from"]),
                                           covers_day("l.", "ad.value"), al, al, prev_al))
                                if conflict_by_ent:
                                    rev_conflict_checks.append((h["to"], h["join_from"], al, child_anchor, None, conflict_by_ent))
                                child_at = _single_attr(mbase, al + ".entity", child_anchor)
                            elif prev_at:
                                frm += (" LEFT JOIN (SELECT DISTINCT entity, value AS _fk, valid_from, valid_to FROM %s"
                                        " WHERE entity GLOB %s AND attr = '%s') %s"
                                        " ON %s._fk = %s.entity AND %s"
                                        % (mbase, _kind_like(h["to"]), use(h["join_from"]), al, al, prev_al,
                                           covers_day(al + ".", prev_at)))
                                if conflict_by_ent:
                                    rev_conflict_checks.append((h["to"], h["join_from"], al, None, prev_at, conflict_by_ent))
                            else:
                                raise _AmbiguousAnchor("dated reverse link %s.%s has no date anchor", "kind:" + h["to"],
                                                       "term:" + h["join_from"])
                        else:
                            frm += (" LEFT JOIN (SELECT DISTINCT entity, value AS _fk FROM %s WHERE entity GLOB %s AND attr = '%s') %s"
                                    " ON %s._fk = %s.entity" % (mbase, _kind_like(h["to"]), use(h["join_from"]), al, al, prev_al))
                        joined[h["to"]] = al
                        joined_at[h["to"]] = child_at
                        joined_conflicts[h["to"]] = list(joined_conflicts[h["from"]])
                        joined_elsewhere[h["to"]] = list(joined_elsewhere[h["from"]])
                    else:
                        src_tbl = fbase if h["from"] == fact else mbase
                        hop_at = prev_at
                        if has_loc and h["from"] != fact:
                            inter_anchor = _kind_date_anchor(h["from"])
                            if inter_anchor:
                                if not k.NAME_RE.fullmatch(str(inter_anchor)):
                                    raise ValueError("unsafe anchor %r" % (inter_anchor,))
                                hop_at = _single_attr(mbase, prev_al + ".entity", inter_anchor)
                        when_on = (" AND " + covers_day(al + ".", hop_at)) if hop_at else ""
                        when_cnt = (" AND " + covers_day("c.", hop_at)) if hop_at else ""
                        cnt_sub = ("(SELECT COUNT(*) FROM %s c WHERE c.entity = %s.entity AND c.attr = '%s'%s)"
                                   % (src_tbl, prev_al, use(h["join_from"]), when_cnt))
                        frm += (" LEFT JOIN (SELECT entity AS _src, value AS entity, valid_from, valid_to FROM %s"
                                " WHERE entity GLOB %s AND attr = '%s') %s"
                                " ON %s._src = %s.entity%s AND %s = 1"
                                % (src_tbl, _kind_like(h["from"]), h["join_from"], al, al, prev_al, when_on, cnt_sub))
                        joined[h["to"]] = al
                        joined_at[h["to"]] = hop_at
                        joined_conflicts[h["to"]] = list(joined_conflicts[h["from"]]) + ["%s > 1" % cnt_sub]
                        joined_elsewhere[h["to"]] = list(joined_elsewhere[h["from"]]) + [
                            "SELECT 1 FROM %s z WHERE z.entity = %s.entity AND z.attr = '%s' AND %s.entity IS NULL"
                            % (src_tbl, prev_al, h["join_from"], al)
                        ]

        def hop(key, a, at_expr=None, src=None):   # one step along a relationship, valid on the anchor date; two answers are a conflict
            at = at_expr if at_expr is not None else (fcol(fact_date_anchor) if fact_date_anchor else None)
            when = (" AND " + covers_day("y.", at)) if at else ""
            cond = "FROM %s y WHERE y.entity = %s AND y.attr = '%s'%s" % (src or mbase, key, use(a), when)
            return "(SELECT value %s)" % cond, "(SELECT COUNT(*) %s) > 1" % cond

        def key_expr(kind):
            pth = paths[kind]
            if not series and kind in joined:
                at_child = joined_at.get(kind)
                if at_child is None and has_loc and _attr_has_dated(
                        kind, next((f["source_attr"] for f in fields.values() if f["entity_kind"] == kind), "")):
                    ca = _kind_date_anchor(kind)
                    if ca and k.NAME_RE.fullmatch(str(ca)):
                        at_child = _single_attr(mbase, joined[kind] + ".entity", ca)
                return (joined[kind] + ".entity", list(joined_conflicts.get(kind, [])),
                        at_child, list(joined_elsewhere.get(kind, [])))
            start = 0
            if not series:
                for idx, h in enumerate(pth):
                    if h["to"] in joined:
                        start = idx + 1
            at_expr = None
            conflicts = []
            extra_elsewhere = []
            if start > 0:
                base_kind = pth[start - 1]["to"]
                base_al = joined[base_kind]
                at_expr = joined_at.get(base_kind)
                conflicts = list(joined_conflicts.get(base_kind, []))
                extra_elsewhere = list(joined_elsewhere.get(base_kind, []))
                if has_loc:
                    inter_anchor = _kind_date_anchor(base_kind)
                    if inter_anchor:
                        if not k.NAME_RE.fullmatch(str(inter_anchor)):
                            raise ValueError("unsafe anchor %r" % (inter_anchor,))
                        at_expr = _single_attr(mbase, base_al + ".entity", inter_anchor)
                key, c0 = hop(base_al + ".entity", pth[start]["join_from"], at_expr=at_expr,
                              src=fbase if base_kind == fact else mbase)
                conflicts.append(c0)
                rest = pth[start + 1:]
            else:
                if not series and fact_date_anchor:
                    key, c0 = hop("f.entity", pth[0]["join_from"], src=fbase)
                    conflicts = [c0]
                else:
                    key, conflicts = fcol(pth[0]["join_from"]), []
                rest = pth[1:]
            for h in rest:
                key, c = hop(key, h["join_from"], at_expr=at_expr)
                conflicts.append(c)
            return key, conflicts, at_expr, extra_elsewhere

        def kcol(kind, a):
            key, conflicts, at_expr, extra_elsewhere = key_expr(kind)
            val, c = hop(key, a, at_expr=at_expr)
            elsewhere_parts = ["SELECT 1 FROM %s z WHERE z.entity = %s AND z.attr = '%s'" % (mbase, key, a)] + extra_elsewhere
            return ("(CASE WHEN %s THEN X'05' ELSE %s END)" % (" OR ".join(conflicts + [c]), val),
                    " UNION ALL ".join(elsewhere_parts))
        ent_f = "f.entity"
    elif s["form"] == "timeseries":
        frm = "%s f" % _qi(s["sql_object"])

        def fcol(a):
            return 'f."%s"' % use(a)
        special = {"@month": "f.month", "@entity_month": "f.entity || '|' || f.month"}

        def key_expr(kind):
            return fcol(paths[kind][0]["join_from"]), []

        def kcol(kind, a):
            raise ValueError("a time-series surface carries no joins")
        ent_f = "f.entity"
    elif s["form"] == "snowflake":
        tables = {kk: _qi(t) for kk, t in (x.split("=") for x in s["sql_object"].split("|"))}   # kind=table, the fact first
        frm = "%s f" % tables[fact]

        def fcol(a):
            return 'f."%s"' % use(a)

        def key_expr(kind):
            pth = paths[kind]
            key = fcol(pth[0]["join_from"])
            for h in pth[1:]:
                key = '(SELECT d."%s" FROM %s d WHERE d.entity = %s)' % (use(h["join_from"]), tables[h["from"]], key)
            return key, []

        def kcol(kind, a):
            key = key_expr(kind)[0]
            return ('(SELECT d."%s" FROM %s d WHERE d.entity = %s)' % (use(a), tables[kind], key),
                    'SELECT 1 FROM %s z WHERE z.entity = %s AND z."%s" IS NOT NULL' % (tables[kind], key, a))
        ent_f = "f.entity"
    elif s["form"] == "obt":
        frm = "%s f" % _qi(s["sql_object"])

        def fcol(a):
            return 'f."%s"' % use(a)

        def key_expr(kind):
            return 'f."%s._key"' % kind, []

        def kcol(kind, a):
            return 'f."%s.%s"' % (kind, use(a)), 'SELECT 1 WHERE f."_has_%s.%s" = 1' % (kind, a)
        ent_f = "f.entity"
    elif s["form"] == "star":
        ft, mt = (_qi(x) for x in s["sql_object"].split("|"))
        frm = "%s f" % ft

        def fcol(a):
            return 'f."%s"' % use(a)

        def key_expr(kind):
            return fcol(joins[kind]), []

        def kcol(kind, a):
            val = ("(CASE WHEN f._dim_state = 'conflict' THEN X'05' ELSE (SELECT d.\"%s\" FROM %s d WHERE d.dim_sk = f.dim_sk) END)"
                   % (use(a), mt))
            return val, "SELECT 1 FROM %s z WHERE z.entity = f.\"%s\" AND z.\"%s\" IS NOT NULL" % (mt, joins[kind], a)
        ent_f = "f.entity"
    else:
        ft, mt = (_qi(x) for x in s["sql_object"].split("|"))
        frm = "%s f" % ft

        def fcol(a):
            return 'f."%s"' % use(a)

        def key_expr(kind):
            return fcol(joins[kind]), []

        def kcol(kind, a):
            use(a)
            key, at = fcol(joins[kind]), fcol(anchor_attr)
            # the one interval contract (covers_day): the last valid day is included. An exclusive end here dropped a
            # claim on a segment's last day to '(none on anchor date)' (Cedar Valley layer witness, 2026-12-16)
            cond = "FROM %s m WHERE m.entity = %s AND %s" % (mt, key, covers_day("m.", at))
            val = "(CASE WHEN (SELECT COUNT(*) %s) > 1 THEN X'05' ELSE (SELECT m.\"%s\" %s) END)" % (cond, a, cond)
            return val, "SELECT 1 FROM %s z WHERE z.entity = %s AND z.\"%s\" IS NOT NULL" % (mt, key, a)
        ent_f = "f.entity"

    def col(n):
        f = fields[n]
        use(f["source_attr"])   # _dim_expr's hold check names it too
        if f["entity_kind"] == fact:
            src = f["source_attr"]
            other = None
            if fact_day and src not in special and src != fact_date_anchor:   # held only at other times: say so
                other = "SELECT 1 FROM %s z WHERE z.entity = f.entity AND z.attr = '%s'" % (fbase, use(src))
            return (special[src] if src in special else fcol(src)), ent_f, other
        val, elsewhere = kcol(f["entity_kind"], f["source_attr"])
        return val, key_expr(f["entity_kind"])[0], elsewhere

    # A missing dimension can be held only on the fact day or during the entity-month being read.
    hold_span = ""
    if series:
        hold_span = " AND " + covers_month("h.", special["@month"] + " || '-01'")
    elif anchor_attr and _source_type(conn, anchor_attr) == "date":
        hold_span = " AND " + covers_day("h.", fcol(anchor_attr))

    inner = []
    filter_inner = []
    for d in dims:
        raw, ent, other = col(d)
        inner.append('%s AS "%s"' % (_dim_expr(fields[d], raw, ent, other, hold_span), d))
    for i, (fn, v) in enumerate(req["filters"].items()):
        raw, ent, other = col(fn)
        fexpr = '%s AS "_f%d"' % (_dim_expr(fields[fn], raw, ent, other, hold_span), i)
        inner.append(fexpr)
        filter_inner.append(fexpr)
    for m in meas:
        raw = col(m)[0]
        inner.append('%s AS "_m_%s"' % (raw, m))
    outer = ['"%s"' % d for d in dims]
    for m in meas:
        agg = fields[m]["aggregation"]
        if agg == "avg":
            outer.append('decimal_avg("_m_%s") AS "%s"' % (m, m))
            continue
        if agg in FACT_STATS:
            outer.append('%s(CAST("_m_%s" AS NUMERIC)) AS "%s"' % (agg.upper(), m, m))
            continue
        outer.append('decimal_sum("_m_%s") AS "%s"' % (m, m) if agg == "sum"
                     else 'COUNT(DISTINCT "_m_%s") AS "%s"' % (m, m))
    where = [_predicate('"_f%d"' % i, i, pred, args) for i, pred in enumerate(req["_predicates"])]
    if req.get("_keyset"):
        kk = req["_keyset"]
        kexpr = '%s AS "_key"' % (ent_f if kk["kind"] == fact else key_expr(kk["kind"])[0])
        inner.append(kexpr)
        filter_inner.append(kexpr)
        where.append('"_key" IN (SELECT entity FROM %s)' % kk["table"])
    for to_kind, jf, al, child_anchor, up_at, conflict_by_ent in rev_conflict_checks:
        chk_where = " WHERE " + " AND ".join(where + ["_re IS NOT NULL"])
        if child_anchor:
            chk_cols = list(filter_inner) + ["%s.entity AS _re" % al, "%s._fk AS _rf" % al]
            reached = conn.execute(
                "SELECT DISTINCT _re, _rf FROM (SELECT %s FROM %s) q%s" % (", ".join(chk_cols), frm, chk_where),
                args).fetchall()
            for ent, fk in reached:
                spans = conflict_by_ent.get(ent)
                if not spans:
                    continue
                days = [r[0] for r in conn.execute(
                    "SELECT DISTINCT value FROM %s WHERE entity = :e AND attr = :a" % mbase,
                    {"k": known_at, "e": ent, "a": child_anchor}).fetchall()]
                if any(any(v1 == fk and _valid_on(vf1, vt1, day) for v1, vf1, vt1 in spans)
                       and any(v2 != fk and _valid_on(vf2, vt2, day) for v2, vf2, vt2 in spans)
                       for day in days):
                    raise _ConflictingLink("conflicting single-owner reverse link on %s.%s", "kind:" + to_kind, "term:" + jf)
        else:
            chk_cols = list(filter_inner) + ["%s.entity AS _re" % al, "%s._fk AS _rf" % al, "(%s) AS _ra" % up_at]
            reached = conn.execute(
                "SELECT DISTINCT _re, _rf, _ra FROM (SELECT %s FROM %s) q%s" % (", ".join(chk_cols), frm, chk_where),
                args).fetchall()
            for ent, fk, day in reached:
                spans = conflict_by_ent.get(ent)
                if spans and any(v2 != fk and _valid_on(vf2, vt2, day) for v2, vf2, vt2 in spans):
                    raise _ConflictingLink("conflicting single-owner reverse link on %s.%s", "kind:" + to_kind, "term:" + jf)
    # a fact measure with two values valid on its anchor day is a conflict (fcol), never a pick: one flag per fact row,
    # computed on the raw measures before any path aggregates them (percentile, locality, semi-additive or SQL), so the
    # planner refuses whichever path answers (NB68)
    # Star and OBT fact pivots also preserve this marker (C97-06).
    # build_timeseries stores the same X'05' for two values in one month, so a time-series surface checks it too: left
    # out, decimal_sum swallowed the sentinel and a witnessed surface answered None where tall refused (C97-02)
    conflict = (" OR ".join('"_m_%s" IS X\'05\'' % m for m in meas)
                if s["form"] in ("tall", "tall_partitioned", "intake", "timeseries", "star", "obt") and meas else "0")
    if any(fields[m].get("locality") for m in meas):
        inner.append('%s AS "_loc_key"' % ent_f)
        fact_outer = ['"%s"' % d for d in dims] + ['"_loc_key"'] + ['"_m_%s" AS "%s"' % (m, m) for m in meas] + [
            '(%s) AS "_conflict"' % conflict]
        sql = "SELECT %s FROM (SELECT %s FROM %s) q%s ORDER BY %s" % (
            ", ".join(fact_outer), ", ".join(inner), frm, " WHERE " + " AND ".join(where) if where else "",
            ", ".join('"%s"' % d for d in dims) or "1")
        return done(sql)
    if any(fields[m]["additivity"] == "semi_additive" for m in meas):
        semi_cols = []
        for m in meas:
            if fields[m]["additivity"] == "semi_additive":
                inner.append('%s AS "_anchor_%s"' % (fcol(fields[m]["period_anchor"]), m))
                semi_cols.append('"_anchor_%s"' % m)
        fact_outer = ['"%s"' % d for d in dims] + ['"_m_%s" AS "%s"' % (m, m) for m in meas] + semi_cols + [
            '(%s) AS "_conflict"' % conflict]
        sql = "SELECT %s FROM (SELECT %s FROM %s) q%s ORDER BY %s" % (
            ", ".join(fact_outer), ", ".join(inner), frm, " WHERE " + " AND ".join(where) if where else "",
            ", ".join('"%s"' % d for d in dims) or "1")
        return done(sql)
    if any(fields[m]["aggregation"] == "percentile" for m in meas):
        fact_outer = ['"%s"' % d for d in dims] + ['"_m_%s" AS "%s"' % (m, m) for m in meas] + ['(%s) AS "_conflict"' % conflict]
        sql = "SELECT %s FROM (SELECT %s FROM %s) q%s ORDER BY %s" % (
            ", ".join(fact_outer), ", ".join(inner), frm, " WHERE " + " AND ".join(where) if where else "",
            ", ".join('"%s"' % d for d in dims) or "1")
        return done(sql)
    if conflict != "0":
        outer.append('MAX(%s) AS "_conflict"' % conflict)
    sql = "SELECT %s FROM (SELECT %s FROM %s) q%s%s ORDER BY %s" % (
        ", ".join(outer), ", ".join(inner), frm, " WHERE " + " AND ".join(where) if where else "",
        " GROUP BY " + ", ".join('"%s"' % d for d in dims) if dims else "", ", ".join('"%s"' % d for d in dims) or "1")
    return done(sql)


# ---------------------------------------------------------------- the hybrid: Boolean key sets and a star

_TOK = re.compile(r'\s*("(?:[^"\\]|\\.)*"|\(|\)|!=|<=|>=|=|<|>|\band\b|\bor\b|\bnot\b|\bin\b|[A-Za-z_][\w.:-]*\s*\((?:[^()]*)\)|[^\s()=<>!]+)')
_ks_seq = {"n": 0}


class _Literal(str):
    """A quoted operand remains one value even inside an IN list."""


def _tokens(expr):
    pos, out = 0, []
    while pos < len(expr):
        m = _TOK.match(expr, pos)
        if not m or m.end() == pos:
            raise ValueError("can't read the expression at: %r" % expr[pos:pos + 20])
        t = m.group(1).strip()
        out.append(_Literal(json.loads(t)) if len(t) > 1 and t[0] == t[-1] == '"' else t)   # a quoted value may hold spaces
        pos = m.end()
        while pos < len(expr) and expr[pos].isspace():
            pos += 1
    return out


def _first_window(name, valid_on):
    """Resolve (previous anniversary, as-of day] without reading the wall clock."""
    if not valid_on:
        raise ValueError("first_seen needs valid_on")
    end = datetime.date.fromisoformat(valid_on)
    with Path(__file__).with_name("first_seen.csv").open(encoding="utf-8") as f:
        matches = [r for r in csv.DictReader(f) if r["window"] == name]
    if len(matches) != 1 or matches[0]["anchor"] != "learned_at":
        raise ValueError("unknown or ambiguous first_seen window")
    row = matches[0]
    n = int(row["length"])
    if n < 1 or row["unit"] not in ("day", "month"):
        raise ValueError("invalid first_seen interval")
    if row["unit"] == "day":
        start = end - datetime.timedelta(days=n-1)
    else:
        year, month = divmod(end.year * 12 + end.month - 1 - n, 12)
        last = calendar.monthrange(year, month+1)[1]
        start = datetime.date(year, month+1, min(last, end.day)) + datetime.timedelta(days=1)
    return start.isoformat(), end.isoformat()


class _HopRefused(ValueError):
    """A hop filter's own key set was refused (audience, unknown name...): the whole key set is refused with it."""


def _lift_hop_filters(expr):
    """Round F: lift each {...} hop filter out of an expression before it is tokenised, so a filter may hold its own
    parentheses, quotes and nested filters. Returns the expression with {#n} placeholders and the lifted texts."""
    out, lifted, depth, start, quote = [], [], 0, None, False
    i = 0
    while i < len(expr):
        ch = expr[i]
        if ch == '"' and (i == 0 or expr[i - 1] != "\\"):
            quote = not quote
        if not quote and ch == "{":
            if depth == 0:
                start = i
            depth += 1
        elif not quote and ch == "}":
            depth -= 1
            if depth < 0:
                raise ValueError("a } without its {")
            if depth == 0:
                out.append("{#%d}" % len(lifted))
                lifted.append(expr[start + 1:i])
                i += 1
                continue
        elif depth == 0:
            out.append(ch)
        i += 1
    if depth:
        raise ValueError("a { without its }")
    return "".join(out), lifted


def _as_of_day(known_at, valid_on):
    """The day a relative window is measured back from: the question's valid_on, else its known_at; never today."""
    day = valid_on or (known_at[:10] if known_at and not known_at.startswith("9999") else None)
    if not day:
        raise ValueError("a relative date (within, first_seen, valueset without a fact date) needs the question's as-of date"
                         " (valid_on or known_at); it never reads today's clock")
    return datetime.date.fromisoformat(day[:10])


def _window_start(end, n, unit):
    """First day of a window of n units ending on `end` (both ends included)."""
    if n < 1:
        raise ValueError("a window needs a positive length")
    unit = {"day": "day", "days": "day", "month": "month", "months": "month", "year": "year", "years": "year"}.get(unit.lower())
    if unit is None:   # F07: 'daysss' is not a unit
        raise ValueError("a window is counted in days, months or years")
    if unit == "day":
        return end - datetime.timedelta(days=n - 1)
    if unit in ("month", "year"):
        months = n * (12 if unit == "year" else 1)
        year, month = divmod(end.year * 12 + end.month - 1 - months, 12)
        last = calendar.monthrange(year, month + 1)[1]
        return datetime.date(year, month + 1, min(last, end.day)) + datetime.timedelta(days=1)
    raise ValueError("a window is counted in days, months or years, not %r" % unit)


class _TreeProblem(ValueError):
    """A tree that can't be walked (NB63 round 12): `what` with %s for the node it is at, so a reader with an audience
    names the node through _named; str() is the plain message (tree_closure, a metadata surface)."""

    def __init__(self, tree, what, node):
        self.tree, self.what, self.node = tree, what, node
        super().__init__("tree %s: %s" % (tree, what % node))


def _tree_readable(conn, tree, root, audience):
    """May `audience` walk `tree` from `root` (NB63 round 12, Antigravity R11-B1): the widest audience always may (it is
    told what is wrong with a tree); below it the node must be a reference _ref reads to this tree, and a tree of a declared
    kind must have the kind and its `parent` attribute readable (the field gate of every field reading it), so every node
    walked, all of that kind, is; a tree no field reads (a code list) is open; a model kind (field, flag, mart, ...) is no
    tree; an unknown or missing tree is closed. Restricted, unknown and missing read the same."""
    if audience == max(AUDIENCE, key=AUDIENCE.get):
        return True
    ref = _ref(conn, root)
    if ref is None or ref[0] != tree or tree in MODEL_ENTITY_KINDS:
        return False
    if tree in _kinds_declared(conn):
        return _kind_readable(conn, tree, audience) and _readable(conn, "parent", tree, audience)
    return tree in _tree_kinds(conn)


def _tree_parents(conn, tree, known_at, valid_on):
    if not re.fullmatch(r"[a-zA-Z_][\w.-]*", tree):
        raise ValueError("invalid tree name")
    query = ("SELECT DISTINCT entity, value FROM store WHERE entity GLOB :tree AND attr='parent' "
             "AND approval='approved' AND learned_at <= :k AND (superseded_at IS NULL OR superseded_at > :k)")
    if valid_on:
        query += " AND " + covers_day("", ":v")
    parents = {}
    for child, parent in conn.execute(query, dict(tree=tree + ":*", k=known_at, v=valid_on)):
        if not parent or not parent.startswith(tree + ":"):
            raise _TreeProblem(tree, "%s has a parent outside the tree", child)
        if child in parents:
            raise _TreeProblem(tree, "%s has two parents on this date", child)
        parents[child] = parent
    checked = set()
    for node in parents:
        seen = set()
        while node in parents and node not in checked:
            if node in seen:
                raise _TreeProblem(tree, "a cycle at %s", node)
            seen.add(node)
            node = parents[node]
        checked.update(seen)
    return parents


def tree_closure(conn, tree, known_at=None, valid_on=None):
    """Build a connection-local snapshot of approved parent edges, including depth zero.
    Internal metadata surface. The caller owns the returned temp table and drops it after use.
    """
    k_at = _cutoff(conn, known_at)   # C97R2-04: the one cutoff (NB66), and '' is refused, not read as now
    parents = _tree_parents(conn, tree, k_at, valid_on)
    # Break-it B2 (Antigravity): every node of the tree is in the closure at depth zero, also a lone root and a node
    # whose parent link has ended on this date, so the closure agrees with under()
    nodes = {e for (e,) in conn.execute("SELECT DISTINCT entity FROM store WHERE entity GLOB ? AND approval = 'approved'"
                                        " AND learned_at <= ? AND (superseded_at IS NULL OR superseded_at > ?)",
                                        (tree + ":*", k_at, k_at))}

    def rows():
        for child in sorted(set(parents) | set(parents.values()) | nodes):
            node, depth = child, 0
            while node:
                yield node, child, depth
                node, depth = parents.get(node), depth + 1

    _ks_seq["n"] += 1
    table = "temp.tree_%d" % _ks_seq["n"]
    conn.execute("SAVEPOINT build_tree")
    try:
        conn.execute("CREATE TEMP TABLE %s(ancestor TEXT, descendant TEXT, depth INTEGER, "
                     "PRIMARY KEY(ancestor, descendant)) WITHOUT ROWID" % table)
        conn.executemany("INSERT INTO %s VALUES(?,?,?)" % table, rows())
    except Exception:
        conn.execute("ROLLBACK TO build_tree")
        raise
    finally:
        conn.execute("RELEASE build_tree")
    return table


_NUM = re.compile(r"[+-]?(?:[0-9]+(?:[.][0-9]*)?|[.][0-9]+)(?:[eE][+-]?[0-9]+)?")


def _path_amounts(conn, job, args):
    """Round F path aggregates (sum_via, min_via, max_via), run after the audience gate. Amounts are compared exactly
    (Decimal, as every money answer is), never as SQLite REAL, so 0.1 + 0.2 equals 0.3. Each reached fact counts once.
    The same amount written two ways (60.0 and 60.00) is one amount (B3); two different amounts on one fact refuse the
    question rather than letting 'not' flip the subject; a fact with no amount disqualifies its subject. Returns a
    refusal or None, and fills job['table']."""
    if not job["is_num"]:
        return "a path measure must be a number: %s" % job["measure"]
    if not _NUM.fullmatch(str(job["want"])):
        return "a path amount is compared with a number"
    amounts = {}
    for fact, value in conn.execute(job["amounts"], args):
        if value is None or not _NUM.fullmatch(str(value)):
            continue
        amounts.setdefault(fact, set()).add(Decimal(str(value)))
    for fact, vals in sorted(amounts.items()):
        if len(vals) > 1:
            return "%s has conflicting %s amounts" % (fact, job["measure"])
    per = {}
    for s_key, fact in conn.execute("SELECT DISTINCT s, c FROM (%s)" % job["reached"], args):
        per.setdefault(s_key, []).append(amounts.get(fact))
    limit = Decimal(str(job["want"]))
    keep = []
    for s_key, vals in per.items():
        if any(v is None for v in vals):
            continue
        dec = [next(iter(v)) for v in vals]
        total = sum(dec, Decimal(0)) if job["aggregate"] == "sum" else (min(dec) if job["aggregate"] == "min" else max(dec))
        if {"=": total == limit, "!=": total != limit, "<": total < limit, "<=": total <= limit,
                ">": total > limit, ">=": total >= limit}[job["op"]]:
            keep.append((s_key,))
    conn.execute("CREATE TABLE %s(entity TEXT PRIMARY KEY)" % job["table"])
    conn.executemany("INSERT INTO %s VALUES (?)" % job["table"], keep)
    return None


@_audience_output
def keyset(conn, expr, kind, known_at=None, audience="internal", valid_on=None, _use=None):
    """See _keyset. Break-it F02 (Antigravity): the temp tables of hop filters live only while their key set is built,
    whether it succeeds or is refused, so a refused question leaves nothing behind on the connection."""
    hop_tables = []
    try:
        return _keyset(conn, expr, kind, known_at, audience, valid_on, _use, hop_tables)
    finally:
        for t in hop_tables:
            conn.execute("DROP TABLE IF EXISTS %s" % t)


def _keyset(conn, expr, kind, known_at=None, audience="internal", valid_on=None, _use=None, _hop_tables=None, _parse_only=False):
    """A Boolean key filter on the tall side: which `kind` keys have, or lack, values or metadata. Atoms:
        first_seen(key_attribute,window)  first approved appearance of the named key attribute through valid_on
        has(attr)  lacks(attr)  held(attr)  attr = v  attr != v  attr < v (also <=, >, >=)  attr in (a|b|c)
        origin(attr) = observed|inferred|inherited|supplied   approval(attr) = approved|proposed
        anyattr(metakey=value)   e.g. anyattr(unit=USD): keys with any attribute whose dictionary entry says so
        flag(name) or flag:name  a governed key-list flag admitted on a flag: entity (marks-only narrowing snapshot)
        via(step/step/attr) = v   (or != < <= > >=) a path through relationships: 'a' follows this kind's key attribute a forwards, '~a'
            follows another kind's key attribute a backwards to here; the last part is compared. Without '= v', every
            part is a step and the atom keeps keys that reach anything, e.g. via(~prior_version): later adjusted.
            Round F: a step may carry a hop filter in braces, a key set on the kind that step reaches, e.g.
            via(~member_key{relation in (sibling|parent)}/relative_key{via(~member_key{admit_date within 30 days})}).
            A path that ends on the kind it started from never reaches the starting key itself (no self-relatives).
        count_via(steps) >= 2 or sum_via(steps/paid) > 100 (also min_via, max_via).
            Each subject counts a reached fact once. Amounts require one approved numeric value per reached fact.
        attr within N days|months|years   a date in the window that ends on the question's as-of date (valid_on or known_at)
        attr in valueset(name) or valueset(name, date_attr)   membership in a value set (vsm: rows), on the fact's own date if named
        under(attr, tree:node)   the value is that node or below it in a tree of `parent` rows (cycles and two parents refused)
    combined with and, or, not and parentheses. Evaluated as of `known_at` (and on `valid_on`, if given) with set
    operations (INTERSECT, UNION, EXCEPT), so 'lacks' and 'not' are exact on a tall store. Every attribute an atom
    reads must be readable by the audience (deny by default). Returns the key set as a temp table, its count and the
    count for each atom, for an interface to draw.
    With _parse_only (NB63 round 11, Antigravity R10-B2), the same parser reads the expression and nothing runs: no
    audience check, no clock, and no store read to resolve an anyattr() (typed comparisons may still read term metadata
    to type their value; Codex, PR 87). It returns {"status": "parsed", "names": [...], "anyattrs": [(key, value)...]}, every attribute (term:) and flag
    (flag:) the text names, hop filters included: the names _expr_entities gives every gate of a stored expression, and
    "trees": the (tree, node) pairs under() walks, which the gate clears as keyset() does (_tree_readable; NB63 round 14, H6). Each anyattr()'s key and
    value are only recorded: the gate reads the dictionary for them later (_anyattr_shown). At 71c4cf9b the parser itself
    ran a dictionary SELECT per anyattr() (Codex, PR 87)."""
    if _parse_only:
        kind = kind or "x"
    else:
        known_at = _cutoff(conn, known_at)
    if not _parse_only and (not re.match(r"^[a-z_][a-z0-9_]*$", kind or "") or kind not in _kinds_declared(conn)):
        return {"status": "'%s' is not a declared entity kind" % kind if re.match(r"^[\w.-]{1,40}$", kind or "") else "not a declared entity kind",
                "kind": kind, "expr": expr}
    asof = "learned_at <= :k AND (superseded_at IS NULL OR superseded_at > :k)"
    if valid_on:
        asof += " AND " + covers_day("", ":v")
    base = "(SELECT * FROM store WHERE %s AND approval = 'approved' AND entity GLOB %s)" % (asof, _kind_like(kind))
    any_base = "(SELECT * FROM store WHERE %s AND entity GLOB %s)" % (asof, _kind_like(kind))
    term_base = "(SELECT * FROM store WHERE %s AND approval = 'approved' AND entity GLOB 'term:*')" % asof
    every = "SELECT DISTINCT entity FROM %s" % base
    args = {"k": known_at, "v": valid_on}
    attrs, atoms, flags, path_attrs, hop_attrs, leaf_attrs, via_targets, flag_refs, served = set(), [], {}, [], [], [], set(), [], {"tall"}
    any_pairs = set()   # each anyattr()'s (key, value), read only by the parser (SIB-05)
    own_pairs = set()   # C100-06: the anyattr() pairs of this expression's own atoms, read on `kind` (not a hop filter's)
    graph = not _parse_only and ((_use == "graph") or (_use is None and _aux(conn, "graph", known_at, audience, valid_on, kind) is not None))
    index = not _parse_only and ((_use == "inverted_index") or (_use is None and _aux(conn, "inverted_index", known_at, audience, valid_on, kind) is not None))
    if valid_on:
        graph = index = False   # the generated graph and index hold every validity span
    try:
        lifted_expr, hop_texts = _lift_hop_filters(expr)
        toks = _tokens(lifted_expr)
    except ValueError as e:
        return {"status": str(e), "kind": kind, "expr": expr}
    pos = {"i": 0}
    deferred = []    # B1: path amounts, read only after the audience gate
    hop_flags = {}   # F02: key flags read inside hop filters, with their versions
    hop_trees = set()   # NB63 round 12: the tree nodes hop filters read (each cleared by its own keyset)
    hop_sets = []   # Round F: the nested key set of each hop filter, for the receipt and the mart check
    hop_named = []   # NB63 round 11: with _parse_only, the names each hop filter's own expression reads
    trees = []   # NB63 round 12, R11-B1: each under()'s (tree, node), hop filters' included: read only once the audience may

    def as_of():   # parsing reads no clock: a window is still checked, on a fixed day
        return datetime.date(2000, 1, 1) if _parse_only else _as_of_day(known_at, valid_on)

    def peek():
        return toks[pos["i"]].lower() if pos["i"] < len(toks) else None

    def take():
        pos["i"] += 1
        return toks[pos["i"] - 1]

    def param(v):
        name = "p%d" % len(args)
        args[name] = v
        return ":" + name

    numeric_reads = set()
    numeric_literals = []

    def numeric(attr, entity_kind):
        if (k._term(conn, attr) or {}).get("type") in ("decimal", "integer"):
            numeric_reads.add((entity_kind, attr))
            return True
        return False

    def valid_number(value):
        # SQLite accepts a numeric prefix and silently casts other text to zero.
        return (re.fullmatch(r"[+-]?(?:[0-9]+(?:[.][0-9]*)?|[.][0-9]+)(?:[eE][+-]?[0-9]+)?", str(value))
                and abs(float(value)) < float("inf"))

    def number_param(value):
        numeric_literals.append(value)
        return param(value)

    def typed(attr, value, entity_kind):
        if numeric(attr, entity_kind):   # blind review BUG-05: exact, as Decimal, never as SQLite REAL
            return "decimal_cmp(value, %s)" % number_param(value), "0"
        return "value", param(value)

    def key_flag_atom(tok, raw_name):
        name = raw_name.strip()
        if name.lower().startswith("flag:"):
            name = name[5:].strip()
        if not name:
            raise ValueError("flag() needs a name")
        ent = "flag:" + name
        placeholder = "__KF_TABLE_%d__" % len(flag_refs)
        flag_refs.append((tok, ent, placeholder))
        sql = "SELECT entity FROM %s INTERSECT %s" % (placeholder, every)
        atoms.append((tok, sql))
        return sql

    def atom():
        tok = take()
        m = re.match(r"^(first_seen|has|lacks|held|origin|approval|anyattr|via|[a-z]+_via|flag|under)\s*\((.*)\)$", tok, re.I)
        if m:
            fn, arg = m.group(1).lower(), m.group(2).strip()
            if fn == "first_seen":
                attr, window = (part.strip() for part in arg.split(","))
                if not re.fullmatch(r"[a-zA-Z_][\w.:-]*", attr):
                    raise ValueError("expected a key attribute")
                start, end = _first_window(window, as_of().isoformat())   # F07: known_at alone is an as-of date too
                attrs.add(attr)
                field_param = param(attr)
                # Current membership respects both clocks. History includes replaced versions
                # of this same permitted attribute, never attributes outside the mart.
                sql = ("SELECT DISTINCT entity FROM %s WHERE attr = %s INTERSECT "
                       "SELECT entity FROM store WHERE entity GLOB %s AND attr = %s "
                       "AND approval = 'approved' AND learned_at <= :k GROUP BY entity "
                       "HAVING substr(min(learned_at),1,10) BETWEEN %s AND %s"
                       % (base, field_param, param(kind + ":*"), field_param, param(start), param(end)))
                atoms.append(("%s [%s..%s]" % (tok, start, end), sql))
                return sql
            if fn == "via" or fn.endswith("_via"):
                return via(tok, arg, fn)
            if fn == "under":
                return under(tok, arg)
            if fn == "flag":
                return key_flag_atom(tok, arg)
            if fn == "anyattr":
                key, val = [x.strip() for x in arg.split("=", 1)]
                if re.search(r"\{#\d+\}", key + val):   # ANY-02 on PR 87: a {...} here was lifted as a hop filter; no anyattr() reads one
                    raise ValueError("anyattr() takes a plain key and value, not a {...} filter")
                # Codex 928 + C08: resolve and match approved dictionary terms as of known_at/valid_on, so historical
                # anyattr() answers stay invariant to later dictionary edits and gates cover historical attributes too.
                # The text names a dictionary key and value, no attribute: parsing reads nothing (NB63 round 11)
                # Antigravity's PR 87 siblings (SIB-05) and its recheck (BYP-01 to 03): the parser records each anyattr()'s
                # key and value, and a stored expression holding one (a mart_scope, a proposal) is shown only where
                # _anyattr_shown passes, the rule keyset() applies at run time. Naming every matched term instead
                # closed an open expression once any restricted term shared the key and value (BYP-03).
                if _parse_only:
                    any_pairs.add((key, val))
                    own_pairs.add((key, val))
                matched = [] if _parse_only else sorted(r[0][5:] for r in conn.execute(
                    "SELECT DISTINCT t.entity FROM %s t WHERE t.attr = :ak AND t.value = :av"
                    " AND EXISTS (SELECT 1 FROM %s b WHERE b.attr = substr(t.entity, 6))" % (term_base, base),
                    {"ak": key, "av": val, "k": known_at, "v": valid_on}))
                # Antigravity R8-N1 (Morning Terrain 12-28): which attributes a dictionary key and value match is itself
                # restricted data. Below the widest audience anyattr() ranges over the attributes the audience reads on
                # the kind whose term it may list (SIB-03/04: a term read on another kind, or by a pending field, is
                # restricted although the attribute is readable here) and whose value for that key it may see (SIB-01/02:
                # a period_anchor or deprecated_by naming a restricted entity). One that matches none of them reads as
                # deny by default, as a restricted match did, so the answer is the same with or without restricted data.
                # A key the dictionary doesn't declare for a term (MODEL_ATTRS) is no metadata anyattr() reads below the
                # widest audience (SIB-02: a deprecated_by set on a term, a field's attribute, named a restricted term by
                # its text alone, and no reader takes a name from text).
                if not _parse_only and audience != max(AUDIENCE, key=AUDIENCE.get):
                    declared = _attr_name(key) in MODEL_ATTRS.get("term", ())
                    matched = [a for a in matched if declared and _readable(conn, a, kind, audience) and _listable(conn, "term:" + a, audience)
                               and _ref_shown(conn, "term:" + a, key, val, audience) == val]
                    if not matched:
                        raise _HopRefused("%s: deny by default" % _placeholder("term:x", audience))
                attrs.update(matched)
                sql = ("SELECT DISTINCT b.entity FROM %s b WHERE b.attr IN (%s)"
                       % (base, ", ".join(param(a) for a in matched) or "NULL"))
                atoms.append((tok, sql))
                return sql
            attrs.add(arg)
            if fn == "has":
                sql = "SELECT DISTINCT entity FROM %s WHERE attr = %s AND value IS NOT NULL" % (base, param(arg))
            elif fn == "lacks":
                sql = "%s EXCEPT SELECT DISTINCT entity FROM %s WHERE attr = %s AND value IS NOT NULL" % (every, base, param(arg))
            elif fn == "held":
                span = covers_day("", ":v") + " AND " if valid_on else ""
                sql = ("SELECT DISTINCT entity FROM sem_holds WHERE " + span +
                       "attr = %s AND entity GLOB %s AND held_at <= :k"
                       " AND (closed_at IS NULL OR closed_at > :k)" % (param(arg), _kind_like(kind)))
                sql += " INTERSECT " + every
            else:
                if take() != "=":
                    raise ValueError("%s(...) needs = value" % fn)
                col = "origin" if fn == "origin" else "approval"
                want = take()
                if fn == "approval" and want != "approved":
                    flags["exploration"] = True   # Codex 928: proposed provenance is exploration, never a governed filter
                src = base if fn == "origin" else any_base
                sql = "SELECT DISTINCT entity FROM %s WHERE attr = %s AND %s = %s" % (src, param(arg), col, param(want))
                if fn == "approval" and want != "approved":
                    sql += " INTERSECT " + every
                tok = "%s %s" % (tok, toks[pos["i"] - 1])
            atoms.append((tok, sql))
            return sql
        if tok.lower().startswith("flag:"):
            if peek() in ("=", "!=", "<", "<=", ">", ">=", "in"):
                raise ValueError("flag reference %r takes no operator" % tok)
            return key_flag_atom(tok, tok)
        attr = tok
        attrs.add(attr)
        op = take().lower()
        if op == "within":
            n_raw, unit = take(), take()
            if not re.fullmatch(r"[0-9]{1,5}", str(n_raw)):
                raise ValueError("within needs a whole number of days, months or years")
            end = as_of()
            start = _window_start(end, int(n_raw), str(unit))
            sql = ("SELECT DISTINCT entity FROM %s WHERE attr = %s AND value GLOB '[0-9][0-9][0-9][0-9]-[0-9][0-9]-[0-9][0-9]*'"
                   " AND substr(value, 1, 10) BETWEEN %s AND %s" % (base, param(attr), param(start.isoformat()), param(end.isoformat())))
            atoms.append(("%s within %s %s [%s..%s]" % (attr, n_raw, unit, start, end), sql))
            return sql
        if op == "in" and re.match(r"^valueset\s*\(", str(peek() or "")):
            vm = re.match(r"^valueset\s*\((.*)\)$", str(take()), re.I)
            vparts = [x.strip() for x in vm.group(1).split(",")] if vm else []
            if not vparts or not vparts[0] or len(vparts) > 2:
                raise ValueError("valueset(name) or valueset(name, date_attr)")
            vname = vparts[0]
            # Break-it F05 (Antigravity): a member counts only inside the spans of both its code row and its valueset
            # row, and the fact's date must be a date
            members = ("SELECT c.value AS code, c.valid_from AS f1, c.valid_to AS t1, v.valid_from AS f2, v.valid_to AS t2"
                       " FROM store c JOIN store v ON v.entity = c.entity AND v.attr = 'valueset' AND v.value = %s"
                       " AND v.approval = 'approved' AND v.learned_at <= :k AND (v.superseded_at IS NULL OR v.superseded_at > :k)"
                       " WHERE c.entity GLOB 'vsm:*' AND c.attr = 'code'"
                       " AND c.approval = 'approved' AND c.learned_at <= :k AND (c.superseded_at IS NULL OR c.superseded_at > :k)"
                       % param(vname))
            def on(day):
                return " AND ".join("(m.%s IS NULL OR m.%s <= %s) AND (m.%s IS NULL OR %s <= m.%s)" % (f, f, day, t, day, t)
                                    for f, t in (("f1", "t1"), ("f2", "t2")))
            if len(vparts) == 2:   # membership on the fact's own date: a code added to the set later never reaches back
                dattr = vparts[1]
                attrs.add(dattr)
                sql = ("SELECT DISTINCT b.entity FROM %s b JOIN %s d ON d.entity = b.entity AND d.attr = %s"
                       " AND d.value GLOB '[0-9][0-9][0-9][0-9]-[0-9][0-9]-[0-9][0-9]*' JOIN (%s) m"
                       " ON m.code = b.value AND %s WHERE b.attr = %s"
                       % (base, base, param(dattr), members, on("substr(d.value, 1, 10)"), param(attr)))
            else:   # no fact date named: membership on the question's as-of date, never on every span at once
                day = param(as_of().isoformat())
                sql = ("SELECT DISTINCT entity FROM %s WHERE attr = %s AND value IN (SELECT m.code FROM (%s) m WHERE %s)"
                       % (base, param(attr), members, on(day)))
            atoms.append(("%s in valueset(%s)" % (attr, ", ".join(vparts)), sql))
            return sql
        if op == "in":
            if take() != "(":
                raise ValueError("in needs (a|b|c)")
            vals = []
            while peek() != ")" or isinstance(toks[pos["i"]], _Literal):
                item = take()
                vals.extend([str(item)] if isinstance(item, _Literal) else [v for v in item.split("|") if v])
            take()
            if numeric(attr, kind):
                sql = "SELECT DISTINCT entity FROM %s WHERE attr = %s AND (%s)" % (
                    base, param(attr), " OR ".join("decimal_cmp(value, %s) = 0" % number_param(v) for v in vals))
            elif index:
                served.add("inverted_index")
                sql = "SELECT DISTINCT entity FROM si_values WHERE kind = %s AND attr = %s AND value IN (%s)" % (
                    param(kind), param(attr), ", ".join(param(v) for v in vals))
            else:
                sql = "SELECT DISTINCT entity FROM %s WHERE attr = %s AND value IN (%s)" % (base, param(attr), ", ".join(param(v) for v in vals))
            atoms.append(("%s in (%s)" % (attr, "|".join(vals)), sql))
            return sql
        if op not in ("=", "!=", "<", "<=", ">", ">="):
            raise ValueError("unknown operator %r" % op)
        c, v = typed(attr, take(), kind)
        if index and op == "=" and c == "value":
            served.add("inverted_index")
            sql = "SELECT DISTINCT entity FROM si_values WHERE kind = %s AND attr = %s AND value = %s" % (param(kind), param(attr), v)
        else:
            sql = "SELECT DISTINCT entity FROM %s WHERE attr = %s AND %s %s %s" % (base, param(attr), c, op, v)
        atoms.append(("%s %s %s" % (attr, op, toks[pos["i"] - 1]), sql))
        return sql

    paths = {}

    def under(tok, arg):
        uparts = [x.strip() for x in arg.split(",")]
        if len(uparts) != 2 or ":" not in uparts[1]:
            raise ValueError("under(attr, tree:node)")
        attr, root = uparts
        tree = root.split(":", 1)[0]
        # Break-it F04 (Antigravity): names are exact (no GLOB wildcards), the tree is only checked once the audience
        # may read the attribute (so a refusal can't leak the tree's shape), and a value that already carries the
        # tree's prefix (an entity key such as org:clinic1) is not prefixed twice
        if not re.fullmatch(r"[A-Za-z_][\w]*", attr) or not re.fullmatch(r"[A-Za-z_][\w.-]*:[\w.-]+", root):
            raise ValueError("under(attr, tree:node) takes plain names")
        attrs.add(attr)
        trees.append((tree, root))   # NB63 round 12, R11-B1: the node and its tree are read too; the gate after parsing clears them
        parents = ("SELECT entity, value FROM store WHERE entity GLOB %s AND attr = 'parent' AND approval = 'approved'"
                   " AND %s" % (param(tree + ":*"), asof))
        walk = ("WITH RECURSIVE d(n) AS (SELECT %s UNION SELECT p.entity FROM (%s) p JOIN d ON p.value = d.n) "
                % (param(root), parents))
        pre = param(tree + ":")
        sql = ("SELECT DISTINCT entity FROM %s WHERE attr = %s AND (CASE WHEN substr(value, 1, length(%s)) = %s THEN value"
               " ELSE %s || value END) IN (%s SELECT DISTINCT n FROM d)" % (base, param(attr), pre, pre, pre, walk))
        atoms.append((tok, sql))
        return sql

    def hop_filter(text, on_kind, label):
        if _parse_only:   # the filter's own expression, read by the same parser; nothing runs
            sub = _keyset(conn, text, on_kind, audience=audience, _parse_only=True)
            if sub["status"] != "parsed":
                raise ValueError("hop %s: %s" % (label, sub["status"]))
            hop_named.extend(sub["names"])
            trees.extend(sub["trees"])   # NB63 round 15, Antigravity R14-B3: and the trees it walks, nested hops' included
            any_pairs.update(sub.get("anyattrs") or ())   # Antigravity ANY-01 on PR 87: and its anyattr() pairs, nested hops' included
            return "SELECT entity FROM temp.parsed"
        sub = keyset(conn, text, on_kind, known_at=known_at, audience=audience, valid_on=valid_on, _use="tall")
        if sub["status"] != "ok":
            raise _HopRefused("hop %s: %s" % (label, sub["status"]))
        for kk, a in sub.get("data_pairs") or []:   # read like data: the audience gate and the mart boundary see them
            if (a, kk) not in path_attrs:
                path_attrs.append((a, kk))
            leaf_attrs.append((kk, a))
        for kk, a in sub.get("hop_pairs") or []:
            hop_attrs.append((kk, a))
        hop_sets.append({"hop": label, "kind": on_kind, "filter": text, "count": sub["count"], "of": sub["of"]})
        hop_sets.extend(dict(h, within=label) for h in sub.get("hop_filters") or [])   # nested hops keep their place
        # F02: a hop that reads proposed rows makes the whole answer exploration, and its key flags are named
        if sub.get("exploration"):
            flags["exploration"] = True
        via_targets.update(sub.get("via_targets") or [])   # B4: the mart check sees the kinds a hop reaches
        hop_flags.update(sub.get("flag_versions") or {})
        hop_flags.update({f: hop_flags.get(f) for f in sub.get("flags") or []})
        hop_trees.update(sub.get("trees") or [])
        if _hop_tables is not None:
            _hop_tables.append(sub["table"])
        return "SELECT entity FROM %s" % sub["table"]

    def via(tok, arg, fn):
        parts = [x.strip() for x in arg.split("/") if x.strip()]
        final = want = aggregate = measure = None
        if fn != "via":
            with Path(__file__).with_name("path_aggregates.csv").open(encoding="utf-8") as f:
                rule, = [r for r in csv.DictReader(f) if r["atom"] == fn]
            aggregate = rule["operation"]
            if aggregate not in ("count", "sum", "min", "max"):
                raise ValueError("unknown path operation")
            if rule["measure"] == "yes":
                measure = parts.pop()
            if peek() not in ("=", "!=", "<", "<=", ">", ">="):
                raise ValueError("a path aggregate needs a comparison")
        op = "="
        if peek() in ("=", "!=", "<", "<=", ">", ">="):
            op = take()
            want = take()
            if not aggregate:
                final = parts.pop()
            tok = "%s %s %s" % (tok, op, want)
        if not parts:
            raise ValueError("via() needs at least one step")
        # NB63 round 9, R8-B1: walk only the joins the audience may list (the edge gate: its join key on every kind it
        # joined from, every endpoint), so a step past a restricted join reads as a missing one and names no kind behind it
        edges = [] if _parse_only else _gated(conn, "sem_edges", audience, "SELECT edge, from_entity, to_entity, join_from FROM"
                                              " sem_edges WHERE kind = ? AND approval = 'approved'", (P + "joins",))
        cur, hops, filters = kind, [], {}
        for st in parts:
            fm = re.fullmatch(r"(~?[A-Za-z_][\w.:-]*)\{#([0-9]+)\}", st)
            if fm:
                st, filt = fm.group(1), hop_texts[int(fm.group(2))]
            else:
                filt = None
            back, a = st.startswith("~"), st.lstrip("~")
            hit = [e for e in edges if e["join_from"] == a and (e["to_entity"] if back else e["from_entity"]) == "kind:" + cur]
            if _parse_only:   # the step's name is read; which kind it reaches is the store's, not the text's
                hit = [{"from_entity": "kind:" + cur, "to_entity": "kind:" + cur}]
            elif len(hit) != 1 and not _listable(conn, "term:" + a, audience):
                # audience before diagnostics (R7-B1): a join key the audience can't list, missing or restricted, reads
                # as the attribute check would read it, before any parse or numeric error
                raise _HopRefused("%s: deny by default" % _placeholder("term:" + a, audience))
            if len(hit) != 1:
                raise ValueError("via: %d relationships for step %s from %s" % (len(hit), st, cur if cur == kind or _kind_readable(conn, cur, audience)
                                                                                 else _placeholder("kind:" + cur, audience)))
            nxt = (hit[0]["from_entity"] if back else hit[0]["to_entity"])[5:]
            hop_kind = nxt if back else cur
            path_attrs.append((a, hop_kind))   # the kind that holds the key attribute
            hop_attrs.append((hop_kind, a))
            hops.append((back, a, cur, nxt))
            if filt is not None:
                filters[len(hops) - 1] = hop_filter(filt, nxt, st)
            cur = nxt
        tall = "(SELECT * FROM store WHERE %s AND approval = 'approved')" % asof
        if final:
            path_attrs.append((final, cur))
            leaf_attrs.append((cur, final))
            c, v = typed(final, want, cur)
            target = "SELECT DISTINCT entity FROM %s WHERE entity GLOB %s AND attr = %s AND %s %s %s" % (
                tall, param(_kind_glob(cur)), param(final), c, op, v)
        else:
            via_targets.add(cur)
            target = None
        if graph:
            served.add("graph")
        edge_src = "g_edges" if graph else "(SELECT entity AS src, attr, value AS dst FROM %s WHERE value IS NOT NULL)" % tall
        def roots(prefix, target=None):
            # Every prefix projects to the original subject grain, even on reverse edges.
            if aggregate or any(step[3] == kind for step in prefix):
                return pairs(prefix, target)
            for i in range(len(prefix) - 1, -1, -1):   # walk back from the target to this kind's keys
                back, a, frm, to = prefix[i]
                if i in filters:   # Round F: a hop filter narrows the keys this step reaches
                    target = filters[i] if not target else "SELECT * FROM (%s) INTERSECT %s" % (target, filters[i])
                if back:   # to.a names a frm entity
                    target = "SELECT DISTINCT dst AS entity FROM %s WHERE attr = %s AND src GLOB %s%s" % (
                        edge_src, param(a), param(_kind_glob(to)), " AND src IN (%s)" % target if target else "")
                else:      # frm.a names a to entity
                    target = "SELECT DISTINCT src AS entity FROM %s WHERE attr = %s AND src GLOB %s%s" % (
                        edge_src, param(a), param(_kind_glob(frm)), " AND dst IN (%s)" % target if target else "")
            return "SELECT * FROM (%s) INTERSECT %s" % (target, every)

        def pairs(prefix, target=None, raw=False):
            # Round F: a path back to the starting kind keeps (start, reached) pairs, so the starting key never
            # counts as its own relative, even when bad data links it to itself
            walk = "SELECT entity AS s, entity AS c FROM (%s)" % every
            for i, (back, a, frm, to) in enumerate(prefix):
                if back:
                    walk = ("SELECT DISTINCT w.s, e.src AS c FROM (%s) w JOIN %s e ON e.dst = w.c AND e.attr = %s AND e.src GLOB %s"
                            % (walk, edge_src, param(a), param(_kind_glob(to))))
                else:
                    walk = ("SELECT DISTINCT w.s, e.dst AS c FROM (%s) w JOIN %s e ON e.src = w.c AND e.attr = %s"
                            % (walk, edge_src, param(a)))
                reached_key = "e.src" if back else "e.dst"
                if aggregate:
                    walk += " AND %s GLOB %s" % (reached_key, param(_kind_glob(to)))
                if to == kind:
                    walk += " AND w.s <> " + reached_key
                if i in filters:
                    walk += " AND %s IN (%s)" % (reached_key, filters[i])
            if target and len(prefix) == len(hops):
                walk = "SELECT * FROM (%s) WHERE c IN (%s)" % (walk, target)
            if raw:
                return walk
            return "SELECT DISTINCT s AS entity FROM (%s) WHERE s <> c" % walk
        sql = roots(hops, target)
        shown = lambda t: re.sub(r"\{#(\d+)\}", lambda m: "{%s}" % hop_texts[int(m.group(1))], t)   # F07: receipts show the filter
        tok = shown(tok)
        steps = [(shown(part), roots(hops[:i])) for i, part in enumerate(parts, 1)]
        if aggregate:
            reached = pairs(hops, raw=True)
            threshold = number_param(want)
            if measure:
                path_attrs.append((measure, cur))
                leaf_attrs.append((cur, measure))
                is_num = numeric(measure, cur)
                # Break-it B1 (Antigravity, second pass): nothing about the measure is checked or read until the whole
                # question has cleared the audience gate; the job below runs just before the key set is built
                amounts = "SELECT entity, value FROM %s WHERE attr = %s" % (tall, param(measure))
                _ks_seq["n"] += 1
                agg_table = "temp.agg_%d" % _ks_seq["n"]
                deferred.append(dict(table=agg_table, reached=reached, amounts=amounts, op=op, want=want,
                                     aggregate=aggregate, is_num=is_num, measure=measure))
                sql = "SELECT entity FROM %s" % agg_table
            else:
                sql = ("SELECT entity FROM (%s) LEFT JOIN (%s) ON s = entity GROUP BY entity HAVING decimal_cmp(COUNT(c), %s) %s 0"
                       % (every, reached, threshold, op))
            steps = [(tok, sql)]   # B5: a count or sum is not a funnel of its path's prefixes
        if final:
            steps.append(("%s %s %s" % (final, op, want), sql))
        paths[len(atoms)] = steps
        atoms.append((tok, sql))
        return sql

    def factor():
        if peek() == "not":
            take()
            return "%s EXCEPT SELECT * FROM (%s)" % (every, factor())
        if peek() == "(":
            take()
            e = expression()
            if take() != ")":
                raise ValueError("missing )")
            return "SELECT * FROM (%s)" % e
        return atom()

    def term():
        left = factor()
        while peek() == "and":
            take()
            left = "SELECT * FROM (%s) INTERSECT SELECT * FROM (%s)" % (left, factor())
        return left

    def expression():
        left = term()
        while peek() == "or":
            take()
            left = "SELECT * FROM (%s) UNION SELECT * FROM (%s)" % (left, term())
        return left

    try:
        sql = expression()
        if pos["i"] != len(toks):
            raise ValueError("unexpected %r" % toks[pos["i"]])
    except _HopRefused as e:
        return {"status": str(e), "kind": kind, "expr": expr}
    except (ValueError, IndexError, OverflowError, OSError) as e:
        return {"status": "can't read the expression: %s" % e, "kind": kind, "expr": expr}
    if _parse_only:
        return {"status": "parsed", "anyattrs": sorted(any_pairs), "own_attrs": sorted(attrs), "own_anyattrs": sorted(own_pairs),
                "names": sorted({"term:" + a for a in attrs} | {"term:" + a for a, _k in path_attrs}
                                                    | {ent for _t, ent, _p in flag_refs} | set(hop_named)
                                                    | {n for t, root in trees for n in (root, "kind:" + t)}),
                "trees": sorted(set(trees))}
    if not attrs and not path_attrs and not flag_refs:
        return {"status": "the expression reads no attribute: nothing for the audience check to clear", "kind": kind, "expr": expr}
    resolved_flags, versions = {}, {}
    rev_k = data_revision(conn, known_at) if flag_refs else None
    for _tok, ent, _ph in flag_refs:
        if ent in resolved_flags:
            continue
        # NB63 round 8, R7-B1: a flag the audience can't list reads exactly as a missing one, whatever its level, and the
        # status names it by the one placeholder (the kind is the caller's own: flag(...))
        denied = {"status": "%s: deny by default" % _placeholder(ent, audience), "kind": kind, "expr": expr}
        if not _listable(conn, ent, audience):
            return denied
        _e, frows = _flag_store_rows(conn, ent, known_at, valid_on, versions)
        if not frows:
            return {"status": "no approved key flag named '%s'" % ent, "kind": kind, "expr": expr}
        sens = frows.get(P + "flag_sensitivity")
        # the one flag rule (NB63 round 5, R4-B1): the flag's gate as of known_at and valid_on, and today's (a restriction
        # applies retroactively), sensitivity and every flag field alike
        if (not sens or sens not in AUDIENCE or AUDIENCE[sens] > AUDIENCE[audience]
                or not _flag_readable(conn, ent, audience, known_at, valid_on=valid_on)):
            return denied
        fkind = frows.get(P + "flag_kind")
        if not fkind or fkind not in _kinds_declared(conn):
            return {"status": "'%s' has no valid entity kind" % ent, "kind": kind, "expr": expr}
        if fkind != kind:
            return {"status": "'%s' is on %s keys, not %s" % (ent, fkind, kind), "kind": kind, "expr": expr}
        parsed = _parse_flag_keys(frows.get(P + "flag_keys"), kind)
        if not parsed:
            return {"status": "'%s' has an invalid or mixed key list" % ent, "kind": kind, "expr": expr}
        rev_raw = frows.get(P + "flag_revision")
        if rev_raw is not None:
            try:
                frev = int(rev_raw)
            except ValueError:
                return {"status": "'%s' has an invalid flag_revision" % ent, "kind": kind, "expr": expr}
            if frev != rev_k:
                return {"status": "'%s' was bound at data revision %d, not %d; refresh the flag" % (ent, frev, rev_k),
                        "kind": kind, "expr": expr}
        for item in [x for x in (frows.get(P + "flag_fields") or "").split("|") if x]:
            finfo = field(conn, item)   # every flag field already passed the field gate in _flag_readable
            if finfo:
                if finfo.get("source_attr") and not finfo["source_attr"].startswith("@"):
                    path_attrs.append((finfo["source_attr"], finfo["entity_kind"]))
                    leaf_attrs.append((finfo["entity_kind"], finfo["source_attr"]))   # a flag's fields are read like data (Q1c mart check)
            else:
                attrs.add(item)
        resolved_flags[ent] = parsed
    for a, kk in sorted({(a, kind) for a in attrs} | set(path_attrs)):   # audience before anything runs: every attribute read
        sens = _attr_sensitivity(conn, a, kk)
        if sens is None or AUDIENCE[sens] > AUDIENCE[audience]:   # NB63 round 8, R7-B1: missing and unreadable read the same
            return {"status": "%s: deny by default" % _placeholder("term:" + a, audience), "kind": kind, "expr": expr}
    # NB63 round 12, R11-B1: a tree is read only where the audience may read it (_tree_readable: its kind, its parent
    # attribute, the node); below the widest audience a restricted, unknown or missing tree is one refusal, before any
    # parent row is read, so its shape (a cycle, two parents) is no oracle; a problem in a readable tree names it by _named
    for t, root in trees:
        if not _tree_readable(conn, t, root, audience):
            return {"status": "%s: deny by default" % _placeholder("tree:x", audience), "kind": kind, "expr": expr}
        try:
            _tree_parents(conn, t, known_at, valid_on)
        except _TreeProblem as e:
            return {"status": "can't read the expression: tree %s: %s" % (
                _named(conn, root, audience, t), e.what % _named(conn, e.node, audience)), "kind": kind, "expr": expr}
    # Check all permissions before reporting type errors in literals or stored values.
    if any(not valid_number(value) for value in numeric_literals):
        return {"status": "can't read the expression: expected a finite numeric value", "kind": kind, "expr": expr}
    for entity_kind, attr in sorted(numeric_reads):
        values = conn.execute("SELECT DISTINCT value FROM store WHERE " + asof +
                              " AND approval = 'approved' AND entity GLOB :pattern AND attr = :attr AND value IS NOT NULL",
                              dict(args, pattern=entity_kind + ":*", attr=attr))
        if any(not valid_number(value) for value, in values):
            return {"status": "invalid stored numeric value", "kind": kind, "expr": expr}
    conn.create_function("decimal_cmp", 2, _decimal_cmp)
    flag_tables = {}
    exec_sql = sql
    exec_atoms = list(atoms)
    try:
        if resolved_flags:
            served.add("key_flag")
            vis_attrs = sorted(a for (a,) in conn.execute("SELECT DISTINCT source_attr FROM sem_fields WHERE entity_kind = ?"
                                                          " AND approval = 'approved'", (kind,)).fetchall()
                               if a and not a.startswith("@") and _readable(conn, a, kind, audience))
            for ent, parsed in resolved_flags.items():
                if not vis_attrs:
                    return {"status": "'%s' names keys that are unknown or unreadable by '%s'" % (ent, audience),
                            "kind": kind, "expr": expr}
                _ks_seq["n"] += 1
                ftbl = "temp.kf_%d" % _ks_seq["n"]
                conn.execute("CREATE TABLE %s (entity TEXT PRIMARY KEY)" % ftbl)
                flag_tables[ent] = ftbl
                conn.executemany("INSERT INTO %s VALUES (?)" % ftbl, [(x,) for x in parsed])
                attr_ph = ",".join("?" * len(vis_attrs))
                bad_key = conn.execute(
                    "SELECT 1 FROM %s fk WHERE NOT EXISTS ("
                    "  SELECT 1 FROM store s"
                    "  WHERE s.entity = fk.entity AND s.attr IN (%s)"
                    "    AND s.learned_at <= ? AND (s.superseded_at IS NULL OR s.superseded_at > ?)"
                    "    AND s.approval = 'approved'"
                    ") LIMIT 1" % (ftbl, attr_ph), vis_attrs + [known_at, known_at]).fetchone()
                if bad_key:
                    return {"status": "'%s' names keys that are unknown or unreadable by '%s'" % (ent, audience),
                            "kind": kind, "expr": expr}
            for _tok, ent, placeholder in flag_refs:
                ftbl = flag_tables[ent]
                exec_sql = exec_sql.replace(placeholder, ftbl)
                exec_atoms = [(a, q.replace(placeholder, ftbl)) for a, q in exec_atoms]
        for job in deferred:   # B1: only now, with the audience cleared
            problem = _path_amounts(conn, job, args)
            if problem:
                return {"status": problem, "kind": kind, "expr": expr}
            if _hop_tables is not None:
                _hop_tables.append(job["table"])
        _ks_seq["n"] += 1
        table = "temp.ks_%d" % _ks_seq["n"]
        conn.execute("CREATE TABLE %s AS %s" % (table, exec_sql), args)
        n = conn.execute("SELECT COUNT(*) FROM %s" % table).fetchone()[0]
        total = conn.execute("SELECT COUNT(*) FROM (%s)" % every, args).fetchone()[0]
        counts = [{"atom": a, "count": conn.execute("SELECT COUNT(*) FROM (%s)" % q, args).fetchone()[0]} for a, q in exec_atoms]
        # Only after the entire expression has cleared the audience check.
        for index_in_atoms, steps in paths.items():
            receipt = counts[index_in_atoms]["hops"] = []
            before = total
            for i, (rule, query) in enumerate(steps):
                after = (counts[index_in_atoms]["count"] if i == len(steps) - 1 else
                         conn.execute("SELECT COUNT(*) FROM (%s)" % query, args).fetchone()[0])
                receipt.append({"rule": rule, "in": before, "out": after, "dropped": before - after})
                before = after
        sample = [r[0] for r in conn.execute("SELECT entity FROM %s ORDER BY entity LIMIT 10" % table)]
    finally:
        for ftbl in flag_tables.values():
            conn.execute("DROP TABLE IF EXISTS %s" % ftbl)
    return {"status": "ok", "kind": kind, "expr": expr, "count": n, "of": total, "atoms": counts,
            "attrs": sorted(attrs | {a for a, _ in path_attrs}), "flags": sorted(set(resolved_flags) | set(hop_flags)),
            "flag_versions": dict({f: v for f, v in hop_flags.items() if v is not None}, **versions),
            "data_pairs": sorted({(kind, a) for a in attrs} | set(leaf_attrs)),
            "hop_pairs": sorted(set(hop_attrs)), "via_targets": sorted(via_targets), "hop_filters": hop_sets,
            "trees": sorted({root for _t, root in trees} | hop_trees),
            "served_by": " + ".join(sorted(served)),
            # NB63 round 11: every name the key set reads is a bound parameter (param()), never spliced into the text, and
            # each was cleared by the audience check above; the SQL carries no reference to judge
            "sample": sample, "table": table, "sql": _SQL(exec_sql, ()), "exploration": bool(flags.get("exploration")),
            "label": "exploration key set (reads proposed provenance)" if flags.get("exploration") else "governed key set (tall side)",
            "universe": "approved %s rows as of %s%s; 'lacks' and 'not' are relative to the keys with at least one approved row"
                        % (kind, known_at, " valid on " + valid_on if valid_on else "")}


@_audience_output
def key_filter(conn, entity_kind, expr, cutoff=None, audience="internal", valid_on=None, record=True):
    """The interface's form of keyset(). expr is either the text grammar or a list of steps applied left to right:
    [{"op": "AND"|"OR"|"AND NOT", "attribute": a, "value": v}], where v may be a list (any of), None (has the
    attribute), or a dict {"lacks": True}, {"held": True}, {"origin": o}, {"approval": p}, {"cmp": "<", "value": v}.
    Returns {keys, count, of, atoms, expr, receipt}; the receipt is written like a query's."""
    if isinstance(expr, list):
        # Serialize operands separately from grammar for replay. keyset binds each decoded
        # literal through param(), including list items containing whitespace or pipes.
        def literal(value):
            return json.dumps(str(value), ensure_ascii=False)

        text = ""
        for i, st in enumerate(expr):
            name = st.get("flag") or st.get("attribute")
            value = st.get("value")
            if (not isinstance(name, str) or not re.fullmatch(r"[A-Za-z_][\w.:-]*", name)
                    or (st.get("op") or "AND").upper() not in ("AND", "OR", "AND NOT")
                    or (isinstance(value, dict) and "cmp" in value
                        and value["cmp"] not in ("=", "!=", "<", "<=", ">", ">="))):
                text = ""
                break
            if st.get("flag"):
                atom_s = "flag(%s)" % st["flag"]
            else:
                a, v = st["attribute"], st.get("value")
                if isinstance(v, dict) and v.get("lacks"):
                    atom_s = "lacks(%s)" % a
                elif isinstance(v, dict) and v.get("held"):
                    atom_s = "held(%s)" % a
                elif isinstance(v, dict) and ("origin" in v or "approval" in v):
                    kk = "origin" if "origin" in v else "approval"
                    atom_s = "%s(%s) = %s" % (kk, a, literal(v[kk]))
                elif isinstance(v, dict) and "cmp" in v:
                    atom_s = "%s %s %s" % (a, v["cmp"], literal(v["value"]))
                elif isinstance(v, list):
                    atom_s = "%s in (%s)" % (a, " ".join(literal(x) for x in v))
                elif v is None:
                    atom_s = "has(%s)" % a
                else:
                    atom_s = "%s = %s" % (a, literal(v))
            op = (st.get("op") or "AND").upper()
            if i == 0:
                text = ("not " if op == "AND NOT" else "") + atom_s
            else:
                text = "(%s) %s" % (text, {"AND": "and " + atom_s, "OR": "or " + atom_s, "AND NOT": "and not " + atom_s}[op])
        expr = text
    ks = keyset(conn, expr, entity_kind, known_at=cutoff, audience=audience, valid_on=valid_on)
    j = Joints(conn, "keyset", record, final="K4 receipt")
    bad_read = ks["status"].startswith("can't read")
    j.step("K1 read grammar", "refused" if bad_read else "pass", ks["status"] if bad_read else expr, "", "atoms, and/or/not")
    if not bad_read:
        cleared = ks.get("attrs", []) + ks.get("flags", [])
        ok = j.step("K2 audience", "pass" if ks["status"] == "ok" else "refused", ks["status"] if ks["status"] != "ok" else
                    "readable: %s" % ", ".join(cleared), "sem_fields", "every attribute and flag readable, before any count")
        if ok:
            j.step("K3 evaluate", "pass", "%s of %s keys%s" % (ks["count"], ks["of"], " (exploration)" if ks["exploration"] else "") + _flag_detail(ks),
                   "store (approved, as of cutoff)", "set operations")
    request = {"kind": entity_kind, "expr": expr, "cutoff": cutoff, "valid_on": valid_on}
    versions = _versions(conn, cutoff, audience)
    if valid_on:
        versions["valid_on"] = valid_on
    versions["receipt_hash"] = _receipt_hash({
        "request": request, "versions": versions, "status": ks["status"], "flags": ks.get("flag_versions"),
        "keys": _keys_hash(conn, ks["table"]) if ks["status"] == "ok" else None})
    out = j.finish(request, ks["status"], versions)
    if ks["status"] == "ok":
        out.update(keys=[r[0] for r in conn.execute("SELECT entity FROM %s ORDER BY entity" % ks["table"])],
                   count=ks["count"], of=ks["of"], atoms=ks["atoms"], attrs=ks["attrs"], flags=ks.get("flags", []),
                   universe=ks["universe"], exploration=ks["exploration"],
                   plan_keyset={"kind": entity_kind, "expr": expr, "valid_on": valid_on})
    _drop_keyset(conn, ks)
    return out


def _fact_pivot(kind, attrs, anchor):
    """Star and OBT share tall's NB68 rule. Keep all facts, even when no value covers the day.
    Without an anchor read every row. Multiple anchors make every fact column ambiguous."""
    day = "CASE WHEN attr = %s THEN value END" % _qs(anchor)
    src = ("SELECT entity, attr, value, valid_from, valid_to, COUNT(%s) OVER w AS n_days,"
           " MAX(%s) OVER w AS anchor_day FROM current WHERE entity GLOB %s AND approval='approved'"
           " WINDOW w AS (PARTITION BY entity)" % (day, day, _kind_like(kind)))
    cols = []
    for a in attrs:
        match = "attr = %s" % _qs(a)
        cols.append("CASE WHEN MAX(n_days) > 1 OR COUNT(CASE WHEN %s THEN 1 END) > 1 THEN X'05'"
                    " ELSE MAX(CASE WHEN %s THEN value END) END AS %s" % (match, match, _qi(a)))
    return ("SELECT entity, %s FROM (%s) WHERE attr = %s OR anchor_day IS NULL OR (%s) GROUP BY entity"
            % (", ".join(cols), src, _qs(anchor), covers_day("", "anchor_day")))


def build_star(conn, fact_kind, dim_kind, anchor_attr, join_attr, learned_at, audience="internal"):
    """Generate a star from the store: a dated dimension with surrogate keys (one row per entity and validity span),
    and a fact table whose rows carry the surrogate of the dimension row valid on the anchor date, chosen once at
    build. A conflict (two rows valid) or a gap (none) is recorded on the fact row, never resolved by guess."""
    rev = data_revision(conn)
    fa, da = _kind_attrs(conn, fact_kind), _kind_attrs(conn, dim_kind)
    ft, dt = "star_fact_" + fact_kind, "star_dim_" + dim_kind
    missing = [a for a in (join_attr, anchor_attr) if a not in fa]
    if missing:   # before anything is dropped: a star needs its key and its anchor date on the fact
        raise k.Refusal(["star: %s has no %s" % (fact_kind, " or ".join(missing))])
    for t in (ft, dt):
        conn.execute("DROP TABLE IF EXISTS " + _qi(t))
    cols = ", ".join("MAX(CASE WHEN attr=%s THEN value END) AS %s" % (_qs(a), _qi(a)) for a in da)
    conn.execute("CREATE TABLE %s AS SELECT ROW_NUMBER() OVER (ORDER BY entity, valid_from) AS dim_sk, entity, valid_from, valid_to, %s"
                 " FROM current WHERE entity GLOB %s AND approval='approved' GROUP BY entity, valid_from, valid_to"
                 % (_qi(dt), cols, _kind_like(dim_kind)))
    conn.execute("CREATE INDEX %s ON %s (entity)" % (_qi(dt + "_e"), _qi(dt)))
    conn.execute("CREATE INDEX %s ON %s (dim_sk)" % (_qi(dt + "_sk"), _qi(dt)))   # the reader's d.dim_sk = f.dim_sk
    conn.execute("CREATE TABLE %s AS SELECT p.*, NULL AS dim_sk, NULL AS _dim_state FROM (%s) p"
                 % (_qi(ft), _fact_pivot(fact_kind, fa, anchor_attr)))
    # Every fact row's dimension rows valid on its anchor date, in one set-based pass over the indexed dimension
    # (a per-row UPDATE scanned the whole fact table for each row: O(N^2), NB70). One hit: its key; none or two: a state.
    key, day = "f." + _qi(join_attr), "f." + _qi(anchor_attr)
    ambiguous = "(%s IS X'05' OR %s IS X'05')" % (key, day)
    hits = "FROM %s d WHERE d.entity = %s AND %s" % (_qi(dt), key, covers_day("d.", day))
    conn.execute("UPDATE %s AS f SET (dim_sk, _dim_state) = (SELECT CASE WHEN NOT %s AND COUNT(*) = 1 THEN MAX(d.dim_sk) END,"
                 " CASE WHEN %s THEN 'conflict' WHEN COUNT(*) = 0 THEN 'none' WHEN COUNT(*) = 1 THEN 'ok' ELSE 'conflict' END %s)"
                 % (_qi(ft), ambiguous, ambiguous, hits))
    rows = [("surface:star", kk, v) for kk, v in (
        ("tier", "S3"), ("form", "star"), ("sql_object", "%s|%s" % (ft, dt)), ("covers", "|".join(fa + da)),
        ("covers_kinds", "%s|%s" % (fact_kind, dim_kind)), ("built_at", str(rev)), ("clocks", "current"),
        ("approval_filter", "approved"), ("keeps_holds", "yes"), ("audience", audience),
        ("assumes", "%s.*|%s.~spans" % (fact_kind, dim_kind)), ("star_anchor", anchor_attr), ("witness", "proposed"))]
    admit_rows(conn, _next("star", conn), rows, learned_at, origin="observed", source="star-generator")
    _record_build(conn, "surface:star", rev, learned_at, fact_kind)
    return rev


# ---------------------------------------------------------------- polyglot: every architecture generated from the tall table
#
# One tall table is the source of truth. Each builder below generates one more architecture from it, registers a
# coverage contract (proposed until a witness against S0 passes for this build) and is read by the same planner:
#   snowflake        normalized dimensions, one table per kind, chained by keys (multi-hop paths)
#   obt              one big table: the fact with chosen columns of every related kind resolved at build
#   timeseries       one row per entity and calendar month (member-months), from validity spans
#   graph            every key-valued attribute as an edge (src, attr, dst), for path atoms in key sets: via(...)
#   inverted_index   attr -> value -> entity, for equality atoms in key sets
#   document         one nested JSON document per claim (its versions chain, member, provider, practice), for drill
# There is no cube: a rollup is just one more witnessed aggregate surface.

def _approved(conn, kind):
    """kind's approved current rows as entity -> attr -> [(value, valid_from, valid_to)]."""
    out = {}
    for e, a, v, vf, vt in conn.execute("SELECT entity, attr, value, valid_from, valid_to FROM current WHERE entity GLOB ?"
                                        " AND approval = 'approved' ORDER BY stmt_id", (_kind_glob(kind),)):
        out.setdefault(e, {}).setdefault(a, []).append((v, vf, vt))
    return out


def _valid_on(vf, vt, at):
    """The tall hop's test, in Python (covers_day): valid_from <= at <= valid_to, open ends allowed; no date means
    only undated rows."""
    day = at[:10] if at is not None else None   # a time finer than a day is read as its calendar day (covers_day)
    return (vf is None or (day is not None and vf <= day)) and (vt is None or (day is not None and day <= vt))


def _register(conn, name, contract, learned_at, source):
    rows = [("surface:" + name, kk, v) for kk, v in contract.items()]
    admit_rows(conn, _next(name, conn), rows + [("surface:" + name, "witness", "proposed")], learned_at, origin="observed", source=source)
    fact = None
    if contract["form"] in ("obt", "snowflake"):
        fact = contract["assumes"].split(".")[0]
    _record_build(conn, "surface:" + name, contract["built_at"], learned_at, fact)


def build_type3(conn, kind, attr, prior_day, current_day, learned_at):
    """Fixed comparison dates, one approved attribute per build. Keep gaps and overlaps explicit."""
    from datetime import date
    for day in (prior_day, current_day):
        if not re.fullmatch(r"\d{4}-\d{2}-\d{2}", day):
            raise ValueError("expected a calendar date")
        date.fromisoformat(day)
    if prior_day >= current_day or not _readable(conn, attr, kind, "restricted"):
        raise k.Refusal(["type 3 requires increasing dates and a governed attribute"])
    # The rows and their witness state must change together, even in autocommit mode.
    conn.execute("SAVEPOINT replace_type3")
    try:
        rev = _replace_type3(conn, kind, attr, prior_day, current_day, learned_at)
        conn.execute("RELEASE replace_type3")
    except BaseException:
        if conn.in_transaction:
            conn.execute("ROLLBACK TO replace_type3")
            conn.execute("RELEASE replace_type3")
        raise
    return rev


def _replace_type3(conn, kind, attr, prior_day, current_day, learned_at):
    rev = data_revision(conn)
    conn.execute("DROP TABLE IF EXISTS dim_type3")
    conn.execute("CREATE TABLE dim_type3(entity TEXT PRIMARY KEY, prior_value, prior_count, current_value, current_count)")

    def slot(spans, day):
        hits = [v for v, start, end in spans if _valid_on(start, end, day)]
        return (hits[0] if len(hits) == 1 else None, len(hits))

    for entity, attrs in _approved(conn, kind).items():
        if attr in attrs and entity.partition(":")[0] == kind:
            conn.execute("INSERT INTO dim_type3 VALUES (?,?,?,?,?)",
                         (entity, *slot(attrs[attr], prior_day), *slot(attrs[attr], current_day)))
    _register(conn, "type3", {
        "tier": "A", "form": "type3", "sql_object": "dim_type3", "covers": attr, "covers_kinds": kind,
        "comparison_days": prior_day + "|" + current_day, "built_at": str(rev), "clocks": "current",
        "approval_filter": "approved", "keeps_holds": "yes", "audience": "restricted", "assumes": ""},
        learned_at, "type3-generator")
    return rev


def witness_type3(conn, learned_at):
    """Compare both complete columns and their multiplicities with independent S0 calendar joins."""
    s, = _rows(conn, "SELECT * FROM sem_surfaces WHERE entity='surface:type3'")
    actual = {e: ((p, np), (c, nc)) for e, p, np, c, nc in conn.execute("SELECT * FROM dim_type3")}
    bad, n = [], 0
    for i, day in enumerate(s["comparison_days"].split("|")):
        expected = {e: (v, count) for e, v, count in conn.execute("""
            WITH spans AS (SELECT * FROM current WHERE approval='approved' AND attr=?
                           AND substr(entity,1,instr(entity,':')-1)=?),
                 keys AS (SELECT DISTINCT entity FROM spans)
            SELECT keys.entity, CASE WHEN count(s.entity)=1 THEN max(s.value) END, count(s.entity)
            FROM keys LEFT JOIN spans s ON keys.entity=s.entity AND """ + covers_day("s.", "?", "?") +
            " GROUP BY keys.entity", (s["covers"], s["covers_kinds"], day, day))}
        if expected != {e: slots[i] for e, slots in actual.items()}:
            bad.append(day)
        n += any(count == 1 for _, count in expected.values())
    verdict = "failed" if bad else ("passed" if n >= MIN_WITNESS else "proposed")
    set_witness(conn, "surface:type3", verdict, learned_at, s["built_at"], n)
    return bad


@_audience_output
def type3_keys(conn, kind, attr, prior_day, current_day, slot, value, audience):
    """Match only unambiguous values on the exact witnessed comparison."""
    s = _aux(conn, "type3", None, audience, None, kind)
    if (not s or s["covers"] != attr or s["comparison_days"] != prior_day + "|" + current_day
            or not _readable(conn, attr, kind, audience) or slot not in ("prior", "current")):
        raise k.Refusal(["no eligible type 3 comparison"])
    return {e for e, in conn.execute("SELECT entity FROM dim_type3 WHERE %s_count=1 AND %s_value=?" %
                                     (slot, slot), (value,))}


def _pivot_table(conn, table, kind):
    attrs = _kind_attrs(conn, kind)
    cols = ", ".join("MAX(CASE WHEN attr=%s THEN value END) AS %s" % (_qs(a), _qi(a)) for a in attrs)
    conn.execute("DROP TABLE IF EXISTS " + _qi(table))
    conn.execute("CREATE TABLE %s AS SELECT entity, %s FROM current WHERE entity GLOB %s AND approval='approved' GROUP BY entity"
                 % (_qi(table), cols, _kind_like(kind)))
    conn.execute("CREATE INDEX %s ON %s (entity)" % (_qi(table + "_e"), _qi(table)))
    return attrs


def build_snowflake(conn, fact_kind, kinds, learned_at, audience="internal"):
    """A snowflake: one table per kind, each dimension keyed to the next (claim -> provider -> practice). Only for kinds
    with no validity spans, which the contract assumes (kind.undated) so a later dated row retires it."""
    rev = data_revision(conn)
    tables, covers = {}, []
    for kind in [fact_kind] + list(kinds):
        tables[kind] = "sf_" + kind
        covers += _pivot_table(conn, tables[kind], kind)
    _register(conn, "snowflake", {
        "tier": "S3", "form": "snowflake", "sql_object": "|".join("%s=%s" % kv for kv in tables.items()), "covers": "|".join(covers),
        "covers_kinds": "|".join(tables), "built_at": str(rev), "clocks": "current", "approval_filter": "approved", "keeps_holds": "yes",
        "audience": audience, "assumes": "|".join(["%s.*" % kk for kk in tables] + ["%s.undated" % kk for kk in kinds])},
        learned_at, "snowflake-generator")
    return rev


def build_obt(conn, fact_kind, columns, anchor_attr, learned_at, audience="internal", name="obt"):
    """One big table: every fact row with the chosen attributes of each related kind already resolved along its single
    join path, on the row valid at the anchor date (like the star, chosen once at build). columns: {kind: [attrs]}.
    Column names: the fact's own attributes, "kind.attr", "_has_kind.attr" (the entity has it at some date) and
    "kind._key". Two valid values are stored as '(conflict)', never one picked."""
    rev = data_revision(conn)
    fa = _kind_attrs(conn, fact_kind)
    facts = conn.execute(_fact_pivot(fact_kind, fa, anchor_attr)).fetchall() if fa else []
    paths, data = {}, {}
    columns = {kk: list(v) for kk, v in columns.items()}
    for kind in list(columns):
        found = join_paths(conn, fact_kind, kind)
        if len(found) != 1:
            raise k.Refusal(["one big table: %d paths from %s to %s" % (len(found), fact_kind, kind)])
        for h in found[0][1:]:   # every kind a path passes through gets its key, and the key attribute that leads on
            columns.setdefault(h["from"], [])
            if h["join_from"] not in columns[h["from"]]:
                columns[h["from"]].append(h["join_from"])
    for kind in columns:
        found = join_paths(conn, fact_kind, kind)
        if len(found) != 1:
            raise k.Refusal(["one big table: %d paths from %s to %s" % (len(found), fact_kind, kind)])
        paths[kind] = found[0]
        for h in found[0]:
            data.setdefault(h["to"], _approved(conn, h["to"]))
    cols = list(fa) + [c for kind, attrs in columns.items() for a in attrs for c in ("%s.%s" % (kind, a), "_has_%s.%s" % (kind, a))]
    cols += ["%s._key" % kind for kind in columns]
    conn.execute("DROP TABLE IF EXISTS " + _qi(name))
    conn.execute("CREATE TABLE %s (entity TEXT, %s)" % (_qi(name), ", ".join('"%s"' % c for c in cols)))
    out = []
    for e, *values in facts:
        row = dict(zip(fa, values))
        at = row.get(anchor_attr)
        for kind, attrs in columns.items():
            pth = paths[kind]
            key = row.get(pth[0]["join_from"])
            conflict = isinstance(key, bytes) or isinstance(at, bytes)
            for h in pth[1:]:
                vals = [v for v, vf, vt in data[h["from"]].get(key, {}).get(h["join_from"], []) if _valid_on(vf, vt, at)]
                conflict = conflict or len(vals) > 1
                key = vals[0] if vals else None
            row["%s._key" % kind] = key
            have = data[kind].get(key, {})
            for a in attrs:
                vals = [v for v, vf, vt in have.get(a, []) if _valid_on(vf, vt, at)]
                row["%s.%s" % (kind, a)] = b"\x05" if conflict or len(vals) > 1 else (vals[0] if vals else None)
                row["_has_%s.%s" % (kind, a)] = 1 if have.get(a) else 0
        out.append((e,) + tuple(row[c] for c in cols))
    conn.executemany("INSERT INTO %s VALUES (%s)" % (_qi(name), ",".join("?" * (len(cols) + 1))), out)
    covers = list(fa) + [a for attrs in columns.values() for a in attrs]   # exactly what was materialised
    _register(conn, name, {
        "tier": "S3", "form": "obt", "sql_object": name, "covers": "|".join(sorted(set(covers))),
        "covers_kinds": "|".join(sorted({fact_kind} | set(columns))), "built_at": str(rev),
        "clocks": "current", "approval_filter": "approved", "keeps_holds": "yes", "audience": audience, "assumes": "%s.*" % fact_kind,
        "star_anchor": anchor_attr}, learned_at, "obt-generator")
    return rev


def _month_index(month):
    """A calendar month YYYY-MM (01..12, year 0001..9999) as a whole number y*12 + (m-1), or None when it isn't one.
    Months are counted as numbers, never compared as text: text let 2026-13 loop forever and 9999-12 run on into
    10000-01 (NB65)."""
    if not isinstance(month, str) or not re.fullmatch(r"\d{4}-\d{2}", month, re.ASCII):
        return None
    y, m = int(month[:4]), int(month[5:7])
    return y * 12 + m - 1 if y >= 1 and 1 <= m <= 12 else None


def _months(first, last):
    """Every calendar month from first to last inclusive (empty when last is before first). Both must be real months."""
    a, b = _month_index(first), _month_index(last)
    if a is None or b is None:
        raise k.Refusal(["%r..%r isn't a span of calendar months (YYYY-MM, month 01-12)" % (first, last)])
    return ["%04d-%02d" % (i // 12, i % 12 + 1) for i in range(a, b + 1)]


def build_timeseries(conn, kind, learned_at, audience="internal"):
    """A time series generated from validity spans: one row per entity and calendar month in which the entity holds
    its series attribute (the kind's series_on row), with every attribute's value overlapping that month ('(conflict)'
    when two rows overlap). Expanded in Python, independently of the SQL the tall table answers with, so the witness
    compares two different derivations of the same months."""
    ser = _series(conn, kind)
    if not ser:
        raise k.Refusal(["kind %s declares no series_on and series_window" % kind])
    rev = data_revision(conn)
    rows = _approved(conn, kind)
    attrs = sorted({a for by in rows.values() for a in by})
    t = "ts_" + kind
    conn.execute("DROP TABLE IF EXISTS " + _qi(t))
    conn.execute("CREATE TABLE %s (%s)" % (_qi(t), ", ".join(["entity TEXT", "month TEXT"] + ['"%s"' % a for a in attrs])))   # no entities: an empty series
    out = []
    months = _months(ser["first"], ser["last"])
    for i, m in enumerate(months):
        start, end = m + "-01", _month_end(m)   # both days included, as in covers_month

        def over(spans):
            return [v for v, vf, vt in spans if (vf is None or vf <= end) and (vt is None or vt >= start)]
        for e, by in sorted(rows.items()):
            if not over(by.get(ser["on"], [])):
                continue
            vals = [over(by.get(a, [])) for a in attrs]
            out.append((e, m) + tuple(b"\x05" if len(v) > 1 else (v[0] if v else None) for v in vals))
    conn.executemany("INSERT INTO %s VALUES (%s)" % (_qi(t), ",".join("?" * (len(attrs) + 2))), out)
    conn.execute("CREATE INDEX %s ON %s (month)" % (_qi(t + "_m"), _qi(t)))
    _register(conn, "timeseries_" + kind, {
        "tier": "S3", "form": "timeseries", "sql_object": t, "covers": "|".join(attrs), "covers_kinds": kind, "built_at": str(rev),
        "clocks": "current", "approval_filter": "approved", "keeps_holds": "yes", "audience": audience, "assumes": ""},
        learned_at, "timeseries-generator")
    return rev


def _key_attrs(conn):
    return sorted({r["join_from"] for r in _rows(conn, "SELECT join_from FROM sem_edges WHERE kind = ? AND approval = 'approved'",
                                                 (P + "joins",)) if r["join_from"]})


def build_graph(conn, learned_at, audience="internal"):
    """A graph: every key-valued attribute (each approved join's join_from) as an edge src -attr-> dst, indexed both
    ways, so a key set can walk relationships forwards and backwards: via(~member_key/provider_key/specialty) = X."""
    rev = data_revision(conn)
    keys = _key_attrs(conn)
    conn.execute("DROP TABLE IF EXISTS g_edges")
    conn.execute("CREATE TABLE g_edges AS SELECT entity AS src, attr, value AS dst FROM current WHERE approval = 'approved'"
                 " AND value IS NOT NULL AND attr IN (%s)" % ",".join("?" * len(keys)), keys)
    conn.execute("CREATE INDEX g_edges_fwd ON g_edges (attr, src)")
    conn.execute("CREATE INDEX g_edges_rev ON g_edges (attr, dst)")
    kinds = sorted({r[0].split(":")[0] for r in conn.execute("SELECT DISTINCT src FROM g_edges")})
    _register(conn, "graph", {
        "tier": "A", "form": "graph", "sql_object": "g_edges", "covers": "|".join(keys), "covers_kinds": "|".join(kinds),
        "built_at": str(rev), "clocks": "current", "approval_filter": "approved", "keeps_holds": "yes", "audience": audience,
        "assumes": ""}, learned_at, "graph-generator")
    return rev


def build_value_index(conn, kinds, learned_at, audience="internal"):
    """An inverted index: (kind, attr, value) -> entity, for the equality and 'in' atoms of a key set."""
    rev = data_revision(conn)
    conn.execute("DROP TABLE IF EXISTS si_values")
    conn.execute("CREATE TABLE si_values (kind TEXT, attr TEXT, value TEXT, entity TEXT)")
    for kind in kinds:
        conn.execute("INSERT INTO si_values SELECT ?, attr, value, entity FROM current WHERE entity GLOB ? AND approval = 'approved'"
                     " AND value IS NOT NULL", (kind, _kind_glob(kind)))
    conn.execute("CREATE INDEX si_values_kav ON si_values (kind, attr, value)")
    _register(conn, "value_index", {
        "tier": "A", "form": "inverted_index", "sql_object": "si_values", "covers": "*", "covers_kinds": "|".join(kinds),
        "built_at": str(rev), "clocks": "current", "approval_filter": "approved", "keeps_holds": "yes", "audience": audience,
        "assumes": ""}, learned_at, "index-generator")
    return rev


def _kinds_declared(conn):
    """Entity kinds the model names: the kinds of fields and of approved join edges (remembered while the output pass runs)."""
    memo = getattr(_OUTPUT, "memo", None)
    if memo is not None and "kinds" in memo:
        return memo["kinds"]
    ks = {r[0] for r in conn.execute("SELECT DISTINCT entity_kind FROM sem_fields WHERE entity_kind IS NOT NULL")}
    for r in _rows(conn, "SELECT from_entity, to_entity FROM sem_edges WHERE kind = ? AND approval = 'approved'", (P + "joins",)):
        ks |= {r["from_entity"][5:], r["to_entity"][5:]}
    if memo is not None:
        memo["kinds"] = ks
    return ks


def _aux(conn, form, known_at, audience, valid_on, kind=None):
    """An auxiliary surface of this form that may serve now, or None: approved, witnessed for this very build, built at
    the current revision and at the cutoff's, wide enough for the audience, and no valid-time question (they hold every
    span)."""
    if valid_on:
        return None
    rev_now, rev_k = data_revision(conn), data_revision(conn, known_at)
    for s in _rows(conn, "SELECT * FROM sem_surfaces WHERE form = ? AND approval = 'approved'", (form,)):
        of = (s.get("witness_of") or "|0").split("|")
        if (s["witness"] == "passed" and of[0] == s["built_at"] and int(of[1]) >= MIN_WITNESS and s["built_at"] == str(rev_now)
                and rev_k == rev_now and not _snapshot_issue(conn, s, known_at)
                and AUDIENCE[audience] <= AUDIENCE[s["audience"]]
                and (kind is None or kind in (s["covers_kinds"] or "").split("|"))
                and _listable(conn, s["entity"], audience)):   # NB63 round 10, R9-B4: never a surface the audience can't list
            return s
    return None


def _readable(conn, attr, kind, audience):
    """Deny by default: at least one approved field must read (kind, attr), every approved field reading it must pass
    the field gate, and the strictest gate reading must fit the audience (_attr_sensitivity, NB63 round 3)."""
    sens = _attr_sensitivity(conn, attr, kind)
    return sens is not None and AUDIENCE[sens] <= AUDIENCE[audience]


_DOC_ASOF = "learned_at <= ? AND (superseded_at IS NULL OR superseded_at > ?) AND approval = 'approved'"


def _group_entities(conn, kind, group_attr, known_at=None, group=None):
    """{group value: [entities]} for a kind's group attribute as of known_at: one group, or every group in one read
    (build_documents read the attribute once per group, O(groups x rows), NB70)."""
    kat = _cutoff(conn, known_at)
    one = " AND value = ?" if group is not None else ""
    out = {}
    for v, e in conn.execute("SELECT DISTINCT value, entity FROM store WHERE entity GLOB ? AND attr = ?%s AND %s"
                             % (one, _DOC_ASOF), (_kind_glob(kind), group_attr) + ((group,) if one else ()) + (kat, kat)):
        out.setdefault(v, []).append(e)
    return out


def _doc_reach(conn, kind):
    """Every kind reachable from `kind` by a single approved join path."""
    reach = {}
    for e in _rows(conn, "SELECT DISTINCT substr(to_entity, 6) AS kk FROM sem_edges WHERE kind = ? AND approval = 'approved'", (P + "joins",)):
        found = join_paths(conn, kind, e["kk"])
        if len(found) == 1:
            reach[e["kk"]] = found[0]
    return reach


def _assemble(conn, kind, group_attr, group, chain_attr, anchor_attr, known_at=None, _ents=None, _reach=None):
    """One nested document from the tall table as of known_at: the group's versions in chain order, each with its own
    attributes and, for every kind reachable by a single path, that entity's attributes valid on the anchor date.
    _ents and _reach let a builder pass what it read once for every group."""
    asof = _DOC_ASOF
    kat = _cutoff(conn, known_at)

    def rows_of(entity):
        by = {}
        for a, v, vf, vt in conn.execute("SELECT attr, value, valid_from, valid_to FROM store WHERE entity = ? AND %s ORDER BY stmt_id" % asof,
                                         (entity, kat, kat)):
            by.setdefault(a, []).append((v, vf, vt))
        return by
    ents = _ents if _ents is not None else _group_entities(conn, kind, group_attr, known_at, group).get(group, [])
    members, ambiguous = [], []
    for e in ents:   # membership is read on the version's anchor day, the tall rule below: a group value valid only in
        by = rows_of(e)   # another year names another claim that day, and two valid that day are ambiguous (NB68)
        anchors = by.get(anchor_attr, [])
        if len(anchors) > 1:   # two anchor days: no day to read membership on, so ambiguous, never every row (C97-05)
            if any(x == group for x, vf, vt in by.get(group_attr, [])):
                members.append(e)
                ambiguous.append(e)
            continue
        at = anchors[0][0] if len(anchors) == 1 else None
        vals = {x for x, vf, vt in by.get(group_attr, []) if at is None or _valid_on(vf, vt, at)}
        if group in vals:
            members.append(e)
            if len(vals) > 1:
                ambiguous.append(e)
    if not members:
        return None
    if ambiguous:
        return {"group": group, "kind": kind, "group_attr": group_attr, "ambiguous": ambiguous}
    ents = members
    reach = _reach if _reach is not None else _doc_reach(conn, kind)
    versions = {}
    for e in ents:
        by = rows_of(e)
        anchors = by.get(anchor_attr, [])
        at = anchors[0][0] if len(anchors) == 1 else None   # the tall read's anchor: one value, or none (then no filter)
        attrs = {}
        for a, spans in sorted(by.items()):   # the tall read's rule (NB68): values valid on the anchor day, two a conflict
            vals = [x for x, vf, vt in spans if a == anchor_attr or at is None or _valid_on(vf, vt, at)]
            if vals:
                attrs[a] = vals[0] if len(vals) == 1 else "(conflict)"
        v = {"entity": e, "attrs": attrs, "related": {}}
        for kk, pth in sorted(reach.items()):
            key = v["attrs"].get(pth[0]["join_from"])
            for h in pth[1:]:
                if key == "(conflict)":
                    break
                vals = [x for x, vf, vt in rows_of(key).get(h["join_from"], []) if _valid_on(vf, vt, at)] if key else []
                key = vals[0] if len(vals) == 1 else ("(conflict)" if vals else None)
            if not key or key == "(conflict)":
                v["related"][kk] = {"entity": key, "attrs": {}}
                continue
            rel = {}
            for a, spans in sorted(rows_of(key).items()):
                vals = [x for x, vf, vt in spans if _valid_on(vf, vt, at)]
                if vals:
                    rel[a] = vals[0] if len(vals) == 1 else "(conflict)"
            v["related"][kk] = {"entity": key, "attrs": rel}
        versions[e] = v
    order, seen = [], set()
    heads = sorted(e for e, v in versions.items() if v["attrs"].get(chain_attr) not in versions)
    for h in heads:   # follow the chain from each head: the version whose chain_attr names this one comes next
        cur = h
        while cur and cur not in seen:
            order.append(cur)
            seen.add(cur)
            nxt = sorted(e for e, v in versions.items() if v["attrs"].get(chain_attr) == cur and e not in seen)
            cur = nxt[0] if nxt else None
    order += sorted(set(versions) - seen)
    return {"group": group, "kind": kind, "group_attr": group_attr, "chain_attr": chain_attr, "versions": [versions[e] for e in order]}


def build_documents(conn, kind, group_attr, chain_attr, anchor_attr, learned_at, audience="internal"):
    """Documents: one JSON document per group (a claim and all its versions, chained by chain_attr), each version
    nesting its member, provider and practice as valid on its anchor date. For drill-down, not aggregates."""
    rev = data_revision(conn)
    t = "sd_" + kind
    conn.execute("DROP TABLE IF EXISTS " + _qi(t))
    conn.execute("CREATE TABLE %s (grp TEXT PRIMARY KEY, doc TEXT)" % _qi(t))
    groups = [r[0] for r in conn.execute("SELECT DISTINCT value FROM current WHERE entity GLOB ? AND attr = ? AND approval = 'approved'"
                                         " ORDER BY value", (_kind_glob(kind), group_attr))]
    ents, reach = _group_entities(conn, kind, group_attr), _doc_reach(conn, kind)   # read once, bucketed by group
    docs = [(g, _assemble(conn, kind, group_attr, g, chain_attr, anchor_attr, _ents=ents.get(g, []), _reach=reach)) for g in groups]
    conn.executemany("INSERT INTO %s VALUES (?, ?)" % _qi(t),   # a group with no version on its anchor day has no document (NB68)
                     [(g, json.dumps(d, sort_keys=True)) for g, d in docs if d is not None])
    _register(conn, "documents", {
        "tier": "A", "form": "document", "sql_object": "%s|%s|%s|%s|%s" % (t, kind, group_attr, chain_attr, anchor_attr),
        "covers": "*", "covers_kinds": kind, "built_at": str(rev), "clocks": "current", "approval_filter": "approved",
        "keeps_holds": "yes", "audience": audience, "assumes": ""}, learned_at, "document-generator")
    return rev


@_audience_output
def document(conn, group, audience="internal", known_at=None, record=True, _use=None):
    """Drill into one group (a claim): its nested document from the document surface when that may serve, else
    assembled from the tall table. Attributes the audience can't read are left out (deny by default: an attribute
    with no field is left out too), and only their count is reported."""
    j = Joints(conn, "drill", record, final="D4 receipt")
    spec = _rows(conn, "SELECT * FROM sem_surfaces WHERE form = 'document'")
    if not spec:
        j.step("D1 surface", "refused", "no document surface is defined", "sem_surfaces", "a document shape is declared")
        return j.finish({"group": group}, "refused: no document shape", _versions(conn, known_at, audience))
    t, kind, group_attr, chain_attr, anchor_attr = spec[0]["sql_object"].split("|")
    # SIB-08 on PR 87: the chain and anchor attributes order the versions and pick the group on the anchor day, so a
    # document is read only by an audience that reads all three; a restricted one refused nothing before
    # BYP-04: one refusal whichever of the three it is, before looking anything up, so "not found" says nothing either
    # (NB63 round 9, R8-B7 named the group attribute here under the term gate; one placeholder now names none)
    if not all(_readable(conn, x, kind, audience) for x in (group_attr, chain_attr, anchor_attr)):
        j.step("D1 audience", "refused", "the document shape reads %s" % _placeholder("term:x", audience), "sem_fields", "deny by default")
        return j.finish({"group": group}, "refused: audience", _versions(conn, known_at, audience))
    use = _use or ("document" if _aux(conn, "document", known_at, audience, None) else "tall")
    if use == "document":
        r = conn.execute("SELECT doc FROM %s WHERE grp = ?" % _qi(t), (group,)).fetchone()
        doc = json.loads(r[0]) if r else None
    else:
        doc = _assemble(conn, kind, group_attr, group, chain_attr, anchor_attr, known_at)
    j.step("D1 surface", "pass", _named(conn, spec[0]["entity"], audience, "surface:documents (%s)" % t) if use == "document"
           else "assembled from the tall table (S0)",
           t if use == "document" else "store", "witnessed for this build, or S0")
    if doc is None:
        j.step("D2 find", "refused", "no %s with %s = %s" % (_named(conn, "kind:" + kind, audience, kind), _named(conn, "term:" + group_attr, audience, group_attr),
                                                       group), "", "exists")
        return j.finish({"group": group}, "refused: not found", _versions(conn, known_at, audience))
    if doc.get("ambiguous"):
        j.step("D2 find", "refused", "%s valid in two groups on the anchor day: %s" % (_named(conn, "term:" + group_attr, audience, group_attr),
                                                                                      ", ".join(doc["ambiguous"][:3])),
               "store", "one group per version on its anchor day")
        return j.finish({"group": group}, "refused: ambiguous group membership", _versions(conn, known_at, audience))
    withheld = 0
    for v in doc["versions"]:
        keep = {a: x for a, x in v["attrs"].items() if _readable(conn, a, kind, audience)}
        withheld += len(v["attrs"]) - len(keep)
        v["attrs"] = keep
        for kk in list(v["related"]):
            rel = v["related"][kk]
            pth = (join_paths(conn, kind, kk) or [[]])[0]
            # NB63 round 10, R9-B4: a kind the audience reads nothing of is left out like an unreadable link (its name was the key)
            if not pth or not all(_readable(conn, h["join_from"], h["from"], audience) for h in pth) or not _kind_readable(conn, kk, audience):
                withheld += len(rel["attrs"]) + 1   # the link itself is unreadable: no key, no attributes of the far side
                del v["related"][kk]
                continue
            keep = {a: x for a, x in rel["attrs"].items() if _readable(conn, a, kk, audience)}
            withheld += len(rel["attrs"]) - len(keep)
            rel["attrs"] = keep
    j.step("D2 find", "pass", "%d versions" % len(doc["versions"]), "", "exists")
    j.step("D3 audience", "pass", "%d attribute values left out for '%s'" % (withheld, audience), "sem_fields", "deny by default")
    out = j.finish({"group": group, "audience": audience, "known_at": known_at}, "answered", _versions(conn, known_at, audience))
    out.update(doc=doc, withheld=withheld, served_by="surface:documents" if use == "document" else "surface:tall")
    return out


@_not_an_output
@_drops_its_keysets
def witness_aux(conn, surface, cases, learned_at, audience="restricted"):
    """The spot-check witness for an auxiliary surface: each case answered both on S0 and on the surface must agree.
    graph and inverted_index cases are (kind, key-set expression); document cases are group ids."""
    s = _rows(conn, "SELECT * FROM sem_surfaces WHERE entity = ?", (surface,))[0]
    bad, n = [], 0
    for c in cases:
        if s["form"] == "document":
            a = document(conn, c, audience=audience, record=False, _use="tall")
            b = document(conn, c, audience=audience, record=False, _use="document")
            same = a.get("doc") == b.get("doc")
        else:
            a = keyset(conn, c[1], c[0], audience=audience, _use="tall")
            b = keyset(conn, c[1], c[0], audience=audience, _use=s["form"])
            if b["status"] != "ok" or s["form"] not in b.get("served_by", ""):
                continue   # the surface had nothing to do with this case: not evidence
            same = a["status"] == "ok" and (set(r[0] for r in conn.execute("SELECT entity FROM %s" % a["table"])) ==
                                            set(r[0] for r in conn.execute("SELECT entity FROM %s" % b["table"])))
        n += 1
        if not same:
            bad.append(c)
    verdict = "failed" if bad else ("passed" if n >= MIN_WITNESS else "proposed")
    set_witness(conn, surface, verdict, learned_at, built_at=s["built_at"], applicable=n)
    return bad


def _mart_attrs(conn, mart_rows, audience):
    """Kind-scoped attributes a caller's key set may read inside a mart:
    published (entity_kind, source_attr) pairs, traversal (entity_kind, join_from) pairs on unique paths between
    published kinds, and the set of published entity kinds."""
    pub_pairs = set()
    for fname in mart_rows["fields"]:
        f = field(conn, fname)
        if f and f["approval"] == "approved" and f.get("entity_kind") and f.get("source_attr"):
            pub_pairs.add((f["entity_kind"], f["source_attr"]))
    mart_kinds = {kk for kk, _ in pub_pairs}
    hop_pairs = set()
    for k1 in mart_kinds:
        for k2 in mart_kinds:
            if k1 != k2:
                found = join_paths(conn, k1, k2)
                if len(found) == 1:
                    for h in found[0]:
                        hop_pairs.add((h["from"], h["join_from"]))
    return pub_pairs, hop_pairs, mart_kinds


with Path(__file__).with_name("stitch_coverage.csv").open(encoding="utf-8") as _f:
    COVERAGE_GRAINS = [(r["grain"], tuple(r["dimensions"].split("|"))) for r in csv.DictReader(_f)]   # blind review BUG-08


@_audience_output
def stitch(conn, req, record=True, _coverage=True, _ratio_id=None):
    """A ratio of two measures that live on different kinds (PMPM: paid amount over member months). Each part is
    answered by the planner on its own cheapest surface; the parts are joined on conformed dimensions. A requested
    dimension conforms to a part when it reads that part's kind (or a kind it reaches by one path), or when a field of
    the same role-playing group does (month: service month for claims, coverage month for members)."""
    req = dict(req)
    req.setdefault("measures", [])
    req.setdefault("dimensions", [])
    req.setdefault("filters", {})
    req.setdefault("audience", "internal")
    out = {"request": dict(req), "steps": []}

    def step(joint, result, detail, read="", check=""):
        out["steps"].append({"joint": joint, "result": result, "detail": detail, "read": read, "check": check})

    def stop(status):
        out["status"] = status
        return _finish(conn, out, record)
    for unsupported in ("shape", "explore", "window", "offset", "nested"):
        if req.get(unsupported):
            step("Q2 admit", "refused", "a stitched ratio has no %s" % unsupported, "", "stitched ratios")
            return stop("refused: %s on a stitched ratio" % unsupported)
    if len(req["measures"]) != 1:
        step("Q1 resolve", "refused", "a ratio is asked on its own", "sem_fields", "one stitched measure")
        return stop("refused: a ratio is asked on its own")
    if _ratio_id is None:
        hits = _candidates(conn, req["measures"][0], req["audience"])
        if len(hits) > 1:
            out["choices"] = hits
            step("Q1 resolve", "held", " and ".join(hits), "sem_fields", "one stitched measure")
            return stop("held: ambiguous name")
        _ratio_id = hits[0] if hits else None
    ratio = field(conn, _ratio_id) if _ratio_id else None
    if not (ratio and _readable_field(conn, ratio["field"], req["audience"])):
        # NB63 round 9, R8-B2: plan's rule (round 8, R7-B1) on a direct call too: below the widest audience a name no field
        # answers to and one the audience can't read are both 'refused: audience', with the one placeholder
        if ratio or AUDIENCE[req["audience"]] < max(AUDIENCE.values()):
            step("Q1 resolve", "refused", _placeholder("field:" + req["measures"][0], req["audience"]), "sem_fields",
                 "audience before diagnostics")
            return stop("refused: audience")
        step("Q1 resolve", "refused", "'%s' matches no field" % req["measures"][0], "sem_fields", "one name, one field (C8)")
        return stop("refused: unknown name")
    # NB63 round 5: every message below names the measure through the gate for a name in text
    rname = _named(conn, "field:" + ratio["field"], req["audience"], ratio["field"])
    if ratio["approval"] != "approved":
        step("Q2 admit", "refused", "%s is %s" % (rname, ratio["approval"]), "sem_fields", "approved meaning")
        return stop("refused: unapproved definition")
    of = (_rows(conn, "SELECT value FROM current WHERE entity = ? AND attr = ? AND approval = 'approved'",
                ("field:" + ratio["field"], P + "ratio_of")) or [{"value": ""}])[0]["value"].split("|")
    if len(of) != 2:
        step("Q2 admit", "refused", "%s has no numerator|denominator (ratio_of)" % rname, "sem_fields", "spec 5")
        return stop("refused: incomplete measure")
    part_fields = {}
    for p in of:
        pf = field(conn, p)
        if not pf:
            step("Q2 admit", "refused", "a component of %s is missing" % rname, "sem_fields", "spec 5")
            return stop("refused: incomplete measure")
        if not _readable_field(conn, p, req["audience"]):
            step("Q1b audience", "refused", "a component of %s is not readable by '%s'" % (rname, req["audience"]),
                 "sem_fields", "deny by default")
            return stop("refused: audience")
        if pf["approval"] != "approved":
            step("Q2 admit", "refused", "a component of %s is not approved" % rname, "sem_fields", "approved meaning")
            return stop("refused: unapproved definition")
        if pf.get("aggregation") == "ratio":
            step("Q2 admit", "refused", "%s references another ratio; ratio of ratio is not supported" % rname,
                 "sem_fields", "stitched ratios")
            return stop("refused: ratio of ratio is not supported")
        part_fields[p] = pf
    step("Q1 resolve", "pass", "%s = %s / %s" % (rname, of[0], of[1]), "sem_fields", "one name, one field (C8)")
    # A shared role conforms per part, but a visible unrelated label is a second meaning.
    for name in req["dimensions"] + list(req["filters"]):
        hits = [h for h in _resolve(conn, name)
                if _readable_field(conn, h, req["audience"], approved_only=True)]
        roles = [h for h in hits if (field(conn, h)["role_play"] or "").lower() == name.lower()]
        if roles and len(roles) < len(hits):
            out["choices"] = hits
            step("Q1 resolve", "held", "'%s' matches %s" % (name, " and ".join(hits)),
                 "sem_fields", "a role and another visible field share this name")
            return stop("held: ambiguous name")
    mart_rows = None
    if req.get("mart"):   # Round A (Antigravity) + C08: a ratio asked in a mart obeys the mart, including role-played dims
        mart_rows = mart(conn, req["mart"], req.get("known_at"))
        if not mart_rows or _mart_denied(conn, mart_rows, req["audience"], req.get("known_at")):
            # NB63 round 8, R7-B1: a mart the audience can't read reads exactly as a missing one (the kind is the caller's own)
            step("Q1c mart", "refused", "no approved mart: %s" % _placeholder("mart:x", req["audience"]), "mart rows", "a mart is approved rows")
            return stop("refused: unknown mart")
        mart_set = set(mart_rows["fields"])
        outside = {ratio["field"], *of} - mart_set
        for d in req["dimensions"] + list(req["filters"]):
            if _readable_field(conn, d, req["audience"], approved_only=True):
                if d not in mart_set:
                    outside.add(d)
            else:
                groups = {r["role_play"] for r in _rows(conn, "SELECT field, role_play FROM sem_fields WHERE lower(role_play) = lower(?) AND approval = 'approved'", (d,))
                          if _readable_field(conn, r["field"], req["audience"], approved_only=True)}
                if not groups:
                    hits = [h for h in _resolve(conn, d)
                            if _readable_field(conn, h, req["audience"], approved_only=True)]
                    if hits and all(h not in mart_set for h in hits):
                        outside.add(d)
        if outside:
            step("Q1c mart", "refused", "%s publishes %s; not %s" % (req["mart"], ", ".join(
                _names(conn, "field:", mart_rows["fields"], req["audience"])), ", ".join(sorted(outside))),
                 "mart rows", "a mart answers inside its subject")
            return stop("refused: outside the mart")
    parts = {}
    for p in of:
        pf = field(conn, p)
        mapping = {}
        for d in req["dimensions"] + list(req["filters"]):
            # A name that is a role-playing group ("month") conforms per part on that part's own date; a named field
            # (service_month, paid_month) stays itself and must fit each part as it is.
            groups = {r["role_play"] for r in _rows(conn, "SELECT field, role_play FROM sem_fields WHERE lower(role_play) = lower(?) AND approval = 'approved'", (d,))
                      if _readable_field(conn, r["field"], req["audience"], approved_only=True)}
            if _readable_field(conn, d, req["audience"], approved_only=True):
                groups = set()
            cand = [] if groups else [h for h in _resolve(conn, d)
                                      if _readable_field(conn, h, req["audience"], approved_only=True)]
            pool = cand + [r["field"] for g in groups for r in _rows(conn, "SELECT field FROM sem_fields WHERE role_play = ? AND approval = 'approved'", (g,))
                           if _readable_field(conn, r["field"], req["audience"], approved_only=True)]
            fits = []
            for h in dict.fromkeys(pool):
                hf = field(conn, h)
                same = hf["entity_kind"] == pf["entity_kind"]
                if hf["role_play"] and hf["role_play"] in groups:   # a role-played dimension conforms on the part's own date
                    if same and hf["source_attr"] in (pf["period_anchor"], "@month"):
                        fits.append(h)
                elif same or len(join_paths(conn, pf["entity_kind"], hf["entity_kind"])) == 1:
                    fits.append(h)
            if len(fits) != 1:
                step("S1 conform", "refused", "'%s' %s for %s" % (d, "has no conforming field" if not fits else "conforms to " +
                                                                 " and ".join(fits), p), "sem_fields, sem_edges", "conformed dimensions")
                return stop("refused: dimension doesn't conform")
            mapping[d] = fits[0]
        # Check each part before building a subrequest. Two names can conform to one field.
        filter_names = {}
        for name in req["filters"]:
            target = mapping[name]
            if target in filter_names:
                step("S1 conform", "held", "'%s' and '%s' filter the same field for %s. Use one filter per field." %
                     (*sorted((filter_names[target], name)), p), "sem_fields", "one filter per field")
                return stop("held: duplicate filter")
            filter_names[target] = name
        parts[p] = mapping
    for p, mapping in parts.items():
        dup = _duplicate_alias(req["dimensions"], mapping)
        if dup:
            step("S1 conform", "held", _dup_detail(dup, "dimension", " for %s" % p), "sem_fields", "one dimension per field")
            return stop("held: duplicate dimension")
    if mart_rows:
        outside = sorted({mp[d] for mp in parts.values() for d in mp} - set(mart_rows["fields"]))
        if outside:
            step("Q1c mart", "refused", "%s publishes %s; not %s" % (req["mart"], ", ".join(_names(conn, "field:", mart_rows["fields"],
                 req["audience"])), ", ".join(outside)),
                 "mart rows", "a mart answers inside its subject")
            return stop("refused: outside the mart")
        if mart_rows["scope"] and not mart_rows["scope_kind"]:
            step("Q1c mart", "refused", "%s has a scope without mart_scope_kind" % req["mart"],
                 "mart rows", "a mart scope names its entity kind")
            return stop("refused: mart scope missing kind")
        if mart_rows["scope"]:
            scope_ks = keyset(conn, mart_rows["scope"], mart_rows["scope_kind"], known_at=req.get("known_at"), audience=req["audience"])
            _drop_keyset(conn, scope_ks)
            if scope_ks["status"] != "ok":   # NB63 round 7, R6-B1: the scope's status passes the mart fields' gate, as in plan()
                step("Q1c mart", "refused", "%s scope is not readable by '%s'" % (_named(conn, mart_rows["entity"], req["audience"]),
                     req["audience"]), "mart rows", "audience before diagnostics")
                return stop("refused: audience" if ("audience is" in scope_ks["status"] or "deny by default" in scope_ks["status"])
                            else "refused: key set (%s)" % _named(conn, ["field:" + x for x in mart_rows["fields"]], req["audience"],
                                                                  scope_ks["status"]))
        out["mart"] = _mart_out(conn, mart_rows, req["audience"])
        step("Q1c mart", "pass", "%s: each part is asked in the mart, under its scope and surfaces" % _named(conn, mart_rows["entity"], req["audience"]),
             "mart rows", "a mart answers inside its subject")
    step("S1 conform", "pass", "; ".join("%s by %s" % (p, ", ".join("%s as %s" % (m, d) for d, m in mp.items()) or "nothing")
                                         for p, mp in parts.items()), "sem_fields, sem_edges", "conformed dimensions")
    if mart_rows:
        conformed_outside = sorted({h for mp in parts.values() for h in mp.values()} - set(mart_rows["fields"]))
        if conformed_outside:
            step("Q1c mart", "refused", "%s publishes %s; not %s" % (req["mart"], ", ".join(_names(conn, "field:", mart_rows["fields"],
                 req["audience"])), ", ".join(conformed_outside)), "mart rows", "a mart answers inside its subject")
            return stop("refused: outside the mart")
    answers = {}
    for p, mp in parts.items():
        sub = {"measures": ["field:" + p], "dimensions": ["field:" + mp[d] for d in req["dimensions"]],
               "filters": {"field:" + mp[f]: v for f, v in req["filters"].items()}, "known_at": req.get("known_at"), "audience": req["audience"]}
        if req.get("force_surface"):
            sub["force_surface"] = req["force_surface"]
        if req.get("anchor"):
            sub["anchor"] = req["anchor"]
        if req.get("mart"):
            sub["mart"] = req["mart"]
        if req.get("keyset"):   # the same key set narrows each part, through that part's own single path to its kind
            kk, pk = req["keyset"]["kind"], field(conn, p)["entity_kind"]
            # C100-08b (Antigravity): a kind the audience reads nothing of is a kind no path reaches, as a missing one is
            if kk != pk and (not _kind_readable(conn, kk, req["audience"]) or len(join_paths(conn, pk, kk)) != 1):
                step("S2 parts", "refused", "the key set's %s keys don't reach %s's %s rows by one path" % (kk, p, pk), "sem_edges",
                     "a key set narrows every part or the ratio isn't asked")
                return stop("refused: key set doesn't reach every part")
            sub["keyset"] = req["keyset"]
        r = plan(conn, sub, record=False, _unrounded=True)
        if r["status"] != "answered":
            step("S2 parts", "refused", "%s: %s" % (p, r["status"]), "planner", "each part through the output gate")
            out["parts"] = {p: {"status": r["status"]}}   # the part's own steps stay inside: they may describe other fields
            return stop("refused: part %s (%s)" % (p, r["status"]))
        answers[p] = r
    if any(r.get("keyset") for r in answers.values()):
        out["keyset"] = {p: r.get("keyset") for p, r in answers.items()}
    out["part_hashes"] = {p: r["versions"]["receipt_hash"] for p, r in answers.items()}
    out["parts"] = {p: {"served_by": r["served_by"], "receipt_steps": len(r["steps"]), "rows": len(r["rows"])} for p, r in answers.items()}
    part_detail = "; ".join("%s on %s (%s)" % (p, r["served_by"]["surface"], r["served_by"]["form"])
                            for p, r in answers.items())
    step("S2 parts", "pass", part_detail + _flag_detail(answers[of[0]].get("keyset") or {}),
         "planner", "each part through the output gate")
    num, den = of
    num_f, den_f = part_fields[num], part_fields[den]
    num_curr, den_curr = _is_currency_unit(num_f.get("unit")), _is_currency_unit(den_f.get("unit"))
    ratio_curr = _is_currency_unit(ratio.get("unit"))

    def keyed(p):
        mp = {tuple(r[parts[p][d]] for d in req["dimensions"]): r[p] for r in answers[p]["rows"]}
        if not req["dimensions"] and part_fields[p].get("aggregation") in ("count", "count_distinct") and mp.get(()) == 0:
            return {}
        return mp

    def _fmt_part(v, is_curr):
        if isinstance(v, Decimal):
            return _money(v) if is_curr else _output(v, None)
        return v

    a, b = keyed(num), keyed(den)
    rows = []
    missing_num = missing_den = zero_den = overlap_both = sentinel_unjoined = 0
    for key in sorted(set(a) | set(b), key=lambda t: tuple(str(x) for x in t)):
        n_, d_ = a.get(key), b.get(key)
        n_missing = (key not in a) or (n_ is None)
        d_missing = (key not in b) or (d_ is None)
        d_zero = (not d_missing) and (Decimal(str(d_)) == 0)
        if n_missing:
            missing_num += 1
        if d_missing:
            missing_den += 1
        if d_zero:
            zero_den += 1
        if n_missing and (d_missing or d_zero):
            overlap_both += 1
        has_sentinel = any(v in _SENTINEL_LABELS for v in key)
        row = dict(zip(req["dimensions"], key))
        row[num] = _fmt_part(n_, num_curr)
        row[den] = _fmt_part(d_, den_curr)
        if d_zero:
            row[ratio["field"]] = "undefined (denominator 0)"
        elif n_missing or d_missing:
            row[ratio["field"]] = None
        elif has_sentinel:
            sentinel_unjoined += 1
            row[ratio["field"]] = None
        else:
            q = Decimal(str(n_)) / Decimal(str(d_))
            row[ratio["field"]] = _money(q) if ratio_curr else _output(q, ratio.get("unit"))
        rows.append(row)

    coverage = {}
    if _coverage and len(req["dimensions"]) < 2:
        dim_set = set(req["dimensions"]) | {mp[d] for mp in parts.values() for d in req["dimensions"]}
        for mp in parts.values():
            for d in req["dimensions"]:
                rp = (field(conn, mp[d]) or {}).get("role_play")
                if rp:
                    dim_set.add(rp)
                    dim_set.add(rp.lower())
        probe_grains = [(gname, tuple(d for d in dims if d not in dim_set)) for gname, dims in COVERAGE_GRAINS]   # rows, BUG-08
        for gname, extra_dims in probe_grains:
            if not extra_dims:
                continue
            pr = stitch(conn, dict(req, dimensions=list(req["dimensions"]) + list(extra_dims)), record=False, _coverage=False, _ratio_id=_ratio_id)
            if pr["status"] != "answered":
                coverage[gname] = {"status": "unchecked"}
                continue
            unc_den_sum, unc_den_g = Decimal("0"), 0
            unc_num_sum, unc_num_g = Decimal("0"), 0
            gross = {side: [Decimal(0), Decimal(0)] for side in ("numerator", "denominator")}
            for prow in pr["rows"]:
                pn, pd = prow.get(num), prow.get(den)
                if pn is None and pd is not None:
                    unc_den_sum += Decimal(str(pd))
                    unc_den_g += 1
                    gross["denominator"][pd < 0] += Decimal(str(pd))
                if pd is None and pn is not None:
                    unc_num_sum += Decimal(str(pn))
                    unc_num_g += 1
                    gross["numerator"][pn < 0] += Decimal(str(pn))
            coverage[gname] = {
                "status": "checked",
                "uncovered_denominator": _money(unc_den_sum) if den_curr else (int(unc_den_sum) if unc_den_sum == int(unc_den_sum) else float(unc_den_sum)),
                "uncovered_denominator_groups": unc_den_g,
                "uncovered_numerator": _money(unc_num_sum) if num_curr else (int(unc_num_sum) if unc_num_sum == int(unc_num_sum) else float(unc_num_sum)),
                "uncovered_numerator_groups": unc_num_g,
            }

            for side, currency in (("numerator", num_curr), ("denominator", den_curr)):
                for sign, value in zip(("positive", "negative"), gross[side]):
                    coverage[gname]["uncovered_" + side + "_" + sign] = _fmt_part(value, currency)

    s3_parts = [
        "%d rows; the ratio is blank, not zero, in %d with no %s rows as of the cutoff (they may not have arrived) and %d with no %s"
        % (len(rows), missing_num, num, missing_den, den),
        "%d undefined (denominator 0)" % zero_den,
    ]
    if overlap_both:
        s3_parts.append("%d overlapping missing/zero" % overlap_both)
    if sentinel_unjoined:
        s3_parts.append("%d sentinel-unjoined" % sentinel_unjoined)
    if coverage:
        cov_bits = []
        for gname, info in coverage.items():
            if info.get("status") != "checked":
                cov_bits.append("%s=unchecked" % gname)
            else:
                cov_bits.append("%s uncovered %s=%s (%d groups), %s=%s (%d groups)" % (
                    gname, den, info["uncovered_denominator"], info["uncovered_denominator_groups"],
                    num, info["uncovered_numerator"], info["uncovered_numerator_groups"]))
                for side, name in (("numerator", num), ("denominator", den)):
                    prefix = "uncovered_" + side
                    cov_bits.append("%s %s +%s, %s" % (gname, name, info[prefix + "_positive"], info[prefix + "_negative"]))
        s3_parts.append("coverage: " + "; ".join(cov_bits))
    step("S3 stitch", "pass", "; ".join(s3_parts), "", "join on conformed dimension values")
    out["blank_reasons"] = {"missing_numerator": missing_num, "missing_denominator": missing_den,
                            "zero_denominator": zero_den, "overlap": overlap_both, "sentinel_unjoined": sentinel_unjoined}
    if coverage:
        out["coverage"] = coverage
    ratio_caveats = [{c: x[c] for c in ("subject", "kind", "text")} for x in _gated(
        conn, "sem_context", req["audience"], "SELECT note, subject, kind, text FROM sem_context WHERE approval='approved'"
        " AND kind IN ('caveat','breaks') AND subject = ?", ("field:" + ratio["field"],))]
    all_caveats = sorted({json.dumps(c, sort_keys=True) for c in ratio_caveats + [
        c for r in answers.values() for c in r.get("caveats", [])]})
    key_joins = {p: x["applied_as"] for p, x in out.get("keyset", {}).items() if x}
    out.update(rows=rows, fields=sorted({ratio["field"]} | set(of)),
               holds=sorted({json.dumps(h, sort_keys=True) for r in answers.values() for h in r["holds"]}),
               caveats=[json.loads(c) for c in all_caveats],
               alternatives=[], served_by={"surface": "stitched", "form": "stitch", "tier": "+".join(r["served_by"]["tier"] for r in answers.values()),
                          "built_at": "+".join(r["served_by"]["built_at"] for r in answers.values()), "keyset": key_joins or None,
                          "parts": {p: r["served_by"]["surface"] for p, r in answers.items()},
                          "why": "a ratio across kinds: each part on its own cheapest eligible surface", "label": "governed"})
    out["holds"] = [json.loads(h) for h in out["holds"]]
    return stop("answered")


@_gate_cycle
def _readable_field(conn, name, audience, approved_only=False):
    """The field gate (NB63): the field exists (approved, with approved_only) and every sensitivity reading _gate_readings
    gives fits the audience. A field's readability never comes straight from sem_fields.sensitivity (NB63 round 3)."""
    f = field(conn, name)
    if not f or (approved_only and f["approval"] != "approved"):
        return False
    return _entity_readable(conn, "field:" + name, audience)


def _field_sensitivity(conn, name):
    """The strictest sensitivity the field gate reads for `name` (the same readings as _readable_field), or None when a
    reading is missing or unknown (deny by default). For refusal messages and attribute gates; never the pivot's value."""
    vals = [r["sensitivity"] for r in _gate_readings(conn, "field:" + name, GATE_ATTRS["field"])]
    return None if not vals or any(v not in AUDIENCE for v in vals) else max(vals, key=AUDIENCE.get)


def _attr_sensitivity(conn, attr, kind, approved_only=True):
    """The strictest _field_sensitivity over the fields reading (kind, attr) (approved ones only by default), or None when
    no field reads it or one has no gate sensitivity (deny by default). Inside _widened() pending fields count too."""
    approved_only = approved_only and not _widened_on()
    names = [r[0] for r in conn.execute("SELECT field FROM sem_fields WHERE source_attr = ? AND entity_kind = ?"
                                        + (" AND approval = 'approved'" if approved_only else ""), (attr, kind))]
    sens = [_field_sensitivity(conn, n) for n in names]
    return None if not sens or None in sens else max(sens, key=AUDIENCE.get)


# ---------------------------------------------------------------- profile and synthetic preview

@_audience_output
def profile(conn, audience="internal", top=12):
    """Universe characteristics for an interface, computed once from the tall store (current, approved rows): per field
    its row count, distinct count, held count and either value frequencies (dimensions, after the field's transform) or
    numeric spread (measures); plus co-occurrence counts for pairs of fact-kind dimensions. Fields the audience can't
    read are left out, not blurred. Dimension tables are small, so frequencies are exact."""
    out = {"fields": {}, "pairs": {}, "audience": audience, "data_revision": data_revision(conn)}
    # the gate chooses the fields; each one's definition is read raw to compute its profile (NB63 round 9: a reference
    # column the gate shows by placeholder, a divergent source_attr, is still the attribute the profile reads)
    fields = [field(conn, f["field"]) for f in _gated(conn, "sem_fields", audience, "SELECT * FROM sem_fields WHERE approval = 'approved'")]
    # C100-02 (Antigravity): a parent level shows its group_of fields' dimension values, so each must be readable too
    fields = [f for f in fields if all(_readable_field(conn, x, audience) for x in f.get("_chain") or [])]
    full = {f["field"]: f for f in fields}
    tf = lambda f, col="value": transform_sql(full.get(f["field"], f), col)
    for f in fields:
        base = "FROM current WHERE entity GLOB %s AND attr = %s AND approval = 'approved'" % (_kind_like(f["entity_kind"]), _qs(f["source_attr"]))
        n, nd = conn.execute("SELECT COUNT(*), COUNT(DISTINCT %s) %s" % (tf(f), base)).fetchone()
        # C100-08c (Antigravity): holds counted through the hold gate, as the field's own hold_count is, never raw
        held = sum(h["n"] for h in _gated(conn, "hold_counts", audience, known_at="9999-12-31T23:59:59Z", kinds=[f["entity_kind"]])
                   if h["attr"] == f["source_attr"])
        p = {"role": f["role"], "entity_kind": f["entity_kind"], "rows": n, "distinct": nd, "held": held}
        if f["role"] == "measure" and f["aggregation"] == "sum":
            vals = sorted(float(v) for (v,) in conn.execute("SELECT value %s" % base))
            if vals:
                q = lambda x: vals[min(len(vals) - 1, int(x * (len(vals) - 1)))]
                p.update({"min": vals[0], "p25": q(.25), "median": q(.5), "p75": q(.75), "max": vals[-1],
                          "mean": round(sum(vals) / len(vals), 2), "negative_share": round(sum(v < 0 for v in vals) / len(vals), 3)})
        else:
            freq = conn.execute("SELECT %s AS v, COUNT(*) AS c %s GROUP BY v ORDER BY c DESC, v LIMIT %d"
                                % (tf(f), base, top)).fetchall()
            p["values"] = [{"value": _dimension_label(v), "count": c, "share": round(c / n, 3) if n else 0} for v, c in freq]
        out["fields"][f["field"]] = p
    dims = [f for f in fields if f["role"] == "dimension" and f["entity_kind"] == fields[0]["entity_kind"]]
    for i, a in enumerate(dims):
        for b in dims[i + 1:]:
            if a["entity_kind"] != b["entity_kind"]:
                continue
            rows = conn.execute(
                "SELECT %s, %s, COUNT(*) FROM current x JOIN current y ON y.entity = x.entity AND y.attr = %s AND y.approval='approved'"
                " WHERE x.entity GLOB %s AND x.attr = %s AND x.approval='approved' GROUP BY 1, 2 ORDER BY 3 DESC LIMIT %d"
                % (tf(a, "x.value"), tf(b, "y.value"),
                   _qs(b["source_attr"]), _kind_like(a["entity_kind"]), _qs(a["source_attr"]), top * 3)).fetchall()
            out["pairs"]["%s|%s" % (a["field"], b["field"])] = [{"a": _dimension_label(r[0]), "b": _dimension_label(r[1]), "count": r[2]} for r in rows]
    return out


@_audience_output
def synthetic_preview(conn, req, effort=1, prof=None, seed=7):
    """A synthetic value set shaped like the expected answer, for dragging fields around without querying the store.
    effort 0: one invented row per requested dimension value, flat measure; 1: dimension values weighted by their
    real frequencies (independent); 2: real pair frequencies where two dimensions are requested. Always labelled
    synthetic; never a governed answer, never cached as one, and it runs Q1, Q2, Q5 and Q6 first, so a preview can't
    show what the real answer would refuse."""
    import random
    rnd = random.Random(seed)
    gate = plan(conn, {k2: v for k2, v in req.items() if k2 != "preview"}, record=False, _gate_only=True,
                _allow_proposed=bool(req.get("preview")))
    refused = [s for s in gate["steps"] if s["result"] in ("refused", "held")]
    if refused:
        return {"status": "synthetic preview refused: " + refused[0]["detail"], "synthetic": True, "rows": []}
    prof = prof or profile(conn, req.get("audience", "internal"))
    dims = list(gate.get("_resolved_dimensions") or [])
    meas = list(gate.get("_resolved_measures") or req["measures"])
    vals = {d: prof["fields"].get(d, {}).get("values", []) for d in dims}
    total = max([prof["fields"].get(m, {}).get("rows", 0) for m in meas] + [1])
    combos, pair = [{"_w": total}], None
    if effort >= 2 and len(dims) == 2:
        if "%s|%s" % tuple(dims) in prof["pairs"]:
            pair = [(p["a"], p["b"], p["count"]) for p in prof["pairs"]["%s|%s" % tuple(dims)]]
        elif "%s|%s" % (dims[1], dims[0]) in prof["pairs"]:
            pair = [(p["b"], p["a"], p["count"]) for p in prof["pairs"]["%s|%s" % (dims[1], dims[0])]]
    if pair:
        combos = [{dims[0]: x, dims[1]: y, "_w": c} for x, y, c in pair]
    else:
        for d in dims:   # effort 0: even split; effort 1: each value's real share, dimensions treated as independent
            combos = [dict(c, **{d: v["value"], "_w": c["_w"] * (v["share"] if effort >= 1 else 1.0 / max(1, len(vals[d])))})
                      for c in combos for v in vals[d]]
    rows = []
    for c in combos:
        r = {d: c[d] for d in dims}
        for m in meas:
            mp = prof["fields"].get(m, {})
            w = c.get("_w", 1)
            if "mean" in mp:
                r[m] = round(mp["mean"] * w * (0.85 + 0.3 * rnd.random()), 2)
            else:
                r[m] = max(1, int(w * (0.85 + 0.3 * rnd.random())))
        rows.append(r)
    return {"status": "synthetic preview", "synthetic": True, "effort": effort,
            "label": "SYNTHETIC: shaped like the data, not an answer", "rows": rows,
            "built_from": {"profile_revision": prof["data_revision"], "fields": dims + meas}}


# ---------------------------------------------------------------- formulas (typed operators)

_AGG = re.compile(r"^\s*(sum|count_distinct|avg|mean|ratio|percentile)\s*\((.*)\)\s*$", re.S)


def _split_args(s):
    depth, parts, cur = 0, [], ""
    for ch in s:
        if ch == "," and depth == 0:
            parts.append(cur)
            cur = ""
            continue
        depth += ch == "("
        depth -= ch == ")"
        cur += ch
    parts.append(cur)
    return [p.strip() for p in parts]


def compile_formula(conn, expr):
    """Check a formula against the typed-operator vocabulary: sum(attr), count_distinct(attr), ratio(F, F).
    Returns ok, additivity, unit, entity kind and the checks, or a refusal with its reason."""
    m = _AGG.match(expr)
    if not m:
        return {"ok": False, "expr": expr, "reason": "not in the vocabulary: use sum(x), count_distinct(x) or ratio(F, F)"}
    op, inner = m.group(1), m.group(2)
    if op in ("avg", "mean"):
        return {"ok": False, "expr": expr, "reason": "averages of row-level values aren't in the vocabulary; "
                "use ratio(sum(x), count_distinct(y)) so the top and bottom each add up correctly (spec 5, answer 2)"}
    if op == "ratio":
        parts = _split_args(inner)
        if len(parts) != 2:
            return {"ok": False, "expr": expr, "reason": "ratio takes two formulas"}
        a, b = compile_formula(conn, parts[0]), compile_formula(conn, parts[1])
        for x in (a, b):
            if not x["ok"]:
                return {"ok": False, "expr": expr, "reason": "inside ratio: " + x["reason"]}
        same = a["entity_kind"] == b["entity_kind"]
        return {"ok": True, "expr": expr, "additivity": "non_additive", "unit": "%s per %s" % (a["unit"], b["unit"]),
                "entity_kind": a["entity_kind"], "grain_check": "same entity kind" if same else
                "top and bottom are on different kinds (%s, %s): both are aggregated first, then divided" % (a["entity_kind"], b["entity_kind"]),
                "checks": a["checks"] + b["checks"] + ["ratio of sums, never an average of ratios"]}
    if op == "percentile":
        parts = _split_args(inner)
        if len(parts) != 2:
            return {"ok": False, "expr": expr, "reason": "percentile takes two arguments: percentile(attr, p)"}
        attr, p_raw = parts[0].strip(), parts[1].strip()
        t = k._term(conn, attr)
        if not t or t["approval"] != "approved":
            return {"ok": False, "expr": expr, "reason": "'%s' has no approved dictionary entry" % attr}
        if t["type"] not in ("decimal", "integer"):
            return {"ok": False, "expr": expr, "reason": "'%s' is %s; percentile needs a number" % (attr, t["type"])}
        try:
            p_val = float(p_raw)
        except ValueError:
            p_val = float("nan")
        if not (p_val == p_val and 0.0 < p_val < 100.0):
            return {"ok": False, "expr": expr, "reason": "percentile rank %r must be strictly between 0 and 100" % p_raw}
        kinds = [r[0] for r in conn.execute("SELECT DISTINCT substr(entity, 1, instr(entity, ':') - 1) FROM current WHERE attr = ?", (attr,))]
        return {"ok": True, "expr": expr, "additivity": "non_additive", "unit": t["unit"],
                "entity_kind": kinds[0] if kinds else None,
                "checks": ["%s is %s; p%s is non-additive at fact grain" % (attr, t["type"], p_raw)]}
    attr = inner.strip()
    t = k._term(conn, attr)
    if not t or t["approval"] != "approved":
        return {"ok": False, "expr": expr, "reason": "'%s' has no approved dictionary entry" % attr}
    kinds = [r[0] for r in conn.execute("SELECT DISTINCT substr(entity, 1, instr(entity, ':') - 1) FROM current WHERE attr = ?", (attr,))]
    if op == "sum":
        if t["type"] not in ("decimal", "integer"):
            return {"ok": False, "expr": expr, "reason": "'%s' is %s; sum needs a number" % (attr, t["type"])}
        if not t["unit"]:
            return {"ok": False, "expr": expr, "reason": "'%s' has no unit; sum refuses unitless quantities" % attr}
        return {"ok": True, "expr": expr, "additivity": "additive", "unit": t["unit"], "entity_kind": kinds[0] if kinds else None,
                "checks": ["%s is %s in %s" % (attr, t["type"], t["unit"])]}
    return {"ok": True, "expr": expr, "additivity": "non_additive", "unit": "distinct " + attr,
            "entity_kind": kinds[0] if kinds else None, "checks": ["distinct counts don't add across groups"]}


# ---------------------------------------------------------------- proposals (the desk)

def propose(conn, subject, attr, value, proposed_by, at):
    """An edit from an interface: stored as a proposed `proposal:` entity. The current approved value is untouched."""
    pid = "proposal:" + _next("p", conn)
    admit_rows(conn, _next("proposal", conn), [(pid, "subject", subject), (pid, "proposed_attr", attr), (pid, "proposed_value", value),
                                         (pid, "proposed_by", proposed_by)], at, policy={"name": "proposals-v1", "auto_approve": ()})
    return pid


PROPOSAL_ATTRS = ("subject", "proposed_attr", "proposed_value", "proposed_by")


def _proposal_rows(conn, pid):
    return _rows(conn, "SELECT stmt_id, attr, value, valid_from, valid_to, approval, admitted_in FROM current WHERE entity = ?"
                       " ORDER BY stmt_id", (pid,))


def proposal_hash(conn, pid):
    """The content hash of a proposal as the desk shows it: every current row of the proposal entity (statement, attribute,
    value, span). Any later write onto the proposal changes it, so a decision can name what was reviewed (NB69)."""
    rows = [[r["stmt_id"], r["attr"], r["value"], r["valid_from"], r["valid_to"]] for r in _proposal_rows(conn, pid)]
    return hashlib.sha256(json.dumps(rows, sort_keys=True).encode()).hexdigest()[:16]


def _proposal_problem(conn, pid, expected=None):
    """Why a proposal can't be accepted as it stands, or None. A proposal is accepted only as it was first proposed: one
    admission unit wrote all of its payload rows, one each, and nothing has rewritten any of them since (NB69: an AI
    wrote new subject/attr/value rows onto a person's pending proposal, and accepting it applied the AI's change)."""
    rows = _proposal_rows(conn, pid)
    if not rows:
        return "%s isn't recorded" % pid
    if expected is not None and expected != proposal_hash(conn, pid):
        return "%s changed since it was reviewed (content hash %s, reviewed %s)" % (pid, proposal_hash(conn, pid), expected)
    if conn.execute("SELECT 1 FROM store WHERE entity = ? AND superseded_at IS NOT NULL", (pid,)).fetchone():
        return "%s was rewritten after it was proposed; propose the change again" % pid
    if len({r["admitted_in"] for r in rows}) != 1:
        return "%s carries rows from more than one admission; propose the change again" % pid
    attrs = [r["attr"][len(P):] for r in rows if r["attr"].startswith(P)]
    missing = [a for a in PROPOSAL_ATTRS if attrs.count(a) != 1]
    if missing or len(attrs) != len(rows):
        return "%s doesn't carry exactly one row each of %s" % (pid, ", ".join(PROPOSAL_ATTRS))
    if any(r["approval"] != "proposed" for r in rows):
        return "%s isn't pending" % pid
    return None


def accept_proposal(conn, pid, decided_by, at, expected=None):
    """A person's decision on the desk: apply the proposed change through the gate and approve the proposal record, as
    ONE admission unit (NB69). The change is admitted under a policy named for the decision, so the applied row's
    approved_by names it; the decision and the proposal's approval are written inside the same unit, after the gate. A
    refused or held change refuses the whole unit: the proposal stays pending, with no decision. `expected`, the desk's
    content_hash, binds the decision to what was reviewed; a proposal rewritten after it was proposed is refused either
    way."""
    problem = _proposal_problem(conn, pid, expected)
    if problem:
        raise k.Refusal([problem])
    p = {r["attr"][len(P):]: r["value"] for r in _proposal_rows(conn, pid)}
    decision, batch = _next("decision", conn), _next("accepted", conn)

    def finalize(c):
        held = c.execute("SELECT COUNT(*) FROM holds WHERE batch_id = ?", (batch,)).fetchone()[0]
        if held:
            raise k.Refusal(["the change %s.%s = %r was held; %s stays pending" % (p["subject"], p["proposed_attr"],
                                                                                p["proposed_value"], pid)])
        k.approve(c, pid, decided_by, decision, at)
        return "%s approved by %s" % (pid, decision)
    admit_rows(conn, batch, [(p["subject"], p["proposed_attr"], p["proposed_value"])], at, source=decision,
               policy=dict(k.DEFAULT_POLICY, name=decision), finalize=finalize)
    return decision


# ---------------------------------------------------------------- pages and export

@_audience_output
def field_page(conn, name, audience="internal"):
    """A generated wiki page for one field: meaning, use, pairings, caveats, where it's served, history counts.
    A field the audience can't read gets a page that says so and nothing more (Round A, Antigravity). Every row it lists
    comes through _gated(), the one audience reader (NB63 round 4)."""
    if not _readable_field(conn, name, audience):   # NB63 round 8, R7-B1: titled by the one placeholder, recorded or not
        return "# %s\n\n_not readable by '%s'_\n" % (_placeholder("field:" + name, audience), audience)
    f = _gated(conn, "field", audience, name=name)[0]
    badge = "" if f["approval"] == "approved" else " **[%s]**" % f["approval"]
    lines = ["# %s%s" % (f["label"] or name, badge), "", f["meaning"] or "_no meaning recorded_", "",
             "| Property | Value |", "|---|---|"]
    def props(keys):
        return ["| %s | %s |" % (key.replace("_", " "), f[key]) for key in keys if f.get(key) not in (None, "")]
    lines += props(("role", "datatype", "unit", "grain", "period_anchor", "aggregation", "percentile_of", "locality", "additivity", "period_rule", "role_play"))
    lines.append("| sensitivity | %s |" % _field_sensitivity(conn, name))   # what the gate read, not the latest proposal
    lines += props(("source_family", "owner", "origin", "usage_count", "hold_count"))
    paths = [r["path"] for r in _gated(conn, "sem_display_paths", audience, "SELECT * FROM sem_display_paths WHERE field = ?", (name,))]
    if paths:
        lines += ["", "**Folders:** " + "; ".join(paths)]
    for kind, title in (("how_to_use", "How to use it"), ("caveat", "Caveats"), ("breaks", "What breaks"), ("demo", "Demos and templates")):
        notes = _gated(conn, "sem_context", audience, "SELECT * FROM sem_context WHERE subject = ? AND kind = ?", ("field:" + name, kind))
        if notes:
            lines += ["", "## " + title, ""] + ["- %s%s%s" % (n["text"], " ([link](%s))" % n["link"] if n["link"] else "",
                                                             "" if n["approval"] == "approved" else " **[proposed]**") for n in notes]
    pairs = _gated(conn, "sem_pairings", audience, "SELECT * FROM sem_pairings WHERE from_field = ? OR to_field = ?", (name, name))
    if pairs:
        lines += ["", "## Use it with, and not with", ""] + ["- %s **%s** %s: %s" % (p["from_field"], p["kind"], p["to_field"], p["reason"]) for p in pairs]
    vals = _gated(conn, "sem_dimvals", audience, "SELECT * FROM sem_dimvals WHERE dim_field = ? ORDER BY dim_value", (name,))
    if vals:
        lines += ["", "## Values", ""] + ["- `%s`: %s" % (v["dim_value"], v["value_meaning"]) for v in vals]
    src = field(conn, name)["source_attr"]   # what it reads, to find where it's served (the row above shows it through the gate)
    served = [s["entity"] for s in _gated(conn, "sem_surfaces", audience, "SELECT * FROM sem_surfaces") if s["covers"] == "*" or src in
              _ref_list(s["covers"]) or name in _ref_list(s["covers"])]
    lines += ["", "**Where it's served:** " + ", ".join(served)]
    return "\n".join(lines) + "\n"


@_audience_output
def wiki_pages(conn, audience="internal"):
    """The kernel's wiki (k.wiki_pages: one Markdown page per dictionary term plus an index, proposed terms badged, each
    page listing the links that touch it) for one audience (NB63 round 5, Antigravity known gap). The kernel's own has
    no audience, as its docstring says; this one reads the dictionary and the links through _gated(), so a term is paged
    only when its gate passes (every field reading the attribute) and a link only when its edge's gate does."""
    pages = {}
    edges = _gated(conn, "relationships", audience, "SELECT edge, from_entity, kind, to_entity, rule, approval FROM relationships")
    for t in _gated(conn, "dictionary", audience, "SELECT attr, meaning, type, unit, allowed, blank_meaning, owner, grain, period_anchor,"
                    " approval FROM dictionary ORDER BY attr"):
        badge = "" if t["approval"] == "approved" else " **[%s]**" % t["approval"]
        lines = ["# %s%s" % (t["attr"], badge), "", t["meaning"] or "_no meaning recorded_", "", "| Property | Value |", "|---|---|"]
        for label, key in (("type", "type"), ("unit", "unit"), ("allowed values", "allowed"), ("blank means", "blank_meaning"),
                           ("owner", "owner"), ("grain", "grain"), ("period anchor", "period_anchor")):
            if t[key]:
                lines.append("| %s | %s |" % (label, t[key]))
        links = [e for e in edges if "term:" + t["attr"] in (e["from_entity"], e["to_entity"])]
        if links:
            lines += ["", "## What links here", ""] + ["- %s **%s** %s (rule: %s; %s)" % (e["from_entity"], e["kind"], e["to_entity"],
                                                                                         e["rule"], e["approval"]) for e in links]
        pages["%s.md" % t["attr"]] = "\n".join(lines) + "\n"
    pages["index.md"] = "\n".join(["# Dictionary", ""] + ["- [%s](%s)" % (pg[:-3], pg) for pg in sorted(pages)]) + "\n"
    return pages


@_audience_output
def export_model(conn, known_at, sample_requests=(), audience="restricted"):
    """Everything an interface needs, as one JSON-ready dict generated from the store. Every listed field, note, value,
    pairing, folder, join, proposal and hold count passes the same gate as its page for `audience` (NB63 round 3; the
    default is the widest audience, which still drops rows whose gate fails closed), all through _gated(), the one audience
    reader (NB63 round 4); a field's sensitivity and caveat count are what the gate reads and shows, and the sample plans
    are planned at the export's audience, never wider. The profile stays at most internal, as before."""
    return {
        "generated_from": {"data_revision": data_revision(conn), "known_at": known_at, "audience": audience,
                           "note": "Generated by kernel/semantic_layer.py v0.1 (draft). Never edit by hand."},
        "fields": _gated(conn, "sem_fields", audience, "SELECT * FROM sem_fields ORDER BY field"),
        "display_paths": _gated(conn, "sem_display_paths", audience, "SELECT * FROM sem_display_paths ORDER BY path, field"),
        "context": _gated(conn, "sem_context", audience, "SELECT * FROM sem_context ORDER BY subject, kind"),
        "pairings": _gated(conn, "sem_pairings", audience, "SELECT * FROM sem_pairings ORDER BY from_field"),
        "relationships": _gated(conn, "sem_relationships", audience, "SELECT * FROM sem_relationships ORDER BY edge"),
        "dimension_values": _gated(conn, "sem_dimvals", audience, "SELECT * FROM sem_dimvals ORDER BY dim_field, dim_value"),
        "surfaces": _gated(conn, "sem_surfaces", audience, "SELECT * FROM sem_surfaces ORDER BY tier"),
        "proposals": [dict(p, content_hash=_gated(conn, "proposal_hash", audience, pid=p["entity"])[0]["content_hash"])
                      for p in _gated(conn, "sem_proposals", audience, "SELECT * FROM sem_proposals")],
        "hold_counts": _gated(conn, "hold_counts", audience, known_at=known_at),
        "profile": profile(conn, audience if AUDIENCE[audience] < AUDIENCE["internal"] else "internal"),
        "model_graph": model_graph(conn, audience),
        "operators": {"aggregations": ["sum", "count_distinct", *FACT_STATS, "percentile"], "combinators": ["ratio"], "refused": ["mean"],
                      "transforms": sorted(TRANSFORMS) + ["parent"], "filters": ["equals", "=", "<", "<=", ">", ">=", "between", "in"], "semi_additive_rules": ["last", "first", "avg"]},
        "sample_plans": _gated(conn, "sample_plans", audience, requests=sample_requests),
        "keyset_grammar": "has(a) lacks(a) held(a) a=v a!=v a<v a<=v a>v a>=v a in (x|y) origin(a)=o approval(a)=p anyattr(key=value) via(steps/a)=v flag(name); and, or, not, ( )",
    }


def to_json(obj):
    return json.dumps(obj, indent=1, default=str)


@_gate_cycle
def _attr_readable(conn, entity, attr, audience, known_at=None, value=None):
    """Self-explanation passes the same gate as an answer (Round A, Antigravity): a data attribute of a declared kind
    shows only when every approved field reading it is readable by the audience (deny by default). Governed key flags (flag:)
    follow _flag_readable. Fields, notes, marts, value pages and proposals pass _entity_readable, the same gate as their
    page (NB63); a row given with its value passes it as its own reading, and an attribute without one passes it for every
    value it ever held. Terms and edges follow the fields they name (_listable, NB63 round 3), surfaces their own gate
    (C100-04c). Other model rows (kinds, folders) carry no data value and stay readable."""
    ref = _ref(conn, entity)   # NB63 round 12: the entity read as every reader reads it; one no reader resolves is missing
    if ref is None:
        return audience == max(AUDIENCE, key=AUDIENCE.get)
    kind = ref[0]
    # PR136-R2-03 (Antigravity): a held code outside its term's list closes below the widest audience on every model
    # entity, not only edges and surfaces (_model_value_open): a held field aggregation or note kind showed its receipt
    if value is not None and kind in MODEL_ENTITY_KINDS and not _code_listed(attr, value):
        return audience == max(AUDIENCE, key=AUDIENCE.get)
    if kind in GATE_ATTRS:
        return _entity_readable(conn, entity, audience, attr=attr, value=value)
    if kind == "flag":
        return _flag_readable(conn, entity, audience, known_at, attr, value)
    if kind in ("term", "edge", "surface"):   # C100-04c (Antigravity): a surface follows its own gate, as term and edge do
        if value is not None and kind in ("edge", "surface") and not _model_value_open(conn, entity, attr, value, audience):
            return False
        return _listable(conn, entity, audience)
    if kind not in _kinds_declared(conn):
        return True
    return _readable(conn, attr, kind, audience)


def _code_listed(attr, value):
    """Is `value` one of its attribute's codes (SEM_TERMS), or not a coded attribute at all? A code outside the list is
    a held row no gate knows how to read."""
    term = SEM_TERMS.get(_attr_name(attr))
    return not (term and term[1] == "code" and term[2] and str(value) not in term[2].split("|"))


@_gate_cycle
def _model_value_open(conn, entity, attr, value, audience):
    """One row's own value on an edge or a surface, read as its gate would read it (PR136-AG-04a, Antigravity: these
    passed on the entity's gate alone, so a held value's receipt was shown). A code outside its term's allowed list (a
    held cardinality or form) is no reading any gate knows: closed below the widest audience, as an unknown name is. An
    endpoint passes _listable; a join key, and the join keys under a cardinality, the edge gate's attribute reading with
    the row in its place (_edge_key_open); covers_kinds the kind gate on each kind; covers the surface gate's any-of
    (_covers_open)."""
    a = _attr_name(attr)
    widest = audience == max(AUDIENCE, key=AUDIENCE.get)
    if not _code_listed(attr, value):
        return widest
    kind = _ref_kind(entity)
    if kind == "edge" and a in ("from", "to"):
        return _listable(conn, value, audience)
    if kind == "edge" and a in ("join_from", "cardinality"):
        return widest or _edge_key_open(conn, entity, audience, (P + a, value))
    if kind == "surface" and a == "covers_kinds":
        kinds = _ref_list(value)
        return bool(kinds) and (kinds == ["*"] or all(_kind_readable(conn, kk, audience) for kk in kinds))
    if kind == "surface" and a == "covers":
        return _covers_open(conn, [value], audience)
    return True


def _entity_gate_rows():
    """kernel/rows/entity-gate-attrs.csv (NB63 round 15, Antigravity R14-B4): the attributes of an entity's own rows its
    kind's gate reads, and which gate reads each (entity: _gate_reading; flag and flag_keys: _flag_readable; edge:
    _listable's edge gate; surface: _surface_listable). GATE_ATTRS and FLAG_GATE are built from them, and the pending
    gate (_pending_row_readable) reads every one, so no hand list leaves one out."""
    with Path(__file__).with_name("rows").joinpath("entity-gate-attrs.csv").open(encoding="utf-8") as f:
        return list(csv.DictReader(f))


ENTITY_GATE_ROWS = _entity_gate_rows()
ENTITY_GATES = {kd: [(r["attr"], r["gate"]) for r in ENTITY_GATE_ROWS if r["kind"] == kd] for kd in dict.fromkeys(r["kind"] for r in ENTITY_GATE_ROWS)}
FLAG_GATE = tuple(r["attr"] for r in ENTITY_GATE_ROWS if r["gate"] == "flag")


@_gate_cycle
def _flag_readable(conn, entity, audience, known_at=None, attr=None, value=None, valid_on=None, widen=False):
    """A governed key flag's gate, the one flag rule at every entry point (trace, object_page, keyset, key_filter, plan
    and a mart scope): its approved flag_sensitivity fits the audience and every declared flag field passes the field
    gate (deny by default). The gate is every approved value each gate row holds, in every validity period, as known
    today and, when asked, as known at `known_at` (NB63 round 4: a restriction applies retroactively; round 6, R5-B2:
    `valid_on` narrows which keys a flag holds, never its gate, so a flag restricted from a later date is restricted on
    every date, as trace and object_page read it). Every combination must pass: the strictest wins. A gate row with no
    approved value fails closed. With a gate row given with its value (a pending row shown on the page), that row's own
    reading must pass too. NB63 round 16, Antigravity R15-B2: `widen` reads every value each gate row and flag_keys ever
    held, pending and superseded ones included, together (_pending_row_readable): a pending batch's kind is read with
    the batch's fields, never each beside the approved other."""
    ent = _entity_of("flag:", entity) or "flag:"
    held = {P + a: set() for a in FLAG_GATE}
    ever = " OR 1" if widen or _widened_on() else ""
    for k_at in {_cutoff(conn, None), _cutoff(conn, known_at)}:
        for a, v in conn.execute("SELECT attr, value FROM store WHERE entity = ? AND attr IN (%s) AND (approval = 'approved'"
                                 " AND learned_at <= ? AND (superseded_at IS NULL OR superseded_at > ?)%s)"
                                 % (",".join("?" * len(held)), ever), (ent, *held, k_at, k_at)):
            held[a].add(v)
    an = P + (_attr_name(attr) or "")
    if value is not None and attr and an in held:
        held[an].add(value)
    if not all(_flag_reading(conn, dict(zip(held, combo)), audience)
               for combo in itertools.product(*(sorted(v, key=str) or [None] for v in held.values()))):
        return False
    # NB63 round 11, R10-B3: the keys a flag ever held, read as the evaluator reads them (_flag_key_items), name entities
    # of their kinds: a flag holding a key of a kind the audience reads nothing of is not listed to it
    keys = {v for k_at in {_cutoff(conn, None), _cutoff(conn, known_at)} for (v,) in conn.execute(
        "SELECT value FROM store WHERE entity = ? AND attr = ? AND (approval = 'approved' AND learned_at <= ?"
        " AND (superseded_at IS NULL OR superseded_at > ?)%s)" % ever, (ent, P + "flag_keys", k_at, k_at))}
    if value is not None and attr and an == P + "flag_keys":
        keys.add(value)
    # NB63 round 12, R11-B2: each key is read by _ref; a list that doesn't read, or a key that names no known kind (padded,
    # recased, an unknown prefix), closes the flag below the widest audience, as a missing key would
    refs = set()
    for v in keys:
        items = _flag_key_items(v) if v else []
        got = [_ref(conn, x) for x in items or ()]
        if items is None or None in got:
            return audience == max(AUDIENCE, key=AUDIENCE.get)
        refs |= set(got)
    # NB63 round 13, R12-B2: each key the flag holds passes the gate as itself, never as '<kind>:x' (an open field:x
    # opened a flag holding a restricted field). A data entity's gate is its kind's (_kind_readable), so data keys are
    # asked once per kind; a model entity (a field, a mart...) is asked by its own id.
    asked = {}
    for r in sorted(refs):
        key = r if r[0] in MODEL_ENTITY_KINDS else (r[0],)
        if key not in asked:
            asked[key] = _listable(conn, "%s:%s" % r, audience)
        if not asked[key]:
            return False
    return True


@_gate_cycle
def _flag_reading(conn, frows, audience):
    """One reading of a flag's gate rows. A flag field that names a field passes _readable_field; one that names a source
    attribute passes the field gate of every field reading it on the flag's kind (NB63 round 3)."""
    sens = frows.get(P + "flag_sensitivity")
    if not sens or sens not in AUDIENCE or AUDIENCE[sens] > AUDIENCE[audience]:
        return False
    fkind = frows.get(P + "flag_kind")
    # NB63 round 17, Antigravity R16-B1: the kind a flag filters passes the kind gate itself, whatever its fields name (a
    # flag with no fields, or only field names, never read it). No kind, or no kind the audience reads: closed.
    if not _kind_gate(conn, fkind, audience):
        return False
    for item in _ref_list(frows.get(P + "flag_fields")):
        if field(conn, item):
            if not _readable_field(conn, item, audience):
                return False
        else:
            fs = _attr_sensitivity(conn, item, fkind, approved_only=False) if fkind else None
            if fs is None or AUDIENCE[fs] > AUDIENCE[audience]:
                return False
    return True


@_gate_cycle
def _listable(conn, entity, audience):
    """May `entity` be named or listed to `audience` at all (NB63 round 3): the one entity-level gate every listing passes.
    Metadata kinds pass _entity_readable, a flag _flag_readable, a term the gate of the field it defines (nothing
    recorded: closed), an edge the gate of every endpoint it ever named (none: closed). A mart with no fields is closed. A
    surface follows the kinds it covers (_surface_listable, NB63 round 7). A data entity follows its kind
    (_kind_readable). Other model rows (kinds, folders) have no entity gate."""
    ref = _ref(conn, entity)
    if ref is None:   # NB63 round 12, R11-B2: a name no reader can resolve, padded, recased or of no known kind, reads as a missing one
        return audience == max(AUDIENCE, key=AUDIENCE.get)
    kind, entity = ref[0], "%s:%s" % ref
    if kind in GATE_ATTRS:
        return _entity_readable(conn, entity, audience)
    if kind == "flag":
        return _flag_readable(conn, entity, audience)
    if kind == "term":   # NB63 round 4: the field of that name, and every field that ever read the attribute
        readers = _named_by_gate(conn, entity)
        # NB63 round 6, R5-B4: a term nothing records (no term row, no field reading it) is closed, as a missing field is
        if not readers and not conn.execute("SELECT 1 FROM store WHERE entity = ? LIMIT 1", (entity,)).fetchone():
            return False
        return all(_entity_readable(conn, e, audience) for e in readers)
    if kind == "edge":
        held = conn.execute("SELECT attr, value FROM store WHERE entity = ? AND attr IN ('from', 'to', ?, ?)",
                            (entity, P + "join_from", P + "cardinality")).fetchall()
        ends = {v for a, v in held if a in ("from", "to") and v}
        if not ends or not all(_listable(conn, e, audience) for e in ends):   # no endpoint: closed
            return False
        return _edge_key_open(conn, entity, audience)
    if kind == "surface":   # NB63 round 7, R6-B3: a surface follows the kinds it covers
        return _surface_listable(conn, entity, audience)
    if kind in _kinds_declared(conn):   # NB63 round 5, R4-B4: a data entity names a key of its kind
        return _kind_readable(conn, kind, audience)
    return True   # a kind or folder row (kind listability is open), or an entity of a kind no field declares (a code list)


def _edge_key_open(conn, entity, audience, extra=None):
    """The edge gate's attribute reading (_listable). NB63 round 5, R4-B4: a join names its key attribute; every one it
    ever held passes the attribute gate on every kind it ever joined from (Ossie layer_rows' rule). A join attribute with
    no kind to read it on is closed. C100-05 (Antigravity): a one_to_many join's key lives on its 'to' kind
    (claim.member_key joins member to its claims), so while the edge ever held a cardinality that puts it there, every
    'to' kind reads the key too. PR136-AG-04a: `extra` = (attr, value), a row not in the store (a held one), read beside
    the rest; a cardinality outside the allowed codes is read as one that puts the key on the 'to' kind (fail closed)."""
    held = conn.execute("SELECT attr, value FROM store WHERE entity = ? AND attr IN ('from', 'to', ?, ?)",
                        (entity, P + "join_from", P + "cardinality")).fetchall() + ([extra] if extra else [])
    joins = {v for a, v in held if a == P + "join_from" and v}
    froms = {r[1] for r in (_ref(conn, e) for a, e in held if a == "from") if r and r[0] == "kind"}
    if any(a == P + "cardinality" and v not in ("many_to_one", "one_to_one") for a, v in held):
        froms |= {r[1] for r in (_ref(conn, e) for a, e in held if a == "to") if r and r[0] == "kind"}
    return not joins or (bool(froms) and all(_readable(conn, j, fk, audience) for j in joins for fk in froms))


def _kind_gate(conn, kind, audience):
    """A kind a gate row names (a flag's flag_kind, a mart's mart_scope_kind; NB63 round 17): named to the audience as every
    reader names it (_ref_one on kind:) and readable (_kind_readable). Empty or unknown: closed."""
    return bool(kind) and _ref_one(conn, "kind:", kind, audience) == kind and _kind_readable(conn, kind, audience)


def _kind_readable(conn, kind, audience):
    """May `audience` read anything of a declared data kind (NB63 round 5, R4-B4): some attribute of the kind passes the
    attribute gate. A data entity, and a link naming one, is listed only then: a member's page and its family links are
    closed to an audience that reads no member attribute. Remembered while the output pass runs (the store holds still)."""
    memo = getattr(_OUTPUT, "memo", None)
    if memo is not None:
        if ("kind", kind, audience) not in memo:
            _OUTPUT.memo = None
            try:
                memo[("kind", kind, audience)] = _kind_readable(conn, kind, audience)
            finally:
                _OUTPUT.memo = memo
        return memo[("kind", kind, audience)]
    return any(_readable(conn, a, kind, audience) for (a,) in conn.execute(
        "SELECT DISTINCT source_attr FROM sem_fields WHERE entity_kind = ? AND approval = 'approved' AND source_attr IS NOT NULL", (kind,)))


# The nouns a placeholder may say (NB63 round 10, Antigravity R9-B4): the model's own kinds. A data entity's kind is a
# steward's word and may itself be what the audience can't read (a related kind only the restricted audience reads), so
# any other kind reads as a record.
# Both come from kernel/rows/entity-kinds.csv (NB63 round 12), which also says which of them are entity kinds (_ref).
def _entity_kind_rows():
    with Path(__file__).with_name("rows").joinpath("entity-kinds.csv").open(encoding="utf-8") as f:
        return list(csv.DictReader(f))


PLACEHOLDER_NOUNS = {r["kind"]: r["noun"] for r in _entity_kind_rows()}
MODEL_ENTITY_KINDS = frozenset(r["kind"] for r in _entity_kind_rows() if r["entity"] == "yes")


def _tree_kinds(conn):
    """Kinds that hold `parent` rows: the trees under() walks (a code list such as icd10 is one, with no field of its own).
    Remembered while the output pass runs."""
    memo = getattr(_OUTPUT, "memo", None)
    if memo is not None and "trees" in memo:
        return memo["trees"]
    ks = {r[0] for r in conn.execute("SELECT DISTINCT substr(entity, 1, instr(entity, ':') - 1) FROM store"
                                     " WHERE attr = 'parent' AND instr(entity, ':') > 1")}
    if memo is not None:
        memo["trees"] = ks
    return ks


def _kind_held(conn, kind):
    """Does the store hold any entity of `kind` (a kind no field declares is still data, which _attr_readable leaves
    open: a code list, a tree)? Remembered while the output pass runs."""
    memo = getattr(_OUTPUT, "memo", None)
    if memo is not None and ("held", kind) in memo:
        return memo[("held", kind)]
    got = conn.execute("SELECT 1 FROM store WHERE entity GLOB ? LIMIT 1", (kind + ":*",)).fetchone() is not None
    if memo is not None:
        memo[("held", kind)] = got
    return got


def _ref(conn, value):
    """The one reading of a stored or caller value as an entity reference (NB63 round 12, Antigravity R11-B2): (kind, id),
    or None. Surrounding whitespace is stripped; the kind is the text before the first colon and must be a kind the model
    knows, exactly as spelled: one of its own (entity-kinds.csv), a declared data kind, or one the store holds. The id
    must pass the name checks the gate admits names by (name-checks.csv). Every reader that turns a value into an entity
    goes through here (_listable and so _named, _ref_shown and the refs gate; the flag gate; a note's or proposal's
    subject; _attr_readable; under()'s node), so a padded, recased or unknown spelling is never a name some reader skips: it
    is no name. A '|' in the id makes the value a list, and a kind row (kind:x) must name a kind."""
    ref = _ref_parse(value)
    if ref is None:
        return None
    kind, ident = ref
    if kind not in MODEL_ENTITY_KINDS and kind not in _kinds_declared(conn) and not _kind_held(conn, kind):
        return None
    if kind == "kind" and ident not in _kinds_declared(conn) and not _kind_held(conn, ident):   # a kind row names a kind
        return None
    return kind, ident


def _ref_parse(value):
    """The spelling half of _ref (NB63 round 13): (kind, id) as the text spells it, with no store read, or None. Surrounding
    whitespace (str.strip: space, tab, newline, CR, VT, FF, NBSP...) is stripped; the kind is the text before the first
    colon, spelled as a name ([A-Za-z_][\\w.-]*), and kind and id pass name-checks.csv; a '|' makes it a list. _ref adds what
    the store knows. Readers that only need the kind of an entity they hold (a stored row's entity, a placeholder's
    noun, the kind a reference attribute is looked up on) read it here."""
    if not isinstance(value, str):
        return None
    kind, sep, ident = value.strip().partition(":")
    if not sep or not kind or k._name_problem("entity", kind) or k._name_problem("entity", ident) or not re.fullmatch(r"[A-Za-z_][\w.-]*", kind):
        return None
    if "|" in ident:   # the list separator: a value holding one is a list, never one name
        return None
    return kind, ident


def _ref_kind(value):
    """The kind _ref_parse reads in `value`, or None."""
    ref = _ref_parse(value)
    return ref[0] if ref else None


def _entity_of(prefix, value):
    """The entity a value at a reference position names (NB63 round 13), 'kind:id', or None where _ref_parse can't read
    it: a value of the position's own kind (`prefix`, e.g. 'field:') may be written bare ('plan_code') or whole
    ('field:plan_code'); a position of any kind (prefix '') takes the value whole. Stripped as _ref strips."""
    if not isinstance(value, str):
        return None
    v = value.strip()
    if prefix and _ref_kind(v) != prefix[:-1]:
        v = prefix + v
    ref = _ref_parse(v)
    return "%s:%s" % ref if ref else None


def _ref_list(value):
    """The one reader of a '|' list of references (NB63 round 13): its items, each stripped as _ref strips, empty ones
    left out. Each item is then read as one reference (_entity_of, _ref)."""
    return [x.strip() for x in value.split("|") if x.strip()] if isinstance(value, str) else []


def _ref_parts(value):
    """A structured value's parts as written, empty ones included (NB63 round 13): the arity a shape row declares is
    counted on these (sql-object-shapes.csv)."""
    return value.split("|") if isinstance(value, str) else []


def _attr_name(attr):
    """The one reader of an attribute name (NB63 round 13, Antigravity R12-B1): surrounding whitespace stripped as _ref
    strips, then the model's prefix (local.sem.), exactly as spelled, dropped. Any other spelling ('LOCAL.SEM.x',
    'Hierarchy_Parent') is another name, which no reference row and no model attribute carries. None for no name."""
    if not isinstance(attr, str):
        return None
    a = attr.strip()
    a = a[len(P):] if a.startswith(P) else a
    return a or None


def _at_key(value, kind=None, attr=None):
    """Is `value` a calendar key ('@month', '@entity_month', '@ratio': a measure's source or anchor that is no attribute)
    where it stands (NB63 round 13, Antigravity R12-B3)? Only on the attributes whose audience-refs.csv row lists it in
    at_keys, exactly as listed; with no attribute (an output position), any key some row lists. Every other '@' text is
    read as the reference it is written as, and fails closed."""
    keys = AT_KEYS.get((kind, attr), ()) if kind or attr else {x for v in AT_KEYS.values() for x in v}
    return isinstance(value, str) and value in keys


def _placeholder(entity, audience):
    """The neutral text that stands for a name `audience` may not list: it says the kind, never the entity, and never
    a data kind's own name (NB63 round 10: a record)."""
    kind = _ref_kind(entity) or "name"
    noun = PLACEHOLDER_NOUNS.get(kind, "record")
    return "(%s %s not readable by '%s')" % ("an" if noun[:1] in "aeiou" else "a", noun, audience)


def _named(conn, entity, audience, text=None):
    """The gate for a name in text (NB63 round 5): a refusal or status message is an audience output, so it shows a field,
    edge, flag, mart or data entity, or a text it owns (`text`, e.g. a pairing's rule under its edge), only where
    _listable passes for `audience`; elsewhere a neutral placeholder that names no entity. An attribute is named under
    its term (term:<attr>). Never an existence oracle: a missing entity and an unreadable one read the same. A text that
    names several entities (a broken group_of chain) gives them as a list: shown only where every one is listable."""
    ents = list(entity) if isinstance(entity, (list, tuple)) else [entity]
    if ents and all(e and _listable(conn, e, audience) for e in ents):
        return entity if text is None else text
    return _placeholder(ents[0] if ents else None, audience)


def _mart_out(conn, mart_rows, audience):
    """The mart block plan() and stitch() return (NB63 round 6, R5-B1): an audience output like the Q1c step that names
    the mart, so its name, subject and scope pass the mart's gate the same way."""
    ent = mart_rows["entity"]
    return {"mart": _named(conn, ent, audience),
            "subject": _named(conn, ent, audience, mart_rows["subject"]) if mart_rows["subject"] is not None else None,
            "scope": _named(conn, ent, audience, mart_rows["scope"]) if mart_rows["scope"] else None}


def _mart_denied(conn, mart_rows, audience, known_at=None):
    """A mart closed to `audience` for the audience's sake (NB63 round 8, R7-B1): a field it publishes, in any reading of
    its gate, isn't readable by the audience, its scope kind isn't (C100-01a, Antigravity: a mart scoped to a kind the
    audience can't read answered), or its scope key set is refused to the audience and not to the widest one (a
    restricted or missing flag or attribute: the two read the same; C100-01b: any such refusal, not only 'deny by
    default', which named a hidden flag). plan() and stitch() refuse such a mart exactly as a missing one. The mart as
    read at known_at (`mart_rows`) passes the same checks as its gate readings today (C100-01c: a mart read as of a
    time when it was restricted skipped the gate and served its restricted-era subject). A mart whose gate fails for
    another reason (a scope with no kind, a flag to refresh) is the steward's own broken mart: its diagnostic stays."""
    ent = mart_rows["entity"]
    then = {"mart_fields": "|".join(mart_rows["fields"]), "mart_scope_kind": mart_rows.get("scope_kind"),
            "mart_scope": mart_rows.get("scope")}
    readings = [(r, None) for r in _gate_readings(conn, ent, GATE_ATTRS["mart"])] + [(then, known_at)]
    if _listable(conn, ent, audience):
        readings = readings[-1:]   # today's gate passes: the mart as read at known_at must too
    if any(not _readable_field(conn, x, audience) for r, _ in readings for x in _ref_list(r.get("mart_fields"))):
        return True
    widest = max(AUDIENCE, key=AUDIENCE.get)
    for r, at in readings:
        if r.get("mart_scope_kind") and not _kind_gate(conn, r["mart_scope_kind"], audience):
            return True
        if r.get("mart_scope") and r.get("mart_scope_kind"):
            ks = keyset(conn, r["mart_scope"], r["mart_scope_kind"], known_at=at, audience=audience)
            _drop_keyset(conn, ks)
            if ks.get("status") == "ok":
                continue
            if "deny by default" in ks.get("status", ""):
                return True
            wide = keyset(conn, r["mart_scope"], r["mart_scope_kind"], known_at=at, audience=widest)
            _drop_keyset(conn, wide)
            if wide.get("status") == "ok":
                return True
            # PR136-AG-02 (Antigravity): refused for another reason too is not the steward's own broken mart unless it is
            # the same refusal. A scope failing on a hidden flag for the audience and on a missing key for the widest one
            # named the hidden flag: only the one refusal every audience gets keeps its diagnostic
            if ks.get("status", "").replace("'%s'" % audience, "'%s'" % widest) != wide.get("status", ""):
                return True
    return False


def _names(conn, prefix, names, audience):
    """The names in `names` (each `prefix` + name an entity) that `audience` may list, for a message that lists them;
    the rest are left out, as a listing leaves them out (NB63 round 5, R4-B2)."""
    return [n for n in names if _listable(conn, prefix + n, audience)]


@_gate_cycle
def _surface_listable(conn, surface, audience):
    """The surface gate (NB63 round 7, R6-B3: surfaces had none, so export_model and a surface's page listed restricted
    surfaces to every audience). A surface is listable when the audience reads every data kind it covers, in every value
    covers_kinds ever held (NB63 round 8, R7-B7: a surface rebuilt off a restricted kind still names it in its history,
    which trace shows), and, unless it is the store itself ('*' covers: tall, intake), when the audience may list at
    least one attribute it covers now (R7-P1: a surface covering nothing the audience reads can never serve it). A
    surface with no covers_kinds or no covers recorded is closed. Its covers list passes the term gate separately
    (_gate_refs). Remembered while an audience call runs (the store holds still)."""
    memo = getattr(_OUTPUT, "memo", None)
    if memo is not None:
        if ("surface", surface, audience) not in memo:
            _OUTPUT.memo = None
            try:
                memo[("surface", surface, audience)] = _surface_listable.__wrapped__(conn, surface, audience)
            finally:
                _OUTPUT.memo = memo
        return memo[("surface", surface, audience)]
    held = [v for (v,) in conn.execute("SELECT DISTINCT value FROM store WHERE entity = ? AND attr = ?", (surface, P + "covers_kinds"))]
    if not held:
        return False
    for v in held:
        kinds = _ref_list(v)
        if not kinds:
            return False
        if kinds != ["*"] and not all(_kind_readable(conn, kk, audience) for kk in kinds):
            return False
    return _covers_open(conn, [v for (v,) in conn.execute("SELECT DISTINCT value FROM store WHERE entity = ? AND attr = ?"
                                                          " AND superseded_at IS NULL", (surface, P + "covers"))], audience)


def _covers_open(conn, values, audience):
    """Do the covers `values` hold the store ('*') or some attribute `audience` may list (the surface gate's any-of)."""
    covers = {x for v in values for x in _ref_list(v)}
    return "*" in covers or any(_listable(conn, _entity_of("term:", a) or "", audience) for a in sorted(covers) if not _at_key(a, "surface", "covers"))


def _audience_refs():
    """kernel/rows/audience-refs.csv (NB63 round 9): which attribute on which entity kind holds a reference to another
    entity (a field, an attribute, any entity, a '|' list of them, a document surface's spec, or a proposal's value read
    as its proposed attribute), so every reader shows its stored values through _ref_shown."""
    return {(r["kind"], r["attr"]): r["refers_to"] for r in _audience_ref_rows() if r["refers_to"] not in REF_AS_IS}


def _audience_ref_rows():
    with Path(__file__).with_name("rows").joinpath("audience-refs.csv").open(encoding="utf-8") as f:
        return list(csv.DictReader(f))


def _sql_object_shapes():
    """kernel/rows/sql-object-shapes.csv (NB63 round 13, Antigravity R12-B3): the parts of a surface's sql_object by the
    surface's form. A part is a slot (table, kind, term), or two joined by '=' (kind=table); a trailing '+' repeats it."""
    with Path(__file__).with_name("rows").joinpath("sql-object-shapes.csv").open(encoding="utf-8") as f:
        return {r["form"]: r["parts"].split("|") for r in csv.DictReader(f)}


def _sql_object_slots():
    """kernel/rows/sql-object-slots.csv (NB63 round 14, Antigravity R13-B3): the gate each slot of a shape passes. A kind
    and a term slot pass the gate of their refers_to kind (REF_PREFIX); a table slot the table name shape and its surface."""
    with Path(__file__).with_name("rows").joinpath("sql-object-slots.csv").open(encoding="utf-8") as f:
        return {r["slot"]: r["gate"] for r in csv.DictReader(f)}


def _sem_term_kind_rows():
    with Path(__file__).with_name("rows").joinpath("sem-term-kinds.csv").open(encoding="utf-8") as f:
        return list(csv.DictReader(f))


def _model_attrs():
    """The attributes of each of the model's own kinds (NB63 round 14, Antigravity R13-B2: one set for every kind let a
    field's proposal of flag_keys, a mart's of hierarchy_parent or a surface's of deprecated_by pass as a model attribute
    and be read under no reference row): the rows of audience-refs.csv by their kind column, the dictionary's attributes
    (SEM_TERMS) by the kinds sem-term-kinds.csv says carry each, the kernel's term attributes (term-attrs.csv) on term, and
    the kernel's own attributes of the other model kinds (kernel-model-attrs.csv: an edge's from, kind, to and rule)."""
    out = {}
    for r in _audience_ref_rows():
        out.setdefault(r["kind"], set()).add(r["attr"])
    for r in _sem_term_kind_rows():
        for kd in r["kinds"].split("|"):
            out.setdefault(kd, set()).add(r["attr"])
    out.setdefault("term", set()).update(r["attr"] for r in k.TERM_ATTRS)
    # NB63 round 15 (Antigravity's R14 note): the kernel's own attributes of a model kind (an edge's kind and rule)
    with Path(__file__).with_name("rows").joinpath("kernel-model-attrs.csv").open(encoding="utf-8") as f:
        for r in csv.DictReader(f):
            out.setdefault(r["kind"], set()).add(r["attr"])
    return {kd: frozenset(v) for kd, v in out.items()}


REF_PREFIX = {"field": "field:", "fields": "field:", "term": "term:", "terms": "term:", "entity": "", "entities": "",
              "kind": "kind:", "kinds": "kind:"}
# NB63 round 10: the rest of audience-refs.csv's vocabulary. `names`: a '|' list of fields or attributes (a flag's
# flag_fields); `expr`: a key-set expression (a mart's scope), shown whole where every name it reads is listable, else
# one placeholder; `proposed` and `doc_spec` as round 9. `none` is a row for an attribute a reader might take for a
# reference and isn't (a value that only looks like a name, a calendar window, a model vocabulary word): the
# completeness test (t88_nb63r10_reference_attributes_complete_by_construction) reads it as decided, the gate shows it.
REF_AS_IS = ("none",)
# NB63 round 11: `flag_keys`, a flag's key list, read as the evaluator reads it (_flag_key_items: a JSON array or a '|' list).
# NB63 round 14, Antigravity R13-F2: `view`, a flag's flag_from_view: a plain SQL view name is no entity and stays (its row);
# any other value is read as the entity it names.
# NB63 round 15, Antigravity R14-B2: `attr`, a proposal's proposed_attr: an attribute of the subject's kind.
# NB63 round 16, Antigravity R15-B4: `shape`, a surface's assumes: shape tokens on data kinds (_shape_tokens).
REF_KINDS = set(REF_PREFIX) | {"names", "expr", "proposed", "doc_spec", "flag_keys", "view", "attr", "shape"} | set(REF_AS_IS)
AUDIENCE_REFS = _audience_refs()
# NB63 round 13, Antigravity R12-B3: the calendar keys an attribute carries, from audience-refs.csv's at_keys column; every
# other attribute carries none, so an '@' text there is read as the reference it is written as (_at_key)
AT_KEYS = {(r["kind"], r["attr"]): frozenset(x for x in r["at_keys"].split("|") if x) for r in _audience_ref_rows() if r["at_keys"]}
# NB63 round 13, Antigravity R12-B1: the attributes of the model's own kinds. A proposal on a model entity of any other
# attribute (a padded, recased or unknown spelling) has its value closed below the widest audience: no reader reads it.
# NB63 round 14, R13-B2: by kind (_model_attrs), so an attribute of another kind is no attribute of this one.
SQL_OBJECT_SHAPES = _sql_object_shapes()
SQL_OBJECT_SLOTS = _sql_object_slots()
MODEL_ATTRS = _model_attrs()
# NB63 round 14, Codex R13-F1: the characters that structure a sql_object (sql-object-shapes.csv: '|' between parts,
# '=' in kind=table, ':' an entity's kind); a table name holds none of them, and is otherwise any name the gate admits
SQL_OBJECT_MARKS = frozenset(":|=")


def _sql_name(value):
    """Is `value` a table or view name as a builder writes one (NB63 round 14, R13-F1: round 13's [A-Za-z_][\\w.]* hid
    sr_paid-by-form, a rollup build_surfaces wrote and quoted with _qi): a name name-checks.csv admits (not empty, not
    padded, no control, format or separator character) holding no SQL_OBJECT_MARKS."""
    return isinstance(value, str) and not k._name_problem("entity", value) and not SQL_OBJECT_MARKS & set(value)


def _ref_shown(conn, entity, attr, value, audience, row=None, _seen=()):
    """The one gate for a stored value of a reference attribute (NB63 round 9, Antigravity R8-B8): `value`, held by
    `entity`'s `attr`, as `audience` may see it. A single reference the audience can't list becomes its kind's
    placeholder; a '|' list keeps the names the audience may list (None when none is left; '*' and the calendar keys the
    attribute's row lists stay); a surface's sql_object is read in the shape its form gives it; a proposal's value is
    read as the value of the attribute it proposes on its subject (`row` may carry subject and proposed_attr; otherwise
    every value they ever held is read, and the strictest reading wins; a proposal read again inside its own reading, a
    cycle, is closed: NB63 round 11). An attribute no row in audience-refs.csv names comes back as it is. NB63 round 13:
    the entity's kind is read by _ref_parse, the attribute by _attr_name, list items by _ref_list and each reference by
    _entity_of, the readers every gate uses, so no spelling one reader strips is taken as written by another."""
    kind, a = _ref_kind(entity), _attr_name(attr)
    ref = AUDIENCE_REFS.get((kind, a))
    if ref is None or not isinstance(value, str) or value in ("", "*") or _PLACEHOLDER.fullmatch(value):
        return value
    widest = audience == max(AUDIENCE, key=AUDIENCE.get)
    at = AT_KEYS.get((kind, a), frozenset())
    row = row or {}
    held = lambda x: {v for (v,) in conn.execute("SELECT DISTINCT value FROM store WHERE entity = ? AND attr = ?", (entity, P + x)) if v}
    if ref == "attr":
        # NB63 round 15, Antigravity R14-B2: a proposal's proposed_attr, an attribute of its subject's kind (round 14 read it
        # as a model vocabulary word, `none`, so a restricted attribute or field name proposed on an open subject was shown).
        # Every subject the proposal ever named, with the row's own, read as the gate reads it (_ref); the attribute as
        # _attr_name reads it. On a model subject it is shown where that kind has the attribute (MODEL_ATTRS); on a data
        # subject where the attribute gate passes on its kind; otherwise one placeholder below the widest audience.
        subjects = held("subject") | ({row["subject"]} if row.get("subject") else set())
        sa = _attr_name(value)
        for subj in sorted(subjects) or [None]:
            sref = _ref(conn, subj) if subj else None
            ok = sref is not None and sa is not None and (
                sa in MODEL_ATTRS.get(sref[0], ()) if sref[0] in MODEL_ENTITY_KINDS else _readable(conn, sa, sref[0], audience))
            if not ok and not widest:
                return _placeholder("term:x", audience)
        return value
    if ref == "proposed":
        # NB63 round 10, R9-B3: every subject and attribute the proposal ever named, with the row's own, and the strictest
        # reading wins: a pending row rewriting proposed_attr (hierarchy_parent -> meaning) no longer unlocks the value
        subjects = held("subject") | ({row["subject"]} if row.get("subject") else set())
        attrs = held("proposed_attr") | ({row["proposed_attr"]} if row.get("proposed_attr") else set())
        if entity in _seen or (not widest and not (subjects and attrs)):   # NB63 round 11: a cycle; round 13: no reading at all
            return _placeholder("proposal:x", audience)
        shown = set()
        for subj, pa in itertools.product(sorted(subjects), sorted(attrs)):
            # NB63 round 13, R12-B1: the subject as the proposal gate reads it (_ref), the attribute as _attr_name reads it;
            # one neither reads, or an attribute of a model entity the model doesn't have, is no reading: closed
            sref, sa = _ref(conn, subj), _attr_name(pa)
            if sref is None or sa is None or (sref[0] in MODEL_ENTITY_KINDS and sa not in MODEL_ATTRS.get(sref[0], ())):
                if not widest:
                    return _placeholder("proposal:x", audience)
                continue
            shown.add(_ref_shown(conn, "%s:%s" % sref, sa, value, audience, _seen=_seen + (entity,)))
        shown -= {value}
        if not shown:
            return value
        closed = [x for x in shown if x is None or _PLACEHOLDER.fullmatch(x)]
        if closed:
            return sorted(closed, key=str)[0]
        # NB63 round 14 (Antigravity R13 note): one reading is the value as shown, in its own shape (a document spec with
        # a placeholder in a slot was cut to the items every reading kept, four parts of five); several readings with a
        # placeholder inside one are closed whole
        if len(shown) == 1:
            return next(iter(shown))
        if any(_PLACEHOLDER.search(x) for x in shown):
            return _placeholder("proposal:x", audience)
        # a list is read as the evaluator reads it (a JSON array or a '|' list: _flag_key_items), and kept in its own form
        items = _flag_key_items(value) or []
        keep = [x for x in items if all(x in (_flag_key_items(y) or []) for y in shown)]
        return (json.dumps(keep) if value.lstrip().startswith("[") else "|".join(keep)) if keep else None
    if ref == "expr":   # a key-set expression: whole, or one placeholder (the names it reads, missing or unlistable; or unreadable)
        # NB63 round 14, Antigravity H6: and every tree it walks clears the tree gate keyset() clears it by (_tree_readable:
        # its kind and the parent attribute of that kind), so an open kind whose parent only a restricted field reads is closed
        # C100-06 (Antigravity): and below the widest audience every attribute it reads, and every anyattr() it matches, is
        # read as keyset() reads it: on the kind the expression runs on (every mart_scope_kind the mart ever held), never by
        # the term gate alone (an unmapped term, or one read on another kind, was shown while keyset() refused it)
        r = _expr_parse(conn, value)
        kinds = held("mart_scope_kind") | ({row["mart_scope_kind"]} if row.get("mart_scope_kind") else set())
        # (a hop filter's own atoms run on the kind the hop reaches, which the store decides: they keep the term gate)
        own = (r or {}).get("own_anyattrs", ())
        mine = (r or {}).get("own_attrs", ())
        on_kind = widest or ((bool(kinds) or not (mine or own)) and all(_readable(conn, a, kk, audience) for a in mine for kk in kinds))
        # PR136-AG-05 (Antigravity): but a hop's or a via() path's attribute is still read on some kind, so it must be
        # readable on at least one declared kind (an unmapped term or a local.sem.* meta-term no field reads anywhere,
        # which keyset() refuses on every kind, was shown); a hop's anyattr() likewise matches a term read on some kind
        declared = _kinds_declared(conn) if not widest and r is not None else ()
        read = [x for x in (_ref_parse(e) for e in (r or {}).get("names", ())) if x and x[0] == "term"]
        some_kind = widest or r is None or all(any(_readable(conn, x[1], kk, audience) for kk in declared) for x in read)
        return (value if r is not None and all(_listable(conn, e, audience) for e in r["names"])
                and all(_tree_readable(conn, t, root, audience) for t, root in r["trees"]) and on_kind and some_kind
                and (widest or all(_anyattr_shown(conn, kk, vv, audience, kinds if (kk, vv) in own else declared, any_kind=(kk, vv) not in own)
                                   for kk, vv in r.get("anyattrs", ())))
                else _placeholder("keyset:x", audience))
    if ref == "shape":
        # NB63 round 16, Antigravity R15-B4: a surface's assumes, read as _assumption_broken reads it (_shape_tokens). Whole
        # where every part reads and each kind is a data kind the audience reads (the surface gate's reading of a kind,
        # _kind_readable), else one placeholder: a restricted kind's, field's or attribute's name was shown
        toks = _shape_tokens(value)
        ok = bool(toks) and all(t == "pre_summed" or (t is not None and _kind_readable(conn, t[0], audience)) for t in toks)
        return value if ok or widest else _placeholder("name:x", audience)
    if ref == "flag_keys":   # NB63 round 11, R10-B3: the keys the evaluator reads, kept where the audience may list them, in the stored form
        items = _flag_key_items(value)
        keep = [x for x in items or [] if isinstance(x, str) and x and _listable(conn, x, audience)]
        if items is None or not keep:
            return None
        return value if keep == items else (json.dumps(keep) if value.lstrip().startswith("[") else "|".join(keep))
    if ref == "names":   # fields or attributes: a part is kept where either reading of it is listable
        keep = [x for x in _ref_list(value) if any(e and _listable(conn, e, audience) for e in (_entity_of("field:", x), _entity_of("term:", x)))]
        return "|".join(keep) or None
    if ref == "view":   # NB63 round 14, R13-F2: a plain view name stays (its row); anything else is the entity it names
        return value if _sql_name(value) else _ref_one(conn, "", value, audience, at)
    if ref == "doc_spec":   # NB63 round 13, R12-B3: read in the shape of every form the surface ever held; the strictest wins
        forms = {v for (v,) in conn.execute("SELECT DISTINCT value FROM store WHERE entity = ? AND attr = ?", (entity, P + "form"))}
        forms |= {row["form"]} if row and row.get("form") else set()
        readings = {_sql_object_shown(conn, f, value, audience, entity) for f in sorted(forms, key=str) or [None]}
        if None in readings:
            return value if widest else _placeholder("name:x", audience)
        return sorted(readings, key=lambda x: (x == value, x))[0]
    prefix = REF_PREFIX[ref]
    if ref.endswith("s"):
        keep = [x for x in _ref_list(value) if x == "*" or x in at or _listable(conn, _entity_of(prefix, x) or "", audience)]
        return "|".join(keep) or None
    return _ref_one(conn, prefix, value, audience, at)


def _sql_object_shown(conn, form, value, audience, surface):
    """A surface's sql_object read in the shape sql-object-shapes.csv gives its form (NB63 round 13, Antigravity R12-B3:
    a five-part document spec was gated, and any other count of parts was shown whole). Each part passes the gate its
    slot has (sql-object-slots.csv; NB63 round 14, R13-B3: a kind slot was read as a plain name, so a restricted field
    there was shown): a kind or term slot the kind or term gate, its placeholder where the audience can't list it; a table
    slot the table name shape (_sql_name) and `surface`'s own gate. None where the value has another shape (the wrong
    number of parts, a part that is no name, a table of a surface the audience can't list), which the caller closes below
    the widest audience."""
    shape = SQL_OBJECT_SHAPES.get(form) or SQL_OBJECT_SHAPES["*"]
    parts = _ref_parts(value)
    if shape[-1].endswith("+"):
        shape = shape[:-1] + [shape[-1][:-1]] * max(1, len(parts) - len(shape) + 1)
    if len(parts) != len(shape):
        return None
    out = []
    for slot, x in zip(shape, parts):
        pieces = [x] if "=" not in slot else list(x.partition("=")[::2]) if x.count("=") == 1 else None
        if pieces is None:
            return None
        shown = [_slot_shown(conn, sl_, y, audience, surface) for sl_, y in zip(slot.split("="), pieces)]
        if None in shown:
            return None
        out.append("=".join(shown))
    return "|".join(out)


def _slot_shown(conn, slot, value, audience, surface):
    """One part of a sql_object as `audience` may see it, by its slot's gate (sql-object-slots.csv), or None (no such
    slot; a table that is no table name, or of a surface the audience can't list)."""
    gate = SQL_OBJECT_SLOTS.get(slot)
    if not value:   # NB63 round 15 (Antigravity's R14 note): an empty slot is no reading of its slot (_ref_one keeps "")
        return None
    if gate == "table":
        return value if _sql_name(value) and _listable(conn, surface, audience) else None
    if gate in REF_PREFIX:
        return _ref_one(conn, REF_PREFIX[gate], value, audience)
    return None


def _expr_entities(conn, expr):
    """The entities a key-set expression names (a mart's scope, a proposal of one): every attribute (term:) and flag
    (flag:) the key-set parser itself reads in it, hop filters included (_keyset with _parse_only: the parser keyset()
    evaluates with, so every form it reads is read here; NB63 round 11, Antigravity R10-B2: round 10's own pair of regexes
    missed seven). None where the parser can't read the expression: no gate may show what it can't read."""
    r = _expr_parse(conn, expr)
    return list(r["names"]) if r else None


def _anyattr_shown(conn, key, val, audience, kinds=(), any_kind=False):
    """May `audience` see a stored anyattr(key=val) (Antigravity's PR 87 recheck, BYP-01 to 03): the key is a declared
    term attribute (MODEL_ATTRS), a reference value passes _ref_shown, and some term the audience may list holds that
    key and value, read under every spelling of the key. Nothing listable matching: closed (BYP-02b/c, fail closed), and
    a restricted term that also matches changes nothing (BYP-03).
    This is conservative dependency discovery over stored term history, with no approval or date filter (Codex, PR 87):
    a term once holding the key and value counts. Run-time matching (keyset) still reads approved terms at the time asked.
    C100-06 (Antigravity): with `kinds` (the kinds the expression runs on), the matching term's attribute must also be
    readable on each of them, as keyset() matches it: a term of another kind, or a local.sem.* meta-term no field reads,
    matched here while keyset() refused it. PR136-AG-05: with `any_kind` (a hop's anyattr(), whose kind the store
    decides), on at least one of `kinds` (the declared kinds) instead of on each."""
    a = _attr_name(key)
    if a not in MODEL_ATTRS.get("term", ()):
        return False
    if AUDIENCE_REFS.get(("term", a)) and _ref_shown(conn, "term:x", a, val, audience) != val:
        return False
    terms = [e for (e,) in conn.execute(
        "SELECT DISTINCT entity FROM store WHERE entity GLOB 'term:*' AND attr IN (?, ?) AND value = ?", (a, P + a, val))
        if _listable(conn, e, audience)]
    if any_kind:
        return any(_readable(conn, _ref_parse(e)[1], kk, audience) for e in terms for kk in kinds)
    return bool(terms) and all(any(_readable(conn, _ref_parse(e)[1], kk, audience) for e in terms) for kk in kinds)


def _expr_parse(conn, expr):
    """The key-set parser's reading of `expr` (_keyset with _parse_only): its names and the trees under() walks, or None
    where it can't read it."""
    if not isinstance(expr, str):
        return None
    r = _keyset(conn, expr, None, audience=max(AUDIENCE, key=AUDIENCE.get), _parse_only=True)
    return r if r.get("status") == "parsed" else None


# ---------------------------------------------------------------- generated SQL is an output (NB63 rounds 10 and 11)
# Round 10 read what a generated SQL string names from the string (its literals, quoted identifiers and qualified columns),
# and every column of the store (entity, attr, valid_from...), of a surface (dim_sk, month), the literal 'approved' and
# every output alias became a name: one restricted field called `entity` refused every lower-audience report (Antigravity
# R10-B1, Codex). The code that writes SQL knows what it reads; it says so as it writes (_SQL.refs: _compile's use(),
# _keyset's atoms), and the text is never read for names.


def _sql_closed(conn, sql, audience):
    """The references of generated SQL that `audience` may not list (sorted): a field under its own gate, an attribute
    under the term gate. SQL that carries no recorded references (a plain string) is closed below the widest audience:
    what it reads is not known, so it is not shown. The one check every SQL output passes (plan, keyset, the output
    pass's `sql` positions)."""
    if not isinstance(sql, _SQL):
        return [] if AUDIENCE[audience] >= max(AUDIENCE.values()) else ["sql:unrecorded"]
    return [e for e in sql.refs if not _listable(conn, e, audience)]


def _sql_shown(conn, sql, audience):
    """Generated SQL as `audience` may see it: whole, or 'SQL not shown' (never half-redacted)."""
    if not isinstance(sql, str) or _SQL_HIDDEN.fullmatch(sql) or not _sql_closed(conn, sql, audience):
        return sql
    return "(SQL not shown: it reads %s)" % _placeholder("term:x", audience)


_SQL_HIDDEN = re.compile(r"\(SQL not shown: it reads \((?:a|an) [a-z_]+ not readable by '[a-z]+'\)\)")


def _ref_one(conn, prefix, value, audience, at=()):
    """One referenced name: itself where `audience` may list it, else its kind's placeholder. A calendar key stays only
    where the attribute's row lists it (`at`; NB63 round 13, R12-B3: any '@' text passed on every attribute)."""
    if not value or value in at or _PLACEHOLDER.fullmatch(value):
        return value
    entity = _entity_of(prefix, value)
    return value if entity and _listable(conn, entity, audience) else _placeholder(entity or prefix or "name:", audience)


def _gate_refs(conn, entity, row, audience, attr=None):
    """A row about `entity` as `audience` may see it (NB63 round 9): each column that is a reference attribute of the
    entity's kind (a listed row: a surface's covers and star_anchor, a field's hierarchy_parent, a proposal's value), and
    a stored row's value when its attribute (the row's own, or `attr`, the reader's binding) is one, pass _ref_shown."""
    out = row
    kind = _ref_kind(entity)
    for col, v in row.items():
        if col not in ("value", "attr") and (kind, col) in AUDIENCE_REFS:
            shown = _ref_shown(conn, entity, col, v, audience, row)
            if shown != v:
                out = dict(out, **{col: shown})
    a = row.get("attr") or attr
    if a and "value" in row:
        stored = row.get("entity") or entity
        shown = _ref_shown(conn, stored, a, row["value"], audience)
        if shown != row["value"]:
            out = dict(out, value=shown)
    return out


# ---------------------------------------------------------------- the output pass, by position (NB63 round 8)
# Round 7 matched every string an audience function returned against every entity name, and both reviewers showed why
# that is wrong: a restricted field named `status` or `request` erased a response key, one named `answered` rewrote the
# status value, and fields named PROF and INST collapsed two claim categories into one placeholder (Codex R7-B1/B2,
# Antigravity R7-B2). Values are not names. kernel/rows/audience-output-shape.csv says instead, for each audience
# function, which positions in its output hold which kind of name (or a text an entity owns, beside its owner); the
# pass replaces a value at one of those positions with _named's placeholder when the audience can't list it, and never
# touches a key, a data row, a free-text message or anything at a position no row declares. Messages are built from
# _named()/_names() where they are made (the structural test t83_nb63r5_messages_name_through_the_gate).
OUTPUT_KINDS = {"field": "field:", "term": "term:", "surface": "surface:", "mart": "mart:", "flag": "flag:", "edge": "edge:",
                "entity": "", "fields": "field:", "terms": "term:", "text": None,   # a name of a kind, an entity, a '|' list, an owned text
                "item": "",   # NB63 round 14: an Ossie receipt item: an entity key (judged as `entity`), or the bridge's own words
                "ref": None,   # NB63 round 9: a reference attribute's value, judged by _ref_shown with its owner (the sibling holding its entity)
                "sql": None,   # NB63 round 10: generated SQL, judged whole by _sql_shown (round 11: by the references its builder recorded)
                "row": None, "none": None, "data": None, "message": None, "echo": None, "page": None, "file": None, "stored": None}
# NB63 round 9: positions that hold no name to replace, each declared so the coverage test knows every returned string's
# position: a row of an entity (its owner the column holding it), a value that is never a name (a tier, a date, a hash),
# data (a key, an amount, a dimension value: gated before it is read), a message built through _named, the caller's own
# words echoed (missing and unlistable read the same, t86_nb63r8_b1), a page rendered from gated rows, an Ossie file
# built from layer_rows' gated rows, a stored value a row gate already showed through _ref_shown. A subtree position
# covers everything under it.
NON_NAME_KINDS = ("row", "none", "data", "message", "echo", "page", "file", "stored")
OWNED_KINDS = ("text", "ref", "row")   # a position whose row names its owner


def _output_shape():
    with Path(__file__).with_name("rows").joinpath("audience-output-shape.csv").open(encoding="utf-8") as f:
        shape = {}
        for r in csv.DictReader(f):
            shape.setdefault(r["function"], []).append(r)
        return shape


OUTPUT_SHAPE = _output_shape()


def _output_words():
    """kernel/rows/audience-output-words.csv (NB63 round 14, Antigravity R13-F2): the words an `entity` position may hold
    that name no entity (plan's 'stitched'). Every other value at an entity position is read as the entity it names."""
    with Path(__file__).with_name("rows").joinpath("audience-output-words.csv").open(encoding="utf-8") as f:
        out = {}
        for r in csv.DictReader(f):
            out.setdefault((r["function"], r["path"]), set()).add(r["word"])
        return out


OUTPUT_WORDS = _output_words()
_PATH_STEP = re.compile(r"\[\*\]|\{\*\}|\[\d+\]|[^.\[{]+")


def _redact(conn, obj, function, audience):
    """The output pass for `function`'s answer `obj` at `audience`: a copy in which each value at a position
    audience-output-shape.csv declares for `function` is _named's placeholder when the audience can't list what it names
    (a field, an attribute, an entity with its kind, a '|' list of fields or attributes, or a text whose owner sits at a
    sibling position). Nothing else is read or changed: no key, no data row, no message. Nothing to replace: `obj` comes
    back as it is."""
    rows = OUTPUT_SHAPE.get(function)
    if not rows or obj is None or isinstance(obj, (str, int, float, bool)):
        return obj
    memo = {}

    def ok(entity):
        if entity not in memo:
            memo[entity] = _listable(conn, entity, audience)
        return memo[entity]

    def judge(value, kind, owner, attr=None, parent=None, words=()):
        """The value shown at a position of `kind` (owner: the owning entity of a text or a reference attribute; words: the
        words audience-output-words.csv lets the position hold)."""
        if not isinstance(value, str) or value in ("", "*") or _PLACEHOLDER.fullmatch(value) or value in words:
            return value
        if kind == "ref":   # NB63 round 9: the one helper every reader of a reference attribute uses
            return _ref_shown(conn, owner, attr, value, audience, parent if isinstance(parent, dict) else None)
        if kind == "sql":   # NB63 round 10: whole, or not shown
            return _sql_shown(conn, value, audience)
        if kind == "text":
            return value if owner and isinstance(owner, str) and ok(owner) else _placeholder(owner or "name", audience)
        prefix = OUTPUT_KINDS[kind]
        if kind in ("fields", "terms"):
            return "|".join(judge(x, kind[:-1], None) for x in _ref_list(value))
        if _at_key(value):   # a calendar key some attribute's row lists (NB63 round 13: no other '@' text)
            return value
        # NB63 round 14, Antigravity R13-F2: text with no colon passed every `entity` position (a restricted field's bare
        # name at served_by.surface or keyset.flags was shown); only an Ossie receipt item holds words, by its row
        if kind == "item" and ":" not in value:
            return value
        entity = _entity_of(prefix, value)
        return value if entity and ok(entity) else _placeholder(entity or prefix or "name:", audience)

    def apply(node, steps, kind, owner_key, parent, attr=None, words=()):
        if not steps:
            if kind.startswith("@"):
                return _redact(conn, node, kind[1:], audience)
            owner = parent.get(owner_key) if owner_key and isinstance(parent, dict) else None
            return ([judge(v, kind, owner, attr, parent, words) for v in node] if isinstance(node, list)
                    else judge(node, kind, owner, attr, parent, words))
        step, rest = steps[0], steps[1:]
        if step == "[*]" and isinstance(node, (list, tuple)):
            return type(node)(apply(v, rest, kind, owner_key, node, None, words) for v in node)
        if step.startswith("[") and step != "[*]" and isinstance(node, (list, tuple)):
            i = int(step[1:-1])
            if i < len(node):
                return type(node)(apply(v, rest, kind, owner_key, node, None, words) if j == i else v for j, v in enumerate(node))
            return node
        if step == "{*}" and isinstance(node, dict):
            return {kk: apply(v, rest, kind, owner_key, node, None, words) for kk, v in node.items()}
        if isinstance(node, dict) and step in node:
            return dict(node, **{step: apply(node[step], rest, kind, owner_key, node, step, words)})
        return node

    out = obj
    for r in sorted(rows, key=lambda r: r["as"] not in ("text", "ref")):   # owned values first: each is judged by its owner's own value
        if r["as"] not in NON_NAME_KINDS:
            out = apply(out, _PATH_STEP.findall(r["path"]), r["as"], r.get("owner") or None, None,
                        words=OUTPUT_WORDS.get((function, r["path"]), ()))
    return obj if out == obj else out


_PLACEHOLDER = re.compile(r"\((?:a|an) [a-z_]+ not readable by '[a-z]+'\)")


# ---------------------------------------------------------------- the one audience gate, as rows (NB63 round 4)
# kernel/rows/audience-sources.csv names every source an audience-taking function reads (a store table or view, a
# sem_* view or pivot, a k.* or semantic-layer read helper, the sample plans of an export), the column or columns that
# hold the entities its rows are gated on, and the gate rule. _gated() is the one reader those rows drive; a structural
# test (t82_nb63r4_one_audience_gate_as_rows) holds every audience function to it, both ways.
EDGE_COLS = ("edge", "from_entity", "kind", "to_entity", "rule", "approval", "origin")
_SOURCE_TEMPLATE = re.compile(r"\{(\w+)\}")


def _audience_names():
    """kernel/rows/audience-names.csv: each name-bearing key a message or a returned row may carry, and what it names."""
    with Path(__file__).with_name("rows").joinpath("audience-names.csv").open(encoding="utf-8") as f:
        return {r["key"]: r["names"] for r in csv.DictReader(f)}


def _audience_sources():
    with Path(__file__).with_name("rows").joinpath("audience-sources.csv").open(encoding="utf-8") as f:
        return {r["source"]: dict(r, entities=[t for t in r["entities"].split("|") if t]) for r in csv.DictReader(f)}


def _source_entities(spec, ctx):
    """The entities one row is gated on: each template's {column} filled from the row (or the reader's bound values). A
    template whose column is empty fails the row closed, unless the template ends in '?' (an optional entity)."""
    out = []
    for t in spec["entities"]:
        optional, t = t.endswith("?"), t.rstrip("?")
        if any(ctx.get(c) in (None, "") for c in _SOURCE_TEMPLATE.findall(t)):
            if optional:
                continue
            return None
        out.append(_SOURCE_TEMPLATE.sub(lambda m: str(ctx[m.group(1)]), t))
    return out


def _gate_listable(conn, spec, row, ctx, audience):
    ents = _source_entities(spec, ctx)
    if ents is None or not all(_listable(conn, e, audience) for e in ents):
        return None
    # C100-07 (Antigravity): a row that isn't approved (a pairing whose rule is pending) passes the pending reading of every
    # entity it names, as a stored row does (_gate_row): export_model's pairings showed a pending rule beside a pending
    # restriction of its field
    if ctx.get("approval") not in (None, "approved") and not all(_pending_row_readable(conn, e, audience) for e in ents):
        return None
    return _gate_refs(conn, ents[0] if ents else None, row, audience, ctx.get("attr"))


def _gate_field(conn, spec, row, ctx, audience):
    """A field listing: the field passes its gate; a column that names other entities (a row in kernel/rows/audience-refs.csv:
    hierarchy_parent, group_of, source_attr, period_anchor) names them through _ref_shown (NB63 rounds 6 and 9, R5-B3,
    R8-B8); and what the row says about the gate or counts is the gate's own reading: the sensitivity _field_sensitivity reads (never the pivot's latest value), the caveats the audience is shown,
    the open holds on the field's own (kind, attribute) the audience may read (NB63 round 5, R4-B5: never another kind's,
    never an undeclared attribute's), and whether a field the audience may list rolls up into it (hierarchy_capable)."""
    if _gate_listable(conn, spec, row, ctx, audience) is None:
        return None
    ent = _source_entities(spec, ctx)[0]
    out = dict(row)
    name = (_ref_parse(ent) or (None, ""))[1]
    if "sensitivity" in out:
        out["sensitivity"] = _field_sensitivity(conn, name)
    if "caveat_count" in out:
        out["caveat_count"] = len(_gated(conn, "sem_context", audience, "SELECT note FROM sem_context WHERE subject = ?"
                                         " AND kind IN ('caveat','breaks')", (ent,)))
    if "hold_count" in out:
        kind, attr = out.get("entity_kind"), out.get("source_attr")
        out["hold_count"] = sum(h["n"] for h in _gated(conn, "hold_counts", audience, known_at="9999-12-31T23:59:59Z", kinds=[kind])
                                if h["attr"] == attr) if kind and attr else 0
    out = _gate_refs(conn, ent, out, audience)   # NB63 rounds 6 and 9: each reference column names only what the audience may list
    if "hierarchy_capable" in out:
        kids = _gated(conn, "current", audience, "SELECT entity, attr, value, approval FROM current WHERE entity GLOB 'field:*' AND attr = ?",
                      (P + "hierarchy_parent",))
        out["hierarchy_capable"] = 1 if out.get("hierarchy_parent") or any(name in _ref_list(r["value"]) for r in kids) else 0
    return out


def _gate_row(conn, spec, row, ctx, audience):
    """One stored row (entity, attr, value): its entity is listable, the row passes _attr_readable with its own value,
    and a row that isn't approved, on a metadata entity, passes the entity's gate read over every value each gate
    attribute ever held, pending ones included (a pending batch naming a stricter gate never shows its payload)."""
    ents = _source_entities(spec, ctx)
    if ents is None or not all(_listable(conn, e, audience) for e in ents):
        return None
    ent, attr = ents[0], ctx.get("attr")
    if not attr or not _attr_readable(conn, ent, attr, audience, known_at=ctx.get("known_at"), value=ctx.get("value")):
        return None
    if ctx.get("approval") != "approved" and not _pending_row_readable(conn, ent, audience):
        return None
    return _gate_refs(conn, ent, row, audience, attr)


def _gate_hold(conn, spec, row, ctx, audience):
    """A count of open holds on (kind, attribute): shown only when the audience may read that attribute on that kind
    (_readable: an attribute no approved field reads is denied, so an undeclared one never shows)."""
    return row if ctx.get("kind") and ctx.get("attr") and _readable(conn, ctx["attr"], ctx["kind"], audience) else None


def _gate_batch(conn, spec, row, ctx, audience):
    """A run's receipt steps name rows of its batch (a refusal quotes the value): a step's free-text detail is shown only
    when every row the batch delivered passes _attr_readable for the audience; otherwise the step stays, its detail
    withheld."""
    if _batch_readable(conn, ctx.get("batch"), audience):
        return row
    return dict(row, detail="(withheld: the batch carries rows not readable by '%s')" % audience) if "detail" in row else None


def _gate_open(conn, spec, row, ctx, audience):
    return row


def _gate_closed(conn, spec, row, ctx, audience):
    """A source with no audience (the kernel's wiki): nothing from it reaches an audience reader."""
    return None


def _gate_whole(conn, spec, row, ctx, audience):
    """A value computed over several stored rows (a proposal's content hash, NB63 round 5): shown only when every row it
    covers passes the row gate (_gate_row, each with its own value and approval), so a pending row the audience can't read
    never changes what it sees; otherwise the value is withheld (None)."""
    rspec = AUDIENCE_SOURCES["current"]
    covered = row.get("_rows") or []
    ok = covered and all(_gate_row(conn, rspec, r, dict(r), audience) is not None for r in covered)
    return {kk: (v if ok or kk == "entity" else None) for kk, v in row.items() if not kk.startswith("_")}


SOURCE_GATES = {"listable": _gate_listable, "field": _gate_field, "row": _gate_row, "hold": _gate_hold, "batch": _gate_batch,
                "open": _gate_open, "closed": _gate_closed, "whole": _gate_whole, "plan": None}
_SOURCE_READERS = {
    "k.why": lambda conn, entity, **kw: [dict(zip(EDGE_COLS, r)) for r in k.why(conn, entity)],
    "_links_as_of": lambda conn, entity, known_at, **kw: [dict(zip(EDGE_COLS, r)) for r in _links_as_of(conn, entity, known_at)],
    "hold_counts": lambda conn, known_at, valid_on=None, kinds=None, **kw: hold_counts(conn, known_at, valid_on, kinds, by_kind=True),
    "k.receipts": lambda conn, run, **kw: [dict(zip(("step", "name", "check", "result", "detail"), r)) for r in k.receipts(conn, run)],
    "k._term": lambda conn, attr, **kw: [dict(k._term(conn, attr) or {}, attr=attr)],
    "field": lambda conn, name, **kw: [f for f in [field(conn, name)] if f],
    "proposal_hash": lambda conn, pid, **kw: [{"entity": pid, "content_hash": proposal_hash(conn, pid),
                                               "_rows": [dict(r, entity=pid) for r in _proposal_rows(conn, pid)]}],
    "k.wiki_pages": lambda conn, **kw: [{"page": n, "text": t} for n, t in k.wiki_pages(conn).items()],
}
AUDIENCE_SOURCES = _audience_sources()
AUDIENCE_NAMES = _audience_names()


def _gated(conn, source, audience, sql=None, args=(), **bind):
    """The one audience reader (NB63 round 4): the rows of `source` that pass the gate its row in
    kernel/rows/audience-sources.csv names, for `audience`. A view or table is read with `sql` (which must read it); a
    helper is called with `bind`; the sample plans of an export are planned at the narrower of their own audience and
    `audience`. `bind` also fills entity templates the rows don't carry (trace binds the entity and attribute)."""
    spec = AUDIENCE_SOURCES[source]
    if spec["gate"] == "plan":
        return [plan(conn, dict(r, audience=min(r.get("audience") or "internal", audience, key=AUDIENCE.get)), record=False)
                for r in bind.get("requests", ())]
    if spec["kind"] == "helper":
        rows = _SOURCE_READERS[source](conn, **bind)
    else:
        if not sql or not re.search(r"\b(?:FROM|JOIN)\s+%s\b" % re.escape(source), sql):
            raise ValueError("_gated(%r) needs SQL that reads %s" % (source, source))
        rows = _rows(conn, sql, args)
    gate = SOURCE_GATES[spec["gate"]]
    out = [x for x in (gate(conn, spec, r, dict(bind, **{c: v for c, v in r.items() if v is not None or c not in bind}), audience)
                       for r in rows) if x is not None]
    if spec["gate"] == "hold":   # counted per (kind, attribute) to gate, and shown per (kind, attribute, code): one kind's
        merged = {}              # holds never read as another's that shares the attribute name (C97R3-04)
        for h in out:
            key = (h["attr"], h.get("kind") or "", h["code"])
            merged[key] = merged.get(key, 0) + h["n"]
        out = [{"attr": a, "kind": kd, "code": c, "n": n} for (a, kd, c), n in sorted(merged.items())]
    return out


def _batch_readable(conn, batch, audience):
    """Every row a batch delivered and every hold the engine wrote for it (NB63 round 5: an engine hold names a row the
    intake never carried) passes the entity and attribute gates for `audience`. C100-04 (Antigravity): every model entity
    with a gate of its own (surfaces too) is checked entity by entity, never deduplicated on (kind, attr): an open
    surface stood in for an unlisted one on the same attribute; and each row passes with its own value, the reading the
    row would give, so a held gate value the audience can't read closes the batch."""
    if not batch:
        return False
    seen = set()
    for ent, attr, val in conn.execute("SELECT DISTINCT entity, attr, value FROM intake WHERE batch_id = ? UNION"
                                       " SELECT DISTINCT entity, attr, value FROM holds WHERE batch_id = ?", (batch, batch)).fetchall():
        kind = _ref_kind(ent)
        # PR136-R3-02 (Antigravity): every model entity is read with its row's value, so a held code on a kind: or a
        # folder: row reaches R2-03's code check
        per_entity = kind in GATE_ATTRS or kind in ("flag", "term", "edge", "surface") or kind in MODEL_ENTITY_KINDS
        key = (ent, attr, val) if per_entity else (kind, attr)
        if key in seen:
            continue
        seen.add(key)
        if not (_listable(conn, ent, audience) and _attr_readable(conn, ent, attr, audience, value=val if per_entity else None)):
            return False
        # PR136-R3-03 (Antigravity): a row the batch left unapproved is read as an unapproved display row is, through the
        # whole history (_pending_row_readable): another pending batch restricting the entity, or a field its chain reads,
        # closed the row itself but not this batch's receipt. PR136-R4-01 / R5-01: which rows count is said positively:
        # the batch's rows on the entity read as approved only when every one landed on an approved store row (its
        # outcome's ref, re-sent unchanged rows included). A hold, a rejected or proposed row, a row re-sent onto an
        # earlier proposed one, or a refused batch's rows that never landed all pass the pending gate
        if kind in MODEL_ENTITY_KINDS and not _batch_rows_approved(conn, batch, ent) and not _pending_row_readable(conn, ent, audience):
            return False
        # PR136-AG-04b (Antigravity): a reference value (audience-refs.csv) the audience would see as a placeholder is a
        # name the receipt would quote: a batch carrying field:paid deprecated_by=secret_field showed it
        if (kind, _attr_name(attr)) in AUDIENCE_REFS and _ref_shown(conn, ent, attr, val, audience) != val:
            return False
    return True


def _batch_rows_approved(conn, batch, entity):
    """Did every row batch delivered on entity land on an approved store row (PR136-R5-01)? A yes or no, no value."""
    if conn.execute("SELECT 1 FROM holds WHERE batch_id = ? AND entity = ? UNION ALL"
                    " SELECT 1 FROM store WHERE admitted_in = ? AND entity = ? AND approval != 'approved' LIMIT 1",
                    (batch, entity, batch, entity)).fetchone():
        return False
    return not conn.execute(
        "SELECT 1 FROM intake i WHERE i.batch_id = ? AND i.entity = ? AND NOT EXISTS (SELECT 1 FROM outcomes o"
        " JOIN store s ON s.stmt_id = o.ref WHERE o.batch_id = i.batch_id AND o.source_row = i.source_row"
        " AND o.entity = i.entity AND o.attr = i.attr"
        " AND s.approval = 'approved') LIMIT 1", (batch, entity)).fetchone()


def _pending_row_readable(conn, entity, audience):
    """The gate an unapproved display row on a metadata entity passes (NB63 round 4, Antigravity P3a/P3c): every value
    each gate attribute ever held, pending included, must pass. Data entities have no entity gate. NB63 round 15,
    Antigravity R14-B4: the gate attributes are the rows of kernel/rows/entity-gate-attrs.csv for the entity's kind (a
    hand list for flags left out flag_keys, so a pending label beside a pending restricted key was shown). NB63 round 16,
    Antigravity R15-B2: each gate reads its attributes together, every value each ever held in every combination, as the
    entity could be after any batch (round 15 read a flag's pending kind beside its approved fields and its pending fields
    beside its approved kind, each open alone, so a batch restricted only together showed its label)."""
    kind = _ref_kind(entity)
    # PR136-AG-03 (Antigravity): every gate the entity's gate reaches reads the whole history too (_widened): a note's
    # subject, a value page's field, a mart's or flag's fields, a proposal's subject, an edge's join key and its term
    # and flag endpoints were read through their approved gates, so a batch restricting a field showed their pending rows
    with _widened():
        if not all(PENDING_READINGS[gate](conn, entity, audience) for gate in dict.fromkeys(g for _a, g in ENTITY_GATES.get(kind, ()))):
            return False
        # C100-07 (Antigravity): a term's and an edge's gates are the gates of the entities they name (the fields reading
        # the term, the edge's endpoints), so a pending row on one passes those entities' pending readings too: a batch
        # restricting field:paid hid the field's own pending rows but showed a pending row on its term and on an edge
        # from it. PR136-AG-03: an endpoint of any kind (a term, a flag), not only a metadata entity
        return all(_listable(conn, e, audience) for e in _named_by_gate(conn, entity))


def _named_by_gate(conn, entity):
    """The entities a term's or an edge's gate reads (_listable): a term's field of that name and every field that ever
    read the attribute; an edge's every endpoint. Nothing for other kinds."""
    ref = _ref(conn, entity)
    if ref is None:
        return set()
    if ref[0] == "term":
        return {e for (e,) in conn.execute("SELECT DISTINCT entity FROM store WHERE (entity = ? AND entity GLOB 'field:*')"
                                           " OR (attr = ? AND value = ? AND entity GLOB 'field:*')",
                                           ("field:" + ref[1], P + "source_attr", ref[1]))}
    if ref[0] == "edge":
        return {v for (v,) in conn.execute("SELECT DISTINCT value FROM store WHERE entity = ? AND attr IN ('from', 'to')",
                                           ("%s:%s" % ref,)) if v}
    return set()


# How each gate of entity-gate-attrs.csv reads an entity's whole history at once (NB63 round 16): the entity gate every
# combination of its attributes' values (_gate_readings, widen="*"), the flag gate every combination of its rows and keys
# (_flag_readable, widen), the edge gate every endpoint and join key it ever held together (_listable), the surface gate
# every kind it ever covered (_listable) and each covers value it holds as its own any-of reading (_covers_open).
# PR136-R2-02a (Antigravity): a field's entity gate reads its parent chain too (_chain_readable), as _entity_readable does:
# a pending batch restricting a parent's group_of field showed the parent's pending label.
PENDING_READINGS = {
    "entity": lambda conn, e, aud: all(_gate_reading(conn, _ref_kind(e), r, aud)
                                       for r in _gate_readings(conn, e, GATE_ATTRS[_ref_kind(e)], widen="*"))
    and (_ref_kind(e) != "field" or _chain_readable(conn, e, aud)),
    "flag": lambda conn, e, aud: _flag_readable(conn, e, aud, widen=True),
    "flag_keys": lambda conn, e, aud: _flag_readable(conn, e, aud, widen=True),
    "edge": lambda conn, e, aud: _listable(conn, e, aud),
    "surface": lambda conn, e, aud: _listable(conn, e, aud) and all(_covers_open(conn, [v], aud) for (v,) in conn.execute(
        "SELECT DISTINCT value FROM store WHERE entity = ? AND attr IN (?, ?)", (e, "covers", P + "covers"))),
}


def _links_as_of(conn, entity, known_at):
    """Links into or out of `entity` as known at `known_at` (same authoritative selection and shape as k.why())."""
    return conn.execute(
        "WITH cur AS ("
        " SELECT * FROM store WHERE entity GLOB 'edge:*' AND learned_at <= :k"
        " AND (superseded_at IS NULL OR superseded_at > :k)"
        "), auth AS ("
        " SELECT * FROM cur c WHERE NOT EXISTS (SELECT 1 FROM cur o WHERE o.entity = c.entity AND o.attr = c.attr"
        "  AND o.stmt_id <> c.stmt_id AND ((o.approval = 'approved') > (c.approval = 'approved')"
        "   OR ((o.approval = 'approved') = (c.approval = 'approved') AND (IFNULL(o.valid_from, '') > IFNULL(c.valid_from, '')"
        "    OR (IFNULL(o.valid_from, '') = IFNULL(c.valid_from, '') AND o.stmt_id > c.stmt_id)))))"
        ")"
        " SELECT edge, from_entity, kind, to_entity, rule, approval, origin FROM ("
        "  SELECT entity AS edge,"
        "   MAX(CASE WHEN attr='from' THEN value END) AS from_entity,"
        "   MAX(CASE WHEN attr='kind' THEN value END) AS kind,"
        "   MAX(CASE WHEN attr='to' THEN value END) AS to_entity,"
        "   MAX(CASE WHEN attr='rule' THEN value END) AS rule,"
        "   CASE WHEN SUM(approval <> 'approved') = 0 THEN 'approved'"
        "        WHEN SUM(approval = 'rejected') > 0 THEN 'rejected' ELSE 'proposed' END AS approval,"
        "   MAX(origin) AS origin"
        "  FROM auth GROUP BY entity"
        " ) WHERE from_entity = :e OR to_entity = :e ORDER BY edge",
        {"k": known_at, "e": entity}).fetchall()


# The attributes an entity-level audience gate reads, per metadata kind (NB63). Every other row on the page is display.
# NB63 round 15: the rows of kernel/rows/entity-gate-attrs.csv whose gate is `entity`.
GATE_ATTRS = {kd: tuple(a for a, g in gates if g == "entity") for kd, gates in ENTITY_GATES.items() if any(g == "entity" for _a, g in gates)}
# Subjects that carry no data value: a note or proposal about one is open (anything else unknown denies).
MODEL_KINDS = ("surface", "term", "kind", "edge", "folder")


def _gate_readings(conn, entity, gate, widen=None, fix=None):
    """Every reading an entity-level gate must pass, failing closed (NB63, round 2). An attribute with an approved row
    reads its approved values only (a pending row never opens or closes it, NB62); one with none reads every value it
    ever held, superseded and pending included: the most restrictive reading, never the latest proposed value alone.
    While the entity has approved rows, the approved reading alone (pending-only attributes missing) must pass too: that
    is the gate of the page itself. `widen` reads one attribute's whole history even beside approved rows; `fix` =
    (attr, value) is one shown row's own reading, the row in place of its attribute's values (the page gate is separate).
    widen="*" reads every attribute's whole history (_pending_row_readable), as does every reading inside _widened()."""
    if _widened_on():
        widen = "*"
    rows = conn.execute("SELECT attr, value, approval, superseded_at FROM store WHERE entity = ? AND attr IN (%s)"
                        % ",".join("?" * len(gate)), (entity, *(P + a for a in gate))).fetchall()
    approved = {a: sorted({v for at, v, ap, sup in rows if at == P + a and ap == "approved" and sup is None}) for a in gate}
    every = {a: sorted({v for at, v, ap, sup in rows if at == P + a}) for a in gate}
    layers = [{a: (approved[a] if approved[a] and a != widen and widen != "*" else every[a]) or [None] for a in gate}]
    if not fix and conn.execute("SELECT 1 FROM current WHERE entity = ? AND approval = 'approved' LIMIT 1", (entity,)).fetchone():
        layers.append({a: approved[a] or [None] for a in gate})
    for layer in layers:
        if fix and fix[0] in gate:
            layer[fix[0]] = [fix[1]]
        for combo in itertools.product(*layer.values()):
            yield dict(zip(gate, combo))


@_gate_cycle
def _entity_readable(conn, entity, audience, attr=None, value=None):
    """Audience gate for metadata entities (field:, note:, dimval:, proposal:, mart:): every reading _gate_readings
    gives must pass _gate_reading. With attr and value, that row's own reading (the row in place of its attribute's
    values); with attr alone, every value the attribute ever held. Other entities have no entity gate: their rows pass
    _attr_readable one by one."""
    kind = _ref_kind(entity)
    gate = GATE_ATTRS.get(kind)
    if gate is None:
        return True
    a = _attr_name(attr)
    readings = _gate_readings(conn, entity, gate, widen=a if value is None else None, fix=(a, value) if value is not None else None)
    if not all(_gate_reading(conn, kind, r, audience) for r in readings):
        return False
    return kind != "field" or _chain_readable(conn, entity, audience)


def _chain_readable(conn, entity, audience):
    """PR136-AG-06 (Antigravity): a parent level (transform=parent) shows its group_of fields' values, so every link of
    its chain (field() walks it, loops cut) passes the field gate's sensitivity reading, as plan's _sens_ok reads it: a
    mart publishing a public parent of a restricted code answered, and export_model listed the parent profile left out.
    A field of another transform shows nothing through group_of (its reference is gated as a reference); a link that
    isn't a field is the planner's broken-chain diagnostic, and shows nothing either.

    PR136-R2-02 (Antigravity): the chain is read from the store, not from field()'s current approved chain. Every
    group_of value a link ever held as approved counts, superseded ones too (b-2c: a parent of a restricted code at t1,
    repointed at a public one at t2, showed its t1 label and answered a mart read at t1); inside _widened() pending
    values count as well (b-2b: a pending switch to a restricted code showed the pending label and a mart's pending
    subject). Walked link by link, loops cut, through every field that ever held transform=parent. The cost is on
    purpose: a parent once grouping a restricted code stays closed below that code's audience after it is repointed."""
    ref = _ref_parse(entity)
    if not ref:
        return True
    appr = "" if _widened_on() else " AND approval = 'approved'"
    seen, todo = {ref[1]}, [ref[1]]
    while todo:
        cur = todo.pop()
        # the field gate runs on every listing: walk a link only where it ever held transform=parent
        if not conn.execute("SELECT 1 FROM store WHERE entity = ? AND attr = ? AND value = 'parent' LIMIT 1",
                            ("field:" + cur, P + "transform")).fetchone():
            continue
        for (x,) in conn.execute("SELECT DISTINCT value FROM store WHERE entity = ? AND attr = ?%s" % appr,
                                 ("field:" + cur, P + "group_of")).fetchall():
            if not x or x in seen:
                continue
            seen.add(x)
            if not conn.execute("SELECT 1 FROM store WHERE entity = ? LIMIT 1", ("field:" + x,)).fetchone():
                continue
            s = _field_sensitivity(conn, x)
            if s is None or AUDIENCE[s] > AUDIENCE[audience]:
                return False
            todo.append(x)
    return True


@_gate_cycle
def _gate_reading(conn, kind, by_attr, audience):
    """One reading of a metadata entity's gate attributes. Fails closed: a missing or unknown target denies."""
    if kind == "field":
        sens = by_attr.get("sensitivity")
        return sens in AUDIENCE and AUDIENCE[sens] <= AUDIENCE[audience]
    if kind in ("note", "proposal"):
        ref = _ref(conn, by_attr.get("subject"))   # NB63 round 12: the subject read as every reader reads it
        if ref is None:
            return False
        skind, subj = ref[0], "%s:%s" % ref
        if skind == "field":
            return _readable_field(conn, ref[1], audience)
        if skind in GATE_ATTRS:
            return _entity_readable(conn, subj, audience)
        if skind == "flag" or skind in MODEL_KINDS:
            return _listable(conn, subj, audience)
        if skind in _kinds_declared(conn):
            prop_attr = by_attr.get("proposed_attr")
            return _attr_readable(conn, subj, prop_attr, audience) if prop_attr else False
        return False
    if kind == "dimval":
        df = by_attr.get("dim_field") or ""
        return bool(df) and _readable_field(conn, df, audience)
    if kind == "mart":
        flds = _ref_list(by_attr.get("mart_fields"))
        if not flds or any(not _readable_field(conn, x, audience) for x in flds):   # NB63 round 6, R5-B4: none (missing): closed
            return False
        scope, skind = by_attr.get("mart_scope"), by_attr.get("mart_scope_kind")
        # NB63 round 17, Antigravity R16-B2: a scope kind passes the kind gate with or without a scope beside it
        if skind and not _kind_gate(conn, skind, audience):
            return False
        if scope:
            if not skind:
                return False
            ks = keyset(conn, scope, skind, audience=audience)
            _drop_keyset(conn, ks)
            return ks.get("status") == "ok"
        return True
    return False


@_audience_output
def trace(conn, entity, attr, known_at=None, audience="internal"):
    """One call that walks a value back to where it came from: every stored version (value, valid span, origin,
    approval, who approved it, when it was learned and superseded), the batch that admitted it, the delivery row it
    arrived on in intake, the admission run's receipt, any open holds, and the links into and out of the entity."""
    known_at = _cutoff(conn, known_at)
    if not _attr_readable(conn, entity, attr, audience, known_at=known_at):
        return {"entity": entity, "attr": attr, "status": "refused: audience", "audience": audience,
                "versions": [], "holds": [], "links": [], "found": False}
    # every row below comes through _gated(), the one audience reader (NB63 round 4): a version, delivery or hold passes
    # its own row gate (an unapproved one on a metadata entity, the gate over every value it ever held), a receipt is shown
    # only when its whole batch is readable, and a link passes the edge gate
    versions = [dict(r) for r in _gated(conn, "store", audience, "SELECT stmt_id, value, valid_from, valid_to, source, origin, approval,"
                                        " approved_by, learned_at, superseded_at, came_from, admitted_in FROM store WHERE entity = ? AND"
                                        " attr = ? AND learned_at <= ? ORDER BY stmt_id", (entity, attr, known_at),
                                        entity=entity, attr=attr, known_at=known_at)]
    for v in versions:
        if v["superseded_at"] and v["superseded_at"] > known_at:
            v["superseded_at"] = None
        v["delivery"] = _gated(conn, "intake", audience, "SELECT batch_id, source_row, source, value FROM intake WHERE batch_id = ? AND"
                               " entity = ? AND attr = ?", (v["admitted_in"], entity, attr), entity=entity, attr=attr,
                               known_at=known_at, approval=v["approval"])
        run = _gated(conn, "admitted_batches", audience, "SELECT run_id FROM admitted_batches WHERE batch_id = ?", (v["admitted_in"],))
        v["run"] = run[0]["run_id"] if run else None
        v["receipt"] = _gated(conn, "k.receipts", audience, run=run[0]["run_id"], batch=v["admitted_in"]) if run else []
    holds = _gated(conn, "sem_holds", audience, "SELECT * FROM sem_holds WHERE entity = ? AND attr = ? AND held_at <= ?", (entity, attr, known_at),
                   known_at=known_at)
    for h in holds:
        if h["closed_at"] and h["closed_at"] > known_at:   # open as of known_at: neither released nor carried yet
            h["released_at"] = h["released_by"] = h["carried_to"] = h["closed_at"] = None
    links = [{"edge": r["edge"], "from": r["from_entity"], "kind": r["kind"], "to": r["to_entity"], "rule": r["rule"],
              "approval": r["approval"], "origin": r["origin"]} for r in _gated(conn, "_links_as_of", audience, entity=entity, known_at=known_at)]
    return {"entity": entity, "attr": attr, "status": "ok", "audience": audience, "versions": versions, "holds": holds, "links": links,
            "found": bool(versions or holds)}


@_audience_output
def object_page(conn, entity, audience="internal"):
    """A generated page for any object that isn't a field (a surface, a mart, a note, a folder): every row it carries
    with its origin and approval, the links into and out of it, and, for a surface, the witness verdict and the marts
    that answer from it. Fields have their richer field_page()."""
    ref = _ref_parse(entity)   # NB63 round 13: the caller's entity read as every gate reads it
    if ref and ref[0] == "field":
        return field_page(conn, ref[1], audience)
    # the gate before the count (NB63 round 5, Antigravity known gap): an entity the audience can't list reads the same
    # whether it is recorded or not. The count is read raw (raw_in) only to say how many rows the page leaves out.
    if not _listable(conn, entity, audience):   # NB63 round 8, R7-B1: titled by the one placeholder, its kind the caller's own
        return "# %s\n\n_not readable by '%s'_\n" % (_placeholder(entity, audience), audience)
    recorded = conn.execute("SELECT COUNT(*) FROM current WHERE entity = ?", (entity,)).fetchone()[0]
    if not recorded:
        return "# %s\n\n_not recorded_\n" % entity
    rows = _gated(conn, "current", audience, "SELECT entity, attr, value, origin, approval, approved_by, learned_at FROM current"
                  " WHERE entity = ? ORDER BY attr", (entity,))
    hidden = range(recorded - len(rows))
    def _fmt_val(r):
        if ref and ref[0] == "flag" and r["attr"] == P + "flag_keys":
            fk = next((x["value"] for x in rows if x["attr"] == P + "flag_kind" and x["approval"] == "approved"), None)
            parsed = _parse_flag_keys(r["value"], fk) if fk else None
            if parsed and len(parsed) > 10:
                return "%d keys (%s, ...)" % (len(parsed), ", ".join(parsed[:10]))
        return r["value"]

    lines = ["# %s" % entity, "", "| Row | Value | Origin | Approval |", "|---|---|---|---|"]
    lines += ["| %s | %s | %s | %s%s |" % (_attr_name(r["attr"]), _fmt_val(r), r["origin"], r["approval"],
                                           " by " + r["approved_by"] if r["approved_by"] else "") for r in rows]
    if hidden:
        lines += ["", "_%d row%s not readable by '%s'_" % (len(hidden), "" if len(hidden) == 1 else "s", audience)]
    links = _gated(conn, "k.why", audience, entity=entity)
    if links:
        lines += ["", "## Links", ""] + ["- %s %s %s (%s, %s)" % (r["from_entity"], r["kind"], r["to_entity"], r["rule"] or "no rule",
                                                                 r["approval"]) for r in links]
    if ref and ref[0] == "surface":
        marts = [m["entity"] for m in _gated(conn, "current", audience, "SELECT entity, attr, value, approval FROM current WHERE attr = ?"
                                             " AND approval = 'approved'", (P + "mart_surfaces",)) if entity in _ref_list(m["value"])]
        lines += ["", "**Marts that answer from it:** " + (", ".join(marts) or "none")]
    if ref and ref[0] == "flag" and rows:
        # NB63 round 11: a scope names the flag when the key-set parser reads it there (_expr_entities), not when a pattern matches
        marts = sorted({m["entity"] for m in _gated(conn, "current", audience, "SELECT entity, attr, value, approval FROM current"
                                                    " WHERE attr = ? AND approval = 'approved'", (P + "mart_scope",))
                        if entity in (_expr_entities(conn, m["value"]) or ())})
        lines += ["", "**Marts scoped by it:** " + (", ".join(marts) or "none")]
    return "\n".join(lines) + "\n"


@_audience_output
def network(conn, expr, kind, link_kind, from_attr, to_attr, label_attr=None, known_at=None, valid_on=None, audience="internal"):
    """Round F: a key set read as a network. Nodes are the keys the expression keeps plus the keys they are linked to
    through `link_kind` rows (from_attr and to_attr each name a `kind` key); edges are those link rows, as of the same
    known_at and valid_on, labelled by label_attr when the audience may read it. A link the audience can't read is
    never drawn (CL-F7), a self-link is reported, never drawn, and the node count of matched keys equals the key set's
    count, so flipping between the network and any other shape keeps the same total (CL-F8)."""
    out = {"status": "ok", "kind": kind, "expr": expr, "nodes": [], "edges": [], "self_links": [], "hidden": 0}
    # Break-it F01 (Antigravity): the link kind is a declared kind named exactly, never a pattern; an undeclared or
    # wildcard kind would skip the field gate below and read every link row
    # C100-08a (Antigravity): a declared kind the audience reads nothing of reads as an undeclared one
    if (not re.fullmatch(r"[a-z_][a-z0-9_]*", link_kind or "") or link_kind not in _kinds_declared(conn)
            or not _kind_readable(conn, link_kind, audience)):
        out["status"] = "link kind is not a declared entity kind"
        return out
    for a in (from_attr, to_attr) + ((label_attr,) if label_attr else ()):
        if not re.fullmatch(r"[a-z_][a-z0-9_]*", a or ""):
            out["status"] = "invalid link attribute"
            return out
    ks = keyset(conn, expr, kind, known_at=known_at, audience=audience, valid_on=valid_on, _use="tall")
    out["status"] = ks["status"]
    if ks["status"] != "ok":
        return out
    out.update(count=ks["count"], of=ks["of"], atoms=ks["atoms"], hop_filters=ks.get("hop_filters", []),
               exploration=ks.get("exploration", False), label=ks.get("label"))   # B5: the answer says what it read
    matched = [r[0] for r in conn.execute("SELECT entity FROM %s ORDER BY entity" % ks["table"])]
    conn.execute("DROP TABLE IF EXISTS %s" % ks["table"])   # F06: the caller gets rows, never a temp table name
    probe = link_kind + ":x"
    if not (_attr_readable(conn, probe, from_attr, audience) and _attr_readable(conn, probe, to_attr, audience)):
        out["hidden"] = None   # the links themselves are not readable: draw the matched keys alone
        out["nodes"] = [{"id": m, "matched": True} for m in matched]
        return out
    show_label = bool(label_attr) and _attr_readable(conn, probe, label_attr, audience)
    k_at = _cutoff(conn, known_at)   # C97R2-04: the one cutoff (NB66)
    asof = "learned_at <= :k AND (superseded_at IS NULL OR superseded_at > :k) AND approval = 'approved'"
    if valid_on:
        asof += " AND " + covers_day("", ":v")
    rows = conn.execute("SELECT entity, attr, value FROM store WHERE %s AND entity GLOB :g AND attr IN (:a, :b, :c)" % asof,
                        {"k": k_at, "v": valid_on, "g": link_kind + ":*", "a": from_attr, "b": to_attr, "c": label_attr or from_attr})
    links = {}
    for ent, attr, value in rows:
        links.setdefault(ent, {})[attr] = value
    mset, reached = set(matched), set()
    # F06: a neighbour is drawn only if the audience can read at least one of its approved rows; otherwise both the
    # node and the edge that would reveal it are counted in "hidden"
    readable = [a for (a,) in conn.execute("SELECT DISTINCT source_attr FROM sem_fields WHERE entity_kind = ?", (kind,))
                if _readable(conn, a, kind, audience)]
    def visible(key):
        if key in mset:
            return True
        if not readable or not key.startswith(kind + ":"):
            return False
        q = ("SELECT 1 FROM store WHERE entity = :e AND attr IN (%s) AND %s LIMIT 1"
             % (",".join(":r%d" % i for i in range(len(readable))), asof))
        prm = {"e": key, "k": k_at, "v": valid_on}
        prm.update({"r%d" % i: r for i, r in enumerate(readable)})
        return conn.execute(q, prm).fetchone() is not None
    for ent, l in sorted(links.items()):
        a, b = l.get(from_attr), l.get(to_attr)
        if not a or not b or not (a in mset or b in mset):
            continue
        if a == b:
            out["self_links"].append(ent)
            continue
        if not (visible(a) and visible(b)):
            out["hidden"] += 1
            continue
        edge = {"id": ent, "source": a, "target": b}
        if show_label and l.get(label_attr):
            edge["label"] = l[label_attr]
        out["edges"].append(edge)
        reached |= {a, b} - mset
    out["nodes"] = [{"id": m, "matched": True} for m in matched] + [{"id": r, "matched": False} for r in sorted(reached)]
    if label_attr and not show_label:   # NB63 round 8, R7-B1: one placeholder, whether the attribute is recorded or not
        out["label_hidden"] = _placeholder("term:" + label_attr, audience)
    return out
