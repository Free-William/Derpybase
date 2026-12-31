// SPDX-License-Identifier: Apache-2.0
// DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
//
// Canvas: the workspace drawn as one chart of its own rows, and that chart is the control.
// adapt.js keeps the rows (tools, places, placements, rules, signals, proposals) and the gates. This file only draws
// them in five more ways and sends every change back through ADAPT.propose, so nothing here can skip a gate:
//   1. the map     every tool is a mark in the lane where it sits (at home, on the strip, in the Tools bar). Press a
//                  mark to run it, drag it or use the arrow keys to move it. Bigger marks are the tools you run most.
//   2. cards       rest on a copy or a mark and a card opens. It locks, and the chips on it open the next card beside
//                  it: the change that put the tool there, its rule, the rule's signals, the gates, the floor, its row.
//                  Esc peels one card at a time (adapt/peeks.csv says which chip opens under which).
//   3. ghosts      before any change is made (a drag in flight, or resting on a button that would change the
//                  workspace) the page shows what would move and what the gates would say. Letting go on a refusal
//                  changes nothing.
//   4. X-ray       press Alt+X (adapt/xray.csv key row), or press the X-ray button: every tool in view is labelled with
//                  where it lives, how many actions it takes and what the parity floor allows (adapt/xray.csv holds the
//                  labels and shortcut).
//   5. zoom        the Tools bar's presentations in order, from the map down to the rows themselves (the zoom column of
//                  adapt/presentations.csv). Ctrl + wheel over the bar steps through them.
// Checked by adapt/test_canvas.js.
(function(){
'use strict';
const A = window.ADAPT; if (!A || !A.ROWS || !A.ROWS.peeks) return;
const {ROWS, TOOLS, S} = A, FLOOR = window.ADAPT_FLOOR || {};
const $ = s => document.querySelector(s), $$ = s => [...document.querySelectorAll(s)];
const esc = s => String(s == null ? '' : s).replace(/[&<>"']/g, c => ({'&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;'})[c]);
const body = document.body, PLACES = Object.fromEntries(ROWS.places.map(p => [p.place, p]));
const STRIP = ROWS.places.find(p => p.kind === 'strip'), BAR = ROWS.places.find(p => p.kind === 'popout'), CAP = +STRIP.capacity || 5;
const still = () => !!(window.matchMedia && window.matchMedia('(prefers-reduced-motion: reduce)').matches);
const sound = n => { try { window.FEEL && FEEL.play && FEEL.play(n); } catch (e) {} };
const tell = t => { try { typeof toast === 'function' && toast(t); } catch (e) {} };
const wsRow = () => ROWS.workspaces.find(w => w.workspace === S.ws) || {};
const here = t => A.listed(t);
const runs = tool => Object.values(S.uses[tool] || {}).reduce((a, b) => a + b, 0);
const onStripRow = (tool, L) => { const r = A.at(tool, STRIP.place, L); return r && r.op === 'put' ? r : null; };
const lane = (tool, L) => onStripRow(tool, L) ? 'strip' : A.folded(tool, L) ? 'bar' : 'home';
const LANES = [['home', 'At home', 'In view, where Studio ships it'], ['strip', STRIP.title, STRIP.about], ['bar', BAR.title, BAR.about]];
const laneTitle = k => LANES.find(l => l[0] === k)[1];
// tools that share one fold fold together, so a mark never says "in the Tools bar" while its home still shows
const mates = t => t.fold ? ROWS.tools.filter(x => x.fold === t.fold) : [t];

// ------------------------------------------------------------------ what a move would mean, before it is made
// verdict(tool, to): the change rows a move to that lane needs, what the gates say, and a sentence for the ghost.
function verdict(tool, to){
  const t = TOOLS[tool], L = A.live(), from = lane(tool, L), f = A.folded(tool, L); let ch = [];
  if (!t || from === to) return {ok: false, same: true, changes: [], text: ''};
  if (t.kit && to === 'home') return {ok: false, changes: [], text: `${t.title} comes with the ${t.kit} kit and lives in the Tools bar`};
  if (to === 'bar' && !f && !t.fold) return {ok: false, changes: [], text: A.far(tool) ? `${t.title} keeps its home far down the page. It has no fold, and it can have a copy on the strip` : `${t.title} always stays in view: it has no fold`};
  if (to === 'strip') ch = [{op: 'pin', tool}];
  else if (to === 'bar') ch = (from === 'strip' ? [{op: 'dismiss', tool}] : []).concat(f ? [] : mates(t).map(m => ({op: 'fold', tool: m.tool})));
  else ch = (from === 'strip' ? [{op: 'dismiss', tool}] : []).concat(f ? mates(t).map(m => ({op: 'unfold', tool: m.tool})) : []);
  const res = A.check({changes: ch, reason: 'You moved it on the map', signals: []}, 'you'), n = A.onStrip().length;
  const others = ch.filter(c => c.tool !== tool && c.op !== 'dismiss').map(c => TOOLS[c.tool].title);
  const text = !res.ok ? `${res.gate} gate: ${res.why}`
    : to === 'strip' ? `${t.title} would get a copy on the strip (${n + 1} of ${CAP}), one action away`
    : to === 'bar' ? `${t.title}${others.length ? ' (with ' + others.join(', ') + ')' : ''} would wait in the Tools bar, two actions away`
    : `${t.title}${others.length ? ' (with ' + others.join(', ') + ')' : ''} would go back to its home in the ${PLACES[t.home] ? PLACES[t.home].title.toLowerCase() : 'page'}`;
  return {ok: res.ok, gate: res.gate, changes: ch, text, from, to};
}
function move(tool, to){
  const v = verdict(tool, to); if (v.same) return v;
  if (!v.ok){ tell(v.text); sound('refuse'); A.say(`Not moved. ${v.text}`); return v; }
  const r = A.propose({changes: v.changes, reason: `You moved ${TOOLS[tool].title} to ${laneTitle(to)}`}, 'you');
  if (r.ok){ try { if (typeof renderBuild === 'function' && state.tab === 'build' && v.changes.some(c => c.op === 'fold' || c.op === 'unfold')) renderBuild(); } catch (e) {} A.say(`${TOOLS[tool].title}: ${laneTitle(to)}`); }
  return Object.assign(v, {ok: r.ok});
}
// What a button that changes the workspace would do: {ok, text, adds, leaves, folds}
function foresee(el){
  const d = el.dataset, L = A.live(), one = (op, tool) => { const r = A.check({changes: [{op, tool}], reason: 'you', signals: []}, 'you'); return r.ok ? null : `${r.gate} gate: ${r.why}`; };
  if (d.adadd){ const no = one('pin', d.adadd); return no ? {ok: false, text: no} : {ok: true, adds: [d.adadd], text: `${TOOLS[d.adadd].title} would get a copy on the strip (${A.onStrip().length + 1} of ${CAP})`}; }
  if (d.addismiss) return {ok: true, leaves: [d.addismiss], text: `${TOOLS[d.addismiss].title} would leave the strip and stay in the Tools bar. A rule won't bring it back`};
  if (d.adhome){ const t = TOOLS[d.adhome]; return {ok: true, text: `${mates(t).map(m => m.title).join(', ')} would go back to the ${PLACES[t.home].title.toLowerCase()}`}; }
  if (d.adws){
    const w = ROWS.workspaces.find(x => x.workspace === d.adws); if (!w || d.adws === S.ws) return null;
    const will = ROWS.placements.filter(p => p.workspace === d.adws && PLACES[p.place] && PLACES[p.place].kind === 'popout').map(p => p.tool), bad = will.find(t => (FLOOR[TOOLS[t].parity] == null ? Infinity : FLOOR[TOOLS[t].parity]) < 2);
    if (bad) return {ok: false, text: `floor gate: ${TOOLS[bad].title} can't fold, because the parity floor (${TOOLS[bad].parity}) allows ${FLOOR[TOOLS[bad].parity]} action`};
    const now = ROWS.tools.filter(t => !t.kit && A.folded(t.tool, L)).map(t => t.tool), folds = will.filter(t => !now.includes(t)), back = now.filter(t => !will.includes(t));
    return {ok: true, folds, text: w.kit ? `${w.title}: ${w.about}` : `${folds.length ? `${folds.length} tools would fold into the Tools bar, each two actions away` : ''}${folds.length && back.length ? ', and ' : ''}${back.length ? `${back.length} tools would come back to their homes` : ''}${!folds.length && !back.length ? 'Nothing would move' : ''}. One press undoes it`};
  }
  if ('adyes' in d && S.pending){ const p = S.pending.p; if (p.workspace) return foresee({dataset: {adws: p.workspace}}); const r = A.check(p, S.pending.who); return r.ok ? {ok: true, adds: p.changes.filter(c => c.op === 'add').map(c => c.tool), text: `${A.names(p.changes)} would be added for this task. One press undoes it`} : {ok: false, text: `${r.gate} gate: ${r.why}`}; }
  if (d.adundo){ const e = S.ledger.find(x => x.id === d.adundo); return e ? {ok: true, leaves: e.changes.filter(c => c.op === 'add').map(c => c.tool), text: e.ws ? `Back to the ${(ROWS.workspaces.find(w => w.workspace === e.ws.from) || {}).title} workspace` : `${A.names(e.changes) || 'This change'} would go back to how it was`} : null; }
  if ('adreset' in d){ const n = A.onStrip().length, f = ROWS.tools.filter(t => !t.kit && A.folded(t.tool, L)).length; return {ok: true, leaves: A.onStrip(), text: `${n} ${n === 1 ? 'copy' : 'copies'} would leave the strip and ${f} tools would return to their homes. Your own choices are cleared too`}; }
  return null;
}

// ------------------------------------------------------------------ ghosts: the change, drawn before it is made
const ghostSheet = document.createElement('style'); ghostSheet.id = 'adghostsheet'; document.head.appendChild(ghostSheet);
const note = document.createElement('div'); note.id = 'adghost'; note.hidden = true; body.appendChild(note);
let ghostFor = null;
function ghost(f, near){
  unghost(); if (!f) return;
  note.textContent = f.text; note.className = f.ok ? 'adyes' : 'adno'; note.hidden = false;
  const r = near.getBoundingClientRect ? near.getBoundingClientRect() : near, w = Math.min(300, innerWidth - 16);
  note.style.width = w + 'px'; const h = note.offsetHeight;
  const bar = near.closest && near.closest('#adbar'), bl = bar ? bar.getBoundingClientRect().left : 0;   // beside the bar, so it never covers the bar's own controls
  note.style.left = (bar && bl > w + 16 ? bl - w - 8 : Math.max(8, Math.min(innerWidth - w - 8, r.left + r.width / 2 - w / 2))) + 'px';
  note.style.top = (bar && bl > w + 16 ? Math.max(8, Math.min(innerHeight - h - 8, r.top)) : r.top - h - 8 > 60 ? r.top - h - 8 : r.bottom + 8) + 'px';
  if (!f.ok) return;
  const strip = $('#adstrip');
  (f.adds || []).forEach(t => { if (strip && strip.isConnected && !strip.querySelector(`[data-adcopy="${t}"]`)){ const g = document.createElement('span'); g.className = 'adcopy adghostcopy'; g.setAttribute('aria-hidden', 'true'); g.innerHTML = `<span class="adtool"><span class="adi">${esc(TOOLS[t].icon)}</span><span class="adt">${esc(TOOLS[t].title)}</span></span>`; strip.insertBefore(g, strip.querySelector('.admore')); } });
  (f.leaves || []).forEach(t => { const c = $(`#adstrip [data-adcopy="${t}"]`); c && c.classList.add('adleaving'); });
  const sel = [...new Set((f.folds || []).map(t => TOOLS[t].fold).filter(Boolean))];
  ghostSheet.textContent = sel.length ? sel.join(',') + '{outline:2px dashed var(--accent)!important;outline-offset:2px;opacity:.5!important}' : '';
}
function unghost(){ note.hidden = true; ghostSheet.textContent = ''; $$('.adghostcopy').forEach(g => g.remove()); $$('.adleaving').forEach(c => c.classList.remove('adleaving')); if (ghostFor){ ghostFor.removeAttribute('aria-describedby'); ghostFor = null; } }
const FORE = '[data-adadd],[data-addismiss],[data-adhome],[data-adws],[data-adyes],[data-adundo],[data-adreset]';
function foreOn(e){ const b = e.target.closest && e.target.closest(FORE); if (!b || drag) return; const f = foresee(b); if (!f) return; ghost(f, b); ghostFor = b; b.setAttribute('aria-describedby', 'adghost'); }
function foreOff(e){ const b = e.target.closest && e.target.closest(FORE); if (b && b === ghostFor && !(e.relatedTarget && b.contains(e.relatedTarget))) unghost(); }
document.addEventListener('pointerover', foreOn); document.addEventListener('focusin', foreOn);
document.addEventListener('pointerout', foreOff); document.addEventListener('focusout', foreOff);

// ------------------------------------------------------------------ 1. the map
function drawMap(){
  const host = $('#adbody'); if (!host) return;
  const had = document.activeElement && document.activeElement.dataset ? document.activeElement.dataset.admark : null, old = $('#admap'); if (old) old.remove();
  if (S.pres.toolsbar !== 'map') return;
  const L = A.live(), qv = ((($('#adq') || {}).value) || '').trim().toLowerCase(), tools = ROWS.tools.filter(here), groups = [...new Set(tools.map(t => t.group))];
  const hit = t => !qv || (t.title + ' ' + t.about + ' ' + t.group).toLowerCase().includes(qv);
  const mark = (t, k) => { const n = runs(t.tool), off = !A.home(t.tool); return `<button type="button" class="admark${hit(t) ? '' : ' addim'}${off ? ' adoff' : ''}" data-admark="${t.tool}" data-adg="${groups.indexOf(t.group) % 8}" style="--adu:${Math.min(6, n)}" aria-label="${esc(t.title)}. ${esc(t.group)}. ${esc(laneTitle(k))}. ${n ? `Run ${n} ${n === 1 ? 'time' : 'times'}. ` : ''}${off ? 'Not offered for this view. ' : ''}Left and right arrows move it, question mark opens its card"><span aria-hidden="true">${esc(t.icon)}</span></button>`; };
  const m = document.createElement('div'); m.id = 'admap'; m.setAttribute('role', 'group'); m.setAttribute('aria-label', 'The workspace as a chart. Each mark is a tool, in the lane where it sits');
  m.innerHTML = `<div class="adlanes">${LANES.map(([k, title, about]) => { const ts = tools.filter(t => lane(t.tool, L) === k); return `<div class="adlane" data-adlane="${k}" title="${esc(about)}"><h6>${esc(title)} <span>${ts.length}${k === 'strip' ? ' of ' + CAP : ''}</span></h6><div class="admarks">${ts.map(t => mark(t, k)).join('')}</div></div>`; }).join('')}</div>
    <div class="adlegend" aria-hidden="true">${groups.map((g, i) => `<span data-adg="${i % 8}">${esc(g)}</span>`).join('')}</div>
    <p class="adabout">Press a mark to run it. Drag it to another lane, or use the arrow keys, and you will see what the gates say before you let go. Bigger marks are the tools you run most.</p>`;
  host.prepend(m);
  if (had){ const f = m.querySelector(`[data-admark="${had}"]`); f && f.focus(); }
}
let drag = null, dragged = false;
document.addEventListener('pointerdown', e => { const b = e.target.closest && e.target.closest('.admark'); if (!b || e.button) return; drag = {tool: b.dataset.admark, x: e.clientX, y: e.clientY, el: b, on: false}; dragged = false; });
document.addEventListener('pointermove', e => {
  if (!drag) return;
  if (!drag.on){ if (Math.hypot(e.clientX - drag.x, e.clientY - drag.y) < 6) return; drag.on = true; dragged = true; closePeek(true); const g = drag.g = drag.el.cloneNode(true); g.id = 'addrag'; g.classList.add('dragging'); g.removeAttribute('data-admark'); body.appendChild(g); drag.el.classList.add('adlifted'); }
  drag.g.style.left = e.clientX + 'px'; drag.g.style.top = e.clientY + 'px';
  const under = document.elementFromPoint(e.clientX, e.clientY), ln = under && under.closest && (under.closest('.adlane') || (under.closest('#adstrip, #vizbox .vctl') ? $('.adlane[data-adlane="strip"]') : null));
  const to = ln ? ln.dataset.adlane : null;
  if (to === drag.to) { if (to && !note.hidden){ note.style.left = Math.max(8, Math.min(innerWidth - note.offsetWidth - 8, e.clientX - note.offsetWidth - 14)) + 'px'; note.style.top = Math.max(8, e.clientY + 14) + 'px'; } return; }
  drag.to = to; $$('.adlane').forEach(l => l.classList.remove('adok', 'adnope'));
  const v = to ? verdict(drag.tool, to) : null; drag.v = v;
  if (!v || v.same){ unghost(); drag.g.classList.remove('adnope'); return; }
  ln.classList.add(v.ok ? 'adok' : 'adnope'); drag.g.classList.toggle('adnope', !v.ok);
  ghost({ok: v.ok, text: v.text, adds: v.ok && to === 'strip' ? [drag.tool] : [], leaves: v.ok && v.from === 'strip' ? [drag.tool] : []}, {left: e.clientX - 320, top: e.clientY + 14, bottom: e.clientY + 14, width: 300});
});
function drop(commit){
  if (!drag) return; const d = drag; drag = null;
  if (d.on){ d.g.remove(); d.el.classList.remove('adlifted'); $$('.adlane').forEach(l => l.classList.remove('adok', 'adnope')); unghost(); if (commit && d.v && !d.v.same) move(d.tool, d.to); }
}
document.addEventListener('pointerup', () => drop(true)); document.addEventListener('pointercancel', () => drop(false));

// ------------------------------------------------------------------ 2. cards that lock and nest
const PEEKS = ROWS.peeks, kids = parent => PEEKS.filter(p => (p.parent || '') === (parent || ''));
const peekEl = document.createElement('div'); peekEl.id = 'adpeek'; peekEl.hidden = true; peekEl.setAttribute('role', 'dialog'); peekEl.setAttribute('aria-label', 'About this tool'); body.appendChild(peekEl);
let PK = null, peekT = 0, lockT = 0;
const entryOf = tool => [...S.ledger].reverse().find(l => l.status === 'applied' && l.changes.some(c => c.tool === tool && (c.op === 'add' || c.op === 'pin' || c.op === 'fold' || c.op === 'unfold')));
const kv = (o, keys) => `<table>${keys.filter(k => o[k] != null && o[k] !== '').map(k => `<tr><th>${esc(k)}</th><td>${esc(typeof o[k] === 'object' ? JSON.stringify(o[k]) : o[k])}</td></tr>`).join('')}</table>`;
const grid = (rows, cols) => rows.length ? `<table><tr>${cols.map(c => `<th>${esc(c)}</th>`).join('')}</tr>${rows.map(r => `<tr>${cols.map(c => `<td>${esc(r[c] == null ? '' : r[c])}</td>`).join('')}</tr>`).join('')}</table>` : '<p>No rows.</p>';
// does this chip have something to show for this tool?
function has(chip, tool){
  const t = TOOLS[tool], e = entryOf(tool), s = onStripRow(tool);
  if (chip === 'why') return !!(e || s);
  if (chip === 'rule') return !!(e && e.rule && ROWS.rules.some(r => r.rule === e.rule));
  if (chip === 'signals') return !!(e && e.signals && e.signals.length);
  if (chip === 'gates') return !!(e && S.proposals.some(p => p.proposal === e.id));
  if (chip === 'floor') return !!t.parity && FLOOR[t.parity] != null;
  return true;
}
function content(chip, tool){
  const t = TOOLS[tool], e = entryOf(tool), L = A.live();
  if (chip === 'why'){ const s = onStripRow(tool, L); return e ? `<p>${esc(e.who === 'you' ? 'You did this' : e.who === 'rule' ? 'A rule asked for it' : `${e.who} asked for it`)}: ${esc(e.reason)}.</p>` : `<p>${s && s.origin === 'you' ? 'You keep it here.' : 'It is where Studio ships it.'}</p>`; }
  if (chip === 'rule') return kv(ROWS.rules.find(r => r.rule === e.rule), ['rule', 'when', 'op', 'tools', 'place', 'weight']);
  if (chip === 'signals'){ A.signals(); return grid(S.signals.filter(s => e.signals.includes(s.signal)), ['signal', 'value', 'from']); }
  if (chip === 'gates'){ const p = S.proposals.find(x => x.proposal === e.id); return `<ol class="adgates${still() ? '' : ' adfire'}">${Object.entries(p.gates).map(([g, r], i) => `<li class="${r === 'pass' ? 'pass' : 'held'}" style="--i:${i}"><b>${esc(g)}</b> ${esc(r === 'pass' ? 'passed' : r)}</li>`).join('')}</ol><button type="button" class="adchip" data-adrefire>Watch them again</button>`; }
  if (chip === 'floor'){ const d = A.depth(tool, L), f = FLOOR[t.parity]; return `<p>The parity floor row <b>${esc(t.parity)}</b> allows ${f} ${f === 1 ? 'action' : 'actions'} from rest, the fewest of Tableau and Power BI. Here it takes <b>${d}</b>, so it ${d <= f ? 'meets the floor' : 'is deeper than the floor'}.</p>`; }
  if (chip === 'row') return kv(t, ['tool', 'title', 'kind', 'home', 'group', 'parity', 'kit', 'selector']);
  if (chip === 'log') return grid(S.log.filter(r => r.tool === tool).slice(-8), ['id', 'op', 'place', 'origin', 'supersedes', 'by']);
  return '';
}
function first(tool){
  const t = TOOLS[tool], L = A.live(), s = onStripRow(tool, L), k = lane(tool, L), e = entryOf(tool), d = A.depth(tool, L);
  const where = k === 'strip' ? `A copy is on the strip. Its home is the ${PLACES[t.home] ? PLACES[t.home].title.toLowerCase() : 'Tools bar'}${A.folded(tool, L) ? ', folded into the Tools bar' : A.far(tool) ? ', far down the page' : ''}.` : k === 'bar' ? 'It waits in the Tools bar.' : `It is at its home in the ${PLACES[t.home].title.toLowerCase()}${A.far(tool) ? ', far down the page' : ''}.`;
  const control = PK.map && (t.kind === 'select' || t.kind === 'seg') ? `<div class="adpkctl">${A.copy(tool, 'bar')}</div>` : '';
  const acts = (s && s.origin !== 'you' ? `<button type="button" class="adchip act" data-adpin="${tool}">Keep it here</button>` : '') + (s ? `<button type="button" class="adchip act" data-addismiss="${tool}">Take it off</button>` : A.folded(tool, L) ? `<button type="button" class="adchip act" data-adadd="${tool}">Put a copy on the strip</button>` : '') + (s && e && e.who !== 'you' ? `<button type="button" class="adchip act" data-adundo="${e.id}">Undo</button>` : '');
  return `<p>${esc(t.about)}.</p>${control}<p class="adpkwhere">${esc(where)} ${d === Infinity ? '' : `${d} ${d === 1 ? 'action' : 'actions'} from rest.`}${runs(tool) ? ` You have run it ${runs(tool)} ${runs(tool) === 1 ? 'time' : 'times'}.` : ''}</p>${acts ? `<div class="adpkacts">${acts}</div>` : ''}`;
}
function drawPeek(){
  if (!PK) return; const t = TOOLS[PK.tool]; if (!t){ closePeek(true); return; }
  PK.path = PK.path.filter((c, i) => has(c, PK.tool) && (i === 0 ? !PEEKS.find(p => p.chip === c).parent : PEEKS.find(p => p.chip === c).parent === PK.path[i - 1]));
  const chips = (parent, i) => { const cs = kids(parent).filter(c => has(c.chip, PK.tool)); return cs.length ? `<div class="adchips">${cs.map(c => `<button type="button" class="adchip" data-adchip="${c.chip}" data-adlvl="${i}" aria-expanded="${PK.path[i] === c.chip}" title="${esc(c.about)}">${esc(c.title)}</button>`).join('')}</div>` : ''; };
  peekEl.classList.toggle('adlocked', !!PK.locked);
  peekEl.innerHTML = `<section class="adpk" data-adlvl="0"><h6><span aria-hidden="true">${esc(t.icon)}</span> ${esc(t.title)} <em>${esc(t.group)}</em>${PK.locked ? '<button type="button" class="adpkx" data-adpeekclose aria-label="Close this card">✕</button>' : '<span class="adpkhint">stay to lock</span>'}</h6>${first(PK.tool)}${chips('', 0)}</section>`
    + PK.path.map((c, i) => { const row = PEEKS.find(p => p.chip === c); return `<section class="adpk" data-adlvl="${i + 1}"><h6>${esc(row.title)} <em>${esc(row.table)}</em></h6>${content(c, PK.tool)}${chips(c, i + 1)}</section>`; }).join('');
  peekEl.hidden = false;
  const a = PK.anchor && PK.anchor.isConnected ? PK.anchor : $(`#adstrip [data-adcopy="${PK.tool}"], #admap [data-admark="${PK.tool}"]`), r = a ? a.getBoundingClientRect() : {left: innerWidth / 2, right: innerWidth / 2, top: 200, bottom: 200, width: 0};
  const w = peekEl.offsetWidth, h = peekEl.offsetHeight, inBar = a && a.closest && a.closest('#adbar');
  const x = inBar ? Math.max(8, $('#adbar').getBoundingClientRect().left - w - 10) : Math.max(8, Math.min(innerWidth - w - 8, r.left));
  peekEl.style.left = x + 'px'; peekEl.style.top = Math.max(8, Math.min(innerHeight - h - 8, inBar ? r.top - 10 : r.bottom + 8)) + 'px';
}
function peek(tool, anchor, lock){ clearTimeout(peekT); clearTimeout(lockT); if (!TOOLS[tool]) return false; PK = {tool, anchor: anchor || null, path: [], locked: !!lock, map: !!(anchor && anchor.closest && anchor.closest('#admap'))}; drawPeek(); if (!lock) lockT = setTimeout(() => { if (PK && !PK.locked){ PK.locked = true; drawPeek(); } }, 700); return true; }
function closePeek(all){ clearTimeout(peekT); clearTimeout(lockT); if (!PK) return; if (!all && PK.path.length){ const was = peekEl.contains(document.activeElement); PK.path.pop(); drawPeek(); const c = peekEl.querySelector(`.adpk[data-adlvl="${PK.path.length}"] .adchips .adchip`); c && was && c.focus(); return; } const a = PK.anchor, back = peekEl.contains(document.activeElement); PK = null; peekEl.hidden = true; peekEl.innerHTML = ''; if (back && a && a.isConnected){ const f = a.matches('button') ? a : a.querySelector('button.adtool, select'); f && f.focus(); } }
const anchorOf = el => el && el.closest && (el.closest('#adstrip .adcopy[data-adcopy]') || el.closest('#admap .admark'));
const toolOf = a => a.dataset.adcopy || a.dataset.admark;
document.addEventListener('pointerover', e => {
  if (drag) return; const a = anchorOf(e.target);
  if (a && !(PK && PK.locked)){ if (PK && PK.tool === toolOf(a)) return; clearTimeout(peekT); peekT = setTimeout(() => { if (a.isConnected && !drag) peek(toolOf(a), a); }, 400); }
  if (PK && !PK.locked && peekEl.contains(e.target)){ PK.locked = true; clearTimeout(lockT); drawPeek(); }
});
document.addEventListener('pointerout', e => { const a = anchorOf(e.target); if (!a || (e.relatedTarget && a.contains(e.relatedTarget))) return; clearTimeout(peekT); if (PK && !PK.locked){ clearTimeout(lockT); peekT = setTimeout(() => { if (PK && !PK.locked) closePeek(true); }, 250); } });
// a press on a card may redraw the card before this runs, so where the press landed is noted on the way down
let inPeek = false; document.addEventListener('click', e => { inPeek = peekEl.contains(e.target); }, true);
document.addEventListener('click', e => {
  const T = s => e.target.closest && e.target.closest(s); let b;
  if ((b = T('[data-adchip]'))){ const i = +b.dataset.adlvl; PK.locked = true; PK.path = PK.path[i] === b.dataset.adchip ? PK.path.slice(0, i) : PK.path.slice(0, i).concat(b.dataset.adchip); drawPeek(); const again = peekEl.querySelector(`[data-adchip="${b.dataset.adchip}"][data-adlvl="${i}"]`); again && again.focus(); sound('tab'); return; }
  if (T('[data-adrefire]')){ const o = peekEl.querySelector('.adgates'); if (o && !still()){ o.classList.remove('adfire'); void o.offsetWidth; o.classList.add('adfire'); } return; }
  if (T('[data-adpeekclose]')) return closePeek(true);
  if ((b = T('.admark')) && !T('#addrag')){ if (dragged){ dragged = false; return; } const t = TOOLS[b.dataset.admark]; if (t.kind === 'select' || t.kind === 'seg') peek(t.tool, b, true); else { closePeek(true); A.run(t.tool, 'bar'); } return; }
  if ((b = T('[data-adzoom]'))){ zoom(b.dataset.adzoom); const again = $(`#adbar [data-adzoom="${b.dataset.adzoom}"]`); again && again.focus(); return; }
  if (T('[data-adxray]')){ xray(!X.on, true); return; }
  if (PK && PK.locked && !inPeek && !T('#adpeek') && !anchorOf(e.target)) closePeek(true);
});
document.addEventListener('keydown', e => {
  const a = anchorOf(e.target);
  if (e.key === '?' && a){ e.preventDefault(); peek(toolOf(a), a, true); const c = peekEl.querySelector('.adchips .adchip') || peekEl.querySelector('.adchip, .adpkx'); c && c.focus(); return; }
  if (e.key === 'Escape' && PK){ e.preventDefault(); e.stopPropagation(); closePeek(false); return; }
  if (e.key === 'Escape' && drag){ drop(false); return; }
  const m = e.target.closest && e.target.closest('#admap .admark');
  if (m && (e.key === 'ArrowLeft' || e.key === 'ArrowRight')){ e.preventDefault(); const L = A.live(), i = LANES.findIndex(l => l[0] === lane(m.dataset.admark, L)) + (e.key === 'ArrowRight' ? 1 : -1); if (LANES[i]){ const tool = m.dataset.admark; move(tool, LANES[i][0]); const f = $(`#admap [data-admark="${tool}"]`); f && f.focus(); } return; }
  if (m && (e.key === 'ArrowUp' || e.key === 'ArrowDown')){ e.preventDefault(); const all = [...m.closest('.admarks').querySelectorAll('.admark')], n = all[all.indexOf(m) + (e.key === 'ArrowDown' ? 1 : -1)]; n && n.focus(); }
}, true);

// ------------------------------------------------------------------ 4. X-ray: where every tool lives, drawn on the page
const X = {on: false};
const xEl = document.createElement('div'); xEl.id = 'adxray'; xEl.hidden = true; xEl.setAttribute('aria-hidden', 'true'); body.appendChild(xEl);
const fill = (text, o) => text.replace(/\{(\w+)\}/g, (m, k) => o[k] == null ? '' : o[k]);
// X-ray shortcut lives in adapt/xray.csv (on=key): chorded toggle (Alt+X) avoids Windows Chrome/Edge bare-Alt menu focus steal
const XKEY = (() => {
  const row = ROWS.xray.find(b => b.on === 'key');
  const label = (row && row.text || 'Alt+X').trim(), parts = label.split('+').map(s => s.trim()).filter(Boolean);
  const mods = new Set(parts.slice(0, -1).map(s => s.toLowerCase())), key = (parts[parts.length - 1] || 'x').toLowerCase();
  return {label, key, code: key.length === 1 && /[a-z]/.test(key) ? 'Key' + key.toUpperCase() : '', alt: mods.has('alt'), ctrl: mods.has('ctrl') || mods.has('control'), shift: mods.has('shift'), meta: mods.has('meta')};
})();
const matchXrayKey = e => !e.repeat && e.altKey === XKEY.alt && e.ctrlKey === XKEY.ctrl && e.shiftKey === XKEY.shift && e.metaKey === XKEY.meta && ((e.key || '').toLowerCase() === XKEY.key || (XKEY.code && e.code === XKEY.code));
const typingIn = el => !!(el && (/^(INPUT|TEXTAREA|SELECT)$/.test(el.tagName) || el.isContentEditable));
function drawXray(){
  if (!X.on){ xEl.hidden = true; xEl.innerHTML = ''; return; }
  const L = A.live(), B = ROWS.xray, out = [], seen = new Set(); let homes = 0, copies = 0;
  const box = (el, cls, label) => { const r = el.getBoundingClientRect(); if (!r.width || !r.height || r.bottom < 0 || r.top > innerHeight) return false; const top = document.elementFromPoint(r.left + r.width / 2, r.top + r.height / 2); if (!top || !(el.contains(top) || top.contains(el))) return false;   /* something else covers it */  out.push(`<i class="adxb ${cls}" style="left:${r.left - 2}px;top:${r.top - 2}px;width:${r.width + 4}px;height:${r.height + 4}px"><b>${esc(label)}</b></i>`); return true; };
  ROWS.tools.filter(here).forEach(t => {
    if (t.kit || A.folded(t.tool, L)) return; const h = A.home(t.tool); if (!h || seen.has(h)) return; seen.add(h);
    const f = FLOOR[t.parity], o = {depth: A.depth(t.tool, L), floor: f, place: PLACES[t.home].title};
    if (box(h, 'home', B.filter(b => b.on === 'home' && (b.badge !== 'floor' || f != null)).map(b => fill(b.text, o)).join(' · '))) homes++;
  });
  A.onStrip().forEach(tool => { const c = $(`#adstrip [data-adcopy="${tool}"]`), r = onStripRow(tool, L); if (c && box(c, 'copy', B.filter(b => b.on === 'copy').map(b => fill(b.text, {rule: r.origin === 'you' ? 'you' : r.rule || 'rule'})).join(' · '))) copies++; });
  const folded = ROWS.tools.filter(t => here(t) && A.folded(t.tool, L)).length, tab = $('#adtab');
  if (tab && tab.offsetWidth) box(tab, 'tab', B.filter(b => b.on === 'tab').map(b => fill(b.text, {folded})).join(' · '));
  xEl.innerHTML = out.join(''); xEl.hidden = false;
  return {homes, copies, folded};
}
function xray(on, announce){ X.on = !!on; body.classList.toggle('adxrayon', X.on); const c = drawXray(); const b = $('#adbar [data-adxray]'); b && b.setAttribute('aria-pressed', String(X.on)); if (announce) A.say(X.on ? `X-ray on. ${c.homes} tools at home, ${c.copies} copies on the strip, ${c.folded} in the Tools bar` : 'X-ray off'); return X.on; }
document.addEventListener('keydown', e => {
  if (body.classList.contains('on-adapt') && !typingIn(e.target) && matchXrayKey(e)){ e.preventDefault(); xray(!X.on, true); sound('toggle'); return; }
  if (!e.defaultPrevented && e.key === 'Escape' && X.on){ e.preventDefault(); xray(false, true); }
});
window.addEventListener('resize', () => X.on && drawXray()); document.addEventListener('scroll', () => X.on && drawXray(), true);

// ------------------------------------------------------------------ 5. zoom: the Tools bar from the map down to the rows
const ZOOM = ROWS.presentations.filter(p => p.family === 'toolsbar').sort((a, b) => (+a.zoom || 0) - (+b.zoom || 0));
function zoom(to){
  const i = ZOOM.findIndex(z => z.presentation === S.pres.toolsbar), z = typeof to === 'number' ? ZOOM[Math.max(0, Math.min(ZOOM.length - 1, i + to))] : ZOOM.find(x => x.presentation === to);
  if (!z || z.presentation === S.pres.toolsbar) return S.pres.toolsbar;
  A.pres('toolsbar', z.presentation); sound('toggle'); return z.presentation;
}
document.addEventListener('wheel', e => { if (!e.ctrlKey || !(e.target.closest && e.target.closest('#adbar'))) return; e.preventDefault(); zoom(e.deltaY < 0 ? 1 : -1); }, {passive: false});
function dress(){
  const bar = $('#adbar'), ws = bar && bar.querySelector('.adws'); if (!ws) return;
  if (!bar.querySelector('.adzoom')) ws.insertAdjacentHTML('afterend', `<div class="adzoom" role="group" aria-label="Zoom: how the Tools bar shows the workspace">${ZOOM.map(z => `<button type="button" data-adzoom="${z.presentation}" aria-pressed="${S.pres.toolsbar === z.presentation}" title="${esc(z.suits)}">${esc(z.title)}</button>`).join('')}</div>`);
  const dock = bar.querySelector('.adh [data-addock]'); if (dock && !bar.querySelector('[data-adxray]')) dock.insertAdjacentHTML('beforebegin', `<button type="button" class="adib" data-adxray aria-pressed="${X.on}" title="X-ray: label every tool with where it lives and how many actions it takes (${esc(XKEY.label)})" aria-label="X-ray the workspace">◫</button>`);
  const L = A.live();
  $$('#adbar .adgroup .adrow[data-adrow]').forEach(r => {
    const tool = r.dataset.adrow, u = S.uses[tool], n = runs(tool);
    // scent: how much you run it, and from where
    if (n && !r.querySelector('.adscent')) r.querySelector('.adabout').insertAdjacentHTML('beforeend', ` <span class="adscent" title="Run ${n} ${n === 1 ? 'time' : 'times'}: ${u.home || 0} at its home, ${u.strip || 0} on the strip, ${u.bar || 0} from here"><i style="width:${Math.min(40, n * 6)}px"></i> ${n}</span>`);
    if (S.pres.toolsbar === 'rows' && !r.querySelector('.adrowrows')) r.insertAdjacentHTML('beforeend', `<div class="adrowrows">${kv(TOOLS[tool], ['tool', 'kind', 'home', 'group', 'parity', 'kit'])}${grid(L.filter(x => x.tool === tool), ['id', 'op', 'place', 'origin'])}</div>`);
  });
  drawMap();
}
A.after(what => { if (what === 'bar') dress(); if (PK && !drag) drawPeek(); if (X.on) drawXray(); });
A.canvas = {verdict, move, foresee, lane: t => lane(t), peek, closePeek: () => closePeek(true), peeked: () => PK && {tool: PK.tool, path: PK.path.slice(), locked: PK.locked}, xray, xrayKey: XKEY.label, zoom, ZOOM: ZOOM.map(z => z.presentation)};
try { A.paint(); } catch (e) {}
})();
