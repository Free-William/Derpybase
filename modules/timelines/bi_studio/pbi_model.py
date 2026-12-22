# SPDX-License-Identifier: Apache-2.0
"""Write a Power BI project (.pbip, TMDL) that imports one head-to-head dataset from Parquet.

pbi-import-engine opens it in Power BI Desktop by file, refreshes it over the local engine's
XMLA port and replays the moves as DAX (pbi_engine.py). No clicks, no gateway, no driver:
Power Query reads the same Parquet files every other tool reads.

Gearwell: claims, mm and the late file get each row's county from the tall table's approved,
unheld spans in a DAX calculated column; area and month tables are imported from the files.
NYC 311: Power Query adds each request's opening month and days open.
Usage: python pbi_model.py DATASET_DIR OUT_DIR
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
          "VAR c = CALCULATE(MAX(k[county]), k[robot] = r, k[valid_from] <= d, k[valid_to] > d) "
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
    kcols = ['robot', 'county', 'valid_from', 'valid_to']
    tables['k'] = ("table k\n\tisHidden\n\n" + ''.join(col(c, source=c) for c in kcols) + '\n' + part('k', f'''let
    Source = Parquet.Document(File.Contents("{m_path(bi / 'tall.parquet')}")),
    Kept = Table.SelectRows(Source, each [attr] = 0 and [approved] = 1 and [held] = 0 and [county] >= 0),
    Picked = Table.SelectColumns(Kept, {{"robot", "county", "valid_from", "valid_to"}}),
    Typed = Table.TransformColumnTypes(Picked, {{{{"robot", Int64.Type}}, {{"county", Int64.Type}}, {{"valid_from", Int64.Type}}, {{"valid_to", Int64.Type}}}})
in
    Typed'''))
    tcols = ['rowno', 'robot', 'attr', 'county', 'valid_from', 'valid_to', 'approved', 'held']
    tables['tall'] = "table tall\n\n" + ''.join(col(c, source=c) for c in tcols) + '\n' + part('tall', parquet(bi / 'tall.parquet', tcols, tcols))
    tall = m_path(bi / 'tall.parquet')
    tables['area'] = "table area\n\n" + col('area', source='area') + '\n' + part('area', f'''let
    Source = Parquet.Document(File.Contents("{tall}")),
    Counties = List.Distinct(Table.SelectRows(Source, each [attr] = 0 and [county] >= 0)[county]),
    All = List.Distinct(List.Combine({{Counties, {{-1}}}})),
    T = Table.TransformColumnTypes(Table.FromList(All, Splitter.SplitByNothing(), {{"area"}}), {{{{"area", Int64.Type}}}})
in
    T''')
    mm = m_path(bi / 'mm.parquet')
    cl = m_path(bi / 'claims.parquet')
    tables['period'] = "table period\n\n" + col('period', source='period') + '\n' + part('period', f'''let
    A = Table.SelectColumns(Parquet.Document(File.Contents("{mm}")), {{"month"}}),
    B = Table.SelectColumns(Parquet.Document(File.Contents("{cl}")), {{"month"}}),
    All = List.Distinct(List.Combine({{A[month], B[month]}})),
    T = Table.TransformColumnTypes(Table.FromList(All, Splitter.SplitByNothing(), {{"period"}}), {{{{"period", Int64.Type}}}})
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
'''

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
    B = Table.SelectColumns(Parquet.Document(File.Contents("{bi / 'late.parquet'}")), {{"agency_id"}}),
    All = List.Distinct(List.Combine({{A[agency_id], B[agency_id]}})),
    T = Table.TransformColumnTypes(Table.FromList(All, Splitter.SplitByNothing(), {{"area"}}), {{{{"area", Int64.Type}}}})
in
    T''')
    tables['period'] = "table period\n\n" + col('period', source='period') + '\n' + part('period', f'''let
    A = Table.SelectColumns(Parquet.Document(File.Contents("{req}")), {{"opened"}}),
    B = Table.SelectColumns(Parquet.Document(File.Contents("{bi / 'late.parquet'}")), {{"opened"}}),
    Days = List.Distinct(List.Combine({{A[opened], B[opened]}})),
    Periods = List.Distinct(List.Transform(Days, each let d = Date.AddDays(#date(1970, 1, 1), _) in Date.Year(d) * 100 + Date.Month(d))),
    T = Table.TransformColumnTypes(Table.FromList(Periods, Splitter.SplitByNothing(), {{"period"}}), {{{{"period", Int64.Type}}}})
in
    T''')
    rel = [('requests', 'agency_id', 'area', 'area'), ('late', 'agency_id', 'area', 'area'),
           ('requests', 'period', 'period', 'period'), ('late', 'period', 'period', 'period')]
    return tables, rel


def _measure(m):
    return {"Measure": {"Expression": {"SourceRef": {"Entity": "claims"}}, "Property": m}}


def _column(t, c):
    return {"Column": {"Expression": {"SourceRef": {"Entity": t}}, "Property": c}}


VISUALS = [  # name, visual type, (role, field, queryRef), (x, y, z, width, height)
    ('kpi', 'card', [('Values', _measure('amt'), 'claims.amt')], (0, 0, 0, 1280, 140)),
    ('area', 'clusteredBarChart', [('Category', _column('area', 'area'), 'area.area'),
                                   ('Y', _measure('amt'), 'claims.amt')], (0, 140, 1000, 640, 580)),
    ('trend', 'lineChart', [('Category', _column('period', 'period'), 'period.period'),
                            ('Y', _measure('amt'), 'claims.amt')], (640, 140, 2000, 640, 580)),
]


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
    w(rp / 'definition' / 'pages' / 'pages.json', json.dumps({"$schema": "https://developer.microsoft.com/json-schemas/fabric/item/report/definition/pagesMetadata/1.0.0/schema.json",
                                                              "pageOrder": ["p1"], "activePageName": "p1"}, indent=2))
    w(rp / 'definition' / 'pages' / 'p1' / 'page.json', json.dumps({"$schema": "https://developer.microsoft.com/json-schemas/fabric/item/report/definition/page/2.0.0/schema.json",
                                                                    "name": "p1", "displayName": "Engine only", "displayOption": "FitToPage", "height": 720, "width": 1280}, indent=2))
    if visuals and not is_nyc:      # the I1 dashboard, for draw timing (pbi-desktop-trace)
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
    print(write(sys.argv[1], sys.argv[2])[0])
