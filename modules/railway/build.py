# SPDX-License-Identifier: Apache-2.0
# DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
"""Railway: build the one-file page from the rows.

    python3 modules/railway/build.py            -> modules/railway/railway.html

Reads rows/*.csv (stations, segments, services, trains, stops, rules, proposals), checks their shape, then runs every
row of rules.csv over the timetable with gate.js itself (through node), the same file the page uses, and stops if any
rule with severity "hold" finds a problem. Then it writes railway.html with the rows, Studio's feel layer
(semantic-layer/ux/feel, unchanged) and Railway's gate, script and style inside it.

RAIL_ROWS and RAIL_OUT (environment) point the build at another rows folder or output file; the test uses them.
"""
import csv, json, os, re, subprocess, sys

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(os.path.dirname(HERE))
FEEL = os.path.join(REPO, 'semantic-layer', 'ux', 'feel')
ROWS = os.environ.get('RAIL_ROWS') or os.path.join(HERE, 'rows')
OUT = os.environ.get('RAIL_OUT') or os.path.join(HERE, 'railway.html')

COLS = {
    'stations': ['station', 'name', 'km', 'platforms'],
    'segments': ['from', 'to', 'tracks'],
    'services': ['service', 'name', 'max_kmh', 'color', 'carries_people'],
    'trains': ['train', 'name', 'service', 'direction'],
    'stops': ['train', 'seq', 'station', 'arrive', 'depart', 'stops'],
    'rules': ['rule', 'kind', 'param', 'severity', 'message'],
    'proposals': ['batch', 'label', 'train', 'seq', 'field', 'minutes'],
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


HHMM = re.compile(r'^([01][0-9]|2[0-3]):[0-5][0-9]$', re.ASCII)


def shape(T):
    """What the rules can't say about themselves: numbers are numbers, times are times, colours are colours."""
    bad = []
    for s in T['stations']:
        if num(s['platforms']) is None or num(s['platforms']) < 1:
            bad.append('station %s: platforms must be a whole number from 1' % s['station'])
        try:
            float(s['km'])
        except ValueError:
            bad.append('station %s: km %r is not a number' % (s['station'], s['km']))
    for s in T['segments']:
        if s['tracks'] not in ('1', '2'):
            bad.append('segment %s-%s: tracks must be 1 or 2' % (s['from'], s['to']))
    for s in T['services']:
        if not re.match(r'^#[0-9a-fA-F]{6}$', s['color']):
            bad.append('service %s: colour %r is not #rrggbb' % (s['service'], s['color']))
        if num(s['max_kmh']) is None or num(s['max_kmh']) < 1:
            bad.append('service %s: max_kmh must be a whole number' % s['service'])
    for t in T['trains']:
        if t['direction'] not in ('down', 'up'):
            bad.append('train %s: direction must be down or up' % t['train'])
    for i, s in enumerate(T['stops']):
        for k in ('arrive', 'depart'):
            if not HHMM.match(s[k]):
                bad.append('stops row %d: %s %r is not a time like 07:05' % (i + 2, k, s[k]))
        if s['stops'] not in ('0', '1'):
            bad.append('stops row %d: stops must be 1 (calls) or 0 (passes)' % (i + 2))
    for r in T['rules']:
        if r['severity'] not in ('hold', 'flag'):
            bad.append('rule %s: severity must be hold or flag' % r['rule'])
    for p in T['proposals']:
        if p['field'] not in ('arrive', 'depart') or num(p['minutes']) is None:
            bad.append('proposal %s: field must be arrive or depart, minutes a whole number' % p['batch'])
    return bad


def problems(T):
    """gate.js itself, through node: the same code the page runs."""
    code = ("const G=require(process.argv[1]);let s='';process.stdin.on('data',d=>s+=d).on('end',()=>"
            "{process.stdout.write(JSON.stringify(G.problems(JSON.parse(s))))})")
    try:
        r = subprocess.run(['node', '-e', code, os.path.join(HERE, 'gate.js')], input=json.dumps(T), capture_output=True,
                           text=True, timeout=60)
    except FileNotFoundError:
        raise SystemExit('Railway: node is needed to run the rules (gate.js); nothing was written.')
    if r.returncode != 0:
        raise SystemExit('Railway: gate.js failed: ' + r.stderr[-600:])
    return [(p['rule'], p['severity'], p['text']) for p in json.loads(r.stdout)]


def main():
    T = {t: read(t) for t in COLS}
    bad = shape(T)
    if bad:
        print('Railway: the rows have %d problem(s); nothing was written.' % len(bad))
        for b in bad:
            print('  - ' + b)
        sys.exit(1)
    found = problems(T)
    held = [p for p in found if p[1] == 'hold']
    if held:
        print('Railway: rules.csv holds %d timetable problem(s); nothing was written.' % len(held))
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
        '/*RAILCSS*/': rd(HERE, 'railway.css'),
        '/*FEELJS*/': 'window.FEEL_ROWS=' + js(feel_rows) + ';\n' + safe(rd(FEEL, 'feel.js')),
        '/*ROWS*/': 'window.RAIL_COLS=' + js(COLS) + ';\nwindow.RAIL_ROWS=' + js(T) + ';',
        '/*GATE*/': safe(rd(HERE, 'gate.js')),
        '/*RAILJS*/': safe(rd(HERE, 'railway.js')),
    }
    for k, v in parts.items():
        if page.count(k) != 1:
            raise SystemExit('page.html: placeholder %s must appear exactly once' % k)
        page = page.replace(k, v)
    with open(OUT, 'w', encoding='utf-8', newline='\n') as f:
        f.write(page)
    flags = [p for p in found if p[1] == 'flag']
    print('Railway: wrote %s (%d KB) from %s; %d check(s), %d flag(s)' % (
        os.path.relpath(OUT, REPO) if OUT.startswith(REPO) else OUT, len(page) // 1024,
        ', '.join('%d %s' % (len(T[t]), t) for t in COLS), len(T['rules']), len(flags)))


if __name__ == '__main__':
    main()
