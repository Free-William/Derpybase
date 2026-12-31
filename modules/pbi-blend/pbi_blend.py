#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
# DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
"""P1, metadata on your database, for Power BI (DRAFT): the same rows T1 keeps for Tableau, written as a Power BI
project whose semantic model queries the team's database (DirectQuery by default, or Import).

Design: docs/19-bi-modules.md, section 9. A blend module: nothing the team runs changes, and one metadata.csv feeds
Tableau (modules/bi-blend) and Power BI alike. Steps 1 to 4 are T1's own (connect, profile, rows, drift; run them with
blend.py); this module adds step 5 for Power BI. Standard library only; the TMDL writer is the round trip's
(kernel/bi_roundtrip.py), which Power BI Desktop 2.160 has opened.

  5. publish   approved rows -> <db>.pbip (TMDL semantic model + a Checks report page), receipt.json, review.md,
               witness.json computed by the database itself

What Power BI holds that Tableau's data pane can't, so it travels natively here: display folders at any depth,
inactive relationships (a role-playing date, such as paid month, gets a USERELATIONSHIP measure), and measures across
several facts in one model (PMPM). What it can't: a custom field order (the field list sorts by name inside each
folder; the authored position rides in an annotation so it comes home), and value aliases (a '(label)' column).

  python pbi_blend.py publish URL METADATA.csv OUT [--mode directquery|import] [--witness MEASURE=T.c ...]
                                                  [--server host:port] [--include-proposed] [--synthetic]
"""
import argparse
import copy
import json
import os
import re
import shutil
import sys
import tempfile
import uuid

HERE = os.path.dirname(os.path.abspath(__file__))
BLEND = os.path.join(HERE, "..", "bi-blend")
sys.path.insert(0, BLEND)
sys.path.insert(0, os.path.join(HERE, "..", "..", "kernel"))
sys.path.insert(0, os.path.join(HERE, "..", "pbi-improve"))
import bi_roundtrip as b  # noqa: E402
import blend  # noqa: E402
import dbconnect as dbc  # noqa: E402
import pbi_improve as pimp  # noqa: E402  (its TMDL reader checks what a re-publish would replace)

VERSION = "pbi-blend v0.1 (draft)"
MODES = {"directquery": "directQuery", "import": "import"}
DIMS = ("dual", "directquery")
UNREVIEWED = "Unreviewed"
SERVER_PARAM, DB_PARAM = "DERPY Server", "DERPY Database"


# ------------------------------------------------------------------------------------------------ the connection

def _m_str(v):
    return '"%s"' % b._m_esc(str(v))   # C97R2-13 (Antigravity): '"' alone left a newline free to start a TMDL line


def m_source(dbfacts, db_table):
    """Power Query for one warehouse table, through the two connection parameters, so moving the model from a test
    database to production is one edit in Power BI (Transform data > Edit parameters) and the file holds no login."""
    if dbfacts["kind"] == "postgres":
        return ("let\n"
                "    Source = PostgreSQL.Database(#\"%s\", #\"%s\"),\n"
                "    Data = Source{[Schema=%s, Item=%s]}[Data]\n"
                "in\n"
                "    Data") % (SERVER_PARAM, DB_PARAM, _m_str(dbfacts.get("schema") or "public"), _m_str(db_table))
    if dbfacts["kind"] == "sqlite":
        # Power BI has no SQLite connector of its own: an ODBC driver on the machine is needed (receipt says so)
        return ("let\n"
                "    Source = Odbc.Query(\"driver={SQLite3 ODBC Driver};database=\" & #\"%s\", %s)\n"
                "in\n"
                "    Source") % (DB_PARAM, _m_str('SELECT * FROM "%s"' % db_table.replace('"', '""')))
    raise ValueError("no Power BI connection for %s" % dbfacts["kind"])


def parameters_tmdl(dbfacts, server=None):
    """expressions.tmdl: the server and database as Power Query parameters. Never a username or password."""
    if dbfacts["kind"] == "postgres":
        host = server or "%s:%s" % (dbfacts["server"], dbfacts.get("port") or 5432)
        vals = [(SERVER_PARAM, host, "Host and port of the team's PostgreSQL server"),
                (DB_PARAM, dbfacts["dbname"], "Database the model reads")]
    else:
        vals = [(DB_PARAM, dbfacts.get("file") or "", "Path of the SQLite file, read through an ODBC driver")]
    out = []
    for name, v, d in vals:
        out += ["/// %s. Power BI asks for the login when the model first connects; the file carries none." % d,
                "expression %s = %s meta [IsParameterQuery=true, Type=\"Text\", IsParameterQueryRequired=true]" % (b._q(name), _m_str(v)),
                "\tannotation PBI_ResultType = Text", ""]
    return "\n".join(out)


def mode_for(dbfacts, mode):
    if dbfacts["kind"] == "sqlite" and mode == "directquery":
        return "import", "Generic ODBC sources import only in Power BI; DirectQuery isn't offered for them"
    return mode, None


# ------------------------------------------------------------------------------------------------ role-playing dates

def role_measures(ir):
    """For each inactive relationship (a role-playing date), a measure per one-fact measure on its many side that
    reads that role with USERELATIONSHIP. Tableau's relationships can't express this (T1 leaves paid month out)."""
    out = []
    for r in ir["relationships"]:
        if r.get("active", True):
            continue
        ft, tt = b.table(ir, r["from_table"]), b.table(ir, r["to_table"])
        fc, tc = b.column(ft, r["from_column"]), b.column(tt, r["to_column"])
        role = re.sub(r"\s*\(.*\)$", "", r.get("role") or b.caption(fc)).strip()
        for m in list(ft.get("measures", [])):
            if not m.get("formula") or m.get("_role_of"):
                continue
            try:
                tabs = b._tree_tables(ir, b.parse_formula(ir, m["formula"]))
            except (ValueError, StopIteration):
                continue
            if tabs != {ft["name"]}:
                continue          # a measure that reads two facts: the role belongs to one of them, so it's not offered
            name = "%s by %s" % (b.caption(m), role)
            dax = "CALCULATE(%s, USERELATIONSHIP(%s, %s))" % (
                b._dax_col(b.caption(m)), b._qt(ft["name"]) + b._dax_col(b.caption(fc)), b._qt(tt["name"]) + b._dax_col(b.caption(tc)))
            # C97R3-02 (Antigravity): the copy is as narrow as the measure and the keys it reads, or it went out wider.
            # The measure's sensitivity counts everything its formula reaches (PR 130 review, Codex CB01 and
            # PR130-AG-03: a copy of an internal sum over a restricted column named the omitted measure)
            sens = max([b.effective_sensitivity(ir, m)] + [((o or {}).get("derpy") or {}).get("sensitivity") or "internal" for o in (fc, tc)],
                       key=lambda x: b.AUDIENCE.get(x, 1))
            nm = {"name": name, "_dax": dax, "expression": {"dax": dax}, "_role_of": m["name"], "_role_rel": r,
                  "derpy": {"sensitivity": sens},
                  "folder": m.get("folder"), "format": m.get("format"),
                  "description": "%s, counted by %s instead of %s's active date (an inactive relationship turned on "
                                 "for this measure only)." % (b.caption(m), role, ft["name"])}
            out.append((ft, nm))
    for ft, nm in out:
        ft["measures"].append(nm)
    return [nm for _ft, nm in out]


# ------------------------------------------------------------------------------------------------ the model

def pbi_ir(ir, dbfacts, mode, bare=()):
    """The interchange model with every table's source pointed at the database, and positions kept for the trip home.
    A column nobody has described yet goes in an 'Unreviewed' folder, so a raw plan_code doesn't sit beside reviewed
    fields as if it were one of them."""
    ir = copy.deepcopy(ir)
    bare = set(bare)
    for t in ir["tables"]:
        for c in t["columns"]:
            if "column:%s.%s" % (t["source"]["db_table"], c["name"]) in bare and not c.get("folder") and not c.get("hidden"):
                c["folder"] = UNREVIEWED
    for t in ir["tables"]:
        t["source"] = {"kind": "m", "m": m_source(dbfacts, t["source"]["db_table"]), "db_table": t["source"]["db_table"],
                       "mode": mode}
    order = ir.get("origin", {}).get("field_order") or []
    pos = {(tn, kind, nm): i + 1 for i, (tn, kind, nm) in enumerate(order)}
    for t in ir["tables"]:
        for c in t["columns"]:
            if (t["name"], "c", c["name"]) in pos:
                c.setdefault("derpy", {})["position"] = pos[(t["name"], "c", c["name"])]
        for m in t.get("measures", []):
            if (t["name"], "m", m["name"]) in pos:
                m.setdefault("derpy", {})["position"] = pos[(t["name"], "m", m["name"])]
    return ir


def lineage(ir, *parts):
    """The same object gets the same lineageTag on every publish, keyed on DERPYBase's id, not its caption: Fabric Git
    diffs stay small, and Desktop doesn't mint new ones on first save."""
    return str(uuid.uuid5(uuid.NAMESPACE_URL, "derpybase:%s|%s" % (ir["name"], "|".join(parts))))


def _depth(line):
    return len(line) - len(line.lstrip("\t"))


def _add_lineage(text, ir, t):
    """Insert lineageTag under the table and each column, measure, hierarchy and level; SummarizationSetBy = User on
    each column, as Desktop writes for a summarization someone chose. Expressions are skipped, never edited."""
    ids = {}
    for c in t["columns"]:
        ids[("column", b.caption(c))] = c["name"]
        if c.get("value_labels"):
            ids[("column", b.caption(c) + " (label)")] = c["name"] + "#label"
    for m in t.get("measures", []):
        ids[("measure", b.caption(m))] = m["name"]
    lines = text.split("\n")
    out, i, n, hier = [], 0, len(lines), None
    decl = re.compile(r"^(\t*)(table|column|measure|hierarchy|level) ('(?:[^']|'')*'|[^\s=]+)")
    at_depth = {"table": 0, "column": 1, "measure": 1, "hierarchy": 1, "level": 2}   # C97R2-13: deeper is inside an expression
    while i < n:
        line = lines[i]
        m = decl.match(line)
        if not m or line.lstrip().startswith("///") or len(m.group(1)) != at_depth[m.group(2)]:
            out.append(line)
            i += 1
            continue
        d, kind, raw = len(m.group(1)), m.group(2), m.group(3)
        name = raw[1:-1].replace("''", "'") if raw.startswith("'") else raw
        if kind == "hierarchy":
            hier = name
        key = {"table": ("table",), "level": ("level", hier or "", name)}.get(kind) or (kind, ids.get((kind, name), name))
        if kind == "measure" and name.endswith(" state"):
            key = ("state", name)
        j = i + 1
        while j < n and (not lines[j].strip() or _depth(lines[j]) > d + 1):
            j += 1
        while j - 1 > i and not lines[j - 1].strip():
            j -= 1
        out += lines[i:j]
        out.append("\t" * (d + 1) + "lineageTag: " + lineage(ir, t["name"], *key))
        k = j
        if kind == "column":                       # to the end of the column's own block
            while k < n and (not lines[k].strip() or _depth(lines[k]) > d):
                k += 1
            while k - 1 >= j and not lines[k - 1].strip():
                k -= 1
            out += lines[j:k] + ["", "\t" * (d + 1) + "annotation SummarizationSetBy = User"]
        i = k
    return "\n".join(out)


def _tmdl_ref(val):
    """Table.Column as TMDL writes it, either part quoted ('a.b'), read as parse_tmdl reads a relationship column."""
    tname, after = b._tmdl_name(val)
    if not val.strip().startswith("'") and "." in tname:
        tname, after = tname.split(".", 1)[0], "." + val.strip().split(".", 1)[1]
    return tname, b._tmdl_name(after.lstrip("."))[0]


def fk_pairs(cat):
    """(table, column, ref_table, ref_column) for each single-column foreign key the database declares on a NOT NULL
    column: the only joins Power BI may treat as inner (relyOnReferentialIntegrity) without losing rows."""
    out = set()
    for t in cat["tables"]:
        notnull = {c["name"] for c in t["columns"] if not c.get("nullable", True)}
        for f in t.get("foreign_keys", []):
            if len(f["columns"]) == 1 and f["columns"][0] in notnull:
                out.add((t["name"], f["columns"][0], f["ref_table"], f["ref_columns"][0]))
    return out


def dimension_tables(ir):
    facts = {r["from_table"] for r in ir["relationships"]}
    return {r["to_table"] for r in ir["relationships"]} - facts


def tmdl_files(ir, dbfacts, mode, server=None, cat=None, dims="dual"):
    files = b.tmdl_files(ir)
    pmode = MODES[mode]
    dual = dimension_tables(ir) if (mode == "directquery" and dims == "dual") else set()
    fname = b._table_files(ir)   # the same file names b.tmdl_files wrote (a clash gets a hash suffix)
    by_file = {"tables/%s.tmdl" % fname[t["name"]]: t for t in ir["tables"]}
    for k, text in list(files.items()):
        if k.startswith("tables/"):
            t = by_file.get(k)
            # facts query the database live; dimensions are Dual (Microsoft's guidance for DirectQuery stars: slicers
            # read the cache, and a relationship to the Import holds table stays a regular one); the holds table is a
            # calculated table, so Import, which makes the model composite on purpose
            tm = "dual" if t and t["name"] in dual else pmode
            text = re.sub(r"(\tpartition [^\n]+ = m\n\t\tmode: )import", r"\g<1>%s" % tm, text)
            if t:
                text = _add_lineage(text, ir, t)
            files[k] = text
    if cat is not None and "relationships.tmdl" in files:
        fks = fk_pairs(cat)
        db_of = {t["name"]: t["source"]["db_table"] for t in ir["tables"]}
        col_of = {(t["name"], b.caption(c)): c.get("source_column") or c["name"] for t in ir["tables"] for c in t["columns"]}
        out = []
        for block in files["relationships.tmdl"].split("\n\n"):
            fm = re.search(r"fromColumn: (.+)", block)
            tmm = re.search(r"toColumn: (.+)", block)
            if fm and tmm:   # C97R2-13: read as TMDL names (a dotted caption split at its last '.' before)
                (ft, fc), (tt, tc) = _tmdl_ref(fm.group(1)), _tmdl_ref(tmm.group(1))
                if (db_of.get(ft), col_of.get((ft, fc)), db_of.get(tt), col_of.get((tt, tc))) in fks:
                    block += "\n\trelyOnReferentialIntegrity"
            out.append(block)
        files["relationships.tmdl"] = "\n\n".join(out)
    # Filename collision suffixes belong only to paths. Model references use declared names.
    names = [t["name"] for t in ir["tables"]]
    ht = b.holds_table(ir)
    if ht:
        names.append(ht["name"])
    files["model.tmdl"] = files["model.tmdl"].rstrip("\n") + "\n\n\tannotation PBI_QueryOrder = %s\n\n%s\n" % (
        json.dumps(names), "\n".join("ref table %s" % b._q(nm) for nm in names))
    files["expressions.tmdl"] = parameters_tmdl(dbfacts, server)
    return files


def check_report(ir, witness_requests):
    """One page, 'Checks': a table per check number, the grouping column beside the measure, so a person compares
    what Power BI draws with witness.json. Codes show as their meanings when the column has value labels."""
    visuals = []
    for i, (mname, by) in enumerate(witness_requests):
        _t, m = blend._measure(ir, mname)
        gt, gc = by.split(".", 1)
        t = next(t for t in ir["tables"] if gt in (t["name"], t["source"]["db_table"]))
        visuals.append({"type": "table", "title": "Check %d: %s by %s" % (i + 1, b.caption(m), by),
                        "category": ["%s.%s" % (t["name"], gc)], "values": [m["name"]], "sort": "category",
                        "x": 40 + 410 * (i % 3), "y": 40 + 330 * (i // 3), "w": 390, "h": 310})
    return {"pages": [{"name": "Checks", "visuals": visuals}]}


def not_ours(sm_dir):
    """Tables, columns and measures in an existing model that no DERPYBase row wrote (no DERPY annotation): a
    re-publish would drop them, so it refuses and names them."""
    defn = os.path.join(sm_dir, "definition", "tables")
    if not os.path.isdir(defn):
        return []
    found = []
    for fn in sorted(os.listdir(defn)):
        with open(os.path.join(defn, fn), encoding="utf-8-sig") as f:
            lines = f.read().replace("\r\n", "\n").split("\n")
        objs = pimp.parse_objects(lines)
        for o in objs:
            if o["kind"] not in ("table", "column", "measure"):
                continue
            kids = [x for x in objs if x["decl"] > o["decl"] and x["end"] <= o["end"] and x["kind"] == "annotation"
                    and x["depth"] == o["depth"] + 1]
            if not any(x["name"].startswith("DERPY") for x in kids) and not (o["kind"] == "table" and "isHidden" in o["props"]
                                                                                and fn.startswith("DERPY")):
                found.append("%s %s (%s)" % (o["kind"], o["name"], fn))
    return found


def write_project(ir, dbfacts, mode, out, server=None, witness_requests=(), cat=None, dims="dual"):
    """A Power BI Project (.pbip): the semantic model as TMDL, and a report with the Checks page.

    A re-publish replaces the semantic model only when every table, column and measure in it came from DERPYBase
    rows; anything the team added there is named and the publish refused (pbi_improve edits a team's model in place).
    The report is the team's: an existing one keeps every page and visual, and only the Checks page is replaced."""
    name = b._safe_file(ir["name"])
    sm, rp = name + ".SemanticModel", name + ".Report"
    theirs = not_ours(os.path.join(out, sm))
    if theirs:
        raise ValueError("%s holds objects DERPYBase didn't write, and a re-publish would drop them: %s. Use "
                         "modules/pbi-improve to edit that model in place, or publish to a new folder."
                         % (sm, ", ".join(theirs[:6]) + (" ..." if len(theirs) > 6 else "")))
    files = tmdl_files(ir, dbfacts, mode, server, cat, dims)
    report = check_report(ir, witness_requests) if witness_requests else None
    rfiles = b.pbir_files(ir, rp, sm, report)
    os.makedirs(out, exist_ok=True)
    # build the model beside the old one and swap at the end, so a failure leaves the last good model in place
    stage = tempfile.mkdtemp(prefix=".derpy-", dir=out)
    try:
        b._wjson(os.path.join(stage, "definition.pbism"), {
            "$schema": "https://developer.microsoft.com/json-schemas/fabric/item/semanticModel/definitionProperties/1.0.0/schema.json",
            "version": "4.2", "settings": {}})
        for rel, text in files.items():
            p = os.path.join(stage, "definition", rel)
            os.makedirs(os.path.dirname(p), exist_ok=True)
            with open(p, "w", encoding="utf-8", newline="\n") as f:
                f.write(text)
        old = os.path.join(out, sm)
        if os.path.exists(old):
            plat = os.path.join(old, ".platform")      # Fabric Git's identity for the item stays the same item
            if os.path.exists(plat):
                shutil.copy2(plat, os.path.join(stage, ".platform"))
            shutil.rmtree(old)
        os.replace(stage, old)
    finally:
        shutil.rmtree(stage, ignore_errors=True)
    rdir = os.path.join(out, rp)
    if not os.path.exists(os.path.join(rdir, "definition.pbir")):
        for rel, obj in rfiles.items():
            b._wjson(os.path.join(rdir, rel), obj)
    elif report:
        pid = next(k.split("/")[2] for k in rfiles if k.endswith("/page.json"))
        shutil.rmtree(os.path.join(rdir, "definition", "pages", pid), ignore_errors=True)
        for rel, obj in rfiles.items():
            if rel.startswith("definition/pages/%s/" % pid):
                b._wjson(os.path.join(rdir, rel), obj)
        pj = os.path.join(rdir, "definition", "pages", "pages.json")
        with open(pj, encoding="utf-8-sig") as f:
            order = json.load(f)
        if pid not in order.get("pageOrder", []):
            order.setdefault("pageOrder", []).append(pid)
        b._wjson(pj, order)
    b._wjson(os.path.join(out, name + ".pbip"), {
        "$schema": "https://developer.microsoft.com/json-schemas/fabric/pbip/pbipProperties/1.0.0/schema.json",
        "version": "1.0", "artifacts": [{"report": {"path": rp}}], "settings": {"enableAutoRecovery": True}})
    return {"pbip": os.path.join(out, name + ".pbip"), "semantic_model": os.path.join(out, sm), "report": rdir,
            "tmdl": sorted(files)}


# ------------------------------------------------------------------------------------------------ witness

def pbi_witness(db, ir, requests):
    """blend.db_witness for ordinary measures; a role measure is computed by the database through its own
    relationship (the inactive one turned on, the active one to the same table turned off), as USERELATIONSHIP does."""
    plain, role = [], []
    for mname, by in requests:
        _t, m = blend._measure(ir, mname)
        (role if m.get("_role_of") else plain).append((mname, by, m))
    out = blend.db_witness(db, ir, [(a, c) for a, c, _m in plain]) if plain else None
    for mname, by, m in role:
        r = m["_role_rel"]
        alt = copy.deepcopy(ir)
        for x in alt["relationships"]:
            if x["from_table"] == r["from_table"] and x["to_table"] == r["to_table"]:
                x["active"] = x["from_column"] == r["from_column"]
        w = blend.db_witness(db, alt, [(m["_role_of"], by)])
        for c in w["checks"]:
            c["measure"] = m["name"]
            c["through"] = "%s.%s -> %s.%s (inactive in the model; USERELATIONSHIP turns it on)" % (
                r["from_table"], r["from_column"], r["to_table"], r["to_column"])
        out = out or dict(w, checks=[])
        out["checks"] += w["checks"]
    if out is None:
        return None
    by_label = {}
    for t in ir["tables"]:
        for c in t["columns"]:
            if c.get("value_labels"):
                by_label["%s.%s" % (t["source"]["db_table"], c["name"])] = c["value_labels"]
                by_label["%s.%s" % (t["name"], c["name"])] = c["value_labels"]
    for c in out["checks"]:
        labels = by_label.get(c["by"])
        if labels:
            for k, v in c["results"].items():
                if k in labels:
                    v["label"] = labels[k]     # what Power BI's Checks page shows in place of the code
    out["by"] = VERSION
    out["note"] = ("Computed by the database itself with plain GROUP BY queries. Open the project in Power BI Desktop, go "
                   "to the Checks page, and compare values and states. Not yet compared inside Power BI.")
    return out


# ------------------------------------------------------------------------------------------------ receipt

def one_side_fields(ir):
    """Fields that live on one fact only, for each measure that reads two facts: splitting PMPM by plan_code filters
    the member-month side and not the claims (relationships run fact to dimension), so the number is wrong."""
    out = []
    names = {t["name"] for t in ir["tables"]}
    facts = {r["from_table"] for r in ir["relationships"]}
    keys = {(r["from_table"], r["from_column"]) for r in ir["relationships"]}
    home = {mm["name"]: (t["name"], mm) for t in ir["tables"] for mm in t.get("measures", [])}

    def tables_read(m, seen=()):
        f = m.get("formula") or ""
        got = {t for t in names if re.search(r"(?<![\w.])%s\.\w" % re.escape(t), f)}
        for ref in re.findall(r"\[([^\]]+)\]", f):
            if ref in home and ref not in seen:
                got.add(home[ref][0])
                got |= tables_read(home[ref][1], seen + (ref,))
        return got
    for t in ir["tables"]:
        for m in t.get("measures", []):
            if m.get("_role_of"):
                continue
            reads = tables_read(m) & facts
            if len(reads) < 2:
                continue
            for f in sorted(reads):
                ft = next(x for x in ir["tables"] if x["name"] == f)
                for c in ft["columns"]:
                    if not c.get("hidden") and (f, c["name"]) not in keys and c.get("summarize") in (None, "none"):
                        out.append({"measure": b.caption(m), "field": "%s.%s" % (f, c["name"]), "reads": sorted(reads)})
    return out


def pbi_receipt(ir, rep, dbfacts, mode, mode_note=None, cat=None, dims="dual"):
    r = b.receipt(ir, "powerbi")
    items = []
    for i in r["items"]:
        _t, m = b._find_measure(ir, i["item"].split(".[", 1)[1][:-1]) if ".[" in i["item"] else (None, None)
        if m and m.get("_role_of") and i["status"] == "native":
            i = dict(i, why="DAX written here: CALCULATE with USERELATIONSHIP over the inactive relationship")
        items.append(i)
    items.append({"item": "connection", "status": "native" if dbfacts["kind"] == "postgres" else "fallback",
                  "why": ("PostgreSQL.Database through two parameters (%s, %s), %s; no login in the file"
                          % (SERVER_PARAM, DB_PARAM, MODES[mode]) if dbfacts["kind"] == "postgres" else
                          "Power BI reads SQLite through an ODBC driver the machine must have (SQLite3 ODBC Driver); import only")
                  + ((". " + mode_note) if mode_note else "")})
    if dbfacts.get("sslmode"):
        items.append({"item": "connection sslmode", "status": "fallback",
                      "why": "Power BI's PostgreSQL connector negotiates encryption itself; sslmode=%s isn't written" % dbfacts["sslmode"]})
    items.append({"item": "field order", "status": "fallback",
                  "why": "Power BI's field list sorts by name inside each display folder, with no custom order; folders carry the "
                         "structure, and each field's authored position rides in its DERPY annotation for the trip home"})
    for t in ir["tables"]:
        for c in t["columns"]:
            if c.get("folder") and "/" in c["folder"]:
                items.append({"item": "%s.%s folder" % (t["name"], c["name"]), "status": "native",
                              "why": "display folders nest: '%s'" % c["folder"].replace("/", "\\")})
    if mode == "directquery":
        dual = sorted(dimension_tables(ir)) if dims == "dual" else []
        items.append({"item": "storage", "status": "native",
                      "why": ("facts in DirectQuery; %s in Dual, so slicers read a cache and the database sees fewer queries "
                              "(refresh the cache on a schedule)" % ", ".join(dual)) if dual else "every table in DirectQuery"})
    if cat is not None:
        n = sum(1 for r in ir["relationships"] if (next(t["source"]["db_table"] for t in ir["tables"] if t["name"] == r["from_table"]),
                                                   r["from_column"], next(t["source"]["db_table"] for t in ir["tables"] if t["name"] == r["to_table"]),
                                                   r["to_column"]) in fk_pairs(cat))
        items.append({"item": "referential integrity", "status": "native",
                      "why": "%d relationship(s) rest on a declared NOT NULL foreign key, so Power BI joins them inner "
                             "(relyOnReferentialIntegrity); the rest stay outer joins" % n})
    groups = {}
    for x in one_side_fields(ir):
        f, c = x["field"].split(".", 1)
        groups.setdefault((x["measure"], f, tuple(x["reads"])), []).append(c)
    for (meas, f, reads), cols in groups.items():
        other = " and ".join(r for r in reads if r != f)
        items.append({"item": "%s split by %s-only fields" % (meas, f), "status": "fallback",
                      "why": "%s live on %s alone, so they filter that side of %s and not %s: right when that's meant (PMPM by "
                             "service category), wrong for a member attribute (plan, age band). Give such a field a shared "
                             "dimension before splitting this measure by it" % (", ".join(cols), f, meas, other)})
    unrev = [c["name"] for t in ir["tables"] for c in t["columns"] if c.get("folder") == UNREVIEWED]
    if unrev:
        items.append({"item": "unreviewed columns", "status": "fallback",
                      "why": "%d column(s) no row describes yet sit in an '%s' folder: %s" % (len(unrev), UNREVIEWED, ", ".join(unrev[:8]))})
    for h in rep["held"]:
        items.append({"item": h["subject"], "status": "blocked", "why": "held: " + h["why"]})
    for x in rep["refused"]:
        items.append({"item": x["subject"], "status": "blocked", "why": "refused: " + x["why"]})
    for s in rep["db_comments"]:
        items.append({"item": s, "status": "native", "why": "the database's own comment is kept beside DERPYBase's description"})
    r["items"] = items
    r["counts"] = {k: sum(1 for i in items if i["status"] == k) for k in ("native", "fallback", "blocked")}
    r["blend"] = {"mode": MODES[mode], "bare_columns": rep["bare"], "proposed_left_out": len(rep["proposed"]),
                  "held": len(rep["held"]), "refused": len(rep["refused"]), "rows_used": rep["used"],
                  "role_measures": [m["name"] for t in ir["tables"] for m in t["measures"] if m.get("_role_of")]}
    r["tested"] = ("Written by %s. Loaded and validated by Microsoft's Tabular Object Model (tools/bi-check/tomcheck) and the "
                   "report checked against Microsoft's PBIR schemas when those are set up; not yet opened in Power BI Desktop "
                   "against a live database." % VERSION)
    return r


def review_md(rows, rep, cat):
    return blend.review_md(rows, rep, cat).replace("reaches Tableau", "reaches Power BI or Tableau").replace(
        "left out of Tableau", "left out of Power BI and Tableau").replace("Tableau gets these", "Power BI and Tableau get these")


# ------------------------------------------------------------------------------------------------ publish

def publish(url, metadata, out, mode="directquery", include_proposed=False, witness=(), synthetic=False, server=None,
            dims="dual"):
    if mode not in MODES:
        raise ValueError("mode is directquery or import")
    if dims not in DIMS:
        raise ValueError("dims is dual or directquery")
    for w in witness:
        if not (isinstance(w, (tuple, list)) and len(w) == 2 and all(w) and "." in w[1]):
            raise ValueError("a witness is MEASURE=Table.column, not %r" % ("=".join(w) if isinstance(w, (tuple, list)) else w))
    db = dbc.connect(url)
    cat = dbc.catalog(db)
    new = blend.drift(blend.read_rows(metadata), cat)     # step 4 first, every time: nothing stale reaches Power BI
    blend.write_rows(new, metadata, append=True)
    rows = blend.read_rows(metadata)
    ir, rep = blend.build_ir(rows, cat, include_proposed=include_proposed)
    ir["synthetic"] = bool(synthetic)
    dbfacts = db.facts() if hasattr(db, "facts") else {"kind": "sqlite", "file": cat["database"].get("file")}
    dbfacts.setdefault("kind", "sqlite" if db.dialect == "sqlite" else "postgres")
    mode, note = mode_for(dbfacts, mode)
    ir = pbi_ir(ir, dbfacts, mode, rep["bare"])
    ir["origin"]["by"] = VERSION
    ir["name"] = re.sub(r"\.(db|sqlite3?)$", "", os.path.basename(ir["name"]))   # a SQLite file names the model by its stem
    role_measures(ir)
    for mname, by in witness:                     # every check names a real measure and column before anything is written
        blend._measure(ir, mname)
        gt, gc = by.split(".", 1)
        t = next((t for t in ir["tables"] if gt in (t["name"], t["source"]["db_table"])), None)
        if t is None or not any(c["name"] == gc for c in t["columns"]):
            raise ValueError("witness column %s isn't in the published model" % by)
    paths = write_project(ir, dbfacts, mode, out, server, witness, cat, dims)
    rec = pbi_receipt(ir, rep, dbfacts, mode, note, cat, dims)
    with open(os.path.join(out, "receipt.json"), "w") as f:
        json.dump(rec, f, indent=1)
    with open(os.path.join(out, "review.md"), "w") as f:
        f.write(review_md(rows, rep, cat))
    wit = pbi_witness(db, ir, witness) if witness else None
    if wit:
        with open(os.path.join(out, "witness.json"), "w") as f:
            json.dump(wit, f, indent=1, default=str)
    return {"ir": ir, "report": rep, "paths": paths, "receipt": rec, "witness": wit, "drift": new, "catalog": cat, "mode": mode}


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sp = p.add_subparsers(dest="cmd", required=True)
    pb = sp.add_parser("publish")
    pb.add_argument("url")
    pb.add_argument("metadata")
    pb.add_argument("out")
    pb.add_argument("--mode", default="directquery", choices=sorted(MODES))
    pb.add_argument("--include-proposed", action="store_true")
    pb.add_argument("--witness", nargs="+", action="extend", help="MEASURE=Table.column (repeat the flag or list several)")
    pb.add_argument("--synthetic", action="store_true")
    pb.add_argument("--server", help="host:port Power BI should connect to, when it isn't the host in URL")
    pb.add_argument("--dims", default="dual", choices=DIMS, help="storage mode for dimension tables in a DirectQuery model")
    a = p.parse_args(argv)
    w = [tuple(x.split("=", 1)) for x in a.witness or ()]
    bad = [x for x in w if len(x) != 2]
    if bad:
        p.error("--witness takes MEASURE=Table.column, not %r" % bad[0][0])
    r = publish(a.url, a.metadata, a.out, a.mode, a.include_proposed, w, a.synthetic, a.server, a.dims)
    print("4. drift    read the live catalog; appended %d rows; check: held, not guessed" % len(r["drift"]))
    print("5. publish  read approved rows; wrote %s (%s), receipt.json, review.md%s; check: %d native, %d fallback, %d blocked"
          % (os.path.basename(r["paths"]["pbip"]), MODES[r["mode"]], ", witness.json" if w else "",
             r["receipt"]["counts"]["native"], r["receipt"]["counts"]["fallback"], r["receipt"]["counts"]["blocked"]))


if __name__ == "__main__":
    main()
