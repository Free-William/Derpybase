#!/usr/bin/env python3
"""Catalogue the music library datasets: one row per piece (rows/pieces.csv), so a player such as Groovy can list and
pick a piece without downloading everything. The pieces stay where they live (inside the music21 wheel on PyPI); the
library keeps the pointer, the pinned sha256, and for each piece its path inside the archive, title, key, metre, voices
and bar count. Reading a piece's header is the one thing rows can't do, so it is the only code here.
Run: python3 modules/library/music.py
"""
import csv, io, os, re, sys, zipfile
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import library as L

FIFTHS = {-7: 'Cb', -6: 'Gb', -5: 'Db', -4: 'Ab', -3: 'Eb', -2: 'Bb', -1: 'F', 0: 'C', 1: 'G', 2: 'D', 3: 'A', 4: 'E', 5: 'B', 6: 'F#', 7: 'C#'}
MINOR = {-7: 'Ab', -6: 'Eb', -5: 'Bb', -4: 'F', -3: 'C', -2: 'G', -1: 'D', 0: 'A', 1: 'E', 2: 'B', 3: 'F#', 4: 'C#', 5: 'G#', 6: 'D#', 7: 'A#'}
FIELDS = ['dataset', 'path', 'title', 'key', 'meter', 'voices', 'bars', 'format']


def musicxml_head(data, path):
    if path.endswith('.mxl'):
        z = zipfile.ZipFile(io.BytesIO(data)); x = [n for n in z.namelist() if n.endswith(('.xml', '.musicxml')) and not n.startswith('META')][0]; data = z.read(x)
    t = data.decode('utf-8', 'replace')
    title = (re.search(r'<movement-title>([^<]*)', t) or re.search(r'<work-title>([^<]*)', t) or [None, ''])[1].strip()
    f = re.search(r'<fifths>(-?\d+)</fifths>', t); mode = (re.search(r'<mode>(\w+)</mode>', t) or [None, 'major'])[1]
    key = ((MINOR if mode == 'minor' else FIFTHS).get(int(f.group(1)), '?') + (' minor' if mode == 'minor' else ' major')) if f else ''
    b, bt = re.search(r'<beats>(\d+)</beats>', t), re.search(r'<beat-type>(\d+)</beat-type>', t)
    parts = len(re.findall(r'<score-part ', t)); first = t.find('<part '); end = t.find('</part>', first)
    bars = len(re.findall(r'<measure ', t[first:end])) if first >= 0 else 0
    return {'title': title, 'key': key, 'meter': f'{b.group(1)}/{bt.group(1)}' if b and bt else '', 'voices': str(parts), 'bars': str(bars), 'format': 'musicxml'}


def abc_heads(data):
    t = data.decode('latin-1'); out = []
    for tune in re.split(r'\n(?=X:)', t):
        if not tune.strip().startswith('X:'): continue
        g = lambda k: (re.search(rf'^{k}:\s*(.*)$', tune, re.M) or [None, ''])[1].strip()
        body = '\n'.join(l for l in tune.split('\n') if not re.match(r'^[A-Za-z]:', l))
        out.append({'title': g('T'), 'key': g('K'), 'meter': g('M').replace('C|', '2/2').replace('C', '4/4'), 'voices': '1', 'bars': str(max(0, body.count('|') - body.count('||'))), 'format': 'abc'})
    return out


def catalogue(lib=None):
    lib = lib or L.Lib(); rows = []
    for d in [r for r in lib.t['datasets'] if r['format'] == 'zip' and r['status'] == 'approved']:
        st = L.fetch(lib, d['dataset']); L.pin(lib, st['receipt'])
        prefix = next(s['arg'] for s in lib.t['recipes'] if s['dataset'] == d['dataset'] and s['op'] == 'zip-members')
        z = zipfile.ZipFile(io.BytesIO(st['zip']))
        for n in sorted(x for x in z.namelist() if x.startswith(prefix) and x.endswith(('.mxl', '.xml', '.musicxml', '.abc'))):
            if n.endswith('.abc'):
                for i, h in enumerate(abc_heads(z.read(n))): rows.append(dict(h, dataset=d['dataset'], path=n + (f'#X{i + 1}' if i else '')))
            else:
                h = musicxml_head(z.read(n), n); base = os.path.basename(n).rsplit('.', 1)[0]
                if not h['title'] or h['title'].endswith(('.mxl', '.xml')): h['title'] = 'Chorale ' + base.upper().replace('BWV', 'BWV ') if base.lower().startswith('bwv') else base
                rows.append(dict(h, dataset=d['dataset'], path=n))
    L.write_rows('pieces', rows, FIELDS)
    return rows


if __name__ == '__main__':
    r = catalogue(); by = {}
    for x in r: by[x['dataset']] = by.get(x['dataset'], 0) + 1
    print('rows/pieces.csv:', ', '.join(f'{k} {v}' for k, v in by.items()))
