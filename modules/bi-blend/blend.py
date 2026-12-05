#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
# DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
"""T1, metadata on your database (DRAFT): keep DERPYBase's semantic layer as rows bound to the database a team's
Tableau already reads, and publish it into Tableau as a data source that queries that database live.

Design: docs/19-bi-modules.md, section 5. A blend module: nothing the team runs changes. Standard library only; the
Tableau writer is the round trip's (kernel/bi_roundtrip.py), which Tableau Desktop 2026.2 and 2026.3 have opened.

The visible pipeline (spec 15.1). Each step names what it read, what it wrote, and the check that stops it:

  1. connect   URL -> catalog.json          read-only twice over (statement guard + read-only session); no secrets kept
  2. profile   catalog -> profile.csv       aggregates only; small-cell guard (dbconnect.SMALL_CELL)
  3. rows      catalog + profile (+ a semantic layer we already hold) -> metadata.csv
               one row per fact about a table, column, measure, relationship or drill path, with origin and status;
               what's inferred starts 'proposed' and never reaches Tableau until a person approves it
  4. drift     live catalog + metadata.csv -> appended rows: 'held' when what a row describes is gone or changed,
               'proposed' when something new appears. Never overwrites: corrections sit beside originals
  5. publish   approved rows -> .tds (live connection, no credentials), receipt, witness.json computed by the
               database itself, so the numbers Tableau shows can be checked against the source

metadata.csv columns: subject, attr, value, origin, status, note, learned_at. The latest row for a (subject, attr)
wins. Subjects: table:T, column:T.c, measure:T.m, relationship:T.c->U.d, hierarchy:T.name. A subject is held while
its latest '_state' row says held. Origins: catalog (read from the database), db_comment and db_fk (what the owners
declared, approved under policy P-DB-DECLARED), profile, inferred, studio, person.

  python blend.py connect URL OUT [--skip T.c ...]       steps 1-3 (cold start: everything inferred is proposed)
  python blend.py drift URL METADATA.csv                 step 4, appends to METADATA.csv, prints what changed
  python blend.py approve METADATA.csv SUBJECT [ATTR]    a person's approval, as a row
  python blend.py publish URL METADATA.csv OUT [--include-proposed] [--witness MEASURE=T.c ...]   steps 4 and 5
"""
import argparse
import contextlib
import csv
import datetime
import json
import os
import re
import sys
import threading
import xml.etree.ElementTree as ET

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, "..", "..", "kernel"))
import bi_roundtrip as b  # noqa: E402
import dbconnect as dbc  # noqa: E402

ET.register_namespace("user", "http://www.tableausoftware.com/xml/user")   # keep Desktop's own prefix on re-serializing

VERSION = "bi-blend v0.1 (draft)"
FIELDS = ["subject", "attr", "value", "origin", "status", "note", "learned_at"]
STATUSES = ("approved", "proposed", "held")
JSON_ATTRS = {"levels", "value_labels", "hidden", "active"}
POLICY_DECLARED = "P-DB-DECLARED: what the database's owners declared (comments, foreign keys) is their own approved metadata"
# Column names that say "this number isn't additive": a sum of them is refused, not drawn.
NON_ADDITIVE = re.compile(r"(^|_)(rate|ratio|pct|percent|percentage|avg|average|mean|median|share|per|score|index|balance)(_|$)", re.I)
ADDITIVE = re.compile(r"(^|_)(amt|amount|paid|cost|billed|allowed|charge|charges|count|cnt|qty|quantity|units|days|"
                      r"months|mm|revenue|sales|total|hours|minutes|payment|payments|discharges|admissions|visits)(_|$)", re.I)
# ...unless the name also says it's a label, a date part or an extreme: payment_year, visits_rank, max_payment.
NOT_AMOUNT = re.compile(r"(^|_)(year|month|date|type|flag|rank|max|min|status|method|category|class|tier|level|number|num|seq|code)(_|$)", re.I)
# Words a caption keeps in capitals, and short forms it spells out ("drg_desc" reads "DRG description", not "Drg desc").
ABBR = {"id", "drg", "ccn", "ruca", "npi", "icd", "cpt", "hcpcs", "ndc", "zip", "fips", "dob", "pmpm", "icu", "usd", "url", "sku"}
SPELL = {"desc": "description", "descr": "description", "amt": "amount", "qty": "quantity", "cnt": "count", "nbr": "number", "num": "number"}


def now():
    return datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


# ------------------------------------------------------------------------------------------------ rows

def row(subject, attr, value, origin, status="approved", note="", learned_at=None):
    if status not in STATUSES:
        raise ValueError("status must be one of %s" % (STATUSES,))
    if not isinstance(value, str) or attr in JSON_ATTRS or attr.startswith("derpy."):
        value = json.dumps(value, ensure_ascii=False, separators=(",", ":"))
    return {"subject": subject, "attr": attr, "value": value, "origin": origin, "status": status, "note": note or "",
            "learned_at": learned_at or now()}


def decode(attr, value):
    if attr in JSON_ATTRS or attr.startswith("derpy."):
        return json.loads(value)
    return value


def read_rows(path):
    if not os.path.exists(path):
        return []
    with open(path, newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def write_rows(rows, path, append=False):
    new = append and os.path.exists(path)
    with open(path, "a" if new else "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=FIELDS, lineterminator="\n")
        if not new:
            w.writeheader()
        w.writerows(rows)


def current(rows):
    """{subject: {attr: row}}, the latest row per (subject, attr). File order is time order (append-only)."""
    out = {}
    for r in rows:
        out.setdefault(r["subject"], {})[r["attr"]] = r
    return out


def is_held(attrs):
    s = attrs.get("_state")
    return bool(s and s["status"] == "held")


def _position(v):
    try:
        return float(v)
    except (TypeError, ValueError):
        return float("inf")       # sorted() is stable: unplaced items keep the database's order, after placed ones


def usable(r, include_proposed):
    return r["status"] == "approved" or (include_proposed and r["status"] == "proposed")


# ------------------------------------------------------------------------------------------------ step 3: rows

def _caption(name):
    n = re.sub(r"^(fct|fact|dim|d|f|stg|vw)_", "", name)
    n = re.sub(r"_(id|key|code)$", "", n) if not n.endswith(("_id", "_key", "_code")) or "_" in n[:-3] else n
    words = [SPELL.get(w.lower(), w) for w in n.replace("_", " ").split()]
    words = [w.upper() if re.fullmatch(r"(%s)\d*" % "|".join(sorted(ABBR)), w, re.I) else w.lower() for w in words]
    if words and not words[0].isupper():
        words[0] = words[0].capitalize()
    return " ".join(words) or name


def facts_rows(cat, learned_at=None):
    """What the catalog states, as approved facts about the database (origin catalog, db_comment, db_fk)."""
    t0 = learned_at or now()
    out = []
    for t in cat["tables"]:
        out.append(row("table:" + t["name"], "exists", "yes", "catalog", learned_at=t0))
        if t.get("comment"):
            out.append(row("table:" + t["name"], "db_comment", t["comment"], "db_comment", note=POLICY_DECLARED, learned_at=t0))
        for c in t["columns"]:
            s = "column:%s.%s" % (t["name"], c["name"])
            out.append(row(s, "datatype", c["datatype"], "catalog", note="native type %s" % c["native"], learned_at=t0))
            if c.get("comment"):
                out.append(row(s, "db_comment", c["comment"], "db_comment", note=POLICY_DECLARED, learned_at=t0))
        for fk in t["foreign_keys"]:
            if len(fk["columns"]) == 1:
                s = "relationship:%s.%s->%s.%s" % (t["name"], fk["columns"][0], fk["ref_table"], fk["ref_columns"][0])
                out.append(row(s, "cardinality", "many_to_one", "db_fk", note=POLICY_DECLARED, learned_at=t0))
                out.append(row(s, "declared_fk", fk["name"], "db_fk", note=POLICY_DECLARED, learned_at=t0))
    return out


def propose(cat, prof_rows=(), db=None, learned_at=None):
    """Cold start: what a person would otherwise type, inferred from names, types, keys and the profile. Everything
    here is status 'proposed', origin 'inferred', with the reason in the note."""
    t0 = learned_at or now()
    prof = b.ingest_profile(list(prof_rows)) if prof_rows else {"fields": {}, "relationships": {}}
    out = []
    pk_of = {t["name"]: t["primary_key"] for t in cat["tables"]}
    fk_cols = {(t["name"], fk["columns"][0]) for t in cat["tables"] for fk in t["foreign_keys"]}
    for t in cat["tables"]:
        is_fact = bool(t["foreign_keys"]) or t["name"].startswith(("fct_", "fact_"))
        out.append(row("table:" + t["name"], "caption", _caption(t["name"]), "inferred", "proposed", "from the table name", t0))
        for c in t["columns"]:
            s = "column:%s.%s" % (t["name"], c["name"])
            out.append(row(s, "caption", _caption(c["name"]), "inferred", "proposed", "from the column name", t0))
            key_like = c["name"] in t["primary_key"] or (t["name"], c["name"]) in fk_cols or re.search(r"(_id|_key|_code)$", c["name"])
            if c["datatype"] in dbc.NUMERIC and not key_like:
                if NON_ADDITIVE.search(c["name"]):
                    out.append(row(s, "additivity", "non-additive", "inferred", "proposed",
                                   "the name reads as a rate, ratio or average: summing it would mislead", t0))
                    out.append(row(s, "summarize", "none", "inferred", "proposed", "not additive", t0))
                elif ADDITIVE.search(c["name"]) and is_fact and not NOT_AMOUNT.search(c["name"]):
                    p = prof["fields"].get("%s.%s" % (t["name"], c["name"]), {})
                    neg = p.get("negative", 0) or any(x.get("value", "").startswith("negative") for x in p.get("values", []))
                    out.append(row(s, "additivity", "additive", "inferred", "proposed",
                                   "an amount or count on a fact table" + ("; some negative values (adjustments?)" if neg else ""), t0))
                    out.append(row(s, "summarize", "sum", "inferred", "proposed", "additive", t0))
                    m = "measure:%s.%s_total" % (t["name"], c["name"])
                    out.append(row(m, "formula", "sum(%s.%s)" % (t["name"], c["name"]), "inferred", "proposed", "sum of an additive column", t0))
                    out.append(row(m, "caption", "%s (sum)" % _caption(c["name"]), "inferred", "proposed", "", t0))
        if is_fact:
            m = "measure:%s.row_count" % t["name"]
            out.append(row(m, "formula", "count_rows(%s)" % t["name"], "inferred", "proposed", "rows of a fact table", t0))
            out.append(row(m, "caption", "%s rows" % _caption(t["name"]), "inferred", "proposed", "", t0))
    # relationships the database doesn't declare: a column named like another table's single-column key
    declared = {(t["name"], fk["columns"][0]) for t in cat["tables"] for fk in t["foreign_keys"]}
    for t in cat["tables"]:
        for c in t["columns"]:
            if (t["name"], c["name"]) in declared or c["name"] in t["primary_key"]:
                continue
            for u in cat["tables"]:
                if u["name"] == t["name"] or pk_of[u["name"]] != [c["name"]]:
                    continue
                note = "inferred: %s.%s has the name of %s's key" % (t["name"], c["name"], u["name"])
                if db is not None:
                    o = dbc.orphans(db, t["name"], c["name"], u["name"], c["name"])
                    note += "; %s orphan rows (checked in the database)" % dbc._guarded(o)
                s = "relationship:%s.%s->%s.%s" % (t["name"], c["name"], u["name"], c["name"])
                out.append(row(s, "cardinality", "many_to_one", "inferred", "proposed", note, t0))
    return out


def ir_rows(ir, origin="studio", learned_at=None, relation_of=None):
    """A semantic layer we already hold (an interchange model whose table and column names are the database's) as
    rows. Each item keeps the approval it had: Studio's proposed fields stay proposed here."""
    t0 = learned_at or now()
    out = []
    rel = relation_of or (lambda t: t["name"])

    def status(o):
        a = (o.get("derpy") or {}).get("approval")
        return "proposed" if a in ("proposed", "exploration", "draft") else "approved"
    pos = iter(range(10, 100000, 10))     # the authored order, as rows: Tableau sorts by name unless told otherwise
    for t in ir["tables"]:
        tn = rel(t)
        s = "table:" + tn
        out.append(row(s, "caption", t.get("caption") or t["name"], origin, learned_at=t0))
        if t.get("description"):
            out.append(row(s, "description", t["description"], origin, learned_at=t0))
        for c in t["columns"]:
            s = "column:%s.%s" % (tn, c.get("source_column") or c["name"])
            st = status(c)
            for k in ("caption", "description", "folder", "format", "summarize", "hidden", "value_labels"):
                v = c.get(k)
                if v not in (None, "", [], {}) and not (k == "format" and not isinstance(v, str)):
                    out.append(row(s, k, v, origin, st, learned_at=t0))
            out.append(row(s, "position", next(pos), origin, st, learned_at=t0))
            if c.get("summarize") == "sum":
                out.append(row(s, "additivity", "additive", origin, st, learned_at=t0))
            for k, v in (c.get("derpy") or {}).items():
                if v not in (None, "", [], {}):
                    out.append(row(s, "derpy." + k, v, origin, st, learned_at=t0))
        for m in t.get("measures", []):
            if not m.get("formula"):
                continue
            s = "measure:%s.%s" % (tn, m["name"])
            st = status(m)
            for k in ("formula", "caption", "description", "folder", "format", "hidden"):
                v = m.get(k)
                if v not in (None, "", [], {}) and not (k == "format" and not isinstance(v, str)):
                    out.append(row(s, k, v, origin, st, learned_at=t0))
            out.append(row(s, "position", next(pos), origin, st, learned_at=t0))
            for k, v in (m.get("derpy") or {}).items():
                if v not in (None, "", [], {}):
                    out.append(row(s, "derpy." + k, v, origin, st, learned_at=t0))
        for h in t.get("hierarchies", []):
            s = "hierarchy:%s.%s" % (tn, h["name"])
            out.append(row(s, "levels", h["levels"], origin, learned_at=t0))
            if h.get("folder"):
                out.append(row(s, "folder", h["folder"], origin, learned_at=t0))
    for r in ir["relationships"]:
        s = "relationship:%s.%s->%s.%s" % (r["from_table"], r["from_column"], r["to_table"], r["to_column"])
        out.append(row(s, "cardinality", r.get("cardinality") or "many_to_one", origin, learned_at=t0))
        out.append(row(s, "active", bool(r.get("active", True)), origin, learned_at=t0))
        if r.get("role"):
            out.append(row(s, "role", r["role"], origin, learned_at=t0))
    return out


# ------------------------------------------------------------------------------------------------ step 4: drift

def _parse_rel(subject):
    m = re.match(r"relationship:([^.]+)\.(.+)->([^.]+)\.(.+)$", subject)
    return m.groups() if m else None


def formula_refs(formula):
    """('table', 'column') pairs and [measure] names a typed formula reads."""
    cols = re.findall(r"\b(?:sum|count_distinct|min|max)\(\s*([^().\[\]]+?)\.([^().\[\],]+?)\s*\)", formula)
    tabs = re.findall(r"\bcount_rows\(\s*([^().\[\]]+?)\s*\)", formula)
    meas = re.findall(r"\[([^\]]+)\]", formula)
    return [(a.strip(), c.strip()) for a, c in cols], [t.strip() for t in tabs], [m.strip() for m in meas]


def drift(rows, cat, learned_at=None):
    """Compare what the rows describe with what the database has now. Returns new rows to append:
      held      a column or table that's gone, a column whose type changed, a relationship whose end is gone
      approved  _state back to approved when a held subject is whole again (the database came back)
      proposed  a column the rows don't know yet (with its catalog facts)
    A measure reading a held column is held at publish time, derived, so it frees itself when the column returns."""
    t0 = learned_at or now()
    cur = current(rows)
    live = {t["name"]: {c["name"]: c for c in t["columns"]} for t in cat["tables"]}
    out = []

    def set_state(subject, held, why):
        attrs = cur.get(subject, {})
        if held and not is_held(attrs):
            out.append(row(subject, "_state", "held", "catalog", "held", why, t0))
        elif not held and is_held(attrs) and attrs["_state"]["origin"] == "catalog":
            out.append(row(subject, "_state", "approved", "catalog", "approved", "back in the database: " + why, t0))
    for subject, attrs in cur.items():
        kind, _, name = subject.partition(":")
        if kind == "table":
            set_state(subject, name not in live, "table %s is not in the database" % name if name not in live else name)
        elif kind == "column":
            tn, cn = name.split(".", 1)
            if tn not in live or cn not in live[tn]:
                set_state(subject, True, "column %s is not in the database" % name)
                continue
            want = attrs.get("datatype")
            have = live[tn][cn]["datatype"]
            if want and want["origin"] == "catalog" and want["value"] != have:
                set_state(subject, True, "type changed from %s to %s" % (want["value"], have))
            else:
                set_state(subject, False, name)
        elif kind == "relationship":
            p = _parse_rel(subject)
            gone = [x for x in ((p[0], p[1]), (p[2], p[3])) if x[0] not in live or x[1] not in live[x[0]]]
            set_state(subject, bool(gone), ("%s.%s is not in the database" % gone[0]) if gone else name)
        elif kind == "hierarchy":
            tn, hn = name.split(".", 1)
            lv = attrs.get("levels")
            missing = [l for l in decode("levels", lv["value"])] if lv else []
            missing = [l for l in missing if tn not in live or l not in live[tn]]
            set_state(subject, bool(missing), ("level %s is not in the database" % missing[0]) if missing else name)
    for t in cat["tables"]:
        if "table:" + t["name"] not in cur:
            out.append(row("table:" + t["name"], "exists", "yes", "catalog", "approved", "new in the database", t0))
            out.append(row("table:" + t["name"], "caption", _caption(t["name"]), "inferred", "proposed", "new table", t0))
        for c in t["columns"]:
            s = "column:%s.%s" % (t["name"], c["name"])
            if s not in cur:
                out.append(row(s, "datatype", c["datatype"], "catalog", "approved", "new in the database; native type %s" % c["native"], t0))
                out.append(row(s, "caption", _caption(c["name"]), "inferred", "proposed", "new column, not yet described", t0))
            elif "datatype" not in cur[s]:
                out.append(row(s, "datatype", c["datatype"], "catalog", "approved", "native type %s" % c["native"], t0))
            if c.get("comment") and (cur.get(s, {}).get("db_comment") or {}).get("value") != c["comment"]:
                out.append(row(s, "db_comment", c["comment"], "db_comment", "approved", POLICY_DECLARED, t0))
        if t.get("comment") and (cur.get("table:" + t["name"], {}).get("db_comment") or {}).get("value") != t["comment"]:
            out.append(row("table:" + t["name"], "db_comment", t["comment"], "db_comment", "approved", POLICY_DECLARED, t0))
        for fk in t["foreign_keys"]:
            if len(fk["columns"]) == 1:
                s = "relationship:%s.%s->%s.%s" % (t["name"], fk["columns"][0], fk["ref_table"], fk["ref_columns"][0])
                if "declared_fk" not in cur.get(s, {}):
                    out.append(row(s, "declared_fk", fk["name"], "db_fk", "approved", POLICY_DECLARED, t0))
                card = cur.get(s, {}).get("cardinality")
                if not card or card["status"] != "approved":
                    out.append(row(s, "cardinality", "many_to_one", "db_fk", "approved", POLICY_DECLARED, t0))
    # a rename looks like one described column gone and one new column of the same type in the same table: propose
    # the remap, so a person can keep every field and measure that read it (Tableau's own field names stay put)
    for t in cat["tables"]:
        tn = t["name"]
        gone = [s for s, a in cur.items() if s.startswith("column:%s." % tn) and s.split(".", 1)[1] not in live[tn]
                and "renamed_to" not in a]
        new = [c for c in t["columns"] if "column:%s.%s" % (tn, c["name"]) not in cur]
        for s in gone:
            dt = (cur[s].get("datatype") or {}).get("value")
            same = [c for c in new if c["datatype"] == dt]
            olds = [g for g in gone if (cur[g].get("datatype") or {}).get("value") == dt]
            if dt and len(same) == 1 and len(olds) == 1:
                out.append(row(s, "renamed_to", same[0]["name"], "inferred", "proposed",
                               "same table, same type, and the only such pair: approve to keep every field and measure that read %s"
                               % s.split(":", 1)[1], t0))
    return out


# ------------------------------------------------------------------------------------------------ step 5: build and publish

def build_ir(rows, cat, include_proposed=False):
    """The interchange model Tableau gets: the database decides what exists; approved rows decide what it means.
    Returns (ir, report). report lists, per subject: held, proposed (left out), refused (a rule said no), bare
    (exists in the database, not yet described) and kept database comments."""
    cur = current(rows)
    rep = {"held": [], "proposed": [], "refused": [], "bare": [], "db_comments": [], "used": 0}
    live = {t["name"]: t for t in cat["tables"]}

    def val(subject, attr, default=None):
        r = cur.get(subject, {}).get(attr)
        if not r:
            return default
        if not usable(r, include_proposed):
            if r["status"] == "proposed" and not r["origin"] == "catalog":
                rep["proposed"].append({"subject": subject, "attr": attr, "value": r["value"], "note": r["note"]})
            return default
        rep["used"] += 1
        return decode(attr, r["value"])

    def held(subject):
        if is_held(cur.get(subject, {})):
            rep["held"].append({"subject": subject, "why": cur[subject]["_state"]["note"]})
            return True
        return False
    live_cols = {(t["name"], c["name"]) for t in cat["tables"] for c in t["columns"]}
    remap = {}          # (table, new column) -> old column, from approved renamed_to rows
    for s, attrs in cur.items():
        r = attrs.get("renamed_to")
        if s.startswith("column:") and r and r["status"] == "approved":
            tn, old = s.split(":", 1)[1].split(".", 1)
            if (tn, r["value"]) in live_cols and (tn, old) not in live_cols:
                remap[(tn, r["value"])] = old
    old_to_new = {(tn, old): new for (tn, new), old in remap.items()}
    caption_of = {}
    ir = b.new_ir(cat["database"].get("dbname") or cat["database"].get("file") or "database",
                  origin={"kind": "blend", "database": cat["database"], "by": VERSION})
    tables_in = []
    order_of = {}
    for t in cat["tables"]:
        s = "table:" + t["name"]
        if held(s):
            continue
        cap = val(s, "caption") or t["name"]
        if cap in caption_of.values():          # two tables may not share a caption: the model names tables by it
            cap = "%s (%s)" % (cap, t["name"])
        caption_of[t["name"]] = cap
        desc = val(s, "description")
        if t.get("comment"):
            rep["db_comments"].append(s)
            desc = (desc + "\n" if desc else "") + "Database comment: " + t["comment"]
        it = {"name": cap, "description": desc, "columns": [], "measures": [], "hierarchies": [],
              "source": {"kind": "db", "tableau_relation": t["name"], "tableau_table": "[%s].[%s]" % ((cat["database"].get("schema") or "public").replace("]", "]]"), t["name"].replace("]", "]]")),
                         "db_table": t["name"]}}
        for c in t["columns"]:
            s = "column:%s.%s" % (t["name"], c["name"])
            if (t["name"], c["name"]) in remap:   # renamed in the database, remap approved: its old rows describe it
                s = "column:%s.%s" % (t["name"], remap[(t["name"], c["name"])])
            elif held(s):
                continue
            col = {"name": c["name"], "source_column": c["name"], "datatype": c["datatype"]}
            described = False
            for k in ("caption", "description", "folder", "format", "summarize", "hidden", "value_labels"):
                v = val(s, k)
                if v is not None:
                    col[k] = v
                    described = described or k in ("caption", "description")
            add = val(s, "additivity")
            if col.get("summarize") not in (None, "none") and add == "non-additive":
                rep["refused"].append({"subject": s, "why": "summarize %s on a non-additive column: left as a dimension" % col["summarize"]})
                col["summarize"] = "none"
            derpy = {}
            for attr, r in cur.get(s, {}).items():
                if attr.startswith("derpy.") and usable(r, include_proposed):
                    derpy[attr[6:]] = decode(attr, r["value"])
            if add:
                derpy["additivity"] = add
            if c.get("comment"):
                rep["db_comments"].append(s)
                col["description"] = (col.get("description") + "\n" if col.get("description") else "") + "Database comment: " + c["comment"]
                described = True
            if derpy:
                col["derpy"] = derpy
            if not described:
                rep["bare"].append(s)
            it["columns"].append(col)
            order_of[(t["name"], "c", c["name"])] = _position(val(s, "position"))
        tables_in.append((t, it))
        ir["tables"].append(it)
    # measures: approved formulas whose every column exists, isn't held, and is additive where the formula sums it
    held_cols = {(s.split(":", 1)[1].split(".", 1)[0], s.split(":", 1)[1].split(".", 1)[1])
                 for s, a in cur.items() if s.startswith("column:") and is_held(a)} - set(old_to_new)

    def remapped(f):
        for (tn, old), new in old_to_new.items():
            f = re.sub(r"\b%s\.%s(\s*\))" % (re.escape(tn), re.escape(old)), "%s.%s\\1" % (tn, new), f)
        return f
    have = {(t["name"], c["name"]) for t, it in tables_in for c in it["columns"]}
    measures = {}
    for s, attrs in cur.items():
        if not s.startswith("measure:") or "formula" not in attrs:
            continue
        tn, mn = s.split(":", 1)[1].split(".", 1)
        if held(s):
            continue
        f = val(s, "formula")
        if f is None:
            continue
        if tn not in caption_of:
            rep["held"].append({"subject": s, "why": "its table %s isn't published" % tn})
            continue
        f = remapped(f)
        cols, tabs, _meas = formula_refs(f)
        gone = [c for c in cols if c in held_cols or c not in have] + [t for t in tabs if t not in caption_of]
        if gone:
            g = gone[0]
            rep["held"].append({"subject": s, "why": "reads %s, which is %s" % (".".join(g) if isinstance(g, tuple) else g,
                                                                                "held" if g in held_cols else "not in the database")})
            continue
        def non_additive(c):
            r = cur.get("column:%s.%s" % (c[0], remap.get(c, c[1])), {}).get("additivity")
            return bool(r and usable(r, include_proposed) and r["value"] == "non-additive")
        bad = [c for c in cols if re.search(r"\bsum\(\s*%s\.%s\s*\)" % (re.escape(c[0]), re.escape(c[1])), f) and non_additive(c)]
        if bad:
            rep["refused"].append({"subject": s, "why": "sums %s.%s, which is non-additive" % bad[0]})
            continue
        measures[(tn, mn)] = f
    # a measure that reads a held or refused measure is held too, until nothing changes
    cap_of_m = {k: (lambda r: decode("caption", r["value"]) if r and usable(r, include_proposed) else None)(
        cur["measure:%s.%s" % k].get("caption")) for k in measures}
    names = {mn for (_t, mn) in measures} | {c for c in cap_of_m.values() if c}
    changed = True
    while changed:
        changed = False
        for k, f in list(measures.items()):
            missing = [m for m in formula_refs(f)[2] if m not in names]
            if missing:
                rep["held"].append({"subject": "measure:%s.%s" % k, "why": "reads [%s], which isn't published" % missing[0]})
                del measures[k]
                names.discard(k[1])
                names.discard(cap_of_m.get(k))
                changed = True
    by_table = {t["name"]: it for t, it in tables_in}
    for (tn, mn), f in sorted(measures.items()):
        s = "measure:%s.%s" % (tn, mn)
        if tn not in by_table:
            continue
        m = {"name": mn, "formula": _rename(f, caption_of)}
        for k in ("caption", "description", "folder", "format", "hidden"):
            v = val(s, k)
            if v is not None:
                m[k] = v
        derpy = {a[6:]: decode(a, r["value"]) for a, r in cur[s].items() if a.startswith("derpy.") and usable(r, include_proposed)}
        if derpy:
            m["derpy"] = derpy
        by_table[tn]["measures"].append(m)
        order_of[(tn, "m", mn)] = _position(val(s, "position"))
    # the authored order (position rows), then the database's order for anything nobody placed
    for tn, it in by_table.items():
        it["columns"].sort(key=lambda c, tn=tn: order_of[(tn, "c", c["name"])])
        it["measures"].sort(key=lambda m, tn=tn: order_of[(tn, "m", m["name"])])
    seq = sorted(order_of, key=lambda k: order_of[k])      # stable: unplaced items keep catalog order
    ir["origin"]["field_order"] = [[caption_of[tn], kind, nm] for tn, kind, nm in seq if tn in by_table]
    for s, attrs in cur.items():
        if s.startswith("hierarchy:") and not held(s):
            tn, hn = s.split(":", 1)[1].split(".", 1)
            lv = val(s, "levels")
            if not lv:
                continue
            lv = [old_to_new.get((tn, l), l) for l in lv]
            if tn in by_table and all(l in {c["name"] for c in by_table[tn]["columns"]} for l in lv):
                by_table[tn]["hierarchies"].append({"name": hn, "levels": lv, "folder": val(s, "folder")})
            else:
                rep["held"].append({"subject": s, "why": "a level or its table isn't published"})
    for s, attrs in cur.items():
        p = _parse_rel(s) if s.startswith("relationship:") else None
        if not p or held(s):
            continue
        card = val(s, "cardinality")
        if card is None:
            continue
        p = (p[0], old_to_new.get((p[0], p[1]), p[1]), p[2], old_to_new.get((p[2], p[3]), p[3]))
        if (p[0], p[1]) not in have or (p[2], p[3]) not in have:
            rep["held"].append({"subject": s, "why": "an end isn't published"})
            continue
        active = val(s, "active", True)
        ir["relationships"].append({"from_table": caption_of[p[0]], "from_column": p[1], "to_table": caption_of[p[2]],
                                    "to_column": p[3], "cardinality": card, "active": active, "cross_filter": "single",
                                    "role": val(s, "role")})
        # the many side's key is hidden, as Tableau modellers do by hand: the dimension's own field is the one to use,
        # so the pane doesn't list "Payer" twice (unless a row says otherwise)
        fk = next((c for c in by_table[p[0]]["columns"] if c["name"] == p[1]), None)
        if fk is not None and val("column:%s.%s" % (p[0], p[1]), "hidden") is None:
            fk["hidden"] = True
    # One caption, one field: Tableau lists a data source's fields in one pane, so "Total payments" the column and
    # "Total payments" the measure can't both carry the name. A field nobody has captioned shows its database name and
    # keeps it; then measures keep theirs, then visible columns, then hidden ones. The loser says it's the column (when
    # the winner is in its own table) or which table it's from.
    taken, rep["recaptioned"] = {}, []
    fields = [(1, it, m, "m") for it in ir["tables"] for m in it["measures"]]
    fields += [(3 if c.get("hidden") else 2, it, c, "c") for it in ir["tables"] for c in it["columns"]]
    fields = [(0 if not f.get("caption") else rank, it, f, kind) for rank, it, f, kind in fields]
    renamed_measures = []
    for rank, it, f, kind in sorted(fields, key=lambda x: x[0]):
        cap = f.get("caption") or f["name"]
        if rank and cap.lower() in taken:
            was = cap
            first = "%s (column)" % was if kind == "c" and taken[was.lower()] == it["name"] else "%s (%s)" % (was, it["name"])
            for cap in [first, "%s (%s)" % (was, it["name"]), "%s (column)" % was] + ["%s (%s %d)" % (was, it["name"], i) for i in range(2, 99)]:
                if cap.lower() not in taken:
                    break
            f["caption"] = cap
            rep["recaptioned"].append({"field": "%s.%s" % (it["source"]["db_table"], f["name"]), "from": was, "to": cap})
            if kind == "m":
                renamed_measures.append((was, cap))
        taken.setdefault(cap.lower(), it["name"])
    # a formula that named a measure by the caption it just lost follows it to the new one
    all_measures = [m for it in ir["tables"] for m in it["measures"]]
    for was, cap in renamed_measures:
        if any(was in (m["name"], m.get("caption")) for m in all_measures):
            continue                     # another measure answers to that exact name: references meant it all along
        for m in all_measures:
            if m.get("formula"):
                m["formula"] = m["formula"].replace("[%s]" % was, "[%s]" % cap)
    remapped_subjects = {"column:%s.%s" % k for k in old_to_new}
    for s, attrs in cur.items():          # held subjects the database no longer has never reached a loop above
        if is_held(attrs) and s not in remapped_subjects:
            rep["held"].append({"subject": s, "why": attrs["_state"]["note"]})
    # dedupe report entries (val() can be asked twice for the same row)
    for k in ("proposed", "held", "refused"):
        seen, keep = set(), []
        for x in rep[k]:
            key = json.dumps(x, sort_keys=True)
            if key not in seen:
                seen.add(key)
                keep.append(x)
        rep[k] = keep
    rep["db_comments"] = sorted(set(rep["db_comments"]))
    rep["remapped"] = ["%s.%s -> %s" % (tn, old, new) for (tn, old), new in sorted(old_to_new.items())]
    return ir, rep


def _rename(formula, caption_of):
    """Formulas in rows name database tables; the model names tables by caption."""
    def sub(m):
        return "%s(%s%s" % (m.group(1), caption_of.get(m.group(2).strip(), m.group(2).strip()), m.group(3))
    return re.sub(r"\b(sum|count_distinct|min|max|count_rows)\(\s*([^().\[\],]+?)(\s*[.)])", sub, formula)


TABLEAU_CLASS = {"postgres": "postgres"}


def tableau_connection(dbfacts, server=None):
    """The named connection Tableau Desktop saves for a live database source, without username or password:
    Desktop asks for them on open. SQLite has no built-in Tableau connector, so it's refused with the reason."""
    kind = dbfacts.get("kind")
    if kind not in TABLEAU_CLASS:
        raise ValueError("Tableau has no built-in connector for %s; publish from Postgres (SQL Server and Snowflake are next, "
                         "doc 19 T5), or use the CSV round trip (doc 14)" % kind)
    host, port = dbfacts["server"], dbfacts["port"]
    if server:          # where Tableau should connect, when that isn't where DERPYBase read (a replica, a tunnel)
        host, _, p = server.partition(":")
        port = int(p) if p else 5432
    name = "postgres." + b._uid("blend", host, dbfacts["dbname"]).replace("-", "")[:28]
    nc = ET.Element("named-connection", {"caption": host, "name": name})
    ET.SubElement(nc, "connection", {"authentication": "username-password", "class": "postgres", "dbname": dbfacts["dbname"],
                                     "odbc-native-protocol": "", "one-time-sql": "", "port": str(port),
                                     "server": host, "sslmode": dbfacts.get("sslmode") or "", "username": ""})
    return ET.tostring(nc, encoding="unicode")


_REMOTE_PG = {"smallint": "2", "integer": "3", "bigint": "20", "real": "4", "double precision": "5", "boolean": "11"}


_KERNEL_SPLIT = b.tableau_split
_SPLIT_LOCK = threading.RLock()


def _measure_facts(part, m, seen=()):
    """The fact tables a measure reads, following measure references ([paid] -> sum(Claim.paid_amt))."""
    cols, tabs, meas = formula_refs(m.get("formula") or "")
    out = {t for t, _ in cols} | set(tabs)
    for name in meas:
        for t in part["tables"]:
            mm = next((x for x in t.get("measures", []) if x["name"] == name), None)
            if mm is not None and name not in seen:
                out |= _measure_facts(part, mm, seen + (name,))
    facts = {r["from_table"] for r in part["relationships"]}
    return out & facts


def _reach(part, fact):
    """Tables a fact reaches through active relationships (itself included)."""
    keep, todo = {fact}, [fact]
    while todo:
        n = todo.pop()
        for r in part["relationships"]:
            if r["from_table"] == n and r.get("active", True) and r["to_table"] not in keep:
                keep.add(r["to_table"])
                todo.append(r["to_table"])
    return keep


def one_part(ir):
    """Every fact and the dimensions they reach, as one Tableau data source (multi-fact relationships). A table no
    approved relationship links to a fact stays out (and unplaced() names it), as it does in the split. A measure that
    reads several facts gets a caveat naming the only tables it can be split by: in a multi-fact data source a fact
    repeats its total on every row of a dimension it can't reach (Tableau's own docs), and a filter there doesn't
    reach it either."""
    if b.is_tree(ir):
        return [ir]
    part = json.loads(json.dumps(ir, default=str))
    facts = sorted({r["from_table"] for r in part["relationships"]})
    keep = set().union(*(_reach(part, f) for f in facts)) if facts else set()
    part["tables"] = [t for t in part["tables"] if t["name"] in keep]
    part["relationships"] = [r for r in part["relationships"] if r["from_table"] in keep and r["to_table"] in keep]
    part["_multi_fact"] = True
    caps = {t["name"]: t["name"] for t in part["tables"]}
    for t in part["tables"]:
        for m in t.get("measures", []):
            fs = _measure_facts(part, m)
            if len(fs) < 2:
                continue
            shared = set.intersection(*(_reach(part, f) for f in fs)) - fs
            m["_shared"] = sorted(shared)
            d = m.setdefault("derpy", {})
            d["how_to_use"] = []      # "split by ..." advice written for the split model doesn't hold here; the caveat says what does
            d["caveats"] = [
                "In this data source it reads %s, so split or filter it only by fields from %s. Any other field sits on "
                "one fact only, and the other fact repeats its total on every row." % (" and ".join(sorted(fs)), ", ".join(caps[x] for x in sorted(shared)) or "none")] + list(d.get("caveats") or [])
    return [part]


@contextlib.contextmanager
def several_facts(on=True):
    """T1c: one Tableau data source holding every fact table, related through the dimensions they share (Tableau
    2024.2.1 and later: multi-fact relationships, "multiple base tables"). Each measure aggregates on its own fact at
    the viz's grain before they meet, so a measure that reads two facts (PMPM: paid over member months) travels as a
    plain calculation instead of being left out.

    The round trip's writer splits a model with several facts into one data source per fact (bi_roundtrip
    tableau_split), which is right for Tableau before 2024.2. Rather than change the kernel, this swaps the split for
    one_part() while the writers run, under a lock so a concurrent caller can't see the swap, and restores it even on
    an error; several_facts(False) inside it brings the split back. A `split=` option in the kernel is the cleaner
    home once the semantic-layer architecture work agrees (doc 19 T1c)."""
    with _SPLIT_LOCK:
        prev = b.tableau_split
        b.tableau_split = one_part if on else _KERNEL_SPLIT
        try:
            yield
        finally:
            b.tableau_split = prev


def _inline_calcs(root):
    """A multi-fact data source can't publish nested calculations (Tableau's docs), so a calculation that refers to
    another is written with the other's formula inline: ([Calculation_1]) / ([Calculation_2]) becomes
    (SUM([paid_amt])) / (SUM([mm_any]))."""
    calcs = {c.get("name"): c.find("calculation") for c in root.iter("column") if c.find("calculation") is not None}
    def expand(f, depth=0):
        if depth > 8:
            return f
        def sub(m):
            ref = m.group(2)
            if ref not in calcs:
                return m.group(0)
            inner = "(%s)" % expand(calcs[ref].get("formula"), depth + 1)
            return inner if m.group(1) and m.group(3) else (m.group(1) or "") + inner + (m.group(3) or "")
        return re.sub(r"(\()?(\[Calculation_[^\]]+\])(\))?", sub, f)
    for c in calcs.values():
        c.set("formula", expand(c.get("formula") or ""))


def to_live_tds(ir, cat, server=None):
    """{file name: .tds text}, one per Tableau data source part (a model with several facts is split, as the round
    trip does, doc 14 section 4). The connection is the team's database; nothing is extracted."""
    ir = dict(ir, origin=dict(ir["origin"], tableau_connection=tableau_connection(cat["database"], server)))
    out = {}
    for part in b.tableau_split(ir):
        root = ET.fromstring(b.to_tds(part))
        _live_fixups(root, part, cat)
        out[b._safe_file(part["name"]) + ".tds"] = b._xml_text(root)
    return out


def to_live_twb(ir, cat, server=None, witness=()):
    """The hand-off: one workbook holding every data source part, live on the team's database, with one check sheet
    per witness request. On the machine with Tableau: open it, compare the sheets with witness.json, then
    Server > Publish Workbook (or Publish Data Source for each), or upload it through the web client. Nothing is
    done in Tableau before that; everything before it happened here."""
    ir = dict(ir, origin=dict(ir["origin"], tableau_connection=tableau_connection(cat["database"], server)))
    cap = {t["source"]["db_table"]: t["name"] for t in ir["tables"]}
    checks = []
    for m, by in witness:
        tn, _, cn = by.partition(".")
        checks.append((m, "%s.%s" % (cap.get(tn, tn), cn)))
    sheets = b.tableau_sheets(ir, checks) if checks else None
    root = ET.fromstring(b.to_twb(ir, sheets=sheets))
    for part, ds in zip(b.tableau_split(ir), root.find("datasources").findall("datasource")):
        _live_fixups(ds, part, cat)
    return b._xml_text(root)


def _live_fixups(root, part, cat):
    """What a live database source needs beyond the round trip's writer: no CSV reader attributes, Postgres remote
    types, and the data pane in our order."""
    native = {(t["name"], c["name"]): c["native"] for t in cat["tables"] for c in t["columns"]}
    for rec in root.iter("metadata-record"):
        if rec.get("class") == "capability":      # the CSV reader's attributes don't belong on a database source
            for at in rec.findall("attributes"):
                rec.remove(at)
        elif rec.get("class") == "column":
            parent = (rec.findtext("parent-name") or "").strip("[]")
            nat = native.get((parent, rec.findtext("remote-name")), "")
            code = _REMOTE_PG.get(nat) or ("131" if nat.startswith("numeric") else None)
            if code:
                rec.find("remote-type").text = code
    if part.get("_multi_fact"):
        _inline_calcs(root)
    data_pane_order(root, part)


# How a drill path is named inside a folder: Tableau's schema allows type="drillpath" but publishes no example, so this
# is the one guess in the data pane; BEAST-Claude's native check (TEST-STEPS BL-2) confirms or flips it.
DRILLPATH_ITEM = "[%s]"


def data_pane_order(ds, part):
    """Tableau's data pane, in our order and as nested as its format allows (twb schema 2026.3):
    - order: <layout dim-ordering="ordinal" measure-ordering="ordinal"> (Data Source Order instead of alphabetic) and a
      custom <field-sort-info> listing every field in the authored order, so nobody types "01 " in front of a name;
    - nesting: <folder> has no child folders, so a nested path reads "Cost / Paid"; a drill path can sit *inside* a
      folder (folder-item type="drillpath"), which gives one real second level with its levels in order;
    - folders are written in the order of their first field, for the Tableau versions that honour document order."""
    names = b.tableau_names(part)
    want_order = []
    for tn, kind, nm in (part.get("origin") or {}).get("field_order", []):
        if not any(t["name"] == tn for t in part["tables"]):
            continue
        want_order.append("[%s]" % (names.get((tn, nm)) if kind == "c" else b.tableau_measure_name(part, tn, nm)))
    shown = {c.get("name"): c for c in ds.findall("column")
             if c.get("caption") and c.get("hidden") != "true" and c.get("datatype") != "table"}
    rank = {n: i for i, n in enumerate([n for n in want_order if n in shown] + [n for n in shown if n not in want_order])}
    cols = sorted(shown.values(), key=lambda c: rank[c.get("name")])
    lay = ds.find("layout")
    if lay is not None:
        lay.set("dim-ordering", "ordinal")
        lay.set("measure-ordering", "ordinal")
        fsi = ET.Element("field-sort-info", {"field-sort-order-type": "custom-order", "field-sort-order": "ascending"})
        for c in cols:
            ET.SubElement(fsi, "field-sort-custom-order", {"field": c.get("name")})
        kids = list(ds)
        ds.insert(kids.index(lay) + 1, fsi)
    fc = next((e for e in ds if e.tag.endswith("folders-common")), None)
    dp = ds.find("drill-paths")
    paths = {p.get("name"): [f.text for f in p.findall("field")] for p in (dp if dp is not None else [])}
    want = {}
    for t in part["tables"]:
        for h in t.get("hierarchies", []):
            if h.get("folder") and h["name"] in paths:
                want[h["name"]] = b.tableau_folder(h["folder"])
    if want and fc is None:
        fc = ET.Element(next((e.tag for e in ds if e.tag.endswith("drill-paths")), "drill-paths").replace("drill-paths", "folders-common"))
        ds.insert(list(ds).index(dp) + 1, fc)
    if fc is None:
        return
    for hn, fname in want.items():
        f = next((f for f in fc.findall("folder") if f.get("name") == fname), None)
        if f is None:
            f = ET.SubElement(fc, "folder", {"name": fname})
        ET.SubElement(f, "folder-item", {"name": DRILLPATH_ITEM % hn, "type": "drillpath"})

    def first(f):
        rs = [rank.get(it.get("name"), 1e9) if it.get("type") == "field" else
              min([rank.get(x, 1e9) for x in paths.get(it.get("name")[1:-1] if DRILLPATH_ITEM == "[%s]" else it.get("name"), [])] or [1e9])
              for it in f.findall("folder-item")]
        return (min(rs or [1e9]), f.get("name"))
    for f in fc.findall("folder"):
        items = f.findall("folder-item")
        for it in items:
            f.remove(it)
        items = [it for it in items if it.get("type") != "field" or it.get("name") in shown]   # hidden fields stay out
        if not items:
            fc.remove(f)
            continue
        for it in sorted(items, key=lambda it: (it.get("type") != "drillpath", rank.get(it.get("name"), 1e9))):
            f.append(it)
    folders = sorted(fc.findall("folder"), key=first)
    for f in folders:
        fc.remove(f)
    for f in folders:
        fc.append(f)


# ------------------------------------------------------------------------------------------------ witness: by the database

def _measure(ir, name):
    for t in ir["tables"]:
        for m in t.get("measures", []):
            if name in (m["name"], m.get("caption")):
                return t, m
    raise KeyError(name)


def db_witness(db, ir, requests):
    """Expected results computed by the team's database, for each (measure, 'Table.column'): what a correct Tableau
    sheet must show. Every value of the grouping column appears, so a group with no eligible rows reads 'no eligible
    result' rather than vanishing, and fact rows whose key is NULL or matches nothing appear as '(null)', as Tableau's
    relationships show them. States: 'value', 'zero', 'no eligible result'; there's no 'partial', because a plain
    warehouse carries no holds. Small-cell guard: a group built from fewer than SMALL_CELL fact rows is written as
    'suppressed', never as its value."""
    dbname = {t["name"]: t["source"]["db_table"] for t in ir["tables"]}
    checks = []
    for mname, by in requests:
        _t, m = _measure(ir, mname)
        gt, gc = by.split(".", 1)
        gtable = next(t for t in ir["tables"] if gt in (t["name"], t["source"]["db_table"]))
        groups = [r["g"] for r in db.query("SELECT DISTINCT %s AS g FROM %s" % (dbc.qi(gc), db.rel(gtable["source"]["db_table"])))]

        def leaf(node):
            fact = next(t for t in ir["tables"] if t["name"] == node["table"])
            frel = db.rel(fact["source"]["db_table"])
            if fact is gtable:
                key, join = "f.%s" % dbc.qi(gc), ""
            else:
                r = next((r for r in ir["relationships"] if r["from_table"] == fact["name"] and r["to_table"] == gtable["name"]
                          and r.get("active", True)), None)
                if r is None:
                    raise ValueError("%s doesn't reach %s" % (fact["name"], by))
                key = "d.%s" % dbc.qi(gc)
                join = " LEFT JOIN %s d ON d.%s = f.%s" % (db.rel(dbname[gtable["name"]]), dbc.qi(r["to_column"]), dbc.qi(r["from_column"]))
            agg = {"count_rows": "COUNT(*)", "sum": "SUM(f.%s)", "count_distinct": "COUNT(DISTINCT f.%s)", "min": "MIN(f.%s)",
                   "max": "MAX(f.%s)"}[node["op"]]
            if "%s" in agg:
                agg = agg % dbc.qi(node["column"])
            rows = db.query("SELECT %s AS g, %s AS v, COUNT(*) AS n FROM %s f%s GROUP BY %s" % (key, agg, frel, join, key))
            for r in rows:
                sizes[r["g"]] = min(sizes.get(r["g"], 10 ** 12), int(r["n"]))
            return {r["g"]: (None if r["v"] in (None, "") else float(r["v"])) for r in rows}

        def calc(node):
            if node["op"] == "measure":
                return calc(b.parse_formula(ir, _measure(ir, node["measure"])[1]["formula"]))
            if node["op"] == "ratio":
                a, c = calc(node["args"][0]), calc(node["args"][1])
                return {g: (None if a.get(g) is None or not c.get(g) else a[g] / c[g]) for g in set(a) | set(c)}
            return leaf(node)
        sizes = {}
        vals = calc(b.parse_formula(ir, m["formula"]))
        if None in vals or None in sizes:
            groups = list(groups) + [None]
        res = {}
        for g in sorted(set(groups), key=lambda x: (x is None, str(x))):
            v = vals.get(g)
            label = "(null)" if g is None else str(g)
            if 0 < sizes.get(g, 0) < dbc.SMALL_CELL:
                res[label] = {"value": None, "state": "suppressed (fewer than %d rows)" % dbc.SMALL_CELL}
                continue
            if v is not None and node_is_count(m["formula"]):
                v = int(v)
            res[label] = {"value": None if v is None else round(v, 10), "state": "no eligible result" if v is None
                          else "zero" if v == 0 else "value"}
        checks.append({"measure": m.get("caption") or m["name"], "by": by, "results": res,
                       "sql_dialect": db.dialect})
    return {"by": VERSION, "database": dbc.safe_url(getattr(db, "_libpq", "")) if db.dialect == "postgres" else db.facts(),
            "note": "Computed by the database itself with plain GROUP BY queries. Open the data source in Tableau, build the "
                    "same grouping, and compare values and states. Not yet compared inside Tableau.",
            "checks": checks}


def node_is_count(formula):
    return formula.strip().startswith(("count_rows(", "count_distinct("))


# ------------------------------------------------------------------------------------------------ receipt and review

def unplaced(ir):
    """Tables no Tableau data source part carries: nothing approved links them to a fact, so the split leaves them out."""
    kept = {t["name"] for p in b.tableau_split(ir) for t in p["tables"]}
    return [t["name"] for t in ir["tables"] if t["name"] not in kept]


def blend_receipt(ir, rep, parts, multi_fact=False):
    r = b.receipt(ir, "tableau")
    items = list(r["items"])
    if multi_fact:
        part = b.tableau_split(ir)[0]
        items = [i for i in items if i["item"] != "model shape"]      # the kernel's split note doesn't apply
        facts = sorted({x["from_table"] for x in part["relationships"]})
        items.append({"item": "data source", "status": "fallback", "why": "one data source with %d fact tables (%s) related through "
                      "the dimensions they share, written for Tableau 2024.2.1 or later (multi-fact relationships); not yet opened "
                      "in Desktop. Earlier versions can't open it: publish without --several-facts for them" % (len(facts), ", ".join(facts))})
        for t in part["tables"]:
            for m in t.get("measures", []):
                if "_shared" not in m:
                    continue
                for u in part["tables"]:
                    if u["name"] in m["_shared"]:
                        continue
                    items.append({"item": "%s.[%s] by %s fields" % (t["name"], m.get("caption") or m["name"], u["name"]),
                                  "status": "fallback", "why": "%s isn't shared by every fact this reads, so in a multi-fact data source "
                                  "Tableau repeats one fact's total on every row; the description names what it can be split by" % u["name"]})
    for tn in unplaced(ir):
        items.append({"item": tn, "status": "blocked", "why": "no approved relationship links it to a fact table; approve one "
                                                             "(see review.md) and it's published"})
    for h in rep["held"]:
        items.append({"item": h["subject"], "status": "blocked", "why": "held: " + h["why"]})
    for x in rep["refused"]:
        items.append({"item": x["subject"], "status": "blocked", "why": "refused: " + x["why"]})
    for s in rep["db_comments"]:
        items.append({"item": s, "status": "native", "why": "the database's own comment is kept beside DERPYBase's description"})
    r["items"] = items
    r["counts"] = {k: sum(1 for i in items if i["status"] == k) for k in ("native", "fallback", "blocked")}
    r["blend"] = {"live_connection": True, "several_facts": bool(multi_fact), "parts": parts, "bare_columns": rep["bare"], "proposed_left_out": len(rep["proposed"]),
                  "held": len(rep["held"]), "refused": len(rep["refused"]), "rows_used": rep["used"],
                  "recaptioned": rep.get("recaptioned", [])}
    r["tested"] = ("Written by %s. Checked by tools/bi-check/tableau_shape_check.py, not yet opened in Tableau Desktop "
                   "against a live database." % VERSION)
    return r


def review_md(rows, rep, cat):
    """What a person needs to decide, in plain words, with the command that records each decision as a row."""
    cur = current(rows)
    out = ["# Metadata review: %s" % (cat["database"].get("dbname") or cat["database"].get("file")), "",
           "Everything below is a proposal or a hold. Nothing here reaches Tableau until it's approved. To approve, run "
           "`python blend.py approve metadata.csv SUBJECT [ATTR]` (that appends a row; nothing is overwritten).", ""]
    if rep["held"]:
        out += ["## Held (%d)" % len(rep["held"]), "", "These were described before, and the database changed under them. "
                "They're left out of Tableau until the database or the description is fixed.", ""]
        out += ["- `%s`: %s" % (h["subject"], h["why"]) for h in rep["held"]] + [""]
    if rep["refused"]:
        out += ["## Refused by a rule (%d)" % len(rep["refused"]), ""] + ["- `%s`: %s" % (x["subject"], x["why"]) for x in rep["refused"]] + [""]
    props = {}
    for p in rep["proposed"]:
        props.setdefault(p["subject"], []).append(p)
    if props:
        out += ["## Proposed (%d subjects)" % len(props), ""]
        for s in sorted(props):
            bits = []
            for p in props[s]:
                v = p["value"]
                bits.append("%s = %s%s" % (p["attr"], v if len(v) < 90 else v[:87] + "...", " (%s)" % p["note"] if p["note"] else ""))
            out.append("- `%s`: %s" % (s, "; ".join(bits)))
        out.append("")
    if rep["bare"]:
        out += ["## In the database, not yet described (%d)" % len(rep["bare"]), "",
                "Tableau gets these with their database names and no description; numbers among them aren't summed by default.", ""]
        out += ["- `%s`" % s for s in rep["bare"]] + [""]
    if rep["db_comments"]:
        out += ["## The database's own comments, kept (%d)" % len(rep["db_comments"]), ""]
        for s in rep["db_comments"]:
            out.append("- `%s`: %s" % (s, cur.get(s, {}).get("db_comment", {}).get("value", "")))
        out.append("")
    return "\n".join(out)


def approve(path, subject, attr=None, who="person"):
    rows = read_rows(path)
    cur = current(rows).get(subject)
    if not cur:
        raise KeyError("no rows for %s" % subject)
    new = []
    for a, r in cur.items():
        if (attr is None or a == attr) and r["status"] in ("proposed", "held"):
            new.append(dict(r, status="approved", origin=who, note="approved by %s" % who, learned_at=now()))
            m = re.match(r"type changed from (\w+) to (\w+)$", r["note"]) if a == "_state" else None
            if m:      # accepting a held type change accepts the new type, or the next drift check would hold it again
                new.append(row(subject, "datatype", m.group(2), "catalog", "approved", "new type accepted by %s" % who))
    write_rows(new, path, append=True)
    return new


TYPED_ATTRS = {"table": {"caption", "description"},
               "column": {"caption", "description", "folder", "format", "summarize", "hidden", "value_labels", "position", "additivity"},
               "measure": {"formula", "caption", "description", "folder", "format", "hidden", "position"},
               "relationship": {"cardinality", "active", "role"},
               "hierarchy": {"levels", "folder"}}
TYPED_SUBJECT = {"table": r"[^.:]+", "column": r"[^.:]+\.[^.:]+", "measure": r"[^.:]+\.[^.:]+", "hierarchy": r"[^.:]+\..+",
                 "relationship": r"[^.:]+\.[^.:]+->[^.:]+\.[^.:]+"}
TYPED_VALUES = {"summarize": {"sum", "none", "avg", "min", "max", "count", "count_distinct"}, "additivity": {"additive", "non-additive", "semi-additive"},
                "cardinality": {"many_to_one", "one_to_one", "one_to_many", "many_to_many"}}
RESERVED_ORIGINS = {"catalog", "db_comment", "db_fk", "inferred", "studio", "tableau"}


def add_rows(path, rows_csv, who="person"):
    """A person's own rows (subject, attr, value), appended as approved: the way to type a measure, a caption or a
    drill path without editing metadata.csv by hand. Only what a person describes can be typed: what the database
    states (types, existence, keys) and holds can't, so a typed row never releases a hold. All of it is checked before
    any of it is written."""
    if who in RESERVED_ORIGINS or not who.strip():
        raise ValueError("nothing added: '%s' is an origin DERPYBase writes itself; say who typed these" % who)
    with open(rows_csv, newline="", encoding="utf-8-sig") as f:
        rd = csv.DictReader(f)
        if not {"subject", "attr", "value"} <= set(rd.fieldnames or ()):
            raise ValueError("nothing added: the first line must name the columns subject, attr, value")
        typed = list(rd)
    if not typed:
        raise ValueError("nothing added: no rows under the header")
    new, bad = [], []
    for i, r in enumerate(typed, 2):
        s, a, v = (r.get("subject") or "").strip(), (r.get("attr") or "").strip(), r.get("value")
        kind, _, rest = s.partition(":")
        if kind not in TYPED_SUBJECT or not re.fullmatch(TYPED_SUBJECT[kind], rest):
            bad.append("line %d: subject %r: use table:T, column:T.c, measure:T.name, hierarchy:T.name or relationship:T.c->U.d" % (i, s))
            continue
        if a not in TYPED_ATTRS[kind] and not (a.startswith("derpy.") and kind in ("column", "measure")):
            bad.append("line %d: %s can't be typed for a %s; it takes %s" % (i, a or "(no attr)", kind, ", ".join(sorted(TYPED_ATTRS[kind]))))
            continue
        if v in (None, ""):
            bad.append("line %d: %s of %s has no value" % (i, a, s))
            continue
        if a in JSON_ATTRS or a.startswith("derpy."):
            try:
                v = json.loads(v)
            except ValueError:
                bad.append("line %d: %s of %s isn't valid JSON: %s" % (i, a, s, v))
                continue
            if (a in ("hidden", "active") and not isinstance(v, bool)) or (a == "levels" and not (isinstance(v, list) and v and all(isinstance(x, str) for x in v))) \
                    or (a == "value_labels" and not isinstance(v, dict)):
                bad.append("line %d: %s of %s: hidden and active are true or false, levels a list of column names, value_labels an object" % (i, a, s))
                continue
        elif a == "position" and _position(v) == float("inf"):
            bad.append("line %d: position of %s must be a number, not %s" % (i, s, v))
            continue
        elif a in TYPED_VALUES and v not in TYPED_VALUES[a]:
            bad.append("line %d: %s of %s must be one of %s" % (i, a, s, ", ".join(sorted(TYPED_VALUES[a]))))
            continue
        new.append(row(s, a, v, who, note="typed by %s" % who))
    if bad:
        raise ValueError("nothing added:\n" + "\n".join(bad))
    write_rows(new, path, append=True)
    return new


# ------------------------------------------------------------------------------------------------ CLI

def step(n, what, read, wrote, check):
    print("%d. %-8s read %s; wrote %s; check: %s" % (n, what, read, wrote, check))


def cmd_connect(a):
    os.makedirs(a.out, exist_ok=True)
    db = dbc.connect(a.url)
    cat = dbc.catalog(db)
    json.dump(cat, open(os.path.join(a.out, "catalog.json"), "w"), indent=1)
    step(1, "connect", dbc.safe_url(a.url), "catalog.json (%d tables)" % len(cat["tables"]), "read-only session, statement guard")
    prof = dbc.profile(db, cat, skip=set(a.skip or ()))
    dbc.write_profile(prof, os.path.join(a.out, "profile.csv"))
    step(2, "profile", "catalog", "profile.csv (%d rows)" % len(prof), "values seen fewer than %d times held back" % dbc.SMALL_CELL)
    rows = facts_rows(cat) + propose(cat, prof, db)
    write_rows(rows, os.path.join(a.out, "metadata.csv"))
    ir, rep = build_ir(rows, cat)
    open(os.path.join(a.out, "review.md"), "w").write(review_md(rows, rep, cat))
    step(3, "rows", "catalog + profile", "metadata.csv (%d rows), review.md" % len(rows),
         "%d proposals wait for a person" % len({p["subject"] for p in rep["proposed"]}))


def cmd_drift(a):
    db = dbc.connect(a.url)
    cat = dbc.catalog(db)
    new = drift(read_rows(a.metadata), cat)
    write_rows(new, a.metadata, append=True)
    for r in new:
        print("%-9s %s %s: %s" % (r["status"], r["subject"], r["attr"], r["note"]))
    step(4, "drift", "the live catalog + metadata.csv", "%d rows appended" % len(new), "a gone or changed column is held, never guessed")
    return new


def publish(url, metadata, out, include_proposed=False, witness=(), synthetic=False, tableau_server=None, multi_fact=False):
    os.makedirs(out, exist_ok=True)
    db = dbc.connect(url)
    cat = dbc.catalog(db)
    new = drift(read_rows(metadata), cat)
    write_rows(new, metadata, append=True)
    rows = read_rows(metadata)
    ir, rep = build_ir(rows, cat, include_proposed=include_proposed)
    ir["synthetic"] = bool(synthetic)     # invented data says so in every caption and receipt (doc 14)
    with several_facts(multi_fact):
        files = to_live_tds(ir, cat, tableau_server)
        files[b._safe_file(ir["name"]) + " - open me in Tableau.twb"] = to_live_twb(ir, cat, tableau_server, witness)
        rec = blend_receipt(ir, rep, sorted(files), multi_fact)
    try:          # files the last publish here wrote and this one doesn't (the split's per-fact files, say) go
        with open(os.path.join(out, "receipt.json")) as f:
            old = json.load(f).get("blend", {}).get("parts", [])
    except (OSError, ValueError):
        old = []
    for name in old:
        if name not in files and os.path.basename(name) == name and name.endswith((".tds", ".twb")):
            try:
                os.remove(os.path.join(out, name))
            except OSError:
                pass
    for name, text in files.items():
        with open(os.path.join(out, name), "w", encoding="utf-8", newline="\n") as f:
            f.write(text)
    with open(os.path.join(out, "receipt.json"), "w") as f:
        json.dump(rec, f, indent=1)
    with open(os.path.join(out, "review.md"), "w") as f:
        f.write(review_md(rows, rep, cat))
    wit = db_witness(db, ir, witness) if witness else None
    if wit:
        with open(os.path.join(out, "witness.json"), "w") as f:
            json.dump(wit, f, indent=1, default=str)
    return {"ir": ir, "report": rep, "files": files, "receipt": rec, "witness": wit, "drift": new, "catalog": cat}


def cmd_publish(a):
    w = [tuple(x.split("=", 1)) for x in a.witness or ()]
    r = publish(a.url, a.metadata, a.out, a.include_proposed, w, a.synthetic, a.tableau_server, a.several_facts)
    step(4, "drift", "live catalog", "%d rows appended" % len(r["drift"]), "held, not guessed")
    step(5, "publish", "approved rows", ", ".join(sorted(r["files"])) + ", receipt.json, review.md" + (", witness.json" if w else ""),
         "%d held and %d refused left out; %d proposals wait" % (len(r["report"]["held"]), len(r["report"]["refused"]),
                                                              len({p["subject"] for p in r["report"]["proposed"]})))


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sp = p.add_subparsers(dest="cmd", required=True)
    c = sp.add_parser("connect")
    c.add_argument("url")
    c.add_argument("out")
    c.add_argument("--skip", nargs="*", help="T.c or T.* whose values are never read")
    d = sp.add_parser("drift")
    d.add_argument("url")
    d.add_argument("metadata")
    ap = sp.add_parser("approve")
    ap.add_argument("metadata")
    ap.add_argument("subject")
    ap.add_argument("attr", nargs="?")
    ad = sp.add_parser("add", help="append a person's rows from a CSV of subject, attr, value")
    ad.add_argument("metadata")
    ad.add_argument("rows")
    ad.add_argument("--who", default="person")
    pb = sp.add_parser("publish")
    pb.add_argument("url")
    pb.add_argument("metadata")
    pb.add_argument("out")
    pb.add_argument("--include-proposed", action="store_true")
    pb.add_argument("--witness", nargs="+", action="extend", help="MEASURE=Table.column (repeat the flag or list several)")
    pb.add_argument("--synthetic", action="store_true", help="the data is invented: say SYNTHETIC in every caption")
    pb.add_argument("--tableau-server", help="host[:port] Tableau should connect to, when it isn't the host in URL")
    pb.add_argument("--several-facts", action="store_true", help="T1c: one data source with every fact table, related through "
                    "shared dimensions (Tableau 2024.2 or later), so measures that read two facts travel")
    a = p.parse_args(argv)
    if a.cmd == "connect":
        cmd_connect(a)
    elif a.cmd == "drift":
        cmd_drift(a)
    elif a.cmd == "approve":
        for r in approve(a.metadata, a.subject, a.attr):
            print("approved %s %s" % (r["subject"], r["attr"]))
    elif a.cmd == "add":
        try:
            print("added %d rows as %s" % (len(add_rows(a.metadata, a.rows, a.who)), a.who))
        except ValueError as e:
            sys.exit(str(e))
    else:
        cmd_publish(a)


if __name__ == "__main__":
    main()
