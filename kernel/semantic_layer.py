# SPDX-License-Identifier: Apache-2.0
# DERPYbase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
"""semantic_layer v0.1 (DRAFT): a minimal output-side semantic layer on the reference kernel.

Design: docs/12-the-semantic-layer.md. Status: proposed; written and run by the steward only; not reviewed.

What it is: the smallest working version of the "second middle" on the output side.
  * The semantic model is ordinary store rows, admitted through the kernel's gate: `field:` entities carry
    local.sem.* rows (role, label, aggregation, additivity, sensitivity, ...); `note:` entities carry per-field and
    per-dimension-value context (how to use, caveats, what breaks, demos); `dimval:` entities describe code values;
    `folder:` entities give nested display paths; pairings (use_with, needs, avoid_with) and joins are `edge:` rows.
    Core meaning (meaning, type, unit, grain, period_anchor, owner) stays on the core `term:` rows (C8).
  * Surfaces: the same facts in several physical shapes (tall store, tall copies per entity kind, a transposed
    wide view, a materialised wide table, a rollup, and intake for exploration only), each with a coverage contract
    stored as rows on a `surface:` entity.
  * plan(): the output gate. Joints Q1-Q9 (resolve, admit, bind time, path, pairings, filter, choose surface,
    compile and run, receipt). Meaning, holds and audience are settled before a surface is chosen, so the planner can
    change HOW a question is answered, never WHAT the answer is. Every plan writes a kernel receipt.
  * compile_formula(): a tiny typed-operator vocabulary with grain, unit and additivity checks.
  * propose() / accept_proposal(): edits from an interface come home as proposed rows on `proposal:` entities; the
    approved value stays current until a decision accepts the change.

Limits (stated, not hidden): one fact kind joined to dimension kinds by single-hop many-to-one edges; equality
filters only; no multi-fact stitch queries; no small-count suppression; integrity level 'exact' only; SQLite only.
"""
import json
import re

import derpybase_mini as k

P = "local.sem."
SEM_TERMS = {
    # attr: (meaning, type, allowed)
    "role": ("semantic role of a field", "code", "dimension|attribute|measure|filter"),
    "label": ("label shown to people for a field, folder or value", "text", None),
    "entity_kind": ("entity kind (key prefix) whose rows a field reads", "text", None),
    "source_attr": ("store attribute a field reads", "text", None),
    "transform": ("typed transform applied to source_attr for a dimension", "code", "none|month|year|left3"),
    "aggregation": ("how a measure aggregates source_attr", "code", "sum|count_distinct"),
    "additivity": ("how a measure adds up across dimensions", "code", "additive|semi_additive|non_additive"),
    "hierarchy_parent": ("field this field rolls up to when shown as a tree (each child value has one parent value)", "text", None),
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
    "join_from": ("attribute on the from-kind holding the key of the to-kind", "text", None),
    "cardinality": ("cardinality of a join edge, from side to to side", "code", "many_to_one|one_to_one|one_to_many|many_to_many"),
    "tier": ("surface tier", "code", "S0|S1|S2|S3|S4|X"),
    "form": ("physical form of a surface", "code", "tall|tall_partitioned|wide_view|materialized|star|rollup|intake"),
    "sql_object": ("SQLite table or view behind a surface", "text", None),
    "covers": ("pipe-separated attributes (or fields, for a rollup) a surface can answer", "text", None),
    "covers_kinds": ("pipe-separated entity kinds a surface holds", "text", None),
    "built_at": ("data revision a surface was built from, or 'live'", "text", None),
    "clocks": ("which clocks a surface can answer", "code", "both|current"),
    "approval_filter": ("which rows a surface holds", "code", "approved|approved_and_proposed|unvalidated"),
    "keeps_holds": ("whether held facts stay visible in a surface", "code", "yes|no"),
    "audience": ("widest audience a surface was built for", "code", "public|internal|restricted"),
    "assumes": ("pipe-separated kind.attr pairs the surface assumes have one value per entity", "text", None),
    "witness": ("last equivalence witness against S0", "code", "proposed|passed|failed"),
    "witness_of": ("the build a witness verdict belongs to: built_at|applicable request count", "text", None),
    "star_anchor": ("the fact attribute whose date chose each fact row's dimension row when the star was built", "text", None),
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
COST = {"rollup": 1, "star": 2, "materialized": 3, "wide_view": 4, "tall_partitioned": 5, "tall": 6, "intake": 9}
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
            "  FROM current WHERE entity LIKE '%s%%' GROUP BY entity" % (cols, extra, prefix))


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
  SELECT substr(f.entity, 7) AS field, f.label, f.role, f.entity_kind, f.source_attr, f.transform, f.aggregation,
    f.additivity, f.role_play, f.sensitivity, f.source_family, f.hierarchy_parent,
    CASE WHEN f.hierarchy_parent IS NOT NULL OR EXISTS (SELECT 1 FROM current c WHERE c.entity LIKE 'field:%%'
      AND c.attr = '%shierarchy_parent' AND c.value = substr(f.entity, 7)) THEN 1 ELSE 0 END AS hierarchy_capable,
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
                         "role_play", "sensitivity", "source_family", "hierarchy_parent")),
       _pivot("note:", ("subject", "note_kind", "note_text", "note_link")),
       _pivot("dimval:", ("dim_field", "dim_value", "label", "value_meaning")),
       _pivot("surface:", ("tier", "form", "sql_object", "covers", "covers_kinds", "built_at", "clocks",
                           "approval_filter", "keeps_holds", "audience", "assumes", "witness", "star_anchor", "witness_of")),
       _pivot("proposal:", ("subject", "proposed_attr", "proposed_value", "proposed_by")),
       P, P, P, P, P, P, len(P) + 1, P, P, P, P)


# ---------------------------------------------------------------- reading

def _rows(conn, sql, args=()):
    cur = conn.execute(sql, args)
    names = [d[0] for d in cur.description]
    return [dict(zip(names, r)) for r in cur.fetchall()]


def data_revision(conn, known_at=None):
    """The store revision that answers can depend on: the newest data or definition row learned by known_at.
    Bookkeeping entities (surfaces, notes, folders, value pages, proposals) don't count."""
    q = "SELECT IFNULL(MAX(stmt_id), 0) FROM store WHERE " + " AND ".join("entity NOT LIKE '%s%%'" % p for p in NON_DATA)
    args = ()
    if known_at:
        q += " AND learned_at <= ?"
        args = (known_at,)
    return conn.execute(q, args).fetchone()[0]


def hold_counts(conn, known_at, valid_on=None, kinds=None):
    """Open holds per attribute as known at `known_at` (and, if given, for facts valid on `valid_on`), limited to the
    entity kinds a question reads when `kinds` is given."""
    q = ("SELECT attr, code, COUNT(*) AS n FROM holds WHERE held_at <= ? AND (released_at IS NULL OR released_at > ?)")
    args = [known_at, known_at]
    if kinds:
        q += " AND (" + " OR ".join("entity LIKE ?" for _ in kinds) + ")"
        args += [kk + ":%" for kk in sorted(kinds)]
    if valid_on:
        q += " AND (valid_from IS NULL OR valid_from <= ?) AND (valid_to IS NULL OR valid_to > ?)"
        args += [valid_on, valid_on]
    return _rows(conn, q + " GROUP BY attr, code ORDER BY attr, code", args)


def field(conn, name):
    r = _rows(conn, "SELECT * FROM sem_fields WHERE field = ?", (name,))
    return r[0] if r else None


# ---------------------------------------------------------------- surfaces

def _kind_attrs(conn, kind):
    return [r[0] for r in conn.execute("SELECT DISTINCT attr FROM current WHERE entity LIKE ? ORDER BY attr", (kind + ":%",))]


def build_surfaces(conn, fact_kind, dim_kind, rollup, learned_at, audience="internal"):
    """Generate the physical surfaces and register their coverage contracts (as proposed: a witness must pass first).
    rollup: (name, measure_field, [dimension fields])."""
    rev = data_revision(conn)
    fa, da = _kind_attrs(conn, fact_kind), _kind_attrs(conn, dim_kind)
    for kind in (fact_kind, dim_kind):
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
        ("surface:tall", "S0", "tall", "store", "*", "*", "live", "both", "approved", "yes", "restricted", "", "passed"),
        ("surface:tall_by_kind", "S1", "tall_partitioned", "sx_tall_%s|sx_tall_%s" % (fact_kind, dim_kind), "|".join(fa + da),
         both, str(rev), "both", "approved", "yes", audience, "", "proposed"),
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


def set_witness(conn, surface, result, learned_at, built_at=None, applicable=0):
    """Record a verdict bound to the build it checked (Codex 928): a rebuilt surface's old verdict no longer counts."""
    rows = [(surface, "witness", result)]
    if built_at is not None:
        rows.append((surface, "witness_of", "%s|%d" % (built_at, applicable)))
    admit_rows(conn, _next("witness"), rows, learned_at, origin="observed", source="witness")


def witness(conn, surface, requests, learned_at):
    """Equivalence witness: each request answered on S0 and forced onto `surface` must match on rows and holds.
    Records passed or failed on the surface's contract, and returns the mismatches."""
    bad, applicable = [], 0
    for req in requests:
        a = plan(conn, dict(req, force_surface="surface:tall"), record=False)
        b = plan(conn, dict(req, force_surface=surface), record=False, _witness=True)
        if b["status"] == "refused: no eligible surface":
            continue   # outside this surface's coverage contract: not evidence either way
        applicable += 1
        if (a["status"], a.get("rows"), a.get("holds")) != (b["status"], b.get("rows"), b.get("holds")):
            bad.append({"request": req, "s0": a.get("rows"), "surface": b.get("rows") or b["status"]})
    built = _rows(conn, "SELECT built_at FROM sem_surfaces WHERE entity = ?", (surface,))[0]["built_at"]
    verdict = "failed" if bad else ("passed" if applicable >= MIN_WITNESS else "proposed")
    set_witness(conn, surface, verdict, learned_at, built_at=built, applicable=applicable)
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


def _eligible(conn, s, req, fields, rev_k, rev_now, need_attrs):
    """Why a surface can or can't answer this request, from its coverage contract alone (computed, never declared)."""
    if s["approval"] != "approved":
        return "contract not approved"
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
    snapshot_of_cutoff = s["built_at"] != "live" and rev_k == int(s["built_at"])
    broken = None if snapshot_of_cutoff else _assumption_broken(conn, s["assumes"])
    if broken:
        return "shape changed: " + broken
    covers = set((s["covers"] or "").split("|"))
    if s["form"] == "star" and any(f["entity_kind"] != fields[req["measures"][0]]["entity_kind"] for f in fields.values()):
        anchor = fields[req["measures"][0]]["period_anchor"]
        if s.get("star_anchor") != anchor:
            return "star picked each dimension row on %s; this measure is dated by %s" % (s.get("star_anchor"), anchor)
    if s["form"] == "rollup" and req.get("_keyset"):
        return "a rollup has no keys, so a key set can't filter it"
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


def _resolve(conn, name):
    """Q1: a name, label or role-playing group to one field; several matches are held, never guessed."""
    if field(conn, name):
        return [name]
    hits = [r["field"] for r in _rows(conn, "SELECT field FROM sem_fields WHERE lower(label) = lower(?) OR lower(role_play) = lower(?)",
                                      (name, name))]
    return hits


def plan(conn, req, record=True, _witness=False, _gate_only=False, _allow_proposed=False):
    """The output gate. req: measures, dimensions, filters {field: value}, known_at, audience, and optionally preview,
    explore, force_surface. Returns a JSON-ready dict with steps, served_by, alternatives, rows, holds and receipt."""
    req = dict(req)
    req.setdefault("dimensions", [])
    req.setdefault("filters", {})
    req.setdefault("audience", "internal")
    known_at = req.get("known_at") or "9999-12-31T23:59:59Z"
    steps = []
    req.pop("witnessing", None)
    req.pop("_witness", None)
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

    def stop(status):
        out["status"] = status
        return _finish(conn, out, record)

    # Q1 resolve
    resolved, notes = {}, []
    def readable(n):
        sens = (field(conn, n) or {}).get("sensitivity")
        return sens is None or AUDIENCE[sens] <= AUDIENCE[req["audience"]]   # None is refused at Q1b, by name

    for name in req["measures"] + req["dimensions"] + list(req["filters"]):
        allh = _resolve(conn, name)
        hits = [h for h in allh if readable(h)]   # Codex 928: never describe a field the audience can't read
        if allh and not hits:
            step("Q1 resolve", "refused", "'%s' is not readable by '%s'" % (name, req["audience"]), "sem_fields", "audience before diagnostics")
            return stop("refused: audience")
        if len(hits) != 1:
            step("Q1 resolve", "held" if hits else "refused",
                 "'%s' matches %s" % (name, " and ".join(hits) if hits else "no field"), "sem_fields", "one name, one field (C8)")
            out["choices"] = hits
            return stop("held: ambiguous name" if hits else "refused: unknown name")
        resolved[name] = hits[0]
    req["measures"] = [resolved[m] for m in req["measures"]]
    req["dimensions"] = [resolved[d] for d in req["dimensions"]]
    req["filters"] = {resolved[f]: v for f, v in req["filters"].items()}
    fields = {n: field(conn, n) for n in req["measures"] + req["dimensions"] + list(req["filters"])}
    out["fields"] = sorted(fields)
    step("Q1 resolve", "pass", ", ".join(sorted(fields)), "sem_fields", "one name, one field (C8)")
    # Q1b audience: before Q2 to Q5 say anything about definitions, paths or pairings (Codex 928)
    for n, f in fields.items():
        if f["sensitivity"] is None:
            step("Q1b audience", "refused", "%s has no sensitivity: deny by default" % n, "sem_fields", "spec 4.3")
            return stop("refused: unresolved sensitivity")
    step("Q1b audience", "pass", "every field readable by '%s'" % req["audience"], "sem_fields", "audience before diagnostics")
    # Q2 admit
    for n, f in fields.items():
        if f["approval"] != "approved" and not _allow_proposed:
            step("Q2 admit", "refused", "%s is %s; only a labelled synthetic preview may use it" % (n, f["approval"]), "sem_fields", "approved meaning")
            return stop("refused: unapproved definition")
        if not f["meaning"]:
            step("Q2 admit", "refused", "%s has no meaning" % n, "dictionary", "approved meaning")
            return stop("refused: no meaning")
        if f["role"] == "measure" and not (f["grain"] and f["period_anchor"] and f["additivity"]):
            step("Q2 admit", "refused", "measure %s needs grain, period anchor and additivity" % n, "dictionary", "spec 5")
            return stop("refused: incomplete measure")
        if f["role"] != "measure" and n in req["measures"]:
            step("Q2 admit", "refused", "%s is a %s, not a measure" % (n, f["role"]), "sem_fields", "role")
            return stop("refused: not a measure")
    shape = req.get("shape", "table")
    if shape in ("tree", "flow"):
        m = fields[req["measures"][0]]
        if len(req["measures"]) != 1 or m["additivity"] != "additive":
            step("Q2 admit", "refused", "a %s needs one additive measure, because its widths must add up; %s is %s"
                 % (shape, m["field"], m["additivity"]), "sem_fields", "additivity")
            return stop("refused: %s needs an additive measure" % shape)
        if len(req["dimensions"]) < 2:
            step("Q2 admit", "refused", "a %s needs at least two dimensions" % shape, "", "shape")
            return stop("refused: too few dimensions for %s" % shape)
        if shape == "tree":
            for parent, child in zip(req["dimensions"], req["dimensions"][1:]):
                if fields[child]["hierarchy_parent"] != parent:
                    step("Q2 admit", "refused", "%s doesn't roll up to %s (no hierarchy_parent row)" % (child, parent), "sem_fields", "hierarchy")
                    return stop("refused: not a hierarchy")
    step("Q2 admit", "pass" if not _allow_proposed else "preview", "definitions complete and %s" %
         ("approved" if not _allow_proposed else "possibly proposed (synthetic preview only)"), "sem_fields, dictionary", "C3, spec 4.3")
    # Q3 bind time
    rev_k, rev_now = data_revision(conn, known_at), data_revision(conn)
    step("Q3 bind time", "pass", "known at %s = data revision %d (now %d)" % (known_at, rev_k, rev_now), "store", "two clocks")
    # Q4 path
    kinds = {f["entity_kind"] for f in fields.values()}
    fact = fields[req["measures"][0]]["entity_kind"]
    if req.get("keyset"):
        kinds.add(req["keyset"]["kind"])   # a key set on another kind needs the same single, non-fanning path
    joins = {}
    for kind in kinds - {fact}:
        e = _rows(conn, "SELECT * FROM sem_edges WHERE kind = ? AND from_entity = ? AND to_entity = ? AND approval = 'approved'",
                  (P + "joins", "kind:" + fact, "kind:" + kind))
        if len(e) != 1:
            step("Q4 path", "refused", "%d approved paths from %s to %s" % (len(e), fact, kind), "sem_edges", "exactly one path")
            return stop("refused: no single join path")
        if e[0]["cardinality"] not in ("many_to_one", "one_to_one"):
            step("Q4 path", "refused", "%s to %s is %s: it would fan out the measure" % (fact, kind, e[0]["cardinality"]),
                 "sem_edges", "fan and chasm traps")
            return stop("refused: fan-out")
        joins[kind] = e[0]["join_from"]
    step("Q4 path", "pass", "; ".join("%s -> %s on %s (many_to_one)" % (fact, kk, v) for kk, v in joins.items()) or "one entity kind",
         "sem_edges", "fan and chasm traps")
    # Q5 pairings
    names = set(fields)
    for p in _rows(conn, "SELECT * FROM sem_pairings WHERE approval = 'approved'"):
        if p["kind"] == "avoid_with" and p["from_field"] in names and p["to_field"] in names:
            step("Q5 pairings", "refused", "%s avoid_with %s: %s" % (p["from_field"], p["to_field"], p["reason"]),
                 "sem_pairings", "the field page's rule")
            out["refusal_reason"] = p["reason"]
            return stop("refused: pairing")
        if p["kind"] == "needs" and p["from_field"] in names and p["to_field"] not in names:
            step("Q5 pairings", "refused", "%s needs %s: %s" % (p["from_field"], p["to_field"], p["reason"]), "sem_pairings",
                 "the field page's rule")
            return stop("refused: pairing")
    step("Q5 pairings", "pass", "no avoid_with or unmet needs", "sem_pairings", "the field page's rule")
    # Q5b key set: a Boolean filter evaluated on the tall side, carried into whichever surface answers
    if req.get("keyset"):
        ks = keyset(conn, req["keyset"]["expr"], req["keyset"]["kind"], known_at=known_at, audience=req["audience"],
                    valid_on=req["keyset"].get("valid_on"))
        if ks["status"] != "ok":
            step("Q5b key set", "refused", ks["status"], "store", "Boolean key filter")
            return stop("refused: key set (%s)" % ks["status"])
        kind = req["keyset"]["kind"]
        if ks.get("exploration") and not req.get("explore"):
            step("Q5b key set", "refused", "the key set reads proposed provenance: exploration only", "store", "governed universe")
            return stop("refused: key set is exploration only")
        req["_keyset"] = {"kind": kind, "table": ks["table"], "via": None if kind == fact else joins[kind]}
        out["keyset"] = {k2: ks[k2] for k2 in ("kind", "expr", "count", "of", "atoms", "attrs")}
        out["keyset"]["applied_as"] = "keyset semi-join on %s" % ("the fact key" if kind == fact else joins[kind])
        step("Q5b key set", "pass", "%d %s keys match %s" % (ks["count"], kind, ks["expr"]), "store (tall)", "Boolean key filter")
    # Q6 filter: settled at Q1b, before any field was described, path drawn or key counted
    step("Q6 filter", "pass", "every field readable by '%s' (checked at Q1b)" % req["audience"], "sem_fields", "audience before surface")
    if _gate_only:
        return stop("gate passed (no surface chosen, nothing read)")
    # Q7 choose surface
    need_attrs = {f["source_attr"] for f in fields.values()} | set(joins.values()) | {fields[req["measures"][0]]["period_anchor"]}
    alts = []
    for s in _rows(conn, "SELECT * FROM sem_surfaces"):
        why = _eligible(conn, s, req, fields, rev_k, rev_now, need_attrs)
        alts.append({"surface": s["entity"], "tier": s["tier"], "form": s["form"], "eligible": why is None,
                     "reason": why or "eligible", "cost": COST[s["form"]]})
    forced = req.get("force_surface")
    pool = [a for a in alts if a["eligible"] and (not forced or a["surface"] == forced)]
    if not pool:
        step("Q7 choose surface", "refused", "no eligible surface" + (" (forced %s)" % forced if forced else ""), "sem_surfaces", "coverage")
        out["alternatives"] = alts
        return stop("refused: no eligible surface")
    best = min(pool, key=lambda a: a["cost"])
    s = _rows(conn, "SELECT * FROM sem_surfaces WHERE entity = ?", (best["surface"],))[0]
    out["served_by"] = {"surface": s["entity"], "tier": s["tier"], "form": s["form"], "built_at": s["built_at"],
                        "keyset": out["keyset"]["applied_as"] if req.get("_keyset") else None,
                        "why": "cheapest eligible surface" + (" (forced)" if forced else ""),
                        "label": "exploration (unvalidated)" if s["form"] == "intake" else "governed"}
    out["alternatives"] = [a for a in alts if a["surface"] != s["entity"]]
    step("Q7 choose surface", "pass", "%s (%s)" % (s["entity"], s["form"]), "sem_surfaces", "coverage contract, computed")
    # Q8 compile and run
    sql, args = _compile(conn, s, req, fields, joins, known_at)
    cur = conn.execute(sql, args)
    names_out = [d[0] for d in cur.description]
    rows = []
    for r in cur.fetchall():
        d = dict(zip(names_out, r))
        for m in req["measures"]:
            if fields[m]["aggregation"] == "sum" and d[m] is not None:
                d[m] = round(d[m] / 100.0, 2)
        rows.append(d)
    out["rows"], out["sql"] = rows, sql
    if shape in ("tree", "flow"):
        out["graph"] = _graph(rows, req["dimensions"], req["measures"][0], shape)
        if out["graph"].get("conflicts"):
            step("Q8 compile and run", "held", "tree conflicts: %s" % out["graph"]["conflicts"][:3], "", "each child has one parent")
            return stop("held: hierarchy conflict")
    step("Q8 compile and run", "pass", "%d rows from %s" % (len(rows), s["sql_object"]), s["sql_object"], "typed operators only")
    hc = [h for h in hold_counts(conn, known_at, kinds=kinds) if h["attr"] in {f["source_attr"] for f in fields.values()}]
    out["holds"] = hc
    out["holds_scope"] = ("open holds on %s for the fields asked, as known at the cutoff; not yet narrowed to filters, key sets "
                          "or validity windows, so treat the held slice as possibly wider than this question" % ", ".join(sorted(kinds)))
    caveats = _rows(conn, "SELECT subject, kind, text FROM sem_context WHERE approval='approved' AND kind IN ('caveat','breaks')"
                          " AND subject IN (%s)" % ",".join("?" * len(fields)), ["field:" + n for n in fields])
    out["caveats"] = caveats
    return stop("answered")


def _graph(rows, dims, measure, shape):
    """Nodes and weighted edges from the same governed rows: a flow (Sankey) links each dimension to the next; a tree
    also checks each child value has exactly one parent value."""
    nodes, edges, parents = {}, {}, {}
    for r in rows:
        w = r[measure] or 0
        for i, d in enumerate(dims):
            nid = "%s=%s" % (d, r[d])
            n = nodes.setdefault(nid, {"id": nid, "field": d, "value": r[d], "level": i, "weight": 0})
            n["weight"] = round(n["weight"] + w, 2)
            if i:
                pid = "%s=%s" % (dims[i - 1], r[dims[i - 1]])
                e = edges.setdefault((pid, nid), {"source": pid, "target": nid, "weight": 0})
                e["weight"] = round(e["weight"] + w, 2)
                parents.setdefault(nid, set()).add(pid)
    out = {"shape": shape, "nodes": list(nodes.values()), "edges": list(edges.values())}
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


def _versions(conn, known_at, audience):
    kat = known_at or "9999-12-31T23:59:59Z"
    return {"data_cutoff": known_at or "now", "data_revision": data_revision(conn, kat), "definition_revision": definition_revision(conn),
            "definitions_read": "current (draft limit)", "holds_as_of": known_at or "now", "audience": audience}


def definition_revision(conn):
    """The newest dictionary or semantic-model row (definitions are read as current: a stated draft limit)."""
    return conn.execute("SELECT IFNULL(MAX(stmt_id), 0) FROM store WHERE entity LIKE 'term:%' OR entity LIKE 'field:%'"
                        " OR entity LIKE 'edge:%' OR entity LIKE 'note:%' OR entity LIKE 'surface:%'").fetchone()[0]


def _finish(conn, out, record):
    j = Joints(conn, "query", record)
    j.steps = out["steps"]
    j.finish(out, out["status"], _versions(conn, out["request"].get("known_at"), out["request"].get("audience", "internal")))
    if record:
        conn.executemany("INSERT INTO sem_usage VALUES (?,?)", [(out["receipt"], f) for f in out.get("fields", [])])
    return out


def _dim_expr(f, raw, entity_expr, elsewhere=None):
    """A dimension's value with the same labels on every surface: '(conflict)' when two values are valid on the anchor
    date, '(held)' when the value is held, '(none on anchor date)' when the entity has the attribute only at other
    times, and '(not recorded)' otherwise. Nothing is guessed."""
    t = f["transform"] or "none"
    e = {"none": raw, "month": "substr(%s,1,7)" % raw, "year": "substr(%s,1,4)" % raw, "left3": "substr(%s,1,3)" % raw}[t]
    if raw.startswith("(CASE WHEN"):
        e = raw if t == "none" else e
    other = " WHEN EXISTS (%s) THEN '(none on anchor date)'" % elsewhere if elsewhere else ""
    return ("COALESCE(%s, CASE WHEN EXISTS (SELECT 1 FROM holds h WHERE h.entity = %s AND h.attr = '%s' AND h.held_at <= :k"
            " AND (h.released_at IS NULL OR h.released_at > :k)) THEN '(held)'%s ELSE '(not recorded)' END)" % (e, entity_expr, f["source_attr"], other))


def _compile(conn, s, req, fields, joins, known_at):
    """Q8: SQL for one surface. Every form produces the same columns and the same labels for held and missing values."""
    args = {"k": known_at}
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
    if s["form"] in ("tall", "tall_partitioned", "intake"):
        if s["form"] == "intake":
            base = "(SELECT entity, attr, value, valid_from, valid_to FROM intake)"
            fbase = mbase = base
        else:
            asof = "learned_at <= :k AND (superseded_at IS NULL OR superseded_at > :k) AND approval = 'approved'"
            src = s["sql_object"].split("|")
            fbase = "(SELECT * FROM %s WHERE %s)" % ("store" if s["form"] == "tall" else src[0], asof)
            mbase = "(SELECT * FROM %s WHERE %s)" % ("store" if s["form"] == "tall" else src[1], asof)
        frm = "(SELECT DISTINCT entity FROM %s WHERE entity LIKE '%s:%%') f" % (fbase, fact)

        def fcol(a):
            return "(SELECT value FROM %s x WHERE x.entity = f.entity AND x.attr = '%s')" % (fbase, a)

        def kcol(kind, a):
            key, at = fcol(joins[kind]), fcol(anchor_attr)
            cond = ("FROM %s y WHERE y.entity = %s AND y.attr = '%s' AND (y.valid_from IS NULL OR y.valid_from <= %s)"
                    " AND (y.valid_to IS NULL OR %s < y.valid_to)" % (mbase, key, a, at, at))
            val = "(CASE WHEN (SELECT COUNT(*) %s) > 1 THEN '(conflict)' ELSE (SELECT value %s) END)" % (cond, cond)
            return val, "SELECT 1 FROM %s z WHERE z.entity = %s AND z.attr = '%s'" % (mbase, key, a)
        ent_f = "f.entity"
    elif s["form"] == "star":
        ft, mt = s["sql_object"].split("|")
        frm = "%s f" % ft

        def fcol(a):
            return 'f."%s"' % a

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
            return fcol(f["source_attr"]), ent_f, None
        val, elsewhere = kcol(f["entity_kind"], f["source_attr"])
        return val, fcol(joins[f["entity_kind"]]), elsewhere

    inner = []
    for d in dims:
        raw, ent, other = col(d)
        inner.append('%s AS "%s"' % (_dim_expr(fields[d], raw, ent, other), d))
    for i, (fn, v) in enumerate(req["filters"].items()):
        raw, ent, other = col(fn)
        inner.append('%s AS "_f%d"' % (_dim_expr(fields[fn], raw, ent, other), i))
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
        inner.append('%s AS "_key"' % (ent_f if kk["via"] is None else fcol(kk["via"])))
        where.append('"_key" IN (SELECT entity FROM %s)' % kk["table"])
    sql = "SELECT %s FROM (SELECT %s FROM %s) q%s%s ORDER BY %s" % (
        ", ".join(outer), ", ".join(inner), frm, " WHERE " + " AND ".join(where) if where else "",
        " GROUP BY " + ", ".join('"%s"' % d for d in dims) if dims else "", ", ".join('"%s"' % d for d in dims) or "1")
    return sql, args


# ---------------------------------------------------------------- the hybrid: Boolean key sets and a star

_TOK = re.compile(r"\s*(\(|\)|!=|<=|>=|=|<|>|\band\b|\bor\b|\bnot\b|\bin\b|[A-Za-z_][\w.:-]*\s*\((?:[^()]*)\)|[^\s()=<>!]+)")
_ks_seq = {"n": 0}


def _tokens(expr):
    pos, out = 0, []
    while pos < len(expr):
        m = _TOK.match(expr, pos)
        if not m or m.end() == pos:
            raise ValueError("can't read the expression at: %r" % expr[pos:pos + 20])
        out.append(m.group(1).strip())
        pos = m.end()
        while pos < len(expr) and expr[pos].isspace():
            pos += 1
    return out


def keyset(conn, expr, kind, known_at=None, audience="internal", valid_on=None):
    """A Boolean key filter on the tall side: which `kind` keys have, or lack, values or metadata. Atoms:
        has(attr)  lacks(attr)  held(attr)  attr = v  attr != v  attr < v (also <=, >, >=)  attr in (a|b|c)
        origin(attr) = observed|inferred|inherited|supplied   approval(attr) = approved|proposed
        anyattr(metakey=value)   e.g. anyattr(unit=USD): keys with any attribute whose dictionary entry says so
    combined with and, or, not and parentheses. Evaluated as of `known_at` (and on `valid_on`, if given) with set
    operations (INTERSECT, UNION, EXCEPT), so 'lacks' and 'not' are exact on a tall store. Every attribute an atom
    reads must be readable by the audience (deny by default). Returns the key set as a temp table, its count and the
    count for each atom, for an interface to draw."""
    known_at = known_at or "9999-12-31T23:59:59Z"
    asof = "learned_at <= :k AND (superseded_at IS NULL OR superseded_at > :k)"
    if valid_on:
        asof += " AND (valid_from IS NULL OR valid_from <= :v) AND (valid_to IS NULL OR :v < valid_to)"
    base = "(SELECT * FROM store WHERE %s AND approval = 'approved' AND entity LIKE '%s:%%')" % (asof, kind)
    any_base = "(SELECT * FROM store WHERE %s AND entity LIKE '%s:%%')" % (asof, kind)
    every = "SELECT DISTINCT entity FROM %s" % base
    args = {"k": known_at, "v": valid_on}
    attrs, atoms, flags = set(), [], {}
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
        m = re.match(r"^(has|lacks|held|origin|approval|anyattr)\s*\((.*)\)$", tok, re.I)
        if m:
            fn, arg = m.group(1).lower(), m.group(2).strip()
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
            sql = "SELECT DISTINCT entity FROM %s WHERE attr = %s AND value IN (%s)" % (base, param(attr), ", ".join(param(v) for v in vals))
            atoms.append(("%s in (%s)" % (attr, "|".join(vals)), sql))
            return sql
        if op not in ("=", "!=", "<", "<=", ">", ">="):
            raise ValueError("unknown operator %r" % op)
        ph = param(take())
        c, v = typed(attr, ph)
        sql = "SELECT DISTINCT entity FROM %s WHERE attr = %s AND %s %s %s" % (base, param(attr), c, op, v)
        atoms.append(("%s %s %s" % (attr, op, toks[pos["i"] - 1]), sql))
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
    for a in sorted(attrs):   # audience before anything runs: every attribute an atom reads must be readable
        fl = _rows(conn, "SELECT field, sensitivity FROM sem_fields WHERE source_attr = ? AND entity_kind = ?", (a, kind))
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
    return {"status": "ok", "kind": kind, "expr": expr, "count": n, "of": total, "atoms": counts, "attrs": sorted(attrs),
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
    out = j.finish({"kind": entity_kind, "expr": expr, "cutoff": cutoff}, ks["status"], _versions(conn, cutoff, audience))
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
        hits = conn.execute("SELECT dim_sk FROM %s WHERE entity = ? AND (valid_from IS NULL OR valid_from <= ?) AND"
                            " (valid_to IS NULL OR ? < valid_to)" % dt, (key, at, at)).fetchall()
        state = "ok" if len(hits) == 1 else ("conflict" if hits else "none")
        conn.execute("UPDATE %s SET dim_sk = ?, _dim_state = ? WHERE entity = ?" % ft, (hits[0][0] if len(hits) == 1 else None, state, ent))
    rows = [("surface:star", kk, v) for kk, v in (
        ("tier", "S3"), ("form", "star"), ("sql_object", "%s|%s" % (ft, dt)), ("covers", "|".join(fa + da)),
        ("covers_kinds", "%s|%s" % (fact_kind, dim_kind)), ("built_at", str(rev)), ("clocks", "current"),
        ("approval_filter", "approved"), ("keeps_holds", "yes"), ("audience", audience),
        ("assumes", "%s.*|%s.~spans" % (fact_kind, dim_kind)), ("star_anchor", anchor_attr), ("witness", "proposed"))]
    admit_rows(conn, _next("star"), rows, learned_at, origin="observed", source="star-generator")
    return rev


# ---------------------------------------------------------------- profile and synthetic preview

def profile(conn, audience="internal", top=12):
    """Universe characteristics for an interface, computed once from the tall store (current, approved rows): per field
    its row count, distinct count, held count and either value frequencies (dimensions, after the field's transform) or
    numeric spread (measures); plus co-occurrence counts for pairs of fact-kind dimensions. Fields the audience can't
    read are left out, not blurred. Dimension tables are small, so frequencies are exact."""
    out = {"fields": {}, "pairs": {}, "audience": audience, "data_revision": data_revision(conn)}
    fields = [f for f in _rows(conn, "SELECT * FROM sem_fields WHERE approval = 'approved'")
              if f["sensitivity"] and AUDIENCE[f["sensitivity"]] <= AUDIENCE[audience]]
    tf = {"none": "value", "month": "substr(value,1,7)", "year": "substr(value,1,4)", "left3": "substr(value,1,3)"}
    for f in fields:
        base = "FROM current WHERE entity LIKE '%s:%%' AND attr = '%s' AND approval = 'approved'" % (f["entity_kind"], f["source_attr"])
        n, nd = conn.execute("SELECT COUNT(*), COUNT(DISTINCT %s) %s" % (tf[f["transform"] or "none"], base)).fetchone()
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
                                % (tf[f["transform"] or "none"], base, top)).fetchall()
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
                % (tf[a["transform"] or "none"].replace("value", "x.value"), tf[b["transform"] or "none"].replace("value", "y.value"),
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
    dims, meas = gate["fields"] and [d for d in req.get("dimensions", [])], req["measures"]
    dims = [_resolve(conn, d)[0] for d in dims]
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
                      "transforms": ["none", "month", "year", "left3"], "filters": ["equals"]},
        "sample_plans": [plan(conn, r, record=False) for r in sample_requests],
        "keyset_grammar": "has(a) lacks(a) held(a) a=v a!=v a<v a<=v a>v a>=v a in (x|y) origin(a)=o approval(a)=p anyattr(key=value); and, or, not, ( )",
    }


def to_json(obj):
    return json.dumps(obj, indent=1, default=str)
