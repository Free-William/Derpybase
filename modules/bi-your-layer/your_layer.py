#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
# DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
"""Your Tableau or Power BI semantic layer: imported, made more useful, back out with a dashboard. (DRAFT, invented data.)

Will's seven-step loop (doc 19 section 4), end to end, for both tools:

  1. Import   a team's own semantic layer: a Tableau data source (.tds) or a Power BI project's TMDL model.
  2. Gather   its metadata (bi-improve / pbi-improve) and statistics (the round trip's read-only gathering pack).
  3. See it   in Studio's metadata pictures: the model, what's described, what's in the way, every field's profile.
  4. Enrich   a person takes or leaves what our layer, plain rules and an LLM proposed, and writes their own.
  5. Lay out  a dashboard from native sheets, with the improved names on every axis.
  6. Save     a .twbx with a real Tableau dashboard, or a .pbip with a dashboard page, plus the team's own file edited
              in place (same names, so every existing workbook and report keeps working).
  7. Open     it in Tableau or Power BI Desktop (BEAST's run, booked).

The browser writes step 6 itself (writers.js). This build gives it the files as the team has them, the inventories,
the proposals and the base sheets; twin.py applies the same choices with the Python modules so the tests can prove the
two agree.

  python your_layer.py build OUT_DIR     OUT_DIR/data.json (and OUT_DIR/base/ with the files, for the tests)
"""
import csv
import json
import os
import re
import shutil
import sqlite3
import sys
import tempfile
import xml.etree.ElementTree as ET

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.normpath(os.path.join(HERE, "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "semantic-layer", "rowkit"))
from rowkit import type_map  # noqa: E402  (type translations are rows: semantic-layer/rowkit/typemaps.csv)
for p in ("bi-three-ways", "bi-improve", "bi-blend", "pbi-improve"):
    sys.path.insert(0, os.path.join(ROOT, "modules", p))
sys.path.insert(0, os.path.join(ROOT, "kernel"))
import three_ways as TW  # noqa: E402
import improve as I  # noqa: E402
import team_source as T  # noqa: E402
import blend  # noqa: E402
import demo_warehouse as dw  # noqa: E402
import pbi_improve as P  # noqa: E402
import team_model as TM  # noqa: E402
import bi_roundtrip as b  # noqa: E402

VERSION = "bi-your-layer v0.1 (draft)"
TDS = "Claims (Heronwood).tds"
WORKBOOK = "Claims (Heronwood) - dashboard"


def read_rows(path):
    with open(path, newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


TILES = read_rows(os.path.join(HERE, "tiles.csv"))
BECOME = read_rows(os.path.join(HERE, "become.csv"))   # what a field carries in the tool's layer, and in ours
BEYOND = read_rows(os.path.join(HERE, "beyond.csv"))   # what the save step says beyond the files: work here, keep it there; the plugin
QUICK_PATHS = read_rows(os.path.join(HERE, "quick_paths.csv"))   # C118: row-driven fewer-steps quick actions


def check():
    """Problems with the rows this page draws from, as sentences (C103-F08, C118). build refuses when there are any."""
    bad = []
    beyond = read_rows(os.path.join(HERE, "beyond.csv"))
    ids = [r["id"] for r in beyond]
    bad += ["beyond.csv: id %r appears twice" % i for i in sorted({i for i in ids if ids.count(i) > 1})]
    for r in beyond:
        if not (r.get("id") or "").strip() or not (r.get("title") or "").strip() or not (r.get("line") or "").strip():
            bad.append("beyond.csv %r: every panel needs an id, a title and a line" % r.get("id"))
        if bool((r.get("link_label") or "").strip()) != bool((r.get("link_href") or "").strip()):
            bad.append("beyond.csv %s: a link needs both its label and its address" % r["id"])
        if (r.get("link_href") or "") and not r["link_href"].startswith("https://"):
            bad.append("beyond.csv %s: links go to https:// addresses, not %r" % (r["id"], r["link_href"]))
    lays = read_rows(os.path.join(HERE, "layouts.csv"))
    ids = [r["id"] for r in lays]
    bad += ["layouts.csv: id %r appears twice" % i for i in sorted({i for i in ids if ids.count(i) > 1})]
    for r in lays:
        for s in (r.get("slots") or "").split("|"):
            try:
                x, y, w, h = [float(v) for v in s.split()]
            except ValueError:
                bad.append("layouts.csv %s: slot %r is not four numbers x y w h" % (r["id"], s))
                continue
            if not (0 <= x and 0 <= y and w > 0 and h > 0 and x + w <= 1.0001 and y + h <= 1.0001):
                bad.append("layouts.csv %s: slot %r must sit inside the page (0..1) with a size" % (r["id"], s))
    tile_ids = {t["id"] for t in read_rows(os.path.join(HERE, "tiles.csv"))}
    qps = read_rows(os.path.join(HERE, "quick_paths.csv"))
    qids = [r["id"] for r in qps]
    bad += ["quick_paths.csv: id %r appears twice" % i for i in sorted({i for i in qids if qids.count(i) > 1})]
    for r in qps:
        if not (r.get("id") or "").strip() or not (r.get("label") or "").strip():
            bad.append("quick_paths.csv %r: every quick path needs an id and label" % r.get("id"))
        for tid in [x for x in (r.get("tiles") or "").split("|") if x]:
            if tid not in tile_ids:
                bad.append("quick_paths.csv %s: unknown tile %r" % (r["id"], tid))
    return bad


_problems = check()
if _problems:   # the page would draw broken panels or slots; stop here, naming each row
    raise SystemExit("\n".join(_problems))
LAYOUTS = [{"id": r["id"], "name": r["name"], "slots": [[float(x) for x in s.split()] for s in r["slots"].split("|")]}
           for r in read_rows(os.path.join(HERE, "layouts.csv"))]


def _jsonable(v):
    return v if not isinstance(v, tuple) else list(v)


# ------------------------------------------------------------------------------------------------ Tableau

def tableau_inventory(path):
    """What the browser's writer needs to know about one Tableau file's data source (the same inventory T1b uses)."""
    src = I.load(path)
    inv = I.inventory(src["ds"])
    return {"fields": [{k: f[k] for k in ("name", "caption", "kind", "role", "datatype", "hidden", "description", "value_labels",
                                          "folder", "order", "has_column", "table", "relation", "remote", "formula")} for f in inv["fields"]],
            "drills": inv["drills"], "folders": inv["folders"], "tables": inv["tables"],
            "relationships": [list(r) for r in inv["relationships"]], "used": sorted(I.used_by_sheets(src["root"], src["ds"])),
            "name": inv["name"], "ordering": inv["ordering"]}


def tableau_part(tmp, db_path, cat):
    """The team's .tds, read by T1b; its proposals; the gathered profile; and a workbook holding one native sheet per
    tile on the team's data source as it is (names, captions and folders untouched), with the demo rows inside."""
    tds = os.path.join(tmp, TDS)
    with open(tds, "w", encoding="utf-8") as f:
        f.write(T.team_tds(cat))
    res = I.run(tds, os.path.join(tmp, "improve"), dw.semantic_rows(cat), cat)
    rp = os.path.join(tmp, "improve", "rows.csv")
    I.accept(os.path.join(ROOT, "modules", "bi-improve", "demo_fill.csv"), rp)   # what an LLM wrote for the blanks
    ir, prof, nstat = TW.gather(tds, db_path, tmp)
    iir = TW.with_rows(b.import_tableau(tds), db_path)
    sheets = [dict(t, tools="both") for t in TILES]
    twb = TW.native_workbook(iir, sheets)
    twb, calcs = TW.keep_calc_names(twb, tds, iir)
    # C118-F03b: to_twb writes caption="member_id" onto disambiguated columns like [member_id (dim_member)], creating
    # duplicate visible captions in the base workbook when the team's .tds left those captions unset. Keep the team's
    # .tds captions on the workbook's data source so no spurious duplicate-caption refusal fires on non-caption edits.
    tds_caps = {f["name"]: f["caption"] for f in res["inventory"]["fields"]}
    wb_el = ET.fromstring(twb.encode("utf-8"))
    ds_el = wb_el.find("datasources/datasource")
    if ds_el is not None:
        for col in ds_el.findall("column"):
            nm = (col.get("name") or "").strip("[]")
            if nm in tds_caps and tds_caps[nm] is None and "caption" in col.attrib:
                del col.attrib["caption"]
        twb = b._xml_text(wb_el)
    twb_path = os.path.join(tmp, WORKBOOK + ".twb")
    with open(twb_path, "w", encoding="utf-8") as f:
        f.write(twb)
    data_files = dict(sorted(b.tableau_data_files(iir).items()))
    # profiles by field, the way three-ways joins them
    pmap = {}
    for p in prof:
        pmap.setdefault((p["tbl"], p["col"]), []).append(p)
    col_of = {}
    for t in ir["tables"]:
        for c in t["columns"]:
            col_of[(t["source"]["tableau_relation"], (c.get("source_column") or c["name"]).strip("[]"))] = (t["name"], c["name"])
    profiles = {}
    for f in res["inventory"]["fields"]:
        key = col_of.get((f["relation"], f["remote"])) if f.get("relation") else None
        profiles[f["name"]] = _profile(pmap.get(key, []) if key else [])
    issues = {}
    for x in res["issues"]:
        for n in x["subject"].split(" and "):
            issues.setdefault(n, []).append(x["kind"])
    props = [r for r in blend.read_rows(rp) if r["status"] == "proposed"]
    return {
        "file": TDS, "tds": open(tds, encoding="utf-8").read(), "twb": twb, "twb_name": WORKBOOK + ".twb", "data_files": data_files,
        "inv": tableau_inventory(tds), "twb_inv": tableau_inventory(twb_path),
        "proposals": [{"subject": r["subject"], "attr": r["attr"], "value": blend.decode(r["attr"], r["value"]) if r["attr"] in blend.JSON_ATTRS else r["value"],
                       "origin": r["origin"], "note": r["note"]} for r in props],
        "issues": issues, "issue_kinds": _count(x["kind"] for x in res["issues"]), "profiles": profiles,
        "gather": {"statements": nstat, "profile_rows": len(prof)}, "calcs": sorted(calcs.values()),
        "order": I.ORDER, "writable": list(I.WRITABLE), "kinds": I.KINDS,
    }, tds, twb_path


def _profile(ps):
    P_ = {}
    for p in ps:
        if p["metric"] == "value":
            P_.setdefault("top", []).append([p["v"], p["n"]])
        elif p["metric"] == "bins":
            P_["range"], P_["bins"] = json.loads(p["v"]), json.loads(p["n"])
        elif p["metric"] in ("p0", "p1", "mean"):
            P_[p["metric"]] = None if p["v"] in (None, "") else float(p["v"])
        else:
            P_[p["metric"]] = p["n"]
    if "top" in P_:
        P_["top"] = P_["top"][:8]
    return P_


def _count(xs):
    out = {}
    for x in xs:
        out[x] = out.get(x, 0) + 1
    return out


# ------------------------------------------------------------------------------------------------ Power BI

PBI_PAGE = "dashboard"


def _pbi_field(ref, ismeasure):
    t, _, p = ref.partition(".")
    kind = "Measure" if ismeasure else "Column"
    return {"field": {kind: {"Expression": {"SourceRef": {"Entity": t}}, "Property": p}}, "queryRef": "%s.%s" % (t, p), "nativeQueryRef": p}


def pbi_visual(tile, i):
    """One native Power BI visual for a tile, on the team model's own table, column and measure names."""
    q = {}
    if tile["pbi_type"] == "pivotTable":
        q["Rows"] = {"projections": [_pbi_field(tile["pbi_category"], False)]}
        q["Columns"] = {"projections": [_pbi_field(tile["pbi_columns"], False)]}
        q["Values"] = {"projections": [_pbi_field(tile["pbi_values"], True)]}
    else:
        q["Category"] = {"projections": [_pbi_field(tile["pbi_category"], False)]}
        q["Y"] = {"projections": [_pbi_field(tile["pbi_values"], True)]}
        if tile["pbi_series"]:
            q["Series"] = {"projections": [_pbi_field(tile["pbi_series"], False)]}
    visual = {"visualType": tile["pbi_type"], "query": {"queryState": q}, "drillFilterOtherVisuals": True}
    if tile["pbi_type"] == "lineChart":           # months in order
        visual["query"]["sortDefinition"] = {"sort": [{"field": q["Category"]["projections"][0]["field"], "direction": "Ascending"}], "isDefaultSort": True}
    visual["visualContainerObjects"] = {"title": [{"properties": {"show": {"expr": {"Literal": {"Value": "true"}}},
                                                                  "text": {"expr": {"Literal": {"Value": "'%s'" % tile["title"].replace("'", "''")}}}}}]}
    S = "https://developer.microsoft.com/json-schemas/fabric/item/report/definition/"
    return {"$schema": S + "visualContainer/2.4.0/schema.json", "name": tile["id"].replace("_", ""),
            "position": {"x": 20 + (i % 3) * 420, "y": 80 + (i // 3) * 300, "z": i * 1000, "width": 400, "height": 280, "tabOrder": i * 1000},
            "visual": visual}


def _embedded(text, rows_by_table, db_path):
    """The team's model with each table's Postgres partition swapped for the demo rows, stored the way Power BI's own
    'Enter data' stores them, so the project opens with data on any machine. Everything else is byte for byte."""
    con = sqlite3.connect(db_path)
    out = text
    lines = text.split("\n")
    objs = P.parse_objects(lines)
    top = next(o for o in objs if o["depth"] == 0 and o["kind"] == "table")
    part = next((o for o in P._children(objs, top) if o["kind"] == "partition"), None)
    if part is None or "PostgreSQL.Database" not in "\n".join(lines[part["decl"]:part["end"]]):
        return out
    cols = [o for o in P._children(objs, top) if o["kind"] == "column" and o["expr"] is None]
    names = [o["props"]["sourceColumn"][1] for o in cols]
    rows = [{n: v for n, v in zip(names, r)} for r in con.execute('SELECT %s FROM "%s"' % (", ".join('"%s"' % n for n in names), top["name"]))]
    con.close()
    mtype = type_map("tmdl.to.powerquery.yourlayer")
    # TMDL shares dateTime between dates and timestamps. Only narrow an explicit date.
    def column_type(col):
        kind = col["props"]["dataType"][1]
        if kind in ("dateTime", "datetime") and any(
                obj["kind"] == "annotation" and obj["name"] == "UnderlyingDateTimeDataType" and obj["expr"] == "Date"
                for obj in P._children(objs, col)):
            return type_map("interchange.to.powerquery")["date"]
        return mtype[kind]

    types = ", ".join('{"%s", %s}' % (n, column_type(o)) for n, o in zip(names, cols))
    m = b._m_embedded({"rows": rows}, [{"name": n} for n in names], types)
    src_at = next(i for i in range(part["decl"], part["end"]) if lines[i].strip() == "source =")
    end = src_at + 1
    while end < part["end"] and (not lines[end].strip() or P._depth(lines[end]) > P._depth(lines[src_at])):
        end += 1
    while not lines[end - 1].strip():
        end -= 1
    block = ["\t\t\t\t" + x for x in m.split("\n")]
    lines[src_at + 1:end] = block
    return "\n".join(lines)


def pbi_part(tmp, db_path, cat):
    """The team's Power BI project, read by P1b; its proposals; the project files as the team has them (Postgres) and
    as a demo copy with the rows inside; and a dashboard page holding one native visual per tile."""
    proj = os.path.join(tmp, "pbi-team")
    pbip = TM.write(proj)
    res = P.run(pbip, os.path.join(tmp, "pbi-improve"), dw.semantic_rows(cat), cat)
    rows = blend.read_rows(os.path.join(tmp, "pbi-improve", "rows.csv"))
    inv = res["inventory"]
    files, eol = {}, {}
    for root, _d, fs in os.walk(proj):
        for fn in sorted(fs):
            full = os.path.join(root, fn)
            rel = os.path.relpath(full, proj).replace(os.sep, "/")
            # read as P1b reads: a byte-order mark and Windows line ends are set aside, and put back on write (writers.js YLW.eol)
            files[rel], bom, nl = P._read(full)
            if bom or nl != "\n":
                eol[rel] = [bom, nl]
    demo = {}
    for k, v in files.items():
        if k.startswith(TM.NAME + ".SemanticModel/definition/tables/") and not os.path.basename(k).startswith(("LocalDateTable", "DateTableTemplate")):
            demo[k] = _embedded(v, None, db_path)
    # the dashboard page: the person's layout decides which visuals stay and where (writers.js)
    rp = TM.NAME + ".Report/definition/pages/"
    S = "https://developer.microsoft.com/json-schemas/fabric/item/report/definition/"
    pages = json.loads(files[rp + "pages.json"])
    pages["pageOrder"] = pages["pageOrder"] + [PBI_PAGE]
    files[rp + "pages.json"] = json.dumps(pages, indent=2) + "\n"
    files[rp + PBI_PAGE + "/page.json"] = json.dumps({"$schema": S + "page/2.0.0/schema.json", "name": PBI_PAGE, "displayName": "Dashboard",
                                                       "displayOption": "FitToPage", "height": 720, "width": 1280}, indent=2) + "\n"
    visuals = {t["id"]: pbi_visual(t, i) for i, t in enumerate(TILES)}
    for tid, v in visuals.items():
        files[rp + "%s/visuals/%s/visual.json" % (PBI_PAGE, v["name"])] = json.dumps(v, indent=2) + "\n"
    used = sorted(inv.get("used") or [])
    inv_out = {"tables": [{k: t[k] for k in ("name", "file", "description", "hidden", "auto_date", "db_table", "columns", "measures", "hierarchies")}
                          for t in inv["tables"]],
               "relationships": inv["relationships"], "used": [list(u) if isinstance(u, tuple) else u for u in used]}
    props = [r for r in rows if r["status"] == "proposed"]
    iss = res["issues"]
    issues = {}
    for x in iss:
        issues.setdefault(x["subject"], []).append(x["kind"])
    return {
        "name": TM.NAME, "files": files, "eol": eol, "demo": demo, "page": PBI_PAGE, "visual_ids": {k: v["name"] for k, v in visuals.items()},
        "definition": TM.NAME + ".SemanticModel/definition/", "inv": inv_out,
        "proposals": [{"subject": r["subject"], "attr": r["attr"], "value": blend.decode(r["attr"], r["value"]) if r["attr"] in ("hidden", "levels") else r["value"],
                       "origin": r["origin"], "note": r["note"]} for r in props],
        "issues": issues, "issue_kinds": _count(x["kind"] for x in iss), "writable": list(P.WRITABLE), "kinds": P.KINDS,
        "prop": P.PROP,
    }, proj


# ------------------------------------------------------------------------------------------------ build

def build(out):
    tmp = tempfile.mkdtemp(prefix="your-layer-")
    url = dw.build_sqlite(tmp)
    db_path = url.replace("sqlite:///", "")
    cat = T.postgres_catalog()
    tab, tds, twb = tableau_part(tmp, db_path, cat)
    pbi, proj = pbi_part(tmp, db_path, cat)
    base = os.path.join(out, "base")
    shutil.rmtree(base, ignore_errors=True)
    os.makedirs(base)
    shutil.copy(tds, os.path.join(base, TDS))
    shutil.copy(twb, os.path.join(base, WORKBOOK + ".twb"))
    shutil.copytree(proj, os.path.join(base, "pbi-team"))
    demo = os.path.join(base, "pbi-demo")
    shutil.copytree(proj, demo)
    for k, v in pbi["demo"].items():
        with open(os.path.join(demo, k), "w", encoding="utf-8", newline="\n") as f:
            f.write(v)
    for k, v in pbi["files"].items():          # the dashboard page lives in both copies
        if k.startswith(TM.NAME + ".Report/"):
            for d in ("pbi-team", "pbi-demo"):
                p = os.path.join(base, d, k)
                os.makedirs(os.path.dirname(p), exist_ok=True)
                with open(p, "w", encoding="utf-8", newline="\n") as f:
                    f.write(v)
    data = {"by": VERSION, "tableau": tab, "powerbi": pbi, "tiles": TILES, "layouts": LAYOUTS, "become": BECOME, "beyond": BEYOND,
            "quick_paths": QUICK_PATHS, "claims": TW.claims(db_path)}
    with open(os.path.join(out, "data.json"), "w", encoding="utf-8") as f:
        json.dump(data, f, separators=(",", ":"), default=_jsonable)
    shutil.rmtree(tmp, ignore_errors=True)
    return data


if __name__ == "__main__":
    a = sys.argv[1:]
    if _problems:
        sys.exit("\n".join(_problems))
    if a == ["--check"] or a == ["check"]:
        print("your-layer rows ok: %d beyond panels, %d layouts, %d quick paths" % (len(BEYOND), len(LAYOUTS), len(QUICK_PATHS)))
    elif len(a) == 2 and a[0] == "build":
        d = build(a[1])
        print("tableau: %d fields, %d proposals; power bi: %d tables, %d proposals; %d tiles, %d layouts" % (
            len(d["tableau"]["inv"]["fields"]), len(d["tableau"]["proposals"]), len(d["powerbi"]["inv"]["tables"]),
            len(d["powerbi"]["proposals"]), len(d["tiles"]), len(d["layouts"])))
    else:
        sys.exit(__doc__)
