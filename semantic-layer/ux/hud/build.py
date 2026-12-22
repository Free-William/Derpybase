"""HUD kit: check the rows and write hud_rows.js (window.HUD_ROWS) for any page that loads hud.js.

Every theme layer (colour, shape, visualization, frame, type, hover, motion, sound, density) is rows: options.csv
names the options, option_vars.csv holds what each one sets, suggests.csv says which options go well together
(a shape's colour defaults, in rank order), presets.csv names loadouts that pick one option per layer.
    python build.py          check and write hud_rows.js
    python build.py --check  check only (exit 1 on a failure)
"""
import csv
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
FEEL = os.path.join(os.path.dirname(HERE), 'feel', 'sound_packs.csv')
NAMES = ['layers', 'options', 'option_vars', 'suggests', 'presets', 'takes', 'vocab', 'parts']


def table(name):
    p = os.path.join(HERE, 'rows', name + '.csv')
    if not os.path.exists(p):
        return []
    with open(p, newline='', encoding='utf-8') as f:
        return list(csv.DictReader(f))


def hexrgb(c):
    c = c.strip().lstrip('#')
    if len(c) == 3:
        c = ''.join(x * 2 for x in c)
    return tuple(int(c[i:i + 2], 16) / 255 for i in (0, 2, 4))


def lum(c):
    f = [x / 12.92 if x <= 0.03928 else ((x + 0.055) / 1.055) ** 2.4 for x in hexrgb(c)]
    return 0.2126 * f[0] + 0.7152 * f[1] + 0.0722 * f[2]


def ratio(a, b):
    la, lb = sorted((lum(a), lum(b)), reverse=True)
    return (la + 0.05) / (lb + 0.05)


SAFE = re.compile(r'^[#\w\s.,()%"\'+\-:/|]*$')   # a value is a CSS value, never a rule: no ; { } < > or url(


def check(R):
    bad, notes = [], []
    layers = [r['layer'] for r in R['layers']]
    opts = {(r['layer'], r['id']): r for r in R['options']}
    takes = {r['take'] for r in R['takes']}
    for L in layers:
        if L != 'preset' and (L, 'look') not in opts:
            bad.append('H2 layer %s has no "look" option (follow the base look)' % L)
    for r in R['options']:
        if r['layer'] not in layers:
            bad.append('H1 option %s/%s names an unknown layer' % (r['layer'], r['id']))
        if r['take'] not in takes:
            bad.append('H8 option %s/%s names an unknown take %s' % (r['layer'], r['id'], r['take']))
        if r['gpu'] not in ('none', 'light', 'webgl2'):
            bad.append('H6 option %s/%s gpu must be none, light or webgl2' % (r['layer'], r['id']))
    V = {}
    for r in R['option_vars']:
        k = (r['layer'], r['option'])
        if k not in opts:
            bad.append('H5 var row for unknown option %s/%s' % k)
        if not (r['var'].startswith('--') or r['var'] in ('cat', 'seq', 'pack')):
            bad.append('H5 %s/%s sets %s: only CSS custom properties, cat, seq or pack' % (k + (r['var'],)))
        if not SAFE.match(r['value']) or 'url(' in r['value'].lower():
            bad.append('H5 %s/%s %s has characters a CSS value never needs' % (k + (r['var'],)))
        V.setdefault(k, {})[r['var']] = r['value']
    for (L, o), v in V.items():
        if L != 'color':
            continue
        bg, card = v['--bg'], v['--card']
        for fg, on, need in (('--ink', '--bg', 7), ('--sub', '--bg', 4.5), ('--ink', '--card', 4.5), ('--sub', '--card', 4.5),
                             ('--acc', '--bg', 3), ('--acc2', '--bg', 3)):
            q = ratio(v[fg], v[on])
            if q < need:
                bad.append('H3 colour %s: %s on %s is %.2f:1, needs %s:1' % (o, fg, on, q, need))
        if ratio(v['--bg'], v['--acc']) < 3:
            bad.append('H3 colour %s: chips print page colour on the accent, %.2f:1' % (o, ratio(v['--bg'], v['--acc'])))
        cat = v['cat'].split('|')
        for i, c in enumerate(cat[:6]):
            q = ratio(c, bg)
            if q < 3:
                bad.append('H3 colour %s: chart colour %d (%s) on the page is %.2f:1, the first six need 3:1' % (o, i + 1, c, q))
        low = [c for c in cat[6:] if ratio(c, bg) < 3]
        if low:
            notes.append('colour %s: %d late chart colours under 3:1 (used only past six groups)' % (o, len(low)))
    sugg_ok = set(opts)
    for r in R['suggests']:
        for k in ((r['from_layer'], r['from']), (r['to_layer'], r['to'])):
            if k not in sugg_ok:
                bad.append('H4 suggestion names unknown option %s/%s' % k)
    nogpu = 0
    for p in R['presets']:
        if p['take'] not in takes:
            bad.append('H8 preset %s names an unknown take' % p['id'])
        heavy = False
        for L in layers:
            if L == 'preset':
                continue
            if (L, p.get(L, '')) not in opts:
                bad.append('H1 preset %s: %s option %r does not exist' % (p['id'], L, p.get(L)))
            elif opts[(L, p[L])]['gpu'] == 'webgl2':
                heavy = True
        nogpu += not heavy
    if nogpu < 2:
        bad.append('H6 fewer than two loadouts work with no GPU')
    if os.path.exists(FEEL):
        with open(FEEL, newline='', encoding='utf-8') as f:
            packs = {r['pack'] for r in csv.DictReader(f)}
        for (L, o), v in V.items():
            if 'pack' in v and v['pack'] not in packs:
                bad.append('H7 sound %s uses pack %s, which feel/sound_packs.csv does not have' % (o, v['pack']))
    for r in R['vocab']:
        if r.get('layers'):
            for L in r['layers'].split('|'):
                if L not in layers:
                    bad.append('H9 vocab %s names unknown layer %s' % (r['term'], L))
        if r.get('state') not in ('has', 'partial', 'new', 'idea'):
            bad.append('H9 vocab %s state must be has, partial, new or idea' % r['term'])
    return bad, notes


def main():
    R = {n: table(n) for n in NAMES}
    bad, notes = check(R)
    for n in notes:
        print('note:', n)
    if bad:
        print('\n'.join(bad))
        print('%d failed' % len(bad))
        sys.exit(1)
    print('ok: %d layers, %d options, %d loadouts, %d suggestions, %d HUD terms'
          % (len(R['layers']) - 1, len(R['options']), len(R['presets']), len(R['suggests']), len(R['vocab'])))
    if '--check' in sys.argv:
        return
    with open(os.path.join(HERE, 'hud_rows.js'), 'w', encoding='utf-8', newline='\n') as f:
        f.write('/* Written by build.py from rows/*.csv: change the rows, not this file. */\n')
        f.write('window.HUD_ROWS=' + json.dumps(R, ensure_ascii=False, separators=(',', ':')) + ';\n')


if __name__ == '__main__':
    main()
