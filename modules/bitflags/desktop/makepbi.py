import csv, json, os, sys

D = sys.argv[1]
N = "bits-powerbi"
P = D + "/pbi"
S = P + "/%s.SemanticModel" % N
R = P + "/%s.Report" % N
B = "https://developer.microsoft.com/json-schemas/fabric/"
UP = "." * 2 + "/"


def w(p, x):
    os.makedirs(os.path.dirname(p), exist_ok=True)
    with open(p, "w", encoding="utf-8", newline="\n") as f:
        f.write(x if isinstance(x, str) else json.dumps(x, indent=2))


w(P + "/%s.pbip" % N, {"$schema": B + "pbip/pbipProperties/1.0.0/schema.json", "version": "1.0",
                       "artifacts": [{"report": {"path": N + ".Report"}}], "settings": {"enableAutoRecovery": True}})
w(R + "/definition.pbir", {"$schema": B + "item/report/definitionProperties/2.0.0/schema.json", "version": "4.0",
                           "datasetReference": {"byPath": {"path": UP + N + ".SemanticModel"}}})
w(R + "/definition/report.json", {"$schema": B + "item/report/definition/report/3.0.0/schema.json",
                                  "themeCollection": {}, "settings": {"useStylableVisualContainerHeader": True}})
w(R + "/definition/version.json", {"$schema": B + "item/report/definition/versionMetadata/1.0.0/schema.json",
                                   "version": "2.0.0"})
pg = "a1b2c3d4e5f6a1b2c3d4"
w(R + "/definition/pages/pages.json", {"$schema": B + "item/report/definition/pagesMetadata/1.0.0/schema.json",
                                       "pageOrder": [pg], "activePageName": pg})
w(R + "/definition/pages/%s/page.json" % pg, {"$schema": B + "item/report/definition/page/2.0.0/schema.json",
                                              "name": pg, "displayName": "Bit flags check",
                                              "displayOption": "FitToPage", "height": 720, "width": 1280})


def fld(kind, t, n):
    return {"field": {kind: {"Expression": {"SourceRef": {"Entity": t}}, "Property": n}},
            "queryRef": t + "." + n, "nativeQueryRef": n}


def vis(i, x, y, wd, h, fields):
    nm = "%020x" % (i + 1)
    w(R + "/definition/pages/%s/visuals/%s/visual.json" % (pg, nm),
      {"$schema": B + "item/report/definition/visualContainer/2.4.0/schema.json", "name": nm,
       "position": {"x": x, "y": y, "z": i, "width": wd, "height": h, "tabOrder": i},
       "visual": {"visualType": "tableEx", "query": {"queryState": {"Values": {"projections": fields}}}}})


with open(D + "/fields.csv", encoding="utf-8") as f:
    F = list(csv.DictReader(f))
W = ("Rows checked", "Wrong (BITAND)", "Wrong (typed mask)", "Wrong (control: decimals)")
vis(0, 20, 20, 1240, 90, [fld("Measure", "widths", n) for n in W])
vis(1, 20, 120, 1240, 90, [fld("Measure", "members", n) for n in ("Answers checked", "Wrong answers")])
vis(2, 20, 220, 1240, 480, [fld("Column", "widths", "lane_bits")] + [fld("Measure", "widths", n) for n in W])
w(S + "/definition.pbism", {"$schema": B + "item/semanticModel/definitionProperties/1.0.0/schema.json",
                            "version": "4.2", "settings": {}})
w(S + "/definition/database.tmdl", "database '%s'\n\tcompatibilityLevel: 1601\n" % N)
w(S + "/definition/model.tmdl",
  "model Model\n\tculture: en-US\n\tdefaultPowerBIDataSourceVersion: powerBI_V3\n\tsourceQueryCulture: en-US\n"
  "\tdataAccessOptions\n\t\tlegacyRedirects\n\t\treturnErrorValuesAsNull\n\n"
  "\tannotation __PBI_TimeIntelligenceEnabled = 0\n")


def table(t, cols, meas, calc=()):
    o = "table '%s'\n\n" % t
    for n, e in meas:
        o += "\tmeasure '%s' = %s\n\n" % (n, e)
    for n, k in cols:
        o += "\tcolumn %s\n\t\tdataType: %s\n\t\tsummarizeBy: none\n\t\tsourceColumn: %s\n\n" % (
            n, "int64" if k == "i" else "string", n)
    for n, e in calc:
        o += "\tcolumn '%s' = %s\n\t\tdataType: string\n\t\tsummarizeBy: none\n\n" % (n, " ".join(e.split()))
    path = (D + "/" + t + ".csv").replace("/", "\\")
    ty = ", ".join('{"%s", %s}' % (n, "Int64.Type" if k == "i" else "type text") for n, k in cols)
    ind = "\t\t\t\t"
    o += "\tpartition '%s' = m\n\t\tmode: import\n\t\tsource =\n" % t
    o += ind + "let\n"
    o += ind + '    Source = Csv.Document(File.Contents("%s"), [Delimiter=",", Encoding=65001, QuoteStyle=QuoteStyle.Csv]),\n' % path
    o += ind + "    Head = Table.PromoteHeaders(Source, [PromoteAllScalars=true]),\n"
    o += ind + '    Typed = Table.TransformColumnTypes(Head, {%s}, "en-US")\n' % ty
    o += ind + "in\n" + ind + "    Typed\n"
    w(S + "/definition/tables/%s.tmdl" % t, o)


WRONG = "0 + SUMX(widths, IF(%s = widths[expect], 0, 1))"
typed = "SWITCH(widths[bit], " + ", ".join("%d, INT(BITAND(widths[v], %d) <> 0)" % (b, 2 ** b) for b in range(62)) + ")"
table("widths", [(c, "i") for c in ("lane_bits", "bit", "v", "mask", "expect")], [
    (W[0], "COUNTROWS(widths)"),
    (W[1], WRONG % "INT(BITAND(widths[v], widths[mask]) <> 0)"),
    (W[2], WRONG % typed),
    (W[3], WRONG % "INT(BITAND(INT(widths[v] * 1.0E0), widths[mask]) <> 0)")])
with open(D + "/members.csv", encoding="utf-8") as f:
    hdr = next(csv.reader(f))
xc = [r["x"] for r in F]
table("members", [(c, "s" if c == "member" or c in xc else "i") for c in hdr], [
    ("Answers checked", "COUNTROWS('members') * %d" % len(F)),
    ("Wrong answers", "0 + " + " + ".join(
        "COUNTROWS(FILTER('members', NOT EXACT('members'[c_%s], 'members'[%s])))" % (x, x) for x in xc))],
      [("c_" + r["x"], r["powerbi"]) for r in F])
print("ok", len(F))
