# SPDX-License-Identifier: Apache-2.0
# DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
"""The same views for Tableau Desktop and Power BI Desktop, from two row files: desktop_views.csv, desktop_measures.csv.

Tableau: one worksheet per view over derpy-desktop.hyper. Power BI: one page per view over the same tables, Import mode.
Usage: python desktop_build.py OUT SCALE   (after desktop_shape.py)  ->  OUT/SCALE/tableau/*.twb, OUT/SCALE/powerbi/*.pbip"""
import csv
import json
import os
import sys
import uuid
from xml.sax.saxutils import escape, quoteattr as qa

import duckdb

HERE = os.path.dirname(os.path.abspath(__file__))
NS = uuid.UUID("5b0f9f0e-6f0a-4a51-9d6a-0c6f1f3f5390")


def rows(name):
    return list(csv.DictReader(open(os.path.join(HERE, name), encoding="utf-8")))


def uid(*p):
    return uuid.uuid5(NS, "|".join(p))


def schema(d):
    out = {}
    for tb in ("wide", "claims", "tall", "cap", "checks"):
        p = os.path.join(d, "parquet", tb + ".parquet").replace("\\", "/")
        out[tb] = {c[0]: c[1] for c in duckdb.sql("DESCRIBE SELECT * FROM '%s'" % p).fetchall()}
    return out


def kind(t):
    return "date" if t == "DATE" else "string" if t == "VARCHAR" else "real" if t.startswith(("DOUBLE", "DECIMAL")) else "integer"


def split(s):
    return [x for x in s.split("|") if x]


# ---------------------------------------------------------------- Tableau
def twb(d, V, M, S, robot):
    DS = {tb: "federated." + uid("ds", tb).hex[:28] for tb in S}
    hyper = os.path.abspath(os.path.join(d, "derpy-desktop.hyper")).replace("\\", "/")
    x = ["<?xml version='1.0' encoding='utf-8' ?>",
         "<workbook original-version='18.1' source-build='2025.1.10 (20251.25.1121.1650)' source-platform='win' version='18.1' xmlns:user='http://www.tableausoftware.com/xml/user'>",
         "<document-format-change-manifest><SheetIdentifierTracking /><WindowsPersistSimpleIdentifiers /></document-format-change-manifest>",
         "<datasources>"]
    calc = {m["measure"]: "Calculation_" + uid("calc", m["measure"]).hex[:16] for m in M}
    mt = {m["measure"]: m for m in M}

    def coldef(tb, c):
        k = kind(S[tb][c])
        num = k in ("real", "integer") and c not in ("robot", "entity", "claim", "check_no", "replaces")
        return "<column datatype='%s' name='[%s]' role='%s' type='%s' />" % (
            k, c, "measure" if num else "dimension", "quantitative" if num else "ordinal" if k in ("date", "integer") else "nominal")

    def calcdef(m):
        return "<column caption=%s datatype='real' name='[%s]' role='measure' type='quantitative' default-format='n#,##0.###'><calculation class='tableau' formula=%s /></column>" % (
            qa(m), calc[m], qa(mt[m]["tableau"]))

    for tb in S:
        con = "hyper." + uid("con", tb).hex[:28]
        x.append("<datasource inline='true' version='18.1' caption='%s' name='%s'><connection class='federated'><named-connections>"
                 "<named-connection caption='derpy-desktop' name='%s'><connection authentication='auth-none' class='hyper' dbname=%s default-settings='yes' schema='public' server='' sslmode='' username='' /></named-connection></named-connections>"
                 "<relation connection='%s' name='%s' table='[public].[%s]' type='table' /></connection><aliases enabled='yes' />" % (tb, DS[tb], con, qa(hyper), con, tb, tb))
        x += [coldef(tb, c) for c in S[tb]]
        x += [calcdef(m["measure"]) for m in M if m["table"] == tb]
        x.append("</datasource>")
    x.append("</datasources><worksheets>")

    for v in V:
        tb, ds = v["table"], DS[v["table"]]
        cols, inst = {}, {}

        def ref(f, cont=False):
            """a field on a shelf; measures and calendar years become column instances"""
            if f in mt:
                cols[f] = calcdef(f)
                n = "[usr:%s:qk]" % calc[f]
                inst[n] = "<column-instance column='[%s]' derivation='User' name='%s' pivot='key' type='quantitative' />" % (calc[f], n)
            elif f == "year":
                cols["month"] = coldef(tb, "month")
                n = "[yr:month:ok]"
                inst[n] = "<column-instance column='[month]' derivation='Year' name='%s' pivot='key' type='ordinal' />" % n
            else:
                cols[f] = coldef(tb, f)
                k = kind(S[tb][f])
                s, ty = ("qk", "quantitative") if cont else ("ok", "ordinal") if k in ("date", "integer") else ("nk", "nominal")
                n = "[none:%s:%s]" % (f, s)
                inst[n] = "<column-instance column='[%s]' derivation='None' name='%s' pivot='key' type='%s' />" % (f, n, ty)
            return "[%s].%s" % (ds, n)

        def shelf(s, cont):
            fs = [ref(f, cont and f not in mt) for f in split(s)]
            return fs[0] if len(fs) == 1 else "(" + " / ".join(fs) + ")" if fs else ""

        cont = v["mark"] in ("line", "point")
        colshelf = shelf(v["cols"], cont)
        if v["mark"] == "line":
            ms = [ref(m) for m in split(v["measures"])]
            rowshelf = ms[0] if len(ms) == 1 else "(" + " + ".join(ms) + ")"
        else:
            rowshelf = shelf(v["rows"], False)
        enc = []
        if v["color"]:
            enc.append("<color column='%s' />" % ref(v["color"]))
        enc += ["<lod column='%s' />" % ref(f) for f in split(v["detail"])]
        if v["mark"] == "text":
            enc.append("<text column='%s' />" % ref(split(v["measures"])[0]))
        filt, slices = [], []
        for f in split(v["filters"]):
            c, val = f.split("=")
            r = ref(c)
            member = str(robot) if val == "@Z3" else '"%s"' % val
            filt.append("<filter class='categorical' column='%s'><groupfilter function='member' level='%s' member=%s user:ui-domain='database' user:ui-enumeration='inclusive' user:ui-marker='enumerate' /></filter>" % (r, r.split("].", 1)[1], qa(member)))
            slices.append(r)
        if v["range"]:
            r = ref(v["range"], True)
            filt.append("<filter class='quantitative' column='%s' included-values='in-range'><min>#2022-01-01#</min><max>#2027-12-01#</max></filter>" % r)
            slices.append(r)
            v["_range"] = r
        mark = {"grid": "Square", "line": "Line", "point": "Circle", "text": "Text"}[v["mark"]]
        deps = "".join(cols.values()) + "".join(inst.values())
        x.append("<worksheet name=%s><table><view><datasources><datasource caption='%s' name='%s' /></datasources><datasource-dependencies datasource='%s'>%s</datasource-dependencies>%s%s<aggregation value='true' /></view><style />"
                 "<panes><pane selection-relaxation-option='selection-relaxation-allow'><view><breakdown value='auto' /></view><mark class='%s' />%s</pane></panes><rows>%s</rows><cols>%s</cols></table><simple-id uuid='{%s}' /></worksheet>"
                 % (qa(v["view"]), tb, ds, ds, deps, "".join(filt), "<slices>%s</slices>" % "".join("<column>%s</column>" % s for s in slices) if slices else "",
                    mark, "<encodings>%s</encodings>" % "".join(enc) if enc else "", escape(rowshelf), escape(colshelf), str(uid("ws", v["view"])).upper()))
    x.append("</worksheets><dashboards><dashboard name='Z3'><style /><size maxheight='900' maxwidth='1500' minheight='900' minwidth='1500' /><zones><zone h='100000' id='1' type-v2='layout-basic' w='100000' x='0' y='0'>")
    for i, v in enumerate(v for v in V if v["view"].startswith("Z3 ")):
        x.append("<zone h='50000' id='%d' name=%s w='50000' x='%d' y='%d' />" % (i + 2, qa(v["view"]), 50000 * (i % 2), 50000 * (i // 2)))
    x.append("</zone></zones><simple-id uuid='{%s}' /></dashboard></dashboards><windows source-height='30'>" % str(uid("db", "Z3")).upper())
    for v in [dict(view="Blank")] + V:
        if v["view"] == "Blank":
            continue
        right = "<edge name='right'><strip size='160'><card param='%s' type='filter' /></strip></edge>" % v["_range"] if v.get("_range") else ""
        x.append("<window class='worksheet' name=%s><cards><edge name='left'><strip size='160'><card type='pages' /><card type='filters' /><card type='marks' /></strip></edge><edge name='top'><strip size='2147483647'><card type='columns' /></strip><strip size='2147483647'><card type='rows' /></strip><strip size='31'><card type='title' /></strip></edge>%s</cards><viewpoint><zoom type='entire-view' /></viewpoint><simple-id uuid='{%s}' /></window>"
                 % (qa(v["view"]), right, str(uid("win", v["view"])).upper()))
    x.append("<window class='dashboard' maximized='true' name='Z3'><viewpoints>%s</viewpoints><active id='-1' /><simple-id uuid='{%s}' /></window></windows></workbook>" % (
        "".join("<viewpoint name=%s><zoom type='entire-view' /></viewpoint>" % qa(v["view"]) for v in V if v["view"].startswith("Z3 ")), str(uid("win", "Z3")).upper()))
    os.makedirs(os.path.join(d, "tableau"), exist_ok=True)
    p = os.path.join(d, "tableau", "h2h-%s.twb" % os.path.basename(d))
    open(p, "w", encoding="utf-8").write("\n".join(x))
    import xml.dom.minidom
    xml.dom.minidom.parse(p)
    return p


# ---------------------------------------------------------------- Power BI
PB = "https://developer.microsoft.com/json-schemas/fabric/"


def pbip(d, V, M, S, robot):
    name = "h2h-%s" % os.path.basename(d)
    root = os.path.join(d, "powerbi")
    mt = {m["measure"]: m for m in M}

    def put(p, o):
        p = os.path.join(root, *p.split("/"))
        os.makedirs(os.path.dirname(p), exist_ok=True)
        open(p, "w", encoding="utf-8", newline="\n").write(o if isinstance(o, str) else json.dumps(o, indent=2))

    put(name + ".pbip", {"$schema": PB + "pbip/pbipProperties/1.0.0/schema.json", "version": "1.0",
                         "artifacts": [{"report": {"path": name + ".Report"}}], "settings": {"enableAutoRecovery": True}})
    put(name + ".SemanticModel/definition.pbism", {"$schema": PB + "item/semanticModel/definitionProperties/1.0.0/schema.json", "version": "4.2", "settings": {}})
    put(name + ".SemanticModel/definition/database.tmdl", "database '%s'\n\tcompatibilityLevel: 1601\n" % name)
    put(name + ".SemanticModel/definition/model.tmdl", "model Model\n\tculture: en-US\n\tdefaultPowerBIDataSourceVersion: powerBI_V3\n\tsourceQueryCulture: en-US\n\tdataAccessOptions\n\t\tlegacyRedirects\n\t\treturnErrorValuesAsNull\n\n\tannotation __PBI_TimeIntelligenceEnabled = 0\n\n" + "".join("ref table %s\n" % t for t in S))
    for tb, cs in S.items():
        t = ["table " + tb, ""]
        for m in M:
            if m["table"] == tb:
                t += ["\tmeasure '%s' = %s" % (m["measure"], m["dax"]), "\t\tformatString: #,%s" % m["format"], ""]
        for c, ty in cs.items():
            k = kind(ty)
            t += ["\tcolumn " + c, "\t\tdataType: " + {"date": "dateTime", "string": "string", "real": "double", "integer": "int64"}[k]]
            t += ["\t\tformatString: yyyy-mm-dd"] if k == "date" else []
            t += ["\t\tsummarizeBy: none", "\t\tsourceColumn: " + c, ""]
        if tb == "wide":
            t += ["\tcolumn year = YEAR(wide[month])", "\t\tdataType: int64", "\t\tsummarizeBy: none", ""]
        path = os.path.abspath(os.path.join(d, "parquet", tb + ".parquet"))
        mtype = {"date": "type date", "string": "type text", "real": "type number", "integer": "Int64.Type"}
        t += ["\tpartition %s = m" % tb, "\t\tmode: import", "\t\tsource =", "\t\t\t\tlet",
              "\t\t\t\t\tSource = Parquet.Document(File.Contents(\"%s\"))," % path,
              "\t\t\t\t\tTyped = Table.TransformColumnTypes(Source, {%s})" % ", ".join('{"%s", %s}' % (c, mtype[kind(ty)]) for c, ty in cs.items()),
              "\t\t\t\tin", "\t\t\t\t\tTyped", ""]
        put(name + ".SemanticModel/definition/tables/%s.tmdl" % tb, "\n".join(t))
    R = name + ".Report/"
    put(R + "definition.pbir", {"$schema": PB + "item/report/definitionProperties/2.0.0/schema.json", "version": "4.0", "datasetReference": {"byPath": {"path": "../%s.SemanticModel" % name}}})
    put(R + "definition/report.json", {"$schema": PB + "item/report/definition/report/3.0.0/schema.json", "themeCollection": {}, "settings": {"useStylableVisualContainerHeader": True, "defaultDrillFilterOtherVisuals": True}})
    put(R + "definition/version.json", {"$schema": PB + "item/report/definition/versionMetadata/1.0.0/schema.json", "version": "2.0.0"})

    def lit(v):
        return {"expr": {"Literal": {"Value": v}}}

    def field(tb, f):
        e = {"Expression": {"SourceRef": {"Entity": tb}}, "Property": f}
        return {"Measure": e} if f in mt else {"Column": e}

    def proj(tb, fs):
        return {"projections": [{"field": field(tb, f), "queryRef": tb + "." + f, "nativeQueryRef": f} for f in fs]}

    def vis(page, i, v, box):
        tb, ms = v["table"], split(v["measures"])
        q, objs = {}, {}
        if v["mark"] == "grid" or (v["mark"] == "text" and v["cols"]):
            vt = "pivotTable"
            q = {"Rows": proj(tb, split(v["rows"])), "Columns": proj(tb, split(v["cols"])), "Values": proj(tb, ms)}
            if v["mark"] == "grid":
                objs["values"] = [{"properties": {"backColor": {"solid": {"color": {"expr": {"FillRule": {"Input": field(tb, ms[0]), "FillRule": {"linearGradient2": {
                    "min": {"color": {"Literal": {"Value": "'#EDF8FB'"}}}, "max": {"color": {"Literal": {"Value": "'#006D2C'"}}}, "nullColoringStrategy": {"strategy": {"Literal": {"Value": "'asZero'"}}}}}}}}}}},
                    "selector": {"data": [{"dataViewWildcard": {"matchingOption": 1}}], "metadata": tb + "." + ms[0]}}]
        elif v["mark"] == "line":
            vt = "lineChart"
            q = {"Category": proj(tb, ["month"]), "Y": proj(tb, ms)}
            if v["color"]:
                q["Series"] = proj(tb, [v["color"]])
                if v["detail"]:
                    q["Rows"] = proj(tb, [v["detail"]])   # small multiples
        elif v["mark"] == "point" and v["view"] == "Z1":
            vt = "scatterChart"
            q = {"Category": proj(tb, [v["detail"]]), "X": proj(tb, [v["cols"]]), "Y": proj(tb, [v["rows"]])}
            objs["dataPoint"] = []
            objs.pop("dataPoint")
        else:
            vt = "tableEx"
            fs = split(v["rows"]) if v["mark"] == "text" else split(v["detail"]) + [v["cols"]] + ([v["color"]] if v["color"] else []) + ms
            q = {"Values": proj(tb, [f for f in fs if not (v["mark"] != "text" and f == v["rows"] and f not in ms)])}
        flt = []
        for f in split(v["filters"]):
            c, val = f.split("=")
            val = "%dL" % robot if val == "@Z3" else "'%s'" % val
            flt.append({"name": uid("f", page, v["view"], c).hex[:20], "field": field(tb, c), "type": "Categorical",
                        "filter": {"Version": 2, "From": [{"Name": "t", "Entity": tb, "Type": 0}], "Where": [{"Condition": {"In": {
                            "Expressions": [{"Column": {"Expression": {"SourceRef": {"Source": "t"}}, "Property": c}}], "Values": [[{"Literal": {"Value": val}}]]}}}]}})
        n = uid("v", page, v["view"]).hex[:20]
        x, y, w, h = box
        o = {"$schema": PB + "item/report/definition/visualContainer/2.4.0/schema.json", "name": n,
             "position": {"x": x, "y": y, "z": 1000 * i, "width": w, "height": h, "tabOrder": 1000 * i},
             "visual": {"visualType": vt, "query": {"queryState": q}, "objects": objs, "drillFilterOtherVisuals": True,
                        "visualContainerObjects": {"title": [{"properties": {"show": lit("true"), "text": lit("'%s'" % v["says"])}}]}}}
        if flt:
            o["filterConfig"] = {"filters": flt}
        put(R + "definition/pages/%s/visuals/%s/visual.json" % (page, n), o)

    pages = []
    singles = [v for v in V if not v["view"].startswith("Z3 ")]
    for pg, vs in [("Start", [])] + [(v["view"], [v]) for v in singles] + [("Z3", [v for v in V if v["view"].startswith("Z3 ")])]:
        pid = uid("page", pg).hex[:20]
        pages.append(pid)
        put(R + "definition/pages/%s/page.json" % pid, {"$schema": PB + "item/report/definition/page/2.0.0/schema.json", "name": pid, "displayName": pg, "displayOption": "FitToPage", "height": 720, "width": 1280})
        for i, v in enumerate(vs):
            vis(pid, i, v, (10 + 635 * (i % 2), 10 + 355 * (i // 2), 625, 345) if len(vs) > 1 else (10, 80 if v["range"] else 10, 1260, 630 if v["range"] else 700))
            if v["range"]:
                n = uid("slicer", pg).hex[:20]
                put(R + "definition/pages/%s/visuals/%s/visual.json" % (pid, n), {"$schema": PB + "item/report/definition/visualContainer/2.4.0/schema.json", "name": n,
                    "position": {"x": 10, "y": 5, "z": 5000, "width": 1260, "height": 72, "tabOrder": 5000},
                    "visual": {"visualType": "slicer", "query": {"queryState": {"Values": proj(v["table"], [v["range"]])}}, "objects": {"data": [{"properties": {"mode": lit("'Between'")}}]}, "drillFilterOtherVisuals": True}})
    put(R + "definition/pages/pages.json", {"$schema": PB + "item/report/definition/pagesMetadata/1.0.0/schema.json", "pageOrder": pages, "activePageName": pages[0]})
    return os.path.join(root, name + ".pbip")


if __name__ == "__main__":
    d = os.path.abspath(os.path.join(sys.argv[1], sys.argv[2]))
    S = schema(d)
    z3 = json.load(open(os.path.join(d, "truth.json")))["zoom"]["Z3"][0]
    print("Z3 patient", z3)
    print(twb(d, rows("desktop_views.csv"), rows("desktop_measures.csv"), S, z3[0]))
    print(pbip(d, rows("desktop_views.csv"), rows("desktop_measures.csv"), S, z3[0]))
    for k, v in S.items():
        print(k, v)
