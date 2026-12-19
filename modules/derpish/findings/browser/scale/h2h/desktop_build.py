# SPDX-License-Identifier: Apache-2.0
# DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
"""The same views for Tableau Desktop and Power BI Desktop, from two row files: desktop_views.csv, desktop_measures.csv.

Tableau: one worksheet per view over derpy-desktop.hyper. Power BI: one page per view over the same tables, Import mode.
desktop_zoom.csv is the same zoom by clicking: `go` names the page a click opens and `pass` the fields it hands over (a
filter action in Tableau, a drill-through page in Power BI, where a robots table then links every table to its patient).
Usage: python desktop_build.py OUT SCALE   (after desktop_shape.py)  ->  OUT/SCALE/tableau/*.twb, OUT/SCALE/powerbi/*.pbip"""
import csv
import json
import os
import sys
import uuid
from urllib.parse import quote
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


KEY = {"tall": "entity"}      # the patient's column, where it isn't called robot


def pages(V):
    """[(page, its views)] in row order; a view without a page is its own, and the Z3 views share one"""
    out = {}
    for v in V:
        out.setdefault(v.get("page") or ("Z3" if v["view"].startswith("Z3 ") else v["view"]), []).append(v)
    return list(out.items())


# ---------------------------------------------------------------- Tableau
def twb(d, V, M, S, robot, name):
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
    x.append("</datasources>")
    dash, acts = [(p, vs) for p, vs in pages(V) if len(vs) > 1], []
    at = {p: vs for p, vs in pages(V)}
    for v in V:
        if not v.get("go"):
            continue
        give = []
        for to in {t["table"]: t for t in at[v["go"]]}.values():
            for f in split(v["pass"]):
                c = KEY.get(to["table"], f) if f == "robot" else f
                k = "nk" if kind(S[v["table"]][f]) == "string" else "ok"
                give.append("%s~s0=<[%s].[none:%s:%s]~na>" % (quote("[%s].[%s]" % (DS[to["table"]], c), safe="."), DS[v["table"]], f, k))
        src = "dashboard=%s " % qa([p for p, vs in dash if v in vs][0]) if any(v in vs for _, vs in dash) else ""
        to = v["go"] if len(at[v["go"]]) > 1 else at[v["go"]][0]["view"]
        acts.append("<action caption=%s name='[Action%d_%s]'><activation auto-clear='false' type='on-select' /><source %stype='sheet' worksheet=%s />"
                    "<link caption=%s delimiter=',' escape='\\' expression=%s include-null='true' multi-select='true' url-escape='true' />"
                    "<command command='tsc:tsl-filter'><param name='target' value=%s /></command></action>" % (
                        qa("Open " + v["go"]), len(acts) + 1, uid("act", v["view"]).hex.upper(), src, qa(v["view"]), qa("Open " + v["go"]), qa("tsl:%s?%s" % (quote(to), "&".join(give))), qa(to)))
    if acts:
        x.append("<actions>%s</actions>" % "".join(acts))
    x.append("<worksheets>")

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
    x.append("</worksheets><dashboards>")
    for p, vs in dash:
        x.append("<dashboard name=%s><style /><size maxheight='900' maxwidth='1500' minheight='900' minwidth='1500' /><zones><zone h='100000' id='1' type-v2='layout-basic' w='100000' x='0' y='0'>" % qa(p))
        for i, v in enumerate(vs):
            bx, by, bw, bh = [1000 * int(n) for n in v["box"].split()] if v.get("box") else (50000 * (i % 2), 50000 * (i // 2), 50000, 50000)
            x.append("<zone h='%d' id='%d' name=%s w='%d' x='%d' y='%d' />" % (bh, i + 2, qa(v["view"]), bw, bx, by))
        x.append("</zone></zones><simple-id uuid='{%s}' /></dashboard>" % str(uid("db", p)).upper())
    x.append("</dashboards><windows source-height='30'>")
    front = V[0]["view"] if acts else None      # a zoom opens on its first view; the fixed views open on one patient
    for v in V:
        right = "<edge name='right'><strip size='160'><card param='%s' type='filter' /></strip></edge>" % v["_range"] if v.get("_range") else ""
        x.append("<window class='worksheet' %sname=%s><cards><edge name='left'><strip size='160'><card type='pages' /><card type='filters' /><card type='marks' /></strip></edge><edge name='top'><strip size='2147483647'><card type='columns' /></strip><strip size='2147483647'><card type='rows' /></strip><strip size='31'><card type='title' /></strip></edge>%s</cards><viewpoint><zoom type='entire-view' /></viewpoint><simple-id uuid='{%s}' /></window>"
                 % ("maximized='true' " if v["view"] == front else "", qa(v["view"]), right, str(uid("win", v["view"])).upper()))
    for p, vs in dash:
        x.append("<window class='dashboard' %sname=%s><viewpoints>%s</viewpoints><active id='-1' /><simple-id uuid='{%s}' /></window>" % (
            "" if front or p != "Z3" else "maximized='true' ", qa(p), "".join("<viewpoint name=%s><zoom type='entire-view' /></viewpoint>" % qa(v["view"]) for v in vs), str(uid("win", p)).upper()))
    x.append("</windows></workbook>")
    os.makedirs(os.path.join(d, "tableau"), exist_ok=True)
    p = os.path.join(d, "tableau", name + ".twb")
    open(p, "w", encoding="utf-8").write("\n".join(x))
    import xml.dom.minidom
    xml.dom.minidom.parse(p)
    return p


# ---------------------------------------------------------------- Power BI
PB = "https://developer.microsoft.com/json-schemas/fabric/"


def pbip(d, V, M, S, robot, name):
    star = any(v.get("go") for v in V)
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
    put(name + ".SemanticModel/definition/model.tmdl", "model Model\n\tculture: en-US\n\tdefaultPowerBIDataSourceVersion: powerBI_V3\n\tsourceQueryCulture: en-US\n\tdataAccessOptions\n\t\tlegacyRedirects\n\t\treturnErrorValuesAsNull\n\n\tannotation __PBI_TimeIntelligenceEnabled = 0\n\n" + "".join("ref table %s\n" % t for t in list(S) + ["robots"] * star))
    if star:
        put(name + ".SemanticModel/definition/relationships.tmdl", "".join("relationship %s\n\tfromColumn: %s.%s\n\ttoColumn: robots.robot\n\n" % (uid("rel", t), t, KEY.get(t, "robot")) for t in S))
        put(name + ".SemanticModel/definition/tables/robots.tmdl", "table robots\n\n\tcolumn robot\n\t\tdataType: int64\n\t\tisKey\n\t\tsummarizeBy: none\n\t\tsourceColumn: robot\n\n\tpartition robots = m\n\t\tmode: import\n\t\tsource =\n\t\t\t\tlet\n\t\t\t\t\tSource = Parquet.Document(File.Contents(\"%s\")),\n\t\t\t\t\tOne = Table.TransformColumnTypes(Table.SelectColumns(Source, {\"robot\"}), {{\"robot\", Int64.Type}})\n\t\t\t\tin\n\t\t\t\t\tOne\n" % os.path.abspath(os.path.join(d, "parquet", "robots.parquet")))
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

    def home(tb, f):
        return "robots" if star and f == "robot" else tb

    def field(tb, f):
        e = {"Expression": {"SourceRef": {"Entity": home(tb, f)}}, "Property": f}
        return {"Measure": e} if f in mt else {"Column": e}

    def proj(tb, fs):
        return {"projections": [{"field": field(tb, f), "queryRef": home(tb, f) + "." + f, "nativeQueryRef": f} for f in fs]}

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
        elif v["mark"] == "point" and v["cols"] in mt:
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

    ids = []
    takes = {v["go"]: v for v in V if v.get("go")}
    for pg, vs in ([] if star else [("Start", [])]) + pages(V):
        pid = uid("page", pg).hex[:20]
        ids.append(pid)
        o = {"$schema": PB + "item/report/definition/page/2.0.0/schema.json", "name": pid, "displayName": pg, "displayOption": "FitToPage", "height": 720, "width": 1280}
        if pg in takes:
            t = takes[pg]
            fs = [(uid("drill", pg, f).hex[:20], field(t["table"], f)) for f in split(t["pass"])]
            o["filterConfig"] = {"filters": [{"name": n, "field": f, "type": "Categorical", "howCreated": "Drillthrough"} for n, f in fs]}
            o["pageBinding"] = {"name": uid("bind", pg).hex[:20], "type": "Drillthrough", "acceptsFilterContext": "None",
                                "parameters": [{"name": "p" + n, "boundFilter": n, "fieldExpr": f} for n, f in fs]}
        put(R + "definition/pages/%s/page.json" % pid, o)
        for i, v in enumerate(vs):
            vis(pid, i, v, [k * int(n) / 100 for k, n in zip((1280, 720, 1280, 720), v["box"].split())] if v.get("box") else (10 + 635 * (i % 2), 10 + 355 * (i // 2), 625, 345) if len(vs) > 1 else (10, 80 if v["range"] else 10, 1260, 630 if v["range"] else 700))
            if v["range"]:
                n = uid("slicer", pg).hex[:20]
                put(R + "definition/pages/%s/visuals/%s/visual.json" % (pid, n), {"$schema": PB + "item/report/definition/visualContainer/2.4.0/schema.json", "name": n,
                    "position": {"x": 10, "y": 5, "z": 5000, "width": 1260, "height": 72, "tabOrder": 5000},
                    "visual": {"visualType": "slicer", "query": {"queryState": {"Values": proj(v["table"], [v["range"]])}}, "objects": {"data": [{"properties": {"mode": lit("'Between'")}}]}, "drillFilterOtherVisuals": True}})
    put(R + "definition/pages/pages.json", {"$schema": PB + "item/report/definition/pagesMetadata/1.0.0/schema.json", "pageOrder": ids, "activePageName": ids[0]})
    return os.path.join(root, name + ".pbip")


if __name__ == "__main__":
    d = os.path.abspath(os.path.join(sys.argv[1], sys.argv[2]))
    S = schema(d)
    z3 = json.load(open(os.path.join(d, "truth.json")))["zoom"]["Z3"][0]
    print("Z3 patient", z3)
    for f, name in (("desktop_views.csv", "h2h-"), ("desktop_zoom.csv", "h2h-zoom-")):
        for make in (twb, pbip):
            print(make(d, rows(f), rows("desktop_measures.csv"), S, z3[0], name + os.path.basename(d)))
    for k, v in S.items():
        print(k, v)
