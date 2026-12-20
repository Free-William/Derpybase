"""Run from r2. Rebuild the offline pages from the incumbent and its rows."""
import csv, json, sys
from pathlib import Path
ux = Path('../../../../../semantic-layer/ux')
sys.path.insert(0, str(ux/'feel'))
from feel_rows import tables

j = ux/'journeys'
src = json.loads((j/'journeys.json').read_text())
rows = [p['a'] for p in src['items'] if not p['lead']]
objects = {}
for row in csv.DictReader((j/'rows/objects.csv').open()):
    o = objects.setdefault(row['entity'], {})
    a,v = row['attr'],row['value']
    if a == 'in_layer':
        o.setdefault(a, []).append(v)
    else:
        o[a] = v
assert len(rows)==src['summary']['patients']
for piece in ('V01','best'):
    path = Path(piece)
    path.mkdir(exist_ok=True)
    page = Path('studio.html').read_text()
    values = dict(MATERIALS=list(csv.DictReader(Path('materials.csv').open())), BEST=piece=='best', O=objects, DATA=rows, FEEL_ROWS=tables())
    scripts = 'window.'+';window.'.join(k+'='+json.dumps(v,separators=(',',':')).replace('</','<\\/') for k,v in values.items())+';'
    live = (j/'journeys.html').read_text() if piece=='V01' else ''
    page = page.replace('/*ROWS*/',scripts).replace('/*FEEL*/',(ux/'feel/feel.js').read_text()).replace('/*LIVE*/',json.dumps(live).replace('</','<\\/'))
    (path/'index.html').write_text(page)
