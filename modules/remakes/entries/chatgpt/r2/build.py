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

# The round-one snapshots embed the source rows and field dictionaries
# produced by ../build.py. Share the same shelf, focus and lighting code.
for piece in ('V03','V06'):
    snapshot = (Path('..')/piece/'index.html').read_text()
    d = json.JSONDecoder().raw_decode(snapshot.split('const D=',1)[1])[0]
    assert d['id']==piece
    base = Path('studio.html').read_text()
    def section(start,end):
        return base[base.index(start):base.index(end,base.index(start))]
    page = base.split('const entries=')[0].replace('Journey lab',d['title'])
    page = page.replace('<table></table>', '<div style="overflow:auto"><table></table></div>')
    page = page.replace("</style>", "#slots button,small{min-width:0;overflow-wrap:anywhere}@media(max-width:600px){#slots{grid-template-columns:1fr}}</style>")
    if piece=='V03':
        page = page.replace(section('<footer>','<span id="engine">'),'<footer>Gapminder Fast Track · Country × year · Public estimates ')
    else:
        page = page.replace('One row per patient','Annual coverage groups')
    scripts = 'window.D='+json.dumps(d,separators=(',',':')).replace('</','<\\/')+';window.FEEL_ROWS='+json.dumps(tables())+';'
    page = page.replace('/*ROWS*/',scripts).replace('/*FEEL*/',(ux/'feel/feel.js').read_text())
    setup, render = Path('compare.js').read_text().split('function render(){')
    page += setup
    page += section('function library()', 'const material=').replace("BEST&&i?", "W||i?")
    page += section('function mark(', 'function ribbons(')
    page += section('function renderer()', 'function render()').replace('},f));','},t));')
    page += 'function render(){' + render
    page += section(" svg.setAttribute('viewBox'", "id('chapter').textContent").replace(
        "fmt(data.length)+' patients · '+(BEST?'Choose a row to compare means.':'Select a ribbon to trace a split.')", 'summary'
    ).replace('if(FEEL.on(\'view_fade\'))', "if(!W&&FEEL.on('view_fade'))")
    page = page.replace("g.style.transformBox='fill-box'", "g.style.transformBox='fill-box';g.style.transformOrigin='center'").replace("scaleX(.03)", "translateY(5px)").replace("scaleX(1)", "translateY(0)")
    page += section('function settings()', "id('clock').hidden")
    page += "id('reset').onclick=reset;reset();settings()</script></html>"
    Path(piece).mkdir(exist_ok=True)
    (Path(piece)/'index.html').write_text(page)
