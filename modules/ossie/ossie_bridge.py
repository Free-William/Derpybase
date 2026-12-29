# SPDX-License-Identifier: Apache-2.0
# DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
"""ossie_bridge v0.1 (DRAFT): DERPYBase's semantic layer to and from Apache Ossie (incubating), the open semantic model
standard that was Open Semantic Interchange (OSI). Spec 18.8: other semantic models are emitters with loss contracts.

Status: proposed. Written and run by one Claude session in a cloud container; not reviewed.

Two directions, one rule: our spec doesn't bend to fit theirs.

  EXPORT  export(conn, known_at, audience) -> (doc, receipt)
    * The tall table (S0) goes over as an ordinary Ossie dataset, `tall`: one row per approved fact, with its entity,
      kind, attribute, value, validity span, origin and source. Attribute filtering is native Ossie:
      SUM(CAST(source.value AS DECIMAL)) FILTER (WHERE attr = 'paid_delta' AND kind = 'hwclm').
    * Every other dataset is a surface the store already generated and witnessed from that same tall table (the star's
      fact and dated dimension, the snowflake's undated kinds, the entity-month time series), or a generated view of an
      undated kind. A dated kind with no witnessed star doesn't travel as its own dataset (the receipt says why); its
      rows still travel in `tall`.
    * Open holds go over as a `holds` dataset at the knowledge cutoff, and each held field says so in its description.
    * Everything Ossie has no slot for travels twice, like the BI exports (spec 21.6): readable text in descriptions and
      ai_context, and the exact rows in a DERPYBASE nonportable extension on the object that owns them, with a digest.
    * The receipt marks every item native, fallback, blocked or withheld, computed before anything is written.
  IMPORT  import_doc(doc) -> (rows, receipt)
    * A file this module wrote gives back its rows exactly (digest checked). Edits made in another tool to a display
      name, description or folder come back as proposals, never overwriting (spec 21.10).
    * Any other Ossie model (Apache's TPC-DS example, a dbt or Salesforce conversion) becomes rows: datasets as kinds,
      fields and metrics as fields, relationships as join edges. Each object's Ossie text is kept verbatim, so a model
      that didn't come from DERPYBase goes back out the way it came in, with DERPYBase's edits applied.
    * Nothing imported is approved: rows arrive proposed, and the receipt lists those the file says were approved.
  WITNESS witness(conn, doc, requests) runs the exported metrics on SQLite, through the datasets and relationships as an
    Ossie consumer would read them, and compares every answer with plan() on the same store.

Standard library only; YAML needs PyYAML (JSON is always available: Ossie documents may be either).
"""
import hashlib
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(os.path.join(HERE, "..", ".."), "semantic-layer", "rowkit"))
from rowkit import type_map  # noqa: E402  (type translations are rows: semantic-layer/rowkit/typemaps.csv)
sys.path.insert(0, os.path.join(HERE, "..", "..", "kernel"))
import derpybase_mini as k  # noqa: E402
import semantic_layer as sl  # noqa: E402

VERSION = "ossie_bridge v0.1 (draft)"
OSSIE_VERSION = "0.3.0.dev0"   # the spec version this module writes and was checked against (apache/ossie main, 2026-12-04)
VENDOR = "DERPYBASE"
ROW = ("entity", "attr", "value", "valid_from", "valid_to", "approval", "origin", "source")
P_OSSIE = "local.ossie."
OSSIE_TERMS = {
    "object": "an Ossie object kept verbatim (JSON, without its nonportable_extensions) so it goes back out as it came in",
    "extensions": "another vendor's nonportable_extensions on an Ossie object, kept verbatim (JSON)",
    "dataset": "the Ossie dataset an imported field or metric belongs to",
    "name": "the Ossie name of an imported object, where DERPYBase had to qualify it",
    "order": "position of an imported object in its Ossie list",
    "scope": "where an imported metric was declared: dataset or model",
    "expression": "an Ossie expression object kept verbatim (JSON)",
}
TYPE_TO_OSSIE = type_map("kernel.to.osi")
OSSIE_TO_TYPE = type_map("osi.to.kernel")
CARD_OUT = {"many_to_one": "ManyToOne", "one_to_one": "OneToOne", "one_to_many": "OneToMany"}
CARD_IN = {v: kk for kk, v in CARD_OUT.items()}
TRANSFORM = {"day": 10, "month": 7, "year": 4, "left3": 3}
# Levels with no portable SQL form: they stay as rows in the field's extension and are reported, never exported as the
# raw column (which would silently drop the level).
NO_PORTABLE_FORM = {"week": "a Monday-start week has no portable SQL form",
                    "parent": "a code's parent level reads dimval: rows, which have no Ossie lookup form here"}
AUDIENCE = sl.AUDIENCE
SEM_PREFIXES = ("field:", "note:", "dimval:", "edge:", "kind:", "folder:", "proposal:", "model:")
IDENT = re.compile(r"^[A-Za-z_][A-Za-z0-9_]*$")


def _j(o):
    return json.dumps(o, sort_keys=True, separators=(",", ":"), default=str)


def digest(rows):
    return hashlib.sha256(_j(sorted(list(r) for r in rows)).encode()).hexdigest()


def install(conn, learned_at):
    """Admit dictionary entries for the module's own local.ossie.* keys. The kernel and its spec don't change."""
    rows = []
    for a, meaning in OSSIE_TERMS.items():
        rows += [("term:" + P_OSSIE + a, "meaning", meaning), ("term:" + P_OSSIE + a, "type", "text"),
                 ("term:" + P_OSSIE + a, "owner", "ossie module (local.ossie)")]
    sl.admit_rows(conn, "ossie-install", rows, learned_at)


# ---------------------------------------------------------------- reading our rows

SEMANTIC_ROWS = ("SELECT %s FROM current WHERE (" % ", ".join(ROW) + " OR ".join("entity GLOB '%s'" % sl.kind_glob(p[:-1]) for p in SEM_PREFIXES) +
                 " OR (entity GLOB 'term:*' AND entity NOT GLOB 'term:local.sem.*' AND entity NOT GLOB 'term:local.ossie.*'))"
                 " ORDER BY stmt_id")


def semantic_rows(conn):
    """The semantic model as rows: fields, notes, value pages, edges, kinds, folders, proposals, imported-model rows, and
    the dictionary entries for data and field names. Kernel and module meta-keys are left out: install() recreates them.
    Every row, ungated: an audience reads them through layer_rows()."""
    return [tuple(r) for r in conn.execute(SEMANTIC_ROWS).fetchall()]


def _by_entity(rows):
    out = {}
    for r in rows:
        out.setdefault(r[0], {})[r[1].replace(sl.P, "")] = r[2]
    return out


def _touches(r, names, ents):
    """Whether a row belongs to one of these fields: its definition, dictionary entry, value pages, or a note or edge on
    the field or its values. Every entity and reference is read by sl._ref_parse (NB63 round 13: the one reader), so a
    padded subject or endpoint names the field it is read as everywhere else."""
    kind, ident = sl._ref_parse(r[0]) or (None, None)
    if kind in ("field", "term") and ident in names:
        return True
    if kind == "dimval" and ident.split("/", 1)[0] in names:
        return True
    if kind in ("note", "edge"):
        a = ents.get(r[0], {})
        for x in (a.get("subject"), a.get("from"), a.get("to")):
            xk, xi = sl._ref_parse(x) or (None, None)
            if (xk == "field" and xi in names) or (xk == "dimval" and xi.split("/", 1)[0] in names):
                return True
    return False


def layer_rows(conn, audience):
    """The semantic rows a file for this audience may carry (spec 20.7), with the fields kept, the fields withheld and
    the (kind, attribute) pairs the audience may read. Deny by default, the planner's rules: a field with no sensitivity
    is refused at every audience (Q1b); an attribute is readable only when some field reads it and every field that does
    is open to the audience. A withheld field leaves no trace: not its name, dictionary entry, notes, values or pairings.
    A dictionary entry, a series declaration or a join on an attribute the audience can't read goes too. Every row comes
    through sl._gated(), the semantic layer's one audience reader (NB63 round 4): the row gate of its entity and its own
    value, so a field's readability is its gate's reading, never the stored sensitivity."""
    rows = [tuple(r[c] for c in ROW) for r in sl._gated(conn, "current", audience, SEMANTIC_ROWS)]
    ents = _by_entity(rows)
    ref = lambda e: sl._ref_parse(e) or (None, None)   # NB63 round 13: every entity read by the one reader
    names = {ref(e)[1] for (e,) in conn.execute("SELECT entity FROM sem_field_rows")}   # names only (raw_in)
    fields = {ref(e)[1]: a for e, a in ents.items() if ref(e)[0] == "field"}
    withheld = {f for f in names | set(fields) if not sl._readable_field(conn, f, audience)}
    readable = {(a["entity_kind"], a["source_attr"]) for f, a in fields.items() if f not in withheld and a.get("entity_kind")
                and a.get("source_attr") and not sl._at_key(a["source_attr"], "field", "source_attr")
                and sl._readable(conn, a["source_attr"], a["entity_kind"], audience)}
    readable_attrs = {a for _, a in readable}

    kept = set(fields) - withheld
    bad_edges = {e for e, a in ents.items() if ref(e)[0] == "edge" and a.get("join_from")
                 and (ref(a.get("from"))[1], a["join_from"]) not in readable}
    bad_kinds = {e for e, a in ents.items() if ref(e)[0] == "kind" and a.get("series_on")
                 and (ref(e)[1], a["series_on"]) not in readable}
    out = []
    for r in rows:
        if _touches(r, withheld, ents) or r[0] in bad_edges:
            continue
        if ref(r[0])[0] == "term" and ref(r[0])[1] not in kept and ref(r[0])[1] not in readable_attrs:
            continue
        if r[0] in bad_kinds and _bare(r[1]) in ("series_on", "series_window"):
            continue
        out.append(r)
    return out, {f: a for f, a in fields.items() if f in kept}, withheld, readable


def _bare(attr):
    return attr.replace(sl.P, "").replace(P_OSSIE, "ossie.")


# ---------------------------------------------------------------- export

class _Receipt:
    def __init__(self, direction):
        self.direction, self.items = direction, []

    def add(self, item, kind, status, detail):
        self.items.append({"item": item, "kind": kind, "status": status, "detail": detail})

    def done(self, **kw):
        counts = {}
        for i in self.items:
            counts[i["status"]] = counts.get(i["status"], 0) + 1
        out = {"module": VERSION, "direction": self.direction, "ossie_version": OSSIE_VERSION, "counts": counts,
               "items": self.items}
        out.update(kw)
        return out


def _usable_surfaces(conn, known_at, audience, rc=None):
    """Surfaces that may stand in for the tall table in this file: witnessed for this very build, built at the revision
    the knowledge cutoff sees (a surface built later holds facts the cutoff doesn't), and built for an audience at least
    as wide as the file's. The planner's own rules (spec 18.4, 18.6), so the file can't serve what the planner wouldn't. A
    surface the audience can't list (the surface gate, NB63 rounds 7 and 9) is left out before anything is said about it."""
    rev_now, rev_k = str(sl.data_revision(conn)), str(sl.data_revision(conn, known_at))
    out = {}
    for s in sl._rows(conn, "SELECT * FROM sem_surfaces"):
        name = (sl._ref_parse(s["entity"]) or (None, s["entity"]))[1]
        if s["form"] not in ("star", "snowflake", "timeseries"):
            continue
        if not sl._listable(conn, s["entity"], audience):   # NB63 round 9, R8-B5: never weighed, never named (plan's rule)
            continue
        of = (s.get("witness_of") or "|").split("|")[0]
        why = None
        if s["witness"] != "passed" or of != s["built_at"]:
            why = "its witness hasn't passed for this build"
        elif s["built_at"] != rev_now:
            why = "stale: built at revision %s, the store is at %s" % (s["built_at"], rev_now)
        elif s["built_at"] != rev_k:
            why = "built at revision %s, after the knowledge cutoff (which sees %s)" % (s["built_at"], rev_k)
        elif AUDIENCE[audience] > AUDIENCE.get(s["audience"], -1):
            why = "built for the %s audience, narrower than the file's" % s["audience"]
        if why:
            if rc:
                rc.add("surface:" + name, "surface", "blocked", why + "; not used, so whatever it served falls back")
            continue
        out[name] = s
    return out


_ASOF = "entity GLOB ? AND approval = 'approved' AND learned_at <= ? AND (superseded_at IS NULL OR superseded_at > ?)"


def _dated(conn, kind, known_at=None):
    """Whether any approved row of the kind carries a validity span as known at the cutoff (C97R2-07, Antigravity: read
    from current, a kind dated at the cutoff but flattened later went out as one MAX() row per entity)."""
    known_at = sl._cutoff(conn, known_at)
    return conn.execute("SELECT 1 FROM store WHERE " + _ASOF + " AND (valid_from IS NOT NULL OR valid_to IS NOT NULL) LIMIT 1",
                        (sl.kind_glob(kind), known_at, known_at)).fetchone() is not None


def _kind_attrs(conn, kind, known_at):
    return [r[0] for r in conn.execute("SELECT DISTINCT attr FROM store WHERE " + _ASOF + " ORDER BY attr",
                                       (sl.kind_glob(kind), known_at, known_at))]


def _one_value_each(conn, kind, known_at):
    """No entity holds two approved values of one attribute at the cutoff, so a MAX() per entity loses nothing."""
    return conn.execute("SELECT 1 FROM store WHERE " + _ASOF + " GROUP BY entity, attr HAVING COUNT(*) > 1 LIMIT 1",
                        (sl.kind_glob(kind), known_at, known_at)).fetchone() is None


def _keywords():
    import csv
    with open(os.path.join(HERE, "rows", "sql-keywords.csv"), newline="", encoding="utf-8") as fh:
        return frozenset(r["keyword"].upper() for r in csv.DictReader(fh))


SQL_KEYWORDS = _keywords()   # rows/sql-keywords.csv


def _ident(name):
    """A column name as SQL: bare when it is a plain identifier and no reserved word, else double-quoted (C97R2-07:
    'paid-amt' went out bare and the generated view and every measure over it failed to parse; 125-02, Codex:
    so did a measure named 'order')."""
    plain = re.fullmatch(r"[A-Za-z_][A-Za-z0-9_]*", name or "") and name.upper() not in SQL_KEYWORDS
    return name if plain else sl._qi(name)


def _view_reserved():
    import csv
    with open(os.path.join(HERE, "rows", "view-reserved.csv"), newline="", encoding="utf-8") as fh:
        return tuple(r["name"] for r in csv.DictReader(fh))


VIEW_RESERVED = _view_reserved()   # rows/view-reserved.csv


def _view_columns(attrs, reserved=None):
    """One distinct column per attribute of a generated view, compared the way SQL compares names (case-insensitively;
    casefold is the stricter reading): 'paid' and 'PAID', or an attribute named 'entity' beside the view's key, were
    one column to SQLite, so a measure silently read its neighbour's value or the key (125, Codex). Names
    SQLite won't keep as a view column ('true', 'false': PR125-R6-AG-01) are reserved too (rows/view-reserved.csv). A
    clash takes the first free '_2', '_3', ... suffix."""
    reserved = VIEW_RESERVED if reserved is None else reserved
    used, out = {r.casefold() for r in reserved}, {}
    for a in attrs:
        name, n = a, 2
        while name.casefold() in used:
            name, n = "%s_%d" % (a, n), n + 1
        used.add(name.casefold())
        out[a] = name
    return out


def _pairs_sql(pairs):
    """A WHERE clause keeping only these (kind, attr) pairs; nothing at all when there are none (deny by default)."""
    by = {}
    for kd, a in sorted(pairs):
        by.setdefault(kd, []).append(a)
    if not by:
        return "1 = 0"
    return "(" + " OR ".join("(kind = %s AND attr IN (%s))" % (_q(kd), ", ".join(_q(a) for a in v)) for kd, v in by.items()) + ")"


def _q(s):
    return "'" + str(s).replace("'", "''") + "'"


def _field_expr(col, transform):
    if transform == "quarter":
        return "CONCAT(SUBSTRING(%s, 1, 4), '-Q', CAST((CAST(SUBSTRING(%s, 6, 2) AS INTEGER) + 2) / 3 AS VARCHAR))" % (col, col)
    n = TRANSFORM.get(transform or "none")
    return "SUBSTRING(%s, 1, %d)" % (col, n) if n else col


def _ext(rows=None, **data):
    d = dict(data)
    if rows is not None:
        d["rows"] = [list(r) for r in rows]
    return [{"vendor_name": VENDOR, "data": d}]


@sl._audience_output
def export(conn, known_at, audience="internal", name="derpybase_model", description=None):
    """The store's semantic layer as one Ossie document, for one audience, plus its receipt. Pure read: writes nothing."""
    # the one cutoff every reader uses, in the store's own shape, before any SQL text splices it: a raw 00:00Z on a
    # seconds store let the holds and dataset SQL read 00:00:30Z while the receipt, through hold_counts, said 0 (C97-04)
    known_at = sl._cutoff(conn, known_at)
    rc = _Receipt("export")
    rows, fields, withheld, readable = layer_rows(conn, audience)
    readable_attrs = {a for _, a in readable}
    terms = {e[len("term:"):]: a for e, a in _by_entity(rows).items() if e.startswith("term:")}
    rc.add("audience", "audience", "withheld", "built for the %s audience: anything above it (fields, their dictionary "
           "entries, notes, values, pairings, join keys, and facts or holds on attributes it can't read) is absent from the "
           "file. A dataset's source table can hold columns this file doesn't name: the file isn't access control, so grant "
           "its consumer this audience in the database" % audience)
    ents = _by_entity(rows)
    proposed = {f for f in fields if any(r[5] != "approved" for r in rows if r[0] == "field:" + f)}
    owned = {}   # entity -> owner key ("field:x", "rel:x", "model")

    def own(r, key):
        owned.setdefault(r[0], key)

    notes = {}
    for e, a in ents.items():
        if e.startswith("note:"):
            notes.setdefault(a.get("subject"), []).append(a)
    folders, pairs, joins = {}, [], []
    for e, a in ents.items():
        if not e.startswith("edge:"):
            continue
        kind = (a.get("kind") or "").replace(sl.P, "")
        if kind == "in_folder":
            folders.setdefault(a["from"][len("field:"):], []).append((e, a["to"][len("folder:"):]))
        elif kind in ("use_with", "needs", "avoid_with"):
            pairs.append((e, a, kind))
        elif kind == "joins":
            joins.append((e, a))
    # C97R2-08 (Antigravity): holds are counted per (kind, attribute); by attribute alone, member.tier_code's holds were
    # stamped on claim.tier_code's field
    held_by_attr, holds = {}, []
    for kd in sorted({kd for kd, _a in readable}):
        for h in sl._gated(conn, "hold_counts", audience, known_at=known_at, kinds=[kd]):
            if (kd, h["attr"]) in readable:
                held_by_attr.setdefault((kd, h["attr"]), []).append(h)
                holds.append(h)
    dimvals = {}
    for e, a in ents.items():
        if e.startswith("dimval:"):
            dimvals.setdefault(a.get("dim_field"), []).append(a)

    def description(f, a):
        t = terms.get(f, {})
        lines = [t.get("meaning") or a.get("label") or f]
        if t.get("unit"):
            lines.append("Unit: %s." % t["unit"])
        for n in notes.get("field:" + f, []):
            if n.get("note_kind") in ("caveat", "breaks"):
                lines.append("%s: %s" % ("Caveat" if n["note_kind"] == "caveat" else "What breaks", n["note_text"]))
        if a.get("hierarchy_parent"):
            lines.append("Rolls up to %s (each value has one parent value)." % a["hierarchy_parent"])
        vals = sorted(dimvals.get(f, []), key=lambda v: v.get("dim_value") or "")
        if vals:
            lines.append("Values: " + "; ".join("%s = %s" % (v["dim_value"], v.get("value_meaning") or v.get("label")) for v in vals) + ".")
        hs = held_by_attr.get((a.get("entity_kind"), a.get("source_attr")), [])
        if hs:
            lines.append("Held: %d value(s) (%s) are held, not guessed, and aren't counted. DERPYBase marks answers that touch "
                         "them partial; this file can't carry that state, so read the holds dataset beside it."
                         % (sum(h["n"] for h in hs), ", ".join(sorted({h["code"] for h in hs}))))
        return " ".join(lines)

    def ai_context(f):
        ins = [n["note_text"] for n in notes.get("field:" + f, []) if n.get("note_kind") == "how_to_use"]
        for e, a, kind in pairs:
            if a["from"] == "field:" + f:
                other = a["to"][len("field:"):]
                verb = {"use_with": "Use with", "needs": "Needs", "avoid_with": "Don't use with"}[kind]
                ins.append("%s %s: %s" % (verb, other, a.get("rule") or ""))
        ex = [n["note_text"] for n in notes.get("field:" + f, []) if n.get("note_kind") in ("demo", "example", "template")]
        out = {}
        if ins:
            out["instructions"] = " ".join(ins)
        if ex:
            out["examples"] = ex
        return out

    def field_rows(f):
        """Every row the field owns: its field, term, notes, folder and pairing edges, value pages and their notes."""
        keep = []
        for r in rows:
            if r[0] in owned:
                continue
            if _touches(r, {f}, ents) and not (r[0].startswith("edge:") and (ents[r[0]].get("kind") or "").replace(sl.P, "") == "joins"):
                a = ents.get(r[0], {})
                if r[0].startswith("edge:") and a.get("to") == "field:" + f and a.get("from") != "field:" + f:
                    continue   # a pairing travels with the field it starts from
                keep.append(r)
        for r in keep:
            own(r, "field:" + f)
        return [r for r in rows if owned.get(r[0]) == "field:" + f]

    surf = _usable_surfaces(conn, known_at, audience, rc)
    star = surf.get("star")
    snow = surf.get("snowflake")
    kinds = sorted({a.get("entity_kind") for a in fields.values() if a.get("entity_kind")} |
                   {ents[e]["from"][5:] for e, _ in joins} | {ents[e]["to"][5:] for e, _ in joins})
    datasets, relationships, model_metrics = [], [], []
    ds_of_kind, key_of_kind, view_cols = {}, {}, {}

    def colname(kind, attr):
        """The dataset's column for this attribute: a generated view's allocated column, else the attribute itself."""
        return view_cols[kind][attr] if kind in view_cols and attr in view_cols[kind] else attr

    def colsql(kind, attr):
        return sl._qi(colname(kind, attr)) if kind in view_cols else _ident(attr)

    # The tall table, S0: always there, native in Ossie.
    tall_src = ("SELECT stmt_id, entity, kind, attr, value, valid_from, valid_to, origin, source AS source_name, learned_at FROM "
                "(SELECT *, substr(entity, 1, instr(entity, ':') - 1) AS kind FROM store WHERE approval = 'approved' AND learned_at <= %s "
                "AND (superseded_at IS NULL OR superseded_at > %s)) AS s WHERE %s" % (_q(known_at), _q(known_at), _pairs_sql(readable)))
    tall = {"name": "tall", "source": tall_src, "primary_key": ["stmt_id"], "description":
            "The tall table every other dataset here is generated from: one row per approved fact, with where it came from. "
            "Filter on attr and kind to read one attribute; group by attr, origin or source_name to see the store itself. "
            "Facts are as known at the cutoff; only attributes this audience may read are here.",
            "fields": [], "metrics": []}
    for col, typ, desc in (("stmt_id", "Integer", "the fact's statement id in the store: what receipts cite"),
                           ("entity", "String", "the entity a fact is about (kind:id)"), ("kind", "String", "entity kind"),
                           ("attr", "String", "the attribute"), ("value", "String", "the value as written"),
                           ("valid_from", "Date", "valid time start (blank: always)"), ("valid_to", "Date", "valid time end: the last valid day, inclusive"),
                           ("origin", "String", "observed, inferred, inherited or supplied"),
                           ("source_name", "String", "source file or rule"),
                           ("learned_at", "String", "when the store learned it")):
        fd = {"name": col, "expression": {"sql": col}, "datatype": typ, "description": desc}
        if col in ("kind", "attr", "origin", "source_name"):
            fd["dimension"] = {"is_time": False}
        tall["fields"].append(fd)
    tall["metrics"] += [{"name": "fact_count", "expression": {"sql": "COUNT(*)"}, "datatype": "Integer",
                         "description": "approved facts; group by attr, origin or source_name for a picture of the store"},
                        {"name": "entity_count", "expression": {"sql": "COUNT(DISTINCT entity)"}, "datatype": "Integer",
                         "description": "distinct entities with at least one approved fact"}]
    datasets.append(tall)
    rc.add("tall", "dataset", "native", "the tall table (S0) as an Ossie dataset; attribute filtering is native FILTER (WHERE ...)")

    def add_dataset(kind, source, pk, origin_note, surface):
        ds = {"name": kind, "source": source, "primary_key": pk, "fields": [], "metrics": [],
              "description": "Entity kind %s, %s." % (kind, origin_note)}
        ka = ents.get("kind:" + kind, {})
        if ka.get("entity_grain"):
            ds["description"] += " Grain: %s." % ka["entity_grain"]
        ds["nonportable_extensions"] = _ext(surface=surface, kind=kind)
        datasets.append(ds)
        ds_of_kind[kind] = ds
        return ds

    star_kinds = (star["covers_kinds"].split("|") if star else [])
    star_tables = (star["sql_object"].split("|") if star else [])
    snow_tables = dict(p.split("=", 1) for p in snow["sql_object"].split("|")) if snow else {}
    for kind in kinds:
        if star and kind == star_kinds[0]:
            add_dataset(kind, star_tables[0], ["entity"], "the fact table of the star generated from the tall table "
                        "(witnessed, built at revision %s)" % star["built_at"], "star")
            key_of_kind[kind] = "entity"
        elif star and kind == star_kinds[1]:
            add_dataset(kind, star_tables[1], ["dim_sk"], "the dated dimension of the star generated from the tall table: "
                        "one row per entity and validity span (witnessed, built at revision %s)" % star["built_at"], "star")
            key_of_kind[kind] = "dim_sk"
        elif snow and kind in snow_tables:
            add_dataset(kind, snow_tables[kind], ["entity"], "a snowflake table generated from the tall table (witnessed, "
                        "built at revision %s)" % snow["built_at"], "snowflake")
            key_of_kind[kind] = "entity"
        elif not _dated(conn, kind, known_at) and _one_value_each(conn, kind, known_at) and conn.execute("SELECT 1 FROM store WHERE entity GLOB ? AND learned_at <= ? LIMIT 1",
                                                     (sl.kind_glob(kind), known_at)).fetchone():
            # every attribute a readable field reads, populated at the cutoff or not: one not yet populated is a NULL
            # column, never a missing one (125-01, Codex: 'no such column source.paid' at an earlier cutoff).
            # Each gets its own quoted column (_view_columns), and every expression over the view reads that column.
            attrs = sorted({a for kd, a in readable if kd == kind})
            view_cols[kind] = _view_columns(attrs)
            cols = "".join(", MAX(CASE WHEN attr=%s THEN value END) AS %s" % (_q(a), sl._qi(view_cols[kind][a])) for a in attrs)
            # the kind's prefix compared exactly, in SQL any consumer runs (a like pattern's '_' read other kinds' rows: C97-01, NB64)
            add_dataset(kind, "SELECT entity%s FROM store WHERE substr(entity, 1, %d) = %s AND approval = 'approved' AND learned_at <= %s AND "
                        "(superseded_at IS NULL OR superseded_at > %s) GROUP BY entity"
                        % (cols, len(kind) + 1, _q(kind + ":"), _q(known_at), _q(known_at)),
                        ["entity"], "a view generated from the tall table as known at the cutoff (undated kind; witnessed "
                        "by this export's witness)", "generated_view")
            key_of_kind[kind] = "entity"
        else:
            rc.add(kind, "dataset", "blocked", "a dated kind with no witnessed star: one row per entity would collapse its "
                   "validity spans, so it doesn't travel as its own dataset; its facts are in `tall`")
            continue
        rc.add(kind, "dataset", "native", ds_of_kind[kind]["description"])
        ds = ds_of_kind[kind]
        ds["fields"].append({"name": key_of_kind[kind], "expression": {"sql": key_of_kind[kind]},
                             "datatype": "Integer" if key_of_kind[kind] == "dim_sk" else "String",
                             "description": "row key" if key_of_kind[kind] == "dim_sk" else "the entity (kind:id)",
                             "nonportable_extensions": _ext(helper=True)})
        if key_of_kind[kind] == "dim_sk":
            ds["fields"].append({"name": "entity", "expression": {"sql": "entity"}, "datatype": "String",
                                 "description": "the entity (kind:id)", "nonportable_extensions": _ext(helper=True)})
            for col in ("valid_from", "valid_to"):
                ds["fields"].append({"name": col, "expression": {"sql": col}, "datatype": "Date", "description":
                                     "this row's validity span %s (both ends inclusive)" % ("start" if col == "valid_from" else "end"),
                                     "nonportable_extensions": _ext(helper=True)})

    def has_field(ds, n):
        return any(f["name"] == n for f in ds["fields"] + ds["metrics"])

    def helper(ds, col, sql=None):
        if not has_field(ds, col):
            ds["fields"].append({"name": col, "expression": {"sql": sql or col}, "datatype": "String",
                                 "description": "key column (%s)" % col, "nonportable_extensions": _ext(helper=True)})

    # The columns each relationship below will join on: a semantic field may not take one of these names unless it reads
    # the very same column (C97 star helpers, Codex: a field named for a helper replaced it and was lost).
    # Only edges the relationship loop below will send reserve a name (PR125-R4-AG-01, Antigravity: a proposed
    # edge renamed a field for a join that never went out), and the column's SQL is colsql's, the same SQL a field over
    # it gets (PR125-R3-AG-02: a snowflake join_from 'order' went out bare and the export or witness failed to parse).
    def join_col(e, a):
        fk, tk = a["from"][5:], a["to"][5:]
        if fk not in ds_of_kind or tk not in ds_of_kind or not a.get("join_from") \
                or any(r[5] != "approved" for r in rows if r[0] == e):
            return None
        if star and fk == star_kinds[0] and tk == star_kinds[1] and a.get("join_from") == _star_join(conn, star):
            return "dim_sk", "dim_sk"   # the relationships below join the star on the fact's dim_sk
        if key_of_kind.get(tk) == "entity":
            return colname(fk, a["join_from"]), colsql(fk, a["join_from"])
        return None

    join_cols = {}
    for e, a in joins:
        jc = join_col(e, a)
        if jc:
            join_cols.setdefault(ds_of_kind[a["from"][5:]]["name"], {})[jc[0].casefold()] = jc

    def place(ds, f, obj, metric):
        """The name obj travels under in ds. A helper of exactly this name over exactly this SQL is replaced in place
        (it is the same column). Any other clash, by casefold as SQL compares names, with a helper, a join column, or
        another field or metric, sends the field as the first free f_2, f_3, ...: the helper and every reference to it
        stay as they were, and the field's own name rides in its extension so import and the witness read it back."""
        sql = (obj.get("expression") or {}).get("sql")
        jc = join_cols.get(ds["name"], {})
        same = [x for x in ds["fields"] + ds["metrics"] if x["name"].casefold() == f.casefold()]
        if f.casefold() in jc and jc[f.casefold()] != (f, sql):
            pass
        elif not same:
            return f
        elif not metric and all(x["name"] == f and any(x is y for y in ds["fields"]) and (_ours(x) or {}).get("helper")
                                and (x.get("expression") or {}).get("sql") == sql for x in same):
            ds["fields"][:] = [x for x in ds["fields"] if not any(x is y for y in same)]   # in place: references stay live
            return f
        return free_name(ds, f)

    def taken(ds, n):
        return any(x["name"].casefold() == n.casefold() for x in ds["fields"] + ds["metrics"]) or \
            n.casefold() in join_cols.get(ds["name"], {})

    def free_name(ds, f):
        """f, or the first of f_2, f_3, ... that names nothing in ds (casefold) and no column ds joins on."""
        name, n = f, 2
        while taken(ds, name):
            name, n = "%s_%d" % (f, n), n + 1
        return name

    # Fields and measures.
    order = sorted(fields, key=lambda f: [r[0] for r in rows].index("field:" + f) if ("field:" + f) in [r[0] for r in rows] else 0)
    ts = {s["covers_kinds"]: s for n, s in surf.items() if s["form"] == "timeseries"}
    for f in order:
        a = fields[f]
        kind, src = a.get("entity_kind"), a.get("source_attr") or ""
        if f in proposed:
            field_rows(f)
            owned_key = "field:" + f
            for ent in list(owned):
                if owned[ent] == owned_key:
                    owned[ent] = "model"
            rc.add(f, "field", "withheld", "its definition is proposed, not approved: not offered as a field; its rows travel "
                   "in the model's extension so nothing is lost")
            continue
        if a.get("aggregation") == "ratio":
            for r in field_rows(f):
                owned[r[0]] = "model"
            rc.add(f, "metric", "blocked", "a ratio of measures on different kinds (%s) is stitched on conformed dimensions, "
                   "each part on its own surface (spec 18.14); an Ossie metric across datasets would join them first and "
                   "count wrong, so it isn't offered; the definition travels in the model's extension" % a.get("ratio_of"))
            continue
        if src.startswith("@"):
            s = ts.get(kind)
            on = (sl._series(conn, kind) or {}).get("on")
            if s and not (on and sl._readable(conn, on, kind, audience)):
                # NB63 round 10, R9-B1: a time series counts months by its series attribute; one this audience can't read
                # (layer_rows already dropped its row) gives no calendar field, and names nothing
                for r in field_rows(f):
                    owned[r[0]] = "model"
                rc.add(f, "field", "blocked", "a calendar field counts months by an attribute this audience can't read")
                continue
            if not s:
                for r in field_rows(f):
                    owned[r[0]] = "model"
                rc.add(f, "field", "blocked", "a calendar field needs a witnessed time series of %s" % kind)
                continue
            dsn = kind + "_month"
            if dsn not in ds_of_kind:
                d = add_dataset(dsn, s["sql_object"], ["entity", "month"], "one row per %s and calendar month it holds %s in, "
                                "generated from validity spans in the tall table (witnessed, built at revision %s)"
                                % (kind, on, s["built_at"]), "timeseries")
                d["fields"] += [{"name": "entity", "expression": {"sql": "entity"}, "datatype": "String",
                                 "description": "the entity (kind:id)", "nonportable_extensions": _ext(helper=True)},
                                {"name": "month", "expression": {"sql": "month"}, "datatype": "String", "dimension": {"is_time": True},
                                 "description": "calendar month (YYYY-MM)", "nonportable_extensions": _ext(helper=True)}]
                rc.add(dsn, "dataset", "native", d["description"])
            d = ds_of_kind[dsn]
            obj = {"name": f, "display_name": a.get("label") or f, "description": description(f, a)}
            if src == "@month":
                obj.update({"expression": {"sql": "month"}, "datatype": "String", "dimension": {"is_time": True}})
                coll = d["fields"]
            else:
                obj.update({"expression": {"sql": "COUNT(*)"}, "datatype": "Integer"})
                coll = d["metrics"]
        else:
            d = ds_of_kind.get(kind)
            if d is None:
                for r in field_rows(f):
                    owned[r[0]] = "model"
                rc.add(f, "field", "blocked", "its kind %s has no dataset here (see that kind's line)" % kind)
                continue
            if (kind, src) not in readable:
                # NB63 round 10, R9-B1: a field this audience reads over an attribute it can't (the source_attr divergence
                # row of audience-gaps.csv) has its attribute gated to a placeholder by layer_rows; a placeholder is never
                # SQL, so the field isn't offered (its rows travel in the model's extension, gated)
                for r in field_rows(f):
                    owned[r[0]] = "model"
                rc.add(f, "field", "blocked", "it reads an attribute this audience can't read, so it has no SQL here")
                continue
            obj = {"name": f, "display_name": a.get("label") or f, "description": description(f, a)}
            ttype = (terms.get(f) or {}).get("type") or (terms.get(src) or {}).get("type")
            if a.get("role") == "measure":
                agg = a.get("aggregation")
                if agg == "sum":
                    obj["expression"] = {"sql": "SUM(CAST(source.%s AS DECIMAL))" % colsql(kind, src)}
                elif agg == "count_distinct":
                    obj["expression"] = {"sql": "COUNT(DISTINCT source.%s)" % colsql(kind, src)}
                else:
                    for r in field_rows(f):
                        owned[r[0]] = "model"
                    rc.add(f, "metric", "blocked", "aggregation %s has no Ossie form here" % agg)
                    continue
                obj["datatype"] = TYPE_TO_OSSIE.get(ttype, "Decimal") if agg == "sum" else "Integer"
                coll = d["metrics"]
            else:
                if a.get("transform") in NO_PORTABLE_FORM:
                    for r in field_rows(f):
                        owned[r[0]] = "model"
                    rc.add(f, "field", "blocked", NO_PORTABLE_FORM[a["transform"]])
                    continue
                obj["expression"] = {"sql": _field_expr(colsql(kind, src), a.get("transform"))}
                if ttype in TYPE_TO_OSSIE:
                    obj["datatype"] = TYPE_TO_OSSIE[ttype]
                if a.get("role") in ("dimension", "filter"):
                    obj["dimension"] = {"is_time": bool(a.get("role_play") == "month" or a.get("transform") in ("day", "week", "month", "quarter", "year"))}
                if a.get("role") == "filter":
                    obj["label"] = "filter"
                coll = d["fields"]
        ctx = ai_context(f)
        if ctx:
            obj["ai_context"] = ctx
        paths = [p for _, p in sorted(folders.get(f, []))]
        em = {}
        if paths:
            em["group_labels"] = paths
        if em:
            obj["extended_metadata"] = em
        is_metric = coll is d["metrics"]
        sent = place(d, f, obj, is_metric)
        extra = {} if sent == f else {"field": f}
        obj["name"] = sent
        obj["nonportable_extensions"] = _ext(field_rows(f), core={"display_name": obj["display_name"],
                                                                  "description": obj["description"],
                                                                  "group_labels": paths}, **extra)
        coll.append(obj)
        if sent == f:
            rc.add(f, "metric" if is_metric else "field", "native", "%s on %s" % (obj["expression"]["sql"], d["name"]))
        else:
            rc.add(f, "metric" if is_metric else "field", "fallback", "%s on %s, sent as %s: %s already names another "
                   "column there (a key, validity or join column, or another field), which stays as it was; the name %s "
                   "rides in the extension and comes back on import" % (obj["expression"]["sql"], d["name"], sent, f, f))
        # A copy of each measure on the tall table: the same answer as a filtered aggregate, no pivot needed.
        if coll is d["metrics"] and not src.startswith("@"):
            agg = a.get("aggregation")
            sql = ("SUM(CAST(source.value AS DECIMAL))" if agg == "sum" else "COUNT(DISTINCT source.value)")
            tname = free_name(tall, f)
            if tname != f:   # report the mapping: tall's own counts and earlier copies keep their names
                rc.add("tall." + tname, "metric", "fallback", "the copy of %s on tall is sent as %s: %s already names "
                       "another metric there; copy_of in its extension names %s" % (f, tname, f, f))
            tall["metrics"].append({"name": tname, "display_name": obj["display_name"], "datatype": obj["datatype"],
                                    "expression": {"sql": "%s FILTER (WHERE attr = %s AND kind = %s)" % (sql, _q(src), _q(kind))},
                                    "description": "The same measure read straight off the tall table, for totals and attribute filters. To group "
                                                   "by another kind's attribute, use %s.%s: it follows the joins and validity "
                                                   "spans the planner uses. " % (d["name"], sent) + obj["description"],
                                    "nonportable_extensions": _ext(copy_of=f)})
        # Dimension copies on the time series, so membership can be cut by the kind's own attributes.
        if kind in ts and coll is d["fields"] and (kind + "_month") in ds_of_kind and not src.startswith("@"):
            tsd = ds_of_kind[kind + "_month"]
            if src in ts[kind]["covers"].split("|") and not taken(tsd, sent):   # a copy that would clash is left off
                c = {kk: v for kk, v in obj.items() if kk != "nonportable_extensions"}
                c["nonportable_extensions"] = _ext(copy_of=f)
                tsd["fields"].append(c)

    for f, a in fields.items():   # copies of member attributes onto a time series added after its fields were seen
        kind, src = a.get("entity_kind"), a.get("source_attr") or ""
        tsd = ds_of_kind.get((kind or "") + "_month")
        if tsd is None or f in proposed or src.startswith("@") or a.get("role") == "measure" or kind not in ts:
            continue
        if src in ts[kind]["covers"].split("|"):
            prim = next((x for x in ds_of_kind[kind]["fields"] if _semname(x) == f and not (_ours(x) or {}).get("helper")),
                        None) if kind in ds_of_kind else None
            if prim and not taken(tsd, prim["name"]):
                c = {kk: v for kk, v in prim.items() if kk != "nonportable_extensions"}
                c["nonportable_extensions"] = _ext(copy_of=f)
                tsd["fields"].append(c)

    # Relationships: approved join edges between kinds that travelled.
    for e, a in joins:
        fk, tk = a["from"][5:], a["to"][5:]
        edge_rows = [r for r in rows if r[0] == e]
        if fk not in ds_of_kind or tk not in ds_of_kind or any(r[5] != "approved" for r in edge_rows):
            for r in edge_rows:
                own(r, "model")
            rc.add(e, "relationship", "blocked", "a kind on it didn't travel, or the edge isn't approved")
            continue
        fd, td = ds_of_kind[fk], ds_of_kind[tk]
        if star and fk == star_kinds[0] and tk == star_kinds[1] and a.get("join_from") == _star_join(conn, star):
            anchor = star.get("star_anchor")   # NB63 round 10, R9-B1: the star's anchor is named under the term gate
            fcol, tcol, how = "dim_sk", "dim_sk", ("the star resolved %s to the %s row valid on %s, once, at build"
                                                   % (a.get("join_from"), tk, sl._named(conn, "term:%s" % anchor, audience, anchor)))
        elif key_of_kind.get(tk) == "entity":
            fcol, tcol, how = colname(fk, a.get("join_from")), "entity", "%s names the %s" % (a.get("join_from"), tk)
        else:
            for r in edge_rows:
                own(r, "model")
            rc.add(e, "relationship", "blocked", "joining into a dated dimension needs the star's anchor date")
            continue
        fsql = (join_col(e, a) or (None, None))[1]   # the SQL join_cols reserved: a same-named field and this helper agree
        helper(fd, fcol, fsql)
        helper(td, tcol)
        for r in edge_rows:
            own(r, "rel:" + e)
        card, fell_back = CARD_OUT.get(a.get("cardinality"), "ManyToOne"), None
        if card == "OneToOne" and [fcol] != list(fd.get("primary_key") or []):
            # Ossie asks a one-to-one's from side to be a key. Declare it only when the data holds it right now.
            expr = next(((x.get("expression") or {}).get("sql") for x in fd["fields"] if x["name"] == fcol), fsql)
            dup = conn.execute("SELECT COUNT(*) FROM (SELECT %s AS v FROM (%s) AS src WHERE %s IS NOT NULL GROUP BY v "
                               "HAVING COUNT(*) > 1)" % (expr, fd["source"], expr)).fetchone()[0]
            if dup:
                card = "ManyToOne"
                fell_back = ("declared one-to-one, but %s of %s.%s repeat%s at this cutoff (the rows stay visible, and "
                             "held where the kernel holds them); sent as ManyToOne"
                             % ("1 value" if dup == 1 else "%d values" % dup, fk, fcol, "s" if dup == 1 else ""))
            elif [fcol] not in (fd.get("unique_keys") or []):
                fd.setdefault("unique_keys", []).append([fcol])
        rel = {"name": e[len("edge:"):].replace("-", "_"), "from": fk, "to": tk, "from_columns": [fcol], "to_columns": [tcol],
               "cardinality": card,
               "ai_context": {"instructions": (a.get("rule") or "") + ". " + how},
               "nonportable_extensions": _ext(edge_rows)}
        relationships.append(rel)
        rc.add(e, "relationship", "fallback" if fell_back else "native",
               "%s.%s -> %s.%s (%s)%s" % (fk, fcol, tk, tcol, card, (": " + fell_back) if fell_back else ""))

    # Holds, at the knowledge cutoff.
    hsrc = ("SELECT hold_id, entity, kind, attr, value, code, reason, source AS source_name, origin, held_at FROM (SELECT *, "
            "substr(entity, 1, instr(entity, ':') - 1) AS kind FROM holds h WHERE %s) "
            "AS h WHERE %s" % (sl.hold_open("h", _q(known_at)), _pairs_sql(readable)))   # a carried hold is one hold (NB67)
    hds = {"name": "holds", "source": hsrc, "primary_key": ["hold_id"], "description":
           "Values held, not guessed, as of %s: each with its code, reason and evidence. A field with held values says so; "
           "DERPYBase marks its answers partial." % known_at, "fields": [], "metrics": [
               {"name": "open_holds", "expression": {"sql": "COUNT(*)"}, "datatype": "Integer", "description": "open holds"}]}
    for col in ("hold_id", "entity", "kind", "attr", "value", "code", "reason", "source_name", "origin", "held_at"):
        fd = {"name": col, "expression": {"sql": col}, "datatype": "Integer" if col == "hold_id" else "String"}
        if col in ("kind", "attr", "code"):
            fd["dimension"] = {"is_time": False}
        hds["fields"].append(fd)
    datasets.append(hds)
    rc.add("holds", "dataset", "fallback", "%d open hold(s) travel as a dataset and in each held field's description; an Ossie "
           "consumer won't mark its answers partial on its own" % sum(h["n"] for h in holds))

    # Each dataset lists the objects it was written with, so an import can tell what another tool added or removed.
    for ds in datasets:
        names = sorted(x["name"] for x in ds.get("fields", []) + ds.get("metrics", []))
        x = _ours(ds)
        if x is None:
            ds["nonportable_extensions"] = _ext(surface=ds["name"], objects=names)
        else:
            x["objects"] = names
    # Everything no object owns rides on the model.
    model_rows = [r for r in rows if owned.get(r[0], "model") == "model"]
    all_rows = rows
    for feature, status, detail in FEATURES:
        rc.add(feature, "feature", status, detail)
    doc = {"version": OSSIE_VERSION, "name": name,
           "description": description_text(description, audience, known_at),
           "ai_context": {"instructions": MODEL_INSTRUCTIONS},
           "datasets": datasets, "relationships": relationships}
    if model_metrics:
        doc["metrics"] = model_metrics
    gen = {"known_at": known_at, "audience": audience, "data_revision": sl.data_revision(conn, known_at),
           "definition_revision": sl.definition_revision(conn), "spec": "DERPYBase spec 18.8 (emitter with a loss contract)",
           "surfaces": {n: {"form": s["form"], "built_at": s["built_at"], "witness": s["witness"]} for n, s in sorted(surf.items())},
           "row_count": len(all_rows), "rows_sha256": digest(all_rows)}
    receipt = rc.done(generated_from=gen)
    gen["receipt_sha256"] = hashlib.sha256(_j(receipt["items"]).encode()).hexdigest()
    doc["nonportable_extensions"] = _ext(model_rows, generated_from=gen)
    # One digest per object that carries rows, so an import can trust each object on its own, and tell a removed object
    # from a tampered one. Tamper evidence only: anyone who edits the rows can recompute these.
    gen["objects"] = {key: digest([tuple(r) for r in _ours(o)["rows"]]) for key, o in _keyed(doc) if (_ours(o) or {}).get("rows") is not None}
    return doc, receipt


def _star_join(conn, star):
    """The fact attribute the star joined on: the join edge from the fact kind to the dimension kind."""
    fk, dk = star["covers_kinds"].split("|")
    for e in sl._rows(conn, "SELECT * FROM sem_edges WHERE kind = ?", (sl.P + "joins",)):
        if e["from_entity"] == "kind:" + fk and e["to_entity"] == "kind:" + dk:
            return e["join_from"]
    return None


def description_text(given, audience, known_at):
    return ("A DERPYBase semantic layer for the %s audience, as known at %s. One tall table is the source of truth; every other "
            "dataset here is generated from it and witnessed against it." % (audience, known_at))


MODEL_INSTRUCTIONS = (
    "Blank is not zero: a NULL dimension value means DERPYBase would show (conflict), (held), (none on anchor date) or "
    "(not recorded) there. Held values are listed in the holds dataset; a question that touches them is partial. Don't "
    "compute a ratio of measures from different datasets by joining them: DERPYBase answers each part on its own grain and "
    "joins the results on shared dimensions. Every value in `tall` is approved; proposed definitions aren't offered.")

FEATURES = [
    ("tall table", "native", "dataset `tall`: one row per approved fact with kind, attribute, value, span, origin and source"),
    ("attribute filtering", "native", "every measure is also a FILTER (WHERE attr = ... AND kind = ...) aggregate on `tall`"),
    ("nested folders", "fallback", "Ossie group_labels are flat: each display path goes as one label, \"Claims/Claim type/Versions\"; "
     "the extension keeps the path rows"),
    ("hierarchies", "fallback", "hierarchy_parent goes in the description (\"Rolls up to ...\") and the extension; Ossie has no hierarchy"),
    ("dimension values", "fallback", "value meanings go in the description and the extension; Ossie has no value labels"),
    ("pairings", "fallback", "use-with and don't-use-with go in ai_context.instructions; an Ossie consumer won't refuse them"),
    ("result states", "fallback", "(conflict), (held), (none on anchor date) and (not recorded) arrive as NULL; the model's "
     "instructions say NULL is not zero"),
    ("two clocks", "fallback", "datasets are the surfaces at their build revision and `tall` and `holds` read at the knowledge "
     "cutoff; asking an Ossie consumer for another cutoff needs DERPYBase"),
    ("query receipts", "blocked", "an Ossie consumer writes no DERPYBase receipt; this export's receipt digest rides in the extension"),
    ("key sets", "blocked", "has(), lacks(), via() and not over the tall table have no Ossie form; run them in DERPYBase"),
    ("provenance", "native", "origin and source are columns of `tall`, so any Ossie tool can filter on them"),
]


# ---------------------------------------------------------------- import

def _exts(obj, vendor=None):
    out = []
    for x in obj.get("nonportable_extensions") or []:
        if vendor is None or x.get("vendor_name") == vendor:
            out.append(x)
    return out


def _ours(obj):
    x = _exts(obj, VENDOR)
    return x[0]["data"] if x else None


def _semname(obj):
    """The DERPYBase name of an object: the name it was sent under, unless a clash sent it under another (place())."""
    d = _ours(obj) or {}
    return d.get("field") or d.get("copy_of") or obj["name"]


def _core(obj):
    return {kk: v for kk, v in obj.items() if kk != "nonportable_extensions"}


def import_doc(doc, at="9999-12-31T23:59:59Z"):
    """An Ossie document as rows (tuples in ROW order), plus a receipt. Rows from our own extension come back exactly
    when their digest matches; edits made elsewhere come back as proposals; anything else is mapped and kept verbatim."""
    rc = _Receipt("import")
    errs = check_doc(doc)
    if errs:
        rc.add("document", "document", "refused", "; ".join(errs))
        return [], rc.done(refused=True)
    ours = _ours(doc)
    gen = (ours or {}).get("generated_from") or {}
    listed = gen.get("objects") or {}
    trusted = bool(ours) and "model" in listed and digest([tuple(r) for r in ours.get("rows") or []]) == listed["model"]
    carried, seen = [], set()
    if trusted:
        for key, obj in _keyed(doc):
            d = _ours(obj)
            if not d or d.get("rows") is None:
                continue
            rs = [tuple(r) for r in d["rows"]]
            if listed.get(key) != digest(rs):
                rc.add(key, "object", "refused", "its rows don't match their digest (edited by hand?): ignored")
                continue
            seen.add(key)
            carried += rs
        for key in sorted(set(listed) - seen):
            if key not in {i["item"] for i in rc.items}:
                rc.add(key, "object", "not applied", "removed in another tool; its rows aren't in this file, so a store "
                       "built from it alone won't have them. The store it came from keeps them")
    elif ours:
        rc.add("DERPYBASE extension", "document", "refused", "the model's rows don't match their digest (edited by hand, or "
               "cut short): ignored, and the file is read as any other Ossie model")
    rows, proposals = [], []
    if trusted:
        rows = list(carried)
        rc.add("DERPYBASE extension", "document", "native", "%d rows restored exactly from %d objects" % (len(rows), len(seen)))
        proposals = _edits(doc, rows, at)
        for p in proposals:
            rc.add(p[0], "edit", "proposed", "%s changed in another tool: %s" % (p[1], p[2]))
        rows += [r for p in proposals for r in p[3]]
        for ds in doc.get("datasets") or []:
            d = _ours(ds)
            if not d or "objects" not in d:
                continue
            have = {x["name"]: x for x in (ds.get("fields") or []) + (ds.get("metrics") or [])}
            added = [n for n in have if n not in d["objects"]]
            for n in sorted(set(d["objects"]) - set(have)):
                key = "%s.%s" % (ds["name"], n)
                rc.items = [i for i in rc.items if i["item"] != key]
                rc.add(key, "edit", "not applied", "removed in another tool; DERPYBase keeps the definition where it came from. "
                       "Retire it there if that was meant")
            if added:
                sub = {"version": doc["version"], "name": doc["name"], "datasets": [{
                    "name": ds["name"], "source": ds["source"],
                    "fields": [x for x in ds.get("fields") or [] if x["name"] in added],
                    "metrics": [x for x in ds.get("metrics") or [] if x["name"] in added]}]}
                sub_rc = _Receipt("import")
                more, _ = _map_foreign(sub, sub_rc, prefix_model=False)
                rows += [r for r in more if not r[0].startswith("kind:")]
                for n in added:
                    rc.add("%s.%s" % (ds["name"], n), "edit", "proposed", "added in another tool: mapped as proposed rows")
        new = _new_objects(doc)
        if new:
            sub = {"version": doc["version"], "name": doc["name"], "datasets": new["datasets"],
                   "relationships": new["relationships"], "metrics": new["metrics"]}
            more, _ = _map_foreign(sub, rc, prefix_model=False)
            rows += more
    else:
        rows, _ = _map_foreign(doc, rc)
    approved = sum(1 for r in rows if r[5] == "approved")
    return rows, rc.done(approved_in_file=approved, row_count=len(rows),
                         note="every row is admitted proposed; approve the ones the file says were approved with a decision")


def _keyed(doc):
    """(key, object) for the model and every object in it; keys are stable names, not positions."""
    yield "model", doc
    for ds in doc.get("datasets") or []:
        yield "dataset:" + ds["name"], ds
        for f in (ds.get("fields") or []) + (ds.get("metrics") or []):
            yield "%s.%s" % (ds["name"], f["name"]), f
    for r in doc.get("relationships") or []:
        yield "rel:" + r["name"], r
    for m in doc.get("metrics") or []:
        yield "metric:" + m["name"], m


def _walk(doc):
    yield doc
    for ds in doc.get("datasets") or []:
        yield ds
        for f in (ds.get("fields") or []) + (ds.get("metrics") or []):
            yield f
    for r in doc.get("relationships") or []:
        yield r
    for m in doc.get("metrics") or []:
        yield m


def _edits(doc, rows, at):
    """Changes another tool made to what we wrote, as proposal rows (spec 21.10): never an overwrite."""
    out = []
    n = 0
    for obj in _walk(doc):
        d = _ours(obj)
        if not d or "core" not in d:
            continue
        was = d["core"]
        name = _semname(obj)
        subject = "field:" + name
        for key, attr in (("display_name", "label"), ("description", "meaning"), ("group_labels", "folders")):
            now = obj.get(key) if key != "group_labels" else (obj.get("extended_metadata") or {}).get("group_labels") or []
            if now is not None and now != was.get(key):
                n += 1
                pid = "proposal:ossie-%04d" % n
                val = now if isinstance(now, str) else _j(now)
                prow = [(pid, sl.P + "subject", subject), (pid, sl.P + "proposed_attr", attr if attr != "meaning" else "term:" + name + " meaning"),
                        (pid, sl.P + "proposed_value", val), (pid, sl.P + "proposed_by", "Ossie file edited in another tool")]
                out.append((pid, key, "%r -> %r" % (was.get(key), now),
                            [(e, a, v, None, None, "proposed", "supplied", "ossie import") for e, a, v in prow]))
    return out


def _new_objects(doc):
    """Objects in a file we wrote that carry no extension of ours: added in another tool."""
    out = {"datasets": [], "relationships": [], "metrics": []}
    for ds in doc.get("datasets") or []:
        if _ours(ds) is None:
            out["datasets"].append(ds)
    for r in doc.get("relationships") or []:
        if _ours(r) is None:
            out["relationships"].append(r)
    for m in doc.get("metrics") or []:
        if _ours(m) is None:
            out["metrics"].append(m)
    return out if any(out.values()) else None


AGG_RE = re.compile(r"^\s*(SUM|COUNT)\s*\(\s*(DISTINCT\s+)?((?:source|[A-Za-z_][A-Za-z0-9_]*)\.)?([A-Za-z_][A-Za-z0-9_]*|\"(?:[^\"]|\"\")+\")\s*\)\s*$", re.I)
CAST_SUM_RE = re.compile(r"^\s*SUM\s*\(\s*CAST\s*\(\s*((?:source|[A-Za-z_][A-Za-z0-9_]*)\.)?([A-Za-z_][A-Za-z0-9_]*|\"(?:[^\"]|\"\")+\")\s+AS\s+DECIMAL\s*\)\s*\)\s*$", re.I)


def _map_foreign(doc, rc, prefix_model=True):
    """Any Ossie model as rows. Each object's Ossie text is kept verbatim (local.ossie.object), so it can go back out
    the way it came in; the mapped rows are what DERPYBase's planner and Studio read."""
    out = []

    def row(e, a, v):
        if v is None:
            return
        out.append((e, a, v if isinstance(v, str) else _j(v), None, None, "proposed", "supplied", "ossie import: " + doc["name"]))

    def keep_verbatim(e, obj, i):
        row(e, P_OSSIE + "object", _core(obj))
        row(e, P_OSSIE + "order", str(i))
        foreign = [x for x in obj.get("nonportable_extensions") or [] if x.get("vendor_name") != VENDOR]
        if foreign:
            row(e, P_OSSIE + "extensions", foreign)
            rc.add(e, "extension", "fallback", "%s extension kept verbatim; DERPYBase doesn't read it" %
                   ", ".join(sorted({x.get("vendor_name", "?") for x in foreign})))

    if prefix_model:
        me = "model:" + doc["name"]
        keep_verbatim(me, {kk: v for kk, v in doc.items() if kk not in ("datasets", "relationships", "metrics")}, 0)
    names = {}
    for ds in doc.get("datasets") or []:
        for f in (ds.get("fields") or []) + (ds.get("metrics") or []):
            names.setdefault(f["name"], []).append(ds["name"])
    for m in doc.get("metrics") or []:
        names.setdefault(m["name"], []).append("")

    def fname(ds, n):
        return n if len(names.get(n, [])) == 1 else ("%s.%s" % (ds, n) if ds else n)

    all_cols = {}
    for i, ds in enumerate(doc.get("datasets") or []):
        kind = "kind:" + ds["name"]
        keep_verbatim(kind, ds, i)
        row(kind, sl.P + "layer", "source")
        row(kind, sl.P + "entity_form", "external table (lives in %s)" % ds["source"])
        if ds.get("description"):
            row(kind, sl.P + "entity_grain", ds["description"])
        rc.add(ds["name"], "dataset", "native", "kind %s; source kept as written: %s" % (ds["name"], ds["source"][:80]))
        cols = all_cols.setdefault(ds["name"], {})
        for j, f in enumerate(ds.get("fields") or []):
            n = fname(ds["name"], f["name"])
            e = "field:" + n
            keep_verbatim(e, f, j)
            row(e, P_OSSIE + "dataset", ds["name"])
            if n != f["name"]:
                row(e, P_OSSIE + "name", f["name"])
            sql = (f.get("expression") or {}).get("sql")
            role = "filter" if f.get("label") == "filter" else ("dimension" if "dimension" in f else "attribute")
            row(e, sl.P + "label", f.get("display_name") or f["name"])
            row(e, sl.P + "role", role)
            row(e, sl.P + "entity_kind", ds["name"])
            if sql and IDENT.match(sql):
                row(e, sl.P + "source_attr", sql)
                row(e, sl.P + "transform", "none")
                cols[f["name"]] = sql
                rc.add(n, "field", "native", "%s.%s" % (ds["name"], sql))
            else:
                row(e, sl.P + "formula", sql or "")
                row(e, sl.P + "status", "not_built")
                rc.add(n, "field", "fallback", "expression kept verbatim, not compiled by the planner: %s" % (sql or "(dialect only)")[:80])
            _term_rows(row, n, f)
            for p in (f.get("extended_metadata") or {}).get("group_labels") or []:
                edge = "edge:folder-%s-%s" % (n, re.sub(r"[^A-Za-z0-9]+", "-", p).strip("-"))
                for a, v in (("from", e), ("kind", sl.P + "in_folder"), ("to", "folder:" + p), ("rule", "display path (Ossie group label)")):
                    row(edge, a, v)
            ctx = f.get("ai_context")
            if ctx:
                _note(row, n, ctx)
        for j, m in enumerate(ds.get("metrics") or []):
            n = fname(ds["name"], m["name"])
            _metric_rows(row, rc, keep_verbatim, n, m, ds["name"], cols, j, "dataset")
    for j, m in enumerate(doc.get("metrics") or []):
        n = fname("", m["name"])
        refs = sorted(set(re.findall(r"\b([A-Za-z_][A-Za-z0-9_]*)\.[A-Za-z_]", (m.get("expression") or {}).get("sql") or "")))
        _metric_rows(row, rc, keep_verbatim, n, m, refs[0] if len(refs) == 1 else None,
                     all_cols.get(refs[0], {}) if len(refs) == 1 else {}, j, "model")
    for i, r in enumerate(doc.get("relationships") or []):
        e = "edge:rel-" + r["name"]
        keep_verbatim(e, r, i)
        row(e, "from", "kind:" + r["from"])
        row(e, "kind", sl.P + "joins")
        row(e, "to", "kind:" + r["to"])
        row(e, "rule", ((r.get("ai_context") or {}).get("instructions") if isinstance(r.get("ai_context"), dict) else r.get("ai_context"))
            or "Ossie relationship %s" % r["name"])
        row(e, sl.P + "cardinality", CARD_IN.get(r.get("cardinality") or "ManyToOne", "many_to_one"))
        to_ds = next((d for d in doc.get("datasets") or [] if d["name"] == r["to"]), {})
        if len(r["from_columns"]) == 1 and list(r["to_columns"]) == list(to_ds.get("primary_key") or []):
            row(e, sl.P + "join_from", r["from_columns"][0])
            rc.add(r["name"], "relationship", "native", "%s.%s -> %s" % (r["from"], r["from_columns"][0], r["to"]))
        else:
            rc.add(r["name"], "relationship", "fallback", "joins on %s = %s, not one key onto the other side's primary key: "
                   "kept verbatim, not walked by the planner (its joins are single keys)" % (r["from_columns"], r["to_columns"]))
    return out, rc


def _term_rows(row, n, f):
    t = "term:" + n
    row(t, "meaning", f.get("description") or "(no description in the Ossie file)")
    row(t, "type", OSSIE_TO_TYPE.get(f.get("datatype"), OSSIE_TO_TYPE.fallback))
    row(t, "owner", "imported from Ossie")


def _note(row, n, ctx):
    text = ctx if isinstance(ctx, str) else " ".join([ctx.get("instructions") or ""] +
                                                      (["Also called: " + ", ".join(ctx["synonyms"])] if ctx.get("synonyms") else []) +
                                                      (["Examples: " + "; ".join(map(str, ctx["examples"]))] if ctx.get("examples") else [])).strip()
    if text:
        e = "note:ossie-" + n
        row(e, sl.P + "subject", "field:" + n)
        row(e, sl.P + "note_kind", "how_to_use")
        row(e, sl.P + "note_text", text)


def _metric_rows(row, rc, keep_verbatim, n, m, ds, cols, j, scope):
    e = "field:" + n
    keep_verbatim(e, m, j)
    row(e, P_OSSIE + "scope", scope)
    if ds:
        row(e, P_OSSIE + "dataset", ds)
    if n != m["name"]:
        row(e, P_OSSIE + "name", m["name"])
    row(e, sl.P + "label", m.get("display_name") or m["name"])
    row(e, sl.P + "role", "measure")
    if ds:
        row(e, sl.P + "entity_kind", ds)
    sql = (m.get("expression") or {}).get("sql") or ""
    hit, cast = AGG_RE.match(sql), CAST_SUM_RE.match(sql)
    def column(qual, name):
        """source.x is a source column as written; an unqualified or dataset-qualified name is a field, which maps to a
        column only when its expression is a plain column."""
        if name.startswith('"'):   # a quoted column (C97R2-07)
            name = name[1:-1].replace('""', '"')
        if (qual or "").lower() == "source.":
            return name
        return cols.get(name)
    is_sum = hit and hit.group(1).upper() == "SUM"
    if hit and ((is_sum and not hit.group(2)) or (not is_sum and hit.group(2))):   # SUM(x) or COUNT(DISTINCT x); never SUM(DISTINCT x)
        col = column(hit.group(3), hit.group(4))
        agg = "sum" if is_sum else "count_distinct"
    elif cast:
        col, agg = column(cast.group(1), cast.group(2)), "sum"
    else:
        col = agg = None
    if col is None:
        agg = None
    if agg and ds:
        row(e, sl.P + "source_attr", col)
        row(e, sl.P + "transform", "none")
        row(e, sl.P + "aggregation", agg)
        row(e, sl.P + "additivity", "additive" if agg == "sum" else "non_additive")
        rc.add(n, "metric", "native", "%s(%s) on %s" % (agg, col, ds))
    else:
        row(e, sl.P + "formula", sql)
        row(e, sl.P + "status", "not_built")
        why = ("AVG doesn't add up across groups; DERPYBase would write it as a ratio of a sum and a count" if
               re.match(r"^\s*AVG\s*\(", sql, re.I) else "outside the planner's operators (sum, count distinct, ratio)")
        rc.add(n, "metric", "fallback", "kept verbatim, not compiled by the planner (%s): %s" % (why, sql[:80]))
    _term_rows(row, n, m)
    if m.get("ai_context"):
        _note(row, n, m["ai_context"])


# ---------------------------------------------------------------- export of imported models (they go back out as they came in)

@sl._audience_output
def export_imported(conn, name=None, audience=None):
    """Re-emit models that came in through import_doc(): each object from its verbatim Ossie text, with DERPYBase's later
    edits (a label or a description changed by an approved row) applied on top. For an audience (NB63 round 5, Antigravity
    known gap), every row comes through sl._gated(), as in layer_rows: an object whose entity the audience can't list
    (a field a steward marked restricted, one with no sensitivity) is left out. With no audience it is the import round
    trip, the file as it came in for whoever holds it (main's roundtrip: a fresh store holding only that file); its raw
    read is the `current` row's raw_in in kernel/rows/audience-sources.csv."""
    if audience is None:
        rows = [tuple(r) for r in conn.execute(SEMANTIC_ROWS).fetchall()]
    else:
        rows = [tuple(r[c] for c in ROW) for r in sl._gated(conn, "current", audience, SEMANTIC_ROWS)]
    ents = {}
    for r in rows:
        ents.setdefault(r[0], {})[_bare(r[1])] = r[2]
    models = sorted(e for e in ents if e.startswith("model:") and "ossie.object" in ents[e])
    if name:
        models = [m for m in models if m == "model:" + name]
    docs = []
    for me in models:
        mname = me[len("model:"):]
        src = "ossie import: " + mname
        mine = {}
        for r in rows:
            if r[7] == src or r[0] == me:
                mine.setdefault(r[0], {})[_bare(r[1])] = r[2]
        doc = json.loads(mine[me]["ossie.object"])
        ext = json.loads(mine[me]["ossie.extensions"]) if "ossie.extensions" in mine[me] else None
        if ext:
            doc["nonportable_extensions"] = ext

        def obj(e):
            o = json.loads(ents[e]["ossie.object"])
            a = ents[e]
            if e.startswith("field:"):
                lbl = a.get("label")
                if lbl and lbl != (o.get("display_name") or o["name"]):
                    o["display_name"] = lbl
                meaning = (ents.get("term:" + e[6:]) or {}).get("meaning")
                if meaning and meaning != "(no description in the Ossie file)" and meaning != o.get("description"):
                    o["description"] = meaning
            if "ossie.extensions" in a:
                o["nonportable_extensions"] = json.loads(a["ossie.extensions"])
            return o

        def ordered(prefix, pred):
            es = [e for e in mine if e.startswith(prefix) and "ossie.object" in mine[e] and pred(mine[e])]
            return sorted(es, key=lambda e: int(mine[e].get("ossie.order", "0")))

        datasets = []
        for ke in ordered("kind:", lambda a: True):
            ds = obj(ke)
            dname = ke[5:]
            ds["fields"] = [obj(e) for e in ordered("field:", lambda a, d=dname: a.get("ossie.dataset") == d and a.get("ossie.scope") is None)]
            mets = [obj(e) for e in ordered("field:", lambda a, d=dname: a.get("ossie.dataset") == d and a.get("ossie.scope") == "dataset")]
            if mets or "metrics" in json.loads(ents[ke]["ossie.object"]):
                ds["metrics"] = mets
            if not ds["fields"] and "fields" not in json.loads(ents[ke]["ossie.object"]):
                ds.pop("fields")
            datasets.append(ds)
        doc["datasets"] = datasets
        rels = [obj(e) for e in ordered("edge:", lambda a: True)]
        mets = [obj(e) for e in ordered("field:", lambda a: a.get("ossie.scope") == "model")]
        if rels:
            doc["relationships"] = rels
        if mets:
            doc["metrics"] = mets
        docs.append(_order_keys(doc))
    return docs


KEY_ORDER = ["version", "name", "description", "ai_context", "source", "primary_key", "unique_keys", "datasets", "fields",
             "relationships", "metrics", "from", "to", "from_columns", "to_columns", "cardinality", "expression", "dimension",
             "label", "display_name", "datatype", "extended_metadata", "nonportable_extensions"]


def _order_keys(o):
    if isinstance(o, dict):
        ks = sorted(o, key=lambda kk: (KEY_ORDER.index(kk) if kk in KEY_ORDER else 99, kk))
        return {kk: _order_keys(o[kk]) for kk in ks}
    if isinstance(o, list):
        return [_order_keys(x) for x in o]
    return o


# ---------------------------------------------------------------- admission

def admit(conn, rows, batch, learned_at):
    """Admit imported rows through the gate as one unit. Nothing is auto-approved: the policy approves no origin."""
    policy = {"name": "ossie-import-v1 (nothing auto-approved)", "auto_approve": ()}
    staged = [(r[0], r[1], r[2], r[3], r[4]) for r in rows]
    by_src = {}
    for r, s in zip(staged, rows):
        by_src.setdefault((s[6] or "supplied", s[7] or "ossie import"), []).append(r)
    out = []
    for i, ((origin, source), rs) in enumerate(sorted(by_src.items())):
        out.append(sl.admit_rows(conn, "%s-%d" % (batch, i), rs, learned_at, origin=origin, source=source, policy=policy))
    return out


# ---------------------------------------------------------------- checks

def check_doc(doc):
    """Structural checks this module needs before reading a document (the full schema check is check_schema)."""
    errs = []
    if not isinstance(doc, dict):
        return ["not an object"]
    for key in ("version", "name", "datasets"):
        if key not in doc:
            errs.append("missing %s" % key)
    names = [d.get("name") for d in doc.get("datasets") or []]
    if len(names) != len(set(names)):
        errs.append("two datasets share a name")
    for r in doc.get("relationships") or []:
        if len(r.get("from_columns") or []) != len(r.get("to_columns") or []):
            errs.append("relationship %s: from_columns and to_columns differ in length" % r.get("name"))
        for side in ("from", "to"):
            if r.get(side) not in names:
                errs.append("relationship %s: %s names no dataset (%s)" % (r.get("name"), side, r.get(side)))
    return errs


def compare_docs(a, b):
    """Name what changed between two Ossie documents, by identity rather than by bytes: datasets, each dataset's set of
    fields and its primary key (ordered), each relationship's ends, cardinality and ORDERED column pairs, and each metric's
    expressions. A schema-valid document can still drop a field or swap a key's target columns (which changes the
    join), so a validator pass is paired with this. Returns a list of differences; empty means the same identities."""
    def ds(doc):
        return {d.get("name"): d for d in doc.get("datasets") or []}

    def rels(doc):
        return {r.get("name"): r for r in doc.get("relationships") or []}

    def mets(doc):
        out = {("model", m.get("name")): m for m in doc.get("metrics") or []}
        for d in doc.get("datasets") or []:
            out.update({(d.get("name"), m.get("name")): m for m in d.get("metrics") or []})
        return out

    def exprs(o):
        e = o.get("expression") or {}
        return sorted((x.get("dialect"), x.get("expression")) for x in e.get("dialects") or []) or [e.get("sql")]

    diffs = []
    da, db = ds(a), ds(b)
    for n in sorted(set(da) ^ set(db), key=str):
        diffs.append("dataset %s only in %s" % (n, "first" if n in da else "second"))
    for n in sorted(set(da) & set(db), key=str):
        fa = {f.get("name") for f in da[n].get("fields") or []}
        fb = {f.get("name") for f in db[n].get("fields") or []}
        for f in sorted(fa ^ fb, key=str):
            diffs.append("dataset %s field %s only in %s" % (n, f, "first" if f in fa else "second"))
        if list(da[n].get("primary_key") or []) != list(db[n].get("primary_key") or []):
            diffs.append("dataset %s primary key %s -> %s" % (n, da[n].get("primary_key"), db[n].get("primary_key")))
    ra, rb = rels(a), rels(b)
    for n in sorted(set(ra) ^ set(rb), key=str):
        diffs.append("relationship %s only in %s" % (n, "first" if n in ra else "second"))
    for n in sorted(set(ra) & set(rb), key=str):
        x, y = ra[n], rb[n]
        if (x.get("cardinality") or "ManyToOne") != (y.get("cardinality") or "ManyToOne"):
            diffs.append("relationship %s cardinality %s became %s" % (n, x.get("cardinality"), y.get("cardinality")))
        if (x.get("from"), x.get("to")) != (y.get("from"), y.get("to")):
            diffs.append("relationship %s ends %s->%s became %s->%s" % (n, x.get("from"), x.get("to"), y.get("from"), y.get("to")))
        px = list(zip(x.get("from_columns") or [], x.get("to_columns") or []))
        py = list(zip(y.get("from_columns") or [], y.get("to_columns") or []))
        if px != py:
            diffs.append("relationship %s column pairs %s became %s" % (n, px, py))
    ma, mb = mets(a), mets(b)
    for k in sorted(set(ma) ^ set(mb), key=str):
        diffs.append("metric %s.%s only in %s" % (k[0], k[1], "first" if k in ma else "second"))
    for k in sorted(set(ma) & set(mb), key=str):
        if exprs(ma[k]) != exprs(mb[k]):
            diffs.append("metric %s.%s expression changed" % k)
    return diffs


def check_schema(doc, schema_path=None):
    """Validate against Apache Ossie's JSON schema (vendored copy, see schema/README.md). Needs jsonschema; returns None
    when it isn't installed, so callers can say the check didn't run instead of saying it passed."""
    try:
        import jsonschema
    except ImportError:
        return None
    path = schema_path or os.path.join(HERE, "schema", "ossie-schema.json")
    with open(path) as f:
        schema = json.load(f)
    v = jsonschema.Draft202012Validator(schema)
    return sorted("%s: %s" % ("/".join(map(str, e.absolute_path)), e.message) for e in v.iter_errors(json.loads(json.dumps(doc))))


# ---------------------------------------------------------------- witness: answer through the Ossie model, compare with plan()

def _ds_sql(ds):
    cols = ", ".join('%s AS "f__%s"' % ((f.get("expression") or {}).get("sql"), f["name"]) for f in ds.get("fields") or [])
    return "(SELECT src.*%s FROM (%s) AS src)" % ((", " + cols) if cols else "", ds["source"])


def ossie_query(doc, metric, dims=(), filters=None, dataset=None):
    """SQL an Ossie consumer would run for one dataset-scoped metric grouped by dimensions reached from its dataset
    along ManyToOne or OneToOne relationships. Written for this module's witness; not a general Ossie engine."""
    dss = {d["name"]: d for d in doc["datasets"]}
    home = dataset or next(d["name"] for d in doc["datasets"] if d["name"] not in ("tall",) and
                           any(_semname(m) == metric and not ((_ours(m) or {}).get("copy_of")) for m in d.get("metrics") or []))
    # A dataset's own metric before a copy of the same name (C97 tall metrics, Codex: a measure named fact_count
    # rode on tall as fact_count_2 with copy_of fact_count, and whichever came first answered for tall's own count).
    # Then the name a metric was sent under, which is what an Ossie consumer reads (PR125 R6, Codex: tall's
    # fact_count_2, the copy of a measure named fact_count, answered with tall's own count or raised StopIteration).
    # A copy's DERPYBase name comes last.
    mets = dss[home].get("metrics") or []
    m = (next((x for x in mets if _semname(x) == metric and not (_ours(x) or {}).get("copy_of")), None)
         or next((x for x in mets if x["name"] == metric), None)
         or next((x for x in mets if _semname(x) == metric), None))
    if m is None:
        raise KeyError("dataset %s has no metric %s" % (home, metric))
    alias, joins = {home: "d0"}, []
    queue = [home]
    while queue:
        cur = queue.pop(0)
        for r in doc.get("relationships") or []:
            if r["from"] == cur and r["to"] not in alias and r.get("cardinality", "ManyToOne") in ("ManyToOne", "OneToOne") and r["to"] != cur:
                alias[r["to"]] = "d%d" % len(alias)
                joins.append("LEFT JOIN %s AS %s ON %s" % (_ds_sql(dss[r["to"]]), alias[r["to"]], " AND ".join(
                    '%s."f__%s" = %s."f__%s"' % (alias[cur], a, alias[r["to"]], b) for a, b in zip(r["from_columns"], r["to_columns"]))))
                queue.append(r["to"])

    def where(f):
        for dsn, al in alias.items():
            x = next((x for x in dss[dsn].get("fields") or [] if _semname(x) == f and not (_ours(x) or {}).get("helper")), None)
            if x:
                return '%s."f__%s"' % (al, x["name"])
        raise KeyError("no dataset reachable from %s has field %s" % (home, f))
    sel = [where(d) for d in dims]
    msql = re.sub(r"\bsource\.", "d0.", m["expression"]["sql"])
    sql = "SELECT %s FROM %s AS d0 %s" % (", ".join(sel + [msql]), _ds_sql(dss[home]), " ".join(joins))
    if filters:
        sql += " WHERE " + " AND ".join("%s = %s" % (where(f), _q(v)) for f, v in filters.items())
    if sel:
        sql += " GROUP BY " + ", ".join(sel)
    return sql


def _norm(v):
    if isinstance(v, str) and v.startswith("(") and v.endswith(")"):
        return None
    if isinstance(v, (int, float)) and not isinstance(v, bool):
        return float(v)
    return v


def witness(conn, doc, requests, audience="internal", known_at=None):
    """Answer each request through the Ossie document and through plan(); report every mismatch. Dimension labels in
    parentheses ((conflict), (held)...) are compared as NULL, since that's what an Ossie consumer sees."""
    out = []
    for req in requests:
        req = dict(req, audience=req.get("audience", audience))
        if known_at:
            req["known_at"] = known_at
        res = sl.plan(conn, req, record=False)
        if not res.get("rows") and "refused" in (res.get("status") or ""):
            out.append({"request": req, "result": "skipped", "detail": res.get("status")})
            continue
        dims, m = req.get("dimensions", []), req["measures"][0]
        try:
            sql = ossie_query(doc, m, dims, req.get("filters"))
        except (KeyError, StopIteration) as e:
            out.append({"request": req, "result": "not answerable from the file", "detail": str(e)})
            continue
        got = _fold([tuple(_norm(v) for v in r) for r in conn.execute(sql).fetchall()], len(dims))
        want = _fold([tuple(_norm(r.get(d)) for d in dims) + (_norm(r.get(m)),) for r in res["rows"]], len(dims))
        ok = got.keys() == want.keys() and all(abs((got[kk] or 0) - (want[kk] or 0)) < 1e-6 and (got[kk] is None) == (want[kk] is None)
                                               for kk in got)
        out.append({"request": req, "result": "match" if ok else "MISMATCH", "rows": len(want),
                    "served_by": (res.get("served_by") or {}).get("surface"), "sql": sql,
                    **({} if ok else {"ossie": sorted(got.items(), key=str)[:8], "planner": sorted(want.items(), key=str)[:8]})})
    return out


def _fold(rows, nd):
    """Rows as {dimension values: measure}. Planner labels that all arrive as NULL in Ossie ((conflict), (held),
    (none on anchor date), (not recorded)) are added up in one NULL group, so the comparison is like for like."""
    acc = {}
    for r in rows:
        key, v = r[:nd], r[nd]
        if key in acc:
            acc[key] = None if (acc[key] is None and v is None) else (acc[key] or 0) + (v or 0)
        else:
            acc[key] = v
    return acc


# ---------------------------------------------------------------- files

def dump(doc, path):
    if path.endswith((".yaml", ".yml")):
        import yaml
        with open(path, "w") as f:
            yaml.safe_dump(doc, f, sort_keys=False, allow_unicode=True, width=120)
    else:
        with open(path, "w") as f:
            json.dump(doc, f, indent=1, ensure_ascii=False)
            f.write("\n")


def load(path):
    with open(path) as f:
        text = f.read()
    if path.endswith((".yaml", ".yml")):
        import yaml
        return yaml.safe_load(text)
    return json.loads(text)


def receipt_md(receipt):
    lines = ["# Ossie %s receipt" % receipt["direction"], "", "%s, Apache Ossie %s." % (receipt["module"], receipt["ossie_version"]), "",
             "Counts: " + ", ".join("%s %d" % kv for kv in sorted(receipt["counts"].items())), "",
             "| Item | Kind | Status | Detail |", "|---|---|---|---|"]
    for i in receipt["items"]:
        lines.append("| %s | %s | %s | %s |" % (i["item"], i["kind"], i["status"], i["detail"].replace("|", "\\|")))
    return "\n".join(lines) + "\n"


def demo_store(plan_change=False, surface_audience="restricted"):
    """The Heronwood demo store, plus one INVENTED claim whose bill kind nobody has defined, so it's held. With
    plan_change, also the demo's invented mid-2025 plan change, which breaks the star's shared-spans assumption."""
    import semantic_demo as d
    conn, _ = d.build()
    if plan_change:
        d.later_batch(conn)
    else:
        e = "hwclm:HW-DEMO-1#1"
        sl.admit_rows(conn, "DEMO-HELD-CLM", [(e, "hw_claim_id", "HW-DEMO-1"), (e, "adj_type", "ORIG"), (e, "member_key", "member:P008"),
                                              (e, "claim_form", "PROF"), (e, "bill_kind", "TELE"), (e, "encounter_flag", "FFS"),
                                              (e, "service_from", "2025-09-15"), (e, "paid_date", "2025-10-20"),
                                              (e, "paid_delta", "64.00")], d.LATER_AT, origin="observed", source="invented demo batch")
    # A new batch retires every surface built before it (spec 18.5). Rebuild and re-witness the ones Ossie reads.
    at = d.LATER_AT
    # Built for the restricted audience, so a file for any audience may use them (the planner's rule).
    sl.build_star(conn, "hwclm", "member", "service_from", "member_key", at, audience=surface_audience)
    sl.build_snowflake(conn, "hwclm", ["provider", "practice"], at, audience=surface_audience)
    sl.build_timeseries(conn, "member", at, audience=surface_audience)
    for s in ("surface:star", "surface:snowflake", "surface:timeseries_member"):
        sl.witness(conn, s, d.WITNESS_REQUESTS, at)
    return conn, d


def main(argv=None):
    import argparse
    ap = argparse.ArgumentParser(description="DERPYBase <-> Apache Ossie")
    sub = ap.add_subparsers(dest="cmd", required=True)
    e = sub.add_parser("export-demo", help="export the Heronwood demo store")
    e.add_argument("out")
    e.add_argument("--audience", default="internal")
    i = sub.add_parser("import", help="read an Ossie file into rows (prints the receipt)")
    i.add_argument("file")
    i.add_argument("--rows", help="write rows as JSON here")
    r = sub.add_parser("roundtrip", help="import an Ossie file into a fresh store and export it again")
    r.add_argument("file")
    r.add_argument("out")
    a = ap.parse_args(argv)
    if a.cmd == "export-demo":
        conn, d = demo_store()
        doc, rec = export(conn, d.LATER_AT, a.audience, name="heronwood_claims")
        rec["schema_check"] = "not run (jsonschema not installed)" if check_schema(doc) is None else (check_schema(doc) or "valid")
        dump(doc, a.out)
        base = os.path.splitext(a.out)[0]
        with open(base + ".receipt.md", "w") as f:
            f.write(receipt_md(rec))
        print("wrote %s and %s.receipt.md: %s" % (a.out, base, rec["counts"]))
    elif a.cmd == "import":
        rows, rec = import_doc(load(a.file))
        print(receipt_md(rec))
        if a.rows:
            with open(a.rows, "w") as f:
                json.dump([list(x) for x in rows], f, indent=0)
    elif a.cmd == "roundtrip":
        conn = k.connect()
        sl.install(conn, "2024-01-01T00:00:00Z")
        install(conn, "2024-01-01T00:00:00Z")
        rows, rec = import_doc(load(a.file))
        if rec.get("refused"):
            print(receipt_md(rec))
            return 2
        admit(conn, rows, "ossie-in", "2024-01-02T00:00:00Z")
        docs = export_imported(conn)
        if not docs and (_ours(load(a.file)) or {}).get("generated_from"):
            # A DERPYBase file comes home as our own rows, exactly. Its datasets were built from the store's facts at
            # its cutoff, and an Ossie file carries definitions, not facts, so a fresh store can't rebuild them.
            print(json.dumps({"refused": "roundtrip", "reason": "this is a DERPYBase export: its %d rows were imported, "
                              "but its datasets need the facts it was built from; re-export from a store that holds them "
                              "(for the Heronwood example: export-demo)" % len(rows),
                              "receipt": [i for i in rec["items"] if i["item"] == "DERPYBASE extension"],
                              "rows_restored": len(rows), "wrote": None}))
            return 2
        if not docs:
            print("nothing to write: the file imported, but holds no model to send back out")
            return 2
        dump(docs[0], a.out)
        print("imported %d rows, wrote %s" % (len(rows), a.out))
    return 0


if __name__ == "__main__":
    sys.exit(main())
