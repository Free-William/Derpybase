# SPDX-License-Identifier: Apache-2.0
# DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
"""Build the Groovy ride's DAW page from rows.

    python3 modules/groovy/ride/build.py [--upto s1-04] [--out PATH] [--check]

Reads rows/widgets.csv (every kind of control) and rows/daw/*.csv (the song, the mixer, the panel layout), checks them,
and writes daw.html with everything inside. --upto writes the snapshot of the ride at that step: only tracks and panel
rows whose step is at or before it. --check stops at the first broken row and names it."""
import argparse, csv, glob, json, os, re, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', '..', 'semantic-layer', 'ux', 'pagekit'))
import pagekit  # noqa: E402  (the one page filler: safe JSON inside <script>)

HERE = os.path.dirname(os.path.abspath(__file__))


class RowError(Exception):
    pass


def table(p):
    with open(p, newline='', encoding='utf-8') as f:
        out = []
        for n, r in enumerate(csv.DictReader(f), start=2):
            if None in r:   # more cells than the header: usually an unquoted comma
                raise RowError(f"{os.path.relpath(p, HERE)} line {n}: more cells than the header has columns (an unquoted comma?)")
            out.append({k: (v or '').strip() for k, v in r.items()})
        return out


def load():
    rows = {'widgets': table(os.path.join(HERE, 'rows', 'widgets.csv'))}
    for p in sorted(glob.glob(os.path.join(HERE, 'rows', 'daw', '*.csv')) + glob.glob(os.path.join(HERE, 'rows', 'stage3', '*.csv'))):
        rows[os.path.basename(p)[:-4]] = table(p)
    return rows


def check(R):
    bad = []
    kinds = {w['kind'] for w in R['widgets']}
    fams = {'rotary', 'linear', 'pad', 'keys', 'number', 'plot', 'grid'}
    params = {p['param'] for p in R['params']}
    for w in R['widgets']:
        if w['family'] not in fams: bad.append(f"widgets.csv {w['kind']}: family {w['family']!r} has no renderer")
        if not re.fullmatch(r's\d+-\d+', w['step']): bad.append(f"widgets.csv {w['kind']}: step {w['step']!r}")
    for r in R['panel']:
        if r['kind'] not in kinds: bad.append(f"panel.csv {r['id']}: kind {r['kind']!r} is not a widget row")
        for b in r['binds'].split('|'):
            tab = b.split('.')[0]
            if tab in ('inst', 'strip', 'song', 'play') and b not in params and not b.startswith(('song.clips', 'song.notes', 'song.automation', 'song.scenes', 'song.routes', 'song.inserts', 'song.credits', 'play.pads', 'play.keys', 'play.chords')):
                bad.append(f"panel.csv {r['id']}: binds {b!r} has no params row")
    # numbers that must be numbers, in range (Rivet's breaks B13 to B17)
    def numeric(file, key, row, col, lo=None, hi=None, blank=False):
        v = row.get(col, '')
        if v == '' and blank: return
        try: x = float(v)
        except ValueError: bad.append(f"{file} {key}: {col} {v!r} is not a number"); return
        if (lo is not None and x < lo) or (hi is not None and x > hi): bad.append(f"{file} {key}: {col} {v} is outside {lo} to {hi}")
    song = {r['key']: r for r in R['song']}
    for k, lo, hi in (('tempo', 30, 300), ('bars', 1, 512), ('swing', 50, 75)):
        if k not in song: bad.append(f"song.csv: no {k} row")
        else: numeric('song.csv', k, song[k], 'value', lo, hi)
    for n in R['notes']:
        key = f"pattern {n['pattern']} step {n['step']}"
        numeric('notes.csv', key, n, 'step', 0, 15); numeric('notes.csv', key, n, 'len', 0.25, 64); numeric('notes.csv', key, n, 'pitch', 0, 127)
        numeric('notes.csv', key, n, 'vel', 1, 127); numeric('notes.csv', key, n, 'prob', 0, 1, True); numeric('notes.csv', key, n, 'ratchet', 1, 8, True)
    for c in R['clips']:
        numeric('clips.csv', c['clip'], c, 'bar', 0); numeric('clips.csv', c['clip'], c, 'bars', 1)
    for a in R['automation']:
        numeric('automation.csv', a['param'], a, 'bar', 0); numeric('automation.csv', a['param'], a, 'value')
    unused = kinds - {r['kind'] for r in R['panel']} - {w['kind'] for w in R['widgets'] if w.get('inside')}
    for w in R['widgets']:
        if w.get('inside') and w['inside'] not in kinds: bad.append(f"widgets.csv {w['kind']}: inside {w['inside']!r} is not a widget")
    for k in sorted(unused): bad.append(f"widgets.csv {k}: no panel row places it, so the DAW never shows it")
    tracks = {t['track'] for t in R['tracks']}
    pats = {n['pattern'] for n in R['notes']}
    for c in R['clips']:
        if c['track'] not in tracks: bad.append(f"clips.csv {c['clip']}: track {c['track']!r}")
        if c['pattern'] not in pats: bad.append(f"clips.csv {c['clip']}: pattern {c['pattern']!r} has no notes")
    for s in R['scenes']:
        for t in tracks:
            if s.get(t) and s[t] not in pats: bad.append(f"scenes.csv {s['scene']}: {t} plays {s[t]!r}, which has no notes")
    return bad


def build(upto='', out=None):
    try:
        R = load()
    except RowError as e:
        print(e); sys.exit(1)
    bad = check(R)
    if bad:
        print('\n'.join(bad)); sys.exit(1)
    page = open(os.path.join(HERE, 'daw.html'), encoding='utf-8').read()
    css = open(os.path.join(HERE, 'daw.css'), encoding='utf-8').read()
    js = '\n'.join(open(os.path.join(HERE, f), encoding='utf-8').read() for f in ('daw.js', 'stage2.js', 'playback.js'))
    data = 'window.DAW_ROWS=' + pagekit.js(R, separators=(',', ':')) + ';window.DAW_UPTO=' + pagekit.js(upto) + ';'
    page = page.replace('/*CSS*/', css).replace('/*ROWS*/', data).replace('/*JS*/', js.replace('</script', '<\\/script'))
    out = out or os.path.join(HERE, 'daw.html'.replace('daw.html', 'groovy-daw.html'))
    with open(out, 'w', encoding='utf-8') as f: f.write(page)
    return out


if __name__ == '__main__':
    a = argparse.ArgumentParser(); a.add_argument('--upto', default=''); a.add_argument('--out'); a.add_argument('--check', action='store_true')
    o = a.parse_args()
    if o.check:
        try: b = check(load())
        except RowError as e: b = [str(e)]
        print('\n'.join(b) or 'rows ok'); sys.exit(1 if b else 0)
    print(build(o.upto, o.out))
