# SPDX-License-Identifier: Apache-2.0
"""Write a Power BI project (.pbip, TMDL) that imports one head-to-head dataset from Parquet.

pbi-import-engine opens it in Power BI Desktop by file, refreshes it over the local engine's
XMLA port and replays the moves as DAX (pbi_engine.py). No clicks, no gateway, no driver:
Power Query reads the same Parquet files every other tool reads.

Gearwell: claims, mm and the late file get each row's county from the tall table's approved,
unheld spans in a DAX calculated column; area and month tables are imported from the files.
NYC 311: Power Query adds each request's opening month and days open.
Usage: python pbi_model.py DATASET_DIR OUT_DIR [ui]   (ui: the full move-set report, pbi_ui_moves.ps1)
"""
import json
import sys
from pathlib import Path

NAME = 'BI head-to-head'


def m_path(p):
    return str(Path(p).resolve()).replace('"', '""')


def part(name, m):
    body = '\n'.join('\t\t\t\t' + line for line in m.strip().splitlines())
    return f"\tpartition {name} = m\n\t\tmode: import\n\t\tsource =\n{body}\n"


def col(name, kind='int64', source=None, expr=None, hidden=False):
    head = f"\tcolumn {name} = {expr}" if expr else f"\tcolumn {name}"
    lines = [head, f"\t\tdataType: {kind}", "\t\tsummarizeBy: none"]
    if source:
        lines.append(f"\t\tsourceColumn: {source}")
    if hidden:
        lines.append("\t\tisHidden")
    return '\n'.join(lines) + '\n'


def parquet(path, select, types, extra=''):
    t = ', '.join('{"%s", Int64.Type}' % c for c in types)
    s = ', '.join('"%s"' % c for c in select)
    return f'''let
    Source = Parquet.Document(File.Contents("{m_path(path)}")),
    Picked = Table.SelectColumns(Source, {{{s}}}){extra},
    Typed = Table.TransformColumnTypes(Picked, {{{t}}})
in
    Typed'''


COUNTY = ("VAR r = {t}[robot] VAR d = {t}[{day}] "
          "VAR c = MAXX(TOPN(1, FILTER(k, k[robot] = r && k[valid_from] <= d && k[valid_to] > d), k[valid_from], DESC, k[rowno], DESC), k[county]) "
          "RETURN IF(ISBLANK(c), -1, c)")


def gearwell(folder, late):
    bi = folder / 'bi'
    tables = {}
    for t, day, cols in (('claims', 'service_day', ['robot', 'service_day', 'month', 'paid_cents']),
                         ('late', 'service_day', ['robot', 'service_day', 'month', 'paid_cents']),
                         ('mm', 'month_day', ['robot', 'month', 'month_day'])):
        src = late if t == 'late' else bi / f'{t}.parquet'
        body = f"table {t}\n\n" + ''.join(col(c, source=c) for c in cols)
        body += col('county', expr=COUNTY.format(t=t, day=day))
        if t == 'claims':
            body += MEASURES_G
        tables[t] = body + '\n' + part(t, parquet(src, cols, cols))
    tcols = ['rowno', 'robot', 'attr', 'county', 'valid_from', 'valid_to', 'approved', 'held']
    tall = m_path(bi / 'tall.parquet')
    # Read tall.parquet ONCE (attr=0 spans); k and area reference spans in Power Query without re-reading disk.
    tables['spans'] = ("table spans\n\n" + ''.join(col(c, source=c) for c in tcols[:2] + tcols[3:] + ['sortkey'])
                       + MEASURES_S + '\n' + part('spans', f'''let
    Source = Parquet.Document(File.Contents("{tall}")),
    Kept = Table.SelectRows(Source, each [attr] = 0),
    Picked = Table.SelectColumns(Kept, {{"rowno", "robot", "county", "valid_from", "valid_to", "approved", "held"}}),
    Typed = Table.TransformColumnTypes(Picked, {{{{"rowno", Int64.Type}}, {{"robot", Int64.Type}}, {{"county", Int64.Type}}, {{"valid_from", Int64.Type}}, {{"valid_to", Int64.Type}}, {{"approved", Int64.Type}}, {{"held", Int64.Type}}}}),
    Keyed = Table.AddColumn(Typed, "sortkey", each [approved] * 100000000000000000 + [valid_from] * 1000000000000 + [rowno], Int64.Type)
in
    Keyed'''))
    kcols = ['rowno', 'robot', 'county', 'valid_from', 'valid_to']
    tables['k'] = ("table k\n\tisHidden\n\n" + ''.join(col(c, source=c) for c in kcols) + '\n' + part('k', '''let
    Kept = Table.SelectRows(spans, each [approved] = 1 and [held] = 0 and [county] >= 0),
    Picked = Table.SelectColumns(Kept, {"rowno", "robot", "county", "valid_from", "valid_to"})
in
    Picked'''))
    tables['area'] = "table area\n\n" + col('area', source='area') + '\n' + part('area', '''let
    Counties = List.Distinct(Table.SelectRows(spans, each [county] >= 0)[county]),
    All = List.Distinct(List.Combine({Counties, {-1}})),
    T = Table.TransformColumnTypes(Table.FromList(All, Splitter.SplitByNothing(), {"area"}), {{"area", Int64.Type}})
in
    T''')
    mm = m_path(bi / 'mm.parquet')
    cl = m_path(bi / 'claims.parquet')
    lt = m_path(late)
    tables['period'] = "table period\n\n" + col('period', source='period') + '\n' + part('period', f'''let
    A = Table.SelectColumns(Parquet.Document(File.Contents("{mm}")), {{"month"}}),
    B = Table.SelectColumns(Parquet.Document(File.Contents("{cl}")), {{"month"}}),
    C = Table.SelectColumns(Parquet.Document(File.Contents("{lt}")), {{"month"}}),
    All = List.Distinct(List.Combine({{A[month], B[month], C[month]}})),
    T = Table.TransformColumnTypes(Table.FromList(All, Splitter.SplitByNothing(), {{"period"}}), {{{{"period", Int64.Type}}}})
in
    T''')
    tables['asof'] = "table asof\n\n" + col('day', source='day') + '\n' + part('asof', f'''let
    T = Table.TransformColumnTypes(Table.FromList({{{', '.join(map(str, DAYS))}}}, Splitter.SplitByNothing(), {{"day"}}), {{{{"day", Int64.Type}}}})
in
    T''')
    tables['metric'] = "table metric\n\n" + col('metric', kind='string', source='metric') + '\n' + part('metric', '''let
    T = Table.TransformColumnTypes(Table.FromList({"amount", "swap"}, Splitter.SplitByNothing(), {"metric"}), {{"metric", type text}})
in
    T''')
    rel = [('claims', 'county', 'area', 'area'), ('mm', 'county', 'area', 'area'), ('late', 'county', 'area', 'area'),
           ('claims', 'month', 'period', 'period'), ('mm', 'month', 'period', 'period'), ('late', 'month', 'period', 'period')]
    return tables, rel


MEASURES_G = '''
	measure paid = SUM(claims[paid_cents]) + SUM(late[paid_cents])
	measure mms = COUNTROWS(mm)
	measure amt = IF(ISBLANK([paid]) && ISBLANK([mms]), BLANK(), [paid] + 0)
	measure swap = IF(ISBLANK([paid]) && ISBLANK([mms]), BLANK(), IF([mms] + 0 = 0, BLANK(), ROUND(DIVIDE([paid] + 0, [mms]), 6)))
	measure value = IF(SELECTEDVALUE(metric[metric], "amount") = "swap", [swap], [amt])
	measure top = [value]
'''

DAYS = [19403, 19431, 19462, 19492, 19523]   # five distinct calendar months ending on 19523
# held: held spans covering the day. chosen: per robot, the unheld span covering the day with the
# highest key (approved first, then latest start, then last row), counted where it sits.
MEASURES_S = '''
	measure held_n = VAR d = SELECTEDVALUE(asof[day], %d) RETURN COUNTROWS(FILTER(spans, spans[held] = 1 && spans[valid_from] <= d && d < spans[valid_to])) + 0
	measure chosen_n = VAR d = SELECTEDVALUE(asof[day], %d) VAR inAll = CALCULATETABLE(FILTER(spans, spans[held] = 0 && spans[valid_from] <= d && d < spans[valid_to]), REMOVEFILTERS(spans)) VAR best = SELECTCOLUMNS(GROUPBY(inAll, spans[robot], "b", MAXX(CURRENTGROUP(), spans[sortkey])), "r", spans[robot], "s", [b]) VAR mine = SELECTCOLUMNS(FILTER(spans, spans[held] = 0 && spans[valid_from] <= d && d < spans[valid_to]), "r", spans[robot], "s", spans[sortkey]) RETURN COUNTROWS(INTERSECT(mine, best))
''' % (DAYS[-1], DAYS[-1])

MEASURES_N = '''
	measure cnt = COUNTROWS(requests) + COUNTROWS(late)
	measure amt = [cnt]
	measure swap = IF(ISBLANK([cnt]), BLANK(), SUM(requests[extra]) + SUM(late[extra]) + 0)
'''


def nyc(folder, late):
    bi = folder / 'bi'
    snap = m_path(bi / 'snapshot.parquet')
    tables = {}
    for t, src in (('requests', bi / 'requests.parquet'), ('late', late)):
        m = f'''let
    Source = Parquet.Document(File.Contents("{m_path(src)}")),
    Picked = Table.SelectColumns(Source, {{"agency_id", "opened", "closed"}}),
    Observed = Parquet.Document(File.Contents("{snap}")){{0}}[observed],
    WithPeriod = Table.AddColumn(Picked, "period", each let d = Date.AddDays(#date(1970, 1, 1), [opened]) in Date.Year(d) * 100 + Date.Month(d)),
    WithExtra = Table.AddColumn(WithPeriod, "extra", each List.Min({{[closed], Observed}}) - [opened]),
    Typed = Table.TransformColumnTypes(WithExtra, {{{{"agency_id", Int64.Type}}, {{"opened", Int64.Type}}, {{"closed", Int64.Type}}, {{"period", Int64.Type}}, {{"extra", Int64.Type}}}})
in
    Typed'''
        body = f"table {t}\n\n" + ''.join(col(c, source=c) for c in ('agency_id', 'opened', 'closed', 'period', 'extra'))
        if t == 'requests':
            body += MEASURES_N
        tables[t] = body + '\n' + part(t, m)
    req = m_path(bi / 'requests.parquet')
    lt = m_path(late)
    tables['area'] = "table area\n\n" + col('area', source='area') + '\n' + part('area', f'''let
    A = Table.SelectColumns(Parquet.Document(File.Contents("{req}")), {{"agency_id"}}),
    B = Table.SelectColumns(Parquet.Document(File.Contents("{lt}")), {{"agency_id"}}),
    All = List.Distinct(List.Combine({{A[agency_id], B[agency_id]}})),
    T = Table.TransformColumnTypes(Table.FromList(All, Splitter.SplitByNothing(), {{"area"}}), {{{{"area", Int64.Type}}}})
in
    T''')
    tables['period'] = "table period\n\n" + col('period', source='period') + '\n' + part('period', f'''let
    A = Table.SelectColumns(Parquet.Document(File.Contents("{req}")), {{"opened"}}),
    B = Table.SelectColumns(Parquet.Document(File.Contents("{lt}")), {{"opened"}}),
    Days = List.Distinct(List.Combine({{A[opened], B[opened]}})),
    Periods = List.Distinct(List.Transform(Days, each let d = Date.AddDays(#date(1970, 1, 1), _) in Date.Year(d) * 100 + Date.Month(d))),
    T = Table.TransformColumnTypes(Table.FromList(Periods, Splitter.SplitByNothing(), {{"period"}}), {{{{"period", Int64.Type}}}})
in
    T''')
    rel = [('requests', 'agency_id', 'area', 'area'), ('late', 'agency_id', 'area', 'area'),
           ('requests', 'period', 'period', 'period'), ('late', 'period', 'period', 'period')]
    return tables, rel


def _measure(m, t='claims'):
    return {"Measure": {"Expression": {"SourceRef": {"Entity": t}}, "Property": m}}


def _column(t, c):
    return {"Column": {"Expression": {"SourceRef": {"Entity": t}}, "Property": c}}


VISUALS = [  # name, visual type, (role, field, queryRef), (x, y, z, width, height)
    ('kpi', 'card', [('Values', _measure('amt'), 'claims.amt')], (0, 0, 0, 1280, 140)),
    ('area', 'clusteredBarChart', [('Category', _column('area', 'area'), 'area.area'),
                                   ('Y', _measure('amt'), 'claims.amt')], (0, 140, 1000, 640, 580)),
    ('trend', 'lineChart', [('Category', _column('period', 'period'), 'period.period'),
                            ('Y', _measure('amt'), 'claims.amt')], (640, 140, 2000, 640, 580)),
]


# KPI card shows 6 decimal places so I5 swap (PMPM) can be verified to 1e-6; Held card stays integer.
_KPI_FULL = {"labels": [{"properties": {"labelDisplayUnits": {"expr": {"Literal": {"Value": "1D"}}},
                                        "labelPrecision": {"expr": {"Literal": {"Value": "6L"}}}}}]}
_FULL = {"labels": [{"properties": {"labelDisplayUnits": {"expr": {"Literal": {"Value": "1D"}}},
                                     "labelPrecision": {"expr": {"Literal": {"Value": "0L"}}}}}]}
_ONE = {"selection": [{"properties": {"singleSelect": {"expr": {"Literal": {"Value": "true"}}}}}]}
# the as-of day slicer lies its five days side by side: stacked, the fifth sat below the 100 px box,
# off screen, so it could not be picked (C81's I7 re-run on BEAST)
_ONE_ACROSS = dict(_ONE, general=[{"properties": {"orientation": {"expr": {"Literal": {"Value": "1D"}}}}}])
_AREA_TIP = {"tooltip": [{"properties": {"show": {"expr": {"Literal": {"Value": "true"}}},
                                         "type": {"expr": {"Literal": {"Value": "'ReportPage'"}}},
                                         "section": {"expr": {"Literal": {"Value": "'p_tip'"}}}}}]}
_TOP10_FILTER = {
    "filters": [{
        "name": "top10_area",
        "field": _column('area', 'area'),
        "type": "TopN",
        # Power BI's own TopN shape: a subquery source (Type 2) of the top 10 areas by [top], and an In
        # condition on area against it (a Subquery inside Where is not a condition Power BI reads).
        "filter": {
            "Version": 2,
            "From": [{"Name": "subquery", "Type": 2, "Expression": {"Subquery": {"Query": {
                         "Version": 2,
                         "From": [{"Name": "a", "Entity": "area", "Type": 0}, {"Name": "c", "Entity": "claims", "Type": 0}],
                         "Select": [{"Column": {"Expression": {"SourceRef": {"Source": "a"}}, "Property": "area"}, "Name": "field"}],
                         "OrderBy": [{"Direction": 2, "Expression": {"Measure": {"Expression": {"SourceRef": {"Source": "c"}}, "Property": "top"}}}],
                         "Top": 10}}}},
                     {"Name": "a", "Entity": "area", "Type": 0}],
            "Where": [{"Condition": {"In": {
                "Expressions": [{"Column": {"Expression": {"SourceRef": {"Source": "a"}}, "Property": "area"}}],
                "Table": {"SourceRef": {"Source": "subquery"}}}}}],
        },
    }]
}
# the full move set (I1-I8), the same tiles as tableau_ui.py's dashboard, at 1280 x 720:
#   I2 a Top bar (top 10 areas largest first) filters every tile; I3 an Area bar highlights while KPI keeps total;
#   I4 a Trend point filters Days (bound to [paid] so non-month days stay BLANK) to that month's days;
#   I5 the measure slicer switches every tile; I6 Area's report-page tooltip (p_tip) shows the Trend sparkline;
#   I7 the as-of day slicer recounts AsOf and Held; I8 Home > Refresh after the late file.
UI_VISUALS = [  # name, visual type, roles, position, objects
    ('kpi', 'card', [('Values', _measure('value'), 'claims.value')], (0, 0, 0, 560, 100), _KPI_FULL),
    ('measure', 'slicer', [('Values', _column('metric', 'metric'), 'metric.metric')], (560, 0, 100, 240, 100), _ONE),
    ('day', 'slicer', [('Values', _column('asof', 'day'), 'asof.day')], (800, 0, 200, 300, 100), _ONE_ACROSS),
    ('held', 'card', [('Values', _measure('held_n', 'spans'), 'spans.held_n')], (1100, 0, 300, 180, 100), _FULL),
    ('area', 'clusteredBarChart', [('Category', _column('area', 'area'), 'area.area'),
                                   ('Y', _measure('value'), 'claims.value')], (0, 100, 1000, 427, 320), _AREA_TIP),
    ('trend', 'lineChart', [('Category', _column('period', 'period'), 'period.period'),
                            ('Y', _measure('value'), 'claims.value')], (427, 100, 2000, 427, 320), None),
    ('top', 'clusteredBarChart', [('Category', _column('area', 'area'), 'area.area'),
                                  ('Y', _measure('top'), 'claims.top')], (854, 100, 3000, 426, 320), 'desc_top10'),
    ('days', 'clusteredColumnChart', [('Category', _column('claims', 'service_day'), 'claims.service_day'),
                                      ('Y', _measure('paid'), 'claims.paid')], (0, 420, 4000, 640, 300), None),
    ('asof', 'tableEx', [('Values', _column('spans', 'county'), 'spans.county'),
                         ('Values', _column('spans', 'approved'), 'spans.approved'),
                         ('Values', _measure('chosen_n', 'spans'), 'spans.chosen_n')], (640, 420, 5000, 640, 300), None),
]
INTERACTIONS = ([{"source": "trend", "target": "days", "type": "DataFilter"},
                 {"source": "area", "target": "kpi", "type": "NoFilter"}]
                + [{"source": "top", "target": t, "type": "DataFilter"} for t in ('kpi', 'area', 'trend', 'days')])


def _visual(folder, name, kind, roles, pos, extra):
    v = folder / 'visuals' / name
    v.mkdir(parents=True, exist_ok=True)
    state = {}
    for role, field, ref in roles:
        state.setdefault(role, {"projections": []})["projections"].append(
            {"field": field, "queryRef": ref, "nativeQueryRef": ref.split('.')[1]})
    visual = {"visualType": kind, "query": {"queryState": state}}
    container = {
        "$schema": "https://developer.microsoft.com/json-schemas/fabric/item/report/definition/visualContainer/2.0.0/schema.json",
        "name": name, "position": dict(zip(('x', 'y', 'z', 'width', 'height'), pos)), "visual": visual,
    }
    if isinstance(extra, dict):
        visual["objects"] = extra
    elif extra in ('desc', 'desc_top10'):      # largest first (and Top-10 when requested)
        visual["query"]["sortDefinition"] = {"sort": [{"field": roles[-1][1], "direction": "Descending"}]}
        if extra == 'desc_top10':
            container["filterConfig"] = _TOP10_FILTER
    (v / 'visual.json').write_text(json.dumps(container, indent=2), encoding='utf8')


def write(folder, out, visuals=False):
    folder, out = Path(folder).resolve(), Path(out).resolve()
    is_nyc = (folder / 'bi' / 'requests.parquet').exists()
    late = out / 'late_current.parquet'   # pbi_engine.py swaps the empty and the real late file here
    tables, rel = (nyc if is_nyc else gearwell)(folder, late)
    sm, rp = out / f'{NAME}.SemanticModel', out / f'{NAME}.Report'
    (sm / 'definition' / 'tables').mkdir(parents=True, exist_ok=True)
    (rp / 'definition' / 'pages' / 'p1').mkdir(parents=True, exist_ok=True)
    w = lambda p, s: Path(p).write_text(s, encoding='utf8')
    w(out / f'{NAME}.pbip', json.dumps({"$schema": "https://developer.microsoft.com/json-schemas/fabric/pbip/pbipProperties/1.0.0/schema.json",
                                         "version": "1.0", "artifacts": [{"report": {"path": f"{NAME}.Report"}}],
                                         "settings": {"enableAutoRecovery": False}}, indent=2))
    w(rp / 'definition.pbir', json.dumps({"$schema": "https://developer.microsoft.com/json-schemas/fabric/item/report/definitionProperties/2.0.0/schema.json",
                                           "version": "4.0", "datasetReference": {"byPath": {"path": f"../{NAME}.SemanticModel"}}}, indent=2))
    w(rp / 'definition' / 'report.json', json.dumps({"$schema": "https://developer.microsoft.com/json-schemas/fabric/item/report/definition/report/3.0.0/schema.json",
                                                     "themeCollection": {}, "settings": {"useStylableVisualContainerHeader": True}}, indent=2))
    w(rp / 'definition' / 'version.json', json.dumps({"$schema": "https://developer.microsoft.com/json-schemas/fabric/item/report/definition/versionMetadata/1.0.0/schema.json", "version": "2.0.0"}, indent=2))
    ui = visuals == 'ui' and not is_nyc
    pages = ["p1", "p_tip"] if ui else ["p1"]
    w(rp / 'definition' / 'pages' / 'pages.json', json.dumps({"$schema": "https://developer.microsoft.com/json-schemas/fabric/item/report/definition/pagesMetadata/1.0.0/schema.json",
                                                              "pageOrder": pages, "activePageName": "p1"}, indent=2))
    page = {"$schema": "https://developer.microsoft.com/json-schemas/fabric/item/report/definition/page/2.0.0/schema.json",
            "name": "p1", "displayName": "Engine only", "displayOption": "FitToPage", "height": 720, "width": 1280}
    if ui:
        page["visualInteractions"] = INTERACTIONS
    w(rp / 'definition' / 'pages' / 'p1' / 'page.json', json.dumps(page, indent=2))
    if ui:
        for v in UI_VISUALS:
            _visual(rp / 'definition' / 'pages' / 'p1', *v)
        # Report-page tooltip (I6) carrying the area's total KPI and monthly Trend sparkline.
        ptip = rp / 'definition' / 'pages' / 'p_tip'
        ptip.mkdir(parents=True, exist_ok=True)
        w(ptip / 'page.json', json.dumps({
            "$schema": "https://developer.microsoft.com/json-schemas/fabric/item/report/definition/page/2.0.0/schema.json",
            "name": "p_tip", "displayName": "Area sparkline", "displayOption": "ActualSize",
            "height": 240, "width": 320, "type": "Tooltip", "visibility": "HiddenInViewMode",
            "pageBinding": {"name": "tip_bind", "type": "Tooltip", "parameters": []},
        }, indent=2))
        _visual(ptip, 'tip_kpi', 'card', [('Values', _measure('value'), 'claims.value')], (0, 0, 0, 320, 60), _KPI_FULL)
        _visual(ptip, 'tip_spark', 'lineChart', [('Category', _column('period', 'period'), 'period.period'),
                                                 ('Y', _measure('value'), 'claims.value')], (0, 60, 1000, 320, 180), None)
    elif visuals and not is_nyc:      # the I1 dashboard, for draw timing (pbi-desktop-trace)
        for name, kind, roles, pos in VISUALS:
            v = rp / 'definition' / 'pages' / 'p1' / 'visuals' / name
            v.mkdir(parents=True, exist_ok=True)
            w(v / 'visual.json', json.dumps({
                "$schema": "https://developer.microsoft.com/json-schemas/fabric/item/report/definition/visualContainer/2.0.0/schema.json",
                "name": name, "position": dict(zip(('x', 'y', 'z', 'width', 'height'), pos)),
                "visual": {"visualType": kind, "query": {"queryState": {
                    role: {"projections": [{"field": field, "queryRef": ref, "nativeQueryRef": ref.split('.')[1]}]}
                    for role, field, ref in roles}}}}, indent=2))
    w(sm / 'definition.pbism', json.dumps({"$schema": "https://developer.microsoft.com/json-schemas/fabric/item/semanticModel/definitionProperties/1.0.0/schema.json",
                                           "version": "4.2", "settings": {}}, indent=2))
    w(sm / 'definition' / 'database.tmdl', f"database '{NAME}'\n\tcompatibilityLevel: 1601\n")
    w(sm / 'definition' / 'model.tmdl', "model Model\n\tculture: en-US\n\tdefaultPowerBIDataSourceVersion: powerBI_V3\n"
      "\tsourceQueryCulture: en-US\n\tdataAccessOptions\n\t\tlegacyRedirects\n\t\treturnErrorValuesAsNull\n")
    w(sm / 'definition' / 'relationships.tmdl', ''.join(
        f"relationship r{i}\n\tfromColumn: {a}.{b}\n\ttoColumn: {c}.{d}\n\n" for i, (a, b, c, d) in enumerate(rel)))
    for name, body in tables.items():
        w(sm / 'definition' / 'tables' / f'{name}.tmdl', body)
    return out / f'{NAME}.pbip', late, is_nyc


if __name__ == '__main__':
    print(write(sys.argv[1], sys.argv[2], visuals=sys.argv[3] if len(sys.argv) > 3 else False)[0])
