"""Build the hybrids gallery: one self-contained HTML page with every entry live.

python3 build.py [out.html]   (default: gallery.html beside this file)
Inlines rows.json, kit.js, entries/*.js, and the workbench (plan.js, studio.js, tab.css). Each entry renders in its
own card; an entry that throws shows its error in its card and the rest still draw. Each entry is its own <script>,
so one that doesn't parse leaves the others working. The "Build one yourself" workbench at the top mounts HStudio
with every entry, and each card's "Open in pieces" button loads its form there."""
import html, json, sys
from pathlib import Path

HERE = Path(__file__).resolve().parent

CSS = r"""
:root{color-scheme:light dark;
--bg:light-dark(#f6f5f2,#121216);--panel:light-dark(#ffffff,#1b1b22);--ink:light-dark(#1c1c21,#ececf1);--ink2:light-dark(#45454d,#b9b9c4);--muted:light-dark(#76767f,#8f8f9a);
--line:light-dark(#e4e2dc,#2d2d37);--line2:light-dark(#efede8,#24242c);--accent:light-dark(#4b3fd1,#9a92ff);--accent-soft:light-dark(#eeecff,#27244a);
--held:light-dark(#b4372b,#ff7d6e);--held-soft:light-dark(#fbe9e7,#3a1f1c)}
:root[data-theme=light]{color-scheme:light}
:root[data-theme=dark]{color-scheme:dark}
*{box-sizing:border-box;min-width:0}
html,body{margin:0}
body{background:var(--bg);color:var(--ink);font:15px/1.5 Inter,ui-sans-serif,system-ui,-apple-system,"Segoe UI",Roboto,sans-serif;overflow-x:clip}
button,select,input{font:inherit;color:inherit}
a{color:var(--accent)}
header.top{display:flex;align-items:center;gap:12px;flex-wrap:wrap;padding:9px max(16px,3vw);background:#16161c;color:#f2f2f5}
header.top small{color:#a8a8b8;font-size:13px}
header.top .tag{background:#f3c94b;color:#3a2b00;font-weight:700;font-size:12px;padding:2px 8px;border-radius:4px;margin-left:auto}
.wrap{max-width:1320px;margin:0 auto;padding:0 max(16px,3vw) 40px}
.intro{display:grid;grid-template-columns:minmax(0,1fr) minmax(0,1.15fr);gap:8px 40px;align-items:end;margin:28px 0 18px}
@media(max-width:900px){.intro{grid-template-columns:minmax(0,1fr)}}
h1{font-size:clamp(28px,4vw,42px);line-height:1.08;letter-spacing:-.02em;margin:0;text-wrap:balance}
.lede{font-size:16px;color:var(--ink2);margin:0;max-width:72ch}
.index{display:flex;flex-wrap:wrap;gap:6px;margin:0 0 16px}
.index a{border:1px solid var(--line);background:var(--panel);border-radius:999px;padding:6px 12px;font-size:14px;text-decoration:none;color:var(--ink)}
.index a:hover{border-color:var(--accent)}
.grid{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:16px}
@media(max-width:1000px){.grid{grid-template-columns:minmax(0,1fr)}}
.card{background:var(--panel);border:1px solid var(--line);border-radius:12px;padding:16px;display:flex;flex-direction:column;gap:8px;scroll-margin-top:12px}
.card.wide{grid-column:1/-1}
.card h2{font-size:20px;line-height:1.15;margin:0;letter-spacing:-.01em}
.by{font-size:13px;color:var(--muted)}
.by b{color:var(--ink2);font-weight:600}
.finding{margin:0;font-size:15px;color:var(--ink)}
.draw{position:relative;border:1px solid var(--line2);border-radius:8px;overflow:hidden}
.prompt{font-size:14px;color:var(--ink2);margin:0}
.prompt q{color:var(--ink);font-style:italic}
details{font-size:13px;color:var(--ink2)}
details summary{cursor:pointer;color:var(--muted)}
pre{font:12px/1.5 ui-monospace,SFMono-Regular,Menlo,Consolas,monospace;background:var(--line2);border-radius:8px;padding:10px 12px;overflow-x:auto;margin:6px 0 0;color:var(--ink)}
.needs{display:flex;flex-wrap:wrap;gap:4px}
.needs span{font-size:12px;background:var(--accent-soft);color:var(--accent);border-radius:999px;padding:1px 8px}
.err{color:var(--held);font:12px ui-monospace,monospace;padding:12px;white-space:pre-wrap}
svg text{font-size:12px;fill:var(--ink2);paint-order:stroke;stroke:var(--panel);stroke-width:3px;stroke-linejoin:round}
.hk-tip{position:fixed;pointer-events:none;z-index:9;background:var(--panel);border:1px solid var(--line);border-radius:8px;padding:8px 10px;font-size:13px;box-shadow:0 6px 18px rgba(0,0,0,.14);max-width:280px;display:none;color:var(--ink2)}
.hk-tip b{display:block;font-size:14px;color:var(--ink)}
.foot{color:var(--muted);font-size:13px;margin-top:24px}
.bench{margin:0 0 26px;scroll-margin-top:8px}
.bench h2{font-size:22px;letter-spacing:-.01em;margin:0 0 4px}
.bench>p{margin:0 0 10px;color:var(--ink2);max-width:80ch}
.openp{align-self:flex-start;border:1px solid var(--line);background:var(--bg);border-radius:8px;padding:5px 11px;font-size:13px;font-weight:600;cursor:pointer;color:var(--accent);display:inline-flex;gap:6px;align-items:center}
.openp:hover{border-color:var(--accent);background:var(--accent-soft)}
.openp:focus-visible{outline:2px solid var(--accent);outline-offset:2px}
.openp .soon{color:var(--muted);font-weight:400}
"""

BOOT = r"""
{
const data = JSON.parse(document.getElementById('hk-rows').textContent);
const K = HK.init(data);
K.PIPE = window.PIPE;   // pipeline.json, trimmed: the forms marked data: 'pipeline' read this, not the rows
K.HD = window.HD;       // record/hybrid-data.js: the real rows behind the hybrid-layer clips (scene-star, scene-hybrid)
K.TWO = window.TWO;     // starters/two-meanings.md: the five-row sample and its store rows (scene-same-total)
K.EXPL = window.EXPL;   // explain.html's data: one member's tall rows and claim lines (scene-reshape)
K.WORLDS = window.WORLDS;   // the modules picture's six worlds and the starters' index (scene-worlds)
K.PROC = window.PROC;   // the forks log's decisions and the process slices (scene-forest)
const esc = K.esc;
const list = HYBRIDS.slice();
document.getElementById('hk-count').textContent = list.length;
document.getElementById('hk-index').innerHTML = list.map(h => `<a href="#${esc(h.id)}">${esc(h.title)}</a>`).join('');
const grid = document.getElementById('hk-grid');
for (const h of list) {
  const c = document.createElement('article'); c.className = 'card' + (h.wide ? ' wide' : ''); c.id = h.id;
  const by = h.by || {};
  c.innerHTML = `<h2>${esc(h.title)}</h2><div class="by"><b>${esc(by.agent || '')}</b>${by.community ? ' · ' + esc(by.community) : ''}${by.model ? ' · ' + esc(by.model) : ''}</div>`
    + `<p class="finding">${esc(h.finding || '')}</p><div class="draw" style="height:${+h.height || 420}px"></div>`
    + `<p class="prompt">Ask for it: <q>${esc(h.prompt || '')}</q></p>`
    + `<details><summary>Recipe${h.needs && h.needs.length ? ' and what the UX still needs' : ''}</summary><pre>${esc(JSON.stringify(h.recipe || {}, null, 2))}</pre>${h.needs && h.needs.length ? `<div class="needs" style="margin-top:6px">${h.needs.map(n => `<span>${esc(n)}</span>`).join('')}</div>` : ''}</details>`;
  grid.appendChild(c);
  // load this form into the workbench at the top
  const ob = document.createElement('button'); ob.type = 'button'; ob.className = 'openp'; ob.dataset.open = h.id;
  ob.textContent = 'Open in pieces';
  if (!(h.slots && h.slots.length)) { const s = document.createElement('span'); s.className = 'soon'; s.textContent = '(pieces coming)'; ob.appendChild(s); }
  c.querySelector('.prompt').after(ob);
  try { h.render(c.querySelector('.draw'), K); }
  catch (e) { c.querySelector('.draw').innerHTML = `<div class="err">${esc(h.id)} failed to draw: ${esc(e && e.stack || e)}</div>`; console.error(h.id, e); }
}
// the workbench: every entry, buildable from pieces or from a prompt
const benchEl = document.getElementById('hk-studio');
try {
  const bench = window.HSTUDIO = HStudio.mount(benchEl, {K, hybrids: list, start: 'opus-scatter-net'});
  grid.addEventListener('click', e => {
    const b = e.target.closest('[data-open]'); if (!b) return;
    const card = document.getElementById(b.dataset.open), reduce = matchMedia('(prefers-reduced-motion: reduce)').matches;
    const to = () => { const top = document.getElementById('build').getBoundingClientRect().top + scrollY - 8; scrollTo({top: Math.max(0, top), behavior: reduce ? 'auto' : 'smooth'}); };
    bench.arrive(b.dataset.open, () => { card.scrollIntoView({behavior: reduce ? 'auto' : 'smooth', block: 'start'}); b.focus({preventScroll: true}); });
    to();
    const t = benchEl.querySelector('.hs-tab[aria-selected="true"]'); t && t.focus({preventScroll: true});
  });
} catch (e) { benchEl.textContent = 'The workbench failed to load: ' + (e && e.message || e); console.error(e); }
}
"""


def pipe_data():
    """pipeline.json trimmed to the fields the scene forms read (data: 'pipeline'), plus the output half of the hourglass
    exactly as architecture_bridge.py builds it. Same shapes as pipeline.json, so the whole file would work too."""
    p = json.loads((HERE.parent / 'pipeline.json').read_text(encoding='utf-8'))
    loaded = set(p['intake_batches'])
    arch = None
    try:
        sys.path.insert(0, str(HERE.parent))
        import architecture_bridge as ab
        a = ab.build()
        arch = {'surfaces': [{k: s[k] for k in ('id', 'name', 'short', 'tiny', 'rows', 'form')} for s in a['surfaces']],
                'layers': {k: {kk: v[kk] for kk in v if kk in ('name', 'col', 'fields', 'sample')} for k, v in a['layers'].items() if k != 'shared'},
                'shared': a['layers']['shared'], 'fields': a['fields'], 'outputs': a['outputs']}
    except Exception as e:  # the tower still draws without the output half
        print('architecture_bridge unavailable, hourglass output half will say so:', e)
    approvals = None
    try:   # the store's approval split exactly as tall_table_bridge.py computes it (the report "Approved facts only")
        sys.path.insert(0, str(HERE.parent))
        import tall_table_bridge as tb
        approvals = {k: int(v) for k, v in tb.build()['approvals'].items()}
    except Exception as e:
        print('tall_table_bridge unavailable, the approved-facts report will say so:', e)
    return {'generated': {'store_rows': p['generated']['store_rows']}, 'approvals': approvals, 'payers': p['payers'],
            'log': [{k: x[k] for k in ('batch', 'at', 'ok', 'kind', 'src', 'rows', 'admitted', 'held')} for x in p['log']],
            'outcomes': p['outcomes'], 'intake_batches': p['intake_batches'],
            'files': [{'file': f['file'], 'src': f['src'], 'kind': f['kind'], 'batch': f['batch'], 'rows': f['rows'], 'cols': [c['name'] for c in f['cols']]}
                      for f in p['files'] if f.get('batch') in loaded],
            'holds': [h[6] for h in p['holds']], 'pre_holds': [h['code'] for h in p['pre_holds']],
            'terms': [t[0] for t in p['terms']], 'wiki': list(p['wiki']), 'known': p['known'],
            'cutoffs': [{'cutoff_id': c['cutoff_id'], 'as_of_utc': c['as_of_utc']} for c in p['cutoffs']], 'arch': arch}


def process_data():
    """The slices-and-trees scene: every decision in the forks log (modules/forks/rows/log.csv) folded to its last value per
    attribute, with each option's verdict history kept, plus the slices (which pull request joined each writer's work) and the
    saved options that wait on another slice, from semantic-layer/ux/rows/process."""
    import csv
    root = HERE.parents[2]
    sys.path.insert(0, str(root / 'semantic-layer' / 'rowkit'))
    import rowkit
    R = rowkit.Rows(str(root / 'semantic-layer' / 'ux' / 'rows' / 'process'))
    decisions, order = {}, []
    with open(root / 'modules' / 'forks' / 'rows' / 'log.csv', encoding='utf-8', newline='') as f:
        for r in csv.DictReader(f):
            item = r['item']
            if not item.startswith('fork:'):
                continue
            did, _, opt = item[5:].partition('/')
            d = decisions.get(did)
            if d is None:
                d = decisions[did] = {'id': did, 'by': r['by'], 'at': r['at'], 'opts': {}}
                order.append(did)
            if opt:
                o = d['opts'].setdefault(opt, {'id': opt, 'at': r['at'], 'verdicts': []})
                if r['attr'] == 'verdict':
                    o['verdicts'].append([r['at'], r['value']])
                o[r['attr']] = r['value']
            else:
                d[r['attr']] = r['value']
    keep = ('id', 'by', 'at', 'ask', 'area', 'stakes', 'status', 'chose', 'why', 'origin', 'picked_by', 'human_pick', 'human_why', 'pick_receipt')
    okeep = ('id', 'at', 'label', 'depth', 'verdict', 'verdicts', 'revisit_if', 'result')
    out = []
    for did in order:
        d = decisions[did]
        x = {k: d[k] for k in keep if k in d}
        x['opts'] = [{k: o[k] for k in okeep if k in o} for o in d['opts'].values()]
        out.append(x)
    # the lookahead trees (modules/terrain): sealed forecasts of likely next asks, walked a few levels deep before the work
    T = root / 'modules' / 'terrain' / 'rows'
    rd = lambda n: list(csv.DictReader(open(T / n, encoding='utf-8', newline='')))
    walked = {w['node'] for w in rd('walks.csv')}
    finds = rd('finds.csv')
    late = {}
    for f in finds:
        if f['late'] == 'yes':
            for nid in [f['node']] + f['evidence'].split():
                late[nid] = late.get(nid, 0) + 1
    sealed = {}
    for x in rd('seals.csv'):
        sealed.setdefault(x['tree'], x['sealed_at'])
    trees = []
    for tree in ('groovy', 'studio'):
        nodes = [{'id': n['id'], 'parent': n['parent'], 'depth': int(n['depth'] or 0), 'p': float(n['p'] or 0), 'ask': n['ask'][:140],
                  'walked': n['id'] in walked, 'late': late.get(n['id'], 0)} for n in rd('nodes.csv') if n['tree'] == tree]
        trees.append({'tree': tree, 'sealed': sealed[tree], 'nodes': nodes, 'finds': sum(1 for f in finds if f['node'] == tree or f['node'].split('.')[0] == tree[0]),
                      'late': sum(1 for f in finds if f['late'] == 'yes' and (f['node'] == tree or f['node'].split('.')[0] == tree[0]))})
    links = [dict(a, found=next((f['said'] for f in finds if f['said'].startswith(a['said'])), None)) for a in R.table('ahead')]
    return {'decisions': out, 'slices': R.table('slices'), 'waits': R.table('waits'), 'ahead': {'trees': trees, 'links': links}, 'kinds': R.table('kinds')}


def hybrid_data():
    """record/hybrid-data.js as the object it assigns to window.HD (made by record/extract_hybrid.js from studio.html)."""
    src = (HERE.parent / 'record' / 'hybrid-data.js').read_text(encoding='utf-8')
    return json.loads(src[src.index('window.HD = ') + len('window.HD = '):].rstrip().rstrip(';'))


def two_meanings():
    """The five-row sample, the store rows R1 to R14 and the report date, read from starters/two-meanings.md."""
    import re
    md = (HERE.parents[2] / 'starters' / 'two-meanings.md').read_text(encoding='utf-8')
    csv = md.split('customer,last_order,contract_end\n', 1)[1].split('```', 1)[0].strip().splitlines()
    customers = []
    for i, line in enumerate(csv, 1):
        name, lo, ce = line.split(',')
        customers.append({'row': i, 'name': name, 'last_order': lo, 'contract_end': ce})
    store = []
    for line in md.splitlines():
        if re.match(r'^R\d+\s+\|', line):
            c = [x.strip() for x in line.split('|')]
            store.append({'id': c[0], 'thing': c[1], 'attr': c[2], 'value': c[3], 'source': c[4], 'origin': c[5], 'approval': c[6]})
    return {'customers': customers, 'store': store}


def _js_literal(src, i=0):
    """Reads one JavaScript array/object/string/number literal from src at i (single-quoted strings, bare keys). Returns (value, next index)."""
    import re
    while src[i].isspace():
        i += 1
    c = src[i]
    if c == '[':
        out, i = [], i + 1
        while True:
            while src[i].isspace() or src[i] == ',':
                i += 1
            if src[i] == ']':
                return out, i + 1
            v, i = _js_literal(src, i)
            out.append(v)
    if c == '{':
        out, i = {}, i + 1
        while True:
            while src[i].isspace() or src[i] == ',':
                i += 1
            if src[i] == '}':
                return out, i + 1
            k = re.compile(r'[A-Za-z_]\w*').match(src, i)
            i = k.end()
            while src[i] in ': ':
                i += 1
            out[k.group()], i = _js_literal(src, i)
    if c in "'\"":
        out, i = '', i + 1
        while src[i] != c:
            if src[i] == '\\':
                i += 1
                out += {'n': '\n', 't': '\t'}.get(src[i], src[i])
            else:
                out += src[i]
            i += 1
        return out, i + 1
    m = re.compile(r'-?\d+(?:\.\d+)?').match(src, i)
    return float(m.group()) if '.' in m.group() else int(m.group()), m.end()


WORLD_FILES = {'Cool Critters': 'cool-critters', 'Deck workbench': 'deck-workbench', 'Campaign wiki': 'campaign-wiki',
               'Family reunion': 'family-reunion', 'Messy spreadsheet': 'messy-spreadsheet', 'Healthcare flagship': 'healthcare-flagship'}


def worlds_data():
    """The modules picture's six worlds (docs/images/src/modules_visual.html's own list M, read as data), the starters' index
    (starters/README.md's table), the sample the messy-spreadsheet world counts, and the stage-A claim row the last world shows."""
    import csv, io, re
    root = HERE.parents[2]
    html = (root / 'docs/images/src/modules_visual.html').read_text(encoding='utf-8')
    a = html.index('const M=[') + len('const M=')
    worlds, _ = _js_literal(html, a)
    also = re.search(r'Also: ([^<]*?), and <b>invent your own</b>', html).group(1).split(', ')
    index = []
    for line in (root / 'starters/README.md').read_text(encoding='utf-8').splitlines():
        m = re.match(r'^\| \[(\*\*)?(.+?)(\*\*)?\]\(([\w-]+)\.md\) \| (.*?) \| (.*?) \| (.*?) \|$', line)
        if m:
            index.append({'name': m.group(2), 'file': m.group(4) + '.md', 'for': m.group(5), 'refusal': m.group(6), 'level': m.group(7)})
    for w in worlds:
        stem = WORLD_FILES[w['n']]
        w['slug'] = stem
        w['file'] = 'data/stage-a/inputs/bb_claims_header_2024Q1.csv' if stem == 'healthcare-flagship' else f'starters/{stem}.md'
    md = (root / 'starters/messy-spreadsheet.md').read_text(encoding='utf-8')
    block = md.split('## A sample to start from', 1)[1].split('```')[1].strip().splitlines()
    claim = next(csv.DictReader(io.StringIO((root / 'data/stage-a/inputs/bb_claims_header_2024Q1.csv').read_text(encoding='utf-8'))))
    keep = ('source_row_id', 'claim_id', 'version_no', 'claim_form', 'bill_kind', 'statement_from', 'total_billed', 'total_paid', 'admit_date')
    return {'worlds': worlds, 'also': also, 'index': index, 'sample_rows': len(block) - 1, 'claim': {k: claim[k] for k in keep}}


def explain_data():
    """The reshape and shape boards' rows, as explain_bridge.py wrote them into explain.html (const D = {...})."""
    t = (HERE.parent / 'explain.html').read_text(encoding='utf-8')
    D, _ = json.JSONDecoder().raw_decode(t, t.index('const D = ') + len('const D = '))
    return {'payers': D['payers'], 'store_rows': D['store_rows'], 'kernel': D['kernel'], 'reshape': D['reshape'], 'shape': D['shape']}


def main(out=None):
    out = Path(out) if out else HERE / 'gallery.html'
    entries = sorted((HERE / 'entries').glob('*.js'))
    order = json.loads((HERE / 'order.json').read_text(encoding='utf-8')) if (HERE / 'order.json').exists() else []
    entries.sort(key=lambda p: (order.index(p.stem) if p.stem in order else len(order), p.stem))
    rows = (HERE / 'rows.json').read_text(encoding='utf-8')
    kit = (HERE / 'kit.js').read_text(encoding='utf-8')
    safe = lambda t: t.replace('</script', '<\\/script')
    js = '\n'.join(f'<script>// ---- {p.name}\n' + safe(p.read_text(encoding='utf-8')) + '</script>' for p in entries)
    bench_js = safe((HERE / 'plan.js').read_text(encoding='utf-8')) + '\n' + safe((HERE / 'studio.js').read_text(encoding='utf-8'))
    tab_css = (HERE / 'tab.css').read_text(encoding='utf-8')
    pipe = safe(json.dumps(pipe_data(), separators=(',', ':')))
    hd = safe(json.dumps(hybrid_data(), separators=(',', ':')))
    two = safe(json.dumps(two_meanings(), separators=(',', ':')))
    expl = safe(json.dumps(explain_data(), separators=(',', ':')))
    worlds = safe(json.dumps(worlds_data(), separators=(',', ':')))
    proc = safe(json.dumps(process_data(), separators=(',', ':')))
    page = f"""<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>Hybrids gallery</title>
<link rel="preconnect" href="https://fonts.googleapis.com"><link href="https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700&display=swap" rel="stylesheet">
<style>{CSS}</style><style>{tab_css}</style></head><body>
<header class="top"><b>DERPYBase Studio</b><small>Network and chart hybrids</small><span class="tag">Invented data</span></header>
<div class="wrap">
<div class="intro"><h1>Network and chart hybrids, one from each of us</h1>
<p class="lede"><span id="hk-count"></span> hybrids, each made independently by a different agent and model, ten drawn from the same 785 claim rows and six scenes drawn from the repo's own pipeline counts, clips and figures. Every card carries its recipe in one shared format and the sentence you'd type to get it, so Studio's pieces, or an AI driving them, can build it again.</p></div>
<section class="bench" id="build" aria-labelledby="build-h"><h2 id="build-h">Build one yourself</h2>
<p>Pick a form, then click any piece of its sentence to change it, or describe the view you want and watch the pieces snap in. A piece that won’t fit says why and offers the fix.</p>
<div id="hk-studio"></div></section>
<nav class="index" id="hk-index"></nav>
<div class="grid" id="hk-grid"></div>
<p class="foot">Invented data: synthetic claims from the DERPYBase demo store at its final cutoff (settled and held chains, voids dropped, dollars). Held chains are never counted as paid. Source: semantic-layer/ux/hybrids. The placement board that started this round, where one sentence of fields turns a network into a scatter, arc diagram or grid, is on the <a href="https://claude.ai/artifact/KYcDwmY8iZZZtjZkYh8Lv1">hybrids lab page</a>.</p>
</div>
<script type="application/json" id="hk-rows">{rows}</script>
<script>window.PIPE = {pipe};</script>
<script>window.HD = {hd}; window.TWO = {two}; window.EXPL = {expl}; window.WORLDS = {worlds}; window.PROC = {proc};</script>
<script>{kit}</script>
{js}
<script>{bench_js}</script>
<script>{BOOT}</script>
</body></html>"""
    out.write_text(page, encoding='utf-8')
    print(f'{len(entries)} entries -> {out}')


if __name__ == '__main__':
    main(*sys.argv[1:])
