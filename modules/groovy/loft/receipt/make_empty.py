# SPDX-License-Identifier: Apache-2.0
# DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
"""The empty studio the prompts start from: receipt/empty/*.csv, made from rows/ by keeping only what a studio is
before anyone has made a song in it. Kept whole: rules, controls, units, panels, findings (how the studio works).
Kept in part: strips (the master only) and params (the song's own dials, loop off). Everything else: header only.

    python3 modules/groovy/loft/receipt/make_empty.py
"""
import csv, glob, os
HERE = os.path.dirname(os.path.abspath(__file__))
SRC, OUT = os.path.join(os.path.dirname(HERE), 'rows'), os.path.join(HERE, 'empty')
WHOLE = {'rules', 'controls', 'units', 'panels', 'findings', 'balls'}
os.makedirs(OUT, exist_ok=True)
for path in sorted(glob.glob(os.path.join(SRC, '*.csv'))):
    name = os.path.basename(path)[:-4]
    rows = list(csv.reader(open(path, newline='', encoding='utf-8')))
    head, body = rows[0], rows[1:]
    if name == 'strips':
        body = [r for r in body if r[head.index('kind')] == 'master']
    elif name == 'params':
        body = [r for r in body if r[0] == 'song']
        for r in body:
            if r[1] == 'loop':
                r[2] = '0'
            if r[1] == 'loop_from':
                r[2] = '1'
            if r[1] == 'loop_to':
                r[2] = '4'
    elif name == 'panels':
        body = [r for r in body if r[0] != 'balls']   # the Balls panel is asked for later, by a prompt
    elif name not in WHOLE:
        body = []
    with open(os.path.join(OUT, name + '.csv'), 'w', newline='', encoding='utf-8') as f:
        csv.writer(f, lineterminator='\n').writerows([head] + body)
    print('  %-12s %d rows' % (name, len(body)))
