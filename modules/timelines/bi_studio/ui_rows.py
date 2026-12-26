# SPDX-License-Identifier: Apache-2.0
"""Turn a desktop move run (tableau_ui_moves.ps1 or pbi_ui_moves.ps1 JSON) into results.csv rows.

One row per move, median and best of the runs, agree = every run showed the DuckDB answer.
The note says how the move was driven and read, and whether the rung is unusable by the ladder's
rules (rows/interactions.csv budgets): a median over 10x the snappy budget or over 30 s, or an
answer that disagrees. Rows are printed as CSV; append them to rows/results.csv.
Usage: python ui_rows.py tableau|pbi SCALE RUN.json [--at 2026-12-23T01:00Z] [--load-ms N] [--extra NOTE]
"""
import argparse
import csv
import datetime
import json
import math
import statistics
import sys
from pathlib import Path

ROWS = Path(__file__).resolve().parent.parent / 'rows'
REPS = 5
ENGINE = {'tableau': 'tableau-desktop-log', 'pbi': 'pbi-desktop-trace'}
HOW = {
    'tableau': {
        'I2': 'click the largest area in Top (filter action to every tile); KPI read by Windows OCR',
        'I3': "click the largest area's bar in Area (highlight action); the value read from Data Guide",
        'I4': "click the I4 month on Trend (filter action); Days' query size from Tableau's log "
              '(n days plus one empty-day bucket from the member-month rows)',
        'I5': "the Measure control's next arrow (amount to swap); KPI read by Windows OCR",
        'I6': "click the area's bar (a posted hover does not raise Tableau's tooltip, which checks the real "
              'cursor); the tooltip with the Trend sheet inside, its value read through UI Automation',
        'I7': "the Day control's back arrow through the as-of days; Held by Windows OCR and AsOf's query size",
        'I8': 'the late file lands on the source, then Data > facts > Extract > Refresh > Yes; each run from '
              "Tableau's fresh extract, reopened; KPI read by Windows OCR",
        'I8a': 'like for like with a late append: the late rows alone, as a file shaped like Tableau\'s own extract, through '
               "Data > facts > Extract > Append Data from File; each run from Tableau's fresh extract, reopened; timed from the "
               "file dialog's Open to the rows-added box (closed at once) plus the redraw after it; KPI read by Windows OCR",
    },
    'pbi': {
        'I2': 'click the largest area in Top (bars largest first, filtering every tile); card read through UI Automation',
        'I3': "click the largest area's bar in Area (cross-filter); card read through UI Automation",
        'I4': "click the I4 month on Trend (filters Days); Days' bars with a value counted and summed",
        'I5': 'pick swap in the measure slicer; card read through UI Automation',
        'I6': "hover (posted mouse moves) the area's bar; Power BI's tooltip rows read through UI Automation",
        'I7': 'pick each of the five as-of days in the day slicer (laid across so all five are on screen); Held card '
              'and every AsOf row in view checked against DuckDB through UI Automation; every step timed',
        'I8': 'the late file lands on the late table\'s source, then Home > Refresh (every table reloads); card '
              'read through UI Automation',
        'I8a': 'like for like with a late append: the late file lands on the late table\'s source, then only that table '
               'reloads (Data pane > late > Refresh > Data); card read through UI Automation',
    },
}


def budgets():
    with (ROWS / 'interactions.csv').open(newline='', encoding='utf8') as f:
        return {r['id']: int(r['snappy_ms']) for r in csv.DictReader(f)}


def rows(tool, scale, doc, at, load_ms=None, extra=''):
    b = budgets()
    out = []
    for m, r in doc['moves'].items():
        runs = r.get('runs', [])
        valid_ms = [x['ms'] for x in runs
                    if isinstance(x.get('ms'), (int, float)) and not isinstance(x.get('ms'), bool)
                    and math.isfinite(x['ms']) and x['ms'] > 0]
        if len(valid_ms) == len(runs) and runs:
            best = min(valid_ms)
            med = statistics.median(valid_ms)
        elif not runs:
            best, med = None, None
        else:
            best = min(valid_ms) if valid_ms else None
            med = statistics.median(valid_ms) if valid_ms else None
        n_ok = sum(1 for x in runs if x.get('agree'))
        agree = (len(runs) == REPS and len(valid_ms) == REPS
                 and n_ok == REPS and bool(r.get('agree', True)))
        move = 'I8' if m == 'I8a' else m      # I8a: I8 like for like (a late append), its own engine name
        why = []
        if len(runs) != REPS:
            why.append(f'incomplete reps ({len(runs)}/{REPS})')
        if med is None:
            why.append('no run showed the answer in time')
        else:
            if len(valid_ms) < len(runs):
                why.append(f'timed out on {len(runs) - len(valid_ms)}/{len(runs)} runs')
            if med > 10 * b[move]:
                why.append(f'median over 10x the {b[move]} ms budget')
            if med > 30000:
                why.append('median over 30 s')
        if not agree and (n_ok < len(runs) or not r.get('agree', True)):
            why.append('an answer disagreed with DuckDB')
        note = (f'gearwell-bonkers source=ui posted window messages, no cursor movement; {HOW[tool][m]}; '
                f'{n_ok}/{len(runs)} runs agree with DuckDB; '
                + ('UNUSABLE: ' + ', '.join(why) if why else 'usable') + (f'; {extra}' if extra else ''))
        if m == 'I7':
            steps = [s for x in runs for s in x.get('steps', [])]
            note += '; per-day step ms ' + ' '.join(f"{s['day']}:{s['ms']}" for s in steps[:10])
        out.append([at, 'beast', scale, move, ENGINE[tool] + ('-late-append' if m == 'I8a' else ''), '', load_ms if load_ms is not None else '',
                    '' if best is None else round(best, 1), '' if med is None else round(med, 1),
                    'yes' if agree else 'no', '', note])
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('tool', choices=ENGINE)
    ap.add_argument('scale')
    ap.add_argument('run')
    ap.add_argument('--at', default=datetime.datetime.now(datetime.timezone.utc).strftime('%Y-%m-%dT%H:%MZ'))
    ap.add_argument('--load-ms', type=float)
    ap.add_argument('--extra', default='')
    a = ap.parse_args()
    doc = json.loads(Path(a.run).read_text(encoding='utf-8-sig'))
    w = csv.writer(sys.stdout, lineterminator='\n')
    for row in rows(a.tool, a.scale, doc, a.at, a.load_ms, a.extra):
        w.writerow(row)


if __name__ == '__main__':
    main()
