# SPDX-License-Identifier: Apache-2.0
"""tableau-desktop-log: Tableau Desktop opening a saved workbook, timed from Tableau's own log.

Writes a workbook (.twb) whose dashboard has the I1 sheets (KPI, total by area, trend by month)
over a row-grain Hyper extract: claims LEFT JOIN k (the approved county spans, a plain filtered copy
of `tall`, as the Power BI model keeps) on robot and service day in [valid_from, valid_to), with
area = IFNULL(county, -1). That is hyper_moves.py's roll for the paid amount, built from Tableau's own
join, because Tableau stops for a click before running Custom SQL from a file and Hyper's views are
switched off. Launches tableau.exe on it from the command line (no clicks), reads
My Tableau Repository/Logs/log.txt, and times from `load-workbook` to the last sheet or dashboard
layout once Tableau goes quiet. This includes Tableau's own layout and drawing of every sheet,
which the -engine rows leave out. Moves after opening need clicks (P55), so only I1 is timed.

Agreement: Tableau's log gives each query's result size, not its values. The rows from each
sheet's query are checked against the I1 answer that agreed with DuckDB (1 KPI row, one row per
area, one per month); the same roll in tableau-hyper-engine agreed with DuckDB value for value.
The extract holds claims, mm and tall as hyper_build.py makes them, plus (in the same container)
`CREATE TABLE k AS SELECT robot, county, valid_from, valid_to FROM tall WHERE attr = 0 AND approved = 1
AND held = 0 AND county >= 0`).

Usage: python tableau_desktop.py EXTRACT.hyper I1_CAPTURE.json OUT.json [--reps 5]
"""
import argparse
import json
import os
import statistics
import subprocess
import time
import uuid
from datetime import datetime
from pathlib import Path
from xml.sax.saxutils import escape

TABLEAU = Path(r'C:\Program Files\Tableau\Tableau 2026.3\bin\tableau.exe')
LOG = Path(os.environ['USERPROFILE']) / 'Documents' / 'My Tableau Repository' / 'Logs' / 'log.txt'
K = ("SELECT robot, county, valid_from, valid_to FROM tall "
     "WHERE attr = 0 AND approved = 1 AND held = 0 AND county >= 0")
ROLL = (f"SELECT coalesce(c.month, m.month) AS period, coalesce(c.county, m.county) AS area, "
        f"coalesce(c.paid, 0) AS amount, coalesce(m.mms, 0) AS extra FROM "
        f"(SELECT cl.month, coalesce(k.county, -1) AS county, sum(cl.paid_cents) AS paid FROM claims cl "
        f"LEFT JOIN ({K}) k ON k.robot = cl.robot AND cl.service_day >= k.valid_from AND cl.service_day < k.valid_to "
        f"GROUP BY 1, 2) c FULL JOIN "
        f"(SELECT mm.month, coalesce(k.county, -1) AS county, count(*) AS mms FROM mm "
        f"LEFT JOIN ({K}) k ON k.robot = mm.robot AND mm.month_day >= k.valid_from AND mm.month_day < k.valid_to "
        f"GROUP BY 1, 2) m ON c.month = m.month AND c.county = m.county")
DS = 'federated.0b1a00000000000000000000000a'
HC = 'hyper.0b1a0000000000000000000000b1'
JOIN = (f"<relation join='left' type='join'><clause type='join'><expression op='AND'>"
        "<expression op='='><expression op='[claims].[robot]' /><expression op='[k].[robot]' /></expression>"
        "<expression op='&gt;='><expression op='[claims].[service_day]' /><expression op='[k].[valid_from]' /></expression>"
        "<expression op='&lt;'><expression op='[claims].[service_day]' /><expression op='[k].[valid_to]' /></expression>"
        f"</expression></clause><relation connection='{HC}' name='claims' table='[public].[claims]' type='table' />"
        f"<relation connection='{HC}' name='k' table='[public].[k]' type='table' /></relation>")
LAYOUT = ('end-visual-controller.update-visual-model', 'end-worksheet-widget.do-layout',
          'end-dashboard-widget.do-layout')


def sid(key):
    """Stable id: Tableau rejects a sheet, dashboard or window without one once ids are tracked."""
    return "<simple-id uuid='{%s}' />" % str(uuid.uuid5(uuid.NAMESPACE_URL, 'derpybase/bi/' + key)).upper()


def twb(hyper: Path) -> str:
    f = f'[{DS}]'
    cols = ("<column datatype='integer' name='[month]' role='dimension' type='ordinal' />"
            "<column datatype='integer' name='[paid_cents]' role='measure' type='quantitative' />"
            "<column datatype='integer' name='[county]' role='dimension' type='ordinal' />"
            "<column caption='area' datatype='integer' name='[area]' role='dimension' type='ordinal'>"
            "<calculation class='tableau' formula='IFNULL([county], -1)' /></column>")
    inst = {'period': "<column-instance column='[month]' derivation='None' name='[none:month:ok]' pivot='key' type='ordinal' />",
            'area': "<column-instance column='[area]' derivation='None' name='[none:area:ok]' pivot='key' type='ordinal' />",
            'amount': "<column-instance column='[paid_cents]' derivation='Sum' name='[sum:paid_cents:qk]' pivot='key' type='quantitative' />"}
    def sheet(name, mark, rows, colz, deps, text=False):
        enc = f"<encodings><text column='{f}.[sum:paid_cents:qk]' /></encodings>" if text else ''
        return (f"<worksheet name='{name}'><table><view><datasources><datasource caption='roll' name='{DS}' /></datasources>"
                f"<datasource-dependencies datasource='{DS}'>{cols}{''.join(inst[d] for d in deps)}</datasource-dependencies>"
                f"<aggregation value='true' /></view><style /><panes><pane selection-relaxation-option='selection-relaxation-allow'>"
                f"<view><breakdown value='auto' /></view><mark class='{mark}' />{enc}</pane></panes>"
                + (f"<rows>{rows}</rows>" if rows else "<rows />") + (f"<cols>{colz}</cols>" if colz else "<cols />") + f"</table>{sid(name)}</worksheet>")

    sheets = [sheet('KPI', 'Text', '', '', ['amount'], text=True),
              sheet('Area', 'Bar', f'{f}.[none:area:ok]', f'{f}.[sum:paid_cents:qk]', ['area', 'amount']),
              sheet('Trend', 'Line', f'{f}.[sum:paid_cents:qk]', f'{f}.[none:month:ok]', ['period', 'amount'])]
    zones = ("<zone h='100000' id='1' type-v2='layout-basic' w='100000' x='0' y='0'>"
             "<zone h='20000' id='2' name='KPI' w='100000' x='0' y='0' />"
             "<zone h='80000' id='3' name='Area' w='50000' x='0' y='20000' />"
             "<zone h='80000' id='4' name='Trend' w='50000' x='50000' y='20000' /></zone>")
    return ("<?xml version='1.0' encoding='utf-8' ?>\n"
            "<workbook original-version='18.1' source-build='2025.1.10 (20251.25.1121.1650)' source-platform='win' "
            "version='18.1' xmlns:user='http://www.tableausoftware.com/xml/user'>\n"
            "<document-format-change-manifest><SheetIdentifierTracking /><WindowsPersistSimpleIdentifiers />"
            "</document-format-change-manifest>\n<datasources>"
            f"<datasource inline='true' version='18.1' caption='roll' name='{DS}'><connection class='federated'>"
            f"<named-connections><named-connection caption='bi' name='{HC}'>"
            f"<connection authentication='auth-none' class='hyper' dbname='{escape(hyper.as_posix())}' "
            "default-settings='yes' schema='public' server='' sslmode='' username='' /></named-connection></named-connections>"
            + JOIN +
            f"</connection><aliases enabled='yes' />{cols}</datasource></datasources>\n"
            f"<worksheets>{''.join(sheets)}</worksheets>\n"
            "<dashboards><dashboard name='BI'><style /><size maxheight='900' maxwidth='1500' minheight='900' minwidth='1500' />"
            f"<zones>{zones}</zones>{sid('dash')}</dashboard></dashboards>\n"
            "<windows source-height='30'>"
            + ''.join(f"<window class='worksheet' hidden='true' name='{n}'><cards /><viewpoint><zoom type='entire-view' /></viewpoint>"
                      f"{sid('w' + n)}</window>" for n in ('KPI', 'Area', 'Trend'))
            + "<window class='dashboard' maximized='true' name='BI'><viewpoints>"
            + ''.join(f"<viewpoint name='{n}'><zoom type='entire-view' /></viewpoint>" for n in ('KPI', 'Area', 'Trend'))
            + f"</viewpoints><active id='-1' />{sid('wdash')}</window></windows>\n"
            "</workbook>\n")


def ts(e):
    return datetime.fromisoformat(e['ts']).timestamp()


def read_log(pid):
    out = []
    try:
        for line in LOG.read_text(encoding='utf8', errors='replace').splitlines():
            try:
                e = json.loads(line)
            except ValueError:
                continue
            if e.get('pid') == pid:
                out.append(e)
    except OSError:
        pass
    return out


def one_open(book: Path, quiet_s=8.0, limit_s=900.0):
    p = subprocess.Popen([str(TABLEAU), str(book)])
    t0 = time.time()
    try:
        while time.time() - t0 < limit_s:
            time.sleep(1)
            ev = read_log(p.pid)
            load = next((e for e in ev if e['k'] == 'load-workbook'), None)
            lay = [e for e in ev if e['k'] in LAYOUT]
            sizes = [e['v']['num-rows'] for e in ev if e['k'] == 'qp-query-result-size']
            errors = [e for e in ev if e.get('sev') == 'error']
            if load and lay and len(sizes) >= 3 and time.time() - max(ts(e) for e in lay) > quiet_s:
                start = next(e for e in ev if e['k'] == 'startup-info')
                last = max(ts(e) for e in lay)
                return dict(ms=round((last - ts(load)) * 1000, 1), launch_ms=round((last - ts(start)) * 1000, 1),
                            result_rows=sizes, errors=[str(e.get('v'))[:200] for e in errors][:5],
                            version=start['v'].get('tableau-version'))
        return dict(ms=None, error=f'not settled in {limit_s:.0f} s')
    finally:
        subprocess.run(['taskkill', '/T', '/F', '/PID', str(p.pid)], capture_output=True)
        time.sleep(5)


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('hyper', type=Path)
    ap.add_argument('i1', type=Path, help='an I1 capture that agreed with DuckDB (tableau-hyper-engine)')
    ap.add_argument('out', type=Path)
    ap.add_argument('--reps', type=int, default=5)
    a = ap.parse_args()
    cap = json.loads(a.i1.read_text(encoding='utf8'))
    ans = cap['runs'][0]['answer']
    want = sorted([1, len(ans['area']), len(ans['trend'])])
    book = a.hyper.with_suffix('.twb')
    book.write_text(twb(a.hyper.resolve()), encoding='utf8')
    runs = []
    for _ in range(a.reps):
        r = one_open(book)
        r['agree_shape'] = sorted(r.get('result_rows', [])[:3]) == want if r.get('ms') is not None else False
        runs.append(r)
        print(json.dumps(r), flush=True)
        if r.get('ms') is None:
            break
    ok = [r['ms'] for r in runs if r.get('ms') is not None]
    a.out.write_text(json.dumps(dict(dataset=cap['dataset'], scale=cap['scale'], move='I1', engine='tableau-desktop-log',
                                     want_rows=want, runs=runs,
                                     median_ms=statistics.median(ok) if ok else None, best_ms=min(ok) if ok else None)),
                     encoding='utf8')


if __name__ == '__main__':
    main()
