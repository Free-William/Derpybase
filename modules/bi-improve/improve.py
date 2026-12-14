# SPDX-License-Identifier: Apache-2.0
# DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
"""T1b · Your Tableau semantic layer, improved (DRAFT).

A blend module. A team's semantic layer already lives in Tableau, as published data sources. This reads one (.tds,
.tdsx, or a data source inside a .twb), keeps it as rows, says what the data pane is missing, proposes the rest
(from the semantic layer DERPYBase holds for the same database, and from plain rules), lets a person or an LLM fill
in what's left, and writes the **same file back** with the approved metadata. Every Tableau field name stays as it
was, so every workbook built on the data source keeps working. What changes: captions, descriptions, value labels and
hidden flags on fields, and the data pane's folders, drill paths and order. Never a field name, calculation, type,
role, connection or relationship.

Pipeline (spec 15.1), each step with a check and a known-bad input in test_improve.py:

  1. read      FILE -> inventory: fields (Tableau name, caption, type, folder, description, calculation, the database
               column it reads), tables, relationships, drill paths, order.
  2. rows      inventory -> rows.csv: one row per fact, origin "tableau", approved (it's the team's own).
  3. propose   rows + the semantic layer we hold (optional) -> proposed rows; issues.md says what's wrong today.
  4. fill      for a person or an LLM: fill.csv lists what's still blank; `accept` appends what they wrote, proposed.
  5. write     approved rows -> FILE (same container, same name) + receipt.json + change-note.md. Refused if any
               field name, calculation, type, role, connection or relationship in any data source would change.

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
import shutil
import sys
import zipfile
import xml.etree.ElementTree as ET

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(os.path.join(HERE, "..", ".."), "semantic-layer", "rowkit"))
from rowkit import type_map  # noqa: E402  (type translations are rows: semantic-layer/rowkit/typemaps.csv)
sys.path.insert(0, os.path.join(HERE, "..", "bi-blend"))
import blend  # noqa: E402

b = blend.b
VERSION = "bi-improve v0.1 (draft)"
USER_NS = "http://www.tableausoftware.com/xml/user"
ET.register_namespace("user", USER_NS)

WRITABLE = ("caption", "description", "folder", "hidden", "position", "value_labels")
PREFIX = re.compile(r"^\s*(\d{1,3})([a-z])?([.)\-_:]\s*|\s+)(?=\S)")          # "01 Payer", "1. Measures", "01b Name"
# "30 Day Readmits" and "1-Year Retention" are names, not sort hacks: a number followed by a unit stays
UNITS = re.compile(r"(?:days?|d|weeks?|wks?|wk|w|months?|mos?|m|quarters?|qtrs?|q|years?|yrs?|y|hours?|hrs?|h|minutes?|mins?|"
                   r"midnights?|nights?|visits?|claims?|percent|pct|x|times)\b", re.I)
USER_FILTER = re.compile(r"\b(USERNAME|ISMEMBEROF|USERDOMAIN|FULLNAME|ISFULLNAME|ISUSERNAME|USERATTRIBUTE|USERATTRIBUTEINCLUDES)\s*\(", re.I)
AGGS = r"SUM|AVG|MIN|MAX|COUNT|COUNTD|ATTR|MEDIAN|PERCENTILE|STDEV|STDEVP|VAR|VARP|TOTAL|WINDOW_\w+|RUNNING_\w+|CORR|COVAR|COVARP"
# what approve-all approves together; hides are never in the default set (they can break sheets that use the field)
KINDS = {"caption": "captions", "description": "descriptions", "value_labels": "descriptions", "folder": "pane",
         "position": "pane", "levels": "pane", "hidden": "hides"}
ZZ = re.compile(r"^\s*z{2,}[\s._-]*", re.I)                                         # "zz Other": sort-to-the-end hack
NUMERIC = {"integer", "real"}
_FROM_LOCAL = {"integer": "int64", "real": "double", "string": "string", "date": "date", "datetime": "datetime", "boolean": "boolean"}
# Tableau's datasource children, in its schema's order: new elements go where the schema expects them
# (DataSource-CT in tableau-document-schemas 2026_3, every group expanded)
ORDER = ["document-format-change-manifest", "repository-location", "connection", "utility-dimensions", "dimension",
         "overridable-settings", "aliases", "column", "column-instance", "group", "mapped-images", "drill-paths",
         "unlinked-server-hierarchies", "folders-common", "folders-parameters", "actions", "calculated-members", "extract",
         "layout", "style", "semantic-values", "date-options", "default-date-format", "default-sorts", "field-sort-info",
         "datasource-dependencies", "explainability", "filter", "analytic-model", "object-graph", "default-calendar-type",
         "data-source-tree"]


def _base(tag):
    """'object-graph' for '_.fcp.ObjectModelEncapsulateLegacy.true...object-graph': Desktop 2020.2+ writes feature-flag
    variants of some elements, and a reader that misses them sees no relationships at all."""
    return tag.split("}")[-1].rsplit("...", 1)[-1]


def _all(ds, name):
    return [e for e in ds if _base(e.tag) == name]


def _one(ds, name):
    """The copy Desktop reads: the feature flag's '.true' variant when there are several."""
    xs = _all(ds, name)
    return next((e for e in xs if ".true..." in e.tag), xs[0] if xs else None)


# ------------------------------------------------------------------------------------------------ 1. read

def _datasources(root):
    """The data sources that carry fields: top level of a .tds, or a workbook's <datasources> (not Parameters)."""
    if root.tag == "datasource":
        return [root]
    return [d for d in root.iter("datasource") if d.find("connection") is not None and d.get("name") != "Parameters"
            and d.get("hasconnection") != "false"]


def load(path, datasource=None):
    """{'path', 'kind', 'root', 'ds', 'inner', 'text', 'bom', 'crlf'}. Only the document is read from a .tdsx or
    .twbx; extracts stay on disk. For a workbook, `datasource` picks one by name or caption (default: the first).
    A workbook connected to a *published* data source is refused: editing its copy changes nothing on Server."""
    kind = os.path.splitext(path)[1].lower().lstrip(".")
    inner = None
    if kind in ("tdsx", "twbx"):
        with zipfile.ZipFile(path) as z:
            inner = next(n for n in z.namelist() if n.endswith((".tds", ".twb")) and "/" not in n.strip("/"))
            raw = z.read(inner)
    else:
        with open(path, "rb") as f:
            raw = f.read()
    bom = raw.startswith(b"\xef\xbb\xbf")
    text = raw.decode("utf-8-sig")
    crlf = "\r\n" in text
    text = text.replace("\r\n", "\n")
    root = ET.fromstring(text)
    dss = _datasources(root)
    if datasource:
        dss = [d for d in dss if datasource in (d.get("name"), d.get("caption"))]
        if not dss:
            raise ValueError("no data source named %r in %s" % (datasource, os.path.basename(path)))
    if not dss:
        raise ValueError("no data source with a connection in %s" % os.path.basename(path))
    ds = dss[0]
    if root.tag != "datasource" and (ds.find("connection") is not None and ds.find("connection").get("class") == "sqlproxy"):
        raise ValueError("%r is a published data source: download it from Server or Cloud (.tdsx) and improve that; "
                         "editing the workbook's copy changes nothing on Server" % (ds.get("caption") or ds.get("name")))
    return {"path": path, "kind": kind, "root": root, "ds": ds, "inner": inner, "text": text, "bom": bom, "crlf": crlf}


def _unbr(s):
    return s[1:-1] if s and s.startswith("[") and s.endswith("]") else s


def _text(el):
    return "".join(r.text or "" for r in el.iter("run")).strip() if el is not None else ""


def inventory(ds):
    """What the data pane holds, read from the file. Fields keep their Tableau names exactly."""
    conn = ds.find("connection")
    objects = {}
    og = _one(ds, "object-graph")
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
                       "local_type": rec.findtext("local-type") or "string", "agg": rec.findtext("aggregation")}
    cols = {_unbr(c.get("name")): c for c in ds.findall("column")}
    folder_of, folders = {}, []
    fc = _one(ds, "folders-common")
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
            # with no <column>, Tableau's own choice is the metadata record's aggregation: Count means a dimension
            "role": c.get("role") if c is not None else ("measure" if lt in NUMERIC and r.get("agg") not in ("Count", "CountD") else "dimension"),
            "aggregation": c.get("aggregation") if c is not None else r.get("agg"),
            "datatype": _FROM_LOCAL.get(c.get("datatype") if c is not None and c.get("datatype") else lt, lt),
            "has_column": c is not None,
            "hidden": c is not None and c.get("hidden") == "true",
            "description": _text(c.find("desc")) if c is not None else "",
            "value_labels": {a.get("key"): a.get("value") for a in al.findall("alias")} if al is not None else {},
            "folder": folder_of.get(n), "relation": r.get("relation"), "remote": r.get("remote"), "table": r.get("table"),
            "user_filter": bool(calc is not None and USER_FILTER.search(calc.get("formula") or "")), "order": i})
    rels = []
    if og is not None:
        for rel in og.findall("relationships/relationship"):
            ops = [_unbr(e.get("op")) for e in rel.iter("expression") if e.get("op") not in ("=", "AND", None)]
            if len(ops) == 2:
                rels.append(tuple(ops))
    dp = _one(ds, "drill-paths")
    drills = [{"name": p.get("name"), "levels": [_unbr(f.text) for f in p.findall("field")]} for p in (dp.findall("drill-path") if dp is not None else [])]
    lay = _one(ds, "layout")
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
    # a sort hack is zero-padded ("01 Payer", "01b"), or numbered like a list ("1. Measures", "3) Payer"); a number
    # followed by a unit is part of the name ("30 Day Readmits", "1-Year Retention", "24h Volume")
    if m and not UNITS.match(s[m.end():]) and (m.group(1).startswith("0") or m.group(3).strip() in (".", ")")):
        n = float(m.group(1)) + ((ord(m.group(2)) - 96) / 100 if m.group(2) else 0)
        return s[m.end():].strip(), n
    z = ZZ.match(s)
    if z and z.end() < len(s):
        return s[z.end():].strip(), 999.0
    return s, None


ABBR = {"amt": "Amount", "amount": "Amount", "svc": "Service", "dx": "Diagnosis", "px": "Procedure", "id": "ID",
        "cnt": "Count", "qty": "Quantity", "pct": "Percent", "dt": "Date", "num": "Number", "nbr": "Number", "no": "Number",
        "cd": "Code", "desc": "Description", "mbr": "Member", "prov": "Provider", "yr": "Year", "mo": "Month",
        "avg": "Average", "tot": "Total", "dob": "Date of Birth", "npi": "NPI", "zip": "ZIP", "usd": "USD"}


def pretty(name):
    """paid_amt -> Paid Amount, svc_month -> Service Month, chain_id -> Chain ID. Title case, as Tableau's own
    automatic names are. Only for names that are plainly database names."""
    if not re.fullmatch(r"[a-z][a-z0-9_]*", name or ""):
        return None
    ws = [w for w in name.split("_") if w]
    small = {"on", "of", "at", "in", "by", "per", "and", "or", "to", "for", "the", "a"}
    return " ".join(ABBR.get(w) or (w if i and w in small else w.capitalize()) for i, w in enumerate(ws))


def _ratio_summed(f):
    """A row-level division added up on SUM. Comments and strings are ignored, a constant divisor is fine
    ([paid]/100), and anything wrapped in an aggregate or table calculation is already a ratio of sums."""
    if not (f["kind"] == "calc" and f["role"] == "measure" and (f["aggregation"] or "Sum") == "Sum" and f["formula"]):
        return False
    x = re.sub(r"//[^\n]*|/\*.*?\*/", " ", f["formula"], flags=re.S)
    x = re.sub(r'"(?:[^"]|"")*"|\'(?:[^\']|\'\')*\'', '""', x)
    if re.search(r"\b(%s)\s*\(" % AGGS, x, re.I):
        return False
    return bool(re.search(r"/\s*(?:\[|\(|[A-Za-z_]\w*\s*\()", x))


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
        if _ratio_summed(f):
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
    omit = b.omitted_names(ir)
    for t in ir["tables"]:
        db = t["source"]["db_table"]
        # a column we keep hidden behind one plain SUM measure is, in a team's Tableau source, that measure: a
        # numeric field on Sum. It takes the measure's words, not the helper column's ("Paid (row, USD)").
        summed = {}
        for m in t.get("measures", []):
            mm = re.fullmatch(r"sum\(%s\.(\w+)\)" % re.escape(t["name"]), m.get("formula") or "", re.I)
            if mm:
                summed.setdefault(mm.group(1), []).append(m)
        for c in t["columns"]:
            ms = summed.get(c["name"]) if c.get("hidden") else None
            src = ms[0] if ms and len(ms) == 1 else c
            cap = src.get("caption")
            if src is c and c.get("hidden") and cap:     # a row-level helper with no measure: summed, it's the amount
                cap = re.sub(r"\s*\(row\)$", "", re.sub(r"\(row, ([^)]*)\)$", r"(\1)", cap))
            by[(db, c.get("source_column") or c["name"])] = {
                "caption": cap, "description": b.describe(src, "tableau", omit) or None,
                "folder": src.get("folder"), "value_labels": c.get("value_labels") or {},
                "hidden": bool(c.get("hidden")) and src is c, "as_measure": src is not c,
                "position": order.get((t["name"], "m" if src is not c else "c", src["name"])) if src is not c else order.get((t["name"], "c", c["name"]))}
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
    byname = {f["name"]: f for f in fields}
    # a key shown twice: both ends of a relationship visible, reading a column of the same name. Only those are ever
    # proposed for hiding, and never in approve-all's default set: a hidden field breaks every sheet that uses it.
    dup = [(x, y) for x, y in inv["relationships"] if x in byname and y in byname and not byname[x]["hidden"]
           and not byname[y]["hidden"] and byname[x]["remote"] and byname[x]["remote"] == byname[y]["remote"]]
    dup_ends = {n for pair in dup for n in pair}
    HIDE_NOTE = ("before approving, check that no workbook uses [%s] (Tableau's Metadata API lists them, or Server's "
                 "lineage tab): a hidden field shows as an error in every sheet that uses it")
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
        if o and o.get("hidden") and not f["hidden"] and f["name"] in dup_ends:
            p(s, "hidden", True, "derpybase", "the key is shown twice and our layer keeps the dimension's copy; " + HIDE_NOTE % f["name"])
        if o and o.get("value_labels") and not f["value_labels"]:
            p(s, "value_labels", o["value_labels"], "derpybase", "value meanings from the semantic layer DERPYBase holds")
        pos = None
        if o and o.get("position") is not None:
            pos = 10 + o["position"] * 10
        elif num is not None:
            pos = 10000 + num * 10
        if pos is not None:
            p(s, "position", pos, "derpybase" if o and o.get("position") is not None else "inferred", "the place this field takes in Data Source Order")
    # the plain rule for a key shown twice: hide the copy on the table with more relationships (the fact, in a star),
    # unless the team filed that copy in a folder of its own (then it's in use: leave it), or it's a tie
    degree = {}
    for x, y in inv["relationships"]:
        for n in (x, y):
            if n in byname:
                degree[byname[n]["table"]] = degree.get(byname[n]["table"], 0) + 1
    for x, y in dup:
        if any(r["attr"] == "hidden" and r["subject"] in ("field:" + x, "field:" + y) for r in out):
            continue         # our layer already settled which copy shows
        fx, fy = byname[x], byname[y]
        dx, dy = degree.get(fx["table"], 0), degree.get(fy["table"], 0)
        if dx == dy:
            continue
        many, one = (fx, fy) if dx > dy else (fy, fx)
        if many["folder"]:
            continue
        p("field:" + many["name"], "hidden", True, "inferred",
          "the key is shown twice; [%s] on %s stays. " % (one["name"], one["table"]) + HIDE_NOTE % many["name"])
    # a key shown twice keeps both copies until a person approves the hide, so the fact's copy needs a caption of its
    # own meanwhile: "Payer (fct_claim)", as Tableau itself tells duplicates apart
    cur = blend.current(out)
    capnow = lambda f: (cur.get("field:" + f["name"], {}).get("caption") or {}).get("value") or f["caption"] or f["name"]
    for x, y in dup:
        fx, fy = byname[x], byname[y]
        if capnow(fx) != capnow(fy):
            continue
        hid = [f for f in (fx, fy) if (cur.get("field:" + f["name"], {}).get("hidden") or {}).get("value") == "true"]
        dx, dy = degree.get(fx["table"], 0), degree.get(fy["table"], 0)
        many = hid[0] if hid else (fx if dx >= dy else fy)
        p("field:" + many["name"], "caption", "%s (%s)" % (capnow(many), many["table"]), "inferred",
          "the same caption as [%s]: told apart by its table until one copy is hidden" % (fy if many is fx else fx)["name"])
    # ratio summed: a caveat added to whatever description is proposed or there; the formula stays the team's
    cur = blend.current(out)
    for x in issues(inv):
        if x["kind"] == "ratio summed":
            f = byname[x["subject"]]
            base = (cur.get("field:" + f["name"], {}).get("description") or {}).get("value") or f["description"]
            p("field:" + f["name"], "description",
              ((base + "\n") if base else "") +
              "Caveat: this divides row by row, and the pane adds it up on SUM. A sum of ratios isn't a ratio: use a ratio of sums.",
              "inferred", "flagged, not fixed: %s. Changing the formula is the team's call" % x["why"])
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
        if f["user_filter"]:     # row-level security: its formula isn't sent to anyone, and its logic isn't documented
            continue
        d = (a.get("description") or {}).get("value") or ""
        if len(d) < 25:          # blank, or as thin as "paid amount"
            cap = (a.get("caption") or {}).get("value") or f["caption"] or f["name"]
            out.append({"subject": "field:" + f["name"], "attr": "description", "value": "", "caption_now": cap,
                        "reads": f["formula"] or ("%s.%s" % (f["relation"], f["remote"])),
                        "note": "one or two plain sentences: what it is, its unit, and when not to use it"})
    return out


def check_value(attr, v):
    """(value, None) in the type the file needs, or (None, why). Values written by a person or an LLM go through
    this twice: when accepted, and again when written."""
    if isinstance(v, str):
        v = v.strip()
    if attr == "hidden":
        if v in (True, False):
            return v, None
        if str(v).lower() in ("true", "false"):
            return str(v).lower() == "true", None
        return None, "hidden takes true or false, not %r" % v
    if attr == "position":
        try:
            n = float(v)
        except (TypeError, ValueError):
            return None, "position takes a number, not %r" % v
        return n, None
    if attr == "value_labels":
        if isinstance(v, str):
            try:
                v = json.loads(v)
            except ValueError:
                return None, 'value_labels takes a JSON object like {"OFFICE": "Office visit"}, not %r' % v
        if not isinstance(v, dict) or not all(isinstance(x, str) for x in v.values()):
            return None, "value_labels takes a JSON object of key to label"
        return {str(k): x for k, x in v.items()}, None
    if attr == "levels":
        return (v, None) if isinstance(v, list) and all(isinstance(x, str) for x in v) else (None, "levels takes a list of field names")
    if not isinstance(v, str) or not v.strip():
        return None, "%s takes text" % attr
    return v, None


def accept(fill_path, rows_path, who="fill"):
    """Append what a person or an LLM wrote in fill.csv, as proposed rows. Blank lines, attributes outside the
    writable set and values of the wrong type are skipped and named."""
    new, skipped = [], []
    with open(fill_path, newline="", encoding="utf-8-sig") as f:
        for r in csv.DictReader(f):
            v = (r.get("value") or "").strip()
            if not v:
                continue
            if r["attr"] not in WRITABLE:
                skipped.append("%s %s: not a writable attribute" % (r["subject"], r["attr"]))
                continue
            v, why = check_value(r["attr"], v)
            if why:
                skipped.append("%s %s: %s" % (r["subject"], r["attr"], why))
                continue
            new.append(blend.row(r["subject"], r["attr"], v, who, "proposed", "written in fill.csv"))
    blend.write_rows(new, rows_path, append=True)
    return new, skipped


def approve_all(rows_path, origin=None, who="person", kinds=("captions", "descriptions", "pane")):
    """Approve every proposal of the given kinds (captions, descriptions, pane, hides), optionally from one origin, in
    one step; each approval is a new row. Hides are left out unless asked for by name: they can break sheets."""
    cur = blend.current(blend.read_rows(rows_path))
    new = []
    for s, attrs in cur.items():
        for a, r in attrs.items():
            if r["status"] == "proposed" and (origin is None or r["origin"] == origin) and KINDS.get(a) in kinds:
                new.append(dict(r, status="approved", origin=who, note="approved by %s" % who, learned_at=blend.now()))
    blend.write_rows(new, rows_path, append=True)
    return new


# ------------------------------------------------------------------------------------------------ 5. write back

def _place(ds, el):
    """Insert el where Tableau's schema puts its tag (Desktop refuses a file with elements out of order). Feature-flag
    variants count as the element they stand for; an element the schema doesn't list is passed over."""
    rank = ORDER.index(_base(el.tag))
    for i, k in enumerate(list(ds)):
        kt = _base(k.tag)
        if kt in ORDER and ORDER.index(kt) > rank:
            ds.insert(i, el)
            return el
    ds.append(el)
    return el


def _alias_key(datatype, k):
    """A value-label key as Tableau writes it: numbers bare, dates as #2024-01-01#, booleans bare, strings quoted."""
    k = str(k)
    if datatype in ("int64", "double", "decimal", "integer", "real"):
        return k
    if datatype in ("date", "datetime"):
        return k if k.startswith("#") and k.endswith("#") else "#%s#" % k
    if datatype == "boolean":
        return k.lower()
    if len(k) >= 2 and k.startswith('"') and k.endswith('"'):
        return k
    return '"%s"' % k.replace('"', '""')


def used_by_sheets(root, ds):
    """Field names that a workbook's own sheets use from this data source (empty for a .tds)."""
    used = set()
    name = ds.get("name")
    for dep in root.iter("datasource-dependencies"):
        if dep.get("datasource") != name:
            continue
        used |= {_unbr(c.get("name")) for c in dep.findall("column")}
        used |= {_unbr(c.get("column")) for c in dep.findall("column-instance")}
    return used


_TYPE = type_map("interchange.to.tableau.improve")


def _approved(cur, inv, rep):
    """What approved rows ask of the file, checked: {field: {attr: value}} plus {('drill', name): {...}}."""
    byname = {f["name"]: f for f in inv["fields"]}
    want, touched = {}, False
    for s, attrs in cur.items():
        kind, _, name = s.partition(":")
        for a, r in attrs.items():
            if r["status"] == "proposed":
                rep["proposed"] += 1
                continue
            if r["status"] != "approved" or a.startswith("_"):
                continue
            if kind == "field" and name not in byname:
                rep["held"].append({"subject": s, "why": "no field named [%s] in this data source (renamed or removed in Tableau)" % name})
                continue
            if (kind == "field" and a not in WRITABLE) or (kind == "drill" and a not in ("levels", "folder")) or kind not in ("field", "drill"):
                rep["refused"].append({"subject": s, "why": "%s isn't something this module writes: field names, calculations and connections stay the team's" % a})
                continue
            try:
                v = blend.decode(a, r["value"])
            except ValueError:
                v = r["value"]
            v, why = check_value(a, v)
            if why:
                rep["refused"].append({"subject": s, "why": why})
                continue
            want.setdefault(name if kind == "field" else ("drill", name), {})[a] = v
            touched = touched or (r["origin"] != "tableau" and (kind == "drill" or a in ("folder", "hidden", "position")))
    return want, touched


def write_back(src, rows):
    """(new text, report); text is None when nothing approved changes the file, which then goes back byte for byte.
    Applies approved rows to the team's own file: captions, descriptions, value labels and hidden flags on fields,
    and the data pane's folders, drill paths and order. Never a field name, a calculation, a type or role, the
    connection or the relationships: untouched() checks every data source in the file before anything is written."""
    ds, root = src["ds"], src["root"]
    inv = inventory(ds)
    rep = {"changed": [], "refused": [], "held": [], "proposed": 0, "warnings": []}
    byname = {f["name"]: f for f in inv["fields"]}
    want, pane_touched = _approved(blend.current(rows), inv, rep)
    used = used_by_sheets(root, ds)
    for n, w in want.items():
        if isinstance(n, str) and w.get("hidden") is True and not byname[n]["hidden"] and n in used:
            rep["refused"].append({"subject": "field:" + n, "why": "a sheet in this workbook uses [%s]; hiding it would break that sheet" % n})
            w.pop("hidden")
    # captions must stay unique among what's shown
    caps = {}
    for f in inv["fields"]:
        w = want.get(f["name"], {})
        if w.get("hidden", f["hidden"]) is True:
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
        labels = {_alias_key(f["datatype"], k): v for k, v in (w.get("value_labels") or {}).items()}
        need = {k: w[k] for k in ("caption", "description", "hidden") if k in w}
        if w.get("caption") == (f["caption"] or None):
            need.pop("caption", None)
        if need.get("description") == f["description"]:
            need.pop("description")
        if need.get("hidden") is not None and need["hidden"] == f["hidden"]:
            need.pop("hidden")
        if labels and labels != f["value_labels"]:
            need["value_labels"] = labels
        if not need:
            continue
        c = cols.get(f["name"])
        if c is None:      # a field with no <column> yet: add one carrying only what Tableau already decided for it
            if f["datatype"] not in _TYPE:
                rep["refused"].append({"subject": "field:" + f["name"], "why": "a %s field has no <column> to carry this; set it in Desktop once" % f["datatype"]})
                continue
            c = ET.Element("column", {"datatype": _TYPE[f["datatype"]], "name": "[%s]" % f["name"], "role": f["role"],
                                      "type": "quantitative" if f["role"] == "measure" else
                                      ("nominal" if f["datatype"] in ("string", "boolean") else "ordinal")})
            last = [i for i, e in enumerate(ds) if _base(e.tag) == "column"]
            ds.insert(last[-1] + 1, c) if last else _place(ds, c)
            cols[f["name"]] = c
        changed = []
        if "caption" in need:
            c.set("caption", need["caption"])
            changed.append("caption")
        if "hidden" in need:
            if need["hidden"]:
                c.set("hidden", "true")
            else:
                c.attrib.pop("hidden", None)
            changed.append("hidden")
        if "value_labels" in need:
            for old in c.findall("aliases"):
                c.remove(old)
            al = ET.Element("aliases")
            for k, v in need["value_labels"].items():
                ET.SubElement(al, "alias", {"key": k, "value": v})
            calc = c.find("calculation")
            c.insert(list(c).index(calc) + 1 if calc is not None else 0, al)
            changed.append("value labels")
        if "description" in need:
            for old in c.findall("desc"):
                c.remove(old)
            b._desc(c, need["description"])
            changed.append("description")
        rep["changed"].append({"field": f["name"], "what": changed, "caption_before": f["caption"] or f["name"],
                               "caption_after": c.get("caption") or f["name"]})
    if pane_touched:
        _rebuild_pane(ds, inv, want, rep)
    if not rep["changed"]:
        return None, rep
    if any("hidden" in c["what"] for c in rep["changed"]) and (src["kind"] == "tdsx" or _one(ds, "extract") is not None):
        rep["warnings"].append("This source has an extract. If it was made with 'Hide all unused fields', the newly hidden "
                               "fields drop out of it at the next full refresh.")
    text = b._xml_text(root)
    bad = untouched(src["text"], text)
    if bad:
        raise ValueError("refused to write: " + "; ".join(bad[:5]))
    return text, rep


def _rebuild_pane(ds, inv, want, rep):
    """Edit the data pane in place: folders, drill paths, order. What the team built and nobody asked to move (sets,
    groups, drill paths, folder attributes, hidden fields' entries) stays where it is."""
    byname = {f["name"]: f for f in inv["fields"]}
    # drill paths: existing ones kept (in every feature-flag copy), new ones added, changed ones re-levelled
    old_dp = _all(ds, "drill-paths")
    have = {d["name"] for d in inv["drills"]}
    adds = [(k[1], w) for k, w in want.items() if isinstance(k, tuple) and w.get("levels")]
    adds = [(n, w) for n, w in adds if all(l in byname for l in w["levels"])]
    if adds:
        for dp in old_dp or [_place(ds, ET.Element("drill-paths"))]:
            for n, w in adds:
                e = next((x for x in dp.findall("drill-path") if x.get("name") == n), None)
                if e is None:
                    e = ET.SubElement(dp, "drill-path", {"name": n})
                for x in list(e):
                    e.remove(x)
                for l in w["levels"]:
                    ET.SubElement(e, "field").text = "[%s]" % l
        rep["changed"].append({"field": "(data pane)", "what": ["%d drill paths added or changed" % len(adds)]})
    # folders: start from what's there
    fc0 = _one(ds, "folders-common")
    folders = []          # [name, attrs, [(name, type)]]
    for f in (fc0.findall("folder") if fc0 is not None else []):
        folders.append([f.get("name"), dict(f.attrib), [(it.get("name"), it.get("type")) for it in f.findall("folder-item")]])
    had = {fo[0] for fo in folders if fo[2]}

    def take(item):
        for fo in folders:
            fo[2] = [x for x in fo[2] if x != item]

    def put(fname, item, front=False):
        fo = next((x for x in folders if x[0] == fname), None)
        if fo is None:
            fo = [fname, {"name": fname}, []]
            folders.append(fo)
        fo[2].insert(0, item) if front else fo[2].append(item)
    for n, w in want.items():
        if isinstance(n, str) and w.get("folder") and w["folder"] != byname[n]["folder"]:
            item = ("[%s]" % n, "field")
            take(item)
            put(b.tableau_folder(w["folder"]), item)
    for n, w in adds:
        if n not in have:                  # a new hierarchy shows its levels; the loose copies leave the folders
            for l in w["levels"]:
                take(("[%s]" % l, "field"))
    for k, w in want.items():
        if isinstance(k, tuple) and w.get("folder"):
            item = (blend.DRILLPATH_ITEM % k[1], "drillpath")
            take(item)
            put(b.tableau_folder(w["folder"]), item, front=True)
    positions = {n: w["position"] for n, w in want.items() if isinstance(n, str) and "position" in w}
    if positions:
        def key(it):
            n = _unbr(it[0])
            return positions.get(n, 1e9 + (byname[n]["order"] if n in byname else 0))
        for fo in folders:
            fo[2] = [x for x in fo[2] if x[1] != "field"] + sorted([x for x in fo[2] if x[1] == "field"], key=key)
    folders = [fo for fo in folders if fo[2] or fo[0] not in had]
    first = {}
    for f in sorted(inv["fields"], key=lambda f: positions.get(f["name"], 1e9 + f["order"])):
        for fo in folders:
            if ("[%s]" % f["name"], "field") in fo[2]:
                first.setdefault(fo[0], len(first))
    folders.sort(key=lambda fo: first.get(fo[0], 1e9))
    targets = _all(ds, "folders-common")
    if not targets and folders:
        targets = [_place(ds, ET.Element("folders-common"))]
    for fc in targets:
        for x in list(fc):
            fc.remove(x)
        for name, attrs, items in folders:
            fe = ET.SubElement(fc, "folder", dict(attrs, name=name))
            for it, t in items:
                ET.SubElement(fe, "folder-item", {"name": it, "type": t})
    if targets:
        rep["changed"].append({"field": "(data pane)", "what": ["%d folders" % len(folders)]})
    if positions:
        shown = sorted([f for f in inv["fields"] if want.get(f["name"], {}).get("hidden", f["hidden"]) is not True],
                       key=lambda f: positions.get(f["name"], 1e9 + f["order"]))
        lay = _one(ds, "layout")
        if lay is None:
            lay = _place(ds, ET.Element("layout", {"show-structure": "true"}))
        lay.set("dim-ordering", "ordinal")
        lay.set("measure-ordering", "ordinal")
        for old in _all(ds, "field-sort-info"):
            ds.remove(old)
        fsi = _place(ds, ET.Element("field-sort-info", {"field-sort-order-type": "custom-order", "field-sort-order": "ascending"}))
        for f in shown:
            ET.SubElement(fsi, "field-sort-custom-order", {"field": "[%s]" % f["name"]})
        rep["changed"].append({"field": "(data pane)", "what": ["Data Source Order", "custom field order"]})


def _canon(el):
    return ET.canonicalize(ET.tostring(el, encoding="unicode"), strip_text=True) if el is not None else ""


def _sig(text):
    """What must never change, for every data source in the file: field names, calculations, types, roles and
    aggregations; the connection; the relationships (every feature-flag copy of the object graph)."""
    out = {}
    for ds in _datasources(ET.fromstring(text)):
        fields = {}
        for c in ds.findall("column"):
            calc = c.find("calculation")
            fields[c.get("name")] = (calc.get("formula") if calc is not None else None, c.get("datatype"), c.get("role"), c.get("aggregation"))
        out[ds.get("name")] = {"fields": fields, "connection": _canon(ds.find("connection")),
                               "graph": "".join(_canon(g) for g in _all(ds, "object-graph")),
                               "caption": ds.get("caption"), "formatted-name": ds.get("formatted-name")}
    return out


def untouched(before, after):
    """Violations of the promise: [] when every field, calculation, connection and relationship in every data source
    is as it was. A field may gain a <column> element (to carry a caption) whose type and role are Tableau's own
    choice for it; it may never lose or rename one."""
    A, Z = _sig(before), _sig(after)
    out = []
    for dn, a in A.items():
        z = Z.get(dn)
        if z is None:
            out.append("data source %s is gone" % dn)
            continue
        for n, v in a["fields"].items():
            if n not in z["fields"]:
                out.append("field %s is gone" % n)
            elif z["fields"][n] != v:
                out.append("field %s changed its calculation, type, role or aggregation" % n)
        for k in ("connection", "graph", "caption", "formatted-name"):
            if a[k] != z[k]:
                out.append("the %s of %s changed" % (k, dn))
    return out


def save(src, text, out_dir):
    """The same container under the same file name, in out_dir. Nothing changed: the file is copied as it is.
    Otherwise every other member of a .tdsx or .twbx (the extract, images) is streamed across with its own
    compression and timestamp, never loaded whole; line endings and a byte-order mark are kept as they were."""
    os.makedirs(out_dir, exist_ok=True)
    dest = os.path.join(out_dir, os.path.basename(src["path"]))
    if text is None:
        shutil.copyfile(src["path"], dest)
        return dest
    data = (("\ufeff" if src["bom"] else "") + (text.replace("\n", "\r\n") if src["crlf"] else text)).encode("utf-8")
    if src["kind"] in ("tdsx", "twbx"):
        with zipfile.ZipFile(src["path"]) as zin, zipfile.ZipFile(dest, "w") as zout:
            zout.comment = zin.comment
            for info in zin.infolist():
                if info.filename == src["inner"]:
                    zout.writestr(info, data, compress_type=info.compress_type)
                else:
                    with zin.open(info) as r, zout.open(info, "w") as w:
                        shutil.copyfileobj(r, w, 1 << 20)
    else:
        with open(dest, "wb") as f:
            f.write(data)
    return dest


def change_note(src, rep):
    """A page for the data steward: what changed for people who use this data source, and how to publish it."""
    caps = [c for c in rep["changed"] if "caption" in c["what"]]
    hides = [c for c in rep["changed"] if "hidden" in c["what"]]
    descs = [c for c in rep["changed"] if "description" in c["what"]]
    out = ["# Change note: %s" % (src["ds"].get("caption") or src["ds"].get("name")), "",
           "Field names, calculations, the connection and the relationships are exactly as they were, so workbooks built on "
           "this data source keep working. What their users will see:", ""]
    if caps:
        out += ["## New captions (%d)" % len(caps), "",
                "Axis titles, filter cards, legends and titles that show these fields change with them, unless a workbook "
                "renamed the field itself.", ""] + ["- %s → **%s**" % (c["caption_before"], c["caption_after"]) for c in caps] + [""]
    if hides:
        out += ["## Hidden (%d)" % len(hides), "", "A sheet that uses one of these shows an error. Check before publishing "
                "(Server's lineage tab, or Tableau's Metadata API).", ""] + ["- %s" % c["caption_before"] for c in hides] + [""]
    if descs:
        out += ["## Descriptions written (%d)" % len(descs), "", "They show when someone hovers a field.", ""]
    out += ["## Publishing it", "",
            "1. Open the file in Tableau Desktop and enter the database sign-in (the file carries none).",
            "2. Server > Publish Data Source, to the same project under the **same data source name**, with *Overwrite* on. "
            "Server matches on that name, not on the file name. You need to own it or lead the project.",
            "3. Re-embed or re-enter credentials as before. Check its certification afterwards.",
            "4. To undo: the data source's revision history on Server keeps the version before.", ""]
    out += ["## Warnings", ""] + ["- " + w for w in rep["warnings"]] + [""] if rep["warnings"] else []
    return "\n".join(out)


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

def run(path, out_dir, ours_rows=None, cat=None, datasource=None):
    """Steps 1 to 4 in one go: rows.csv, issues.md, review.md, fill.csv in out_dir."""
    os.makedirs(out_dir, exist_ok=True)
    src = load(path, datasource)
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


def publish(path, rows_path, out_dir, datasource=None):
    src = load(path, datasource)
    rows = blend.read_rows(rows_path)
    text, rep = write_back(src, rows)
    dest = save(src, text, out_dir)
    with open(os.path.join(out_dir, "receipt.json"), "w") as f:
        json.dump({"by": VERSION, "file": os.path.basename(dest), "names_kept": True, "unchanged": text is None, **rep}, f, indent=1)
    with open(os.path.join(out_dir, "change-note.md"), "w", encoding="utf-8") as f:
        f.write(change_note(src, rep))
    return dest, rep


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[2])
    sp = ap.add_subparsers(dest="cmd", required=True)
    r = sp.add_parser("read", help="steps 1 to 4: rows.csv, issues.md, review.md, fill.csv")
    r.add_argument("file")
    r.add_argument("out")
    r.add_argument("--ours", help="a metadata.csv from bi-blend (the semantic layer we hold for the same database)")
    r.add_argument("--url", help="the database URL that metadata.csv is bound to (read-only)")
    r.add_argument("--datasource", help="in a workbook, the data source to improve, by name or caption (default: the first)")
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
    aa.add_argument("--kind", nargs="+", choices=sorted(set(KINDS.values())), default=["captions", "descriptions", "pane"],
                    help="what to approve together; hides only when named, because a hidden field breaks the sheets that use it")
    w = sp.add_parser("write", help="step 5: the same file back, improved")
    w.add_argument("file")
    w.add_argument("rows")
    w.add_argument("out")
    w.add_argument("--datasource")
    x = ap.parse_args(argv)
    if x.cmd == "read":
        ours = cat = None
        if x.ours:
            import dbconnect as dbc
            cat = dbc.catalog(dbc.connect(x.url))
            ours = blend.read_rows(x.ours)
        res = run(x.file, x.out, ours, cat, x.datasource)
        props = sum(1 for r in res["rows"] if r["status"] == "proposed")
        print("read %d fields; %d issues; %d proposals; files in %s" % (len(res["inventory"]["fields"]), len(res["issues"]), props, x.out))
    elif x.cmd == "accept":
        new, skipped = accept(x.fill, x.rows)
        print("%d proposals appended" % len(new) + "".join("\nskipped: " + s for s in skipped))
    elif x.cmd == "approve":
        print("%d approved" % len(blend.approve(x.rows, x.subject, x.attr)))
    elif x.cmd == "approve-all":
        print("%d approved (%s)" % (len(approve_all(x.rows, x.origin, kinds=x.kind)), ", ".join(x.kind)))
    elif x.cmd == "write":
        dest, rep = publish(x.file, x.rows, x.out, x.datasource)
        print("wrote %s: %d fields changed, %d refused, %d held, %d proposals still waiting; change-note.md for the steward" % (
            dest, len([c for c in rep["changed"] if c["field"] != "(data pane)"]), len(rep["refused"]), len(rep["held"]), rep["proposed"])
              + "".join("\nwarning: " + w for w in rep["warnings"]))


if __name__ == "__main__":
    main()
