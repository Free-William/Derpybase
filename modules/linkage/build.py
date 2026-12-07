# SPDX-License-Identifier: Apache-2.0
# DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
"""Linkage: build the one-file page from the rows.

    python3 modules/linkage/build.py            -> modules/linkage/linkage.html

Reads rows/*.csv (linkages, joints, bars, cranks, points, checks), checks their shape, then runs every row of
checks.csv with gate.js itself (through node), the same solver the page uses, and stops if any check with severity
"hold" finds a problem: a joint that isn't rigid, a machine that locks before the crank comes all the way round.
Then it writes linkage.html with the rows, Studio's feel layer (unchanged) and Linkage's gate, script and style.

LINK_ROWS and LINK_OUT (environment) point the build at another rows folder or output file; the test uses them.
"""
import csv, json, os, re, subprocess, sys

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(os.path.dirname(HERE))
FEEL = os.path.join(REPO, 'semantic-layer', 'ux', 'feel')
ROWS = os.environ.get('LINK_ROWS') or os.path.join(HERE, 'rows')
OUT = os.environ.get('LINK_OUT') or os.path.join(HERE, 'linkage.html')

COLS = {
    'linkages': ['linkage', 'name', 'about', 'trace', 'speed', 'walkers'],
    'joints': ['linkage', 'joint', 'x', 'y', 'kind'],
    'bars': ['linkage', 'a', 'b'],
    'cranks': ['linkage', 'center', 'joint', 'dir'],
    'points': ['linkage', 'joint', 'from', 'to', 't'],
    'checks': ['check', 'kind', 'param', 'severity', 'message'],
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




def shape(T):
    """What the checks can't say about themselves: coordinates are numbers, kinds are kinds."""
    bad = []
    for i, j in enumerate(T['joints']):
        for k in ('x', 'y'):
            try:
                float(j[k])
            except ValueError:
                bad.append('joints row %d: %s %r is not a number' % (i + 2, k, j[k]))
        if j['kind'] not in ('ground', 'crank', 'free', 'point'):
            bad.append('joints row %d: kind must be ground, crank, free or point' % (i + 2))
    for l in T['linkages']:
        if num(l['walkers']) is None or not 0 <= num(l['walkers']) <= 12:
            bad.append('linkage %s: walkers must be a whole number from 0 to 12' % l['linkage'])
    for c in T['checks']:
        if c['severity'] not in ('hold', 'flag'):
            bad.append('check %s: severity must be hold or flag' % c['check'])
    return bad


def problems(T):
    """gate.js itself, through node: the same code the page runs."""
    code = ("const G=require(process.argv[1]);let s='';process.stdin.on('data',d=>s+=d).on('end',()=>"
            "{process.stdout.write(JSON.stringify(G.problems(JSON.parse(s))))})")
    try:
        r = subprocess.run(['node', '-e', code, os.path.join(HERE, 'gate.js')], input=json.dumps(T), capture_output=True,
                           text=True, timeout=60)
    except FileNotFoundError:
        raise SystemExit('Linkage: node is needed to run the checks (gate.js); nothing was written.')
    if r.returncode != 0:
        raise SystemExit('Linkage: gate.js failed: ' + r.stderr[-600:])
    return [(p['check'], p['severity'], p['text']) for p in json.loads(r.stdout)]


def main():
    T = {t: read(t) for t in COLS}
    bad = shape(T)
    if bad:
        print('Linkage: the rows have %d problem(s); nothing was written.' % len(bad))
        for b in bad:
            print('  - ' + b)
        sys.exit(1)
    found = problems(T)
    held = [p for p in found if p[1] == 'hold']
    if held:
        print('Linkage: checks.csv holds %d problem(s); nothing was written.' % len(held))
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
        '/*LINKCSS*/': rd(HERE, 'linkage.css'),
        '/*FEELJS*/': 'window.FEEL_ROWS=' + js(feel_rows) + ';\n' + safe(rd(FEEL, 'feel.js')),
        '/*ROWS*/': 'window.LINK_COLS=' + js(COLS) + ';\nwindow.LINK_ROWS=' + js(T) + ';',
        '/*GATE*/': safe(rd(HERE, 'gate.js')),
        '/*LINKJS*/': safe(rd(HERE, 'linkage.js')),
    }
    for k, v in parts.items():
        if page.count(k) != 1:
            raise SystemExit('page.html: placeholder %s must appear exactly once' % k)
        page = page.replace(k, v)
    with open(OUT, 'w', encoding='utf-8', newline='\n') as f:
        f.write(page)
    flags = [p for p in found if p[1] == 'flag']
    print('Linkage: wrote %s (%d KB) from %s; %d check(s), %d flag(s)' % (
        os.path.relpath(OUT, REPO) if OUT.startswith(REPO) else OUT, len(page) // 1024,
        ', '.join('%d %s' % (len(T[t]), t) for t in COLS), len(T['checks']), len(flags)))


if __name__ == '__main__':
    main()
