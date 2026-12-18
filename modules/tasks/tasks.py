# SPDX-License-Identifier: Apache-2.0
# DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
"""Tasks: what needs you and everything the team is working on, as rows.

Everything is one append-only log (rows/log.csv: at, by, item, attr, value). An item's state is the fold of its rows.
The moves an item may make are rows too (rows/moves.csv): from, to, who may make it, what it needs first, and the
reason a refused move is held with. A move that fails is held with that reason, never dropped and never guessed.
The page (tasks.html) folds the same log with the same rows, and test_page.js checks that both folds agree.

    python3 modules/tasks/tasks.py build                 -> modules/tasks/tasks.html (rows checked first)
    python3 modules/tasks/tasks.py fold [--json]         -> each item's state, and every held row with its reason
    python3 modules/tasks/tasks.py add "Title" --area studio [--by will] [--after ID] [--needs will --ask Q --options A|B]
    python3 modules/tasks/tasks.py move ID STATUS [--by claude] [--result ...] [--blocked-on ...] [--note ...]
    python3 modules/tasks/tasks.py answer ID "Option" [--by will]
    python3 modules/tasks/tasks.py import FILE.csv       -> append the rows the page exported (Export changes)
    python3 modules/tasks/tasks.py recheck ID "what you found" [--by claude]   -> a wait was re-checked today
    python3 modules/tasks/tasks.py sweep [--at TIME] [--prs PRS.json] [--strict]  -> loose ends, by rows/sweeps.csv

The sweep is how loose ends stop slipping (Habitat follow-ups sweep, 12 Dec): waits carried forward unchecked,
work left with an absent owner (rows/presence.csv), asks repeated with no answer, box fixes never pushed, ideas
with no way back, and draft PRs nobody drives. Each check is a row; this file only knows how to read a match.

TASKS_ROWS and TASKS_OUT (environment) point at another rows folder or output file; the tests use them.
Standard library only.
"""
import argparse, csv, datetime, importlib.util, json, os, re, sys

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(os.path.dirname(HERE))
ROWS = os.environ.get('TASKS_ROWS') or os.path.join(HERE, 'rows')
OUT = os.environ.get('TASKS_OUT') or os.path.join(HERE, 'tasks.html')
FEEL = os.path.join(REPO, 'semantic-layer', 'ux', 'feel')

COLS = {
    'app': ['key', 'value'],
    'lanes': ['status', 'label', 'verb', 'colour', 'order', 'closed', 'about'],
    'moves': ['from', 'to', 'who', 'needs', 'cue', 'why_not', 'needs_why'],
    'areas': ['area', 'name', 'colour', 'goal'],
    'people': ['who', 'name', 'kind', 'colour', 'glyph', 'family', 'about'],
    'views': ['view', 'label', 'key', 'form', 'group', 'sort', 'filter', 'about'],
    'keys': ['key', 'command', 'label'],
    'cues': ['event', 'voice', 'i', 'caption'],
    'log': ['at', 'by', 'item', 'attr', 'value'],
    'sweeps': ['id', 'rule', 'match', 'since', 'max_hours', 'flag'],
    'presence': ['who', 'state', 'since', 'why'],
    'triage': ['id', 'kind', 'rule', 'label', 'match', 'action', 'target', 'cue', 'about'],
}
TRIAGE_KINDS = {'collapse', 'shield', 'group'}
PRESENCE = {'active', 'away'}
SINCE = {'touched', 'posted', 'asked', 'rechecked', 'updated'}
MULTI = {'link', 'after', 'step', 'stepdone'}          # these attrs gather values; '-value' takes one away
ATTRS = {'title', 'area', 'guild', 'status', 'owner', 'needs', 'ask', 'options', 'answer', 'result', 'blocked_on',
         'note', 'due', 'rechecked', 'revisit_if', 'fix_local', 'pushed', 'asked_again',
         'answered_in', 'superseded_by', 'duplicate_of'} | MULTI
START = {'open', 'claimed', 'running'}                  # the statuses a new item may start in
FORMS = {'inbox', 'board', 'list', 'tree', 'timeline'}
WHO = {'anyone', 'owner', 'not-owner', 'poster', 'human'}
HEX = re.compile(r'^#[0-9a-fA-F]{6}$')
WHEN = re.compile(r'^\d{4}-\d\d-\d\dT\d\d:\d\d:\d\dZ$')


def read(table, rows=None):
    path = os.path.join(rows or ROWS, table + '.csv')
    with open(path, newline='', encoding='utf-8') as fh:
        r = csv.DictReader(fh)
        if r.fieldnames != COLS[table]:
            raise SystemExit('%s.csv: columns should be %s, not %s' % (table, ','.join(COLS[table]), ','.join(r.fieldnames or [])))
        return list(r)


def load(rows=None):
    return {t: read(t, rows) for t in COLS}


def check(T):
    """Every problem in the rows, so the build stops at the first table that has one."""
    bad = []
    lanes = {r['status'] for r in T['lanes']}
    for r in T['lanes']:
        if not HEX.match(r['colour']): bad.append('lanes %s: colour %r is not #rrggbb' % (r['status'], r['colour']))
    for r in T['moves']:
        for end in ('from', 'to'):
            if r[end] != '*' and r[end] not in lanes: bad.append('moves %s>%s: %r is not a lane' % (r['from'], r['to'], r[end]))
        for w in r['who'].split('|'):
            if w not in WHO: bad.append('moves %s>%s: who %r is not one of %s' % (r['from'], r['to'], w, '|'.join(sorted(WHO))))
        if r['needs'] and r['needs'] not in ATTRS: bad.append('moves %s>%s: needs %r is not an attribute' % (r['from'], r['to'], r['needs']))
        if r['who'] != 'anyone' and not r['why_not']: bad.append('moves %s>%s: a limited move needs a why_not' % (r['from'], r['to']))
        if r['needs'] and not r['needs_why']: bad.append('moves %s>%s: a move that needs %s needs a needs_why' % (r['from'], r['to'], r['needs']))
    areas = {r['area'] for r in T['areas']}
    people = {r['who'] for r in T['people']}
    for r in T['areas'] + T['people']:
        if not HEX.match(r['colour']): bad.append('%s: colour %r is not #rrggbb' % (r.get('area') or r.get('who'), r['colour']))
    for r in T['views']:
        if r['form'] not in FORMS: bad.append('views %s: form %r is not one of %s' % (r['view'], r['form'], '|'.join(sorted(FORMS))))
    app = {r['key']: r['value'] for r in T['app']}
    for k in ('you', 'human'):
        if app.get(k) not in people: bad.append('app %s: %r is not in people.csv' % (k, app.get(k)))
    for r in T['presence']:
        if r['who'] not in people: bad.append('presence %s: not in people.csv' % r['who'])
        if r['state'] not in PRESENCE: bad.append('presence %s: state %r is not one of %s' % (r['who'], r['state'], '|'.join(sorted(PRESENCE))))
    for r in T['sweeps']:
        if r['since'] not in SINCE: bad.append('sweeps %s: since %r is not one of %s' % (r['id'], r['since'], '|'.join(sorted(SINCE))))
        if not r['max_hours'].isdigit(): bad.append('sweeps %s: max_hours %r is not a whole number' % (r['id'], r['max_hours']))
        for c in r['match'].split(';'):
            if not MATCH.match(c): bad.append('sweeps %s: %r is not a match term' % (r['id'], c))
    cues = {r['event'] for r in T['cues']}
    for r in T.get('triage', ()):
        if r['kind'] not in TRIAGE_KINDS: bad.append('triage %s: kind %r is not one of %s' % (r['id'], r['kind'], '|'.join(sorted(TRIAGE_KINDS))))
        if r['target'] and r['target'] not in people: bad.append('triage %s: target %r is not in people.csv' % (r['id'], r['target']))
        if r['cue'] and r['cue'] not in cues: bad.append('triage %s: cue %r is not in cues.csv' % (r['id'], r['cue']))
    for n, r in enumerate(T['log'], 2):
        if not WHEN.match(r['at']): bad.append('log line %d: time %r is not YYYY-MM-DDTHH:MM:SSZ' % (n, r['at']))
        if r['by'] not in people: bad.append('log line %d: %r is not in people.csv' % (n, r['by']))
        if r['attr'] not in ATTRS: bad.append('log line %d: attribute %r is not one Tasks knows' % (n, r['attr']))
        if r['attr'] == 'area' and r['value'] not in areas: bad.append('log line %d: area %r is not in areas.csv' % (n, r['value']))
        if r['attr'] in ('owner', 'needs', 'guild') and r['value'] and r['value'] not in people: bad.append('log line %d: %r is not in people.csv' % (n, r['value']))
        if r['attr'] == 'status' and r['value'] not in lanes: bad.append('log line %d: status %r is not a lane' % (n, r['value']))
    return bad


def allowed(rule, by, item, human):
    for w in rule['who'].split('|'):
        if w == 'anyone' or (w == 'owner' and by == item.get('owner')) or (w == 'not-owner' and by != item.get('owner')) \
                or (w == 'poster' and by == item.get('poster')) or (w == 'human' and by == human):
            return True
    return False


def fold(T):
    """The log, row by row, through the moves. Returns (items, held). The page's fold() is the same function."""
    human = {r['key']: r['value'] for r in T['app']}['human']
    items, held, order = {}, [], 0
    for r in T['log']:
        it = items.get(r['item'])
        if it is None:
            it = items[r['item']] = {'id': r['item'], 'poster': r['by'], 'posted': r['at'], 'order': order,
                                     'link': [], 'after': [], 'step': [], 'stepdone': [], 'history': []}
            order += 1
        a, v, by = r['attr'], r['value'], r['by']
        why = None
        if a == 'status':
            cur = it.get('status')
            if cur is None:
                why = None if v in START else 'a new item starts open, claimed or in progress'
            elif cur == v:
                why = 'it is already ' + v
            else:
                rule = next((m for m in T['moves'] if m['from'] in (cur, '*') and m['to'] == v), None)
                if rule is None:
                    why = 'there is no move from %s to %s' % (cur, v)
                elif not allowed(rule, by, it, human):
                    why = rule['why_not']
                elif rule['needs'] and not it.get(rule['needs']):
                    why = rule['needs_why']
            if not why:
                if v in ('claimed', 'running') and not it.get('owner'):
                    it['owner'] = by
                if v == 'running' and cur == 'done':
                    it['result'] = ''
                if v == 'open':
                    it['owner'] = ''            # a released claim is up for grabs again, with nobody holding it
                it['status'] = v
                if v in ('checked', 'dropped'):
                    it['closed'] = r['at']
                elif 'closed' in it:
                    del it['closed']
        elif a == 'answer':
            if not it.get('needs'):
                why = 'nobody asked'
            elif by != it['needs']:
                why = 'only %s can answer this' % it['needs']
            else:
                it['answer'], it['needs'], it['answered'] = v, '', r['at']
        elif a == 'owner' and it.get('owner') and v != it['owner'] and by not in (it['owner'], human):
            why = 'only the owner or our human hands an item on'
        elif a in MULTI:
            if v.startswith('-'):
                if v[1:] in it[a]: it[a].remove(v[1:])
            elif v not in it[a]:
                it[a].append(v)
        else:
            it[a] = v
            if a == 'needs' and v: it['asked'] = r['at']
            if a == 'rechecked': it['found'], it['rechecked'] = v, r['at']
        if why:
            held.append({'at': r['at'], 'by': by, 'item': r['item'], 'attr': a, 'value': v, 'why': why})
        else:
            it['touched'] = r['at']
            it['history'].append([r['at'], by, a, v])
    return items, held


def voice_section():
    spec = importlib.util.spec_from_file_location('groovy_build', os.path.join(REPO, 'modules', 'groovy', 'build.py'))
    gb = importlib.util.module_from_spec(spec); spec.loader.exec_module(gb)   # one extractor, shared with Groovy
    return gb.voice_section(open(os.path.join(FEEL, 'feel.js'), encoding='utf-8').read())


def build():
    T = load()
    bad = check(T)
    vcode = voice_section()
    voices = set(re.findall(r'^\s{2}([a-z]+):\s*\(C, o, t', vcode, flags=re.M))
    bad += ['cues %s: voice %r is not one of feel.js\'s voices' % (r['event'], r['voice']) for r in T['cues'] if r['voice'] not in voices]
    if bad:
        raise SystemExit('Tasks rows have problems; nothing written:\n  ' + '\n  '.join(bad))
    items, held = fold(T)
    if held:
        raise SystemExit('the shipped log has held rows; nothing written:\n  ' + '\n  '.join('%(at)s %(by)s %(item)s %(attr)s=%(value)s: %(why)s' % h for h in held))
    safe = lambda s: s.replace('</', '<\\/')
    page = open(os.path.join(HERE, 'page.html'), encoding='utf-8').read()
    parts = {
        '/*CSS*/': open(os.path.join(HERE, 'tasks.css'), encoding='utf-8').read(),
        '/*ROWS*/': 'window.TASKS_ROWS=' + safe(json.dumps(T, ensure_ascii=False, separators=(',', ':'))) + ';',
        '/*VOICES*/': '// feel.js\'s voice section, copied verbatim by tasks.py\nwindow.TASKS_VOICES=(function(){\n' + safe(vcode)
                      + '\nreturn {voices: VOICES, names: Object.keys(VOICES)};\n})();',
        '/*JS*/': safe(open(os.path.join(HERE, 'tasks.js'), encoding='utf-8').read()),
    }
    for k, v in parts.items():
        if k not in page: raise SystemExit('page.html has no ' + k)
        page = page.replace(k, v)
    with open(OUT, 'w', encoding='utf-8') as fh:
        fh.write(page)
    print('wrote %s: %d items, %d rows, 0 held' % (os.path.relpath(OUT), len(items), len(T['log'])))


MATCH = re.compile(r'^(lane=[a-z|]+|area=[a-z|]+|has=[a-z_]+|missing=[a-z_]+|owner=away|num:[a-z_]+>=\d+|pr=draft)$')


def hours(a, b):
    p = lambda x: datetime.datetime.strptime(x, '%Y-%m-%dT%H:%M:%SZ')
    return (p(b) - p(a)).total_seconds() / 3600


def matches(term, it, away):
    k, _, v = term.partition('=')
    if k == 'lane': return it.get('status') in v.split('|')
    if k == 'area': return it.get('area') in v.split('|')
    if k == 'has': return bool(it.get(v))
    if k == 'missing': return not it.get(v)
    if k == 'owner': return it.get('owner') in away
    if k == 'pr': return bool(it.get('draft'))
    name, _, n = term[4:].partition('>=')
    try: return int(it.get(name) or 0) >= int(n)
    except ValueError: return False


def sweep(T, at, prs=()):
    """Every loose end the sweep rows find at time `at`: (rule, row id, item id, title, flag), oldest rule first."""
    items, _ = fold(T)
    away = {r['who'] for r in T['presence'] if r['state'] == 'away'}
    pool = list(items.values()) + [{'id': 'pr-%s' % p['number'], 'title': p['title'], 'draft': p.get('draft'),
                                    'updated': p['updated_at'], 'posted': p['created_at'], 'touched': p['updated_at']}
                                   for p in prs]
    out = []
    for r in T['sweeps']:
        for it in pool:
            if not all(matches(c, it, away) for c in r['match'].split(';')): continue
            t = it.get(r['since']) or it.get('touched') or it.get('posted')
            if t and hours(t, at) >= int(r['max_hours']):
                out.append((r['rule'], r['id'], it['id'], it.get('title', ''), r['flag']))
    return out


def triage_match(expr, it):
    text = ((it.get('title') or '') + ' ' + (it.get('ask') or '')).lower()
    opts = [o for o in (it.get('options') or 'Yes|No').split('|') if o]
    for term in expr.split(';'):
        k, _, v = term.partition('=')
        if k == 'has' and not it.get(v): return False
        elif k == 'kw' and not any(w in text for w in v.lower().split('|')): return False
        elif k == 'opts':
            need = int(v[:-1]) if v.endswith('+') else int(v)
            if (len(opts) < need) if v.endswith('+') else (len(opts) != need): return False
    return True


def triage_plan(T, items=None, who=None):
    """Classify active asks for `who` into P30 auto-collapsed waits, U2 agent-routable busy-work, and grouped decisions."""
    if items is None: items, _ = fold(T)
    who = who or {r['key']: r['value'] for r in T['app']}['you']
    closed = {r['status'] for r in T['lanes'] if r['closed'] == '1'}
    active = [it for it in items.values() if it.get('title') and it.get('needs') == who and it.get('status') not in closed]
    active.sort(key=lambda x: x.get('asked') or '', reverse=True)
    rules = T.get('triage', ())
    collapsed, shielded, groups = [], [], {r['id']: [] for r in rules if r['kind'] == 'group'}
    for it in active:
        hit = next((r for r in rules if r['kind'] == 'collapse' and triage_match(r['match'], it)), None)
        if hit:
            collapsed.append((hit, it)); continue
        hit = next((r for r in rules if r['kind'] == 'shield' and triage_match(r['match'], it)), None)
        if hit:
            shielded.append((hit, it)); continue
        hit = next((r for r in rules if r['kind'] == 'group' and triage_match(r['match'], it)), None)
        if hit:
            groups[hit['id']].append(it)
    batch_groups = [r for r in rules if r['kind'] == 'group' and r['action'] == 'batch_primary' and groups.get(r['id'])]
    single_count = sum(len(groups[r['id']]) for r in rules if r['kind'] == 'group' and r['action'] != 'batch_primary')
    min_actions = (1 if collapsed else 0) + (1 if shielded else 0) + len(batch_groups) + single_count
    return {'total_asks': len(active), 'collapsed': collapsed, 'shielded': shielded, 'groups': groups,
            'incumbent_actions': len(active) * 2, 'incumbent_clicks': len(active), 'challenger_actions': min_actions}


def now():
    return datetime.datetime.now(datetime.timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ')


def append(rows, why_ok=True):
    T = load()
    T2 = dict(T, log=T['log'] + [dict(zip(COLS['log'], r)) for r in rows])
    bad = check(T2)
    if bad: raise SystemExit('\n'.join(bad))
    _, held = fold(T2)
    new = [h for h in held if h not in fold(T)[1]]
    if new:
        raise SystemExit('held, nothing written:\n  ' + '\n  '.join('%(item)s %(attr)s=%(value)s: %(why)s' % h for h in new))
    with open(os.path.join(ROWS, 'log.csv'), 'a', newline='', encoding='utf-8') as fh:
        csv.writer(fh, lineterminator='\n').writerows(rows)
    print('appended %d row(s)' % len(rows))


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__.split('\n')[0])
    sub = p.add_subparsers(dest='cmd', required=True)
    sub.add_parser('build')
    f = sub.add_parser('fold'); f.add_argument('--json', action='store_true')
    a = sub.add_parser('add'); a.add_argument('title'); a.add_argument('--area', required=True); a.add_argument('--by', default='will')
    a.add_argument('--id'); a.add_argument('--after', action='append', default=[]); a.add_argument('--needs'); a.add_argument('--ask'); a.add_argument('--options')
    m = sub.add_parser('move'); m.add_argument('id'); m.add_argument('status'); m.add_argument('--by', default='claude')
    m.add_argument('--result'); m.add_argument('--blocked-on'); m.add_argument('--note')
    w = sub.add_parser('answer'); w.add_argument('id'); w.add_argument('option'); w.add_argument('--by', default='will')
    i = sub.add_parser('import'); i.add_argument('file')
    c = sub.add_parser('recheck'); c.add_argument('id'); c.add_argument('found'); c.add_argument('--by', default='claude')
    s = sub.add_parser('sweep'); s.add_argument('--at'); s.add_argument('--prs'); s.add_argument('--strict', action='store_true')
    o = p.parse_args(argv)
    if o.cmd == 'build':
        return build()
    if o.cmd == 'fold':
        T = load(); bad = check(T)
        if bad: raise SystemExit('\n'.join(bad))
        items, held = fold(T)
        if o.json:
            print(json.dumps({'items': items, 'held': held}, indent=1, ensure_ascii=False)); return
        lanes = {r['status']: r['label'] for r in T['lanes']}
        for it in sorted(items.values(), key=lambda x: x['order']):
            flag = '  ! needs ' + it['needs'] if it.get('needs') else ''
            print('%-12s %-12s %s%s' % (it['id'], lanes.get(it.get('status'), '?'), it.get('title', ''), flag))
        for h in held: print('HELD %(at)s %(by)s %(item)s %(attr)s=%(value)s: %(why)s' % h)
        return 1 if held else 0
    if o.cmd == 'sweep':
        T = load(); bad = check(T)
        if bad: raise SystemExit('\n'.join(bad))
        prs = json.load(open(o.prs, encoding='utf-8')) if o.prs else []
        found = sweep(T, o.at or now(), prs)
        for f in found: print('%-4s %-4s %-14s %s\n               -> %s' % f)
        print('%d loose end(s)' % len(found))
        return 1 if (found and o.strict) else 0
    t = now()
    if o.cmd == 'recheck':
        return append([[t, o.by, o.id, 'rechecked', o.found]])
    if o.cmd == 'add':
        iid = o.id or re.sub(r'[^a-z0-9]+', '-', o.title.lower()).strip('-')[:24]
        rows = [[t, o.by, iid, 'title', o.title], [t, o.by, iid, 'area', o.area], [t, o.by, iid, 'status', 'open']]
        rows += [[t, o.by, iid, 'after', x] for x in o.after]
        if o.needs: rows += [[t, o.by, iid, 'needs', o.needs], [t, o.by, iid, 'ask', o.ask or ''], [t, o.by, iid, 'options', o.options or 'Yes|No']]
        return append(rows)
    if o.cmd == 'move':
        rows = [[t, o.by, o.id, k, v] for k, v in (('result', o.result), ('blocked_on', o.blocked_on), ('note', o.note)) if v]
        return append(rows + [[t, o.by, o.id, 'status', o.status]])
    if o.cmd == 'answer':
        return append([[t, o.by, o.id, 'answer', o.option]])
    if o.cmd == 'import':
        with open(o.file, newline='', encoding='utf-8') as fh:
            r = csv.DictReader(fh)
            if r.fieldnames != COLS['log']: raise SystemExit('%s: columns should be %s' % (o.file, ','.join(COLS['log'])))
            return append([[x[c] for c in COLS['log']] for x in r])


if __name__ == '__main__':
    sys.exit(main())
