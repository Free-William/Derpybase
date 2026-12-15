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
chains, and a second route is refused; equality filters only; generated tables are rebuilt whole, for one audience;
no small-count suppression; integrity level 'exact' only; SQLite only.
"""
import json
import re

import derpybase_mini as k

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
    "aggregation": ("how a measure aggregates source_attr; ratio stitches two measures on their shared dimensions", "code", "sum|count_distinct|ratio"),
    "ratio_of": ("for a ratio measure: numerator field|denominator field, each answered on its own surface, then stitched", "text", None),
    "series_on": ("on a kind: row, the attribute whose validity span makes an entity count in a calendar month", "name", None),
    "series_window": ("on a kind: row, the calendar window of its time series, YYYY-MM|YYYY-MM", "name", None),
    "additivity": ("how a measure adds up across dimensions", "code", "additive|semi_additive|non_additive"),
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
    "form": ("physical form of a surface", "code", "tall|tall_partitioned|wide_view|materialized|star|snowflake|obt|timeseries|rollup|graph|document|inverted_index|intake"),
    "sql_object": ("SQLite table or view behind a surface", "name", None),
    "covers": ("pipe-separated attributes (or fields, for a rollup) a surface can answer", "text", None),
    "covers_kinds": ("pipe-separated entity kinds a surface holds", "text", None),
    "built_at": ("data revision a surface was built from, or 'live'", "text", None),
    "def_built_at": ("definition revision a surface was built from, or 'live'", "text", None),
    "clocks": ("which clocks a surface can answer", "code", "both|current"),
    "approval_filter": ("which rows a surface holds", "code", "approved|approved_and_proposed|unvalidated"),
    "keeps_holds": ("whether held facts stay visible in a surface", "code", "yes|no"),
    "audience": ("widest audience a surface was built for", "code", "public|internal|restricted"),
    "assumes": ("pipe-separated shape tokens a surface baked in: kind.* (one value per entity and attribute), kind.~spans (shared validity spans), kind.undated (no validity spans)", "text", None),
    "witness": ("last equivalence witness against S0", "code", "proposed|passed|failed"),
    "witness_of": ("the build a witness verdict belongs to: built_at|applicable request count", "text", None),
    "witness_refused": ("count of matching refused requests seen during the last witness run (never counted toward certification)", "integer", None),
    "star_anchor": ("the fact attribute whose date chose each fact row's dimension row when a star or one big table was built", "name", None),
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
        "tall": 9, "intake": 20, "graph": 50, "document": 50, "inverted_index": 50}
AUX_FORMS = ("graph", "document", "inverted_index")   # generated for key sets and drill, never for an aggregate
DEFINITION_BAKED_FORMS = ("rollup", "timeseries", "star", "obt", "snowflake", "graph", "document")
NON_DATA = ("surface:", "note:", "folder:", "dimval:", "proposal:")
_seq = {"n": 0}


def _next(prefix):
    _seq["n"] += 1
    return "%s-%04d" % (prefix, _seq["n"])


# ---------------------------------------------------------------- writing rows through the gate

def admit_rows(conn, batch, rows, learned_at, origin="supplied", source="semantic-model", policy=None):
    """Stage and admit (entity, attr, value[, valid_from, valid_to]) tuples as one admission unit. local.sem.* keys
    may be given without the prefix."""
    staged = []
    for i, r in enumerate(rows):
        ent, attr, value = r[0], r[1], r[2]
        if attr in SEM_TERMS:
            attr = P + attr
        staged.append({"source_row": "%s-%d" % (batch, i), "entity": ent, "attr": attr, "value": value,
                       "source": source, "origin": origin, "valid_from": r[3] if len(r) > 3 else None,
                       "valid_to": r[4] if len(r) > 4 else None})
    k.stage(conn, batch, staged)
    return k.admit(conn, batch, learned_at, policy=policy)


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


def _pivot(prefix, attrs, extra=""):
    cols = ",\n    ".join("MAX(CASE WHEN attr='%s%s' THEN value END) AS %s" % (P, a, a) for a in attrs)
    return ("SELECT entity,\n    %s,\n    CASE WHEN SUM(approval <> 'approved') = 0 THEN 'approved' ELSE 'proposed' END AS approval%s\n"
            "  FROM current WHERE entity GLOB '%s*' GROUP BY entity" % (cols, extra, prefix))


VIEWS = """
CREATE VIEW sem_field_rows AS %s;
CREATE VIEW sem_notes AS %s;
CREATE VIEW sem_dimvals AS %s;
CREATE VIEW sem_surfaces AS %s;
CREATE VIEW sem_proposals AS %s;
CREATE VIEW sem_edges AS
  SELECT r.edge, r.from_entity, r.kind, r.to_entity, r.rule, r.approval,
    MAX(CASE WHEN c.attr='%sjoin_from' THEN c.value END) AS join_from,
    MAX(CASE WHEN c.attr='%scardinality' THEN c.value END) AS cardinality
  FROM relationships r LEFT JOIN current c ON c.entity = r.edge GROUP BY r.edge;
CREATE VIEW sem_fields AS
  SELECT substr(f.entity, 7) AS field, f.entity AS field_entity, f.label, f.role, f.entity_kind, f.source_attr, f.transform, f.aggregation,
    f.additivity, f.role_play, f.sensitivity, f.source_family, f.hierarchy_parent,
    f.group_of,
    CASE WHEN f.hierarchy_parent IS NOT NULL OR EXISTS (SELECT 1 FROM current c WHERE c.entity GLOB 'field:*'
      AND c.attr = '%shierarchy_parent' AND instr('|' || c.value || '|', '|' || substr(f.entity, 7) || '|') > 0)
      THEN 1 ELSE 0 END AS hierarchy_capable,
    d.meaning, d.type AS datatype, d.unit, d.grain, d.period_anchor, d.owner,
    (SELECT origin FROM current WHERE entity = 'term:' || substr(f.entity, 7) AND attr = 'meaning') AS origin,
    CASE WHEN f.approval = 'approved' AND d.approval = 'approved' THEN 'approved' ELSE 'proposed' END AS approval,
    (SELECT COUNT(*) FROM sem_usage u WHERE u.field = substr(f.entity, 7)) AS usage_count,
    (SELECT COUNT(*) FROM sem_notes n WHERE n.subject = f.entity AND n.note_kind IN ('caveat','breaks')) AS caveat_count,
    (SELECT COUNT(*) FROM holds h WHERE h.attr = f.source_attr AND h.released_at IS NULL) AS hold_count
  FROM sem_field_rows f LEFT JOIN dictionary d ON d.attr = substr(f.entity, 7);
CREATE VIEW sem_display_paths AS
  SELECT substr(from_entity, 7) AS field, substr(to_entity, 8) AS path, approval FROM relationships
  WHERE kind = '%sin_folder';
CREATE VIEW sem_context AS
  SELECT entity AS note, subject, note_kind AS kind, note_text AS text, note_link AS link,
    (SELECT valid_from FROM current c WHERE c.entity = n.entity AND c.attr = '%snote_text') AS valid_from,
    (SELECT valid_to FROM current c WHERE c.entity = n.entity AND c.attr = '%snote_text') AS valid_to, approval
  FROM sem_notes n;
CREATE VIEW sem_pairings AS
  SELECT substr(from_entity, 7) AS from_field, substr(kind, %d) AS kind, substr(to_entity, 7) AS to_field,
    rule AS reason, approval FROM relationships WHERE kind IN ('%suse_with','%sneeds','%savoid_with');
CREATE VIEW sem_relationships AS
  SELECT edge, substr(from_entity, 6) AS from_kind, substr(to_entity, 6) AS to_kind, join_from, 'entity' AS join_to,
    cardinality, NULL AS role, NULL AS lives_in, rule, approval FROM sem_edges WHERE kind = '%sjoins'
  UNION ALL
  SELECT 'roleplay:' || field, entity_kind, 'calendar.' || role_play, source_attr, transform, 'many_to_one',
    field, entity_kind, 'role-playing dimension: ' || field || ' plays ' || role_play, approval
  FROM sem_fields WHERE role_play IS NOT NULL;
""" % (_pivot("field:", ("label", "role", "entity_kind", "source_attr", "transform", "aggregation", "additivity",
                         "role_play", "sensitivity", "source_family", "hierarchy_parent", "group_of")),
       _pivot("note:", ("subject", "note_kind", "note_text", "note_link")),
       _pivot("dimval:", ("dim_field", "dim_value", "label", "value_meaning", "parent_value")),
       _pivot("surface:", ("tier", "form", "sql_object", "covers", "covers_kinds", "built_at", "def_built_at", "clocks",
                           "approval_filter", "keeps_holds", "audience", "assumes", "witness", "star_anchor", "witness_of",
                           "witness_refused")),
       _pivot("proposal:", ("subject", "proposed_attr", "proposed_value", "proposed_by")),
       P, P, P, P, P, P, len(P) + 1, P, P, P, P)


# ---------------------------------------------------------------- reading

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


def covers_month(alias, month_start):
    """SQL: the span on `alias` covers at least one day of the calendar month starting on `month_start` (a month
    dimension row): it starts on or before the month's last day and ends on or after its first day."""
    return ("(%svalid_from IS NULL OR %svalid_from <= date(%s, '+1 month', '-1 day')) AND (%svalid_to IS NULL OR"
            " %svalid_to >= %s)" % (alias, alias, month_start, alias, alias, month_start))


def _normalize_cutoff(conn, known_at):
    """Validate and normalize a knowledge cutoff through the kernel's calendar check (_read_time).
    None means 'now' (unbounded); any supplied value must be a real UTC timestamp normalized to the store's precision.
    Returns (sql_cutoff, receipt_label)."""
    if known_at is None:
        return k._read_time(conn, "9999-12-31T23:59:59Z"), "now"
    norm = k._read_time(conn, known_at)
    return norm, norm


def data_revision(conn, known_at=None):
    """The store revision that answers can depend on: the newest data or definition row learned by known_at, plus the
    number of holds opened and released by then (a held-only batch writes no store row, yet changes how an answer is
    labelled). Monotone in known_at, and it moves on every event. Bookkeeping entities (surfaces, notes, folders, value
    pages, proposals) don't count."""
    k_, _ = _normalize_cutoff(conn, known_at)
    q = "SELECT IFNULL(MAX(stmt_id), 0) FROM store WHERE learned_at <= ? AND " + " AND ".join("entity NOT LIKE '%s%%'" % p for p in NON_DATA)
    rows = conn.execute(q, (k_,)).fetchone()[0]
    held = conn.execute("SELECT (SELECT COUNT(*) FROM holds WHERE held_at <= ?) + (SELECT COUNT(*) FROM holds WHERE released_at <= ?)",
                        (k_, k_)).fetchone()[0]
    return rows + held


def hold_counts(conn, known_at, valid_on=None, kinds=None):
    """Open holds per attribute as known at `known_at` (and, if given, for facts valid on `valid_on`), limited to the
    entity kinds a question reads when `kinds` is given."""
    k_, _ = _normalize_cutoff(conn, known_at)
    q = ("SELECT attr, code, COUNT(*) AS n FROM holds WHERE held_at <= ? AND (released_at IS NULL OR released_at > ?)")
    args = [k_, k_]
    if kinds:
        q += " AND (" + " OR ".join("entity LIKE ?" for _ in kinds) + ")"
        args += [kk + ":%" for kk in sorted(kinds)]
    if valid_on:
        q += " AND " + covers_day("", "?", "?")
        args += [valid_on, valid_on]
    return _rows(conn, q + " GROUP BY attr, code ORDER BY attr, code", args)


_FIELD_ATTRS = ("label", "role", "entity_kind", "source_attr", "transform", "aggregation", "additivity",
                "role_play", "sensitivity", "source_family", "hierarchy_parent", "group_of")


def _auth_rows_at(conn, prefix, def_at, entity=None):
    """Authoritative rows as of def_at, using the same tie-break as derpybase_mini.authoritative:
    approved before proposed/rejected, then newest valid_from, then highest stmt_id."""
    if entity is not None:
        raw = conn.execute(
            "SELECT stmt_id, entity, attr, value, origin, approval, valid_from, valid_to FROM store"
            " WHERE entity = ? AND learned_at <= ? AND (superseded_at IS NULL OR superseded_at > ?)",
            (entity, def_at, def_at)).fetchall()
    else:
        raw = conn.execute(
            "SELECT stmt_id, entity, attr, value, origin, approval, valid_from, valid_to FROM store"
            " WHERE entity LIKE ? AND learned_at <= ? AND (superseded_at IS NULL OR superseded_at > ?)",
            (prefix + "%", def_at, def_at)).fetchall()
    best = {}
    for row in raw:
        key = (row[1], row[2])
        rank = (1 if row[5] == "approved" else 0, row[6] or "", row[0])
        if key not in best or rank > best[key][0]:
            best[key] = (rank, row)
    by_ent = {}
    for (ent, attr), (_, row) in best.items():
        by_ent.setdefault(ent, {})[attr] = {
            "stmt_id": row[0], "value": row[3], "origin": row[4], "approval": row[5],
            "valid_from": row[6], "valid_to": row[7],
        }
    return by_ent


def _field_row_at(conn, name, def_at):
    frows = _auth_rows_at(conn, "field:", def_at, entity="field:" + name).get("field:" + name)
    if not frows:
        return None
    trows = _auth_rows_at(conn, "term:", def_at, entity="term:" + name).get("term:" + name) or {}
    f = {"field": name}
    for a in _FIELD_ATTRS:
        r = frows.get(P + a)
        f[a] = r["value"] if r else None
    f_app = "approved" if all(r["approval"] == "approved" for r in frows.values()) else "proposed"
    t_app = ("approved" if trows and all(r["approval"] == "approved" for r in trows.values())
             else ("rejected" if any(r["approval"] == "rejected" for r in trows.values()) else "proposed"))
    f["meaning"] = (trows.get("meaning") or {}).get("value")
    f["datatype"] = (trows.get("type") or {}).get("value")
    f["unit"] = (trows.get("unit") or {}).get("value")
    f["grain"] = (trows.get("grain") or {}).get("value")
    f["period_anchor"] = (trows.get("period_anchor") or {}).get("value")
    f["owner"] = (trows.get("owner") or {}).get("value")
    f["origin"] = (trows.get("meaning") or {}).get("origin")
    f["approval"] = "approved" if f_app == "approved" and t_app == "approved" else "proposed"
    return f


def _all_fields_at(conn, def_at):
    all_f = _auth_rows_at(conn, "field:", def_at)
    out = []
    for ent, frows in sorted(all_f.items()):
        name = ent[len("field:"):]
        out.append({"field": name,
                    "label": (frows.get(P + "label") or {}).get("value"),
                    "role_play": (frows.get(P + "role_play") or {}).get("value")})
    return out


def field(conn, name, def_at=None):
    if def_at is not None:
        f = _field_row_at(conn, name, def_at)
        if not f:
            return None
    else:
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
                if def_at is not None:
                    cur = _field_row_at(conn, nxt, def_at)
                else:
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


def transform_sql(f, raw, def_at=None):
    """SQL for a dimension's value from its raw column: the calendar or code level, or, for a parent level, the chain of
    dimval: lookups (code -> subgroup -> group). A code with no parent row shows as '(ungrouped)', never as missing."""
    t = f.get("transform") or "none"
    if t != "parent":
        return TRANSFORMS[t].replace("%s", raw)
    e = TRANSFORMS.get(f.get("_leaf_transform") or "none").replace("%s", raw)
    if def_at is not None:
        asof = "learned_at <= :d AND (superseded_at IS NULL OR superseded_at > :d) AND approval = 'approved'"
        for link in reversed(f.get("_chain") or []):
            e = ("(CASE WHEN %s IS NULL THEN NULL ELSE COALESCE((SELECT p.value FROM store p"
                 " WHERE p.entity GLOB 'dimval:*' AND p.attr = '%sparent_value' AND %s"
                 " AND EXISTS (SELECT 1 FROM store df WHERE df.entity = p.entity AND df.attr = '%sdim_field' AND df.value = '%s' AND %s)"
                 " AND EXISTS (SELECT 1 FROM store dv WHERE dv.entity = p.entity AND dv.attr = '%sdim_value' AND dv.value = %s AND %s)"
                 " ORDER BY p.stmt_id DESC LIMIT 1), '(ungrouped)') END)"
                 % (e, P, asof, P, link, asof, P, e, asof))
        return e
    for link in reversed(f.get("_chain") or []):
        e = ("(CASE WHEN %s IS NULL THEN NULL ELSE COALESCE((SELECT dv.parent_value FROM sem_dimvals dv WHERE dv.dim_field = '%s'"
             " AND dv.dim_value = %s AND dv.approval = 'approved'), '(ungrouped)') END)" % (e, link, e))
    return e


# ---------------------------------------------------------------- surfaces

def _kind_attrs(conn, kind):
    return [r[0] for r in conn.execute("SELECT DISTINCT attr FROM current WHERE entity LIKE ? ORDER BY attr", (kind + ":%",))]


def build_surfaces(conn, fact_kind, dim_kind, rollup, learned_at, audience="internal"):
    """Generate the physical surfaces and register their coverage contracts (as proposed: a witness must pass first).
    rollup: (name, measure_field, [dimension fields]). dim_kind may be a list: every kind gets its own tall partition,
    and the first is the one the wide surfaces pivot beside the fact."""
    rev = data_revision(conn)
    def_rev = definition_revision(conn)
    all_dims = [dim_kind] if isinstance(dim_kind, str) else list(dim_kind)
    dim_kind = all_dims[0]
    fa, da = _kind_attrs(conn, fact_kind), _kind_attrs(conn, dim_kind)
    other = [a for kk in all_dims[1:] for a in _kind_attrs(conn, kk)]
    for kind in [fact_kind] + all_dims:
        t = "sx_tall_" + kind
        conn.execute("DROP TABLE IF EXISTS " + t)
        conn.execute("CREATE TABLE %s AS SELECT * FROM store WHERE entity LIKE '%s:%%'" % (t, kind))
        conn.execute("CREATE INDEX %s_ae ON %s (attr, entity)" % (t, t))
        conn.execute("CREATE INDEX %s_ea ON %s (entity, attr)" % (t, t))
    for kind, attrs, dated in ((fact_kind, fa, False), (dim_kind, da, True)):
        # The fact kind pivots to one row per entity; the dimension kind to one row per entity and validity span
        # (a dated, "type 2" shape), which is only right while every attribute of an entity shares its spans.
        cols = ", ".join("MAX(CASE WHEN attr='%s' THEN value END) AS \"%s\"" % (a, a) for a in attrs)
        span = ", valid_from, valid_to" if dated else ""
        conn.execute("DROP VIEW IF EXISTS sv_wide_" + kind)
        conn.execute("CREATE VIEW sv_wide_%s AS SELECT entity%s, %s FROM current WHERE entity LIKE '%s:%%' AND approval='approved'"
                     " GROUP BY entity%s" % (kind, span, cols, kind, span))
    conn.execute("DROP TABLE IF EXISTS sm_wide_" + fact_kind)
    conn.execute("CREATE TABLE sm_wide_%s AS SELECT * FROM sv_wide_%s" % (fact_kind, fact_kind))
    conn.execute("DROP TABLE IF EXISTS sm_wide_" + dim_kind)
    conn.execute("CREATE TABLE sm_wide_%s AS SELECT * FROM sv_wide_%s" % (dim_kind, dim_kind))
    conn.execute("CREATE INDEX sm_wide_%s_e ON sm_wide_%s (entity)" % (dim_kind, dim_kind))
    single = "%s.*|%s.~spans" % (fact_kind, dim_kind)
    both = "%s|%s" % (fact_kind, dim_kind)
    surf = [
        ("surface:tall", "S0", "tall", "store", "*", "*", "live", "live", "both", "approved", "yes", "restricted", "", "passed"),
        ("surface:tall_by_kind", "S1", "tall_partitioned", "|".join("sx_tall_" + kk for kk in [fact_kind] + all_dims),
         "|".join(fa + da + other), "|".join([fact_kind] + all_dims), str(rev), str(def_rev), "both", "approved", "yes", audience, "", "proposed"),
        ("surface:wide_view", "S2", "wide_view", "sv_wide_%s|sv_wide_%s" % (fact_kind, dim_kind), "|".join(fa + da), both,
         "live", "live", "current", "approved", "yes", audience, single, "proposed"),
        ("surface:wide_table", "S3", "materialized", "sm_wide_%s|sm_wide_%s" % (fact_kind, dim_kind), "|".join(fa + da), both,
         str(rev), str(def_rev), "current", "approved", "yes", audience, single, "proposed"),
        ("surface:intake", "X", "intake", "intake", "*", "*", "live", "live", "current", "unvalidated", "no", "restricted", "", "passed"),
    ]
    name, measure, dims = rollup
    surf.append(("surface:" + name, "S4", "rollup", "sr_" + name, "|".join([measure] + dims), fact_kind, str(rev), str(def_rev), "current",
                 "approved", "yes", audience, "%s.*" % fact_kind, "proposed"))
    rows = []
    keys = ("tier", "form", "sql_object", "covers", "covers_kinds", "built_at", "def_built_at", "clocks", "approval_filter", "keeps_holds",
            "audience", "assumes", "witness")
    for s in surf:
        rows += [(s[0], kk, v) for kk, v in zip(keys, s[1:])]
    admit_rows(conn, _next("surfaces"), rows, learned_at, origin="observed", source="surface-generator")
    # The rollup is built through the planner on S0, so it inherits the same meaning, holds and labels.
    res = plan(conn, {"measures": [measure], "dimensions": dims, "known_at": learned_at, "audience": "restricted",
                      "force_surface": "surface:tall"}, record=False)
    if res["status"] != "answered":
        raise k.Refusal(["rollup %s could not be built: %s" % (name, res["status"])])
    conn.execute("DROP TABLE IF EXISTS sr_" + name)
    conn.execute("CREATE TABLE sr_%s (%s, m_cents INTEGER)" % (name, ", ".join('"%s"' % d for d in dims)))
    conn.executemany("INSERT INTO sr_%s VALUES (%s)" % (name, ",".join("?" * (len(dims) + 1))),
                     [tuple(r[d] for d in dims) + (int(round(r[measure] * 100)),) for r in res["rows"]])
    return rev


MIN_WITNESS = 2   # a surface-wide verdict needs at least this many applicable requests


def set_witness(conn, surface, result, learned_at, built_at=None, applicable=0, refused=0):
    """Record a verdict bound to the build it checked (Codex 928): a rebuilt surface's old verdict no longer counts.
    Matching refusals are tracked separately in witness_refused and never count toward certification."""
    rows = [(surface, "witness", result), (surface, "witness_refused", str(refused))]
    if built_at is not None:
        rows.append((surface, "witness_of", "%s|%d" % (built_at, applicable)))
    admit_rows(conn, _next("witness"), rows, learned_at, origin="observed", source="witness")


def witness(conn, surface, requests, learned_at):
    """Equivalence witness: each distinct valid request answered on S0 and forced onto `surface` for the same build
    must match on rows and holds. Matching refusals are tracked separately and never count toward certification.
    Records passed, failed or proposed on the surface's contract, and returns the mismatches."""
    s_row = _rows(conn, "SELECT built_at, def_built_at FROM sem_surfaces WHERE entity = ?", (surface,))[0]
    built, def_built = s_row["built_at"], s_row.get("def_built_at")
    bad, answered_keys, matching_refusals = [], set(), 0
    for req in requests:
        canon = []
        a = plan(conn, dict(req, force_surface="surface:tall"), record=False, _canon_out=canon)
        b = plan(conn, dict(req, force_surface=surface), record=False, _witness=True)
        if b["status"] == "refused: stitched ratios are answered live only":
            continue   # stitched ratios are never single-surface witness cases
        if a["status"] == "answered" and b["status"] == "refused: no eligible surface":
            continue   # outside this surface's coverage contract: not evidence either way
        if a["status"] != "answered" and b["status"] != "answered":
            if a["status"] == b["status"]:
                matching_refusals += 1   # tracked separately; never counts toward certification
            else:
                bad.append({"request": req, "s0": a["status"], "surface": b["status"]})
            continue
        if a["status"] != "answered" or b["status"] != "answered":
            bad.append({"request": req, "s0": a.get("rows") if a["status"] == "answered" else a["status"],
                        "surface": b.get("rows") if b["status"] == "answered" else b["status"]})
            continue
        a_sb, b_sb = a.get("served_by") or {}, b.get("served_by") or {}
        a_ok = a_sb.get("surface") == "surface:tall"
        b_ok = (b_sb.get("surface") == surface and b_sb.get("built_at") == built
                and b_sb.get("def_built_at") == def_built)
        if not (a_ok and b_ok) or (a.get("rows"), a.get("holds")) != (b.get("rows"), b.get("holds")):
            bad.append({"request": req, "s0": a.get("rows") if a_ok else a_sb,
                        "surface": b.get("rows") if b_ok else b_sb})
        else:
            answered_keys.add(canon[0] if canon else json.dumps(req, sort_keys=True))
    applicable = len(answered_keys)
    verdict = "failed" if bad else ("passed" if applicable >= MIN_WITNESS else "proposed")
    set_witness(conn, surface, verdict, learned_at, built_at=built, applicable=applicable, refused=matching_refusals)
    return bad


# ---------------------------------------------------------------- the output gate

def _assumption_broken(conn, assumes):
    """Check the shape a surface baked in against the store now. 'kind.*': one value per entity and attribute.
    'kind.~spans': every attribute of an entity shares the same validity spans, so a dated wide row is exact."""
    for pair in [p for p in (assumes or "").split("|") if p]:
        kind, what = pair.split(".", 1)
        if what == "*":
            r = conn.execute("SELECT entity, attr, COUNT(*) FROM current WHERE entity LIKE ? AND approval='approved'"
                             " GROUP BY entity, attr HAVING COUNT(*) > 1 LIMIT 1", (kind + ":%",)).fetchone()
            if r:
                return "assumes one %s per %s, but %s has %d" % (r[1], kind, r[0], r[2])
        elif what == "undated":
            r = conn.execute("SELECT entity, attr FROM current WHERE entity LIKE ? AND approval='approved'"
                             " AND (valid_from IS NOT NULL OR valid_to IS NOT NULL) LIMIT 1", (kind + ":%",)).fetchone()
            if r:
                return "assumes %s rows carry no validity spans, but %s's %s now has one" % (kind, r[0], r[1])
        elif what == "~spans":
            spans = {}
            for ent, attr, vf, vt in conn.execute("SELECT entity, attr, valid_from, valid_to FROM current WHERE entity LIKE ?"
                                                  " AND approval='approved'", (kind + ":%",)):
                spans.setdefault(ent, {}).setdefault(attr, set()).add((vf, vt))
            for ent, by_attr in sorted(spans.items()):
                sets = {frozenset(v) for v in by_attr.values()}
                if len(sets) > 1:
                    odd = sorted(a for a, v in by_attr.items() if len(v) != min(len(x) for x in by_attr.values()))
                    return "assumes each %s's attributes share validity spans, but %s's %s changed on its own date" % (
                        kind, ent, ", ".join(odd) or "attributes")
    return None


def _eligible(conn, s, req, fields, rev_k, rev_now, need_attrs, def_rev):
    """Why a surface can or can't answer this request, from its coverage contract alone (computed, never declared)."""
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
        if s["clocks"] == "current" and rev_k != built:
            return "built at revision %d; the request needs revision %d (stale for this cutoff)" % (built, rev_k)
    if s["form"] in DEFINITION_BAKED_FORMS and s.get("def_built_at") != str(def_rev):
        return "built at definition revision %s; this request uses definition revision %d" % (s.get("def_built_at") or "none", def_rev)
    snapshot_of_cutoff = s["built_at"] != "live" and rev_k == int(s["built_at"])
    broken = None if snapshot_of_cutoff else _assumption_broken(conn, s["assumes"])
    if broken:
        return "shape changed: " + broken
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
            return "%s picked each dimension row on %s; this measure is dated by %s" % (s["form"], s.get("star_anchor"), anchor)
    if s["form"] == "rollup":
        m = fields[req["measures"][0]] if len(req["measures"]) == 1 else None
        need = set(req["measures"]) | set(req.get("dimensions", [])) | set(req.get("filters", {}))
        if m is None or m["additivity"] != "additive":
            return "a rollup can only re-aggregate one additive measure"
        if not need <= covers:
            return "doesn't cover %s" % ", ".join(sorted(need - covers))
        return None
    if s["covers"] != "*":
        need = set(need_attrs)
        if not need <= covers:
            return "doesn't cover %s" % ", ".join(sorted(need - covers))
    return None


def _series(conn, kind, def_at=None):
    """A kind's time-series declaration on its kind: row: which attribute makes an entity count in a month, and the
    calendar window. Read by every surface, so the tall table and a generated series agree on what a month is."""
    if def_at is not None:
        krows = _auth_rows_at(conn, "kind:", def_at, entity="kind:" + kind).get("kind:" + kind) or {}
        r = {a[len(P):]: x["value"] for a, x in krows.items() if a.startswith(P) and x["approval"] == "approved"}
    else:
        r = {x["attr"][len(P):]: x["value"] for x in _rows(conn, "SELECT attr, value FROM current WHERE entity = ? AND approval = 'approved'",
                                                            ("kind:" + kind,))}
    if "series_on" not in r:
        return None
    first, last = r["series_window"].split("|")
    if not (re.fullmatch(r"\d{4}-\d{2}", first, re.ASCII) and re.fullmatch(r"\d{4}-\d{2}", last, re.ASCII)
            and k.NAME_RE.fullmatch(r["series_on"])):   # spliced into SQL text by _compile (run 2, finding 12)
        raise k.Refusal(["kind:%s has a series window or attribute that isn't YYYY-MM|YYYY-MM and a plain name" % kind])
    return {"on": r["series_on"], "first": first, "last": last}


def _edges_at(conn, def_at):
    out = []
    for ent, erows in sorted(_auth_rows_at(conn, "edge:", def_at).items()):
        core = [erows[a] for a in ("from", "kind", "to", "rule") if a in erows]
        if not core or not all(x["approval"] == "approved" for x in core):
            continue
        out.append({
            "edge": ent,
            "from_entity": (erows.get("from") or {}).get("value"),
            "kind": (erows.get("kind") or {}).get("value"),
            "to_entity": (erows.get("to") or {}).get("value"),
            "rule": (erows.get("rule") or {}).get("value"),
            "join_from": (erows.get(P + "join_from") or {}).get("value"),
            "cardinality": (erows.get(P + "cardinality") or {}).get("value"),
            "approval": "approved",
        })
    return out


def join_paths(conn, start, goal, max_hops=4, def_at=None):
    """Every chain of approved join edges from one entity kind to another that visits no kind twice (a star is one
    hop, a snowflake several). All of them, not only the shortest: a second route of any length is an ambiguity the
    planner must refuse, never a tie it breaks by length. Each hop: from, to, join_from (the attribute on `from` that
    names the `to` entity) and cardinality."""
    if def_at is not None:
        edges = [e for e in _edges_at(conn, def_at) if e["kind"] == P + "joins"]
    else:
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


def _pairings(conn, def_at=None):
    if def_at is None:
        return _rows(conn, "SELECT * FROM sem_pairings WHERE approval = 'approved'")
    kinds = {P + "use_with", P + "needs", P + "avoid_with"}
    return [{"from_field": e["from_entity"][6:], "kind": e["kind"][len(P):], "to_field": e["to_entity"][6:],
             "reason": e["rule"], "approval": "approved"}
            for e in _edges_at(conn, def_at) if e["kind"] in kinds]


def _caveats(conn, field_names, def_at=None):
    if not field_names:
        return []
    subjects = {"field:" + n for n in field_names}
    if def_at is None:
        return _rows(conn, "SELECT subject, kind, text FROM sem_context WHERE approval='approved' AND kind IN ('caveat','breaks')"
                           " AND subject IN (%s)" % ",".join("?" * len(field_names)), sorted(subjects))
    out = []
    for _, nrows in sorted(_auth_rows_at(conn, "note:", def_at).items()):
        if not all(x["approval"] == "approved" for x in nrows.values()):
            continue
        subj = (nrows.get(P + "subject") or {}).get("value")
        kind = (nrows.get(P + "note_kind") or {}).get("value")
        text = (nrows.get(P + "note_text") or {}).get("value")
        if subj in subjects and kind in ("caveat", "breaks"):
            out.append({"subject": subj, "kind": kind, "text": text})
    return out


def _resolve(conn, name, def_at=None):
    """Q1: a name, label or role-playing group to one field; several matches are held, never guessed."""
    if field(conn, name, def_at=def_at):
        return [name]
    if def_at is not None:
        low = name.lower()
        return [r["field"] for r in _all_fields_at(conn, def_at)
                if (r["label"] or "").lower() == low or (r["role_play"] or "").lower() == low]
    hits = [r["field"] for r in _rows(conn, "SELECT field FROM sem_fields WHERE lower(label) = lower(?) OR lower(role_play) = lower(?)",
                                      (name, name))]
    return hits


def _collapse_filters(raw_filters, mapping):
    """Collect conditions by canonical resolved field before collapsing. Identical conditions coalesce;
    contradictory equalities return deterministic conflict records regardless of input key order."""
    by_field = {}
    items = raw_filters.items() if isinstance(raw_filters, dict) else list(raw_filters)
    for raw_name, val in items:
        by_field.setdefault(mapping[raw_name], []).append((raw_name, val))
    collapsed, conflicts = {}, []
    for canon in sorted(by_field):
        entries = by_field[canon]
        distinct = sorted({v for _, v in entries}, key=lambda x: (x is None, str(x)))
        if len(distinct) > 1:
            ordered = sorted(entries, key=lambda kv: (kv[1] is None, str(kv[1]), kv[0]))
            conflicts.append({"field": canon, "conditions": [{"as": k2, "value": v2} for k2, v2 in ordered]})
        else:
            collapsed[canon] = entries[0][1]
    return collapsed, conflicts


def _format_filter_conflicts(conflicts):
    return "; ".join(
        "%s has conflicting filters (%s)" % (c["field"], " vs ".join("%s=%r" % (x["as"], x["value"]) for x in c["conditions"]))
        for c in conflicts)


def plan(conn, req, record=True, _witness=False, _gate_only=False, _allow_proposed=False, _canon_out=None):
    """The output gate. req: measures, dimensions, filters {field: value}, known_at, audience, definitions
    ('current' restated default, or 'as_of' historical at known_at), and optionally preview, explore, force_surface.
    Returns a JSON-ready dict with steps, served_by, alternatives, rows, holds and receipt."""
    req = dict(req)
    req.setdefault("dimensions", [])
    req.setdefault("filters", {})
    req.setdefault("audience", "internal")
    raw_known_at = req.get("known_at")
    has_known_at = "known_at" in req and raw_known_at is not None
    raw_defs = req.get("definitions")
    definitions_mode = "current" if raw_defs is None else raw_defs
    steps = []
    req.pop("witnessing", None)
    for k2 in [k2 for k2 in req if k2.startswith("_")]:
        req.pop(k2)   # internal keys are set by the planner, never read from a caller
    if req.pop("preview", None):   # Codex 928: a preview is never an answer; it has its own entry point
        out = {"request": dict(req), "steps": [{"joint": "Q2 admit", "result": "refused", "read": "", "check": "preview is not an answer",
                                                "detail": "use synthetic_preview() for proposed definitions"}]}
        out["status"] = "refused: previews use synthetic_preview()"
        return _finish(conn, out, record)
    if _witness:
        req["_witness"] = True   # internal only: set by the witness runner, never read from a caller's request
    out = {"request": {k2: v for k2, v in req.items() if not k2.startswith("_")}, "steps": steps}
    if _witness:
        out["witness_run"] = True

    def step(joint, result, detail, read="", check=""):
        steps.append({"joint": joint, "result": result, "detail": detail, "read": read, "check": check})

    def stop(status, cutoff_for_receipt=None, def_at_for_receipt=None, def_mode_for_receipt=None, valid_cutoff=True):
        out["status"] = status
        return _finish(conn, out, record, cutoff=cutoff_for_receipt, def_at=def_at_for_receipt,
                       definitions_mode=def_mode_for_receipt or (definitions_mode if definitions_mode in ("current", "as_of") else "current"),
                       valid_cutoff=valid_cutoff)

    if definitions_mode not in ("current", "as_of"):
        step("Q3 bind time", "refused", "unsupported definitions mode %r; use 'current' (restated) or 'as_of' (historical)" % (definitions_mode,),
             "store", "definition revision")
        return stop("refused: unsupported definitions mode", cutoff_for_receipt=raw_known_at, valid_cutoff=not has_known_at)
    if definitions_mode == "as_of" and req.get("explore"):
        step("Q3 bind time", "refused", "exploration on intake does not support historical definitions ('as_of')",
             "store", "definition revision")
        return stop("refused: unsupported definitions mode", cutoff_for_receipt=raw_known_at, valid_cutoff=not has_known_at)

    known_at = cutoff_label = None
    def_at = None
    if has_known_at:
        try:
            known_at, cutoff_label = _normalize_cutoff(conn, raw_known_at)
        except k.Refusal as e:
            if definitions_mode == "as_of":
                step("Q3 bind time", "refused", e.reasons[0], "store", "real UTC time")
                return stop("refused: invalid cutoff", cutoff_for_receipt=raw_known_at, valid_cutoff=False)
            known_at = None
    else:
        known_at, cutoff_label = _normalize_cutoff(conn, None)
    if definitions_mode == "as_of" and has_known_at:
        def_at = known_at

    hits = _resolve(conn, req["measures"][0], def_at=def_at) if req.get("measures") else []
    if len(hits) == 1 and (field(conn, hits[0], def_at=def_at) or {}).get("aggregation") == "ratio":   # a ratio across kinds: stitch its parts
        if _gate_only or _allow_proposed or _witness:
            step("Q2 admit", "refused", "a stitched ratio is answered live only, never previewed or witnessed", "", "stitched ratios")
            return stop("refused: stitched ratios are answered live only",
                        cutoff_for_receipt=None if cutoff_label == "now" else known_at,
                        def_at_for_receipt=def_at, valid_cutoff=known_at is not None)
        return stitch(conn, dict(req, measures=[hits[0]] + req["measures"][1:]), record)

    # Q1 resolve
    if not req.get("measures"):
        step("Q1 resolve", "refused", "at least one measure is required", "sem_fields", "measure required")
        return stop("refused: no measure", cutoff_for_receipt=None if cutoff_label == "now" else known_at,
                    def_at_for_receipt=def_at, valid_cutoff=known_at is not None)
    resolved = {}

    def readable(n):
        sens = (field(conn, n, def_at=def_at) or {}).get("sensitivity")
        return sens is None or AUDIENCE[sens] <= AUDIENCE[req["audience"]]   # None is refused at Q1b, by name

    filter_keys = list(req["filters"].keys()) if isinstance(req["filters"], dict) else [x[0] for x in req["filters"]]
    for name in req["measures"] + req["dimensions"] + filter_keys:
        if name in resolved:
            continue
        allh = _resolve(conn, name, def_at=def_at)
        hits = [h for h in allh if readable(h)]   # Codex 928: never describe a field the audience can't read
        if allh and not hits:
            step("Q1 resolve", "refused", "'%s' is not readable by '%s'" % (name, req["audience"]), "sem_fields", "audience before diagnostics")
            return stop("refused: audience", cutoff_for_receipt=None if cutoff_label == "now" else known_at,
                        def_at_for_receipt=def_at, valid_cutoff=known_at is not None)
        if len(hits) != 1:
            step("Q1 resolve", "held" if hits else "refused",
                 "'%s' matches %s" % (name, " and ".join(hits) if hits else "no field"), "sem_fields", "one name, one field (C8)")
            out["choices"] = hits
            return stop("held: ambiguous name" if hits else "refused: unknown name",
                        cutoff_for_receipt=None if cutoff_label == "now" else known_at,
                        def_at_for_receipt=def_at, valid_cutoff=known_at is not None)
        resolved[name] = hits[0]
    req["measures"] = list(dict.fromkeys(resolved[m] for m in req["measures"]))
    req["dimensions"] = list(dict.fromkeys(resolved[d] for d in req["dimensions"]))
    raw_filters = req["filters"]
    all_field_names = list(dict.fromkeys(req["measures"] + req["dimensions"] + [resolved[f] for f in filter_keys]))
    fields = {n: field(conn, n, def_at=def_at) for n in all_field_names}
    out["fields"] = sorted(fields)
    step("Q1 resolve", "pass", ", ".join(sorted(fields)), "sem_fields", "one name, one field (C8)")
    # Q1b audience: before Q2 to Q5 say anything about definitions, paths, filters or pairings (Codex 928)
    for n, f in fields.items():
        if f["sensitivity"] is None:
            step("Q1b audience", "refused", "%s has no sensitivity: deny by default" % n, "sem_fields", "spec 4.3")
            return stop("refused: unresolved sensitivity", cutoff_for_receipt=None if cutoff_label == "now" else known_at,
                        def_at_for_receipt=def_at, valid_cutoff=known_at is not None)
    step("Q1b audience", "pass", "every field readable by '%s'" % req["audience"], "sem_fields", "audience before diagnostics")
    collapsed_filters, filter_conflicts = _collapse_filters(raw_filters, resolved)
    if filter_conflicts:
        out["filter_conflicts"] = filter_conflicts
        step("Q2 admit", "refused", _format_filter_conflicts(filter_conflicts), "sem_fields", "consistent filters")
        return stop("refused: conflicting filters", cutoff_for_receipt=None if cutoff_label == "now" else known_at,
                    def_at_for_receipt=def_at, valid_cutoff=known_at is not None)
    req["filters"] = collapsed_filters
    # Q2 admit
    for n, f in fields.items():
        if f["approval"] != "approved" and not _allow_proposed:
            step("Q2 admit", "refused", "%s is %s; only a labelled synthetic preview may use it" % (n, f["approval"]), "sem_fields", "approved meaning")
            return stop("refused: unapproved definition", cutoff_for_receipt=None if cutoff_label == "now" else known_at,
                        def_at_for_receipt=def_at, valid_cutoff=known_at is not None)
        if not f["meaning"]:
            step("Q2 admit", "refused", "%s has no meaning" % n, "dictionary", "approved meaning")
            return stop("refused: no meaning", cutoff_for_receipt=None if cutoff_label == "now" else known_at,
                        def_at_for_receipt=def_at, valid_cutoff=known_at is not None)
        if f["role"] == "measure" and not (f["grain"] and f["period_anchor"] and f["additivity"]):
            step("Q2 admit", "refused", "measure %s needs grain, period anchor and additivity" % n, "dictionary", "spec 5")
            return stop("refused: incomplete measure", cutoff_for_receipt=None if cutoff_label == "now" else known_at,
                        def_at_for_receipt=def_at, valid_cutoff=known_at is not None)
        if f.get("_chain_problem"):
            step("Q2 admit", "refused", f["_chain_problem"], "sem_fields", "group_of chain")
            return stop("refused: broken group_of chain", cutoff_for_receipt=None if cutoff_label == "now" else known_at,
                        def_at_for_receipt=def_at, valid_cutoff=known_at is not None)
        if f["role"] != "measure" and n in req["measures"]:
            step("Q2 admit", "refused", "%s is a %s, not a measure" % (n, f["role"]), "sem_fields", "role")
            return stop("refused: not a measure", cutoff_for_receipt=None if cutoff_label == "now" else known_at,
                        def_at_for_receipt=def_at, valid_cutoff=known_at is not None)
    m0 = fields[req["measures"][0]]
    for n, f in fields.items():
        if (f["source_attr"] or "").startswith("@") and not ((m0["source_attr"] or "").startswith("@") and f["entity_kind"] == m0["entity_kind"]):
            step("Q2 admit", "refused", "%s is a calendar key of the %s time series; %s isn't a time-series measure of that kind"
                 % (n, f["entity_kind"], m0["field"]), "sem_fields", "series keys need a series measure")
            return stop("refused: series key without a series measure", cutoff_for_receipt=None if cutoff_label == "now" else known_at,
                        def_at_for_receipt=def_at, valid_cutoff=known_at is not None)
    shape = req.get("shape", "table")
    if shape in ("tree", "flow"):
        m = fields[req["measures"][0]]
        if len(req["measures"]) != 1 or m["additivity"] != "additive":
            step("Q2 admit", "refused", "a %s needs one additive measure, because its widths must add up; %s is %s"
                 % (shape, m["field"], m["additivity"]), "sem_fields", "additivity")
            return stop("refused: %s needs an additive measure" % shape, cutoff_for_receipt=None if cutoff_label == "now" else known_at,
                        def_at_for_receipt=def_at, valid_cutoff=known_at is not None)
        if len(req["dimensions"]) < 2:
            step("Q2 admit", "refused", "a %s needs at least two dimensions" % shape, "", "shape")
            return stop("refused: too few dimensions for %s" % shape, cutoff_for_receipt=None if cutoff_label == "now" else known_at,
                        def_at_for_receipt=def_at, valid_cutoff=known_at is not None)
        if shape == "tree":
            for parent, child in zip(req["dimensions"], req["dimensions"][1:]):
                if parent not in (fields[child]["hierarchy_parent"] or "").split("|"):
                    step("Q2 admit", "refused", "%s doesn't roll up to %s (no hierarchy_parent row)" % (child, parent), "sem_fields", "hierarchy")
                    return stop("refused: not a hierarchy", cutoff_for_receipt=None if cutoff_label == "now" else known_at,
                                def_at_for_receipt=def_at, valid_cutoff=known_at is not None)
                problem = nest_problem(fields[child], fields[parent])
                if problem:
                    step("Q2 admit", "refused", problem, "sem_fields", "hierarchy")
                    return stop("refused: levels don't nest", cutoff_for_receipt=None if cutoff_label == "now" else known_at,
                                def_at_for_receipt=def_at, valid_cutoff=known_at is not None)
    step("Q2 admit", "pass" if not _allow_proposed else "preview", "definitions complete and %s" %
         ("approved" if not _allow_proposed else "possibly proposed (synthetic preview only)"), "sem_fields, dictionary", "C3, spec 4.3")
    # Q3 bind time: validate and normalize supplied cutoff before binding data and definition revisions
    if has_known_at and known_at is None:
        try:
            known_at, cutoff_label = _normalize_cutoff(conn, raw_known_at)
        except k.Refusal as e:
            step("Q3 bind time", "refused", e.reasons[0], "store", "real UTC time")
            return stop("refused: invalid cutoff", cutoff_for_receipt=raw_known_at, valid_cutoff=False)
    cutoff_receipt = None if cutoff_label == "now" else known_at
    rev_k, rev_now = data_revision(conn, known_at), data_revision(conn)
    def_rev = definition_revision(conn, def_at)
    step("Q3 bind time", "pass", "known at %s = data revision %d (now %d); definitions %s = revision %d" % (
        known_at, rev_k, rev_now, definitions_mode, def_rev), "store", "two clocks")
    if _canon_out is not None:
        ks_req = req.get("keyset")
        ks_key = (ks_req["kind"], ks_req["expr"], ks_req.get("valid_on")) if ks_req else None
        _canon_out.append((tuple(req["measures"]), tuple(req["dimensions"]), tuple(sorted(req["filters"].items())),
                           known_at, definitions_mode, req["audience"], shape, bool(req.get("explore")), ks_key))
    # Q4 path
    kinds = {f["entity_kind"] for f in fields.values()}
    fact = fields[req["measures"][0]]["entity_kind"]
    if req.get("keyset"):
        kinds.add(req["keyset"]["kind"])   # a key set on another kind needs the same single, non-fanning path
    joins, paths = {}, {}
    for kind in sorted(kinds - {fact}):
        found = join_paths(conn, fact, kind, def_at=def_at)
        if len(found) != 1:
            step("Q4 path", "refused", "%d approved paths from %s to %s%s" % (len(found), fact, kind, ": " + "; ".join(
                " -> ".join("%s on %s" % (h["to"], h["join_from"]) for h in pth) for pth in found) if found else ""), "sem_edges",
                 "exactly one path")
            return stop("refused: no single join path", cutoff_for_receipt=cutoff_receipt, def_at_for_receipt=def_at)
        if any(h["cardinality"] not in ("many_to_one", "one_to_one") for h in found[0]):
            bad = [h for h in found[0] if h["cardinality"] not in ("many_to_one", "one_to_one")][0]
            step("Q4 path", "refused", "%s to %s is %s: it would fan out the measure" % (bad["from"], bad["to"], bad["cardinality"]),
                 "sem_edges", "fan and chasm traps")
            return stop("refused: fan-out", cutoff_for_receipt=cutoff_receipt, def_at_for_receipt=def_at)
        paths[kind] = found[0]
        joins[kind] = found[0][0]["join_from"]   # the fact's own attribute that starts the path
    req["_paths"] = paths
    req["_kinds"] = kinds | {h["to"] for pth in paths.values() for h in pth}   # every kind a path passes through is read
    step("Q4 path", "pass", "; ".join("%s -> %s" % (fact, " -> ".join("%s on %s" % (h["to"], h["join_from"]) for h in pth))
                                      for pth in paths.values()) or "one entity kind", "sem_edges", "fan and chasm traps")
    # Q5 pairings
    names = set(fields)
    for p in _pairings(conn, def_at=def_at):
        if p["kind"] == "avoid_with" and p["from_field"] in names and p["to_field"] in names:
            step("Q5 pairings", "refused", "%s avoid_with %s: %s" % (p["from_field"], p["to_field"], p["reason"]),
                 "sem_pairings", "the field page's rule")
            out["refusal_reason"] = p["reason"]
            return stop("refused: pairing", cutoff_for_receipt=cutoff_receipt, def_at_for_receipt=def_at)
        if p["kind"] == "needs" and p["from_field"] in names and p["to_field"] not in names:
            step("Q5 pairings", "refused", "%s needs %s: %s" % (p["from_field"], p["to_field"], p["reason"]), "sem_pairings",
                 "the field page's rule")
            return stop("refused: pairing", cutoff_for_receipt=cutoff_receipt, def_at_for_receipt=def_at)
    step("Q5 pairings", "pass", "no avoid_with or unmet needs", "sem_pairings", "the field page's rule")
    # Q5b key set: a Boolean filter evaluated on the tall side, carried into whichever surface answers
    if req.get("keyset"):
        ks = keyset(conn, req["keyset"]["expr"], req["keyset"]["kind"], known_at=known_at, audience=req["audience"],
                    valid_on=req["keyset"].get("valid_on"),
                    _use="tall" if req.get("force_surface") == "surface:tall" else None)   # S0 is the reference all the way down
        if ks["status"] != "ok":
            step("Q5b key set", "refused", ks["status"], "store", "Boolean key filter")
            return stop("refused: key set (%s)" % ks["status"], cutoff_for_receipt=cutoff_receipt, def_at_for_receipt=def_at)
        kind = req["keyset"]["kind"]
        if ks.get("exploration") and not req.get("explore"):
            step("Q5b key set", "refused", "the key set reads proposed provenance: exploration only", "store", "governed universe")
            return stop("refused: key set is exploration only", cutoff_for_receipt=cutoff_receipt, def_at_for_receipt=def_at)
        req["_keyset"] = {"kind": kind, "table": ks["table"], "via": None if kind == fact else joins[kind]}
        out["keyset"] = {k2: ks[k2] for k2 in ("kind", "expr", "count", "of", "atoms", "attrs")}
        out["keyset"]["applied_as"] = "keyset semi-join on %s" % ("the fact key" if kind == fact else joins[kind])
        step("Q5b key set", "pass", "%d %s keys match %s" % (ks["count"], kind, ks["expr"]), "store (tall)", "Boolean key filter")
    # Q6 filter: settled at Q1b, before any field was described, path drawn or key counted
    step("Q6 filter", "pass", "every field readable by '%s' (checked at Q1b)" % req["audience"], "sem_fields", "audience before surface")
    if _gate_only:
        return stop("gate passed (no surface chosen, nothing read)", cutoff_for_receipt=cutoff_receipt, def_at_for_receipt=def_at)
    # Q7 choose surface
    need_attrs = ({f["source_attr"] for f in fields.values()} | {h["join_from"] for pth in paths.values() for h in pth}
                  | {fields[req["measures"][0]]["period_anchor"]})
    need_attrs = {a for a in need_attrs if a and not a.startswith("@")}   # '@' sources are calendar keys, not attributes
    alts = []
    for s in _rows(conn, "SELECT * FROM sem_surfaces"):
        why = _eligible(conn, s, req, fields, rev_k, rev_now, need_attrs, def_rev)
        alts.append({"surface": s["entity"], "tier": s["tier"], "form": s["form"], "eligible": why is None,
                     "reason": why or "eligible", "cost": COST[s["form"]]})
    forced = req.get("force_surface")
    pool = [a for a in alts if a["eligible"] and (not forced or a["surface"] == forced)]
    if not pool:
        step("Q7 choose surface", "refused", "no eligible surface" + (" (forced %s)" % forced if forced else ""), "sem_surfaces", "coverage")
        out["alternatives"] = alts
        return stop("refused: no eligible surface", cutoff_for_receipt=cutoff_receipt, def_at_for_receipt=def_at)
    best = min(pool, key=lambda a: a["cost"])
    s = _rows(conn, "SELECT * FROM sem_surfaces WHERE entity = ?", (best["surface"],))[0]
    out["served_by"] = {"surface": s["entity"], "tier": s["tier"], "form": s["form"], "built_at": s["built_at"],
                        "def_built_at": s.get("def_built_at"),
                        "keyset": out["keyset"]["applied_as"] if req.get("_keyset") else None,
                        "why": "cheapest eligible surface" + (" (forced)" if forced else ""),
                        "label": "exploration (unvalidated)" if s["form"] == "intake" else "governed"}
    out["alternatives"] = [a for a in alts if a["surface"] != s["entity"]]
    step("Q7 choose surface", "pass", "%s (%s)" % (s["entity"], s["form"]), "sem_surfaces", "coverage contract, computed")
    # Q8 compile and run
    unsafe = _unsafe_names(s, req, fields, joins)
    if unsafe:   # every stored name spliced into SQL must be a plain identifier (blind review run 2, finding 12)
        step("Q8 compile and run", "refused", "not a plain identifier, so it can't be spliced into SQL: %s" % ", ".join(
            repr(x) for x in unsafe[:3]), "sem_fields, sem_surfaces", "names are identifiers, never code")
        return stop("refused: unsafe name in the semantic rows", cutoff_for_receipt=cutoff_receipt, def_at_for_receipt=def_at)
    sql, args = _compile(conn, s, req, fields, joins, known_at, def_at=def_at)
    cur = conn.execute(sql, args)
    names_out = [d[0] for d in cur.description]
    rows = []
    for r in cur.fetchall():
        d = dict(zip(names_out, r))
        for m in dict.fromkeys(req["measures"]):
            if fields[m]["aggregation"] == "sum" and d[m] is not None:
                d[m] = round(d[m] / 100.0, 2)
        rows.append(d)
    out["rows"], out["sql"] = rows, sql
    if shape in ("tree", "flow"):
        out["graph"] = _graph(rows, req["dimensions"], req["measures"][0], shape)
        if out["graph"].get("conflicts"):
            step("Q8 compile and run", "held", "tree conflicts: %s" % out["graph"]["conflicts"][:3], "", "each child has one parent")
            return stop("held: hierarchy conflict", cutoff_for_receipt=cutoff_receipt, def_at_for_receipt=def_at)
    step("Q8 compile and run", "pass", "%d rows from %s" % (len(rows), s["sql_object"]), s["sql_object"], "typed operators only")
    hc = [h for h in hold_counts(conn, known_at, kinds=kinds) if h["attr"] in {f["source_attr"] for f in fields.values()}]
    out["holds"] = hc
    out["holds_scope"] = ("open holds on %s for the fields asked, as known at the cutoff; not yet narrowed to filters, key sets "
                          "or validity windows, so treat the held slice as possibly wider than this question" % ", ".join(sorted(kinds)))
    out["caveats"] = _caveats(conn, sorted(fields), def_at=def_at)
    return stop("answered", cutoff_for_receipt=cutoff_receipt, def_at_for_receipt=def_at)


def _graph(rows, dims, measure, shape):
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
            n["weight"] = round(n["weight"] + w, 2)
            if i:
                pid = "%s=%s" % (dims[i - 1], r[dims[i - 1]])
                e = edges.setdefault((pid, nid), {"source": pid, "target": nid, "weight": 0})
                e["weight"] = round(e["weight"] + w, 2)
    out = {"shape": shape, "nodes": list(nodes.values()), "edges": list(edges.values()), "no_eligible_result": no_result}
    if shape == "tree":
        out["conflicts"] = sorted("%s has parents %s" % (n, sorted(p)) for n, p in parents.items() if len(p) > 1)
    return out


def model_graph(conn):
    """The semantic model itself as a graph for the interface: fields, folders and entity kinds as nodes; folder
    membership, joins, pairings, hierarchies and role-play as edges. Built from relationship rows, never by hand."""
    nodes, edges = {}, []
    for f in _rows(conn, "SELECT field, label, role, entity_kind, approval FROM sem_fields"):
        nodes["field:" + f["field"]] = {"id": "field:" + f["field"], "type": "field", "label": f["label"], "role": f["role"],
                                        "group": f["entity_kind"], "approval": f["approval"]}
        nodes.setdefault("kind:" + f["entity_kind"], {"id": "kind:" + f["entity_kind"], "type": "entity_kind", "label": f["entity_kind"]})
        edges.append({"source": "kind:" + f["entity_kind"], "target": "field:" + f["field"], "kind": "has_field"})
    for p in _rows(conn, "SELECT field, path FROM sem_display_paths"):
        parts = p["path"].split("/")
        for i in range(len(parts)):
            fid = "folder:" + "/".join(parts[:i + 1])
            nodes.setdefault(fid, {"id": fid, "type": "folder", "label": parts[i]})
            if i:
                e = {"source": "folder:" + "/".join(parts[:i]), "target": fid, "kind": "contains"}
                if e not in edges:
                    edges.append(e)
        edges.append({"source": "folder:" + p["path"], "target": "field:" + p["field"], "kind": "contains"})
    for e in _rows(conn, "SELECT from_entity, kind, to_entity, rule, approval FROM sem_edges WHERE kind <> ?", (P + "in_folder",)):
        edges.append({"source": e["from_entity"], "target": e["to_entity"], "kind": e["kind"].replace(P, ""), "rule": e["rule"],
                      "approval": e["approval"]})
    for f in _rows(conn, "SELECT field, hierarchy_parent, role_play FROM sem_fields"):
        if f["hierarchy_parent"]:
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
        run_id = _next(self.prefix)
        out.update(status=status, receipt=run_id, versions=versions, steps=self.steps)
        if self.record:
            k._receipts(self.conn, run_id, [(st["joint"], st["read"], "", st["check"], st["result"], st["detail"]) for st in self.steps] +
                        [(self.final, "", "receipts", "never skipped", "pass", "%s; %s" % (status, json.dumps(versions, sort_keys=True)))])
        self.steps.append({"joint": self.final, "result": "pass" if self.record else "not recorded (internal)",
                           "detail": status, "read": "", "check": "never skipped"})
        return out


def _versions(conn, known_at, audience, definitions_mode="current", def_at=None, valid_cutoff=True):
    if not valid_cutoff:
        return {"data_cutoff": known_at, "data_revision": None,
                "definitions_mode": definitions_mode,
                "definitions_cutoff": "now" if definitions_mode == "current" else known_at,
                "definition_revision": definition_revision(conn) if definitions_mode == "current" else None,
                "definitions_read": "current (restated)" if definitions_mode == "current" else "as_of (invalid cutoff)",
                "holds_as_of": None, "audience": audience}
    kat, label = _normalize_cutoff(conn, known_at)
    def_cutoff = "now" if definitions_mode == "current" else label
    def_rev = definition_revision(conn, def_at if definitions_mode == "as_of" else None)
    return {"data_cutoff": label, "data_revision": data_revision(conn, kat),
            "definitions_mode": definitions_mode, "definitions_cutoff": def_cutoff,
            "definition_revision": def_rev,
            "definitions_read": "current (restated)" if definitions_mode == "current" else "as_of %s (historical)" % label,
            "holds_as_of": label, "audience": audience}


def definition_revision(conn, known_at=None):
    """The newest dictionary or semantic-model row learned by known_at (terms, fields, edges, dimension values, kinds).
    Surface contracts, witness verdicts, notes and proposals are excluded so surface operations never shift definitions."""
    k_, _ = _normalize_cutoff(conn, known_at)
    return conn.execute("SELECT IFNULL(MAX(stmt_id), 0) FROM store WHERE learned_at <= ?"
                        " AND (entity LIKE 'term:%' OR entity LIKE 'field:%' OR entity LIKE 'edge:%'"
                        " OR entity LIKE 'dimval:%' OR entity LIKE 'kind:%')", (k_,)).fetchone()[0]


def _finish(conn, out, record, cutoff=None, def_at=None, definitions_mode="current", valid_cutoff=True):
    j = Joints(conn, "query", record)
    j.steps = out["steps"]
    use_cutoff = cutoff if (cutoff is not None or not valid_cutoff) else out["request"].get("known_at")
    if valid_cutoff and use_cutoff is not None:
        try:
            use_cutoff, _ = _normalize_cutoff(conn, use_cutoff)
        except k.Refusal:
            valid_cutoff = False
    j.finish(out, out["status"], _versions(conn, use_cutoff, out["request"].get("audience", "internal"),
                                           definitions_mode=definitions_mode, def_at=def_at, valid_cutoff=valid_cutoff))
    if record:
        conn.executemany("INSERT INTO sem_usage VALUES (?,?)", [(out["receipt"], f) for f in out.get("fields", [])])
    return out


def _unsafe_names(s, req, fields, joins):
    """Every stored or requested name that _compile splices into SQL text, which fails the kernel's 'name' type.
    The 'name' type already gates these rows at admission; this is the same check at the point of use, for stores
    admitted before the type existed (defence in depth: the store's dictionary is data, and data can be old)."""
    names = [s.get("sql_object")] + list(req["dimensions"]) + list(req["measures"]) + list(req.get("filters") or {})
    for f in fields.values():
        names += [f.get("entity_kind"), f.get("source_attr"), f.get("period_anchor")] + list(f.get("_chain") or [])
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


def _dim_expr(f, raw, entity_expr, elsewhere=None, def_at=None):
    """A dimension's value with the same labels on every surface: '(conflict)' when two values are valid on the anchor
    date, '(held)' when the value is held, '(none on anchor date)' when the entity has the attribute only at other
    times, and '(not recorded)' otherwise. Nothing is guessed."""
    t = f["transform"] or "none"
    e = transform_sql(f, raw, def_at=def_at)
    if raw.startswith("(CASE WHEN"):
        e = raw if t == "none" else e
    other = " WHEN EXISTS (%s) THEN '(none on anchor date)'" % elsewhere if elsewhere else ""
    return ("COALESCE(%s, CASE WHEN EXISTS (SELECT 1 FROM holds h WHERE h.entity = %s AND h.attr = '%s' AND h.held_at <= :k"
            " AND (h.released_at IS NULL OR h.released_at > :k)) THEN '(held)'%s ELSE '(not recorded)' END)" % (e, entity_expr, f["source_attr"], other))


def _compile(conn, s, req, fields, joins, known_at, def_at=None):
    """Q8: SQL for one surface. Every form produces the same columns and the same labels for held and missing values."""
    args = {"k": known_at}
    if def_at is not None:
        args["d"] = def_at
    dims, meas = req["dimensions"], req["measures"]
    if s["form"] == "rollup":
        sel = ['"%s" AS "%s"' % (d, d) for d in dims] + ['SUM(m_cents) AS "%s"' % meas[0]]
        where = ['"%s" = :f%d' % (f, i) for i, f in enumerate(req["filters"])]
        args.update({"f%d" % i: v for i, v in enumerate(req["filters"].values())})
        sql = "SELECT %s FROM %s%s%s ORDER BY %s" % (", ".join(sel), s["sql_object"], " WHERE " + " AND ".join(where) if where else "",
                                                    " GROUP BY " + ", ".join('"%s"' % d for d in dims) if dims else "",
                                                    ", ".join('"%s"' % d for d in dims) or "1")
        return sql, args
    fact = fields[meas[0]]["entity_kind"]
    anchor_attr = fields[meas[0]]["period_anchor"]
    paths = req.get("_paths") or {kk: [{"from": fact, "to": kk, "join_from": v, "cardinality": "many_to_one"}] for kk, v in joins.items()}
    series = _series(conn, fact, def_at=def_at) if any((fields[m]["source_attr"] or "").startswith("@") for m in meas) else None
    special = {}   # '@' sources: the calendar month and the entity-month key of a time-series fact
    if s["form"] in ("tall", "tall_partitioned", "intake"):
        if s["form"] == "intake":
            base = "(SELECT entity, attr, value, valid_from, valid_to FROM intake)"
            fbase = mbase = base
        else:
            asof = "learned_at <= :k AND (superseded_at IS NULL OR superseded_at > :k) AND approval = 'approved'"
            if s["form"] == "tall":
                fsrc = msrc = "store"
            else:   # one table per kind, named sx_tall_<kind>: the fact's own, and the rest unioned for hops
                by_kind = {t[len("sx_tall_"):]: t for t in s["sql_object"].split("|")}
                fsrc = by_kind[fact]
                msrc = "(%s)" % " UNION ALL ".join("SELECT * FROM %s" % t for kk, t in sorted(by_kind.items()) if kk != fact)
            fbase = "(SELECT * FROM %s WHERE %s)" % (fsrc, asof)
            mbase = "(SELECT * FROM %s WHERE %s)" % (msrc, asof)
        if series:
            # A time-series fact: one row per entity and calendar month in which it holds the series attribute.
            cal = ("(WITH RECURSIVE cal(m) AS (SELECT '%s-01' UNION ALL SELECT date(m, '+1 month') FROM cal WHERE m < '%s-01')"
                   " SELECT m FROM cal)" % (series["first"], series["last"]))
            over = covers_month("x.", "c.m")
            frm = ("(SELECT DISTINCT entity FROM %s WHERE entity LIKE '%s:%%') f JOIN %s c ON EXISTS (SELECT 1 FROM %s x WHERE"
                   " x.entity = f.entity AND x.attr = '%s' AND %s)" % (fbase, fact, cal, fbase, series["on"], over))

            def fcol(a):
                cond = "FROM %s x WHERE x.entity = f.entity AND x.attr = '%s' AND %s" % (fbase, a, over)
                return "(CASE WHEN (SELECT COUNT(*) %s) > 1 THEN '(conflict)' ELSE (SELECT value %s) END)" % (cond, cond)
            special = {"@month": "substr(c.m, 1, 7)", "@entity_month": "f.entity || '|' || substr(c.m, 1, 7)"}
        else:
            frm = "(SELECT DISTINCT entity FROM %s WHERE entity LIKE '%s:%%') f" % (fbase, fact)

            def fcol(a):
                return "(SELECT value FROM %s x WHERE x.entity = f.entity AND x.attr = '%s')" % (fbase, a)

        def hop(key, a):   # one step along a relationship, valid on the measure's anchor date; two answers are a conflict
            at = fcol(anchor_attr) if anchor_attr and not series else None
            when = (" AND " + covers_day("y.", at)) if at else ""
            cond = "FROM %s y WHERE y.entity = %s AND y.attr = '%s'%s" % (mbase, key, a, when)
            return "(SELECT value %s)" % cond, "(SELECT COUNT(*) %s) > 1" % cond

        def key_expr(kind):
            pth = paths[kind]
            key, conflicts = fcol(pth[0]["join_from"]), []
            for h in pth[1:]:
                key, c = hop(key, h["join_from"])
                conflicts.append(c)
            return key, conflicts

        def kcol(kind, a):
            key, conflicts = key_expr(kind)
            val, c = hop(key, a)
            return ("(CASE WHEN %s THEN '(conflict)' ELSE %s END)" % (" OR ".join(conflicts + [c]), val),
                    "SELECT 1 FROM %s z WHERE z.entity = %s AND z.attr = '%s'" % (mbase, key, a))
        ent_f = "f.entity"
    elif s["form"] == "timeseries":
        frm = "%s f" % s["sql_object"]

        def fcol(a):
            return 'f."%s"' % a
        special = {"@month": "f.month", "@entity_month": "f.entity || '|' || f.month"}

        def key_expr(kind):
            return fcol(paths[kind][0]["join_from"]), []

        def kcol(kind, a):
            raise ValueError("a time-series surface carries no joins")
        ent_f = "f.entity"
    elif s["form"] == "snowflake":
        tables = dict(t.split("=") for t in s["sql_object"].split("|"))   # kind=table, the fact first
        frm = "%s f" % tables[fact]

        def fcol(a):
            return 'f."%s"' % a

        def key_expr(kind):
            pth = paths[kind]
            key = fcol(pth[0]["join_from"])
            for h in pth[1:]:
                key = '(SELECT d."%s" FROM %s d WHERE d.entity = %s)' % (h["join_from"], tables[h["from"]], key)
            return key, []

        def kcol(kind, a):
            key = key_expr(kind)[0]
            return ('(SELECT d."%s" FROM %s d WHERE d.entity = %s)' % (a, tables[kind], key),
                    'SELECT 1 FROM %s z WHERE z.entity = %s AND z."%s" IS NOT NULL' % (tables[kind], key, a))
        ent_f = "f.entity"
    elif s["form"] == "obt":
        frm = "%s f" % s["sql_object"]

        def fcol(a):
            return 'f."%s"' % a

        def key_expr(kind):
            return 'f."%s._key"' % kind, []

        def kcol(kind, a):
            return 'f."%s.%s"' % (kind, a), 'SELECT 1 WHERE f."_has_%s.%s" = 1' % (kind, a)
        ent_f = "f.entity"
    elif s["form"] == "star":
        ft, mt = s["sql_object"].split("|")
        frm = "%s f" % ft

        def fcol(a):
            return 'f."%s"' % a

        def key_expr(kind):
            return fcol(joins[kind]), []

        def kcol(kind, a):
            val = ("(CASE WHEN f._dim_state = 'conflict' THEN '(conflict)' ELSE (SELECT d.\"%s\" FROM %s d WHERE d.dim_sk = f.dim_sk) END)"
                   % (a, mt))
            return val, "SELECT 1 FROM %s z WHERE z.entity = f.\"%s\" AND z.\"%s\" IS NOT NULL" % (mt, joins[kind], a)
        ent_f = "f.entity"
    else:
        ft, mt = s["sql_object"].split("|")
        frm = "%s f" % ft

        def fcol(a):
            return 'f."%s"' % a

        def key_expr(kind):
            return fcol(joins[kind]), []

        def kcol(kind, a):
            key, at = fcol(joins[kind]), fcol(anchor_attr)
            cond = ("FROM %s m WHERE m.entity = %s AND (m.valid_from IS NULL OR m.valid_from <= %s) AND (m.valid_to IS NULL OR %s < m.valid_to)"
                    % (mt, key, at, at))
            val = "(CASE WHEN (SELECT COUNT(*) %s) > 1 THEN '(conflict)' ELSE (SELECT m.\"%s\" %s) END)" % (cond, a, cond)
            return val, "SELECT 1 FROM %s z WHERE z.entity = %s AND z.\"%s\" IS NOT NULL" % (mt, key, a)
        ent_f = "f.entity"

    def col(n):
        f = fields[n]
        if f["entity_kind"] == fact:
            src = f["source_attr"]
            return (special[src] if src in special else fcol(src)), ent_f, None
        val, elsewhere = kcol(f["entity_kind"], f["source_attr"])
        return val, key_expr(f["entity_kind"])[0], elsewhere

    inner = []
    for d in dims:
        raw, ent, other = col(d)
        inner.append('%s AS "%s"' % (_dim_expr(fields[d], raw, ent, other, def_at=def_at), d))
    for i, (fn, v) in enumerate(req["filters"].items()):
        raw, ent, other = col(fn)
        inner.append('%s AS "_f%d"' % (_dim_expr(fields[fn], raw, ent, other, def_at=def_at), i))
        args["f%d" % i] = v
    for m in meas:
        raw = col(m)[0]
        inner.append('%s AS "_m_%s"' % (raw, m))
    outer = ['"%s"' % d for d in dims]
    for m in meas:
        agg = fields[m]["aggregation"]
        outer.append('SUM(CAST(ROUND(CAST("_m_%s" AS REAL) * 100) AS INTEGER)) AS "%s"' % (m, m) if agg == "sum"
                     else 'COUNT(DISTINCT "_m_%s") AS "%s"' % (m, m))
    where = ['"_f%d" = :f%d' % (i, i) for i in range(len(req["filters"]))]
    if req.get("_keyset"):
        kk = req["_keyset"]
        inner.append('%s AS "_key"' % (ent_f if kk["kind"] == fact else key_expr(kk["kind"])[0]))
        where.append('"_key" IN (SELECT entity FROM %s)' % kk["table"])
    sql = "SELECT %s FROM (SELECT %s FROM %s) q%s%s ORDER BY %s" % (
        ", ".join(outer), ", ".join(inner), frm, " WHERE " + " AND ".join(where) if where else "",
        " GROUP BY " + ", ".join('"%s"' % d for d in dims) if dims else "", ", ".join('"%s"' % d for d in dims) or "1")
    return sql, args


# ---------------------------------------------------------------- the hybrid: Boolean key sets and a star

_TOK = re.compile(r'\s*("[^"]*"|\(|\)|!=|<=|>=|=|<|>|\band\b|\bor\b|\bnot\b|\bin\b|[A-Za-z_][\w.:-]*\s*\((?:[^()]*)\)|[^\s()=<>!]+)')
_ks_seq = {"n": 0}


def _tokens(expr):
    pos, out = 0, []
    while pos < len(expr):
        m = _TOK.match(expr, pos)
        if not m or m.end() == pos:
            raise ValueError("can't read the expression at: %r" % expr[pos:pos + 20])
        t = m.group(1).strip()
        out.append(t[1:-1] if len(t) > 1 and t[0] == t[-1] == '"' else t)   # a quoted value may hold spaces
        pos = m.end()
        while pos < len(expr) and expr[pos].isspace():
            pos += 1
    return out


def keyset(conn, expr, kind, known_at=None, audience="internal", valid_on=None, _use=None):
    """A Boolean key filter on the tall side: which `kind` keys have, or lack, values or metadata. Atoms:
        has(attr)  lacks(attr)  held(attr)  attr = v  attr != v  attr < v (also <=, >, >=)  attr in (a|b|c)
        origin(attr) = observed|inferred|inherited|supplied   approval(attr) = approved|proposed
        anyattr(metakey=value)   e.g. anyattr(unit=USD): keys with any attribute whose dictionary entry says so
        via(step/step/attr) = v   (or != < <= > >=) a path through relationships: 'a' follows this kind's key attribute a forwards, '~a'
            follows another kind's key attribute a backwards to here; the last part is compared. Without '= v', every
            part is a step and the atom keeps keys that reach anything, e.g. via(~prior_version): later adjusted.
    combined with and, or, not and parentheses. Evaluated as of `known_at` (and on `valid_on`, if given) with set
    operations (INTERSECT, UNION, EXCEPT), so 'lacks' and 'not' are exact on a tall store. Every attribute an atom
    reads must be readable by the audience (deny by default). Returns the key set as a temp table, its count and the
    count for each atom, for an interface to draw."""
    try:
        known_at, _ = _normalize_cutoff(conn, known_at)
    except k.Refusal as e:
        return {"status": "refused: invalid cutoff (%s)" % e.reasons[0], "kind": kind, "expr": expr}
    if valid_on is not None and not k._type_ok("date", valid_on):
        return {"status": "refused: invalid valid_on date %r" % (valid_on,), "kind": kind, "expr": expr}
    if not re.match(r"^[a-z_][a-z0-9_]*$", kind or "") or kind not in _kinds_declared(conn):
        return {"status": "'%s' is not a declared entity kind" % kind if re.match(r"^[\w.-]{1,40}$", kind or "") else "not a declared entity kind",
                "kind": kind, "expr": expr}
    asof = "learned_at <= :k AND (superseded_at IS NULL OR superseded_at > :k)"
    if valid_on:
        asof += " AND " + covers_day("", ":v")
    base = "(SELECT * FROM store WHERE %s AND approval = 'approved' AND entity LIKE '%s:%%')" % (asof, kind)
    any_base = "(SELECT * FROM store WHERE %s AND entity LIKE '%s:%%')" % (asof, kind)
    every = "SELECT DISTINCT entity FROM %s" % base
    args = {"k": known_at, "v": valid_on}
    attrs, atoms, flags, path_attrs, served = set(), [], {}, [], {"tall"}
    graph = (_use == "graph") or (_use is None and _aux(conn, "graph", known_at, audience, valid_on, kind) is not None)
    index = (_use == "inverted_index") or (_use is None and _aux(conn, "inverted_index", known_at, audience, valid_on, kind) is not None)
    if valid_on:
        graph = index = False   # the generated graph and index hold every validity span
    try:
        toks = _tokens(expr)
    except ValueError as e:
        return {"status": str(e), "kind": kind, "expr": expr}
    pos = {"i": 0}

    def peek():
        return toks[pos["i"]].lower() if pos["i"] < len(toks) else None

    def take():
        pos["i"] += 1
        return toks[pos["i"] - 1]

    def param(v):
        name = "p%d" % len(args)
        args[name] = v
        return ":" + name

    def typed(attr, ph):
        t = k._term(conn, attr) or {}
        return ("CAST(value AS REAL)", "CAST(%s AS REAL)" % ph) if t.get("type") in ("decimal", "integer") else ("value", ph)

    def atom():
        tok = take()
        m = re.match(r"^(has|lacks|held|origin|approval|anyattr|via)\s*\((.*)\)$", tok, re.I)
        if m:
            fn, arg = m.group(1).lower(), m.group(2).strip()
            if fn == "via":
                return via(tok, arg)
            if fn == "anyattr":
                key, val = [x.strip() for x in arg.split("=", 1)]
                # Codex 928: resolve which attributes the metadata selects, so the audience check covers them
                attrs.update(r[0][5:] for r in conn.execute(
                    "SELECT DISTINCT t.entity FROM current t WHERE t.entity LIKE 'term:%' AND t.attr = ? AND t.value = ?"
                    " AND EXISTS (SELECT 1 FROM current b WHERE b.entity LIKE ? AND b.attr = substr(t.entity, 6))",
                    (key, val, kind + ":%")))
                sql = ("SELECT DISTINCT b.entity FROM %s b JOIN current t ON t.entity = 'term:' || b.attr AND t.attr = %s AND t.value = %s"
                       % (base, param(key), param(val)))
                atoms.append((tok, sql))
                return sql
            attrs.add(arg)
            if fn == "has":
                sql = "SELECT DISTINCT entity FROM %s WHERE attr = %s AND value IS NOT NULL" % (base, param(arg))
            elif fn == "lacks":
                sql = "%s EXCEPT SELECT DISTINCT entity FROM %s WHERE attr = %s AND value IS NOT NULL" % (every, base, param(arg))
            elif fn == "held":
                sql = ("SELECT DISTINCT entity FROM holds WHERE attr = %s AND entity LIKE '%s:%%' AND held_at <= :k"
                       " AND (released_at IS NULL OR released_at > :k)" % (param(arg), kind))
            else:
                if take() != "=":
                    raise ValueError("%s(...) needs = value" % fn)
                col = "origin" if fn == "origin" else "approval"
                want = take()
                if fn == "approval" and want != "approved":
                    flags["exploration"] = True   # Codex 928: proposed provenance is exploration, never a governed filter
                src = base if fn == "origin" else any_base
                sql = "SELECT DISTINCT entity FROM %s WHERE attr = %s AND %s = %s" % (src, param(arg), col, param(want))
                tok = "%s %s" % (tok, toks[pos["i"] - 1])
            atoms.append((tok, sql))
            return sql
        attr = tok
        attrs.add(attr)
        op = take().lower()
        if op == "in":
            if take() != "(":
                raise ValueError("in needs (a|b|c)")
            vals = []
            while peek() != ")":
                vals += [v for v in take().split("|") if v]
            take()
            if index:
                served.add("inverted_index")
                sql = "SELECT DISTINCT entity FROM si_values WHERE kind = %s AND attr = %s AND value IN (%s)" % (
                    param(kind), param(attr), ", ".join(param(v) for v in vals))
            else:
                sql = "SELECT DISTINCT entity FROM %s WHERE attr = %s AND value IN (%s)" % (base, param(attr), ", ".join(param(v) for v in vals))
            atoms.append(("%s in (%s)" % (attr, "|".join(vals)), sql))
            return sql
        if op not in ("=", "!=", "<", "<=", ">", ">="):
            raise ValueError("unknown operator %r" % op)
        ph = param(take())
        c, v = typed(attr, ph)
        if index and op == "=" and c == "value":
            served.add("inverted_index")
            sql = "SELECT DISTINCT entity FROM si_values WHERE kind = %s AND attr = %s AND value = %s" % (param(kind), param(attr), ph)
        else:
            sql = "SELECT DISTINCT entity FROM %s WHERE attr = %s AND %s %s %s" % (base, param(attr), c, op, v)
        atoms.append(("%s %s %s" % (attr, op, toks[pos["i"] - 1]), sql))
        return sql

    def via(tok, arg):
        parts = [x.strip() for x in arg.split("/") if x.strip()]
        final = want = None
        op = "="
        if peek() in ("=", "!=", "<", "<=", ">", ">="):
            op = take()
            want = take()
            final = parts.pop()
            tok = "%s %s %s" % (tok, op, want)
        if not parts:
            raise ValueError("via() needs at least one step")
        edges = _rows(conn, "SELECT from_entity, to_entity, join_from FROM sem_edges WHERE kind = ? AND approval = 'approved'", (P + "joins",))
        cur, hops = kind, []
        for st in parts:
            back, a = st.startswith("~"), st.lstrip("~")
            hit = [e for e in edges if e["join_from"] == a and (e["to_entity"] if back else e["from_entity"]) == "kind:" + cur]
            if len(hit) != 1:
                raise ValueError("via: %d relationships for step %s from %s" % (len(hit), st, cur))
            nxt = (hit[0]["from_entity"] if back else hit[0]["to_entity"])[5:]
            path_attrs.append((a, nxt if back else cur))   # the kind that holds the key attribute
            hops.append((back, a, cur, nxt))
            cur = nxt
        tall = "(SELECT * FROM store WHERE %s AND approval = 'approved')" % asof
        if final:
            path_attrs.append((final, cur))
            c, v = typed(final, param(want))
            target = "SELECT DISTINCT entity FROM %s WHERE entity LIKE %s AND attr = %s AND %s %s %s" % (
                tall, param(cur + ":%"), param(final), c, op, v)
        else:
            target = None
        if graph:
            served.add("graph")
        edge_src = "g_edges" if graph else "(SELECT entity AS src, attr, value AS dst FROM %s WHERE value IS NOT NULL)" % tall
        for back, a, frm, to in reversed(hops):   # walk back from the target to this kind's keys
            if back:   # to.a names a frm entity
                target = "SELECT DISTINCT dst AS entity FROM %s WHERE attr = %s AND src LIKE %s%s" % (
                    edge_src, param(a), param(to + ":%"), " AND src IN (%s)" % target if target else "")
            else:      # frm.a names a to entity
                target = "SELECT DISTINCT src AS entity FROM %s WHERE attr = %s AND src LIKE %s%s" % (
                    edge_src, param(a), param(frm + ":%"), " AND dst IN (%s)" % target if target else "")
        sql = "SELECT * FROM (%s) INTERSECT %s" % (target, every)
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
    except (ValueError, IndexError) as e:
        return {"status": "can't read the expression: %s" % e, "kind": kind, "expr": expr}
    if not attrs and not path_attrs:
        return {"status": "the expression reads no attribute: nothing for the audience check to clear", "kind": kind, "expr": expr}
    for a, kk in sorted({(a, kind) for a in attrs} | set(path_attrs)):   # audience before anything runs: every attribute read
        fl = _rows(conn, "SELECT field, sensitivity FROM sem_fields WHERE source_attr = ? AND entity_kind = ?", (a, kk))
        sens = [f["sensitivity"] for f in fl if f["sensitivity"]]
        if not sens:
            return {"status": "'%s' has no field with a sensitivity: deny by default" % a, "kind": kind, "expr": expr}
        if max(AUDIENCE[x] for x in sens) > AUDIENCE[audience]:
            return {"status": "'%s' is %s; audience is %s" % (a, max(sens, key=AUDIENCE.get), audience), "kind": kind, "expr": expr}
    _ks_seq["n"] += 1
    table = "temp.ks_%d" % _ks_seq["n"]
    conn.execute("CREATE TABLE %s AS %s" % (table, sql), args)
    n = conn.execute("SELECT COUNT(*) FROM %s" % table).fetchone()[0]
    total = conn.execute("SELECT COUNT(*) FROM (%s)" % every, args).fetchone()[0]
    counts = [{"atom": a, "count": conn.execute("SELECT COUNT(*) FROM (%s)" % q, args).fetchone()[0]} for a, q in atoms]
    sample = [r[0] for r in conn.execute("SELECT entity FROM %s ORDER BY entity LIMIT 10" % table)]
    return {"status": "ok", "kind": kind, "expr": expr, "count": n, "of": total, "atoms": counts,
            "attrs": sorted(attrs | {a for a, _ in path_attrs}), "served_by": " + ".join(sorted(served)),
            "sample": sample, "table": table, "sql": sql, "exploration": bool(flags.get("exploration")),
            "label": "exploration key set (reads proposed provenance)" if flags.get("exploration") else "governed key set (tall side)",
            "universe": "approved %s rows as of %s%s; 'lacks' and 'not' are relative to the keys with at least one approved row"
                        % (kind, known_at, " valid on " + valid_on if valid_on else "")}


def key_filter(conn, entity_kind, expr, cutoff=None, audience="internal", valid_on=None, record=True):
    """The interface's form of keyset(). expr is either the text grammar or a list of steps applied left to right:
    [{"op": "AND"|"OR"|"AND NOT", "attribute": a, "value": v}], where v may be a list (any of), None (has the
    attribute), or a dict {"lacks": True}, {"held": True}, {"origin": o}, {"approval": p}, {"cmp": "<", "value": v}.
    Returns {keys, count, of, atoms, expr, receipt}; the receipt is written like a query's."""
    if isinstance(expr, list):
        text = ""
        for i, st in enumerate(expr):
            a, v = st["attribute"], st.get("value")
            if isinstance(v, dict) and v.get("lacks"):
                atom_s = "lacks(%s)" % a
            elif isinstance(v, dict) and v.get("held"):
                atom_s = "held(%s)" % a
            elif isinstance(v, dict) and ("origin" in v or "approval" in v):
                kk = "origin" if "origin" in v else "approval"
                atom_s = "%s(%s) = %s" % (kk, a, v[kk])
            elif isinstance(v, dict) and "cmp" in v:
                atom_s = "%s %s %s" % (a, v["cmp"], v["value"])
            elif isinstance(v, list):
                atom_s = "%s in (%s)" % (a, "|".join(str(x) for x in v))
            elif v is None:
                atom_s = "has(%s)" % a
            else:
                atom_s = "%s = %s" % (a, v)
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
        ok = j.step("K2 audience", "pass" if ks["status"] == "ok" else "refused", ks["status"] if ks["status"] != "ok" else
                    "readable: %s" % ", ".join(ks["attrs"]), "sem_fields", "every attribute readable, before any count")
        if ok:
            j.step("K3 evaluate", "pass", "%s of %s keys%s" % (ks["count"], ks["of"], " (exploration)" if ks["exploration"] else ""),
                   "store (approved, as of cutoff)", "set operations")
    valid_cutoff = True
    cutoff_for_receipt = cutoff
    if cutoff is not None:
        try:
            cutoff_for_receipt, _ = _normalize_cutoff(conn, cutoff)
        except k.Refusal:
            valid_cutoff = False
    out = j.finish({"kind": entity_kind, "expr": expr, "cutoff": cutoff}, ks["status"],
                   _versions(conn, cutoff_for_receipt, audience, valid_cutoff=valid_cutoff))
    if ks["status"] == "ok":
        out.update(keys=[r[0] for r in conn.execute("SELECT entity FROM %s ORDER BY entity" % ks["table"])],
                   count=ks["count"], of=ks["of"], atoms=ks["atoms"], attrs=ks["attrs"], universe=ks["universe"],
                   exploration=ks["exploration"],
                   plan_keyset={"kind": entity_kind, "expr": expr, "valid_on": valid_on})
    return out


def build_star(conn, fact_kind, dim_kind, anchor_attr, join_attr, learned_at, audience="internal"):
    """Generate a star from the store: a dated dimension with surrogate keys (one row per entity and validity span),
    and a fact table whose rows carry the surrogate of the dimension row valid on the anchor date, chosen once at
    build. A conflict (two rows valid) or a gap (none) is recorded on the fact row, never resolved by guess."""
    rev = data_revision(conn)
    def_rev = definition_revision(conn)
    fa, da = _kind_attrs(conn, fact_kind), _kind_attrs(conn, dim_kind)
    ft, dt = "star_fact_" + fact_kind, "star_dim_" + dim_kind
    for t in (ft, dt):
        conn.execute("DROP TABLE IF EXISTS " + t)
    cols = ", ".join("MAX(CASE WHEN attr='%s' THEN value END) AS \"%s\"" % (a, a) for a in da)
    conn.execute("CREATE TABLE %s AS SELECT ROW_NUMBER() OVER (ORDER BY entity, valid_from) AS dim_sk, entity, valid_from, valid_to, %s"
                 " FROM current WHERE entity LIKE '%s:%%' AND approval='approved' GROUP BY entity, valid_from, valid_to" % (dt, cols, dim_kind))
    conn.execute("CREATE INDEX %s_e ON %s (entity)" % (dt, dt))
    fcols = ", ".join("MAX(CASE WHEN attr='%s' THEN value END) AS \"%s\"" % (a, a) for a in fa)
    conn.execute("CREATE TABLE %s AS SELECT entity, %s, NULL AS dim_sk, NULL AS _dim_state FROM current WHERE entity LIKE '%s:%%'"
                 " AND approval='approved' GROUP BY entity" % (ft, fcols, fact_kind))
    for ent, key, at in conn.execute('SELECT entity, "%s", "%s" FROM %s' % (join_attr, anchor_attr, ft)).fetchall():
        hits = conn.execute("SELECT dim_sk FROM %s WHERE entity = ? AND %s" % (dt, covers_day("", "?", "?")),
                            (key, at, at)).fetchall()
        state = "ok" if len(hits) == 1 else ("conflict" if hits else "none")
        conn.execute("UPDATE %s SET dim_sk = ?, _dim_state = ? WHERE entity = ?" % ft, (hits[0][0] if len(hits) == 1 else None, state, ent))
    rows = [("surface:star", kk, v) for kk, v in (
        ("tier", "S3"), ("form", "star"), ("sql_object", "%s|%s" % (ft, dt)), ("covers", "|".join(fa + da)),
        ("covers_kinds", "%s|%s" % (fact_kind, dim_kind)), ("built_at", str(rev)), ("def_built_at", str(def_rev)), ("clocks", "current"),
        ("approval_filter", "approved"), ("keeps_holds", "yes"), ("audience", audience),
        ("assumes", "%s.*|%s.~spans" % (fact_kind, dim_kind)), ("star_anchor", anchor_attr), ("witness", "proposed"))]
    admit_rows(conn, _next("star"), rows, learned_at, origin="observed", source="star-generator")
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
    for e, a, v, vf, vt in conn.execute("SELECT entity, attr, value, valid_from, valid_to FROM current WHERE entity LIKE ?"
                                        " AND approval = 'approved' ORDER BY stmt_id", (kind + ":%",)):
        out.setdefault(e, {}).setdefault(a, []).append((v, vf, vt))
    return out


def _valid_on(vf, vt, at):
    """The tall hop's test, in Python (covers_day): valid_from <= at <= valid_to, open ends allowed; no date means
    only undated rows."""
    day = at[:10] if at is not None else None   # a time finer than a day is read as its calendar day (covers_day)
    return (vf is None or (day is not None and vf <= day)) and (vt is None or (day is not None and day <= vt))


def _register(conn, name, contract, learned_at, source):
    rows = [("surface:" + name, kk, v) for kk, v in contract.items()]
    admit_rows(conn, _next(name), rows + [("surface:" + name, "witness", "proposed")], learned_at, origin="observed", source=source)


def _pivot_table(conn, table, kind):
    attrs = _kind_attrs(conn, kind)
    cols = ", ".join("MAX(CASE WHEN attr='%s' THEN value END) AS \"%s\"" % (a, a) for a in attrs)
    conn.execute("DROP TABLE IF EXISTS " + table)
    conn.execute("CREATE TABLE %s AS SELECT entity, %s FROM current WHERE entity LIKE '%s:%%' AND approval='approved' GROUP BY entity"
                 % (table, cols, kind))
    conn.execute("CREATE INDEX %s_e ON %s (entity)" % (table, table))
    return attrs


def build_snowflake(conn, fact_kind, kinds, learned_at, audience="internal"):
    """A snowflake: one table per kind, each dimension keyed to the next (claim -> provider -> practice). Only for kinds
    with no validity spans, which the contract assumes (kind.undated) so a later dated row retires it."""
    rev = data_revision(conn)
    def_rev = definition_revision(conn)
    tables, covers = {}, []
    for kind in [fact_kind] + list(kinds):
        tables[kind] = "sf_" + kind
        covers += _pivot_table(conn, tables[kind], kind)
    _register(conn, "snowflake", {
        "tier": "S3", "form": "snowflake", "sql_object": "|".join("%s=%s" % kv for kv in tables.items()), "covers": "|".join(covers),
        "covers_kinds": "|".join(tables), "built_at": str(rev), "def_built_at": str(def_rev), "clocks": "current", "approval_filter": "approved", "keeps_holds": "yes",
        "audience": audience, "assumes": "|".join(["%s.*" % kk for kk in tables] + ["%s.undated" % kk for kk in kinds])},
        learned_at, "snowflake-generator")
    return rev


def build_obt(conn, fact_kind, columns, anchor_attr, learned_at, audience="internal", name="obt"):
    """One big table: every fact row with the chosen attributes of each related kind already resolved along its single
    join path, on the row valid at the anchor date (like the star, chosen once at build). columns: {kind: [attrs]}.
    Column names: the fact's own attributes, "kind.attr", "_has_kind.attr" (the entity has it at some date) and
    "kind._key". Two valid values are stored as '(conflict)', never one picked."""
    rev = data_revision(conn)
    def_rev = definition_revision(conn)
    facts = _approved(conn, fact_kind)
    fa = _kind_attrs(conn, fact_kind)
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
    conn.execute("DROP TABLE IF EXISTS " + name)
    conn.execute("CREATE TABLE %s (entity TEXT, %s)" % (name, ", ".join('"%s"' % c for c in cols)))
    out = []
    for e, by_attr in sorted(facts.items()):
        row = {a: by_attr[a][0][0] if a in by_attr else None for a in fa}
        at = row.get(anchor_attr)
        for kind, attrs in columns.items():
            pth = paths[kind]
            key, conflict = row.get(pth[0]["join_from"]), False
            for h in pth[1:]:
                vals = [v for v, vf, vt in data[h["from"]].get(key, {}).get(h["join_from"], []) if _valid_on(vf, vt, at)]
                conflict = conflict or len(vals) > 1
                key = vals[0] if vals else None
            row["%s._key" % kind] = key
            have = data[kind].get(key, {})
            for a in attrs:
                vals = [v for v, vf, vt in have.get(a, []) if _valid_on(vf, vt, at)]
                row["%s.%s" % (kind, a)] = "(conflict)" if conflict or len(vals) > 1 else (vals[0] if vals else None)
                row["_has_%s.%s" % (kind, a)] = 1 if have.get(a) else 0
        out.append((e,) + tuple(row[c] for c in cols))
    conn.executemany("INSERT INTO %s VALUES (%s)" % (name, ",".join("?" * (len(cols) + 1))), out)
    covers = list(fa) + [a for attrs in columns.values() for a in attrs]   # exactly what was materialised
    _register(conn, name, {
        "tier": "S3", "form": "obt", "sql_object": name, "covers": "|".join(sorted(set(covers))),
        "covers_kinds": "|".join(sorted({fact_kind} | set(columns))), "built_at": str(rev), "def_built_at": str(def_rev),
        "clocks": "current", "approval_filter": "approved", "keeps_holds": "yes", "audience": audience, "assumes": "%s.*" % fact_kind,
        "star_anchor": anchor_attr}, learned_at, "obt-generator")
    return rev


def _months(first, last):
    y, m = int(first[:4]), int(first[5:7])
    out = []
    while "%04d-%02d" % (y, m) <= last:
        out.append("%04d-%02d" % (y, m))
        y, m = (y + 1, 1) if m == 12 else (y, m + 1)
    return out


def build_timeseries(conn, kind, learned_at, audience="internal"):
    """A time series generated from validity spans: one row per entity and calendar month in which the entity holds
    its series attribute (the kind's series_on row), with every attribute's value overlapping that month ('(conflict)'
    when two rows overlap). Expanded in Python, independently of the SQL the tall table answers with, so the witness
    compares two different derivations of the same months."""
    ser = _series(conn, kind)
    if not ser:
        raise k.Refusal(["kind %s declares no series_on and series_window" % kind])
    rev = data_revision(conn)
    def_rev = definition_revision(conn)
    rows = _approved(conn, kind)
    attrs = sorted({a for by in rows.values() for a in by})
    t = "ts_" + kind
    conn.execute("DROP TABLE IF EXISTS " + t)
    conn.execute("CREATE TABLE %s (entity TEXT, month TEXT, %s)" % (t, ", ".join('"%s"' % a for a in attrs)))
    out = []
    months = _months(ser["first"], ser["last"])
    for i, m in enumerate(months):
        start = m + "-01"
        y, mo = int(m[:4]), int(m[5:7])
        end = "%04d-%02d-01" % ((y + 1, 1) if mo == 12 else (y, mo + 1))

        def over(spans):
            return [v for v, vf, vt in spans if (vf is None or vf < end) and (vt is None or vt > start)]
        for e, by in sorted(rows.items()):
            if not over(by.get(ser["on"], [])):
                continue
            vals = [over(by.get(a, [])) for a in attrs]
            out.append((e, m) + tuple("(conflict)" if len(v) > 1 else (v[0] if v else None) for v in vals))
    conn.executemany("INSERT INTO %s VALUES (%s)" % (t, ",".join("?" * (len(attrs) + 2))), out)
    conn.execute("CREATE INDEX %s_m ON %s (month)" % (t, t))
    _register(conn, "timeseries_" + kind, {
        "tier": "S3", "form": "timeseries", "sql_object": t, "covers": "|".join(attrs), "covers_kinds": kind, "built_at": str(rev),
        "def_built_at": str(def_rev),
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
    def_rev = definition_revision(conn)
    keys = _key_attrs(conn)
    conn.execute("DROP TABLE IF EXISTS g_edges")
    conn.execute("CREATE TABLE g_edges AS SELECT entity AS src, attr, value AS dst FROM current WHERE approval = 'approved'"
                 " AND value IS NOT NULL AND attr IN (%s)" % ",".join("?" * len(keys)), keys)
    conn.execute("CREATE INDEX g_edges_fwd ON g_edges (attr, src)")
    conn.execute("CREATE INDEX g_edges_rev ON g_edges (attr, dst)")
    kinds = sorted({r[0].split(":")[0] for r in conn.execute("SELECT DISTINCT src FROM g_edges")})
    _register(conn, "graph", {
        "tier": "A", "form": "graph", "sql_object": "g_edges", "covers": "|".join(keys), "covers_kinds": "|".join(kinds),
        "built_at": str(rev), "def_built_at": str(def_rev), "clocks": "current", "approval_filter": "approved", "keeps_holds": "yes", "audience": audience,
        "assumes": ""}, learned_at, "graph-generator")
    return rev


def build_value_index(conn, kinds, learned_at, audience="internal"):
    """An inverted index: (kind, attr, value) -> entity, for the equality and 'in' atoms of a key set."""
    rev = data_revision(conn)
    def_rev = definition_revision(conn)
    conn.execute("DROP TABLE IF EXISTS si_values")
    conn.execute("CREATE TABLE si_values (kind TEXT, attr TEXT, value TEXT, entity TEXT)")
    for kind in kinds:
        conn.execute("INSERT INTO si_values SELECT ?, attr, value, entity FROM current WHERE entity LIKE ? AND approval = 'approved'"
                     " AND value IS NOT NULL", (kind, kind + ":%"))
    conn.execute("CREATE INDEX si_values_kav ON si_values (kind, attr, value)")
    _register(conn, "value_index", {
        "tier": "A", "form": "inverted_index", "sql_object": "si_values", "covers": "*", "covers_kinds": "|".join(kinds),
        "built_at": str(rev), "def_built_at": str(def_rev), "clocks": "current", "approval_filter": "approved", "keeps_holds": "yes", "audience": audience,
        "assumes": ""}, learned_at, "index-generator")
    return rev


def _kinds_declared(conn):
    """Entity kinds the model names: the kinds of fields and of approved join edges."""
    ks = {r[0] for r in conn.execute("SELECT DISTINCT entity_kind FROM sem_fields WHERE entity_kind IS NOT NULL")}
    for r in _rows(conn, "SELECT from_entity, to_entity FROM sem_edges WHERE kind = ? AND approval = 'approved'", (P + "joins",)):
        ks |= {r["from_entity"][5:], r["to_entity"][5:]}
    return ks


def _aux(conn, form, known_at, audience, valid_on, kind=None):
    """An auxiliary surface of this form that may serve now, or None: approved, witnessed for this very build, built at
    the current revision and at the cutoff's, wide enough for the audience, and no valid-time question (they hold every
    span)."""
    if valid_on:
        return None
    kat, _ = _normalize_cutoff(conn, known_at)
    rev_now, rev_k = data_revision(conn), data_revision(conn, kat)
    def_now = definition_revision(conn)
    for s in _rows(conn, "SELECT * FROM sem_surfaces WHERE form = ? AND approval = 'approved'", (form,)):
        of = (s.get("witness_of") or "|0").split("|")
        def_ok = form not in DEFINITION_BAKED_FORMS or s.get("def_built_at") == str(def_now)
        if (s["witness"] == "passed" and of[0] == s["built_at"] and int(of[1]) >= MIN_WITNESS and s["built_at"] == str(rev_now)
                and rev_k == rev_now and def_ok and AUDIENCE[audience] <= AUDIENCE[s["audience"]]
                and (kind is None or kind in (s["covers_kinds"] or "").split("|"))):
            return s
    return None


def _readable(conn, attr, kind, audience):
    sens = [f["sensitivity"] for f in _rows(conn, "SELECT sensitivity FROM sem_fields WHERE source_attr = ? AND entity_kind = ?",
                                              (attr, kind)) if f["sensitivity"]]
    return bool(sens) and max(AUDIENCE[x] for x in sens) <= AUDIENCE[audience]


def _assemble(conn, kind, group_attr, group, chain_attr, anchor_attr, known_at=None):
    """One nested document from the tall table as of known_at: the group's versions in chain order, each with its own
    attributes and, for every kind reachable by a single path, that entity's attributes valid on the anchor date."""
    asof = ("learned_at <= ? AND (superseded_at IS NULL OR superseded_at > ?) AND approval = 'approved'")
    kat, _ = _normalize_cutoff(conn, known_at)

    def rows_of(entity):
        by = {}
        for a, v, vf, vt in conn.execute("SELECT attr, value, valid_from, valid_to FROM store WHERE entity = ? AND %s ORDER BY stmt_id" % asof,
                                         (entity, kat, kat)):
            by.setdefault(a, []).append((v, vf, vt))
        return by
    ents = [r[0] for r in conn.execute("SELECT DISTINCT entity FROM store WHERE entity LIKE ? AND attr = ? AND value = ? AND %s"
                                       % asof, (kind + ":%", group_attr, group, kat, kat))]
    if not ents:
        return None
    reach = {}
    for e in _rows(conn, "SELECT DISTINCT substr(to_entity, 6) AS kk FROM sem_edges WHERE kind = ? AND approval = 'approved'", (P + "joins",)):
        found = join_paths(conn, kind, e["kk"])
        if len(found) == 1:
            reach[e["kk"]] = found[0]
    versions = {}
    for e in ents:
        by = rows_of(e)
        at = by.get(anchor_attr, [(None,)])[0][0]
        v = {"entity": e, "attrs": {a: x[0][0] for a, x in sorted(by.items())}, "related": {}}
        for kk, pth in sorted(reach.items()):
            key = v["attrs"].get(pth[0]["join_from"])
            for h in pth[1:]:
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
    def_rev = definition_revision(conn)
    t = "sd_" + kind
    conn.execute("DROP TABLE IF EXISTS " + t)
    conn.execute("CREATE TABLE %s (grp TEXT PRIMARY KEY, doc TEXT)" % t)
    groups = [r[0] for r in conn.execute("SELECT DISTINCT value FROM current WHERE entity LIKE ? AND attr = ? AND approval = 'approved'"
                                         " ORDER BY value", (kind + ":%", group_attr))]
    conn.executemany("INSERT INTO %s VALUES (?, ?)" % t,
                     [(g, json.dumps(_assemble(conn, kind, group_attr, g, chain_attr, anchor_attr), sort_keys=True)) for g in groups])
    _register(conn, "documents", {
        "tier": "A", "form": "document", "sql_object": "%s|%s|%s|%s|%s" % (t, kind, group_attr, chain_attr, anchor_attr),
        "covers": "*", "covers_kinds": kind, "built_at": str(rev), "def_built_at": str(def_rev), "clocks": "current", "approval_filter": "approved",
        "keeps_holds": "yes", "audience": audience, "assumes": ""}, learned_at, "document-generator")
    return rev


def document(conn, group, audience="internal", known_at=None, record=True, _use=None):
    """Drill into one group (a claim): its nested document from the document surface when that may serve, else
    assembled from the tall table. Attributes the audience can't read are left out (deny by default: an attribute
    with no field is left out too), and only their count is reported."""
    j = Joints(conn, "drill", record, final="D4 receipt")
    if known_at is not None:
        try:
            known_at, _ = _normalize_cutoff(conn, known_at)
        except k.Refusal as e:
            j.step("D1 cutoff", "refused", e.reasons[0], "store", "real UTC time")
            return j.finish({"group": group}, "refused: invalid cutoff",
                            _versions(conn, known_at, audience, valid_cutoff=False))
    spec = _rows(conn, "SELECT * FROM sem_surfaces WHERE form = 'document'")
    if not spec:
        j.step("D1 surface", "refused", "no document surface is defined", "sem_surfaces", "a document shape is declared")
        return j.finish({"group": group}, "refused: no document shape", _versions(conn, known_at, audience))
    t, kind, group_attr, chain_attr, anchor_attr = spec[0]["sql_object"].split("|")
    if not _readable(conn, group_attr, kind, audience):   # before looking anything up, so "not found" says nothing either
        j.step("D1 audience", "refused", "%s isn't readable by '%s'" % (group_attr, audience), "sem_fields", "deny by default")
        return j.finish({"group": group}, "refused: audience", _versions(conn, known_at, audience))
    use = _use or ("document" if _aux(conn, "document", known_at, audience, None) else "tall")
    if use == "document":
        r = conn.execute("SELECT doc FROM %s WHERE grp = ?" % t, (group,)).fetchone()
        doc = json.loads(r[0]) if r else None
    else:
        doc = _assemble(conn, kind, group_attr, group, chain_attr, anchor_attr, known_at)
    j.step("D1 surface", "pass", "surface:documents (%s)" % t if use == "document" else "assembled from the tall table (S0)",
           t if use == "document" else "store", "witnessed for this build, or S0")
    if doc is None:
        j.step("D2 find", "refused", "no %s with %s = %s" % (kind, group_attr, group), "", "exists")
        return j.finish({"group": group}, "refused: not found", _versions(conn, known_at, audience))
    withheld = 0
    for v in doc["versions"]:
        keep = {a: x for a, x in v["attrs"].items() if _readable(conn, a, kind, audience)}
        withheld += len(v["attrs"]) - len(keep)
        v["attrs"] = keep
        for kk in list(v["related"]):
            rel = v["related"][kk]
            pth = (join_paths(conn, kind, kk) or [[]])[0]
            if not pth or not all(_readable(conn, h["join_from"], h["from"], audience) for h in pth):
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


def witness_aux(conn, surface, cases, learned_at, audience="restricted"):
    """The equivalence witness for an auxiliary surface: each distinct valid case answered both on S0 and on the surface
    must agree. Matching refusals/not-found cases are tracked separately and never certify a surface.
    graph and inverted_index cases are (kind, key-set expression); document cases are group ids."""
    s = _rows(conn, "SELECT * FROM sem_surfaces WHERE entity = ?", (surface,))[0]
    bad, seen_cases, matching_refusals = [], set(), 0
    for c in cases:
        if s["form"] == "document":
            a = document(conn, c, audience=audience, record=False, _use="tall")
            b = document(conn, c, audience=audience, record=False, _use="document")
            if a["status"] != "answered" and b["status"] != "answered":
                if a["status"] == b["status"]:
                    matching_refusals += 1
                else:
                    bad.append(c)
                continue
            same = (a["status"] == "answered" and b["status"] == "answered"
                    and a.get("served_by") == "surface:tall" and b.get("served_by") == surface
                    and a.get("doc") == b.get("doc"))
            ckey = ("document", c)
        else:
            a = keyset(conn, c[1], c[0], audience=audience, _use="tall")
            b = keyset(conn, c[1], c[0], audience=audience, _use=s["form"])
            if a["status"] != "ok" and b["status"] != "ok":
                if a["status"] == b["status"]:
                    matching_refusals += 1
                else:
                    bad.append(c)
                continue
            if b["status"] != "ok" or s["form"] not in b.get("served_by", ""):
                continue   # the surface had nothing to do with this case: not evidence
            same = a["status"] == "ok" and (set(r[0] for r in conn.execute("SELECT entity FROM %s" % a["table"])) ==
                                            set(r[0] for r in conn.execute("SELECT entity FROM %s" % b["table"])))
            ckey = (s["form"], c[0], c[1])
        if not same:
            bad.append(c)
        else:
            seen_cases.add(ckey)
    n = len(seen_cases)
    verdict = "failed" if bad else ("passed" if n >= MIN_WITNESS else "proposed")
    set_witness(conn, surface, verdict, learned_at, built_at=s["built_at"], applicable=n, refused=matching_refusals)
    return bad


def stitch(conn, req, record=True):
    """A ratio of two measures that live on different kinds (PMPM: paid amount over member months). Each part is
    answered by the planner on its own cheapest surface; the parts are joined on conformed dimensions. A requested
    dimension conforms to a part when it reads that part's kind (or a kind it reaches by one path), or when a field of
    the same role-playing group does (month: service month for claims, coverage month for members)."""
    req = dict(req)
    req.setdefault("dimensions", [])
    req.setdefault("filters", {})
    req.setdefault("audience", "internal")
    raw_known_at = req.get("known_at")
    has_known_at = "known_at" in req and raw_known_at is not None
    raw_defs = req.get("definitions")
    definitions_mode = "current" if raw_defs is None else raw_defs
    out = {"request": dict(req), "steps": []}

    def step(joint, result, detail, read="", check=""):
        out["steps"].append({"joint": joint, "result": result, "detail": detail, "read": read, "check": check})

    def stop(status, cutoff_for_receipt=None, def_at_for_receipt=None, valid_cutoff=True):
        out["status"] = status
        return _finish(conn, out, record, cutoff=cutoff_for_receipt, def_at=def_at_for_receipt,
                       definitions_mode=definitions_mode if definitions_mode in ("current", "as_of") else "current",
                       valid_cutoff=valid_cutoff)

    if definitions_mode not in ("current", "as_of"):
        step("Q3 bind time", "refused", "unsupported definitions mode %r; use 'current' (restated) or 'as_of' (historical)" % (definitions_mode,),
             "store", "definition revision")
        return stop("refused: unsupported definitions mode", cutoff_for_receipt=raw_known_at, valid_cutoff=not has_known_at)

    known_at = cutoff_label = def_at = None
    if has_known_at:
        try:
            known_at, cutoff_label = _normalize_cutoff(conn, raw_known_at)
        except k.Refusal as e:
            if definitions_mode == "as_of":
                step("Q3 bind time", "refused", e.reasons[0], "store", "real UTC time")
                return stop("refused: invalid cutoff", cutoff_for_receipt=raw_known_at, valid_cutoff=False)
            known_at = None
    else:
        known_at, cutoff_label = _normalize_cutoff(conn, None)
    if definitions_mode == "as_of" and has_known_at:
        def_at = known_at

    # Deduplicate aliases of the ratio measure itself while still refusing two distinct measures
    resolved_meas = []
    for m in req["measures"]:
        mh = _resolve(conn, m, def_at=def_at)
        resolved_meas.append(mh[0] if len(mh) == 1 else m)
    req["measures"] = list(dict.fromkeys(resolved_meas))
    ratio = field(conn, req["measures"][0], def_at=def_at)
    for unsupported in ("shape", "explore"):
        if req.get(unsupported):
            step("Q2 admit", "refused", "a stitched ratio has no %s" % unsupported, "", "stitched ratios")
            return stop("refused: %s on a stitched ratio" % unsupported,
                        cutoff_for_receipt=None if cutoff_label == "now" else known_at,
                        def_at_for_receipt=def_at, valid_cutoff=known_at is not None)
    if len(req["measures"]) != 1:
        step("Q1 resolve", "refused", "a ratio is asked on its own", "sem_fields", "one stitched measure")
        return stop("refused: a ratio is asked on its own",
                    cutoff_for_receipt=None if cutoff_label == "now" else known_at,
                    def_at_for_receipt=def_at, valid_cutoff=known_at is not None)
    if ratio["sensitivity"] is None or AUDIENCE[ratio["sensitivity"]] > AUDIENCE[req["audience"]]:
        step("Q1b audience", "refused", "%s is not readable by '%s'" % (ratio["field"], req["audience"]), "sem_fields", "deny by default")
        return stop("refused: audience",
                    cutoff_for_receipt=None if cutoff_label == "now" else known_at,
                    def_at_for_receipt=def_at, valid_cutoff=known_at is not None)
    if ratio["approval"] != "approved":
        step("Q2 admit", "refused", "%s is %s" % (ratio["field"], ratio["approval"]), "sem_fields", "approved meaning")
        return stop("refused: unapproved definition",
                    cutoff_for_receipt=None if cutoff_label == "now" else known_at,
                    def_at_for_receipt=def_at, valid_cutoff=known_at is not None)
    if def_at is not None:
        rrows = _auth_rows_at(conn, "field:", def_at, entity="field:" + ratio["field"]).get("field:" + ratio["field"]) or {}
        rof = rrows.get(P + "ratio_of")
        of = (rof["value"] if rof and rof["approval"] == "approved" else "").split("|")
    else:
        of = (_rows(conn, "SELECT value FROM current WHERE entity = ? AND attr = ? AND approval = 'approved'",
                    ("field:" + ratio["field"], P + "ratio_of")) or [{"value": ""}])[0]["value"].split("|")
    if len(of) != 2:
        step("Q2 admit", "refused", "%s has no numerator|denominator (ratio_of)" % ratio["field"], "sem_fields", "spec 5")
        return stop("refused: incomplete measure",
                    cutoff_for_receipt=None if cutoff_label == "now" else known_at,
                    def_at_for_receipt=def_at, valid_cutoff=known_at is not None)
    if has_known_at and known_at is None:
        try:
            known_at, cutoff_label = _normalize_cutoff(conn, raw_known_at)
        except k.Refusal as e:
            step("Q3 bind time", "refused", e.reasons[0], "store", "real UTC time")
            return stop("refused: invalid cutoff", cutoff_for_receipt=raw_known_at, valid_cutoff=False)
    cutoff_receipt = None if cutoff_label == "now" else known_at
    step("Q1 resolve", "pass", "%s = %s / %s" % (ratio["field"], of[0], of[1]), "sem_fields", "one name, one field (C8)")
    parts = {}
    filter_keys = list(req["filters"].keys()) if isinstance(req["filters"], dict) else [x[0] for x in req["filters"]]
    all_f_at = _all_fields_at(conn, def_at) if def_at is not None else None
    for p in of:
        pf = field(conn, p, def_at=def_at)
        mapping = {}
        for d in req["dimensions"] + filter_keys:
            # A name that is a role-playing group ("month") conforms per part on that part's own date; a named field
            # (service_month, paid_month) stays itself and must fit each part as it is.
            if all_f_at is not None:
                groups = {r["role_play"] for r in all_f_at if (r["role_play"] or "").lower() == d.lower()}
            else:
                groups = {r["role_play"] for r in _rows(conn, "SELECT DISTINCT role_play FROM sem_fields WHERE lower(role_play) = lower(?)", (d,))}
            if field(conn, d, def_at=def_at):
                groups = set()
            cand = [] if groups else [h for h in _resolve(conn, d, def_at=def_at) if _readable_field(conn, h, req["audience"], def_at=def_at)]
            if all_f_at is not None:
                gp_fields = [r["field"] for g in groups for r in all_f_at if r["role_play"] == g
                             and _readable_field(conn, r["field"], req["audience"], def_at=def_at)]
            else:
                gp_fields = [r["field"] for g in groups for r in _rows(conn, "SELECT field FROM sem_fields WHERE role_play = ?", (g,))
                             if _readable_field(conn, r["field"], req["audience"], def_at=def_at)]
            pool = cand + gp_fields
            fits = []
            for h in dict.fromkeys(pool):
                hf = field(conn, h, def_at=def_at)
                same = hf["entity_kind"] == pf["entity_kind"]
                if hf["role_play"] and hf["role_play"] in groups:   # a role-played dimension conforms on the part's own date
                    if same and hf["source_attr"] in (pf["period_anchor"], "@month"):
                        fits.append(h)
                elif same or len(join_paths(conn, pf["entity_kind"], hf["entity_kind"], def_at=def_at)) == 1:
                    fits.append(h)
            if len(fits) != 1:
                step("S1 conform", "refused", "'%s' %s for %s" % (d, "has no conforming field" if not fits else "conforms to " +
                                                                 " and ".join(fits), p), "sem_fields, sem_edges", "conformed dimensions")
                return stop("refused: dimension doesn't conform", cutoff_for_receipt=cutoff_receipt, def_at_for_receipt=def_at)
            mapping[d] = fits[0]
        parts[p] = mapping
    part_filters = {}
    for p, mp in parts.items():
        cf, conflicts = _collapse_filters(req["filters"], mp)
        if conflicts:
            out["filter_conflicts"] = conflicts
            step("S1 conform", "refused", _format_filter_conflicts(conflicts), "sem_fields", "consistent filters")
            return stop("refused: conflicting filters", cutoff_for_receipt=cutoff_receipt, def_at_for_receipt=def_at)
        part_filters[p] = cf
    # Deduplicate dimensions that conform to the exact same fields on both parts
    dedup_dims, seen_dim_sig = [], set()
    for d in req["dimensions"]:
        sig = tuple(parts[p][d] for p in of)
        if sig not in seen_dim_sig:
            seen_dim_sig.add(sig)
            dedup_dims.append(d)
    req["dimensions"] = dedup_dims
    step("S1 conform", "pass", "; ".join("%s by %s" % (p, ", ".join("%s as %s" % (m, d) for d, m in mp.items()) or "nothing")
                                         for p, mp in parts.items()), "sem_fields, sem_edges", "conformed dimensions")
    answers = {}
    for p, mp in parts.items():
        sub = {"measures": [p], "dimensions": [mp[d] for d in req["dimensions"]],
               "filters": part_filters[p], "known_at": cutoff_receipt, "audience": req["audience"],
               "definitions": definitions_mode}
        if req.get("force_surface"):
            sub["force_surface"] = req["force_surface"]
        if req.get("keyset"):   # the same key set narrows each part, through that part's own single path to its kind
            kk, pk = req["keyset"]["kind"], field(conn, p, def_at=def_at)["entity_kind"]
            if kk != pk and len(join_paths(conn, pk, kk, def_at=def_at)) != 1:
                step("S2 parts", "refused", "the key set's %s keys don't reach %s's %s rows by one path" % (kk, p, pk), "sem_edges",
                     "a key set narrows every part or the ratio isn't asked")
                return stop("refused: key set doesn't reach every part", cutoff_for_receipt=cutoff_receipt, def_at_for_receipt=def_at)
            sub["keyset"] = req["keyset"]
        r = plan(conn, sub, record=False)
        if r["status"] != "answered":
            step("S2 parts", "refused", "%s: %s" % (p, r["status"]), "planner", "each part through the output gate")
            out["parts"] = {p: {"status": r["status"]}}   # the part's own steps stay inside: they may describe other fields
            return stop("refused: part %s (%s)" % (p, r["status"]), cutoff_for_receipt=cutoff_receipt, def_at_for_receipt=def_at)
        answers[p] = r
    if req.get("keyset"):
        out["keyset"] = {p: r.get("keyset") for p, r in answers.items()}
    out["parts"] = {p: {"served_by": r["served_by"], "receipt_steps": len(r["steps"]), "rows": len(r["rows"])} for p, r in answers.items()}
    step("S2 parts", "pass", "; ".join("%s on %s (%s)" % (p, r["served_by"]["surface"], r["served_by"]["form"]) for p, r in answers.items()),
         "planner", "each part through the output gate")
    num, den = of

    def keyed(p):
        return {tuple(r[parts[p][d]] for d in req["dimensions"]): r[p] for r in answers[p]["rows"]}
    a, b = keyed(num), keyed(den)
    rows, unmatched, zeroed = [], 0, 0
    sum_num = field(conn, num, def_at=def_at)["aggregation"] == "sum"
    for key in sorted(set(a) | set(b), key=lambda t: tuple(str(x) for x in t)):
        n_, d_ = a.get(key), b.get(key)
        if n_ is None and d_ and sum_num:   # no claims known yet is not a known zero: recent months may still be arriving
            zeroed += 1
        if n_ is None or not d_:
            unmatched += 1
        row = dict(zip(req["dimensions"], key))
        row.update({num: n_, den: d_, ratio["field"]: round(n_ / d_, 2) if n_ is not None and d_ else None})
        rows.append(row)
    step("S3 stitch", "pass", "%d rows; the ratio is blank, not zero, in %d with no %s rows as of the cutoff (they may not have arrived)"
         " and %d with no %s" % (len(rows), zeroed, num, unmatched - zeroed, den),
         "", "join on conformed dimension values")
    out.update(rows=rows, fields=sorted({ratio["field"]} | set(of)),
               holds=sorted({json.dumps(h, sort_keys=True) for r in answers.values() for h in r["holds"]}),
               alternatives=[], served_by={"surface": "stitched", "form": "stitch", "tier": "+".join(r["served_by"]["tier"] for r in answers.values()),
                          "built_at": "+".join(r["served_by"]["built_at"] for r in answers.values()), "keyset": None, "parts": {p: r["served_by"]["surface"] for p, r in answers.items()},
                          "why": "a ratio across kinds: each part on its own cheapest eligible surface", "label": "governed"})
    out["holds"] = [json.loads(h) for h in out["holds"]]
    return stop("answered", cutoff_for_receipt=cutoff_receipt, def_at_for_receipt=def_at)


def _readable_field(conn, name, audience, def_at=None):
    sens = (field(conn, name, def_at=def_at) or {}).get("sensitivity")
    return sens is not None and AUDIENCE[sens] <= AUDIENCE[audience]


# ---------------------------------------------------------------- profile and synthetic preview

def profile(conn, audience="internal", top=12):
    """Universe characteristics for an interface, computed once from the tall store (current, approved rows): per field
    its row count, distinct count, held count and either value frequencies (dimensions, after the field's transform) or
    numeric spread (measures); plus co-occurrence counts for pairs of fact-kind dimensions. Fields the audience can't
    read are left out, not blurred. Dimension tables are small, so frequencies are exact."""
    out = {"fields": {}, "pairs": {}, "audience": audience, "data_revision": data_revision(conn)}
    fields = [f for f in _rows(conn, "SELECT * FROM sem_fields WHERE approval = 'approved'")
              if f["sensitivity"] and AUDIENCE[f["sensitivity"]] <= AUDIENCE[audience]]
    full = {f["field"]: (field(conn, f["field"]) if f["transform"] == "parent" else f) for f in fields}
    tf = lambda f, col="value": transform_sql(full.get(f["field"], f), col)
    for f in fields:
        base = "FROM current WHERE entity LIKE '%s:%%' AND attr = '%s' AND approval = 'approved'" % (f["entity_kind"], f["source_attr"])
        n, nd = conn.execute("SELECT COUNT(*), COUNT(DISTINCT %s) %s" % (tf(f), base)).fetchone()
        held = conn.execute("SELECT COUNT(*) FROM holds WHERE attr = ? AND released_at IS NULL", (f["source_attr"],)).fetchone()[0]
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
            p["values"] = [{"value": v, "count": c, "share": round(c / n, 3) if n else 0} for v, c in freq]
        out["fields"][f["field"]] = p
    dims = [f for f in fields if f["role"] == "dimension" and f["entity_kind"] == fields[0]["entity_kind"]]
    for i, a in enumerate(dims):
        for b in dims[i + 1:]:
            if a["entity_kind"] != b["entity_kind"]:
                continue
            rows = conn.execute(
                "SELECT %s, %s, COUNT(*) FROM current x JOIN current y ON y.entity = x.entity AND y.attr = '%s' AND y.approval='approved'"
                " WHERE x.entity LIKE '%s:%%' AND x.attr = '%s' AND x.approval='approved' GROUP BY 1, 2 ORDER BY 3 DESC LIMIT %d"
                % (tf(a, "x.value"), tf(b, "y.value"),
                   b["source_attr"], a["entity_kind"], a["source_attr"], top * 3)).fetchall()
            out["pairs"]["%s|%s" % (a["field"], b["field"])] = [{"a": r[0], "b": r[1], "count": r[2]} for r in rows]
    return out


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
    dims = list(dict.fromkeys(_resolve(conn, d)[0] for d in req.get("dimensions", [])))
    meas = list(dict.fromkeys(_resolve(conn, m)[0] for m in req.get("measures", [])))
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

_AGG = re.compile(r"^\s*(sum|count_distinct|avg|mean|ratio)\s*\((.*)\)\s*$", re.S)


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
    pid = "proposal:" + _next("p")
    admit_rows(conn, _next("proposal"), [(pid, "subject", subject), (pid, "proposed_attr", attr), (pid, "proposed_value", value),
                                         (pid, "proposed_by", proposed_by)], at, policy={"name": "proposals-v1", "auto_approve": ()})
    return pid


def accept_proposal(conn, pid, decided_by, at):
    """A person's decision on the desk: apply the proposed change through the gate and approve the proposal record."""
    p = _rows(conn, "SELECT * FROM sem_proposals WHERE entity = ?", (pid,))[0]
    decision = _next("decision")
    k.approve(conn, pid, decided_by, decision, at)
    admit_rows(conn, _next("accepted"), [(p["subject"], p["proposed_attr"], p["proposed_value"])], at, source=decision)
    return decision


# ---------------------------------------------------------------- pages and export

def field_page(conn, name):
    """A generated wiki page for one field: meaning, use, pairings, caveats, where it's served, history counts."""
    f = field(conn, name)
    badge = "" if f["approval"] == "approved" else " **[%s]**" % f["approval"]
    lines = ["# %s%s" % (f["label"] or name, badge), "", f["meaning"] or "_no meaning recorded_", "",
             "| Property | Value |", "|---|---|"]
    for key in ("role", "datatype", "unit", "grain", "period_anchor", "aggregation", "additivity", "role_play", "sensitivity",
                "source_family", "owner", "origin", "usage_count", "hold_count"):
        if f.get(key) not in (None, ""):
            lines.append("| %s | %s |" % (key.replace("_", " "), f[key]))
    paths = [r["path"] for r in _rows(conn, "SELECT path FROM sem_display_paths WHERE field = ?", (name,))]
    if paths:
        lines += ["", "**Folders:** " + "; ".join(paths)]
    for kind, title in (("how_to_use", "How to use it"), ("caveat", "Caveats"), ("breaks", "What breaks"), ("demo", "Demos and templates")):
        notes = _rows(conn, "SELECT * FROM sem_context WHERE subject = ? AND kind = ?", ("field:" + name, kind))
        if notes:
            lines += ["", "## " + title, ""] + ["- %s%s%s" % (n["text"], " ([link](%s))" % n["link"] if n["link"] else "",
                                                             "" if n["approval"] == "approved" else " **[proposed]**") for n in notes]
    pairs = _rows(conn, "SELECT * FROM sem_pairings WHERE from_field = ? OR to_field = ?", (name, name))
    if pairs:
        lines += ["", "## Use it with, and not with", ""] + ["- %s **%s** %s: %s" % (p["from_field"], p["kind"], p["to_field"], p["reason"]) for p in pairs]
    vals = _rows(conn, "SELECT * FROM sem_dimvals WHERE dim_field = ? ORDER BY dim_value", (name,))
    if vals:
        lines += ["", "## Values", ""] + ["- `%s`: %s" % (v["dim_value"], v["value_meaning"]) for v in vals]
    served = [s["entity"] for s in _rows(conn, "SELECT * FROM sem_surfaces") if s["covers"] == "*" or f["source_attr"] in
              (s["covers"] or "").split("|") or name in (s["covers"] or "").split("|")]
    lines += ["", "**Where it's served:** " + ", ".join(served)]
    return "\n".join(lines) + "\n"


def export_model(conn, known_at, sample_requests=()):
    """Everything an interface needs, as one JSON-ready dict generated from the store."""
    return {
        "generated_from": {"data_revision": data_revision(conn), "known_at": known_at,
                           "note": "Generated by kernel/semantic_layer.py v0.1 (draft). Never edit by hand."},
        "fields": _rows(conn, "SELECT * FROM sem_fields ORDER BY field"),
        "display_paths": _rows(conn, "SELECT * FROM sem_display_paths ORDER BY path, field"),
        "context": _rows(conn, "SELECT * FROM sem_context ORDER BY subject, kind"),
        "pairings": _rows(conn, "SELECT * FROM sem_pairings ORDER BY from_field"),
        "relationships": _rows(conn, "SELECT * FROM sem_relationships ORDER BY edge"),
        "dimension_values": _rows(conn, "SELECT * FROM sem_dimvals ORDER BY dim_field, dim_value"),
        "surfaces": _rows(conn, "SELECT * FROM sem_surfaces ORDER BY tier"),
        "proposals": _rows(conn, "SELECT * FROM sem_proposals"),
        "hold_counts": hold_counts(conn, known_at),
        "profile": profile(conn, "internal"),
        "model_graph": model_graph(conn),
        "operators": {"aggregations": ["sum", "count_distinct"], "combinators": ["ratio"], "refused": ["avg", "mean"],
                      "transforms": sorted(TRANSFORMS) + ["parent"], "filters": ["equals"]},
        "sample_plans": [plan(conn, r, record=False) for r in sample_requests],
        "keyset_grammar": "has(a) lacks(a) held(a) a=v a!=v a<v a<=v a>v a>=v a in (x|y) origin(a)=o approval(a)=p anyattr(key=value); and, or, not, ( )",
    }


def to_json(obj):
    return json.dumps(obj, indent=1, default=str)
