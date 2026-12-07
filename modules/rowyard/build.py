# SPDX-License-Identifier: Apache-2.0
# DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
"""Rowyard: build the one-file page from the rows.

    python3 modules/rowyard/build.py            -> modules/rowyard/rowyard.html

Reads rows/*.csv (levels, tiles, source_rows, orders, dictionary, machines, verbs, values, solutions), checks them and
stops at the first problem, naming it. Then writes rowyard.html with everything inside it: the rows, the engine
(core.js), the page script and the style. The page opens from disk.

ROWYARD_ROWS and ROWYARD_OUT (environment) point the build at another rows folder or output file; the test uses them
to check that bad rows are refused.
"""
import csv, json, os, re, sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROWS = os.environ.get('ROWYARD_ROWS') or os.path.join(HERE, 'rows')
OUT = os.environ.get('ROWYARD_OUT') or os.path.join(HERE, 'rowyard.html')

COLS = {
    'levels': ['level', 'n', 'title', 'brief', 'hint', 'w', 'h', 'tools', 'deliveries'],
    'tiles': ['level', 'x', 'y', 'kind', 'dir', 'name'],
    'source_rows': ['level', 'source', 'delivery', 'row', 'attr', 'value'],
    'orders': ['level', 'delivery', 'row', 'attr', 'value'],
    'dictionary': ['level', 'attr', 'value'],
    'machines': ['kind', 'title', 'glyph', 'placed', 'sentence', 'about'],
    'verbs': ['kind', 'slot', 'word', 'means'],
    'values': ['attr', 'value', 'swatch'],
    'solutions': ['level', 'n', 'act', 'x', 'y', 'kind', 'dir', 'key', 'value'],
}
DIRS = {'E': (1, 0), 'S': (0, 1), 'W': (-1, 0), 'N': (0, -1)}
FIXED = {'dock', 'gate', 'store'}
# the closed set of meanings the engine knows; the words that carry them are rows (verbs.csv)
MEANS = {('sieve', 'mode'): {'drop', 'keep'}, ('sieve', 'test'): {'eq', 'ne'}, ('joiner', 'emit'): {'all', 'first'},
         ('joiner', 'miss'): {'drop', 'blank'}, ('picker', 'pick'): {'max', 'min'}, ('gate', 'miss'): {'hold', 'refuse'}}
OPEN_SLOTS = {'col', 'col2', 'val', 'to'}
ACTS = {'place', 'remove', 'turn', 'set', 'define', 'retire'}


def stop(table, n, why):
    sys.exit('rowyard build stopped at %s.csv%s: %s' % (table, ' row %d' % n if n else '', why))


def read(name):
    path = os.path.join(ROWS, name + '.csv')
    if not os.path.exists(path):
        stop(name, 0, 'the file is missing')
    with open(path, newline='', encoding='utf-8') as f:
        rows = list(csv.DictReader(f))
        if (rows and list(rows[0].keys()) != COLS[name]) or (not rows):
            with open(path, newline='', encoding='utf-8') as g:
                head = next(csv.reader(g), [])
            if head != COLS[name]:
                stop(name, 0, 'its columns must be ' + ','.join(COLS[name]))
    return rows


def whole(table, n, row, col, low, high):
    v = row[col]
    if not re.fullmatch(r'\d+', v or '') or not low <= int(v) <= high:
        stop(table, n, '%s must be a whole number from %d to %d, not "%s"' % (col, low, high, v))
    return int(v)


def check(T):
    kinds = {}
    for n, m in enumerate(T['machines'], 1):
        if m['kind'] in kinds:
            stop('machines', n, 'the kind %s is listed twice' % m['kind'])
        if m['placed'] not in ('yes', 'no'):
            stop('machines', n, 'placed must be yes or no')
        if (m['placed'] == 'no') != (m['kind'] in FIXED):
            stop('machines', n, 'only dock, gate and store are fixed; %s has placed=%s' % (m['kind'], m['placed']))
        kinds[m['kind']] = re.findall(r'\{(\w+)\}', m['sentence'])
    for k in FIXED | {'belt'}:
        if k not in kinds:
            stop('machines', 0, 'there is no %s row' % k)
    worded = {}
    for n, v in enumerate(T['verbs'], 1):
        if v['kind'] not in kinds:
            stop('verbs', n, 'no machine is called %s' % v['kind'])
        if v['slot'] not in kinds[v['kind']]:
            stop('verbs', n, 'the %s sentence has no {%s}' % (v['kind'], v['slot']))
        if v['means'] not in MEANS.get((v['kind'], v['slot']), set()):
            stop('verbs', n, 'the engine has no meaning "%s" for %s {%s}' % (v['means'], v['kind'], v['slot']))
        if not v['word'].strip():
            stop('verbs', n, 'the word is empty')
        worded.setdefault((v['kind'], v['slot']), []).append(v['word'])
    for n, m in enumerate(T['machines'], 1):
        for slot in kinds[m['kind']]:
            if (m['kind'], slot) not in worded and slot not in OPEN_SLOTS:
                stop('machines', n, 'the sentence has {%s} but verbs.csv gives it no words' % slot)
    for (kind, slot), need in MEANS.items():
        if kind in kinds and slot in kinds[kind] and len(worded.get((kind, slot), [])) < 2:
            stop('verbs', 0, '%s {%s} needs at least two words to choose between' % (kind, slot))

    levels = {}
    for n, l in enumerate(T['levels'], 1):
        if l['level'] in levels:
            stop('levels', n, 'the level %s is listed twice' % l['level'])
        l['_w'], l['_h'] = whole('levels', n, l, 'w', 3, 16), whole('levels', n, l, 'h', 3, 12)
        l['_d'] = whole('levels', n, l, 'deliveries', 1, 9)
        whole('levels', n, l, 'n', 1, 999)
        for t in l['tools'].split('|'):
            if t not in kinds or t in FIXED:
                stop('levels', n, 'the tool "%s" is not a machine a player can place' % t)
        if not l['title'].strip() or not l['brief'].strip():
            stop('levels', n, 'a level needs a title and a brief')
        levels[l['level']] = l
        l['_tiles'], l['_docks'], l['_dict'] = {}, set(), {}
    for n, t in enumerate(T['tiles'], 1):
        l = levels.get(t['level']) or stop('tiles', n, 'no level is called %s' % t['level'])
        x, y = whole('tiles', n, t, 'x', 0, l['_w'] - 1), whole('tiles', n, t, 'y', 0, l['_h'] - 1)
        if t['kind'] not in FIXED:
            stop('tiles', n, 'a fixed tile is a dock, a gate or a store, not "%s"' % t['kind'])
        if t['dir'] not in DIRS:
            stop('tiles', n, 'dir must be one of E, S, W, N')
        if (x, y) in l['_tiles']:
            stop('tiles', n, 'two tiles share the square %d,%d' % (x, y))
        if t['kind'] == 'dock':
            if not t['name']:
                stop('tiles', n, 'a dock needs the name of its source table')
            l['_docks'].add(t['name'])
        l['_tiles'][(x, y)] = t
    for n, l in enumerate(T['levels'], 1):
        ks = [t['kind'] for t in l['_tiles'].values()]
        if ks.count('store') != 1 or ks.count('gate') != 1 or 'dock' not in ks:
            stop('levels', n, 'the level %s needs one store, one gate and at least one dock' % l['level'])
        (gx, gy), g = next(((p, t) for p, t in l['_tiles'].items() if t['kind'] == 'gate'))
        d = DIRS[g['dir']]
        if l['_tiles'].get((gx + d[0], gy + d[1]), {}).get('kind') != 'store':
            stop('levels', n, 'in %s the gate must open onto the store: it is the only door' % l['level'])
    for n, d in enumerate(T['dictionary'], 1):
        l = levels.get(d['level']) or stop('dictionary', n, 'no level is called %s' % d['level'])
        if not d['attr'] or not d['value']:
            stop('dictionary', n, 'a dictionary row needs a column and a word (or * for any word)')
        l['_dict'].setdefault(d['attr'], set()).add(d['value'])
    seen = set()
    for n, s in enumerate(T['source_rows'], 1):
        l = levels.get(s['level']) or stop('source_rows', n, 'no level is called %s' % s['level'])
        if s['source'] not in l['_docks']:
            stop('source_rows', n, 'level %s has no dock for the table "%s"' % (s['level'], s['source']))
        whole('source_rows', n, s, 'delivery', 1, l['_d'])
        seen.add((s['level'], s['source']))
    for l in levels.values():
        for dock in l['_docks']:
            if (l['level'], dock) not in seen:
                stop('source_rows', 0, 'the dock "%s" in level %s has no rows to unload' % (dock, l['level']))
    for n, o in enumerate(T['orders'], 1):
        l = levels.get(o['level']) or stop('orders', n, 'no level is called %s' % o['level'])
        if o['delivery'] != '':
            whole('orders', n, o, 'delivery', 1, l['_d'])
        words = l['_dict'].get(o['attr'])
        if words is None:
            stop('orders', n, 'the order asks for the column "%s", which the level\'s dictionary never defines, so the gate could not admit it' % o['attr'])
    for l in levels.values():
        for d in range(1, l['_d'] + 1):
            if not any(o['level'] == l['level'] and o['delivery'] in ('', str(d)) for o in T['orders']):
                stop('orders', 0, 'level %s has no order for delivery %d' % (l['level'], d))
    for n, v in enumerate(T['values'], 1):
        if not re.fullmatch(r'#[0-9a-fA-F]{6}', v['swatch']):
            stop('values', n, 'swatch must be a colour like #3a78d6')
    for n, s in enumerate(T['solutions'], 1):
        l = levels.get(s['level']) or stop('solutions', n, 'no level is called %s' % s['level'])
        if s['act'] not in ACTS:
            stop('solutions', n, 'act must be one of ' + ', '.join(sorted(ACTS)))
        if s['act'] == 'place' and s['kind'] not in l['tools'].split('|'):
            stop('solutions', n, 'the answer places a %s, which level %s does not offer' % (s['kind'], s['level']))


def main():
    T = {name: read(name) for name in COLS}
    check(T)
    for l in T['levels']:
        for k in [k for k in l if k.startswith('_')]:
            del l[k]
    page = open(os.path.join(HERE, 'page.html'), encoding='utf-8').read()
    shipped = {k: v for k, v in T.items() if k != 'solutions'}  # the answers stay out of the page
    parts = {'/*ROWYARD_CSS*/': open(os.path.join(HERE, 'rowyard.css'), encoding='utf-8').read(),
             '/*ROWYARD_CORE*/': open(os.path.join(HERE, 'core.js'), encoding='utf-8').read(),
             '/*ROWYARD_JS*/': open(os.path.join(HERE, 'rowyard.js'), encoding='utf-8').read(),
             '/*ROWYARD_ROWS*/': json.dumps(shipped, ensure_ascii=False, separators=(',', ':')).replace('</', '<\\/')}
    for mark, text in parts.items():
        if page.count(mark) != 1:
            sys.exit('rowyard build stopped: page.html must hold %s exactly once' % mark)
        page = page.replace(mark, text)
    with open(OUT, 'w', encoding='utf-8', newline='\n') as f:
        f.write(page)
    print('rowyard: %d levels, %d machines, %d words; wrote %s (%d KB)' % (len(T['levels']), len(T['machines']), len(T['verbs']), os.path.relpath(OUT), len(page.encode('utf-8')) // 1024))


if __name__ == '__main__':
    main()
