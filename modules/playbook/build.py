# SPDX-License-Identifier: Apache-2.0
# DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
"""Playbook: build the one-file page from the rows.

    python3 modules/playbook/build.py            -> modules/playbook/playbook.html

Reads rows/*.csv (pitch, teams, clocks, players, frames, carriers, rules, proposals), checks their shape, then runs
every row of rules.csv over both clocks' frames with gate.js itself (through node), the same file the page uses, and
stops if any rule with severity "hold" finds a problem. Then it writes playbook.html with the rows, Studio's feel layer
(semantic-layer/ux/feel, unchanged) and Playbook's gate, script and style inside it.

PB_ROWS and PB_OUT (environment) point the build at another rows folder or output file; the test uses them.
"""
import csv, json, os, re, subprocess, sys

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(os.path.dirname(HERE))
FEEL = os.path.join(REPO, 'semantic-layer', 'ux', 'feel')
ROWS = os.environ.get('PB_ROWS') or os.path.join(HERE, 'rows')
OUT = os.environ.get('PB_OUT') or os.path.join(HERE, 'playbook.html')

COLS = {
    'pitch': ['key', 'value', 'about'],
    'teams': ['team', 'name', 'color', 'attacks'],
    'clocks': ['clock', 'name', 'recorded_at', 'about'],
    'players': ['player', 'team', 'number', 'role'],
    'frames': ['clock', 'tick', 'player', 'x', 'y'],
    'carriers': ['clock', 'tick', 'carrier'],
    'rules': ['rule', 'kind', 'param', 'severity', 'message'],
    'proposals': ['batch', 'label', 'clock', 'player', 'from_tick', 'to_tick', 'dx', 'dy'],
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


STAMP = re.compile(r'^[0-9]{4}-[0-9]{2}-[0-9]{2}T[0-9]{2}:[0-9]{2}$', re.ASCII)
KEYS = ('length', 'width', 'tick_seconds')


def fnum(v):
    try:
        return float(v)
    except ValueError:
        return None


def shape(T):
    """What the rules can't say about themselves: numbers are numbers, stamps are stamps, colours are colours."""
    bad = []
    pitch = {r['key']: fnum(r['value']) for r in T['pitch']}
    for k in KEYS:
        if not pitch.get(k) or pitch[k] <= 0:
            bad.append('pitch: %s must be a number above 0' % k)
    if len(T['teams']) != 2:
        bad.append('teams: a match has two teams, not %d' % len(T['teams']))
    for t in T['teams']:
        if not re.match(r'^#[0-9a-fA-F]{6}$', t['color']):
            bad.append('team %s: colour %r is not #rrggbb' % (t['team'], t['color']))
    teams = {t['team'] for t in T['teams']}
    for p in T['players']:
        if p['team'] not in teams:
            bad.append('player %s: team %r is not in teams.csv' % (p['player'], p['team']))
    clocks = {c['clock'] for c in T['clocks']}
    for c in T['clocks']:
        if not STAMP.match(c['recorded_at']):
            bad.append('clock %s: recorded_at %r is not a stamp like 2026-12-01T18:00' % (c['clock'], c['recorded_at']))
    seen = set()
    for i, f in enumerate(T['frames']):
        if f['clock'] not in clocks:
            bad.append('frames row %d: clock %r is not in clocks.csv' % (i + 2, f['clock']))
        if num(f['tick']) is None or num(f['tick']) < 0:
            bad.append('frames row %d: tick %r is not a whole number from 0' % (i + 2, f['tick']))
        if fnum(f['x']) is None or fnum(f['y']) is None:
            bad.append('frames row %d: x and y must be numbers (metres)' % (i + 2))
        k = (f['clock'], f['tick'], f['player'])
        if k in seen:
            bad.append('frames row %d: %s has two frames at tick %s on the %s clock' % (i + 2, f['player'], f['tick'], f['clock']))
        seen.add(k)
        if len(bad) > 40:
            break
    for r in T['rules']:
        if r['severity'] not in ('hold', 'flag'):
            bad.append('rule %s: severity must be hold or flag' % r['rule'])
    for p in T['proposals']:
        if p['clock'] not in clocks or num(p['from_tick']) is None or num(p['to_tick']) is None \
                or fnum(p['dx']) is None or fnum(p['dy']) is None:
            bad.append('proposal %s: needs a known clock, whole ticks and dx/dy in metres' % p['batch'])
    return bad


def problems(T):
    """gate.js itself, through node: the same code the page runs."""
    code = ("const G=require(process.argv[1]);let s='';process.stdin.on('data',d=>s+=d).on('end',()=>"
            "{process.stdout.write(JSON.stringify(G.problems(JSON.parse(s))))})")
    try:
        r = subprocess.run(['node', '-e', code, os.path.join(HERE, 'gate.js')], input=json.dumps(T), capture_output=True,
                           text=True, timeout=60)
    except FileNotFoundError:
        raise SystemExit('Playbook: node is needed to run the rules (gate.js); nothing was written.')
    if r.returncode != 0:
        raise SystemExit('Playbook: gate.js failed: ' + r.stderr[-600:])
    return [(p['rule'], p['severity'], p['text']) for p in json.loads(r.stdout)]


def main():
    T = {t: read(t) for t in COLS}
    bad = shape(T)
    if bad:
        print('Playbook: the rows have %d problem(s); nothing was written.' % len(bad))
        for b in bad:
            print('  - ' + b)
        sys.exit(1)
    found = problems(T)
    held = [p for p in found if p[1] == 'hold']
    if held:
        print('Playbook: rules.csv holds %d problem in the frames(s); nothing was written.' % len(held))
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
        '/*XCSS*/': rd(HERE, 'playbook.css'),
        '/*FEELJS*/': 'window.FEEL_ROWS=' + js(feel_rows) + ';\n' + safe(rd(FEEL, 'feel.js')),
        '/*ROWS*/': 'window.PB_COLS=' + js(COLS) + ';\nwindow.PB_ROWS=' + js(T) + ';',
        '/*GATE*/': safe(rd(HERE, 'gate.js')),
        '/*XJS*/': safe(rd(HERE, 'playbook.js')),
    }
    for k, v in parts.items():
        if page.count(k) != 1:
            raise SystemExit('page.html: placeholder %s must appear exactly once' % k)
        page = page.replace(k, v)
    with open(OUT, 'w', encoding='utf-8', newline='\n') as f:
        f.write(page)
    flags = [p for p in found if p[1] == 'flag']
    print('Playbook: wrote %s (%d KB) from %s; %d check(s), %d flag(s)' % (
        os.path.relpath(OUT, REPO) if OUT.startswith(REPO) else OUT, len(page) // 1024,
        ', '.join('%d %s' % (len(T[t]), t) for t in COLS), len(T['rules']), len(flags)))


if __name__ == '__main__':
    main()
