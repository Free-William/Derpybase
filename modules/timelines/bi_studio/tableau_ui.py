# SPDX-License-Identifier: Apache-2.0
"""Tableau Desktop workbook for all eight moves (tableau-desktop-log), over tableau_desktop_extract.py --ui.

Dashboard BI, every tile over the extract's `facts` (claims with their area, plus member months)
or `spans` (tall's attr-0 rows):
  KPI (text), Area (bars by area), Trend (line by month), Top (top 10 areas, a table),
  Days (bars by service day, empty until a month is picked), AsOf (robots per county and approval
  on the chosen day) and Held (held robots that day), with two parameter controls: Measure
  (amount or swap) and Day (a slider over hyper_moves.py's five as-of days).
  I2  click area 45 in Top: a filter action filters every facts tile to it.
  I3  click area 45's bar in Area: a highlight action highlights it in every facts tile.
  I4  click month 39 on Trend: a filter action fills Days with that month's service days (drill).
  I5  pick "swap" in Measure: every facts tile shows paid / member months.
  I6  hover area 45's bar: the tooltip holds the Trend sheet filtered to that area, and its value.
  I7  step the Day slider: AsOf and Held recount, latest approved-first span per robot (FIXED).
  I8  the late file lands (the after extract replaces the file), then Data > Refresh (F5).
Usage: python tableau_ui.py EXTRACT.hyper OUT.twb [SPANS_COPY.hyper]
  (spans read from their own copy of the extract, so the facts file is free for the late file to land on
  once Tableau has its own extract of facts: Data > facts > Extract Data, through its dialogs)
"""
import os
import sys
import uuid
from pathlib import Path
from xml.sax.saxutils import escape, quoteattr

DS = 'federated.0b1a00000000000000000000000c'
DS2 = 'federated.0b1a00000000000000000000000d'
HC = 'hyper.0b1a0000000000000000000000c1'
HC2 = 'hyper.0b1a0000000000000000000000d1'
OFF = set(os.environ.get('TWB_OFF', '').split(','))   # bisection aid: parts to leave out
DAYS = list(range(19523 - 4 * 14, 19524, 14))
SHEETS = ('KPI', 'Area', 'Trend', 'Top', 'Days', 'AsOf', 'Held')


def sid(key):
    return "<simple-id uuid='{%s}' />" % str(uuid.uuid5(uuid.NAMESPACE_URL, 'derpybase/bi-ui/' + key)).upper()


def a(s):
    return quoteattr(s)


P1, P2 = '[Parameters].[Parameter 1]', '[Parameters].[Parameter 2]'
PARAMS = ("<datasource hasconnection='false' inline='true' name='Parameters' version='18.1'><aliases enabled='yes' />"
          "<column caption='Measure' datatype='string' name='[Parameter 1]' param-domain-type='list' role='measure' type='nominal' value='&quot;amount&quot;'>"
          "<calculation class='tableau' formula='&quot;amount&quot;' />"
          "<members><member value='&quot;amount&quot;' /><member value='&quot;swap&quot;' /></members></column>"
          f"<column caption='Day' datatype='integer' name='[Parameter 2]' param-domain-type='list' role='measure' type='quantitative' value='{DAYS[-1]}'>"
          f"<calculation class='tableau' formula='{DAYS[-1]}' /><members>"
          + ''.join(f"<member value='{d}' />" for d in DAYS) + "</members></column></datasource>")
PCOLS = ("<column caption='Measure' datatype='string' name='[Parameter 1]' param-domain-type='list' role='measure' type='nominal' value='&quot;amount&quot;'>"
         "<calculation class='tableau' formula='&quot;amount&quot;' /></column>"
         f"<column caption='Day' datatype='integer' name='[Parameter 2]' param-domain-type='list' role='measure' type='quantitative' value='{DAYS[-1]}'>"
         f"<calculation class='tableau' formula='{DAYS[-1]}' /></column>")

VALUE = ("IF [Parameters].[Parameter 1] = 'swap' THEN ROUND(SUM([paid_cents]) / SUM([mms]), 6) "
         "ELSE FLOAT(SUM([paid_cents])) END")
if 'pcalc' in OFF:
    VALUE = 'FLOAT(SUM([paid_cents]))'
if 'params' in OFF:
    VALUE, PCOLS = 'FLOAT(SUM([paid_cents]))', ''
SHEET_PCOLS = ''   # Tableau refuses the workbook when sheets list the Parameters columns themselves
COLS1 = ("<column datatype='integer' name='[month]' role='dimension' type='ordinal' />"
         "<column datatype='integer' name='[service_day]' role='dimension' type='ordinal' />"
         "<column datatype='integer' name='[area]' role='dimension' type='ordinal' />"
         "<column datatype='integer' name='[paid_cents]' role='measure' type='quantitative' />"
         "<column datatype='integer' name='[mms]' role='measure' type='quantitative' />"
         f"<column caption='value' datatype='real' name='[value]' role='measure' type='quantitative'><calculation class='tableau' formula={a(VALUE)} /></column>")
IN = "[attr0] AND [held] = 0 AND [valid_from] <= [Parameters].[Parameter 2] AND [Parameters].[Parameter 2] < [valid_to]"
COLS2 = ("<column datatype='integer' name='[robot]' role='dimension' type='ordinal' />"
         "<column datatype='integer' name='[county]' role='dimension' type='ordinal' />"
         "<column datatype='integer' name='[approved]' role='dimension' type='ordinal' />"
         "<column datatype='integer' name='[held]' role='dimension' type='ordinal' />"
         "<column datatype='integer' name='[valid_from]' role='dimension' type='ordinal' />"
         "<column datatype='integer' name='[valid_to]' role='dimension' type='ordinal' />"
         "<column datatype='integer' name='[rowno]' role='dimension' type='ordinal' />"
         "<column datatype='integer' name='[sortkey]' role='measure' type='quantitative' />"
         "<column caption='attr0' datatype='boolean' name='[attr0]' role='dimension' type='nominal'><calculation class='tableau' formula='TRUE' /></column>"
         f"<column caption='in' datatype='boolean' name='[in]' role='dimension' type='nominal'><calculation class='tableau' formula={a(IN)} /></column>"
         "<column caption='best' datatype='integer' name='[best]' role='measure' type='quantitative'>"
         f"<calculation class='tableau' formula={a('{FIXED [robot] : MAX(IF [in] THEN [sortkey] END)}')} /></column>"
         "<column caption='chosen' datatype='integer' name='[chosen]' role='measure' type='quantitative'>"
         f"<calculation class='tableau' formula={a('IF [in] AND [sortkey] = [best] THEN 1 ELSE 0 END')} /></column>"
         "<column caption='held_in' datatype='integer' name='[held_in]' role='measure' type='quantitative'>"
         f"<calculation class='tableau' formula={a('IF [held] = 1 AND [valid_from] <= [Parameters].[Parameter 2] AND [Parameters].[Parameter 2] < [valid_to] THEN 1 ELSE 0 END')} /></column>")

I1 = {'month': "<column-instance column='[month]' derivation='None' name='[none:month:ok]' pivot='key' type='ordinal' />",
      'day': "<column-instance column='[service_day]' derivation='None' name='[none:service_day:ok]' pivot='key' type='ordinal' />",
      'area': "<column-instance column='[area]' derivation='None' name='[none:area:ok]' pivot='key' type='ordinal' />",
      'value': "<column-instance column='[value]' derivation='User' name='[usr:value:qk]' pivot='key' type='quantitative' />"}
I2 = {'county': "<column-instance column='[county]' derivation='None' name='[none:county:ok]' pivot='key' type='ordinal' />",
      'approved': "<column-instance column='[approved]' derivation='None' name='[none:approved:ok]' pivot='key' type='ordinal' />",
      'chosen': "<column-instance column='[chosen]' derivation='Sum' name='[sum:chosen:qk]' pivot='key' type='quantitative' />",
      'held_in': "<column-instance column='[held_in]' derivation='Sum' name='[sum:held_in:qk]' pivot='key' type='quantitative' />"}


def sheet(name, ds, mark, rows='', cols='', deps=(), text=None, extra_filters='', slices='', tooltip=''):
    f = f'[{ds}]'
    cols_xml, inst = (COLS1, I1) if ds == DS else (COLS2, I2)
    enc = (f"<encodings><text column='{f}.{text}' /></encodings>" if text else '')
    tip = (f"<customized-tooltip><formatted-text>{tooltip}</formatted-text></customized-tooltip>" if tooltip else '')
    return (f"<worksheet name='{name}'><table><view><datasources>" + ("<datasource name='Parameters' />" if SHEET_PCOLS else '')
            + f"<datasource caption='{'facts' if ds == DS else 'spans'}' name='{ds}' /></datasources>"
            + (f"<datasource-dependencies datasource='Parameters'>{SHEET_PCOLS}</datasource-dependencies>" if SHEET_PCOLS else '')
            + f"<datasource-dependencies datasource='{ds}'>{cols_xml}{''.join(inst[d] for d in deps)}</datasource-dependencies>"
            f"{extra_filters}" + (f"<slices>{slices}</slices>" if slices else '') +
            f"<aggregation value='true' /></view><style /><panes><pane selection-relaxation-option='selection-relaxation-allow'>"
            f"<view><breakdown value='auto' /></view><mark class='{mark}' />{enc}{tip}</pane></panes>"
            + (f"<rows>{rows}</rows>" if rows else "<rows />") + (f"<cols>{cols}</cols>" if cols else "<cols />")
            + f"</table>{sid(name)}</worksheet>")




def twb(hyper: Path, spans: Path = None) -> str:
    spans = spans or hyper
    f, g = f'[{DS}]', f'[{DS2}]'
    top_filter = (f"<filter class='categorical' column='{f}.[none:area:ok]'>"
                  "<groupfilter count='10' end='top' function='end' units='records' user:ui-marker='end' user:ui-top-by-field='true'>"
                  f"<groupfilter direction='DESC' expression='{escape(VALUE)}' function='order' user:ui-marker='order'>"
                  "<groupfilter function='level-members' level='[none:area:ok]' user:ui-enumeration='all' user:ui-marker='enumerate' />"
                  "</groupfilter></groupfilter></filter>")
    chosen_filter = (f"<filter class='quantitative' column='{g}.[sum:chosen:qk]' included-values='in-range'>"
                     "<min>1</min></filter>")
    tip = ("<run>area: </run><run>&lt;" + f"{f}.[none:area:ok]" + "&gt;</run><run>&#10;value: </run><run>&lt;"
           + f"{f}.[usr:value:qk]" + "&gt;</run><run>&#10;</run>"
           "<run>&lt;Sheet name=&quot;Trend&quot; maxwidth=&quot;300&quot; maxheight=&quot;200&quot; filter=&quot;&lt;All Fields&gt;&quot;&gt;</run>")
    if 'topfilter' in OFF:
        top_filter = ''
    if 'chosenfilter' in OFF:
        chosen_filter = ''
    if 'tooltip' in OFF:
        tip = ''
    sheets = [
        sheet('KPI', DS, 'Text', deps=['value'], text='[usr:value:qk]'),
        sheet('Area', DS, 'Bar', rows=f'{f}.[none:area:ok]', cols=f'{f}.[usr:value:qk]', deps=['area', 'value'], tooltip=tip),
        sheet('Trend', DS, 'Line', rows=f'{f}.[usr:value:qk]', cols=f'{f}.[none:month:ok]', deps=['month', 'value']),
        # every area, as bars to click (Tableau refused a generated Top-N filter, so the list is not cut to 10)
        sheet('Top', DS, 'Bar', rows=f'{f}.[none:area:ok]', cols=f'{f}.[usr:value:qk]', deps=['area', 'value']),
        sheet('Days', DS, 'Bar', rows=f'{f}.[usr:value:qk]', cols=f'{f}.[none:service_day:ok]', deps=['day', 'value']),
        sheet('AsOf', DS2, 'Text', rows=f'({g}.[none:county:ok] / {g}.[none:approved:ok])', deps=['county', 'approved', 'chosen'],
              text='[sum:chosen:qk]', extra_filters=chosen_filter, slices=f'<column>{g}.[sum:chosen:qk]</column>'),
        sheet('Held', DS2, 'Text', deps=['held_in'], text='[sum:held_in:qk]'),
    ]
    z = lambda i, name, x, y, w, h: f"<zone h='{h}' id='{i}' name='{name}' w='{w}' x='{x}' y='{y}' />"
    zones = ("<zone h='100000' id='1' type-v2='layout-basic' w='100000' x='0' y='0'>"
             + z(2, 'KPI', 0, 0, 40000, 12000)
             + f"<zone h='12000' id='3' mode='slider' param={a(P1)} type-v2='paramctrl' w='20000' x='40000' y='0' />"
             + f"<zone h='12000' id='4' mode='slider' param={a(P2)} type-v2='paramctrl' w='20000' x='60000' y='0' />"
             + z(5, 'Held', 80000, 0, 20000, 12000)
             + z(6, 'Area', 0, 12000, 34000, 44000) + z(7, 'Trend', 34000, 12000, 33000, 44000) + z(8, 'Top', 67000, 12000, 33000, 44000)
             + z(9, 'Days', 0, 56000, 50000, 44000) + z(10, 'AsOf', 50000, 56000, 50000, 44000) + "</zone>")

    def action(n, caption, src, command, params):
        ps = ''.join(f"<param name='{k}' value={a(v)} />" for k, v in params)
        return (f"<action caption='{caption}' name='[Action{n}]'><activation auto-clear='true' type='on-select' />"
                f"<source dashboard='BI' type='sheet' worksheet='{src}' /><command command='{command}'>{ps}</command></action>")
    actions = ("<actions>"
               + action(1, 'Top filters all', 'Top', 'tsc:tsl-filter', [('exclude', 'AsOf,Held,Days'), ('special-fields', 'all'), ('target', 'BI')])
               + action(2, 'Area highlights all', 'Area', 'tsc:brush', [('exclude', 'AsOf,Held'), ('special-fields', 'all'), ('target', 'BI')])
               + action(3, 'Trend drills to days', 'Trend', 'tsc:tsl-filter',
                        [('clear-option', 'exclude'), ('exclude', 'KPI,Area,Top,AsOf,Held'), ('special-fields', 'all'), ('target', 'BI')])
               + "</actions>")
    if 'actions' in OFF:
        actions = ''
    if 'paramctrl' in OFF:
        zones = '\n'.join(l for l in zones.split('\n'))
        import re
        zones = re.sub(r"<zone [^>]*type-v2='paramctrl' />", '', zones)

    keep = [s for s in os.environ.get('TWB_SHEETS', ','.join(SHEETS)).split(',') if s]
    sheets = [s for s, n in zip(sheets, SHEETS) if n in keep]
    import re
    zones = re.sub(r"<zone h='\d+' id='\d+' name='(\w+)'[^>]*/>", lambda m: m.group(0) if m.group(1) in keep else '', zones)
    shown = [n for n in SHEETS if n in keep]

    def conn(dsname, hc, cap, table, cols, path=hyper):
        return (f"<datasource inline='true' version='18.1' caption='{cap}' name='{dsname}'><connection class='federated'>"
                f"<named-connections><named-connection caption='bi' name='{hc}'>"
                f"<connection authentication='auth-none' class='hyper' dbname='{escape(path.as_posix())}' "
                "default-settings='yes' schema='public' server='' sslmode='' username='' /></named-connection></named-connections>"
                f"<relation connection='{hc}' name='{table}' table='[public].[{table}]' type='table' />"
                f"</connection><aliases enabled='yes' />{cols}</datasource>")
    return ("<?xml version='1.0' encoding='utf-8' ?>\n"
            "<workbook original-version='18.1' source-build='2025.1.10 (20251.25.1121.1650)' source-platform='win' "
            "version='18.1' xmlns:user='http://www.tableausoftware.com/xml/user'>\n"
            "<document-format-change-manifest><SheetIdentifierTracking /><WindowsPersistSimpleIdentifiers />"
            "</document-format-change-manifest>\n<datasources>" + ('' if 'params' in OFF else PARAMS)
            + conn(DS, HC, 'facts', 'facts', COLS1) + ('' if 'ds2' in OFF else conn(DS2, HC2, 'spans', 'spans', COLS2, spans)) + "</datasources>\n"
            + actions + "\n"
            f"<worksheets>{''.join(sheets)}</worksheets>\n"
            "<dashboards><dashboard name='BI'><style /><size maxheight='1000' maxwidth='1800' minheight='1000' minwidth='1800' />"
            f"<zones>{zones}</zones>{sid('dash')}</dashboard></dashboards>\n"
            "<windows source-height='30'>"
            + ''.join(f"<window class='worksheet' hidden='true' name='{n}'><cards /><viewpoint><zoom type='entire-view' /></viewpoint>"
                      f"{sid('w' + n)}</window>" for n in shown)
            + "<window class='dashboard' maximized='true' name='BI'><viewpoints>"
            + ''.join(f"<viewpoint name='{n}'><zoom type='entire-view' /></viewpoint>" for n in shown)
            + f"</viewpoints><active id='-1' />{sid('wdash')}</window></windows>\n"
            "</workbook>\n")


if __name__ == '__main__':
    Path(sys.argv[2]).write_text(twb(Path(sys.argv[1]).resolve(), Path(sys.argv[3]).resolve() if len(sys.argv) > 3 else None),
                                 encoding='utf8')
