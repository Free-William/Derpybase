# SPDX-License-Identifier: Apache-2.0
# DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
"""Loom: build the one-file page from the rows.

    python3 modules/loom/build.py            -> modules/loom/loom.html

Reads rows/*.csv (yarns, drafts, warp, tieup, treadling, checks), runs every row of checks.csv over them and stops if
any check with severity "hold" finds a problem, then writes loom.html with the rows, Studio's feel layer
(semantic-layer/ux/feel, unchanged) and Loom's own gate, script and style inside it.

The checks here are the same five kinds gate.js reads in the page (unique, ref, range, complete, float). The rows
say which table, which columns, against what and what to say; test_page.js runs known-bad rows through both and
checks they agree, so the Python and the browser can't drift apart quietly.

LOOM_ROWS and LOOM_OUT (environment) point the build at another rows folder or output file; the test uses them.
"""
import csv, json, os, re, sys

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(os.path.dirname(HERE))
FEEL = os.path.join(REPO, 'semantic-layer', 'ux', 'feel')
ROWS = os.environ.get('LOOM_ROWS') or os.path.join(HERE, 'rows')
OUT = os.environ.get('LOOM_OUT') or os.path.join(HERE, 'loom.html')

COLS = {
    'yarns': ['yarn', 'name', 'hex'],
    'drafts': ['draft', 'name', 'shafts', 'treadles', 'max_float', 'ends', 'picks', 'about'],
    'warp': ['draft', 'end', 'shaft', 'yarn'],
    'tieup': ['draft', 'shaft', 'treadle'],
    'treadling': ['draft', 'pick', 'treadle', 'yarn'],
    'checks': ['check', 'kind', 'table', 'columns', 'against', 'limit', 'severity', 'message'],
}
INT = re.compile(r'^-?[0-9]+$', re.ASCII)


def num(v):
    v = str(v).strip()
    return int(v) if INT.match(v) else None


def read(name):
    with open(os.path.join(ROWS, name + '.csv'), newline='', encoding='utf-8') as f:
        r = csv.DictReader(f)
        missing = [c for c in COLS[name] if c not in (r.fieldnames or [])]
        if missing:
            raise SystemExit('rows/%s.csv: missing column(s) %s' % (name, ', '.join(missing)))
        return [{c: (row.get(c) or '').strip() for c in COLS[name]} for row in r]


def say(msg, vals):
    return re.sub(r'\{(\w+)\}', lambda m: str(vals[m.group(1)]) if vals.get(m.group(1)) is not None else m.group(0), msg)


def weave(T, draft):
    """The naive join, as gate.js runs it: counts per crossing (0 weft on top, 1 warp on top, 2+ counted again)."""
    d = {r['draft']: r for r in T['drafts']}[draft]
    ends, picks = num(d['ends']), num(d['picks'])
    ties = {}
    for r in T['tieup']:
        if r['draft'] == draft:
            ties[(r['shaft'], r['treadle'])] = ties.get((r['shaft'], r['treadle']), 0) + 1
    cnt = [[0] * ends for _ in range(picks)]
    for w in T['warp']:
        e = num(w['end'])
        if w['draft'] != draft or e is None or not 1 <= e <= ends:
            continue
        for p in T['treadling']:
            k = num(p['pick'])
            if p['draft'] != draft or k is None or not 1 <= k <= picks:
                continue
            cnt[k - 1][e - 1] += ties.get((w['shaft'], p['treadle']), 0)
    return cnt


def floats(cnt, limit):
    out, picks, ends = [], len(cnt), len(cnt[0]) if cnt else 0
    for e in range(ends):
        run = 0
        for k in range(picks + 1):
            if k < picks and cnt[k][e] > 0:
                run += 1
            else:
                if run > limit:
                    out.append(('warp end %d' % (e + 1), run))
                run = 0
    for k in range(picks):
        run = 0
        for e in range(ends + 1):
            if e < ends and cnt[k][e] == 0:
                run += 1
            else:
                if run > limit:
                    out.append(('weft pick %d' % (k + 1), run))
                run = 0
    return out


def problems(T):
    out, D = [], {r['draft']: r for r in T['drafts']}
    for c in T['checks']:
        rows, cs = T.get(c['table'], []), [x for x in c['columns'].split('|') if x]
        push = lambda row, extra=None: out.append((c['check'], c['severity'], say(c['message'], dict(row, **(extra or {})))))
        if c['kind'] == 'unique':
            seen = set()
            for r in rows:
                k = tuple(r[x] for x in cs)
                if k in seen:
                    push(r)
                seen.add(k)
        elif c['kind'] == 'ref':
            t, col = c['against'].split('.')
            ok = {r[col] for r in T.get(t, [])}
            for r in rows:
                for x in cs:
                    if r[x] not in ok:
                        push(r)
        elif c['kind'] == 'range':
            lim = c['against'].split('.')[1]
            for r in rows:
                d = D.get(r['draft'])
                if not d:
                    continue
                mx = num(d[lim])
                for x in cs:
                    v = num(r[x])
                    if v is None or not 1 <= v <= mx:
                        push(r, {'limit': mx})
        elif c['kind'] == 'complete':
            lim, col = c['against'].split('.')[1], cs[0]
            for d in T['drafts']:
                have = {num(r[col]) for r in rows if r['draft'] == d['draft']}
                for i in range(1, num(d[lim]) + 1):
                    if i not in have:
                        push({'draft': d['draft'], col: i})
        elif c['kind'] == 'float':
            lim = c['against'].split('.')[1]
            for d in T['drafts']:
                for thread, run in floats(weave(T, d['draft']), num(d[lim])):
                    push({'draft': d['draft']}, {'thread': thread, 'run': run, 'limit': num(d[lim])})
        else:
            out.append((c['check'], 'hold', 'checks.csv: %s has a kind, %s, that Loom cannot read' % (c['check'], c['kind'])))
    return out


def shape(T):
    """What checks.csv can't say about itself: the drafts' numbers are numbers and yarns are colours."""
    bad = []
    for d in T['drafts']:
        for k in ('shafts', 'treadles', 'max_float', 'ends', 'picks'):
            v = num(d[k])
            if v is None or not 1 <= v <= 256:
                bad.append('drafts %s: %s must be a whole number from 1 to 256' % (d['draft'], k))
    for y in T['yarns']:
        if not re.match(r'^#[0-9a-fA-F]{6}$', y['hex']):
            bad.append('yarn %s: colour %r is not #rrggbb' % (y['yarn'], y['hex']))
    for c in T['checks']:
        if c['severity'] not in ('hold', 'flag'):
            bad.append('check %s: severity must be hold or flag' % c['check'])
        if c['table'] not in COLS and c['table'] != 'cloth':
            bad.append('check %s: table %r is not one of Loom\'s tables' % (c['check'], c['table']))
    return bad


def main():
    T = {t: read(t) for t in COLS}
    bad = shape(T)
    if bad:
        print('Loom: the rows have %d problem(s); nothing was written.' % len(bad))
        for b in bad:
            print('  - ' + b)
        sys.exit(1)
    found = problems(T)
    held = [p for p in found if p[1] == 'hold']
    if held:
        print('Loom: checks.csv holds %d row problem(s); nothing was written.' % len(held))
        for p in held[:40]:
            print('  - [%s] %s' % (p[0], p[2]))
        sys.exit(1)
    feel_rows = {n: list(csv.DictReader(open(os.path.join(FEEL, n + '.csv'), newline='', encoding='utf-8')))
                 for n in ('themes', 'looks', 'sound_packs', 'motion_sets', 'tricks', 'cues', 'surfaces')}
    looks = {}
    for r in feel_rows['looks']:
        looks.setdefault(r['look'], []).append('--%s:%s' % (r['var'], r['value']))
    look_css = '\n'.join('[data-feel-look="%s"]{%s}' % (k, ';'.join(v)) for k, v in looks.items())
    js = lambda o: json.dumps(o, ensure_ascii=False).replace('</', '<\\/')
    safe = lambda s: s.replace('</script', '<\\/script')
    rd = lambda *p: open(os.path.join(*p), encoding='utf-8').read()
    page = rd(HERE, 'page.html')
    parts = {
        '/*FEELCSS*/': rd(FEEL, 'feel.css').replace('/*FEELLOOKS*/', look_css),
        '/*LOOMCSS*/': rd(HERE, 'loom.css'),
        '/*FEELJS*/': 'window.FEEL_ROWS=' + js(feel_rows) + ';\n' + safe(rd(FEEL, 'feel.js')),
        '/*ROWS*/': 'window.LOOM_COLS=' + js(COLS) + ';\nwindow.LOOM_ROWS=' + js(T) + ';',
        '/*GATE*/': safe(rd(HERE, 'gate.js')),
        '/*LOOMJS*/': safe(rd(HERE, 'loom.js')),
    }
    for k, v in parts.items():
        if page.count(k) != 1:
            raise SystemExit('page.html: placeholder %s must appear exactly once' % k)
        page = page.replace(k, v)
    with open(OUT, 'w', encoding='utf-8', newline='\n') as f:
        f.write(page)
    flags = [p for p in found if p[1] == 'flag']
    print('Loom: wrote %s (%d KB) from %s; %d check(s), %d flag(s)' % (
        os.path.relpath(OUT, REPO) if OUT.startswith(REPO) else OUT, len(page) // 1024,
        ', '.join('%d %s' % (len(T[t]), t) for t in COLS), len(T['checks']), len(flags)))


if __name__ == '__main__':
    main()
