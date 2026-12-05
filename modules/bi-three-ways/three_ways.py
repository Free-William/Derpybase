#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
# DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
"""Bring your Tableau semantic layer. Leave three ways. (DRAFT, invented data.)

A team's existing Tableau data source (the plain, hand-built "Claims (Heronwood)" from bi-improve) goes in. DERPYBase
connects to it, gathers its metadata and its statistics, fills Studio's pictures with them, and lets a person build a
visualization. Then it comes out one of three ways:

  1. Native:   only what Tableau or Power BI draws itself, but on our semantic layer (the improved data source).
  2. Full set: every DERPYBase visualization. Each one states what its export keeps, approximates and loses.
  3. Suite:    Studio's UX, with our plugin drawing the real thing inside Tableau or Power BI.

Every step is a real run of the modules that already exist: bi-improve (T1b) reads and improves the data source,
the round trip's gathering pack (kernel/bi_roundtrip.py) gathers the profile, and bi-plugin's builds are the plugins.

  python three_ways.py build OUT_DIR     data.json + downloads/ (workbook, Power BI project, improved data source)
"""
import csv
import glob
import io
import json
import os
import re
import shutil
import sqlite3
import sys
import tempfile
import xml.etree.ElementTree as ET
import zipfile

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.join(HERE, "..", "..")
for p in (os.path.join(ROOT, "modules", "bi-improve"), os.path.join(ROOT, "modules", "bi-blend"), os.path.join(ROOT, "kernel")):
    sys.path.insert(0, p)
import improve as I  # noqa: E402
import team_source as T  # noqa: E402
import blend  # noqa: E402
import demo_warehouse as dw  # noqa: E402
import bi_roundtrip as b  # noqa: E402

VERSION = "bi-three-ways v0.1 (draft)"
SOURCE = "Claims (Heronwood).tds"


def read_rows(path):
    with open(path, newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


VIZZES = read_rows(os.path.join(HERE, "vizzes.csv"))
SHEETS = read_rows(os.path.join(HERE, "sheets.csv"))


# ------------------------------------------------------------------------------------------- 1. connect (read)

def connect(tmp):
    """The team's data source, read by T1b: every field with its Tableau name, caption, folder, formula and the
    column it reads; the tables and relationships; what's in the way."""
    url = dw.build_sqlite(tmp)
    cat = T.postgres_catalog()
    tds = os.path.join(tmp, SOURCE)
    with open(tds, "w", encoding="utf-8") as f:
        f.write(T.team_tds(cat))
    res = I.run(tds, os.path.join(tmp, "improve"), dw.semantic_rows(cat), cat)
    return url, cat, tds, res


# ------------------------------------------------------------------------------------------- 2. gather (profile)

def gather(tds, db_path, tmp):
    """The gathering pack a team would run where its data lives (read-only SQL, one statement per column), run here
    against the demo warehouse. Returns the profile rows (tbl, col, metric, v, n) and the pack's SQL."""
    ir = b.import_tableau(tds)
    pack = os.path.join(tmp, "gather")
    b.gather_pack(ir, pack, sql_dialect="sqlite")
    sql = open(os.path.join(pack, "derpy_gather.sql"), encoding="utf-8").read()
    con = sqlite3.connect(db_path)
    prof = []
    statements = [s.strip() for s in sql.split(";\n") if "SELECT" in s]
    for st in statements:
        body = "\n".join(l for l in st.splitlines() if not l.startswith("--"))
        body = re.sub(r"\[heronwood\]\.\[([^\]]+)\]", r'"\1"', body)          # the warehouse's schema, as SQLite names it
        for tbl, col, metric, v, n in con.execute(body):
            prof.append({"tbl": tbl, "col": col, "metric": metric, "v": v, "n": n})
    # bins for the numbers, so a field card can draw its distribution (read-only too)
    for t in ir["tables"]:
        for c in t["columns"]:
            if c.get("calc") or c.get("datatype") not in ("int64", "double", "decimal"):
                continue
            src = (c.get("source_column") or c["name"]).strip("[]")
            vals = [r[0] for r in con.execute('SELECT "%s" FROM "%s" WHERE "%s" IS NOT NULL' % (src, t["source"]["tableau_relation"], src))]
            if not vals:
                continue
            lo, hi = min(vals), max(vals)
            k = 12
            w = (hi - lo) / k or 1
            bins = [0] * k
            for v in vals:
                bins[min(k - 1, int((v - lo) / w))] += 1
            prof.append({"tbl": t["name"], "col": c["name"], "metric": "bins", "v": json.dumps([lo, hi]), "n": json.dumps(bins)})
    con.close()
    return ir, prof, len(statements)


# ------------------------------------------------------------------------------------------- 3. the rows the pictures draw

CLAIMS_SQL = """
SELECT c.chain_id, c.member_id, c.svc_month, c.paid_amt, c.provider_name, p.specialty, c.payer_code, y.payer_name,
       c.dx_code, c.bill_kind, c.claim_status, c.claim_count, CASE WHEN h.chain_id IS NULL THEN 0 ELSE 1 END AS held
FROM fct_claim c LEFT JOIN dim_provider p ON p.provider_name = c.provider_name
LEFT JOIN dim_payer y ON y.payer_code = c.payer_code LEFT JOIN held_chain h ON h.chain_id = c.chain_id
UNION ALL
-- held chains never reach fct_claim: they wait in held_chain, so a total over the fact rows is partial where they sit
SELECT h.chain_id, NULL, h.svc_month, h.held_amt, h.provider_name, p.specialty, h.payer_code, y.payer_name,
       NULL, NULL, 'held', 0, 1
FROM held_chain h LEFT JOIN dim_provider p ON p.provider_name = h.provider_name LEFT JOIN dim_payer y ON y.payer_code = h.payer_code
ORDER BY 1
"""


def claims(db_path):
    con = sqlite3.connect(db_path)
    cur = con.execute(CLAIMS_SQL)
    cols = [d[0] for d in cur.description]
    out = [dict(zip(cols, r)) for r in cur]
    con.close()
    return out


# ------------------------------------------------------------------------------------------- 4. lane 1: our layer, native

def improved_source(tds, tmp):
    """T1b's write-back with every proposal approved except hides: the same file, every field name kept."""
    rp = os.path.join(tmp, "improve", "rows.csv")
    I.accept(os.path.join(ROOT, "modules", "bi-improve", "demo_fill.csv"), rp)
    I.approve_all(rp)
    dest, rep = I.publish(tds, rp, os.path.join(tmp, "improved"))
    return dest, rep


def with_rows(ir, db_path):
    """Attach the warehouse's rows to each imported table, so the files open with data anywhere (CSV inside the
    packaged workbook) instead of asking for the team's Postgres sign-in."""
    ir = json.loads(json.dumps(ir))
    ir["origin"].pop("tableau_connection", None)
    con = sqlite3.connect(db_path)
    for t in ir["tables"]:
        rel = t["source"]["tableau_relation"]
        cols = [c for c in t["columns"] if not c.get("calc")]
        q = 'SELECT %s FROM "%s"' % (", ".join('"%s"' % (c.get("source_column") or c["name"]).strip("[]") for c in cols), rel)
        t["rows"] = [{c["name"]: v for c, v in zip(cols, r)} for r in con.execute(q)]
        # the rows travel as packaged CSV files, so the table is addressed as one ([fct_claim#csv], rows in fct_claim.csv),
        # not by the team's Postgres name ([heronwood].[fct_claim]), which Desktop can't find in a text connection
        # (BEAST-Claude, Habitat 534 T1)
        t["source"] = {"kind": "table", "tableau_relation": rel, "tableau_table": "[%s#csv]" % rel, "file": rel + ".csv"}
    con.close()
    return ir


def _name(ds, field):
    """The column element for a Tableau field name (or its caption), in a datasource element."""
    for c in ds.findall("column"):
        n = (c.get("name") or "").strip("[]")
        if n == field or c.get("caption") == field:
            return c
    raise KeyError(field)


AGG = {"sum": ("sum", "Sum"), "countd": ("ctd", "CountD"), "count": ("cnt", "Count")}
MARK = {"bar": "Bar", "line": "Line", "area": "Area", "heat": "Square", "treemap": "Square", "point": "Circle",
        "table": "Text", "pie": "Pie", "box": "Circle"}


def _inst(ds_name, col, agg=None):
    n = (col.get("name") or "").strip("[]")
    if agg:
        short, deriv = AGG[agg]
        return {"column": "[%s]" % n, "derivation": deriv, "name": "[%s:%s:qk]" % (short, n), "pivot": "key", "type": "quantitative"}, \
            "[%s].[%s:%s:qk]" % (ds_name, short, n)
    return {"column": "[%s]" % n, "derivation": "None", "name": "[none:%s:nk]" % n, "pivot": "key", "type": "nominal"}, \
        "[%s].[none:%s:nk]" % (ds_name, n)


def native_workbook(ir, sheets):
    """A packaged workbook (.twbx): the improved data source with its rows, and one native sheet per row of
    sheets.csv (bar, line, area, highlight table, treemap, scatter, text table, pie). The data source part comes from
    the round trip's writer, whose files Desktop has opened; the sheets follow the shape Desktop saves."""
    text = b.to_twb(ir)
    wb = ET.fromstring(text.encode("utf-8"))
    ds = wb.find("datasources/datasource")
    dsn = ds.get("name")
    wss = wb.find("worksheets")
    for w in list(wss):
        wss.remove(w)
    win = wb.find("windows")
    for w in list(win):
        win.remove(w)
    for s in sheets:
        ws = ET.SubElement(wss, "worksheet", {"name": s["title"]})
        tl = ET.SubElement(ws, "table")
        view = ET.SubElement(tl, "view")
        ET.SubElement(ET.SubElement(view, "datasources"), "datasource", {"caption": ds.get("caption"), "name": dsn})
        dep = ET.SubElement(view, "datasource-dependencies", {"datasource": dsn})
        used, refs = [], {}
        for slot in ("rows", "cols", "color", "size", "text", "detail", "wedge"):
            spec = s.get(slot) or ""
            if not spec:
                continue
            agg, _, field = spec.rpartition(":") if ":" in spec else ("", "", spec)
            col = _name(ds, field)
            inst, ref = _inst(dsn, col, agg or None)
            if col not in used:
                used.append(col)
            refs[slot] = (inst, ref)
        for col in used:
            copy = ET.SubElement(dep, "column", {k: v for k, v in col.attrib.items() if not k.startswith("user:") and "}" not in k})
            for child in col:
                if child.tag in ("calculation", "aliases"):
                    copy.append(child)
        seen = set()
        for inst, _ in refs.values():
            if inst["name"] not in seen:
                seen.add(inst["name"])
                ET.SubElement(dep, "column-instance", inst)
        ET.SubElement(view, "aggregation", {"value": "true"})
        ET.SubElement(tl, "style")
        pane = ET.SubElement(ET.SubElement(tl, "panes"), "pane", {"selection-relaxation-option": "selection-relaxation-allow"})
        ET.SubElement(ET.SubElement(pane, "view"), "breakdown", {"value": "auto"})
        ET.SubElement(pane, "mark", {"class": MARK[s["mark"]]})
        enc = [(tag, refs[slot][1]) for slot, tag in (("color", "color"), ("size", "size"), ("text", "text"), ("detail", "lod"), ("wedge", "wedge-size")) if slot in refs]
        if enc:
            e = ET.SubElement(pane, "encodings")
            for tag, ref in enc:
                ET.SubElement(e, tag, {"column": ref})
        ET.SubElement(tl, "rows").text = refs["rows"][1] if "rows" in refs else None
        ET.SubElement(tl, "cols").text = refs["cols"][1] if "cols" in refs else None
        ET.SubElement(ws, "simple-id", {"uuid": "{%s}" % b._uid("ws3", ir["name"], s["title"]).upper()})
    for i, s in enumerate(sheets):
        w = ET.SubElement(win, "window", dict({"class": "worksheet", "name": s["title"]}, **({"maximized": "true"} if i == 0 else {})))
        cards = ET.SubElement(w, "cards")
        left = ET.SubElement(ET.SubElement(cards, "edge", {"name": "left"}), "strip", {"size": "160"})
        for ct in ("pages", "filters", "marks"):
            ET.SubElement(left, "card", {"type": ct})
        top = ET.SubElement(cards, "edge", {"name": "top"})
        for size, ct in (("2147483647", "columns"), ("2147483647", "rows"), ("31", "title")):
            ET.SubElement(ET.SubElement(top, "strip", {"size": size}), "card", {"type": ct})
        ET.SubElement(w, "simple-id", {"uuid": "{%s}" % b._uid("win3", ir["name"], s["title"]).upper()})
    return b._xml_text(wb)


PBI_VISUAL = {"bar": "column", "line": "line", "table": "table", "area": "area", "heat": "matrix", "treemap": "treemap",
              "point": "scatter", "pie": "donut", "box": "column", "waterfall": "waterfall"}


PBI_MEASURES = {"sum:paid_amt": ("Paid", "sum(fct_claim.paid_amt)", "currency"), "sum:claim_count": ("Claims", "sum(fct_claim.claim_count)", None),
                "countd:member_id": ("Members", "count_distinct(fct_claim.member_id)", None)}


def pbi_roles(ir, s):
    """A sheet's shelves as Power BI roles: the axis dimension is Category, the plotted measure Y, and what Tableau puts on
    colour becomes Series (Columns in a matrix); a scatter's second measure is X. Detail is the scatter's Category."""
    ism = lambda k: s.get(k) and ":" in s[k]
    isd = lambda k: s.get(k) and ":" not in s[k]
    mark = s["mark"]
    if mark == "point":       # Tableau: cols = X measure, rows = Y measure, detail = one mark per member
        return {"category": [_pbi_dim(ir, s["detail"])], "values": [PBI_MEASURES[s["rows"]][0]],
                "extra": {"X": [(PBI_MEASURES[s["cols"]][0], False)]}}
    if mark == "treemap":
        return {"category": [_pbi_dim(ir, s["color"])], "values": [PBI_MEASURES[s["size"]][0]], "extra": {}}
    if mark == "heat":        # rows x cols, coloured and labelled by the measure
        return {"category": [_pbi_dim(ir, s["rows"])], "values": [PBI_MEASURES[s["text"]][0]],
                "extra": {"Columns": [(_pbi_dim(ir, s["cols"]), True)]}}
    mea = next(s[k] for k in ("cols", "rows", "size", "text", "wedge") if ism(k))
    dim = next(s[k] for k in ("rows", "cols", "detail") if isd(k))
    extra = {"Series": [(_pbi_dim(ir, s["color"]), True)]} if isd("color") else {}
    return {"category": [_pbi_dim(ir, dim)], "values": [PBI_MEASURES[mea][0]], "extra": extra}


def _add_roles(ir, out, extra_roles):
    """The round trip's report writer fills Category and Y; the other roles go into each visual's query here."""
    for f in glob.glob(os.path.join(out, "*.Report", "definition", "pages", "*", "visuals", "*", "visual.json")):
        j = json.load(open(f))
        try:
            title = j["visual"]["visualContainerObjects"]["title"][0]["properties"]["text"]["expr"]["Literal"]["Value"][1:-1].replace("''", "'")
        except (KeyError, IndexError):
            continue
        for role, fields in extra_roles.get(title, {}).items():
            j["visual"]["query"]["queryState"][role] = {"projections": [b._proj(ir, fld, iscat) for fld, iscat in fields]}
        json.dump(j, open(f, "w"), indent=2)


def keep_calc_names(twb, tds_path, ir):
    """The round trip names a calculation after its table and caption; the team's workbooks refer to the name the
    .tds gave it, so the workbook puts those names back."""
    root = ET.parse(tds_path).getroot()
    orig = {c.get("caption"): c.get("name").strip("[]") for c in root.iter("column") if c.find("calculation") is not None and c.get("caption")}
    for t in ir["tables"]:
        for m in t.get("measures", []):
            if m["name"] in orig:
                twb = twb.replace(b.tableau_measure_name(ir, t["name"], m["name"]), orig[m["name"]])
    return twb, orig


def native_pbip(ir, sheets, out):
    """The same model as a Power BI project, one report page holding one native visual per sheet. Power BI visuals
    read measures, so the three aggregations the sheets use become explicit measures (Tableau aggregates on the
    shelf instead)."""
    ir = json.loads(json.dumps(ir))
    fact = b.table(ir, "fct_claim")
    tmpl = next((m for t in ir["tables"] for m in t.get("measures", []) if m.get("formula")), None)
    for spec, (name, formula, fmt) in PBI_MEASURES.items():
        m = {k: v for k, v in (tmpl or {}).items() if k in ("datatype", "format", "folder")}
        m.update({"name": name, "formula": formula, "description": "%s, from the Tableau shelf aggregation %s." % (name, spec.split(":")[0].upper())})
        if fmt == "currency":
            m["format"] = "$#,##0"
        fact.setdefault("measures", []).append(m)
    extra = {"area": ("areaChart", "Category", "Y"), "matrix": ("pivotTable", "Rows", "Values"), "treemap": ("treemap", "Group", "Values"),
             "scatter": ("scatterChart", "Category", "Y"), "donut": ("donutChart", "Category", "Y"),
             "waterfall": ("waterfallChart", "Category", "Y")}
    saved = dict(b._VISUAL)
    b._VISUAL.update(extra)
    try:
        visuals = []
        extra_roles = {}
        for i, s in enumerate(sheets):
            visuals.append(dict(pbi_roles(ir, s), type=PBI_VISUAL[s["mark"]], title=s["title"],
                                x=20 + (i % 3) * 420, y=20 + (i // 3) * 300, w=400, h=280))
            extra_roles[s["title"]] = pbi_roles(ir, s)["extra"]
        b.write_pbip(ir, out, report={"pages": [{"name": "Native visuals", "visuals": visuals}]})
        _add_roles(ir, out, extra_roles)
    finally:
        b._VISUAL.clear()
        b._VISUAL.update(saved)
    return ir


def _pbi_dim(ir, field):
    """A Tableau field name to the imported model's Table.column: 'payer_code (dim_payer)' -> dim_payer.payer_code;
    a plain name is the fact's column if it has one, else the one table that does."""
    m = re.match(r"^(.*) \((\w+)\)$", field)
    if m:
        return "%s.%s" % (m.group(2), m.group(1))
    tabs = sorted((t["name"] != "fct_claim", t["name"]) for t in ir["tables"] if any(c["name"] == field for c in t["columns"]))
    return "%s.%s" % (tabs[0][1], field)


def _zip_dir(folder, path):
    with zipfile.ZipFile(path, "w", zipfile.ZIP_DEFLATED) as z:
        for root, _, files in os.walk(folder):
            for fn in sorted(files):
                full = os.path.join(root, fn)
                b._zip_add(z, os.path.relpath(full, folder).replace(os.sep, "/"), open(full, "rb").read())


# ------------------------------------------------------------------------------------------- build

def names_kept(before, after):
    """Every column name of the team's .tds is still a column name of ours (T1b changes captions, never names)."""
    names = lambda p: {c.get("name") for c in ET.parse(p).getroot().iter("column")}
    return names(before) <= names(after)


def build(out):
    tmp = tempfile.mkdtemp(prefix="three-ways-")
    url, cat, tds, res = connect(tmp)
    db_path = url.replace("sqlite:///", "")
    ir, prof, nstat = gather(tds, db_path, tmp)
    inv = res["inventory"]
    iss = res["issues"]
    by_field = {}
    for x in iss:
        for n in x["subject"].split(" and "):
            by_field.setdefault(n, []).append(x["kind"])
    pmap = {}
    for p in prof:
        pmap.setdefault((p["tbl"], p["col"]), []).append(p)
    rel_of = {t["name"]: t["source"]["tableau_relation"] for t in ir["tables"]}
    col_of = {}
    for t in ir["tables"]:
        for c in t["columns"]:
            col_of[(t["source"]["tableau_relation"], (c.get("source_column") or c["name"]).strip("[]"))] = (t["name"], c["name"])
    fields = []
    for f in inv["fields"]:
        key = col_of.get((f["relation"], f["remote"])) if f.get("relation") else None
        P = {}
        for p in pmap.get(key, []) if key else []:
            if p["metric"] == "value":
                P.setdefault("top", []).append([p["v"], p["n"]])
            elif p["metric"] == "bins":
                P["range"], P["bins"] = json.loads(p["v"]), json.loads(p["n"])
            elif p["metric"] in ("p0", "p1", "mean"):
                P[p["metric"]] = None if p["v"] in (None, "") else float(p["v"])
            else:
                P[p["metric"]] = p["n"]
        if "top" in P:
            P["top"] = P["top"][:8]
        fields.append({"name": f["name"], "caption": f["caption"], "kind": f["kind"], "role": f["role"], "datatype": f["datatype"],
                       "folder": f["folder"], "desc": f["description"], "table": f["table"], "hidden": f["hidden"],
                       "reads": f["formula"] or "%s.%s" % (f["relation"], f["remote"]), "issues": by_field.get(f["name"], []), "profile": P})
    # what our layer, plain rules and an LLM proposed for it (T1b), one entry per field and attribute
    props = {}
    rp = os.path.join(tmp, "improve", "rows.csv")
    I.accept(os.path.join(ROOT, "modules", "bi-improve", "demo_fill.csv"), rp)
    for r in blend.read_rows(rp):
        if r["status"] == "proposed" and r["subject"].startswith("field:") and r["attr"] in ("caption", "description", "folder"):
            props.setdefault(r["subject"][6:], {})[r["attr"]] = {"value": blend.decode(r["attr"], r["value"]), "origin": r["origin"]}
    kinds = {}
    for x in iss:
        kinds[x["kind"]] = kinds.get(x["kind"], 0) + 1

    # the files each lane hands over
    dl = os.path.join(out, "downloads")
    shutil.rmtree(dl, ignore_errors=True)
    os.makedirs(dl)
    dest, rep = improved_source(tds, tmp)
    shutil.copy(tds, os.path.join(dl, "Claims (Heronwood) - as the team has it.tds"))
    shutil.copy(dest, os.path.join(dl, "Claims (Heronwood) - our semantic layer.tds"))
    iir = with_rows(b.import_tableau(dest), db_path)
    twb = native_workbook(iir, [s for s in SHEETS if s["tools"] in ("both", "tableau")])
    twb, calcs = keep_calc_names(twb, dest, iir)
    base = "DERPYBase native sheets - open me in Tableau"
    with zipfile.ZipFile(os.path.join(dl, base + ".twbx"), "w", zipfile.ZIP_DEFLATED) as z:
        b._zip_add(z, base + ".twb", twb)
        for name, text in sorted(b.tableau_data_files(iir).items()):
            b._zip_add(z, name, text)
    pb = os.path.join(tmp, "pbip")
    native_pbip(iir, [s for s in SHEETS if s["tools"] in ("both", "powerbi")], pb)
    _zip_dir(pb, os.path.join(dl, "DERPYBase native visuals - Power BI project.zip"))
    for src, name in ((os.path.join(ROOT, "modules", "bi-plugin", "recipes", "powerbi", "dist"), "DERPYBase hybrids - Power BI visual.pbiviz"),
                      (os.path.join(ROOT, "modules", "bi-plugin", "powerbi", "dist"), "DERPYBase states - Power BI visual.pbiviz")):
        f = sorted(x for x in os.listdir(src) if x.endswith(".pbiviz"))[-1]
        shutil.copy(os.path.join(src, f), os.path.join(dl, name))
    for sub, name in ((("recipes", "tableau", "dist"), "DERPYBase hybrids - Tableau viz extension.zip"),
                      (("tableau", "dist"), "DERPYBase states - Tableau viz extension.zip")):
        tdist = os.path.join(ROOT, "modules", "bi-plugin", *sub)
        if os.path.isdir(tdist):
            _zip_dir(tdist, os.path.join(dl, name))
    files = sorted(os.listdir(dl))
    data = {"by": VERSION, "source": {"file": SOURCE, "name": inv["name"], "fields": fields, "tables": inv["tables"],
                                      "relationships": inv["relationships"], "issues": kinds, "drills": inv["drills"]},
            "gather": {"statements": nstat, "profile_rows": len(prof), "dialect": "sqlite (the demo warehouse; the pack is ANSI SQL)"},
            "proposals": props, "improved": {"changed": len([c for c in rep["changed"] if c["field"] != "(data pane)"]), "names_kept": names_kept(tds, dest), "calcs_kept": sorted(calcs.values())},
            "claims": claims(db_path), "vizzes": VIZZES, "sheets": SHEETS,
            "downloads": [{"file": f, "bytes": os.path.getsize(os.path.join(dl, f))} for f in files]}
    with open(os.path.join(out, "data.json"), "w", encoding="utf-8") as f:
        json.dump(data, f, separators=(",", ":"), default=str)
    shutil.rmtree(tmp, ignore_errors=True)
    return data


if __name__ == "__main__":
    a = sys.argv[1:]
    if len(a) == 2 and a[0] == "build":
        d = build(a[1])
        print("fields %d, profile rows %d, claims %d, downloads %s" % (len(d["source"]["fields"]), d["gather"]["profile_rows"], len(d["claims"]),
                                                                   ", ".join(x["file"] for x in d["downloads"])))
    else:
        sys.exit(__doc__)
