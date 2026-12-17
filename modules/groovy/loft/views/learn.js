// SPDX-License-Identifier: Apache-2.0
// DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
//
// Groovy, go learn: the plain studio knows only basic Derpish. Ask it for something musical and it reads your words
// against basic Derpish's own word list; the words it doesn't have are looked up in the packs it could learn. When a
// pack covers them, it goes and learns that pack, and the pack's whole kit comes in at that moment: its rows (sounds,
// rules, dials) and its UX collections (piano keyboard, step grid, mixer, routing...), each a panel row. Nothing music
// is loaded before that. Words come from modules/derpish/rows/lexicon.csv; the stand-in music pack is learn/ (pack.csv, lexicon.csv, kits.csv).
// If the Derpish module puts window.DERPISH.understand/learn in the page, those are used instead of the stand-in here.
'use strict';
(function(){
const LOFT = window.LOFT, D = window.LOFT_DERPISH; if (!LOFT || !D || !window.LOFT_BUILD) return;
const h = LOFT.h, FEEL = window.FEEL || {}, sleep = ms => new Promise(r => setTimeout(r, LOFT.calm && LOFT.calm() ? Math.min(ms, 120) : ms));
const CORE = new Set(D.core.map(w => w.toLowerCase()));
// the stand-in: the same shape the Derpish module exposes (understand -> known, unknown, packs; learn -> the pack's rows)
const STAND = {
  understand(text){ const words = (text.toLowerCase().match(/[a-z][a-z']*/g) || []).map(w => w.replace(/'s$/, ''));
    const known = [], unknown = [], packs = {}, by = {};
    words.forEach(w => { if (CORE.has(w)){ known.push(w); return; } unknown.push(w);
      Object.keys(D.packs).forEach(p => { if (D.packs[p].words.some(x => x.word === w)){ (packs[p] = packs[p] || []).push(w); by[w] = p; } }); });
    return {known, unknown, packs: Object.keys(packs), covers: packs, by}; },
  learn(id){ return D.packs[id]; }
};
// the Derpish module's hook (PR 407, modules/derpish/views/derpish-learn.js) answers learn() with {pack, info, rows, kits:[{id:'kit:x', where}]};
// read it into the shape below, matching each kit to Groovy's panel by its name (kit:piano-keyboard -> the instrument panel)
const LOCAL = Object.values(D.packs).flatMap(p => p.kits);
function norm(id, L){ if (!L) return null; if (L.words && L.kits && L.kits[0] && L.kits[0].panel) return L;
  const kits = (L.kits || []).map(k => { const name = String(k.id || k.kit || '').replace(/^kit:/, ''), mine = LOCAL.find(x => x.kit === name) || {};
    return Object.assign({}, mine, {kit: name, label: mine.label || (k.collection ? k.collection[0].toUpperCase() + k.collection.slice(1) : name), panel: mine.panel || String(k.where || '').split('#')[1].split(/[ .]/)[0], about: k.why || mine.about || '', brings: k.brings != null ? k.brings : (mine.brings || '')}); }).filter(k => k.panel);   // brings: from the pack's own ux rows (PR 407) when it has them
  return {name: (L.info && L.info.name) || id, about: (L.info && (L.info.says || L.info.about)) || '', words: (L.rows || []).filter(r => /terms|lexicon|word/.test(r.table)).map(r => ({word: r.row.term || r.row.word, means: r.row.means})), kits}; }
const DX = () => (window.DERPISH && window.DERPISH.understand && window.DERPISH.learn) ? {understand: t => window.DERPISH.understand(t, learned ? [learned] : []), learn: id => norm(id, window.DERPISH.learn(id))} : STAND;
const bare = () => !LOFT.R.panels.some(p => p.panel === 'arrange');
let learned = null, card = null;

function close(){ if (card){ card.remove(); card = null; } }
async function ask(text){
  close(); const u = DX().understand(text), packs = u.packs || [];
  card = h('div.ln-card', {role: 'status', 'aria-live': 'polite'});
  const head = h('h3', {text: 'Reading your ask in basic Derpish'}), chips = h('p.ln-words'), say = h('p.ln-say'), kits = h('div.ln-kits'), bar = h('div.ln-bar', {}, h('i'));
  card.append(h('button.ln-x', {type: 'button', 'aria-label': 'Close', text: '✕', onclick: close}), head, chips, say, bar, kits);
  document.querySelector('.lf-app').appendChild(card);
  const all = (text.match(/[A-Za-z][A-Za-z']*/g) || []), unk = new Set((u.unknown || []).map(w => String(w).toLowerCase()));
  for (const w0 of all){ const w = w0.toLowerCase().replace(/'s$/, ''), p = u.by ? u.by[w] : (unk.has(w) && packs.length ? packs[0] : null);
    chips.appendChild(h('span.ln-w' + (CORE.has(w) ? '.ln-known' : p ? '.ln-pack' : '.ln-skip'), {text: w0, title: CORE.has(w) ? 'basic Derpish' : p ? 'not basic Derpish: in the ' + p + ' pack' : 'not basic Derpish and in no pack: read past'}));
    await sleep(45); }
  if (!packs.length){ say.textContent = 'Every word I need is basic Derpish, so I don\'t need to learn anything for this.'; return {learned: null, understand: u}; }
  const p = packs[0], miss = u.covers ? u.covers[p] : (u.unknown || []).filter(w => !/^(a|the)$/.test(w));
  say.textContent = 'Not basic Derpish: ' + [...new Set(miss)].join(', ') + '. They\'re in the ' + p + ' pack. Going to learn it…';
  card.classList.add('ln-going'); FEEL.play && FEEL.play('pick'); await sleep(1400);
  const pack = DX().learn(p); if (!pack){ say.textContent = 'I couldn\'t find the ' + p + ' pack.'; return {learned: null, understand: u}; }
  if (!bare()){ say.textContent = 'The ' + p + ' pack is already learned.'; card.classList.remove('ln-going'); return {learned: p, understand: u}; }
  // the whole kit: the pack's rows (Groovy's sounds, the studio's rules and dials) and every UX collection as its panel row
  const kitOps = window.LOFT_BUILD.kit, have = new Set(LOFT.R.panels.map(r => r.panel)), shipped = LOFT.SHIPPED.panels;
  const panels = pack.kits.map(k => shipped.find(r => r.panel === k.panel)).filter(r => r && !have.has(r.panel));
  // a kit can bring the rows of the asks that make it playable (brings: ask:N, e.g. the electric piano behind the keyboard)
  const asks = [...new Set(pack.kits.flatMap(k => (k.brings || '').split('|').filter(b => /^ask:\d+$/.test(b)).map(b => +b.slice(4))))].sort((a, b) => a - b);
  const extra = asks.flatMap(n => { const s = window.LOFT_BUILD.steps.find(x => +x.n === n); return s ? (s.ops.add || []).filter(a => a.table !== 'panels') : []; });
  const ops = {add: kitOps.add.concat(extra).filter(a => a.table !== 'panels' || !have.has(a.row.panel) && !panels.some(r => r.panel === a.row.panel)).concat(panels.map(r => ({table: 'panels', row: Object.assign({}, r)})))};
  const r = LOFT.propose(ops, 'Learned the ' + p + ' pack');
  card.classList.remove('ln-going');
  if (!r.ok){ say.textContent = 'Learning the ' + p + ' pack was refused: ' + r.why[0]; FEEL.play && FEEL.play('refuse'); return {learned: null, understand: u, refused: r.why}; }
  learned = p; FEEL.play && FEEL.play('drop'); card.classList.add('ln-done');
  const has = new Set(pack.words.map(x => String(x.word).toLowerCase()));   // now the pack is in: its own words stay lit, filler is read past
  if (has.size) chips.querySelectorAll('.ln-pack').forEach(c => { if (!has.has(c.textContent.toLowerCase().replace(/'s$/, ''))){ c.className = 'ln-w ln-skip'; c.title = 'not basic Derpish and not in the pack: read past'; } });
  head.textContent = 'Learned: the ' + p + ' pack';
  say.textContent = (pack.words.length ? pack.words.length + ' words and ' : '') + pack.kits.length + ' kits came in as one edit (Undo takes them back).';
  pack.kits.forEach((k, i) => { const b = h('button.ln-kit', {type: 'button', 'data-kit': k.kit, title: k.about, style: {'--i': i}, onclick: () => LOFT.openPanel(k.panel)}, h('b', {text: k.label}));
    kits.appendChild(b); });
  const inst = extra.find(a => a.table === 'instruments');
  if (pack.kits.some(k => k.kit === 'piano-keyboard')) setTimeout(() => { if (inst) LOFT.select('instrument', inst.row.instrument); LOFT.openPanel('instrument'); }, LOFT.calm && LOFT.calm() ? 0 : 900);
  return {learned: p, understand: u, rows: r.rows};
}
// a small ask box while the studio is plain; it goes away once a pack brings the music in
let box = null;
function paint(){ const B = LOFT.build || {}; const show = bare() && !B.busy;
  if (show && !box){ const inp = h('input.ln-in', {type: 'text', placeholder: 'Ask the studio for something…', 'aria-label': 'Ask the studio'});
    box = h('form.ln-ask', {onsubmit: e => { e.preventDefault(); if (inp.value.trim()) ask(inp.value.trim()); }}, h('span.ln-pip', {text: '✦', 'aria-hidden': 'true'}), inp, h('button', {type: 'submit', text: 'Ask'}));
    document.querySelector('.lf-app').appendChild(box); }
  else if (!show && box){ box.remove(); box = null; } }
LOFT.on('change', paint); setTimeout(paint, 0);
LOFT.learn = {ask, close, understand: t => DX().understand(t), get learned(){ return learned; }, plain: () => { const ok = LOFT.build.plain(); learned = null; close(); paint(); return ok; }};
})();
