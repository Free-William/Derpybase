# SPDX-License-Identifier: Apache-2.0
# DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
"""An invented team-built Power BI semantic model over the Heronwood warehouse (modules/bi-blend/demo_warehouse.py),
saved as a Power BI Project the way Desktop writes one: TMDL with a lineageTag on every object, SummarizationSetBy
annotations, a PBI_QueryOrder, an auto date/time table behind the one real date column, and a report that uses some
of the fields. It has what team models usually have: warehouse names showing, no descriptions, a flat field list,
IDs and years added up by default, measures with no format, a month column sorting A to Z, and an aggregated
average of a ratio. Everything is invented.

  python team_model.py OUT [--server HOST:PORT --database DB --schema heronwood]
"""
import argparse
import json
import os
import uuid

NAME = "Heronwood Claims"


def tag(*parts):
    return str(uuid.uuid5(uuid.NAMESPACE_URL, "derpybase-team-model:" + "|".join(parts)))


def q(name):
    return name if name.replace("_", "").isalnum() and not name[0].isdigit() else "'%s'" % name.replace("'", "''")


def m_pg(server, database, schema, item):
    return ("let\n"
            "    Source = PostgreSQL.Database(\"%s\", \"%s\"),\n"
            "    %s_%s = Source{[Schema=\"%s\",Item=\"%s\"]}[Data]\n"
            "in\n"
            "    %s_%s") % (server, database, schema, item, schema, item, schema, item)


# (table, [(column, dataType, summarizeBy, formatString)], [(measure, dax, formatString or None)])
TABLES = [
    ("fct_claim", [("chain_id", "string", "none", None), ("member_id", "string", "none", None),
                   ("payer_code", "string", "none", None), ("provider_name", "string", "none", None),
                   ("svc_month", "string", "none", None), ("paid_month", "string", "none", None),
                   ("bill_kind", "string", "none", None), ("claim_status", "string", "none", None),
                   ("paid_amt", "decimal", "sum", "\\$#,0.00;(\\$#,0.00);\\$#,0.00"),
                   ("allowed_amt", "decimal", "sum", "\\$#,0.00;(\\$#,0.00);\\$#,0.00"),
                   ("billed_amt", "decimal", "sum", "\\$#,0.00;(\\$#,0.00);\\$#,0.00"),
                   ("claim_count", "int64", "sum", "0"), ("load_batch", "string", "none", None),
                   ("paid_date", "dateTime", "none", "Long Date")],
     [("Total Paid", "SUM(fct_claim[paid_amt])", None),
      ("Claims", "SUM(fct_claim[claim_count])", None),
      ("Allowed to Billed", "AVERAGEX(fct_claim, DIVIDE(fct_claim[allowed_amt], fct_claim[billed_amt]))", None),
      ("PMPM", "DIVIDE([Total Paid], SUM(fct_member_month[mm_any]))", None)]),
    ("fct_member_month", [("member_id", "string", "none", None), ("payer_code", "string", "none", None),
                          ("month_key", "string", "none", None), ("plan_code", "string", "none", None),
                          ("age_band", "string", "none", None), ("mm_any", "int64", "sum", "0"),
                          ("member_days", "int64", "sum", "0")], []),
    ("dim_payer", [("payer_code", "string", "none", None), ("payer_name", "string", "none", None)], []),
    ("dim_month", [("month_key", "string", "none", None), ("cal_year", "int64", "sum", "0"),
                   ("maturity", "string", "none", None)], []),
    ("dim_member", [("member_id", "string", "none", None), ("sex", "string", "none", None)], []),
]
RELS = [("fct_claim", "payer_code", "dim_payer", "payer_code"), ("fct_claim", "svc_month", "dim_month", "month_key"),
        ("fct_claim", "member_id", "dim_member", "member_id"), ("fct_member_month", "payer_code", "dim_payer", "payer_code"),
        ("fct_member_month", "month_key", "dim_month", "month_key"), ("fct_member_month", "member_id", "dim_member", "member_id")]
LOCAL_DATE = "LocalDateTable_" + tag("localdate")
DATE_TEMPLATE = "DateTableTemplate_" + tag("template")


def _local_date_table(name, src_table, src_col, template=False):
    """The hidden calendar Desktop adds behind every date column while auto date/time is on."""
    if template:
        src = "Calendar(Date(2015,1,1), Date(2015,1,1))"
    else:
        src = "Calendar(Date(Year(MIN('%s'[%s])), 1, 1), Date(Year(MAX('%s'[%s])), 12, 31))" % (src_table, src_col, src_table, src_col)
    L = ["table %s" % name, "\tisHidden"]
    L += ["\tisPrivate"] if template else ["\tshowAsVariationsOnly"]
    L += ["\tlineageTag: %s" % tag(name), ""]
    cols = [("Date", "dateTime", None, None), ("Year", "int64", "YEAR([Date])", None), ("MonthNo", "int64", "MONTH([Date])", None),
            ("Month", "string", "FORMAT([Date], \"MMMM\")", "MonthNo"), ("QuarterNo", "int64", "INT(([MonthNo] + 2) / 3)", None),
            ("Quarter", "string", "\"Qtr \" & [QuarterNo]", "QuarterNo"), ("Day", "int64", "DAY([Date])", None)]
    for cn, dt, expr, sort in cols:
        L.append("\tcolumn %s%s" % (cn, " = " + expr if expr else ""))
        L += ["\t\tdataType: %s" % dt, "\t\tisHidden"]
        if dt == "int64":
            L.append("\t\tformatString: 0")
        L += ["\t\tlineageTag: %s" % tag(name, cn), "\t\tdataCategory: %s" % {"Date": "PaddedDateTableDates", "Year": "Years",
              "MonthNo": "MonthOfYear", "Month": "Months", "QuarterNo": "QuarterOfYear", "Quarter": "Quarters", "Day": "DayOfMonth"}[cn],
              "\t\tsummarizeBy: none"]
        if cn == "Date":
            L.append("\t\tisNameInferred")
            L.append("\t\tsourceColumn: [Date]")
        if sort:
            L.append("\t\tsortByColumn: %s" % sort)
        L += ["", "\t\tannotation SummarizationSetBy = User", ""]
    L += ["\thierarchy 'Date Hierarchy'", "\t\tlineageTag: %s" % tag(name, "hier"), ""]
    for lv in ("Year", "Quarter", "Month", "Day"):
        L += ["\t\tlevel %s" % lv, "\t\t\tlineageTag: %s" % tag(name, "lvl", lv), "\t\t\tcolumn: %s" % lv, ""]
    L += ["\tpartition %s = calculated" % name, "\t\tmode: import", "\t\tsource = %s" % src, ""]
    L += ["\tannotation __PBI_LocalDateTable = true" if not template else "\tannotation __PBI_TemplateDateTable = true", ""]
    return "\n".join(L)


def tmdl_files(server="localhost:5432", database="warehouse", schema="heronwood"):
    files = {"database.tmdl": "database\n\tcompatibilityLevel: 1567\n\n"}
    model = ["model Model", "\tculture: en-US", "\tdefaultPowerBIDataSourceVersion: powerBI_V3", "\tsourceQueryCulture: en-US",
             "\tdataAccessOptions", "\t\tlegacyRedirects", "\t\treturnErrorValuesAsNull", "",
             "annotation __PBI_TimeIntelligenceEnabled = 1", "",
             "annotation PBI_QueryOrder = %s" % json.dumps([t for t, _c, _m in TABLES]), "",
             "annotation PBI_ProTooling = [\"DevMode\"]", ""]
    model += ["ref table %s" % q(t) for t, _c, _m in TABLES] + ["ref table %s" % LOCAL_DATE, "ref table %s" % DATE_TEMPLATE, "",
                                                                 "ref cultureInfo en-US", ""]
    files["model.tmdl"] = "\n".join(model)
    for t, cols, measures in TABLES:
        L = ["table %s" % q(t), "\tlineageTag: %s" % tag(t), ""]
        for mn, dax, fmt in measures:
            L.append("\tmeasure %s = %s" % (q(mn), dax))
            if fmt:
                L.append("\t\tformatString: %s" % fmt)
            L += ["\t\tlineageTag: %s" % tag(t, "m", mn), ""]
        for cn, dt, summ, fmt in cols:
            L += ["\tcolumn %s" % q(cn), "\t\tdataType: %s" % dt]
            if fmt:
                L.append("\t\tformatString: %s" % fmt)
            L += ["\t\tlineageTag: %s" % tag(t, cn), "\t\tsummarizeBy: %s" % summ, "\t\tsourceColumn: %s" % cn, ""]
            if cn == "paid_date":
                L += ["\t\tvariation Variation", "\t\t\tisDefault", "\t\t\trelationship: %s" % tag("rel", "localdate"),
                      "\t\t\tdefaultHierarchy: %s.'Date Hierarchy'" % LOCAL_DATE, ""]
            L += ["\t\tannotation SummarizationSetBy = Automatic", ""]
            if dt == "dateTime":
                L += ["\t\tannotation UnderlyingDateTimeDataType = Date", ""]
        L += ["\tpartition %s = m" % q(t + "-" + tag(t, "p")[:8]), "\t\tmode: import", "\t\tsource ="]
        L += ["\t\t\t\t" + x for x in m_pg(server, database, schema, t).split("\n")]
        L += ["", "\tannotation PBI_NavigationStepName = Navigation", "", "\tannotation PBI_ResultType = Table", ""]
        files["tables/%s.tmdl" % t] = "\n".join(L)
    files["tables/%s.tmdl" % LOCAL_DATE] = _local_date_table(LOCAL_DATE, "fct_claim", "paid_date")
    files["tables/%s.tmdl" % DATE_TEMPLATE] = _local_date_table(DATE_TEMPLATE, None, None, template=True)
    rels = []
    for ft, fc, tt, tc in RELS:
        rels += ["relationship %s" % tag("rel", ft, fc), "\tfromColumn: %s.%s" % (q(ft), q(fc)), "\ttoColumn: %s.%s" % (q(tt), q(tc)), ""]
    rels += ["relationship %s" % tag("rel", "localdate"), "\tjoinOnDateBehavior: datePartOnly",
             "\tfromColumn: fct_claim.paid_date", "\ttoColumn: %s.Date" % LOCAL_DATE, ""]
    files["relationships.tmdl"] = "\n".join(rels)
    files["cultures/en-US.tmdl"] = "cultureInfo en-US\n\n\tlinguisticMetadata =\n\t\t\t{\n\t\t\t  \"Version\": \"1.0.0\",\n\t\t\t  \"Language\": \"en-US\"\n\t\t\t}\n\t\tcontentType: json\n\n"
    return files


REPORT_FIELDS = [("dim_payer", "payer_name", "Column"), ("fct_claim", "Total Paid", "Measure"), ("dim_month", "month_key", "Column"),
                 ("fct_claim", "PMPM", "Measure"), ("fct_claim", "member_id", "Column")]


def write(out, server="localhost:5432", database="warehouse", schema="heronwood"):
    """Write the project. Returns the .pbip path."""
    sm, rp = NAME + ".SemanticModel", NAME + ".Report"

    def wj(rel, obj):
        p = os.path.join(out, rel)
        os.makedirs(os.path.dirname(p), exist_ok=True)
        with open(p, "w", encoding="utf-8", newline="\n") as f:
            json.dump(obj, f, indent=2)
            f.write("\n")
    wj(NAME + ".pbip", {"$schema": "https://developer.microsoft.com/json-schemas/fabric/pbip/pbipProperties/1.0.0/schema.json",
                        "version": "1.0", "artifacts": [{"report": {"path": rp}}], "settings": {"enableAutoRecovery": True}})
    wj(sm + "/definition.pbism", {"$schema": "https://developer.microsoft.com/json-schemas/fabric/item/semanticModel/definitionProperties/1.0.0/schema.json",
                                  "version": "4.2", "settings": {}})
    for rel, text in tmdl_files(server, database, schema).items():
        p = os.path.join(out, sm, "definition", rel)
        os.makedirs(os.path.dirname(p), exist_ok=True)
        with open(p, "w", encoding="utf-8", newline="\n") as f:
            f.write(text)
    S = "https://developer.microsoft.com/json-schemas/fabric/item/report/definition/"
    wj(rp + "/definition.pbir", {"$schema": "https://developer.microsoft.com/json-schemas/fabric/item/report/definitionProperties/2.0.0/schema.json",
                                 "version": "4.0", "datasetReference": {"byPath": {"path": "../" + sm}}})
    wj(rp + "/definition/version.json", {"$schema": S + "versionMetadata/1.0.0/schema.json", "version": "2.0.0"})
    wj(rp + "/definition/report.json", {"$schema": S + "report/3.0.0/schema.json", "themeCollection": {}})
    wj(rp + "/definition/pages/pages.json", {"$schema": S + "pagesMetadata/1.0.0/schema.json", "pageOrder": ["overview"], "activePageName": "overview"})
    wj(rp + "/definition/pages/overview/page.json", {"$schema": S + "page/2.0.0/schema.json", "name": "overview", "displayName": "Overview",
                                                     "displayOption": "FitToPage", "height": 720, "width": 1280})
    proj = [{"field": {kind: {"Expression": {"SourceRef": {"Entity": t}}, "Property": p}}, "queryRef": "%s.%s" % (t, p),
             "nativeQueryRef": p} for t, p, kind in REPORT_FIELDS]
    wj(rp + "/definition/pages/overview/visuals/paid/visual.json", {
        "$schema": S + "visualContainer/2.4.0/schema.json", "name": "paid",
        "position": {"x": 40, "y": 40, "z": 0, "width": 800, "height": 400, "tabOrder": 0},
        "visual": {"visualType": "tableEx", "query": {"queryState": {"Values": {"projections": proj}}}}})
    return os.path.join(out, NAME + ".pbip")


if __name__ == "__main__":
    a = argparse.ArgumentParser()
    a.add_argument("out")
    a.add_argument("--server", default="localhost:5432")
    a.add_argument("--database", default="warehouse")
    a.add_argument("--schema", default="heronwood")
    x = a.parse_args()
    print(write(x.out, x.server, x.database, x.schema))
