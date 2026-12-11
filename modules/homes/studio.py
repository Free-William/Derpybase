"""Homes and agents in Studio: the communities rows plus this folder's rows, gathered into homes.json for studio.js.

python studio.py build    write homes.json (what Studio embeds) and print the checks
python studio.py check    the checks only; exits 1 on an error

Everything the view draws is a row: the homes, members, companions, palette, voice grid and archetypes come from
modules/switchboard/communities/rows (PR 79, PR 183, PR 194); the workspace, panels, tools and rule (kit.csv), lenses, routes and the probability
tree (futures.csv, seals.csv, outcomes.csv, reuses.csv) are here. The one thing code does that rows can't is fold:
the route for each home on each computer (first routes.csv row whose condition holds) and the forecast scores.
"""
import csv, hashlib, json, os, sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROWS, COMM = os.path.join(HERE, 'rows'), os.path.join(HERE, '..', 'switchboard', 'communities', 'rows')
rd = lambda d, n: list(csv.DictReader(open(os.path.join(d, n + '.csv'), newline='', encoding='utf-8')))


def load():
    c = {n: rd(COMM, n) for n in ('homes', 'profiles', 'roster', 'companions', 'palette', 'voice-grid', 'archetypes', 'game-systems', 'self', 'workflow', 'voices')}
    s = {n: rd(ROWS, n) for n in ('kit', 'lenses', 'routes', 'futures', 'seals', 'outcomes', 'reuses')}
    return c, s


def holds(cond, ctx):
    """A routes.csv condition: '*' or key=value, where key is the cell's state, the profile, or hearth (Hearth's state)."""
    if cond == '*': return True
    k, _, v = cond.partition('=')
    return ctx.get(k) == v


def route_grid(c, s):
    grid = {(r['home'], r['profile']): r for r in c['voice-grid']}
    out = []
    for h in c['homes']:
        for p in c['profiles']:
            cell = grid.get((h['home'], p['profile']), {})
            ctx = {'state': cell.get('state', 'open'), 'profile': p['profile'], 'hearth': grid.get(('hearth', p['profile']), {}).get('state', 'open')}
            r = next(r for r in sorted(s['routes'], key=lambda r: int(r['order'])) if holds(r['when'], ctx))
            out.append({'home': h['home'], 'profile': p['profile'], 'route': r['route'], 'state': ctx['state'], 'model': cell.get('model', ''), 'evidence': cell.get('evidence', ''), 'note': cell.get('note', ''), 'seen_at': cell.get('seen_at', '')})
    return out


def seal_ok(seal):
    lines = open(os.path.join(ROWS, 'futures.csv'), 'rb').read().split(b'\n')
    body = b'\n'.join(lines[:int(seal['rows']) + 1]) + b'\n'
    return hashlib.sha256(body).hexdigest() == seal['sha256']


def sealed_at(fid, s):
    """When the row holding forecast fid was sealed: the first seal whose prefix includes it."""
    idx = next(i for i, f in enumerate(s['futures']) if f['id'] == fid) + 1
    for seal in sorted(s['seals'], key=lambda x: int(x['rows'])):
        if int(seal['rows']) >= idx: return seal['sealed_at']
    return None


def score(s):
    """Summed squared error against the one-hot outcome for each resolved question (lower is better)."""
    kids = {}
    for f in s['futures']:
        if f['parent']: kids.setdefault(f['parent'], []).append(f)
    res = {}
    for o in s['outcomes']:
        if o['outcome'] == 'unknown' or o['forecast'] not in kids: continue
        res[o['forecast']] = {'outcome': o['outcome'], 'error': round(sum((float(k['p']) - (1.0 if k['id'] == o['outcome'] else 0.0)) ** 2 for k in kids[o['forecast']]), 4), 'observed_at': o['observed_at'], 'evidence': o['evidence'], 'note': o['note'], 'by': o['by']}
    return res


def checks(c, s):
    errs, warns = [], []
    for seal in s['seals']:
        if not seal_ok(seal): errs.append(f"S1 seal {seal['tree']} ({seal['rows']} rows) no longer matches futures.csv: a sealed forecast was edited")
    kids = {}
    ids = {f['id'] for f in s['futures']}
    for f in s['futures']:
        if f['parent']:
            if f['parent'] not in ids: errs.append(f"S2 {f['id']} has a parent that isn't a forecast")
            kids.setdefault(f['parent'], []).append(float(f['p'] or 0))
    for q, ps in kids.items():
        if abs(sum(ps) - 1) > 0.011: errs.append(f"S2 the branches of {q} add to {sum(ps):.2f}, not 1")
    n_sealed = max([int(x['rows']) for x in s['seals']] or [0])
    if len(s['futures']) > n_sealed: warns.append(f"S3 {len(s['futures']) - n_sealed} forecast row(s) are not sealed yet")
    for o in s['outcomes']:
        q = o['forecast']
        if q not in kids: errs.append(f"S4 outcome for {q}, which isn't a question with branches"); continue
        if o['outcome'] != 'unknown' and o['outcome'] not in {f['id'] for f in s['futures'] if f['parent'] == q}: errs.append(f"S4 outcome {o['outcome']} isn't a branch of {q}")
        at = sealed_at(q, s)
        if not at or o['observed_at'] <= at: errs.append(f"S5 outcome for {q} isn't after its seal ({at}): the reveal must come after the seal")
    homes = {h['home'] for h in c['homes']}
    for r in c['voice-grid']:
        if r['home'] not in homes: errs.append(f"S6 voice-grid home {r['home']} isn't in homes.csv")
    for h in homes:
        if h not in {p['community'] for p in c['palette']}: errs.append(f"S6 home {h} has no colour in palette.csv")
    kt = {r['id'] for r in s['kit'] if r['row'] == 'tool'}
    for r in s['kit']:
        if r['row'] == 'panel' and r['area'] not in ('main', 'left', 'dock'): errs.append(f"S7 panel {r['id']} sits in area {r['area']!r}")
        if r['row'] == 'rule':
            for t in r['tools'].split('|'):
                if t not in kt: errs.append(f"S7 rule {r['id']} brings tool {t}, which kit.csv doesn't define")
    for h in homes:
        if not any(m['community'] == h for m in c['roster']): warns.append(f"S8 {h} has no members on the roster: the village shows it empty, honestly")
    return errs, warns


def data(c, s):
    return {
        'homes': c['homes'], 'profiles': c['profiles'], 'palette': c['palette'], 'systems': c['game-systems'],
        'members': [{k: m[k] for k in ('community', 'id', 'name', 'kind', 'behind', 'maker', 'tier', 'stage', 'role', 'why', 'licence', 'lane', 'status')} for m in c['roster']],
        'companions': [{k: m[k] for k in ('community', 'id', 'name', 'creature', 'stage', 'what')} for m in c['companions']],
        'archetypes': c['archetypes'], 'voices': [{k: v[k] for k in ('community', 'speaker', 'min_gb', 'model', 'sees')} for v in c['voices']],
        'self': [{k: x[k] for k in ('community', 'key', 'title', 'shared')} for x in c['self']],
        'routes': s['routes'], 'grid': route_grid(c, s), 'lenses': s['lenses'], 'kit': s['kit'],
        'futures': s['futures'], 'seals': [dict(x, ok=seal_ok(x)) for x in s['seals']], 'outcomes': s['outcomes'], 'scores': score(s), 'reuses': s['reuses'],
    }


def main(argv):
    cmd = argv[1] if len(argv) > 1 else 'check'
    c, s = load()
    errs, warns = checks(c, s)
    for w in warns: print('warn ', w)
    for e in errs: print('error', e)
    if cmd == 'build':
        d = data(c, s)
        open(os.path.join(HERE, 'homes.json'), 'w', encoding='utf-8').write(json.dumps(d, ensure_ascii=False, separators=(',', ':')))
        g = d['grid']; print(f"homes.json: {len(d['homes'])} homes, {len(d['members'])} members, {len(d['companions'])} companions, {len(g)} routes "
              f"({sum(x['route'] == 'native' for x in g)} native, {sum(x['route'] in ('hearth', 'cloud', 'candidate') for x in g)} interpreted or candidate, {sum(x['route'] == 'gap' for x in g)} gaps), "
              f"{len(d['futures'])} forecast rows, {len(d['scores'])} scored")
    return 1 if errs else 0


if __name__ == '__main__':
    sys.exit(main(sys.argv))
