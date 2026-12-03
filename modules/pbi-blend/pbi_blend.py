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

HERE = os.path.dirname(os.path.abspath(__file__))
BLEND = os.path.join(HERE, "..", "bi-blend")
sys.path.insert(0, BLEND)
sys.path.insert(0, os.path.join(HERE, "..", "..", "kernel"))
import bi_roundtrip as b  # noqa: E402
import blend  # noqa: E402
import dbconnect as dbc  # noqa: E402

VERSION = "pbi-blend v0.1 (draft)"
MODES = {"directquery": "directQuery", "import": "import"}
SERVER_PARAM, DB_PARAM = "DERPY Server", "DERPY Database"


# ------------------------------------------------------------------------------------------------ the connection

def _m_str(v):
    return '"%s"' % str(v).replace('"', '""')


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
            dax = "CALCULATE([%s], USERELATIONSHIP(%s[%s], %s[%s]))" % (
                b.caption(m).replace("]", "]]"), b._qt(ft["name"]), b.caption(fc).replace("]", "]]"),
                b._qt(tt["name"]), b.caption(tc).replace("]", "]]"))
            nm = {"name": name, "_dax": dax, "expression": {"dax": dax}, "_role_of": m["name"], "_role_rel": r,
                  "folder": m.get("folder"), "format": m.get("format"),
                  "description": "%s, counted by %s instead of %s's active date (an inactive relationship turned on "
                                 "for this measure only)." % (b.caption(m), role, ft["name"])}
            out.append((ft, nm))
    for ft, nm in out:
        ft["measures"].append(nm)
    return [nm for _ft, nm in out]


# ------------------------------------------------------------------------------------------------ the model

def pbi_ir(ir, dbfacts, mode):
    """The interchange model with every table's source pointed at the database, and positions kept for the trip home."""
    ir = copy.deepcopy(ir)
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


def tmdl_files(ir, dbfacts, mode, server=None):
    files = b.tmdl_files(ir)
    pmode = MODES[mode]
    for k, text in list(files.items()):
        if k.startswith("tables/"):
            # every warehouse table queries the database in the chosen mode; calculated tables stay import
            text = re.sub(r"(\tpartition [^\n]+ = m\n\t\tmode: )import", r"\g<1>%s" % pmode, text)
            files[k] = text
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


def write_project(ir, dbfacts, mode, out, server=None, witness_requests=()):
    """A Power BI Project (.pbip): the semantic model as TMDL, and a report with the Checks page."""
    name = b._safe_file(ir["name"])
    sm, rp = name + ".SemanticModel", name + ".Report"
    for d in (sm, rp):                     # a re-publish replaces the model, so a dropped table doesn't linger
        shutil.rmtree(os.path.join(out, d), ignore_errors=True)
    os.makedirs(out, exist_ok=True)
    b._wjson(os.path.join(out, name + ".pbip"), {
        "$schema": "https://developer.microsoft.com/json-schemas/fabric/pbip/pbipProperties/1.0.0/schema.json",
        "version": "1.0", "artifacts": [{"report": {"path": rp}}], "settings": {"enableAutoRecovery": True}})
    b._wjson(os.path.join(out, sm, "definition.pbism"), {
        "$schema": "https://developer.microsoft.com/json-schemas/fabric/item/semanticModel/definitionProperties/1.0.0/schema.json",
        "version": "4.2", "settings": {}})
    files = tmdl_files(ir, dbfacts, mode, server)
    for rel, text in files.items():
        p = os.path.join(out, sm, "definition", rel)
        os.makedirs(os.path.dirname(p), exist_ok=True)
        with open(p, "w", encoding="utf-8", newline="\n") as f:
            f.write(text)
    report = check_report(ir, witness_requests) if witness_requests else None
    for rel, obj in b.pbir_files(ir, rp, sm, report).items():
        b._wjson(os.path.join(out, rp, rel), obj)
    return {"pbip": os.path.join(out, name + ".pbip"), "semantic_model": os.path.join(out, sm), "report": os.path.join(out, rp),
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

def pbi_receipt(ir, rep, dbfacts, mode, mode_note=None):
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

def publish(url, metadata, out, mode="directquery", include_proposed=False, witness=(), synthetic=False, server=None):
    if mode not in MODES:
        raise ValueError("mode is directquery or import")
    os.makedirs(out, exist_ok=True)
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
    ir = pbi_ir(ir, dbfacts, mode)
    ir["origin"]["by"] = VERSION
    ir["name"] = re.sub(r"\.(db|sqlite3?)$", "", os.path.basename(ir["name"]))   # a SQLite file names the model by its stem
    role_measures(ir)
    paths = write_project(ir, dbfacts, mode, out, server, witness)
    rec = pbi_receipt(ir, rep, dbfacts, mode, note)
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
    a = p.parse_args(argv)
    w = [tuple(x.split("=", 1)) for x in a.witness or ()]
    r = publish(a.url, a.metadata, a.out, a.mode, a.include_proposed, w, a.synthetic, a.server)
    print("4. drift    read the live catalog; appended %d rows; check: held, not guessed" % len(r["drift"]))
    print("5. publish  read approved rows; wrote %s (%s), receipt.json, review.md%s; check: %d native, %d fallback, %d blocked"
          % (os.path.basename(r["paths"]["pbip"]), MODES[r["mode"]], ", witness.json" if w else "",
             r["receipt"]["counts"]["native"], r["receipt"]["counts"]["fallback"], r["receipt"]["counts"]["blocked"]))


if __name__ == "__main__":
    main()
