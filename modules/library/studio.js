// Dataset library inside Studio. Each library dataset that carries a scientific-name column becomes a card in Build's
// "Start from a source" picker (ADAPT.source.add). Picking it turns Build into the library's workspace (ADAPT.kit):
// the taxonomy tree in the middle, the links on the left, and the source's key kinds as signals, so the rule row below
// brings the tree's controls onto the strip with its reason. Everything here is read from window.LIB, the rows
// library.py builds. Nothing loads if the adaptive workspace or the source picker is missing.
(function(){
'use strict';
const A = window.ADAPT, L = window.LIB;
if (!A || !A.source || !A.kit || !L || !window.TREE) return;
const esc = s => String(s == null ? '' : s).replace(/[&<>"']/g, c => ({'&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;'}[c]));
const uses = Object.fromEntries(L.licences.map(l => [l.licence, l.use]));
let tree = null, linksEl = null; const you = [];

// the kit's rows: one workspace, two panels, three tools and the rule that brings them
const views = L.views.slice().sort((a, b) => a.order - b.order);
const ROWS = {
  kit: 'library',
  workspaces: [{workspace: 'library', title: 'Dataset library', about: 'A library dataset linked to its taxonomy, drawn as a tree', main: 'tree'}],
  panels: [
    {panel: 'tree', title: 'Taxonomy tree', area: 'main', shown: '1', order: '1', about: 'Your species on the taxonomy they belong to'},
    {panel: 'links', title: 'Links to the taxonomy', area: 'left', shown: '1', order: '2', about: 'How each name linked, and the ones held for you'}
  ],
  tools: [
    {tool: 'lib-view', title: 'Tree view', icon: '🌳', kind: 'select', about: views.map(v => v.title).join(', ')},
    {tool: 'lib-scope', title: 'Scope', icon: '◎', kind: 'select', about: 'Your species alone, or every species with yours lit'},
    {tool: 'lib-size', title: 'Size by', icon: '▤', kind: 'select', about: 'Species under each branch, or your captures'}
  ],
  rules: [{rule: 'R-TAXON', when: 'taxon_name>=1', op: 'add', tools: 'lib-view|lib-scope|lib-size', place: 'strip', weight: '3',
           reason: 'The source you started from has a scientific-name column, so the taxonomy tree and its views apply'}]
};
const hooks = {
  mount: {
    tree: el => { const d = document.createElement('div'); el.appendChild(d); tree = TREE.mount(d, {data: L, onFocus: () => {}}); },
    links: el => { linksEl = el; paintLinks(); }
  },
  run: {'lib-view': v => tree && tree.view(v), 'lib-scope': v => tree && tree.scope(v), 'lib-size': v => tree && tree.size(v)},
  state: {'lib-view': () => tree ? tree.state.view : 'tidy', 'lib-scope': () => tree ? tree.state.scope : 'yours', 'lib-size': () => tree ? tree.state.size : 'species'},
  options: {
    'lib-view': () => views.map(v => [v.view, v.title]),
    'lib-scope': () => [['yours', 'Your species'], ['all', 'All in the taxonomy']],
    'lib-size': () => [['species', 'Species'], ['captures', 'Captures']]
  },
  shown: {tree: () => tree && tree.redraw()}
};

function paintLinks(){
  if (!linksEl) return;
  const held = L.links.filter(l => l.status !== 'linked');
  linksEl.innerHTML = `<p class="libst-note">${L.links.length - held.length} of ${L.links.length} names link by rule L1.</p>`
    + held.map(l => { const mine = you.filter(d => d.name === l.name).pop(), opts = [l.taxon].concat(l.suggest ? l.suggest.split('|') : []).filter(Boolean);
      return `<div class="libst-held"><b><i>${esc(l.name)}</i></b> <span>${mine ? 'decided by you' : esc(l.status)}</span><p>${esc(l.reason.split('. Recorded there')[0])}.</p>`
        + opts.map(o => `<button type="button" class="adib" data-libpick="${esc(o)}" data-libname="${esc(l.name)}" aria-pressed="${mine ? String(mine.taxon === o) : 'false'}">${o === l.taxon ? 'Keep' : 'Move to'} <i>${esc(o)}</i></button>`).join('')
        + (mine ? '<button type="button" class="adib" data-libundo>Undo</button>' : '') + '</div>'; }).join('')
    + L.links.map(l => `<div class="libst-link"><code>${esc(l.code)}</code> <i>${esc(l.name)}</i> <span>${esc(l.rule)}</span></div>`).join('');
}
document.addEventListener('click', e => {
  const b = e.target.closest && e.target.closest('[data-libpick],[data-libundo]'); if (!b || !tree) return;
  if (b.dataset.libpick){ you.push({name: b.dataset.libname, taxon: b.dataset.libpick, at: new Date().toISOString().slice(0, 19)}); tree.decide(b.dataset.libname, b.dataset.libpick); }
  else { const last = you.pop(); if (last){ const prev = you.filter(d => d.name === last.name).pop(); tree.decide(last.name, prev ? prev.taxon : null); } }
  paintLinks();
});

// one source card per library dataset with a scientific-name column whose licence lets us show it
L.library.filter(d => L.columns.some(c => c.dataset === d.dataset && c.kind === 'taxon_name') && /^derive/.test(uses[d.licence] || '') && d.format === 'csv' && d.status === 'approved' && d.dataset !== 'mdd')
  .forEach(d => A.source.add({
    source: 'lib:' + d.dataset, title: d.title + ' (library)', grain: '', kinds: L.columns.filter(c => c.dataset === d.dataset).map(c => c.kind).filter((k, i, a) => a.indexOf(k) === i && L.kinds.some(x => x.kind === k)),
    about: `From the dataset library: ${d.about.split('.')[0]}. Linked to ${(L.library.find(x => x.dataset === 'mdd') || {}).title || 'a taxonomy'} (${d.licence})`,
    start(){ if (!A.TOOLS['lib-view']) A.kit(ROWS, hooks); A.setWorkspace('library'); return true; }
  }));
window.LIBSTUDIO = {rows: ROWS, you, get tree(){ return tree; }};
})();
