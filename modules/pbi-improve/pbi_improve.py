#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
# DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
"""P1b · Your Power BI semantic model, improved (DRAFT).

A blend module, Power BI's twin of T1b (modules/bi-improve). A team's semantic layer already lives in Power BI, as a
semantic model. This reads one saved as a Power BI Project (.pbip, the TMDL folder Desktop writes, the same folder
Fabric's Git integration commits), keeps it as rows, says what its field list is missing, proposes the rest (from the
semantic layer DERPYBase holds for the same database, and from plain rules), lets a person or an LLM fill in what's
left, and writes the **same TMDL back**, edited in place. Every table, column, measure and hierarchy name stays as it
was, so every report built on the model keeps working.

What may change: descriptions, display folders (nested), hidden flags, format strings, default summarization, sort-by
columns, and new hierarchies. Never a name, an expression, a data type, a partition, a relationship or a role.

Pipeline (spec 15.1), each step with a check and a known-bad input in test_pbi_improve.py:

  1. read      PROJECT -> inventory: tables (and the warehouse table each one reads), columns, measures, hierarchies,
               relationships, auto date/time tables, the fields the project's own report uses.
  2. rows      inventory -> rows.csv: one row per fact, origin "powerbi", approved (it's the team's own).
  3. propose   rows + the semantic layer we hold (optional) -> proposed rows; issues.md says what's wrong today.
  4. fill      fill.csv lists what's still blank; `accept` appends what a person or an LLM wrote, proposed.
  5. write     approved rows -> the same TMDL files, edited in place, + receipt.json + change-note.md. Refused if
               anything outside the writable set would change.

Rows use blend.py's model (subject, attr, value, origin, status, note, learned_at; latest row wins; append only).
Subjects: table:T, column:T[c], measure:T[m], hierarchy:T[h]. Writable attributes: description, folder, hidden,
format, summarize, sort_by (columns), levels (a new hierarchy).

  python pbi_improve.py read PROJECT OUT [--ours metadata.csv --url DB]
  python pbi_improve.py accept fill.csv OUT/rows.csv
  python pbi_improve.py approve-all OUT/rows.csv [--origin O] [--kind descriptions pane formats hides]
  python pbi_improve.py write PROJECT OUT/rows.csv OUT/project
"""
import argparse
import csv
import json
import os
import re
import shutil
import sys
import uuid

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "bi-blend"))
import blend  # noqa: E402
import bi_review  # noqa: E402
import dbconnect as dbc  # noqa: E402

b = blend.b
VERSION = "pbi-improve v0.1 (draft)"
WRITABLE = ("description", "folder", "hidden", "format", "summarize", "sort_by", "levels")
KINDS, DEFAULT_KINDS = bi_review.groups(WRITABLE)
PROP = {"folder": "displayFolder", "format": "formatString", "summarize": "summarizeBy", "sort_by": "sortByColumn",
        "hidden": "isHidden"}
SUMMARIZE = ("none", "sum", "count", "distinctCount", "min", "max", "average")
DECL = re.compile(r"^(\t*)(table|column|measure|hierarchy|level|partition|calculationGroup|calculationItem|variation|"
                  r"expression|relationship|annotation|extendedProperty|changedProperty|perspective|role|cultureInfo)"
                  r"(?:\s+(.*?))?\s*$")
KEYISH = re.compile(r"(^|_)(id|key|code|nbr|num|number|no|npi|zip|year|yr|month|mo|batch)$", re.I)


# ------------------------------------------------------------------------------------------------ TMDL, as lines

def _name(rest):
    """('Name', rest after it) from "'Name' = ..." or "Name = ..."."""
    rest = rest or ""
    if rest.startswith("'"):
        i, out = 1, []
        while i < len(rest):
            if rest[i] == "'":
                if rest[i + 1:i + 2] == "'":
                    out.append("'")
                    i += 2
                    continue
                return "".join(out), rest[i + 1:]
            out.append(rest[i])
            i += 1
        raise ValueError("unclosed quote in %r" % rest)
    m = re.match(r"([^\s=.]+)(.*)$", rest)      # a bare name is one word; 'Table'.Column splits at the dot
    return (m.group(1), m.group(2)) if m else ("", "")


def qn(name):
    """Quote a TMDL name the way Desktop does: bare when it's a plain word."""
    return name if re.fullmatch(r"[A-Za-z_][A-Za-z0-9_]*", name) else "'%s'" % name.replace("'", "''")


def _depth(line):
    return len(line) - len(line.lstrip("\t"))


TMDL_BOOL_FLAGS = frozenset({
    "isHidden", "isPrivate", "isKey", "isNullable", "isUnique",
    "isNameInferred", "isDataTypeInferred", "isAvailableInMdx",
    "isDefaultLabel", "isDefaultImage", "isSimpleMeasure",
    "keepUniqueRows", "showAsVariationsOnly", "isActive",
    "relyOnReferentialIntegrity", "isDefault",
})
AMBIGUOUS_WHY = "expression boundary is ambiguous; edit held to avoid splitting DAX"


def _dax_scan(text):
    """Scan DAX text outside quoted strings, bracketed identifiers, and comments; return (has_open_context, stripped_code)."""
    par = brc = 0
    in_brk = False
    in_block = False
    out = []
    i, n = 0, len(text)
    quote = None
    while i < n:
        ch = text[i]
        if quote:
            if ch == quote:
                if i + 1 < n and text[i + 1] == quote:
                    i += 2
                    continue
                out.append(ch)
                quote = None
            i += 1
            continue
        if in_brk:
            if ch == "]":
                if i + 1 < n and text[i + 1] == "]":
                    i += 2
                    continue
                out.append(ch)
                in_brk = False
            i += 1
            continue
        if ch in ("'", '"'):
            quote = ch
            out.append(ch)
            i += 1
            continue
        if ch == "[":
            in_brk = True
            out.append(ch)
            i += 1
            continue
        if (ch == "/" and i + 1 < n and text[i + 1] == "/") or (ch == "-" and i + 1 < n and text[i + 1] == "-"):
            nl = text.find("\n", i + 2)
            if nl < 0:
                break
            out.append("\n")
            i = nl + 1
            continue
        if ch == "/" and i + 1 < n and text[i + 1] == "*":
            end = text.find("*/", i + 2)
            out.append(" ")
            if end < 0:
                in_block = True
                break
            i = end + 2
            continue
        if ch == "(":
            par += 1
        elif ch == ")" and par > 0:
            par -= 1
        elif ch == "{":
            brc += 1
        elif ch == "}" and brc > 0:
            brc -= 1
        out.append(ch)
        i += 1
    return (par > 0 or in_brk or brc > 0 or in_block or quote is not None), "".join(out)


def _dax_incomplete(text):
    """True when DAX expression text ends in an unclosed delimiter/comment/string, RETURN, or trailing operator."""
    if not text:
        return False
    open_ctx, cleaned = _dax_scan(text)
    if open_ctx:
        return True
    tail = cleaned.rstrip()
    if re.search(r"\bRETURN\s*$", tail, re.I):
        return True
    if re.search(r"(?:&&|\|\||[+\-*/^&=<>!,]|\b(?:IN|NOT))\s*$", tail, re.I):
        return True
    return False


def _tmdl_prop_or_decl(line, d):
    """True when `line` starts a genuine TMDL property, boolean flag, child object or /// comment at depth d + 1."""
    stripped = line.rstrip("\r")
    if _depth(stripped) != d + 1:
        return False
    body = stripped.lstrip("\t")
    if body.startswith("///"):
        return True
    if DECL.match(stripped):
        return True
    if re.match(r"^[A-Za-z][A-Za-z0-9_]*:(?!=)", body):
        return True
    bm = re.match(r"^([A-Za-z][A-Za-z0-9_]*)[ \t]*$", body)
    return bool(bm and bm.group(1) in TMDL_BOOL_FLAGS)


def parse_objects(lines):
    """Every object in a TMDL file: kind, name, depth, its declaration line, its /// description lines, where its body
    ends, its expression (single or multi-line, fenced or indented), and its property lines {property: index}."""
    objs, i, n = [], 0, len(lines)
    while i < n:
        line = lines[i]
        m = DECL.match(line)
        if not m or line.strip().startswith("///"):
            st = line.rstrip()
            if st.endswith("=") or st.endswith("```") or re.match(r"^\t*(?:source|expression)\s*=\s*\S", st):
                d0, i = _depth(line), i + 1
                if st.endswith("```"):
                    while i < n and lines[i].strip() != "```":
                        i += 1
                    i += 1
                else:
                    while i < n and (not lines[i].strip() or _depth(lines[i]) > d0 or (
                            _depth(lines[i]) == d0 and lines[i].strip() == "in")):
                        i += 1
                continue
            i += 1
            continue
        d, kind = len(m.group(1)), m.group(2)
        name, after = _name(m.group(3)) if m.group(3) else ("", "")
        expr, ambiguous_expr, j = None, False, i + 1
        if "=" in after:
            first = after.split("=", 1)[1].strip()
            if first.startswith("```"):
                body = []
                while j < n and lines[j].strip() != "```":
                    body.append(lines[j])
                    j += 1
                j += 1
                expr = "\n".join(x.strip() for x in body)
            elif first:
                # C118-F01: multi-line DAX/M expressions in Desktop TMDL frequently start on the '=' line
                # (including bare DAX words like RETURN/Total and blank lines inside the expression). Look ahead
                # past blank lines so blank continuations are consumed while stopping at genuine TMDL properties/flags.
                if kind in ("measure", "column", "expression", "calculationItem"):
                    k_next = j
                    while k_next < n and not lines[k_next].strip():
                        k_next += 1
                    starts_cont = False
                    if k_next < n:
                        nd = _depth(lines[k_next])
                        starts_cont = (
                            nd >= d + 2
                            or (nd == d + 1 and not _tmdl_prop_or_decl(lines[k_next], d))
                            or (nd == d and lines[k_next].strip()[0] in ")]}" and not DECL.match(lines[k_next]))
                        )
                    if starts_cont:
                        body = [first]
                        while j < n:
                            ln = lines[j]
                            st_ln = ln.strip()
                            if not st_ln:
                                body.append(ln)
                                j += 1
                                continue
                            ld = _depth(ln)
                            if ld >= d + 2:
                                body.append(ln)
                                j += 1
                                continue
                            if ld == d + 1 and not _tmdl_prop_or_decl(ln, d):
                                body.append(ln)
                                j += 1
                                continue
                            if ld == d and st_ln[0] in ")]}" and not DECL.match(ln):
                                body.append(ln)
                                j += 1
                                continue
                            break
                        while body and not body[-1].strip():
                            body.pop()
                            j -= 1
                        expr = "\n".join(x.strip() for x in body)
                    else:
                        expr = first
                    # Hold edits when the expression boundary is genuinely ambiguous (unclosed delimiters/comments/strings,
                    # trailing RETURN/operator, or a bare TMDL flag word matching a VAR name).
                    if _dax_incomplete(expr):
                        ambiguous_expr = True
                    else:
                        s_next = j
                        while s_next < n and not lines[s_next].strip():
                            s_next += 1
                        if s_next < n and _depth(lines[s_next]) == d + 1:
                            bm = re.match(r"^([A-Za-z][A-Za-z0-9_]*)[ \t]*$", lines[s_next].rstrip("\r").lstrip("\t"))
                            if bm and bm.group(1) in TMDL_BOOL_FLAGS:
                                _, cleaned_expr = _dax_scan(expr)
                                var_names = {v.lower() for v in re.findall(r"\bVAR\s+([A-Za-z_][A-Za-z0-9_]*)\b", cleaned_expr, re.I)}
                                if bm.group(1).lower() in var_names:
                                    ambiguous_expr = True
                else:
                    expr = first
            else:                     # the expression is on the deeper lines that follow
                body = []
                while j < n and (not lines[j].strip() or _depth(lines[j]) >= d + 2):
                    body.append(lines[j])
                    j += 1
                while body and not body[-1].strip():
                    body.pop()
                    j -= 1
                expr = "\n".join(x.strip() for x in body)
        expr_end = j
        k = i - 1
        while k >= 0 and lines[k].startswith("\t" * d + "///") and _depth(lines[k]) == d:
            k -= 1
        end = expr_end
        while end < n and (not lines[end].strip() or _depth(lines[end]) > d):
            end += 1
        while end > expr_end and not lines[end - 1].strip():
            end -= 1
        props = {}
        for x in range(expr_end, end):
            pm = re.match(r"^\t{%d}([A-Za-z][A-Za-z0-9_]*)(?::\s*(.*)|[ \t]*)$" % (d + 1), lines[x].rstrip("\r"))
            if pm:
                key, value = pm.groups()
                if value is None and key not in TMDL_BOOL_FLAGS:
                    continue
                # Token padding is syntax. Spaces in source names and format strings can be data.
                if key in ("dataType", "summarizeBy") and value is not None:
                    value = value.rstrip(" \t")
                props[key] = (x, value)
        objs.append({"kind": kind, "name": name, "depth": d, "decl": i, "desc_from": k + 1, "expr": expr,
                     "expr_end": expr_end, "end": end, "props": props, "ambiguous_expr": ambiguous_expr,
                     "description": "\n".join(re.sub(r"^\t*/// ?", "", lines[x].rstrip("\r")) for x in range(k + 1, i)) or None})
        i = expr_end if expr_end > i + 1 else i + 1         # never read an expression's own lines as objects
    return objs


def _children(objs, parent):
    return [o for o in objs if o["depth"] == parent["depth"] + 1 and parent["decl"] < o["decl"] < parent["end"]]


# ------------------------------------------------------------------------------------------------ 1. read

def find_definition(path):
    """The TMDL folder of a project: a .pbip, a .SemanticModel folder, its definition folder, or a folder holding one."""
    p = os.path.abspath(path)
    if p.endswith(".pbip"):
        p = os.path.dirname(p)
    if os.path.isfile(os.path.join(p, "model.tmdl")):
        return p
    if os.path.isfile(os.path.join(p, "definition", "model.tmdl")):
        return os.path.join(p, "definition")
    hits = [os.path.join(p, d, "definition") for d in sorted(os.listdir(p)) if d.endswith(".SemanticModel")]
    hits = [h for h in hits if os.path.isfile(os.path.join(h, "model.tmdl"))]
    if len(hits) == 1:
        return hits[0]
    if any(os.path.isfile(os.path.join(p, d, "model.bim")) for d in os.listdir(p) if d.endswith(".SemanticModel")):
        raise ValueError("this project stores its model as model.bim: open it in Desktop and turn on the TMDL format "
                         "(Options > Preview features > Store semantic model using TMDL format), save, and run again")
    raise ValueError("no TMDL semantic model found in %s (one .SemanticModel folder with definition/model.tmdl)" % path)


def _read(path):
    with open(path, "rb") as f:
        raw = f.read()
    bom = raw.startswith(b"\xef\xbb\xbf")
    text = raw[3:].decode("utf-8") if bom else raw.decode("utf-8")
    nl = "\r\n" if "\r\n" in text else "\n"
    return text.replace("\r\n", "\n"), bom, nl


def report_fields(defn):
    """Fields the project's own report uses, as (table, field) pairs; other reports on the published model aren't
    visible from here, which change-note.md says."""
    rp = os.path.dirname(os.path.dirname(defn))
    used = set()
    for root, _d, files in os.walk(rp):
        if ".Report" not in root:
            continue
        for f in files:
            if f.endswith(".json"):
                try:
                    with open(os.path.join(root, f), encoding="utf-8") as fh:
                        text = fh.read()
                except OSError:
                    continue
                for m in re.finditer(r'"SourceRef":\s*\{\s*"Entity":\s*"((?:[^"\\]|\\.)*)"\s*\}\s*\},\s*"Property":\s*"((?:[^"\\]|\\.)*)"', text):
                    used.add((json.loads('"%s"' % m.group(1)), json.loads('"%s"' % m.group(2))))
    return used


def load(path):
    """The inventory of a project's semantic model."""
    defn = find_definition(path)
    inv = {"definition": defn, "tables": [], "relationships": [], "auto_dates": [], "files": {}}
    tdir = os.path.join(defn, "tables")
    for fn in sorted(os.listdir(tdir)) if os.path.isdir(tdir) else []:
        if not fn.endswith(".tmdl"):
            continue
        rel = os.path.join("tables", fn)
        text, _bom, _nl = _read(os.path.join(defn, rel))
        lines = text.split("\n")
        objs = parse_objects(lines)
        top = next(o for o in objs if o["kind"] in ("table", "calculationGroup") and o["depth"] == 0)
        kids = _children(objs, top)
        anns = {o["name"] for o in kids if o["kind"] == "annotation"}
        t = {"name": top["name"], "file": rel, "description": top["description"], "hidden": "isHidden" in top["props"],
             "auto_date": "__PBI_LocalDateTable" in anns or "__PBI_TemplateDateTable" in anns or
                          "showAsVariationsOnly" in top["props"] or "isPrivate" in top["props"],
             "db_table": None, "schema": None, "columns": [], "measures": [], "hierarchies": [], "mode": None}
        for o in kids:
            if o["kind"] == "partition":
                src = "\n".join(lines[o["decl"]:o["end"]])
                im = re.findall(r'Item\s*=\s*"((?:[^"]|"")*)"', src)
                sm = re.search(r'Schema\s*=\s*"((?:[^"]|"")*)"', src)
                # only a plain navigation to one table matches our layer; a filter, a native query or a join is the team's own shape
                if len(im) == 1 and not re.search(r"Table\.(SelectRows|Join|NestedJoin|Combine|Group)|Value\.NativeQuery|\bQuery\s*=", src):
                    t["db_table"] = im[0].replace('""', '"')
                    t["schema"] = sm.group(1).replace('""', '"') if sm else None
                mm = re.search(r"\n\t+mode:\s*(\w+)", src)
                t["mode"] = mm.group(1) if mm else None
            elif o["kind"] in ("column", "measure"):
                p = {k: v for k, (_i, v) in o["props"].items()}
                f = {"name": o["name"], "description": o["description"], "folder": p.get("displayFolder"),
                     "hidden": "isHidden" in p, "format": p.get("formatString"), "expr": o["expr"]}
                if o["kind"] == "column":
                    f.update({"datatype": p.get("dataType"),
                              "source_column": _name(p["sourceColumn"])[0] if p.get("sourceColumn") else None,
                              "summarize": p.get("summarizeBy"),
                              "sort_by": _name(p["sortByColumn"])[0] if p.get("sortByColumn") else None,
                              "calculated": o["expr"] is not None, "data_category": p.get("dataCategory")})
                    t["columns"].append(f)
                else:
                    t["measures"].append(f)
            elif o["kind"] == "hierarchy":
                lv = []
                for L in _children(objs, o):
                    if L["kind"] == "level":
                        c = L["props"].get("column")
                        lv.append(_name(c[1])[0] if c else L["name"])
                t["hierarchies"].append({"name": o["name"], "levels": lv, "folder": (o["props"].get("displayFolder") or (0, None))[1]})
        inv["tables"].append(t)
        if t["auto_date"]:
            inv["auto_dates"].append(t["name"])
    rp = os.path.join(defn, "relationships.tmdl")
    if os.path.exists(rp):
        text, _b, _n = _read(rp)
        lines = text.split("\n")
        for o in parse_objects(lines):
            if o["kind"] == "relationship" and o["depth"] == 0:
                p = {k: v for k, (_i, v) in o["props"].items()}

                def end(s):
                    tn, rest = _name(s)
                    return tn, _name(rest.lstrip("."))[0]
                if p.get("fromColumn") and p.get("toColumn"):
                    inv["relationships"].append({"from": end(p["fromColumn"]), "to": end(p["toColumn"]),
                                                 "active": (p.get("isActive") or "true").rstrip(" \t") != "false"})
    inv["used"] = report_fields(defn)
    return inv


def subject(kind, t, name=None):
    return "%s:%s" % (kind, t) if name is None else "%s:%s[%s]" % (kind, t, name)


def parse_subject(s):
    """Parse table:T or column/measure/hierarchy:T[name], preserving brackets inside table or member names (C118-F04)."""
    kind, sep, rest = s.partition(":")
    if not sep or kind not in ("table", "column", "measure", "hierarchy") or not rest:
        raise ValueError("not a subject: %r" % s)
    if kind == "table":
        return kind, rest, None
    if rest.endswith("]"):
        bal = 0
        for i in range(len(rest) - 1, -1, -1):
            if rest[i] == "]":
                bal += 1
            elif rest[i] == "[":
                bal -= 1
                if bal == 0:
                    if i > 0 and i < len(rest) - 2:
                        return kind, rest[:i], rest[i + 1:-1]
                    break
    return kind, rest, None


def their_rows(inv, learned_at=None):
    """The model as it is, as rows: origin powerbi, approved (it's the team's own work)."""
    t0 = learned_at or blend.now()
    out = []
    for t in inv["tables"]:
        if t["auto_date"]:
            continue
        out.append(blend.row(subject("table", t["name"]), "_exists", "table", "powerbi", note=t["db_table"] or "", learned_at=t0))
        if t["description"]:
            out.append(blend.row(subject("table", t["name"]), "description", t["description"], "powerbi", learned_at=t0))
        for kind, items in (("column", t["columns"]), ("measure", t["measures"])):
            for f in items:
                s = subject(kind, t["name"], f["name"])
                out.append(blend.row(s, "_exists", kind, "powerbi", note=f.get("source_column") or f["expr"] or "", learned_at=t0))
                for a in ("description", "folder", "format", "summarize", "sort_by"):
                    if f.get(a):
                        out.append(blend.row(s, a, f[a], "powerbi", learned_at=t0))
                if f["hidden"]:
                    out.append(blend.row(s, "hidden", True, "powerbi", learned_at=t0))
        for h in t["hierarchies"]:
            out.append(blend.row(subject("hierarchy", t["name"], h["name"]), "levels", h["levels"], "powerbi", learned_at=t0))
    return out


# ------------------------------------------------------------------------------------------------ 2. issues

_SUM_COL = re.compile(r"^\s*SUM\s*\(\s*('?)([^'\[]+)\1\s*\[([^\]]+)\]\s*\)\s*$", re.I)
_ROW_RATIO = re.compile(r"\b(AVERAGEX|SUMX)\s*\([^,]+,\s*(DIVIDE\s*\(|[^,()]*\]\s*/\s*)", re.I)


def _many_side_keys(inv):
    """(table, column) on the many side of a relationship to a real dimension; an auto date/time table doesn't count."""
    auto = set(inv["auto_dates"])
    return {r["from"] for r in inv["relationships"] if r["to"][0] not in auto}


def issues(inv):
    """What a person opening this model's field list would trip over, per table and field."""
    out = []
    rel_from = _many_side_keys(inv)
    for t in inv["tables"]:
        if t["auto_date"]:
            continue
        vis = [f for f in t["columns"] + t["measures"] if not f["hidden"]]
        if len(vis) > 6 and not any(f["folder"] for f in vis):
            out.append({"kind": "flat", "subject": subject("table", t["name"]), "why": "%d fields in one flat list, no display folders" % len(vis)})
        if re.fullmatch(r"(fct|fact|dim|stg|vw|tbl)_[a-z0-9_]+", t["name"]):
            out.append({"kind": "db_name", "subject": subject("table", t["name"]), "why": "warehouse name showing; renaming breaks reports, so it's suggested in change-note.md, not changed"})
        for f in t["columns"]:
            s = subject("column", t["name"], f["name"])
            if f["hidden"]:
                continue
            if not f["description"]:
                out.append({"kind": "no_description", "subject": s, "why": "no description"})
            if f["summarize"] not in (None, "none") and KEYISH.search(f["name"]):
                out.append({"kind": "summed_key", "subject": s, "why": "an identifier or calendar number added up by default (summarizeBy %s)" % f["summarize"]})
            if (t["name"], f["name"]) in rel_from:
                out.append({"kind": "key_twice", "subject": s, "why": "the many side of a relationship: the same values show on the dimension too"})
        for f in t["measures"]:
            s = subject("measure", t["name"], f["name"])
            if not f["description"]:
                out.append({"kind": "no_description", "subject": s, "why": "no description"})
            if not f["format"]:
                out.append({"kind": "no_format", "subject": s, "why": "no format string: Power BI shows its general number format"})
            if f["expr"] and _ROW_RATIO.search(f["expr"]):
                out.append({"kind": "row_ratio", "subject": s, "why": "averages or adds up a row-by-row ratio; a ratio of sums is usually what's meant"})
    for n in inv["auto_dates"]:
        if not n.startswith("DateTableTemplate"):
            out.append({"kind": "auto_date", "subject": subject("table", n), "why": "auto date/time made a hidden calendar for one date column; "
                        "a shared calendar table (and auto date/time off) is lighter and filters every fact the same way"})
    return out


# ------------------------------------------------------------------------------------------------ 3. propose

def our_layer(rows, cat):
    """The semantic layer DERPYBase holds for the same database, keyed by (warehouse table, column)."""
    ir, _ = blend.build_ir(rows, cat)
    cols, sums, hiers, order = {}, {}, {}, {}
    omit = b.omitted_names(ir)
    for i, k in enumerate(ir["origin"].get("field_order", [])):
        order[tuple(k)] = i + 1
    for t in ir["tables"]:
        db = t["source"]["db_table"]
        for c in t["columns"]:
            cols[(db, c.get("source_column") or c["name"])] = {"description": b.describe(c, "pbi", omit) or None, "caption": c.get("caption"),
                                                                "folder": c.get("folder"), "format": b.fmt_to_pbi(c.get("format")),
                                                                "hidden": bool(c.get("hidden")), "summarize": c.get("summarize"),
                                                                "additivity": (c.get("derpy") or {}).get("additivity")}
        for m in t.get("measures", []):
            mm = re.fullmatch(r"sum\(%s\.(\w+)\)" % re.escape(t["name"]), m.get("formula") or "", re.I)
            if mm:
                sums.setdefault((db, mm.group(1)), []).append(m)
        for h in t.get("hierarchies", []):
            hiers.setdefault(db, []).append({"name": h["name"], "levels": h["levels"], "folder": h.get("folder")})
    sums = {k: {"description": b.describe(v[0], "pbi", omit) or None, "caption": b.caption(v[0]), "folder": v[0].get("folder"),
                "format": b.fmt_to_pbi(v[0].get("format"))} for k, v in sums.items() if len(v) == 1}
    return {"columns": cols, "sums": sums, "hierarchies": hiers, "schema": (cat.get("database") or {}).get("schema")}


def _same_source(t, ours):
    """Our layer speaks for a team table only when it reads the same table: same name, and the same schema when both say."""
    if not (ours and t["db_table"]):
        return False
    a, b_ = (t.get("schema") or "").lower(), (ours.get("schema") or "").lower()
    return not (a and b_ and a != b_)


_THEIRS_ONLY = re.compile(r"^(Held: |DERPY formula: |Status in DERPYBase: )")
_PAIRING = re.compile(r"^(?:Use with|Needs|Don't use with) (.+?): ")


def _for_their_model(desc, names):
    """Our text, cut to what is true of the team's model: no lines about our own file (holds left out, our formula,
    our approval state), and no pairing that names a field their model doesn't have."""
    if not desc:
        return desc
    keep = []
    for line in desc.split("\n"):
        if _THEIRS_ONLY.match(line):
            continue
        m = _PAIRING.match(line)
        if m and m.group(1).lower() not in names:
            continue
        keep.append(line)
    return "\n".join(keep).strip() or None


def _fmt_rule(name):
    n = name.lower()
    if re.search(r"\bto\b|\bvs\.?\b|\bper\b", n) and "pmpm" not in n:
        return None              # "Allowed to Billed", "Paid per visit", "Days to close": the name alone can't say
    if re.search(r"(rate|ratio|pct|percent|share)", n):
        return "0.0%"
    if re.search(r"\b(pmpm|paid|amount|amt|cost|allowed|billed|revenue|sales|charge)", n):
        return "\\$#,0.00;-\\$#,0.00;\\$#,0.00"
    if re.search(r"\b(count|claims|members?|visits|days|months|events)\b", n):
        return "#,0"
    return None


def propose(inv, ours=None, learned_at=None):
    """Proposed rows, each with its origin: the semantic layer we hold where it knows the column ('ours'), else plain
    rules ('rule'). Nothing here reaches the file until approved."""
    t0 = learned_at or blend.now()
    out = []

    def add(s, a, v, origin, note):
        out.append(blend.row(s, a, v, origin, "proposed", note, t0))
    rel_from = _many_side_keys(inv)
    every = set()
    for t in inv["tables"]:
        for f in t["columns"] + t["measures"] + t["hierarchies"]:
            every |= {f["name"].lower(), (_pretty(f["name"]) or f["name"]).lower()}
        every.add(t["name"].lower())
    for t in inv["tables"]:
        if t["auto_date"]:
            continue
        names = {c["name"] for c in t["columns"]}
        same = _same_source(t, ours)
        for f in t["columns"]:
            s = subject("column", t["name"], f["name"])
            mine = ours["columns"].get((t["db_table"], f.get("source_column") or f["name"])) if same else None
            src = mine            # a column gets the column's text, never a measure's: the measure may settle or filter
            if src:
                desc = _for_their_model(src["description"], every)
                if desc and src.get("caption") and src["caption"] not in (f["name"], _pretty(f["name"])):
                    desc += "\nIn DERPYBase: %s." % src["caption"]
                if desc and not f["description"]:
                    add(s, "description", desc, "ours", "from the semantic layer DERPYBase holds for %s.%s" % (t["db_table"], f.get("source_column")))
                if src.get("folder") and not f["folder"]:
                    add(s, "folder", src["folder"].replace("/", "\\"), "ours", "nested display folder from our layer")
                if src.get("format") and not f["format"] and f["datatype"] not in ("string", "dateTime"):
                    add(s, "format", src["format"], "ours", "format from our layer")
                if mine and mine.get("additivity") == "non-additive" and f["summarize"] not in (None, "none"):
                    add(s, "summarize", "none", "ours", "our layer says this number isn't additive")
            if f["summarize"] not in (None, "none") and KEYISH.search(f["name"]) and not any(
                    r["subject"] == s and r["attr"] == "summarize" for r in out):
                add(s, "summarize", "none", "rule", "an identifier or calendar number: adding it up means nothing")
            if (t["name"], f["name"]) in rel_from and not f["hidden"] and (t["name"], f["name"]) not in inv["used"]:
                add(s, "hidden", True, "rule", "the many side of a relationship; the dimension's own column is the one to use. "
                    "Hidden fields keep working in visuals that already use them; check other reports on the model first")
        for f in t["measures"]:
            s = subject("measure", t["name"], f["name"])
            m = _SUM_COL.match(f["expr"] or "")
            mine = None
            if m and ours:
                tt = next((x for x in inv["tables"] if x["name"] == m.group(2).strip()), None)
                if tt and _same_source(tt, ours):
                    mine = ours["sums"].get((tt["db_table"], next((c.get("source_column") for c in tt["columns"] if c["name"] == m.group(3)), m.group(3))))
            if mine:
                desc = _for_their_model(mine["description"], every)
                if desc and mine.get("caption") and mine["caption"] not in (f["name"], _pretty(f["name"])):
                    desc += "\nIn DERPYBase: %s." % mine["caption"]
                if desc and not f["description"]:
                    add(s, "description", desc, "ours", "the measure our layer holds over the same column")
                if mine.get("folder") and not f["folder"]:
                    add(s, "folder", mine["folder"].replace("/", "\\"), "ours", "nested display folder from our layer")
                if mine.get("format") and not f["format"]:
                    add(s, "format", mine["format"], "ours", "format from our layer")
            if not f["format"] and not any(r["subject"] == s and r["attr"] == "format" for r in out) and _fmt_rule(f["name"]):
                add(s, "format", _fmt_rule(f["name"]), "rule", "a format that matches the measure's name; check it")
            if f["expr"] and _ROW_RATIO.search(f["expr"]) and not f["description"]:
                add(s, "description", "Caveat: this averages a ratio computed row by row, so small rows weigh as much as large ones. "
                    "A ratio of sums (DIVIDE(SUM(...), SUM(...))) is usually what's meant. The formula is the team's to change.",
                    "rule", "flagged, not fixed: the formula is the team's")
        for f in t["columns"] + t["measures"]:
            if f["hidden"]:
                continue
            kind = "column" if f in t["columns"] else "measure"
            mine = None
            if same and kind == "column":
                mine = (ours["columns"].get((t["db_table"], f.get("source_column") or f["name"])) or {}).get("caption")
            better = mine or _pretty(f["name"])
            if better and better != f["name"]:
                add(subject(kind, t["name"], f["name"]), "suggested_name", better, "ours" if mine else "rule",
                    "not written: a rename breaks every report that uses the field; listed in change-note.md for the owner")
        if same:
            for h in ours["hierarchies"].get(t["db_table"], []):
                if all(l in names for l in h["levels"]) and not any(x["levels"] == h["levels"] for x in t["hierarchies"]) \
                        and h["name"] not in {x["name"] for x in t["hierarchies"]} | names:
                    s = subject("hierarchy", t["name"], h["name"])
                    add(s, "levels", h["levels"], "ours", "a drill path from our layer")
                    if h.get("folder"):
                        add(s, "folder", h["folder"].replace("/", "\\"), "ours", "its folder in our layer")
    return out


# ------------------------------------------------------------------------------------------------ 4. fill and approve

def fill_sheet(rows, inv):
    """What's still blank after the proposals: one line per visible field without a description."""
    cur = blend.current(rows)
    out = []
    for t in inv["tables"]:
        if t["auto_date"]:
            continue
        for kind, items in (("column", t["columns"]), ("measure", t["measures"])):
            for f in items:
                s = subject(kind, t["name"], f["name"])
                a = cur.get(s, {})
                h = a.get("hidden") or {}
                if f["hidden"] or (h.get("value") == "true" and h.get("status") == "approved"):
                    continue
                if len((a.get("description") or {}).get("value") or "") < 25:
                    out.append({"subject": s, "attr": "description", "value": "",
                                "reads": f["expr"] or "%s.%s" % (t["db_table"] or t["name"], f.get("source_column") or f["name"]),
                                "note": "one or two plain sentences: what it is, its unit, and when not to use it"})
    return out


def check_value(attr, v):
    """(value, None) in the shape the file needs, or (None, why)."""
    if isinstance(v, str):
        v = v.strip()
    if attr == "hidden":
        return bi_review.hidden(v)
    if attr == "summarize":
        return (v, None) if v in SUMMARIZE else (None, "summarize takes one of %s, not %r" % (", ".join(SUMMARIZE), v))
    if attr == "levels":
        if isinstance(v, str):
            try:
                v = json.loads(v)
            except ValueError:
                return None, "levels takes a JSON list of column names"
        return (v, None) if isinstance(v, list) and v and all(isinstance(x, str) for x in v) else (None, "levels takes a list of column names")
    if not isinstance(v, str) or not v.strip():
        return None, "%s takes text" % attr
    v = v.replace("\r\n", "\n").replace("\r", "\n")
    if attr in ("folder", "format", "sort_by") and "\n" in v:
        return None, "%s is one line" % attr
    return v, None


def accept(fill_path, rows_path, who="fill"):
    return bi_review.accept(fill_path, rows_path, who, WRITABLE, check_value)


def approve_all(rows_path, origin=None, who="person", kinds=DEFAULT_KINDS):
    return bi_review.approve_all(rows_path, origin, who, kinds, KINDS)


# ------------------------------------------------------------------------------------------------ 5. write back

def _approved(rows, inv, rep):
    """{subject: {attr: value}} that differ from the file, checked again; anything not writable is refused."""
    cur = blend.current(rows)
    by_table = {t["name"]: t for t in inv["tables"]}
    want = {}
    for s, attrs in cur.items():
        # C118-F02: validate 'levels' before 'folder' so a hierarchy folder never survives when levels were refused
        ordered_attrs = list(attrs.items())
        if "levels" in attrs and "folder" in attrs:
            ordered_attrs.sort(key=lambda kv: 0 if kv[0] == "levels" else 1)
        for a, r in ordered_attrs:
            if a.startswith("_") or r["status"] != "approved" or r["origin"] == "powerbi":
                continue
            if a == "suggested_name":
                rep["refused"].append({"subject": s, "attr": a, "why": "a rename breaks every report that uses the field, "
                                       "so it's the owner's change to make in Desktop; it's listed in change-note.md"})
                continue
            if a not in WRITABLE:
                rep["refused"].append({"subject": s, "attr": a, "why": "not a writable attribute: names, expressions, types, "
                                       "partitions and relationships are the team's"})
                continue
            try:
                kind, tn, name = parse_subject(s)
            except ValueError as e:
                rep["refused"].append({"subject": s, "attr": a, "why": str(e)})
                continue
            t = by_table.get(tn)
            if t is None or t["auto_date"]:
                rep["refused"].append({"subject": s, "attr": a, "why": "no such table in the model"})
                continue
            v, why = check_value(a, blend.decode(a, r["value"]) if a in ("hidden", "levels") else r["value"])
            if why:
                rep["refused"].append({"subject": s, "attr": a, "why": why})
                continue
            if kind == "hierarchy":
                have = next((h for h in t["hierarchies"] if h["name"] == name), None)
                if a == "levels":
                    if have:
                        if have["levels"] != v:
                            rep["refused"].append({"subject": s, "attr": a, "why": "changing an existing hierarchy's levels can break visuals that drill it"})
                        continue
                    cols = {c["name"] for c in t["columns"]}
                    if name in cols | {m["name"] for m in t["measures"]}:
                        rep["refused"].append({"subject": s, "attr": a, "why": "a column or measure already has that name"})
                        continue
                    bad = [l for l in v if l not in cols]
                    if bad:
                        rep["refused"].append({"subject": s, "attr": a, "why": "no column %s in %s" % (bad[0], tn)})
                        continue
                elif a != "folder":
                    rep["refused"].append({"subject": s, "attr": a, "why": "a hierarchy takes levels and folder"})
                    continue
                elif have and have.get("folder") == v:
                    continue
                elif not have and "levels" not in want.get(s, {}):
                    rep["refused"].append({"subject": s, "attr": a, "why": "no hierarchy %s in %s, and no approved levels to make one" % (name, tn)})
                    continue
                want.setdefault(s, {})[a] = v
                continue
            items = t["columns"] if kind == "column" else t["measures"] if kind == "measure" else None
            f = next((x for x in items if x["name"] == name), None) if items is not None else t
            if f is None:
                rep["refused"].append({"subject": s, "attr": a, "why": "no such %s in %s" % (kind, tn)})
                continue
            if kind == "table" and a != "description":
                rep["refused"].append({"subject": s, "attr": a, "why": "a table takes a description only"})
                continue
            if kind == "measure" and a in ("summarize", "sort_by"):
                rep["refused"].append({"subject": s, "attr": a, "why": "%s is a column property" % a})
                continue
            if a == "sort_by":
                tgt = next((c for c in t["columns"] if c["name"] == v), None)
                if tgt is None or v == name:
                    rep["refused"].append({"subject": s, "attr": a, "why": "sort_by names another column of %s" % tn})
                    continue
            if (f.get(a) or (False if a == "hidden" else None)) == v:
                continue
            want.setdefault(s, {})[a] = v
    return want


def _desc_block(text, d):
    return ["%s/// %s" % ("\t" * d, x) if x else "%s///" % ("\t" * d) for x in text.split("\n")]


def _prop_line(a, v, d):
    if a == "hidden":
        return "\t" * (d + 1) + "isHidden" if v else None
    if a == "sort_by":
        v = qn(v)
    return "%s%s: %s" % ("\t" * (d + 1), PROP[a], v)


def edit_table(text, tname, changes):
    """Apply {subject: {attr: value}} to one table file's text. Edits go bottom-up so earlier line numbers hold."""
    lines = text.split("\n")
    objs = parse_objects(lines)
    top = next(o for o in objs if o["depth"] == 0 and o["kind"] in ("table", "calculationGroup"))
    ops = []          # (line index, kind, payload): kind replace | insert | delete; sorted descending
    new_hiers = []
    for s, attrs in changes.items():
        kind, _tn, name = parse_subject(s)
        if kind == "hierarchy" and "levels" in attrs:
            new_hiers.append((name, attrs))
            continue
        o = top if kind == "table" else next(x for x in _children(objs, top) if x["kind"] == kind and x["name"] == name)
        d = o["depth"]
        for a, v in attrs.items():
            if a == "description":
                ops.append((o["desc_from"], "replace_range", (o["decl"], _desc_block(v, d))))
                continue
            if o.get("ambiguous_expr"):
                continue
            prop = PROP[a]
            if prop in o["props"]:
                idx = o["props"][prop][0]
                line = _prop_line(a, v, d)
                ops.append((idx, "delete", None) if line is None else (idx, "replace", line))
            else:
                line = _prop_line(a, v, d)
                if line is not None:
                    ops.append((o["expr_end"], "insert", [line]))
            if a == "summarize":
                ann = next((x for x in _children(objs, o) if x["kind"] == "annotation" and x["name"] == "SummarizationSetBy"), None)
                if ann:          # Desktop re-infers 'Automatic' summarization on refresh; 'User' keeps ours
                    ops.append((ann["decl"], "replace", re.sub(r"=\s*\w+\s*$", "= User", lines[ann["decl"]])))
    if new_hiers:
        kids = _children(objs, top)
        at = next((x["desc_from"] for x in kids if x["kind"] in ("partition", "annotation")), top["end"])
        block = []
        for name, attrs in sorted(new_hiers):
            block += ["\thierarchy %s" % qn(name)]
            if attrs.get("folder"):
                block.append("\t\tdisplayFolder: %s" % attrs["folder"])
            block += ["\t\tlineageTag: %s" % uuid.uuid5(uuid.NAMESPACE_URL, "derpybase-pbi-improve:%s|%s" % (tname, name)), ""]
            for lv in attrs["levels"]:
                block += ["\t\tlevel %s" % qn(lv), "\t\t\tlineageTag: %s" % uuid.uuid5(uuid.NAMESPACE_URL, "derpybase-pbi-improve:%s|%s|%s" % (tname, name, lv)),
                          "\t\t\tcolumn: %s" % qn(lv), ""]
        ops.append((at, "insert", block))
    for idx, kind, payload in sorted(ops, key=lambda x: (x[0], {"insert": 0, "replace": 1, "delete": 1, "replace_range": 2}[x[1]]), reverse=True):
        if kind == "insert":
            lines[idx:idx] = payload
        elif kind == "replace":
            lines[idx] = payload
        elif kind == "delete":
            del lines[idx]
        else:
            end, block = payload
            lines[idx:end] = block
    return "\n".join(lines)


def _sig(inv):
    """Everything P1b must never change: names, expressions, types, sources, partitions' tables and modes, relationships,
    existing hierarchies' levels."""
    out = {"rels": sorted(json.dumps(r, sort_keys=True) for r in inv["relationships"]), "tables": {}}
    for t in inv["tables"]:
        out["tables"][t["name"]] = {
            "db": t["db_table"], "mode": t["mode"], "auto": t["auto_date"],
            "columns": [(c["name"], c["datatype"], c["source_column"], c["expr"], c["data_category"]) for c in t["columns"]],
            "measures": [(m["name"], m["expr"]) for m in t["measures"]]}
    return out


def write_back(src, rows, out_dir):
    """Copy the project to out_dir with the approved changes edited into its TMDL. Returns the report."""
    inv = load(src)
    rep = {"changed": [], "refused": [], "hidden": [], "untouched": True}
    want = _approved(rows, inv, rep)
    root = os.path.abspath(src if not src.endswith(".pbip") else os.path.dirname(src))
    dest = os.path.abspath(out_dir)
    if dest == root or root.startswith(dest + os.sep) or dest.startswith(root + os.sep):
        raise ValueError("write to a new folder outside the project; the original stays as it was until you replace it")
    if os.path.exists(dest):
        mark = os.path.join(dest, "receipt.json")
        try:
            with open(mark) as f:
                ours = json.load(f).get("by", "").startswith("pbi-improve")
        except (OSError, ValueError, AttributeError):
            ours = False
        if os.listdir(dest) and not ours:
            raise ValueError("%s already holds files this tool didn't write; give an empty or new folder" % out_dir)
        shutil.rmtree(dest)
    shutil.copytree(root, dest)
    try:
        return _edit_copy(inv, want, rep, root, dest)
    except BaseException:
        shutil.rmtree(dest, ignore_errors=True)      # never leave a half-written project behind
        raise


def _edit_copy(inv, want, rep, root, out_dir):
    defn_rel = os.path.relpath(inv["definition"], root)
    by_table = {}
    for s, attrs in want.items():
        by_table.setdefault(parse_subject(s)[1], {})[s] = attrs
    applied = {}
    for t in inv["tables"]:
        ch = by_table.get(t["name"])
        if not ch:
            continue
        path = os.path.join(out_dir, defn_rel, t["file"])
        text, bom, nl = _read(path)
        objs = parse_objects(text.split("\n"))
        top = next(o for o in objs if o["depth"] == 0 and o["kind"] in ("table", "calculationGroup"))
        kids = {(x["kind"], x["name"]): x for x in _children(objs, top)}
        filtered = {}
        for s, attrs in ch.items():
            kind, _tn, name = parse_subject(s)
            o = top if kind == "table" else kids.get((kind, name))
            kept = {}
            for a, v in attrs.items():
                if a != "description" and o and o.get("ambiguous_expr"):
                    rep["refused"].append({"subject": s, "attr": a, "why": AMBIGUOUS_WHY})
                else:
                    kept[a] = v
            if kept:
                filtered[s] = kept
                applied[s] = kept
        if not filtered:
            continue
        text = edit_table(text, t["name"], filtered)
        with open(path, "wb") as f:
            f.write((b"\xef\xbb\xbf" if bom else b"") + text.replace("\n", nl).encode("utf-8"))
        for s, attrs in sorted(filtered.items()):
            for a, v in sorted(attrs.items()):
                rep["changed"].append({"subject": s, "attr": a, "value": v})
                if a == "hidden" and v:
                    rep["hidden"].append(s)
    after = load(out_dir)
    if _sig(after) != _sig(inv):
        raise RuntimeError("refused: the edit would change something outside the writable set (names, expressions, types, "
                           "partitions, relationships); nothing was written")
    check = {}
    for t in after["tables"]:
        for kind, items in (("column", t["columns"]), ("measure", t["measures"])):
            for f in items:
                check[subject(kind, t["name"], f["name"])] = f
        check[subject("table", t["name"])] = t
        for h in t["hierarchies"]:
            check[subject("hierarchy", t["name"], h["name"])] = h
    for s, attrs in applied.items():      # every approved value written reads back from the written file
        for a, v in attrs.items():
            got = check.get(s, {}).get(a)
            if a == "hidden":
                got = bool(got)
            if got != v:
                raise RuntimeError("written file doesn't read back: %s %s is %r, wanted %r" % (s, a, got, v))
    rep["definition"] = os.path.join(out_dir, defn_rel)
    return rep


# ------------------------------------------------------------------------------------------------ the notes

def issues_md(inv, iss):
    out = ["# What the field list trips over: %s" % os.path.basename(os.path.dirname(inv["definition"])), ""]
    by = {}
    for i in iss:
        by.setdefault(i["kind"], []).append(i)
    titles = {"no_description": "No description", "flat": "Flat field list", "db_name": "Warehouse names showing",
              "summed_key": "Identifiers added up", "key_twice": "Keys shown twice", "no_format": "Measures with no format",
              "row_ratio": "Row-by-row ratios averaged", "auto_date": "Auto date/time tables"}
    for k, items in by.items():
        out += ["## %s (%d)" % (titles.get(k, k), len(items)), ""] + ["- `%s`: %s" % (i["subject"], i["why"]) for i in items] + [""]
    return "\n".join(out)


def review_md(rows, inv):
    cur = blend.current(rows)
    out = ["# Proposals for %s" % os.path.basename(os.path.dirname(inv["definition"])), "",
           "Nothing below reaches the model until it's approved: `python pbi_improve.py approve-all rows.csv --origin ours` "
           "(or `rule`, or `fill`), or one at a time with `python ../bi-blend/blend.py approve rows.csv SUBJECT ATTR`. "
           "Hides are approved only when asked for: `--kind hides`.", ""]
    by_origin = {}
    for s, attrs in sorted(cur.items()):
        for a, r in attrs.items():
            if r["status"] == "proposed":
                by_origin.setdefault(r["origin"], []).append((s, a, r))
    for o, items in by_origin.items():
        out += ["## From %s (%d)" % ({"ours": "the semantic layer we hold", "rule": "plain rules", "fill": "fill.csv"}.get(o, o), len(items)), ""]
        for s, a, r in items:
            v = r["value"].replace("\n", " ")
            out.append("- `%s` %s = %s%s" % (s, a, v if len(v) < 110 else v[:107] + "...", " (%s)" % r["note"] if r["note"] else ""))
        out.append("")
    return "\n".join(out)


def change_note(inv, rep, suggestions=()):
    out = ["# Change note for the model's owner", "",
           "Every table, column, measure and hierarchy keeps its name, so reports on this model keep working. What changed:", ""]
    out += ["- `%s` %s: %s" % (c["subject"], c["attr"], str(c["value"]).replace("\n", " ")[:120]) for c in rep["changed"]] or ["- nothing"]
    if rep["hidden"]:
        out += ["", "**Hidden now** (visuals that already use them keep working; they leave the field list): " +
                ", ".join("`%s`" % h for h in rep["hidden"])]
    if rep["refused"]:
        out += ["", "**Refused:**"] + ["- `%s` %s: %s" % (x["subject"], x["attr"], x["why"]) for x in rep["refused"]]
    if suggestions:
        out += ["", "**Suggested names** (not changed: a rename breaks every report that uses the field; Desktop fixes the "
                "reports in this file, not other reports on the published model):"] + ["- `%s` -> %s" % s for s in suggestions]
    out += ["", "## Putting it back", "",
            "1. Open the written `.pbip` in Power BI Desktop and look at the field list (the model is the same; only its metadata moved).",
            "2. Publish to the same workspace, replacing the semantic model, or commit the changed TMDL files where the "
            "workspace's Git integration syncs them. The `.tmdl` diff is the review.",
            "3. Reports bound to the model pick up the descriptions and folders at their next open.",
            "4. To undo, publish the original project again (it's untouched; the write went to a new folder)."]
    return "\n".join(out)


def suggest_names(rows):
    """Readable names proposed for fields (our caption, else a plain rule), for the owner to consider."""
    out = []
    for s, attrs in blend.current(rows).items():
        r = attrs.get("suggested_name")
        if r and r["status"] == "proposed":
            out.append((s.split(":", 1)[1], r["value"]))
    return out


def _pretty(name):
    sys.path.insert(0, os.path.join(HERE, "..", "bi-improve"))
    import improve
    return improve.pretty(name)


# ------------------------------------------------------------------------------------------------ CLI

def run(path, out, ours_rows=None, cat=None):
    os.makedirs(out, exist_ok=True)
    inv = load(path)
    rows = their_rows(inv)
    ours = our_layer(ours_rows, cat) if ours_rows and cat else None
    rows += propose(inv, ours)
    rp = os.path.join(out, "rows.csv")
    blend.write_rows(rows, rp)
    iss = issues(inv)
    with open(os.path.join(out, "issues.md"), "w") as f:
        f.write(issues_md(inv, iss))
    with open(os.path.join(out, "review.md"), "w") as f:
        f.write(review_md(rows, inv))
    fill = fill_sheet(rows, inv)
    with open(os.path.join(out, "fill.csv"), "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=["subject", "attr", "value", "reads", "note"], lineterminator="\n")
        w.writeheader()
        w.writerows(fill)
    return {"inventory": inv, "rows": rows, "issues": iss, "fill": fill}


def publish(path, rows_path, out_dir):
    inv = load(path)
    rows = blend.read_rows(rows_path)
    rep = write_back(path, rows, out_dir)
    with open(os.path.join(out_dir, "change-note.md"), "w") as f:
        f.write(change_note(inv, rep, suggest_names(rows)))
    rec = {"by": VERSION, "changed": rep["changed"], "refused": rep["refused"], "hidden": rep["hidden"],
           "counts": {"changed": len(rep["changed"]), "refused": len(rep["refused"])},
           "tested": "Edited in place and read back by %s; names, expressions, types, partitions and relationships compared "
                     "before and after. Loaded by Microsoft's Tabular Object Model in the tests when DERPY_TOMCHECK is set. "
                     "Not yet opened in Power BI Desktop." % VERSION}
    with open(os.path.join(out_dir, "receipt.json"), "w") as f:
        json.dump(rec, f, indent=1)
    return rep, rec


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sp = p.add_subparsers(dest="cmd", required=True)
    r = sp.add_parser("read")
    r.add_argument("project")
    r.add_argument("out")
    r.add_argument("--ours", help="metadata.csv of the semantic layer DERPYBase holds for the same database")
    r.add_argument("--url", help="the database URL (read-only), needed with --ours")
    a = sp.add_parser("accept")
    a.add_argument("fill")
    a.add_argument("rows")
    aa = sp.add_parser("approve-all")
    aa.add_argument("rows")
    aa.add_argument("--origin")
    aa.add_argument("--kind", nargs="+", default=DEFAULT_KINDS, choices=sorted(set(KINDS.values())))
    w = sp.add_parser("write")
    w.add_argument("project")
    w.add_argument("rows")
    w.add_argument("out")
    x = p.parse_args(argv)
    if x.cmd == "read":
        cat = dbc.catalog(dbc.connect(x.url)) if x.ours else None
        res = run(x.project, x.out, blend.read_rows(x.ours) if x.ours else None, cat)
        n = len({r["subject"] for r in res["rows"] if r["status"] == "proposed"})
        print("1. read     %s; %d tables (%d auto date/time)" % (res["inventory"]["definition"], len(res["inventory"]["tables"]), len(res["inventory"]["auto_dates"])))
        print("2. rows     wrote rows.csv (%d rows) and issues.md (%d issues)" % (len(res["rows"]), len(res["issues"])))
        print("3. propose  %d subjects proposed; review.md; fill.csv lists %d blanks" % (n, len(res["fill"])))
    elif x.cmd == "accept":
        new, skipped = accept(x.fill, x.rows)
        print("4. fill     %d proposals appended%s" % (len(new), "; skipped: " + "; ".join(skipped) if skipped else ""))
    elif x.cmd == "approve-all":
        print("approved %d" % len(approve_all(x.rows, x.origin, kinds=x.kind)))
    else:
        rep, rec = publish(x.project, x.rows, x.out)
        print("5. write    %d changes, %d refused; %s; receipt.json, change-note.md" % (len(rep["changed"]), len(rep["refused"]), rep["definition"]))


if __name__ == "__main__":
    main()
