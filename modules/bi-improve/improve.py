# SPDX-License-Identifier: Apache-2.0
# DERPYbase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
"""T1b · Your Tableau semantic layer, improved (DRAFT).

A blend module. A team's semantic layer already lives in Tableau, as published data sources. This reads one (.tds,
.tdsx, or a data source inside a .twb), keeps it as rows, says what the data pane is missing, proposes the rest
(from the semantic layer DERPYBase holds for the same database, and from plain rules), lets a person or an LLM fill
in what's left, and writes the **same file back** with the approved metadata. Every Tableau field name stays as it
was, so every workbook built on the data source keeps working. Nothing else in the file changes.

Pipeline (spec 15.1), each step with a check and a known-bad input in test_improve.py:

  1. read      FILE -> inventory: fields (Tableau name, caption, type, folder, description, calculation, the database
               column it reads), tables, relationships, drill paths, order.
  2. rows      inventory -> rows.csv: one row per fact, origin "tableau", approved (it's the team's own).
  3. propose   rows + the semantic layer we hold (optional) -> proposed rows; issues.md says what's wrong today.
  4. fill      for a person or an LLM: fill.csv lists what's still blank; `accept` appends what they wrote, proposed.
  5. write     approved rows -> FILE (same container, same name) + receipt.json + review.md. Refused if any field
               name, calculation, connection or relationship would change.

Rows use blend.py's model (subject, attr, value, origin, status, note, learned_at; latest row wins; append only).
Subjects: field:<Tableau name>, drill:<name>. What a row may set on a field is closed: caption, description,
folder, hidden, position, value_labels. Anything else is refused, named in the report.

Standard library only.
"""
import argparse
import csv
import io
import json
import os
import re
import sys
import zipfile
import xml.etree.ElementTree as ET

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "bi-blend"))
import blend  # noqa: E402

b = blend.b
VERSION = "bi-improve v0.1 (draft)"
USER_NS = "http://www.tableausoftware.com/xml/user"
ET.register_namespace("user", USER_NS)

WRITABLE = ("caption", "description", "folder", "hidden", "position", "value_labels")
PREFIX = re.compile(r"^\s*(\d{1,3})([a-z])?(?:[.)\-_:]\s*|\s+)(?=\S)")          # "01 Payer", "1. Measures", "01b Name"
ZZ = re.compile(r"^\s*z{2,}[\s._-]*", re.I)                                         # "zz Other": sort-to-the-end hack
NUMERIC = {"integer", "real"}
_FROM_LOCAL = {"integer": "int64", "real": "double", "string": "string", "date": "date", "datetime": "datetime", "boolean": "boolean"}
# Tableau's datasource children, in its schema's order: new elements go where the schema expects them
ORDER = ["repository-location", "connection", "overridable-settings", "aliases", "column", "column-instance", "group",
         "drill-paths", "folders-common", "folders-parameters", "actions", "extract", "layout", "style",
         "semantic-values", "date-options", "default-date-format", "default-sorts", "field-sort-info", "object-graph"]


# ------------------------------------------------------------------------------------------------ 1. read

def load(path):
    """{'path', 'kind', 'root', 'ds', 'zip': {member: bytes}, 'inner'}. For a .twb, the first data source with a
    connection that isn't Parameters."""
    kind = os.path.splitext(path)[1].lower().lstrip(".")
    members, inner = {}, None
    if kind in ("tdsx", "twbx"):
        with zipfile.ZipFile(path) as z:
            for n in z.namelist():
                members[n] = z.read(n)
        inner = next(n for n in members if n.endswith((".tds", ".twb")) and "/" not in n.strip("/"))
        text = members[inner].decode("utf-8")
    else:
        with open(path, encoding="utf-8") as f:
            text = f.read()
    root = ET.fromstring(text)
    if root.tag == "datasource":
        ds = root
    else:
        ds = next(d for d in root.iter("datasource") if d.find("connection") is not None and d.get("name") != "Parameters")
    return {"path": path, "kind": kind, "root": root, "ds": ds, "zip": members, "inner": inner, "text": text}


def _unbr(s):
    return s[1:-1] if s and s.startswith("[") and s.endswith("]") else s


def _text(el):
    return "".join(r.text or "" for r in el.iter("run")).strip() if el is not None else ""


def inventory(ds):
    """What the data pane holds, read from the file. Fields keep their Tableau names exactly."""
    conn = ds.find("connection")
    objects = {}
    og = ds.find("object-graph")
    if og is not None:
        for o in og.findall("objects/object"):
            rel = o.find("properties/relation")
            objects[o.get("id")] = {"caption": o.get("caption"), "relation": rel.get("name") if rel is not None else None}
    recs = {}
    for rec in (conn.findall("metadata-records/metadata-record") if conn is not None else []):
        if rec.get("class") != "column":
            continue
        local = _unbr(rec.findtext("local-name"))
        oid = _unbr(rec.findtext("object-id") or "")
        recs[local] = {"remote": rec.findtext("remote-name"), "relation": _unbr(rec.findtext("parent-name") or ""),
                       "table": (objects.get(oid) or {}).get("caption") or _unbr(rec.findtext("parent-name") or ""),
                       "local_type": rec.findtext("local-type") or "string"}
    cols = {_unbr(c.get("name")): c for c in ds.findall("column")}
    folder_of, folders = {}, []
    fc = next((e for e in ds if e.tag.endswith("folders-common")), None)
    for f in (fc.findall("folder") if fc is not None else []):
        folders.append(f.get("name"))
        for it in f.findall("folder-item"):
            if it.get("type") == "field":
                folder_of[_unbr(it.get("name"))] = f.get("name")
    fields = []
    names = list(recs) + [n for n in cols if n not in recs]
    for i, n in enumerate(names):
        c = cols.get(n)
        if c is not None and c.get("datatype") == "table":
            continue
        r = recs.get(n, {})
        calc = c.find("calculation") if c is not None else None
        lt = r.get("local_type") or (c.get("datatype") if c is not None else "string")
        al = c.find("aliases") if c is not None else None
        fields.append({
            "name": n, "caption": c.get("caption") if c is not None else None,
            "kind": "calc" if calc is not None else "column",
            "formula": calc.get("formula") if calc is not None else None,
            "role": c.get("role") if c is not None else ("measure" if lt in NUMERIC else "dimension"),
            "aggregation": c.get("aggregation") if c is not None else None,
            "datatype": _FROM_LOCAL.get(c.get("datatype") if c is not None and c.get("datatype") else lt, "string"),
            "hidden": c is not None and c.get("hidden") == "true",
            "description": _text(c.find("desc")) if c is not None else "",
            "value_labels": {a.get("key"): a.get("value") for a in al.findall("alias")} if al is not None else {},
            "folder": folder_of.get(n), "relation": r.get("relation"), "remote": r.get("remote"), "table": r.get("table"),
            "order": i})
    rels = []
    if og is not None:
        for rel in og.findall("relationships/relationship"):
            ops = [_unbr(e.get("op")) for e in rel.iter("expression") if e.get("op") not in ("=", "AND", None)]
            if len(ops) == 2:
                rels.append(tuple(ops))
    drills = [{"name": p.get("name"), "levels": [_unbr(f.text) for f in p.findall("field")]} for p in ds.findall("drill-paths/drill-path")]
    lay = ds.find("layout")
    return {"name": ds.get("caption") or ds.get("formatted-name"), "fields": fields, "folders": folders,
            "relationships": rels, "drills": drills, "tables": [o["caption"] for o in objects.values()],
            "ordering": (lay.get("dim-ordering") if lay is not None else "alphabetic") or "alphabetic"}


# ------------------------------------------------------------------------------------------------ 2. rows

def their_rows(inv, learned_at=None):
    """The data source as it is, as rows: origin tableau, approved (it's the team's own work)."""
    t0 = learned_at or blend.now()
    out = []
    for f in inv["fields"]:
        s = "field:" + f["name"]
        out.append(blend.row(s, "_exists", f["kind"], "tableau", note="%s.%s" % (f["relation"], f["remote"]) if f["remote"] else (f["formula"] or ""), learned_at=t0))
        for a in ("caption", "description", "folder"):
            if f.get(a):
                out.append(blend.row(s, a, f[a], "tableau", learned_at=t0))
        if f["hidden"]:
            out.append(blend.row(s, "hidden", True, "tableau", learned_at=t0))
        if f["value_labels"]:
            out.append(blend.row(s, "value_labels", f["value_labels"], "tableau", learned_at=t0))
    for d in inv["drills"]:
        out.append(blend.row("drill:" + d["name"], "levels", d["levels"], "tableau", learned_at=t0))
    return out


# ------------------------------------------------------------------------------------------------ 3. propose

def strip_prefix(s):
    """('Payer', 1.0) for '01 Payer'; ('Payer Name', 1.02) for '01b Payer Name'; (s, None) when there's none."""
    if not s:
        return s, None
    m = PREFIX.match(s)
    if m:
        n = float(m.group(1)) + ((ord(m.group(2)) - 96) / 100 if m.group(2) else 0)
        return s[m.end():].strip(), n
    z = ZZ.match(s)
    if z and z.end() < len(s):
        return s[z.end():].strip(), 999.0
    return s, None


def pretty(name):
    """paid_amt -> Paid amt. Only for names that are plainly database names."""
    if not re.fullmatch(r"[a-z][a-z0-9_]*", name or ""):
        return None
    return name.replace("_", " ").strip().capitalize()


def issues(inv):
    """What makes this data pane harder to use than it needs to be, field by field."""
    out = []
    shown = [f for f in inv["fields"] if not f["hidden"]]
    for f in shown:
        cap = f["caption"] or f["name"]
        if strip_prefix(cap)[1] is not None:
            out.append({"kind": "number prefix", "subject": f["name"], "why": "%r carries a number to force its place in an A-to-Z list" % cap})
        if not f["description"]:
            out.append({"kind": "no description", "subject": f["name"], "why": "nothing shows on hover"})
        elif len(f["description"]) < 25:
            out.append({"kind": "thin description", "subject": f["name"], "why": "%r says little more than the name" % f["description"]})
        if not f["caption"] and pretty(f["name"]):
            out.append({"kind": "database name", "subject": f["name"], "why": "shown as the column name %r" % f["name"]})
        if f["kind"] == "calc" and f["role"] == "measure" and (f["aggregation"] or "Sum") == "Sum" and f["formula"] \
                and "/" in f["formula"] and not re.search(r"\b(SUM|AVG|MIN|MAX|COUNT|COUNTD|ATTR|MEDIAN)\s*\(", f["formula"], re.I):
            out.append({"kind": "ratio summed", "subject": f["name"],
                        "why": "%r divides row by row and is added up on SUM: a sum of ratios isn't a ratio" % (f["caption"] or f["name"])})
        if f["kind"] == "calc" and re.fullmatch(r"Calculation_\d+", f["name"]):
            out.append({"kind": "internal name", "subject": f["name"], "why": "Tableau's internal name; kept as it is, because workbooks refer to it"})
    for fname in inv["folders"]:
        if strip_prefix(fname)[1] is not None:
            out.append({"kind": "number prefix", "subject": "folder " + fname, "why": "a folder numbered to force its place"})
    by_remote = {}
    for f in inv["fields"]:
        if f["remote"]:
            by_remote.setdefault(f["remote"], []).append(f)
    linked = {frozenset(r) for r in inv["relationships"]}
    for remote, fs in by_remote.items():
        vis = [f for f in fs if not f["hidden"]]
        if len(vis) > 1 and any(frozenset((x["name"], y["name"])) in linked for x in vis for y in vis if x is not y):
            out.append({"kind": "key shown twice", "subject": " and ".join(f["name"] for f in vis),
                        "why": "both ends of a relationship are visible, so the pane lists %r twice" % remote})
    if inv["ordering"] == "alphabetic":
        out.append({"kind": "A to Z", "subject": "data pane", "why": "fields are sorted by name, which is what the number prefixes work around"})
    if not inv["drills"]:
        out.append({"kind": "no drill paths", "subject": "data pane", "why": "no hierarchy to drill from year to month, or group to member"})
    return out


def our_layer(rows, cat):
    """The semantic layer DERPYBase holds for the same database, keyed by (table, column) as the database names them."""
    ir, _ = blend.build_ir(rows, cat)
    by = {}
    order = {tuple(k): i for i, k in enumerate(ir["origin"].get("field_order", []))}
    for t in ir["tables"]:
        db = t["source"]["db_table"]
        for c in t["columns"]:
            by[(db, c.get("source_column") or c["name"])] = {
                "caption": c.get("caption"), "description": b.describe(c, "tableau", b.omitted_names(ir)) or None,
                "folder": c.get("folder"), "value_labels": c.get("value_labels") or {}, "hidden": bool(c.get("hidden")),
                "position": order.get((t["name"], "c", c["name"]))}
        for h in t.get("hierarchies", []):
            by.setdefault(("_hier", db), []).append({"name": h["name"], "levels": [(db, l) for l in h["levels"]], "folder": h.get("folder")})
    return by


def propose(inv, ours=None, learned_at=None):
    """Proposed rows: from the semantic layer we hold where it knows the column, else from plain rules. Nothing here
    reaches the file until a person approves it."""
    t0 = learned_at or blend.now()
    ours = ours or {}
    out = []

    def p(s, a, v, origin, note):
        out.append(blend.row(s, a, v, origin, "proposed", note, t0))
    fields = inv["fields"]
    rel_ends = {n for pair in inv["relationships"] for n in pair}
    for f in fields:
        s = "field:" + f["name"]
        o = ours.get((f["relation"], f["remote"])) if f["remote"] else None
        cap0 = f["caption"] or f["name"]
        stripped, num = strip_prefix(cap0)
        if o and o.get("caption") and o["caption"] != f["caption"]:
            p(s, "caption", o["caption"], "derpybase", "from the semantic layer DERPYBase holds for %s.%s" % (f["relation"], f["remote"]))
        elif num is not None:
            p(s, "caption", stripped, "inferred", "the number only forced an A-to-Z place; the order travels as a position now")
        elif not f["caption"] and pretty(f["name"]):
            p(s, "caption", pretty(f["name"]), "inferred", "a readable caption for a database name")
        if o and o.get("description"):
            new = o["description"] + ("\nTeam note: " + f["description"] if f["description"] else "")
            p(s, "description", new, "derpybase", "from the semantic layer DERPYBase holds; the team's own words are kept")
        if o and o.get("folder"):
            p(s, "folder", o["folder"], "derpybase", "nested as Studio holds it; Tableau shows the path on one level")
        elif f["folder"] and strip_prefix(f["folder"])[1] is not None:
            p(s, "folder", strip_prefix(f["folder"])[0], "inferred", "the folder's number only forced its place")
        if o and o.get("hidden") and not f["hidden"] and f["name"] in rel_ends:   # keys only: their workbooks may use the rest
            p(s, "hidden", True, "derpybase", "the semantic layer DERPYBase holds hides this copy of the key; the dimension's own field stays")
        if o and o.get("value_labels") and not f["value_labels"]:
            p(s, "value_labels", o["value_labels"], "derpybase", "value meanings from the semantic layer DERPYBase holds")
        pos = None
        if o and o.get("position") is not None:
            pos = 10 + o["position"] * 10
        elif num is not None:
            pos = 10000 + num * 10
        if pos is not None:
            p(s, "position", pos, "derpybase" if o and o.get("position") is not None else "inferred", "the place this field takes in Data Source Order")
    # a key shown twice: hide the copy on the table with more relationships (the fact, in a star), keep the dimension's
    linked = inv["relationships"]
    byname = {f["name"]: f for f in fields}
    degree = {}
    for x, y in linked:
        for n in (x, y):
            if n in byname:
                degree[byname[n]["table"]] = degree.get(byname[n]["table"], 0) + 1
    for x, y in linked:
        fx, fy = byname.get(x), byname.get(y)
        if not fx or not fy or fx["hidden"] or fy["hidden"]:
            continue
        if any(r["attr"] == "hidden" and r["subject"] in ("field:" + x, "field:" + y) for r in out):
            continue         # our layer already settled which copy shows
        many, one = (fx, fy) if degree.get(fx["table"], 0) >= degree.get(fy["table"], 0) else (fy, fx)
        p("field:" + many["name"], "hidden", True, "inferred",
          "both ends of a relationship were visible; [%s] on %s stays" % (one["name"], one["table"]))
    # ratio summed: a caveat in the description, and the fix named
    for x in issues(inv):
        if x["kind"] == "ratio summed":
            f = byname[x["subject"]]
            p("field:" + f["name"], "description",
              ((f["description"] + "\n") if f["description"] else "") +
              "Caveat: this divides row by row, and the pane adds it up on SUM. A sum of ratios isn't a ratio: use a ratio of sums.",
              "inferred", "flagged: %s" % x["why"])
    # drill paths from the semantic layer we hold, where every level is a field here
    have = {(f["relation"], f["remote"]): f["name"] for f in fields if f["remote"] and not f["hidden"]}
    names = {d["name"] for d in inv["drills"]}
    for key, hs in ours.items():
        if key[0] != "_hier":
            continue
        for h in hs:
            lv = [have.get(l) for l in h["levels"]]
            if all(lv) and h["name"] not in names:
                p("drill:" + h["name"], "levels", lv, "derpybase", "a drill path from the semantic layer DERPYBase holds")
                if h.get("folder"):
                    p("drill:" + h["name"], "folder", h["folder"], "derpybase", "sits inside its folder")
    return out


# ------------------------------------------------------------------------------------------------ 4. fill (a person or an LLM)

FILL_FIELDS = ["subject", "attr", "value", "caption_now", "reads", "note"]


def fill_sheet(rows, inv):
    """What's still blank after the proposals: one line per field without a description. A person or an LLM writes
    the value column; `accept` appends what they wrote as proposed rows (origin 'fill')."""
    cur = blend.current(rows)
    out = []
    for f in inv["fields"]:
        a = cur.get("field:" + f["name"], {})
        if f["hidden"] or (a.get("hidden") or {}).get("value") == "true":
            continue
        d = (a.get("description") or {}).get("value") or ""
        if len(d) < 25:          # blank, or as thin as "paid amount"
            cap = (a.get("caption") or {}).get("value") or f["caption"] or f["name"]
            out.append({"subject": "field:" + f["name"], "attr": "description", "value": "", "caption_now": cap,
                        "reads": f["formula"] or ("%s.%s" % (f["relation"], f["remote"])),
                        "note": "one or two plain sentences: what it is, its unit, and when not to use it"})
    return out


def accept(fill_path, rows_path, who="fill"):
    """Append what a person or an LLM wrote in fill.csv, as proposed rows. Blank lines and attributes outside the
    writable set are skipped and named."""
    new, skipped = [], []
    with open(fill_path, newline="", encoding="utf-8") as f:
        for r in csv.DictReader(f):
            v = (r.get("value") or "").strip()
            if not v:
                continue
            if r["attr"] not in WRITABLE:
                skipped.append("%s %s: not a writable attribute" % (r["subject"], r["attr"]))
                continue
            new.append(blend.row(r["subject"], r["attr"], v, who, "proposed", "written in fill.csv"))
    blend.write_rows(new, rows_path, append=True)
    return new, skipped


def approve_all(rows_path, origin=None, who="person"):
    """Approve every proposal (or every proposal from one origin) in one step; each approval is a new row."""
    cur = blend.current(blend.read_rows(rows_path))
    new = []
    for s, attrs in cur.items():
        for a, r in attrs.items():
            if r["status"] == "proposed" and (origin is None or r["origin"] == origin):
                new.append(dict(r, status="approved", origin=who, note="approved by %s" % who, learned_at=blend.now()))
    blend.write_rows(new, rows_path, append=True)
    return new


# ------------------------------------------------------------------------------------------------ 5. write back

def _place(ds, el):
    """Insert el where Tableau's schema puts its tag."""
    tag = el.tag.split("}")[-1]
    rank = ORDER.index(tag)
    kids = list(ds)
    for i, k in enumerate(kids):
        kt = k.tag.split("}")[-1]
        if kt in ORDER and ORDER.index(kt) > rank:
            ds.insert(i, el)
            return el
    ds.append(el)
    return el


def _alias_key(datatype, k):
    if datatype in ("int64", "double", "decimal"):
        return str(k)
    if str(k).startswith('"'):
        return str(k)
    return '"%s"' % str(k).replace('"', '""')


def write_back(src, rows):
    """(new text, report). Applies approved rows to the team's own file; never touches a field name, a calculation,
    the connection or the relationships."""
    ds = src["ds"]
    inv = inventory(ds)
    cur = blend.current(rows)
    rep = {"changed": [], "refused": [], "held": [], "proposed": 0}
    byname = {f["name"]: f for f in inv["fields"]}
    want = {}
    pane_touched = False     # rebuild folders, drill paths and order only when an approved change asks for it
    for s, attrs in cur.items():
        kind, _, name = s.partition(":")
        for a, r in attrs.items():
            if r["status"] == "proposed":
                rep["proposed"] += 1
                continue
            if r["status"] != "approved" or a.startswith("_"):
                continue
            if kind == "field":
                if name not in byname:
                    rep["held"].append({"subject": s, "why": "no field named [%s] in this data source (renamed or removed in Tableau)" % name})
                    continue
                if a not in WRITABLE:
                    rep["refused"].append({"subject": s, "why": "%s isn't something this module writes: field names, calculations and connections stay the team's" % a})
                    continue
                want.setdefault(name, {})[a] = blend.decode(a, r["value"])
                pane_touched = pane_touched or (r["origin"] != "tableau" and a in ("folder", "hidden", "position"))
            elif kind == "drill" and a in ("levels", "folder"):
                want.setdefault(("drill", name), {})[a] = blend.decode(a, r["value"])
                pane_touched = pane_touched or r["origin"] != "tableau"
    # captions must stay unique among what's shown
    caps = {}
    for f in inv["fields"]:
        w = want.get(f["name"], {})
        hidden = w.get("hidden", f["hidden"])
        if hidden in (True, "true"):
            continue
        cap = w.get("caption", f["caption"] or f["name"])
        if cap in caps:
            rep["refused"].append({"subject": "field:" + f["name"], "why": "caption %r is already used by [%s]" % (cap, caps[cap])})
            w.pop("caption", None)
            cap = f["caption"] or f["name"]
        caps[cap] = f["name"]
    cols = {_unbr(c.get("name")): c for c in ds.findall("column")}
    for f in inv["fields"]:
        w = want.get(f["name"], {})
        if not any(k in w for k in ("caption", "description", "hidden", "value_labels")):
            continue
        c = cols.get(f["name"])
        if c is None:      # a field with no <column> yet: add one with what Tableau already infers for it
            c = ET.Element("column", {"datatype": {"int64": "integer", "double": "real", "decimal": "real"}.get(f["datatype"], f["datatype"]),
                                      "name": "[%s]" % f["name"], "role": f["role"],
                                      "type": "quantitative" if f["role"] == "measure" else ("ordinal" if f["datatype"] in ("date", "datetime") else "nominal")})
            last = max([i for i, e in enumerate(ds) if e.tag == "column"] or [0])
            ds.insert(last + 1, c)
            cols[f["name"]] = c
        changed = []
        if "caption" in w and w["caption"] != c.get("caption"):
            c.set("caption", w["caption"])
            changed.append("caption")
        if "hidden" in w:
            h = w["hidden"] in (True, "true")
            if h != (c.get("hidden") == "true"):
                if h:
                    c.set("hidden", "true")
                else:
                    c.attrib.pop("hidden", None)
                changed.append("hidden")
        if "value_labels" in w and w["value_labels"]:
            for old in c.findall("aliases"):
                c.remove(old)
            al = ET.Element("aliases")
            for k, v in w["value_labels"].items():
                ET.SubElement(al, "alias", {"key": _alias_key(f["datatype"], k), "value": str(v)})
            calc = c.find("calculation")
            c.insert(list(c).index(calc) + 1 if calc is not None else 0, al)
            changed.append("value labels")
        if "description" in w and w["description"] != f["description"]:
            for old in c.findall("desc"):
                c.remove(old)
            b._desc(c, w["description"])
            changed.append("description")
        if changed:
            rep["changed"].append({"field": f["name"], "what": changed})
    # order, folders, drill paths: the data pane as a whole
    shown = [f for f in inv["fields"] if want.get(f["name"], {}).get("hidden", f["hidden"]) not in (True, "true")]

    def pos(f):
        v = want.get(f["name"], {}).get("position")
        return (float(v) if v is not None else 1e9 + f["order"])
    shown.sort(key=pos)
    drills = []
    for key, w in want.items():
        if isinstance(key, tuple) and w.get("levels") and all(l in byname for l in w["levels"]):
            drills.append({"name": key[1], "levels": w["levels"], "folder": w.get("folder")})
    for d in inv["drills"]:
        if ("drill", d["name"]) not in want:
            drills.append({"name": d["name"], "levels": d["levels"], "folder": None})
    if not pane_touched:
        drills = []
    if drills:
        for old in ds.findall("drill-paths"):
            ds.remove(old)
        dp = _place(ds, ET.Element("drill-paths"))
        for d in drills:
            e = ET.SubElement(dp, "drill-path", {"name": d["name"]})
            for l in d["levels"]:
                ET.SubElement(e, "field").text = "[%s]" % l
    in_drill = {l for d in drills for l in d["levels"]}
    folder = {}
    for f in shown:
        fo = want.get(f["name"], {}).get("folder", f["folder"])
        if fo and f["name"] not in in_drill:
            folder.setdefault(b.tableau_folder(fo), []).append("[%s]" % f["name"])
    first = {}
    for f in shown:
        fo = want.get(f["name"], {}).get("folder", f["folder"])
        if fo:
            first.setdefault(b.tableau_folder(fo), len(first))
    for d in drills:
        if d.get("folder"):
            fn = b.tableau_folder(d["folder"])
            folder.setdefault(fn, []).insert(0, ("drill", blend.DRILLPATH_ITEM % d["name"]))
            first.setdefault(fn, len(first))
    old_fc = [e for e in ds if e.tag.endswith("folders-common")] if pane_touched else []
    tag = old_fc[0].tag if old_fc else "folders-common"
    for e in old_fc:
        ds.remove(e)
    if folder and pane_touched:
        fc = _place(ds, ET.Element(tag))
        for fn in sorted(folder, key=lambda n: first.get(n, 1e9)):
            fe = ET.SubElement(fc, "folder", {"name": fn})
            for it in folder[fn]:
                if isinstance(it, tuple):
                    ET.SubElement(fe, "folder-item", {"name": it[1], "type": "drillpath"})
                else:
                    ET.SubElement(fe, "folder-item", {"name": it, "type": "field"})
    if pane_touched and any("position" in w for w in want.values() if isinstance(w, dict)):
        lay = ds.find("layout")
        if lay is None:
            lay = _place(ds, ET.Element("layout", {"show-structure": "true"}))
        lay.set("dim-ordering", "ordinal")
        lay.set("measure-ordering", "ordinal")
        for old in ds.findall("field-sort-info"):
            ds.remove(old)
        fsi = _place(ds, ET.Element("field-sort-info", {"field-sort-order-type": "custom-order", "field-sort-order": "ascending"}))
        for f in shown:
            ET.SubElement(fsi, "field-sort-custom-order", {"field": "[%s]" % f["name"]})
        rep["changed"].append({"field": "(data pane)", "what": ["Data Source Order", "custom field order"]})
    if pane_touched and (drills or folder):
        rep["changed"].append({"field": "(data pane)", "what": ["%d folders" % len(folder), "%d drill paths" % len(drills)]})
    if not rep["changed"]:
        return src["text"], rep          # nothing approved to change: the file goes back byte for byte
    text = b._xml_text(src["root"])
    bad = untouched(src["text"], text)
    if bad:
        raise ValueError("refused to write: " + "; ".join(bad[:5]))
    return text, rep


def _sig(text):
    """What must never change: field names and their calculations, the connection, the relationships."""
    root = ET.fromstring(text)
    ds = root if root.tag == "datasource" else next(d for d in root.iter("datasource") if d.find("connection") is not None and d.get("name") != "Parameters")
    fields = {}
    for c in ds.findall("column"):
        calc = c.find("calculation")
        fields[c.get("name")] = (calc.get("formula") if calc is not None else None, c.get("datatype"), c.get("role"), c.get("aggregation"))
    conn = ET.tostring(ds.find("connection"), encoding="unicode") if ds.find("connection") is not None else ""
    og = ds.find("object-graph")
    return {"fields": fields, "connection": re.sub(r"\s+", " ", conn),
            "graph": re.sub(r"\s+", " ", ET.tostring(og, encoding="unicode")) if og is not None else "",
            "name": ds.get("formatted-name") or ds.get("name"), "caption": ds.get("caption")}


def untouched(before, after):
    """Violations of the promise: [] when every field, calculation, the connection and the relationships are as they
    were. A field may gain a <column> element (to carry a caption), never lose or rename one."""
    a, z = _sig(before), _sig(after)
    out = []
    for n, v in a["fields"].items():
        if n not in z["fields"]:
            out.append("field %s is gone" % n)
        elif z["fields"][n] != v:
            out.append("field %s changed its calculation, type, role or aggregation" % n)
    for k in ("connection", "graph", "name", "caption"):
        if a[k] != z[k]:
            out.append("the %s changed" % k)
    return out


def save(src, text, out_dir):
    """The same container under the same file name, in out_dir. Everything else in a .tdsx is copied byte for byte."""
    os.makedirs(out_dir, exist_ok=True)
    dest = os.path.join(out_dir, os.path.basename(src["path"]))
    if src["kind"] in ("tdsx", "twbx"):
        with zipfile.ZipFile(dest, "w", zipfile.ZIP_DEFLATED) as z:
            for n, data in src["zip"].items():
                z.writestr(n, text.encode("utf-8") if n == src["inner"] else data)
    else:
        with open(dest, "w", encoding="utf-8", newline="\n") as f:
            f.write(text)
    return dest


# ------------------------------------------------------------------------------------------------ reports

def issues_md(inv, iss):
    by = {}
    for x in iss:
        by.setdefault(x["kind"], []).append(x)
    out = ["# What the data pane is missing: %s" % inv["name"], "",
           "%d fields (%d calculations), %d folders, %d drill paths, sorted %s." % (
               len(inv["fields"]), sum(f["kind"] == "calc" for f in inv["fields"]), len(inv["folders"]), len(inv["drills"]),
               "A to Z" if inv["ordering"] == "alphabetic" else "in data source order"), ""]
    for k, xs in by.items():
        out += ["## %s (%d)" % (k.capitalize(), len(xs)), ""] + ["- `%s`: %s" % (x["subject"], x["why"]) for x in xs] + [""]
    return "\n".join(out)


def review_md(rows, inv):
    cur = blend.current(rows)
    out = ["# Proposals for %s" % inv["name"], "",
           "Approve one: `python improve.py approve rows.csv field:NAME [ATTR]`. All from one origin: `python improve.py approve-all rows.csv --origin derpybase`.", ""]
    for s in sorted(cur):
        props = [(a, r) for a, r in cur[s].items() if r["status"] == "proposed"]
        if props:
            out.append("- `%s`: " % s + "; ".join("**%s** %s (%s: %s)" % (a, json.dumps(blend.decode(a, r["value"]))[:120], r["origin"], r["note"]) for a, r in props))
    return "\n".join(out) + "\n"


def pane(inv, rows=None):
    """The data pane as Tableau would list it, for the page: folder, caption, kind, in Tableau's order."""
    cur = blend.current(rows or [])
    out = []
    for f in inv["fields"]:
        a = cur.get("field:" + f["name"], {})
        get = lambda k, d: blend.decode(k, a[k]["value"]) if k in a and a[k]["status"] == "approved" else d
        out.append({"name": f["name"], "caption": get("caption", f["caption"] or f["name"]), "folder": get("folder", f["folder"]),
                    "hidden": get("hidden", f["hidden"]) in (True, "true"), "kind": f["kind"], "role": f["role"],
                    "described": bool(get("description", f["description"])), "position": get("position", None), "order": f["order"]})
    return out


# ------------------------------------------------------------------------------------------------ CLI

def run(path, out_dir, ours_rows=None, cat=None):
    """Steps 1 to 4 in one go: rows.csv, issues.md, review.md, fill.csv in out_dir."""
    os.makedirs(out_dir, exist_ok=True)
    src = load(path)
    inv = inventory(src["ds"])
    rows = their_rows(inv) + propose(inv, our_layer(ours_rows, cat) if ours_rows is not None else None)
    rp = os.path.join(out_dir, "rows.csv")
    blend.write_rows(rows, rp)
    with open(os.path.join(out_dir, "issues.md"), "w", encoding="utf-8") as f:
        f.write(issues_md(inv, issues(inv)))
    with open(os.path.join(out_dir, "review.md"), "w", encoding="utf-8") as f:
        f.write(review_md(rows, inv))
    with open(os.path.join(out_dir, "fill.csv"), "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, FILL_FIELDS)
        w.writeheader()
        w.writerows(fill_sheet(rows, inv))
    return {"inventory": inv, "rows": rows, "issues": issues(inv)}


def publish(path, rows_path, out_dir):
    src = load(path)
    rows = blend.read_rows(rows_path)
    text, rep = write_back(src, rows)
    dest = save(src, text, out_dir)
    with open(os.path.join(out_dir, "receipt.json"), "w") as f:
        json.dump({"by": VERSION, "file": os.path.basename(dest), "names_kept": True, **rep}, f, indent=1)
    return dest, rep


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[2])
    sp = ap.add_subparsers(dest="cmd", required=True)
    r = sp.add_parser("read", help="steps 1 to 4: rows.csv, issues.md, review.md, fill.csv")
    r.add_argument("file")
    r.add_argument("out")
    r.add_argument("--ours", help="a metadata.csv from bi-blend (the semantic layer we hold for the same database)")
    r.add_argument("--url", help="the database URL that metadata.csv is bound to (read-only)")
    a = sp.add_parser("accept", help="append what was written in fill.csv, as proposals")
    a.add_argument("fill")
    a.add_argument("rows")
    ap1 = sp.add_parser("approve")
    ap1.add_argument("rows")
    ap1.add_argument("subject")
    ap1.add_argument("attr", nargs="?")
    aa = sp.add_parser("approve-all")
    aa.add_argument("rows")
    aa.add_argument("--origin")
    w = sp.add_parser("write", help="step 5: the same file back, improved")
    w.add_argument("file")
    w.add_argument("rows")
    w.add_argument("out")
    x = ap.parse_args(argv)
    if x.cmd == "read":
        ours = cat = None
        if x.ours:
            import dbconnect as dbc
            cat = dbc.catalog(dbc.connect(x.url))
            ours = blend.read_rows(x.ours)
        res = run(x.file, x.out, ours, cat)
        props = sum(1 for r in res["rows"] if r["status"] == "proposed")
        print("read %d fields; %d issues; %d proposals; files in %s" % (len(res["inventory"]["fields"]), len(res["issues"]), props, x.out))
    elif x.cmd == "accept":
        new, skipped = accept(x.fill, x.rows)
        print("%d proposals appended" % len(new) + "".join("\nskipped: " + s for s in skipped))
    elif x.cmd == "approve":
        print("%d approved" % len(blend.approve(x.rows, x.subject, x.attr)))
    elif x.cmd == "approve-all":
        print("%d approved" % len(approve_all(x.rows, x.origin)))
    elif x.cmd == "write":
        dest, rep = publish(x.file, x.rows, x.out)
        print("wrote %s: %d fields changed, %d refused, %d held, %d proposals still waiting" % (
            dest, len([c for c in rep["changed"] if c["field"] != "(data pane)"]), len(rep["refused"]), len(rep["held"]), rep["proposed"]))


if __name__ == "__main__":
    main()
