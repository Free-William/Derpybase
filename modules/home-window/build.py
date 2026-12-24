#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
# DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
"""Derpy Home, the team window: checks its rows and writes window_rows.js for the page.

    python modules/home-window/build.py            check, then write window_rows.js
    python modules/home-window/build.py --check    check, and fail if window_rows.js is out of date

The page knows no tab, ride, verb, look, stage or agent by name: they are rows in ./rows. Behind-the-scenes
facts are read from the rows the team already writes (process log, dead-ends, decision forks, safety stops,
long shots, pruned forks), and the work gate is the Tasks module's moves.csv, not a copy. The Brain Carnival's
part list is pages/rows/members.csv (page mind-palace): every part there must have a ride here, so a new part
can't join the Carnival without a place in the window (check C01).
"""
import csv, hashlib, json, os, re, sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.normpath(os.path.join(HERE, '..', '..'))
ROWS = os.path.join(HERE, 'rows')
OUT = os.path.join(HERE, 'window_rows.js')

OWN = ['tabs', 'looks', 'rings', 'lanes_order', 'profiles', 'agents', 'usage', 'talk', 'work', 'busters', 'routes',
       'verbs', 'layers', 'cues', 'hoods', 'rides', 'promises', 'growth', 'beats', 'families', 'replies', 'notes']
REPO = {  # what the window reads from elsewhere in the repository, never copied by hand
    'members': 'pages/rows/members.csv', 'things': 'pages/rows/things.csv',
    'promise_text': 'modules/get-derpy/rows/promises.csv',
    'lanes': 'modules/tasks/rows/lanes.csv', 'moves': 'modules/tasks/rows/moves.csv',
    'changes': 'modules/process-log/rows/changes.csv', 'safety': 'modules/process-log/rows/safety-stops.csv',
    'deadends': 'modules/deadends/rows/deadends.csv', 'forks': 'modules/forks/rows/log.csv',
    'asks': 'modules/ask-anyway/rows/asks.csv', 'prunings': 'modules/pruned/rows/prunings.csv',
    'meters': 'installer/wake-meter.csv', 'providers': 'semantic-layer/ux/byom/providers.csv',
    'fx_triggers': 'semantic-layer/ux/feel/library/rows/triggers.csv',
    'fx_looks': 'semantic-layer/ux/feel/library/rows/looks.csv',
    'factors': 'modules/green/rows/factors.csv', 'trials': 'modules/cloud-trials/rows/results.csv',
}
HOMES = 'modules/homes/homes.json'
EMBLEMS = 'modules/homes/rows/emblems.csv'
SYNTH_PAGE = 'docs/33-how-we-make-synthetic-data.md'
KINDS = {'agent', 'task', 'ride', 'message', 'event', 'tab'}
TIERS = {'look', 'do', 'sure'}


def read(path):
    with open(path, newline='', encoding='utf-8') as f:
        return list(csv.DictReader(f))


def load(rows_dir=ROWS, root=ROOT):
    d = {k: read(os.path.join(rows_dir, k + '.csv')) for k in OWN}
    for k, p in REPO.items():
        full = os.path.join(root, p)
        d[k] = read(full) if os.path.exists(full) else []
    hj = os.path.join(root, HOMES)
    d['homes'] = json.load(open(hj, encoding='utf-8')) if os.path.exists(hj) else {}
    em = os.path.join(root, EMBLEMS)
    d['emblems'] = read(em) if os.path.exists(em) else []
    return d


def places(s):
    return [p for p in (s or '').split() if p]


def check(d, root=ROOT):
    """Every check returns (id, message) for each failure. A known-bad row for each is in test_window.py."""
    bad = []
    E = lambda c, m: bad.append((c, m))
    tabs = {t['tab'] for t in d['tabs']}
    layers = {l['layer'] for l in d['layers']}
    verbs = {v['verb'] for v in d['verbs']}
    stages = [g['stage'] for g in sorted(d['growth'], key=lambda g: int(g['order']))]
    hoods = {h['hood'] for h in d['hoods']}

    # C01 every Brain Carnival part has a ride (Will 12-20: every feature gets UX space)
    parts = [m['thing'] for m in d['members'] if m['page'] == 'mind-palace']
    rode = {r['part'] for r in d['rides']}
    for p in parts:
        if p not in rode:
            E('C01', f'Brain Carnival part "{p}" has no ride in rows/rides.csv, so it has no place in the window')
    for r in d['rides']:
        if not r['part'].startswith('section:') and parts and r['part'] not in parts:
            E('C01', f'ride "{r["ride"]}" points at part "{r["part"]}", which is not on the Brain Carnival page')
    for s in ('promises', 'meet-team', 'green-statement'):
        if 'section:' + s not in rode:
            E('C01', f'the Brain Carnival page section "{s}" has no ride')

    # C02 every promise W1-W8 names where it lives
    have = {p['promise'] for p in d['promises']}
    for p in d['promise_text']:
        if p['id'] not in have:
            E('C02', f'promise {p["id"]} ({p["promise"]}) has no row in rows/promises.csv')

    # C03 every place a ride, promise or tab names exists
    def place_ok(p):
        k, _, v = p.partition(':')
        return {'tab': tabs, 'layer': layers, 'verb': verbs}.get(k, set()).__contains__(v)
    for r in d['rides']:
        if not places(r['lives']):
            E('C03', f'ride "{r["ride"]}" lives nowhere')
        for p in places(r['lives']):
            if not place_ok(p):
                E('C03', f'ride "{r["ride"]}" lives in "{p}", which is not a tab, layer or verb')
        if r['hood'] not in hoods:
            E('C03', f'ride "{r["ride"]}" is in hood "{r["hood"]}", which has no row')
        if r['opens_at'] not in stages:
            E('C03', f'ride "{r["ride"]}" opens at "{r["opens_at"]}", which is not a growth stage')
        if r['command']:
            script = next((w for w in r['command'].split() if w.endswith('.py')), None)
            if script and not os.path.exists(os.path.join(root, script)):
                E('C03', f'ride "{r["ride"]}" runs {script}, which does not exist')
        if r['status_from'] and not os.path.exists(os.path.join(root, r['status_from'])):
            E('C03', f'ride "{r["ride"]}" reads {r["status_from"]}, which does not exist')
    for p in d['promises']:
        if not place_ok(p['lives']):
            E('C03', f'promise {p["promise"]} lives in "{p["lives"]}", which is not a tab, layer or verb')
    for t in d['tabs']:
        if t['opens_at'] not in stages:
            E('C03', f'tab "{t["tab"]}" opens at "{t["opens_at"]}", which is not a growth stage')
        if t['layer'] and t['layer'] not in layers | {'lots'}:
            E('C03', f'tab "{t["tab"]}" lights layer "{t["layer"]}", which has no row')

    # C04 growth starts small and only ever adds: the first stage opens at most three tabs, lots never shrink
    first = [t for t in d['tabs'] if stages and t['opens_at'] == stages[0]]
    if len(first) > 3:
        E('C04', f'day one opens {len(first)} tabs; at most 3 so the window starts small')
    lots = [int(g['lots']) for g in sorted(d['growth'], key=lambda g: int(g['order']))]
    if lots != sorted(lots) or len(set(lots)) != len(lots):
        E('C04', 'each growth stage must open more lots than the one before')
    need = ['needs_ais', 'needs_asks', 'needs_local', 'needs_boxes', 'needs_homes']
    gs = sorted(d['growth'], key=lambda g: int(g['order']))
    for a, b in zip(gs, gs[1:]):
        if any(int(b[n]) < int(a[n]) for n in need):
            E('C04', f'stage "{b["stage"]}" asks for less than "{a["stage"]}"')
    if gs and lots[-1] < len(d['rides']):
        E('C04', f'the last stage opens {lots[-1]} lots but there are {len(d["rides"])} rides')

    # C05 one action list: every verb applies to known kinds with a known tier; every kind has 3+ verbs
    for v in d['verbs']:
        for k in places(v['applies_to']):
            if k not in KINDS:
                E('C05', f'verb "{v["verb"]}" applies to "{k}", which is not a kind of object')
        if v['tier'] not in TIERS:
            E('C05', f'verb "{v["verb"]}" has tier "{v["tier"]}" (look, do or sure)')
        if v['does'].startswith('move:') and v['does'][5:] not in {l['status'] for l in d['lanes']}:
            E('C05', f'verb "{v["verb"]}" moves to "{v["does"][5:]}", which is not a Tasks lane')
    for k in sorted(KINDS):
        if sum(k in places(v['applies_to']) for v in d['verbs']) < 3:
            E('C05', f'a {k} has fewer than 3 actions')
    keys = [v['key'] for v in d['verbs'] if v['key']]
    if len(keys) != len(set(keys)):
        E('C05', 'two verbs share a key')
    if 'door' in verbs and next(v for v in d['verbs'] if v['verb'] == 'door')['tier'] != 'sure':
        E('C05', 'sending a file through the door must ask first (tier sure)')

    # C06 people, usage, talk and work refer to agents that exist, in lanes that exist
    ag = {(a['profile'], a['agent']): a for a in d['agents']}
    profiles = {p['profile'] for p in d['profiles']}
    lanes = {l['status'] for l in d['lanes']}
    kinds = {k['kind'] for k in d['lanes_order']}
    rings = {r['ring'] for r in d['rings']}
    for a in d['agents']:
        if a['profile'] not in profiles:
            E('C06', f'agent "{a["agent"]}" is in profile "{a["profile"]}", which has no row')
        if a['kind'] not in kinds:
            E('C06', f'agent "{a["agent"]}" is a "{a["kind"]}", which has no lane')
        if a['meter'] and a['meter'] not in {m['app'] for m in d['meters']}:
            E('C06', f'agent "{a["agent"]}" reads meter "{a["meter"]}", which is not in installer/wake-meter.csv')
        if a['energy'] and d['factors'] and a['energy'] not in {f['id'] for f in d['factors']}:
            E('C06', f'agent "{a["agent"]}" uses energy factor "{a["energy"]}", which modules/green does not have')
        if a['provider'] and d['providers'] and a['provider'] not in {p['id'] for p in d['providers']} | {'anthropic', 'openai', 'gemini', 'ollama'}:
            E('C06', f'agent "{a["agent"]}" uses provider "{a["provider"]}", which Studio\'s ask box does not know')
    fams = {f['family'] for f in d['families']}
    for a in d['agents']:
        if a['family'] not in fams:
            E('C06', f'agent "{a["agent"]}" is of family "{a["family"]}", which has no colour row')
    for p in profiles:
        if (p, 'you') not in ag:
            E('C06', f'profile "{p}" has no "you"')
    for u in d['usage']:
        if (u['profile'], u['agent']) not in ag:
            E('C06', f'usage row for unknown agent "{u["agent"]}" in "{u["profile"]}"')
    for t in d['talk']:
        for who in [t['from']] + places(t['to']):
            if (t['profile'], who) not in ag:
                E('C06', f'talk {t["thread"]} names unknown "{who}"')
    for w in d['work']:
        if w['status'] not in lanes:
            E('C06', f'work {w["item"]} is "{w["status"]}", which is not a Tasks lane')
        if w['owner'] and (w['profile'], w['owner']) not in ag:
            E('C06', f'work {w["item"]} is owned by unknown "{w["owner"]}"')
        if w['status'] in ('claimed', 'running', 'blocked', 'done') and not w['owner']:
            E('C06', f'work {w["item"]} is {w["status"]} with no owner')
        if w['status'] == 'blocked' and not w['blocked_on']:
            E('C06', f'work {w["item"]} is blocked on nothing named')
    for r in d['rings']:
        for h in places(r['holds']):
            if h.split(':')[0] not in kinds | {'ride', 'home'}:
                E('C06', f'ring "{r["ring"]}" holds "{h}", which is no kind')

    # C07 invented rows say so, and the page links how we make synthetic data
    for k in ('usage', 'talk', 'work', 'beats'):
        for i, r in enumerate(d[k]):
            if r.get('synthetic') != '1':
                E('C07', f'{k}.csv row {i + 2} does not say whether it is invented (synthetic=1)')
    if not os.path.exists(os.path.join(root, SYNTH_PAGE)):
        E('C07', f'{SYNTH_PAGE} is missing; every "invented" label links to it')
    if not d['busters']:
        E('C07', 'invented data ships with algorithm busters (rows/busters.csv)')

    # C08 effects and looks use the feel library's own names
    trig = {t['trigger'] for t in d['fx_triggers']}
    fxl = {l['look'] for l in d['fx_looks']}
    for c in d['cues']:
        if trig and c['fx'] not in trig:
            E('C08', f'cue "{c["event"]}" fires "{c["fx"]}", which is not a feel-library trigger')
    for l in d['looks']:
        if fxl and l['fx_look'] not in fxl:
            E('C08', f'look "{l["look"]}" uses feel look "{l["fx_look"]}", which the feel library lacks')
    if len(d['looks']) < 2 or len({(l['stage'], l['rail'], l['menu'], l['corners']) for l in d['looks']}) < len(d['looks']):
        E('C08', 'two looks must differ in their stage, rail, menu or corners, not just colour')

    # C09 contrast: ink and mute on bg and surface are readable in every look (WCAG AA 4.5:1)
    for l in d['looks']:
        for fg in ('ink', 'mute'):
            for bgk in ('bg', 'surface'):
                r = contrast(l[fg], l[bgk])
                if r < 4.5:
                    E('C09', f'look "{l["look"]}": {fg} on {bgk} is {r:.2f}:1, under 4.5:1')
        if contrast(l['accent'], l['bg']) < 3:
            E('C09', f'look "{l["look"]}": accent on bg is under 3:1')
    return bad


def lum(hexc):
    h = hexc.lstrip('#')
    c = [int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    c = [x / 12.92 if x <= 0.03928 else ((x + 0.055) / 1.055) ** 2.4 for x in c]
    return 0.2126 * c[0] + 0.7152 * c[1] + 0.0722 * c[2]


def contrast(a, b):
    x, y = sorted((lum(a), lum(b)), reverse=True)
    return (x + 0.05) / (y + 0.05)


def backstage(d):
    """The real behind-the-scenes rows, newest first, as one list of events."""
    ev = []
    for c in d['changes']:
        ev.append({'at': c['date'], 'kind': 'rule', 'who': '', 'text': f'#{c["n"]} {c["rule"]}: {c["change"]}',
                   'src': REPO['changes'], 'ref': 'n=' + c['n']})
    for x in d['deadends']:
        ev.append({'at': x['at'], 'kind': 'deadend', 'who': x['family'],
                   'text': f'{x["branch"]} stopped ({x["cause"]}): {x["says"]}', 'src': REPO['deadends'], 'ref': x['branch']})
    for s in d['safety']:
        ev.append({'at': s['date'], 'kind': 'safety', 'who': s['family'],
                   'text': f'Safety stop on {s["task_kind"]} ({s["model"]}): parked', 'src': REPO['safety'], 'ref': s['packet']})
    asks = {}
    for f in d['forks']:
        if f['attr'] == 'ask' and f['item'].count('/') == 0:
            asks[f['item']] = (f['at'][:10], f['value'])
    for item, (at, q) in asks.items():
        ev.append({'at': at, 'kind': 'fork', 'who': '', 'text': f'{item}: {q}', 'src': REPO['forks'], 'ref': item})
    for a in d['asks']:
        ev.append({'at': a['date'], 'kind': 'longshot', 'who': '', 'text': f'{a["id"]} {a["ask"]} -> {a["outcome"]}',
                   'src': REPO['asks'], 'ref': a['id']})
    for p in d['prunings']:
        ev.append({'at': '', 'kind': 'pruned', 'who': '', 'text': f'{p["layer"]}: {p["closed_off"]} ({p["verdict"]})',
                   'src': REPO['prunings'], 'ref': p['id']})
    ev.sort(key=lambda e: e['at'], reverse=True)
    counts = {}
    for e in ev:
        counts[e['kind']] = counts.get(e['kind'], 0) + 1
    keep, per = [], {}
    for e in ev:  # the newest few of each kind keep the page small; counts say how many there are
        per[e['kind']] = per.get(e['kind'], 0) + 1
        if per[e['kind']] <= 14:
            keep.append(e)
    return keep, counts


def trials(rows):
    """The weekly games: right answers out of all, per family and round, from cloud-trials results."""
    t = {}
    for r in rows:
        k = (r['round'], r['family'])
        a = t.setdefault(k, {'round': r['round'], 'family': r['family'], 'right': 0, 'of': 0, 'models': set()})
        a['right'] += int(r['right'] or 0); a['of'] += int(r['of'] or 0); a['models'].add(r['model'])
    return [dict(v, models=sorted(v['models'])) for _, v in sorted(t.items())]


def bundle(d):
    homes = d['homes'] or {}
    pal = {p['community']: p for p in homes.get('palette', [])}
    em = {e['home']: e['emblem'] for e in d['emblems']}
    residents = {}
    for m in homes.get('members', []):
        residents.setdefault(m['community'], []).append({'name': m['name'], 'behind': m['behind'], 'role': m['role']})
    home_rows = [{'home': h['home'], 'name': h['home_name'], 'question': h['question'], 'keeps': h['keeps'],
                  'light': pal.get(h['home'], {}).get('light', '#888888'), 'dark': pal.get(h['home'], {}).get('dark', '#888888'),
                  'emblem': em.get(h['home'], ''), 'residents': residents.get(h['home'], [])} for h in homes.get('homes', [])]
    things = {t['id']: t for t in d['things']}
    ev, counts = backstage(d)
    out = {k: d[k] for k in OWN}
    out.update({
        'parts': [m['thing'] for m in d['members'] if m['page'] == 'mind-palace'],
        'things': {r['part']: {'title': things[r['part']]['title'], 'path': things[r['part']]['path'],
                               'one_line': things[r['part']]['one_line']} for r in d['rides'] if r['part'] in things},
        'promise_text': d['promise_text'], 'lanes': d['lanes'], 'moves': d['moves'], 'meters': d['meters'],
        'providers': [{k: p[k] for k in ('id', 'name', 'kind', 'status', 'base_url', 'model')} for p in d['providers']],
        'factors': [{k: f[k] for k in ('id', 'model_class', 'in_wh_per_1k_mid', 'out_wh_per_1k_mid')} for f in d['factors']],
        'trials': trials(d['trials']),
        'homes': home_rows, 'backstage': ev, 'backstage_counts': counts, 'synth_page': SYNTH_PAGE,
        'sources': {k: v for k, v in REPO.items()},
    })
    return out


def render(d):
    data = json.dumps(bundle(d), ensure_ascii=False, sort_keys=True, separators=(',', ':'))
    digest = hashlib.sha256(data.encode()).hexdigest()[:12]
    return ('// Generated by modules/home-window/build.py from rows. Change the rows and rerun; do not edit.\n'
            f'// digest {digest}\nwindow.WIN = {data};\n')


def main(argv):
    d = load()
    bad = check(d)
    for c, m in bad:
        print('FAIL', c, m)
    if bad:
        return 1
    text = render(d)
    if '--check' in argv:
        cur = open(OUT, encoding='utf-8').read() if os.path.exists(OUT) else ''
        if cur != text:
            print('FAIL window_rows.js is out of date: run python modules/home-window/build.py')
            return 1
        print('ok: rows pass C01-C09 and window_rows.js is current')
        return 0
    with open(OUT, 'w', encoding='utf-8') as f:
        f.write(text)
    print(f'wrote {os.path.relpath(OUT, ROOT)} ({len(text) // 1024} KB): {len(d["rides"])} rides for '
          f'{len([m for m in d["members"] if m["page"] == "mind-palace"])} Brain Carnival parts')
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
