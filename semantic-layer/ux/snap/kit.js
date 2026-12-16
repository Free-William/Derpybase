// SPDX-License-Identifier: Apache-2.0
// DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
//
// SnapKit: Studio's snap pieces (snap.js, draft PR 52) as a small kit any DERPYBase page can use, so intake, staging,
// Curate and the "how it works" explainers speak the same language as the Build tab instead of a fork of it.
//
// What is shared with snap.js, on purpose:
//  - the look: the same .chip / .teeth / .snappop / .snapcast / .gap / .snapin / .clash / .snapfly classes, styled by
//    snap.css itself (kit.css adds only the board layout a page without Build's shelves needs);
//  - the tooth geometry: four-ish slots 18px apart, 14px wide, 8px deep, tabs hanging under a "tab" piece and sockets cut
//    into the top of a "socket" piece (SnapKit.cup is the same path snap.js keySVG draws; test_kit.js checks they match);
//  - the rule that the picture is the refusal: a page gives the kit the rows a piece's teeth are read from and one
//    fit(id, rail, state) function; the kit draws the teeth from the same rows and refuses with fit()'s words, so the
//    two can't disagree; a refusal leaves the board exactly as it was and offers the fix as a button;
//  - the "build it in front of me" replay: clear the board, fly each piece in from the tray, snap them in order, and
//    end with exactly the board you started with.
//
// Nothing here computes a number. A page draws its own result from board.state in onChange.
//
// SnapKit.board(root, spec) -> board
//   spec.slots   [{id, label}]                       tooth positions, left to right
//   spec.rails   [{id, kw, what, kind:'tab'|'socket'|'plain', max, empty, flex}]   the sentence, in reading order
//   spec.pieces  {id: {label, rail, teeth:[slotId], hue, tip, note}}    every piece the board knows
//   spec.tray    [pieceId]                            pieces offered to snap in (the rest only arrive by a fix)
//   spec.state   {railId: [pieceId]}                  starting board
//   spec.fit(id, railId, state) -> {ok, plain, why, fixes:[{label, go:true|false, apply(state)}], forecast}
//   spec.tooth(id, slotId, state) -> 'lock'|'clash'|'plug'|''           optional: is this tooth plugged in now
//   spec.onChange(state, ev)                          draw the result; ev = {type:'snap'|'unsnap'|'move'|'fix'|'set'|'replay', id}
//   spec.name                                         used in announcements ("Reshape board")
//   spec.toothWords {tab, socket}                     what a tooth means here (default needs / has); spec.keyLabel heads the slot key
(function(){
'use strict';
const esc = s => String(s == null ? '' : s).replace(/[&<>"']/g, c => ({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
const reduced = () => window.matchMedia && matchMedia('(prefers-reduced-motion: reduce)').matches;
const sleep = ms => new Promise(r => setTimeout(r, reduced() ? 0 : ms));
const clone = s => JSON.parse(JSON.stringify(s));
// the tooth: identical to snap.js keySVG's cup (x = 2 + i*18; 14 wide; 8 deep)
const cup = x => `M${x},0 V3 Q${x},8 ${x+5},8 H${x+9} Q${x+14},8 ${x+14},3 V0`;
// Tooth shapes and colours are rows (teeth_schemes.csv, teeth_marks.csv, teeth_grains.csv; make_teeth.py writes them
// here). A scheme says what the shape shows and what the colour shows (the join, the role or the grain), so colour is a
// second clue, never a repeat of the shape (Will, 2026-12-16). People pick the scheme that reads best to them.
const TEETH = /*TEETH*/{"schemes":[{"scheme":"join","label":"Shape is the join","shape_by":"slot","colour_by":"role","default":"1","why":"Will (2026-12-16): nubs shaped like what they join to. Same shape on a tab and a socket means they fit; colour says which side is the measure and which the dimension."},{"scheme":"role","label":"Shape is the role","shape_by":"role","colour_by":"slot","default":"","why":"Will (2026-12-16): triangles could be dimensions. Shape says what kind of piece it is at a glance; colour tells the facts apart."},{"scheme":"grain","label":"Shape is the grain","shape_by":"grain","colour_by":"slot","default":"","why":"Will (2026-12-16): nubs could point to the grain. Facts counted per month look alike, facts counted per event look alike; colour still names the fact."},{"scheme":"plain","label":"Plain cups","shape_by":"none","colour_by":"none","default":"","why":"The first look: one cup for every tooth, told apart only by position. Kept for anyone who finds shapes busy."}],"marks":[{"by":"slot","value":"0","shape":"round","colour":"#E69F00","says":"first fact on the plate"},{"by":"slot","value":"1","shape":"triangle","colour":"#56B4E9","says":"second fact on the plate"},{"by":"slot","value":"2","shape":"square","colour":"#CC79A7","says":"third fact on the plate"},{"by":"slot","value":"3","shape":"dovetail","colour":"#0072B2","says":"fourth fact on the plate"},{"by":"slot","value":"4","shape":"twin","colour":"#D55E00","says":"fifth fact on the plate"},{"by":"slot","value":"5","shape":"round","colour":"#F0E442","says":"sixth fact on the plate (shapes repeat after five; colour still differs)"},{"by":"role","value":"tab","shape":"square","colour":"#009E73","says":"a measure: its tabs hang under it"},{"by":"role","value":"socket","shape":"triangle","colour":"#0072B2","says":"a dimension: its sockets are cut into its top"},{"by":"role","value":"filter","shape":"round","colour":"#E69F00","says":"a filter: what it applies to"},{"by":"grain","value":"month","shape":"square","colour":"#56B4E9","says":"counted once per person per month, such as member months"},{"by":"grain","value":"event","shape":"triangle","colour":"#E69F00","says":"counted once per thing that happened, such as a claim"},{"by":"grain","value":"raw","shape":"round","colour":"#999999","says":"counted once per raw row, before any cleaning"},{"by":"none","value":"","shape":"round","colour":"","says":"the plain cup"}],"grains":[{"fact":"member_month","grain":"month","says":"One row per member per month covered"},{"fact":"claim_event","grain":"event","says":"One row per settled claim"},{"fact":"claim_held","grain":"event","says":"One row per held claim chain"},{"fact":"intake","grain":"raw","says":"One row per raw intake row"}]}/*/TEETH*/;
const SHAPES = {   // 14 wide, 8 deep, hanging from y=0 like the cup
  round: cup,
  triangle: x => `M${x},0 L${x+7},8 L${x+14},0`,
  square: x => `M${x+1},0 V7 H${x+13} V0`,
  dovetail: x => `M${x+3},0 L${x},8 H${x+14} L${x+11},0`,
  twin: x => `M${x},0 L${x+3.5},8 L${x+7},3 L${x+10.5},8 L${x+14},0`
};
const teethScheme = () => { let s = null; try { s = localStorage.getItem('derpy.teeth'); } catch (e) {} const all = TEETH.schemes; return all.find(r => r.scheme === s) || all.find(r => r.default === '1') || all[0]; };
const markOf = (by, v) => TEETH.marks.find(m => m.by === by && m.value === String(v)) || TEETH.marks.find(m => m.by === 'none');
const grainOf = f => (TEETH.grains.find(g => g.fact === f) || {}).grain;
// a = {slot: position, role: 'tab'|'socket'|'filter', fact: the fact's id (for its grain)}
function toothLook(x, a){
  const sc = teethScheme(), val = by => by === 'slot' ? (a.slot % 6) : by === 'role' ? a.role : by === 'grain' ? (grainOf(a.fact) || '') : '';
  const sh = markOf(sc.shape_by, val(sc.shape_by)), co = sc.colour_by === 'none' ? null : markOf(sc.colour_by, val(sc.colour_by));
  return {d: (SHAPES[sh.shape] || cup)(x), colour: co && co.colour, shape: sh.shape, scheme: sc.scheme};
}
function toothAttrs(x, a){
  const t = toothLook(x, a);
  return ` d="${t.d}" data-tx="${x}" data-sl="${a.slot}" data-ro="${a.role}" data-fa="${esc(a.fact || '')}" data-sh="${t.shape}"${t.colour ? ` style="--tc:${t.colour}"` : ''}`;
}
// change the scheme everywhere at once: every tooth on the page carries what it needs to be redrawn
function setTeeth(scheme){
  try { localStorage.setItem('derpy.teeth', scheme); } catch (e) {}
  document.documentElement.dataset.teeth = teethScheme().scheme;
  document.querySelectorAll('path[data-tx]').forEach(p => {
    const t = toothLook(+p.dataset.tx, {slot: +p.dataset.sl, role: p.dataset.ro, fact: p.dataset.fa});
    p.setAttribute('d', t.d); p.dataset.sh = t.shape; if (t.colour) p.style.setProperty('--tc', t.colour); else p.style.removeProperty('--tc');
  });
  document.querySelectorAll('.teethpick button').forEach(b => b.setAttribute('aria-pressed', b.dataset.teeth === teethScheme().scheme));
}
function teethPicker(){
  const cur = teethScheme().scheme;
  return `<span class="teethpick" role="group" aria-label="What the tooth shapes show">` + TEETH.schemes.map(r => `<button type="button" data-teeth="${esc(r.scheme)}" aria-pressed="${r.scheme === cur}" title="${esc(r.why)}">${esc(r.label)}</button>`).join('') + '</span>';
}
if (typeof document !== 'undefined') {
  document.addEventListener('click', e => { const b = e.target.closest && e.target.closest('.teethpick button'); if (b) setTeeth(b.dataset.teeth); });
  document.documentElement.dataset.teeth = teethScheme().scheme;
}

function teethSVG(spec, id, st){
  const P = spec.pieces[id], rail = railOf(spec, P.rail), kind = rail ? rail.kind : 'plain';
  if (kind === 'plain' || !spec.slots.length) return '';
  const have = new Set(teethOf(spec, id, st)), w = 2 + spec.slots.length * 18;
  const parts = spec.slots.map((s, i) => {
    const x = 2 + i*18, t = spec.tooth ? (spec.tooth(id, s.id, st) || '') : '';
    if (kind === 'tab') return have.has(s.id) ? `<path class="t need${t ? ' ' + t : ''}" data-f="${esc(s.id)}"${toothAttrs(x, {slot: i, role: 'tab', fact: s.id})}><title>${esc(s.label)}</title></path>` : '';
    return have.has(s.id) ? `<path class="s reach${t ? ' ' + t : ''}" data-f="${esc(s.id)}"${toothAttrs(x, {slot: i, role: 'socket', fact: s.id})}><title>${esc(s.label)}</title></path>`
      : (t === 'clash' ? `<path class="s miss clash" data-f="${esc(s.id)}" d="M${x+2},0 L${x+12},0 L${x+7},7 Z"><title>${esc(s.label)}: missing</title></path>`   // the failed check, loud
      : `<rect class="s miss${t ? ' ' + t : ''}" data-f="${esc(s.id)}" x="${x+3}" y="0" width="8" height="2.5"/>`);
  }).join('');
  const list = spec.slots.filter(s => have.has(s.id)).map(s => s.label).join(', ') || 'none';
  const words = spec.toothWords || {tab: 'needs', socket: 'has'};
  return `<svg class="teeth" viewBox="0 0 ${w} 9" width="${w}" height="9" style="width:${w}px" aria-hidden="true"><title>${esc(P.label)} ${kind === 'tab' ? words.tab : words.socket}: ${esc(list)}</title>${parts}</svg>`;
}
const railOf = (spec, r) => spec.rails.find(x => x.id === r);
// a piece's teeth: a list, or a function of the board (an "as of" piece can add a socket to the grain, say)
const teethOf = (spec, id, st) => { const t = spec.pieces[id].teeth; return (typeof t === 'function' ? t(st) : t) || []; };

function board(root, spec){
  const B = {spec, state: clone(spec.state || {}), busy: false, history: []};
  spec.rails.forEach(r => { if (!B.state[r.id]) B.state[r.id] = []; });
  root.classList.add('skit', 'snapboard');
  root.innerHTML = `<div class="skit-sentence" role="group" aria-label="${esc(spec.name || 'Snap board')}"></div><div class="skit-key" aria-hidden="true"></div>
    <div class="skit-tray" aria-label="Pieces you can snap in"></div>
    <div class="skit-tools"><button class="chipbtn skit-replay" type="button" title="Rebuild this board piece by piece, in front of you. You end with the same board.">▶ Snap it together</button><button class="chipbtn skit-undo" type="button" disabled>Undo</button></div>
    <div class="snapcast"></div><div class="snapsr" aria-live="polite"></div>`;
  const $ = s => root.querySelector(s), $$ = s => [...root.querySelectorAll(s)];
  const cast = $('.snapcast'), live = $('.snapsr');
  const say = t => { live.textContent = ''; setTimeout(() => live.textContent = t, 30); };
  const where = id => spec.rails.find(r => B.state[r.id].includes(id));
  const onBoard = id => !!where(id);

  function pieceHTML(id, inTray){
    const P = spec.pieces[id], rail = railOf(spec, P.rail), kind = rail ? rail.kind : 'plain';
    const dk = kind === 'tab' ? 'meas' : kind === 'socket' ? 'dim' : 'plain';
    const F = inTray ? spec.fit(id, P.rail, B.state) : {ok: true};
    const words = spec.toothWords || {tab: 'needs', socket: 'has'}, tl = (spec.slots || []).filter(s => teethOf(spec, id, B.state).includes(s.id)).map(s => s.label);
    const aria = `${P.label}${P.tip ? ', ' + P.tip : ''}.${tl.length && kind !== 'plain' ? ` It ${kind === 'tab' ? words.tab : words.socket} ${tl.join(', ')}.` : ''} ${inTray ? (F.ok ? 'Enter snaps it in.' : 'Won’t fit: ' + (F.plain || F.why)) : 'Delete takes it out, Alt and an arrow key moves it.'}`;
    return `<span class="chip${inTray ? ' skit-in-tray' : ''}${inTray && !F.ok ? ' skit-nofit' : ''}" draggable="true" tabindex="0" role="group" aria-label="${esc(aria)}" data-kind="${dk}" data-id="${esc(id)}" title="${esc(P.tip || '')}">` +
      `<span class="cb"><i style="background:${esc((typeof P.hue === 'function' ? P.hue(B.state) : P.hue) || '#9c9ca8')}"></i></span><span class="skit-lab">${esc(P.label)}</span>${P.note ? `<span class="skit-note">${esc(P.note)}</span>` : ''}` +
      (inTray ? '' : `<button class="x" type="button" tabindex="-1" data-out="${esc(id)}" aria-label="Take out ${esc(P.label)}">×</button>`) + teethSVG(spec, id, B.state) + '</span>';
  }
  function render(fresh){
    closePop();   // a refusal's words and fixes describe the board it was raised on; any redraw retires it
    $('.skit-sentence').innerHTML = spec.rails.map(r => `<div class="shelf skit-rail" data-rail="${esc(r.id)}"${r.flex ? ` style="flex:${esc(r.flex)}"` : ''}><h4><span class="kw">${esc(r.kw)}</span><span class="what">${esc(r.what || '')}</span></h4><div class="chips">${B.state[r.id].map(id => pieceHTML(id)).join('') || `<span class="skit-empty">${esc(r.empty || 'drop a piece here')}</span>`}</div></div>`).join('');
    const sk = root.querySelector('.skit-key');
    if (sk) sk.innerHTML = spec.slots.length ? `<span>${esc(spec.keyLabel || 'Tooth positions, left to right')}:</span>` + spec.slots.map((s, i) => `<span><svg class="teeth key" width="15" height="9" aria-hidden="true"><path class="t need"${toothAttrs(0.5, {slot: i, role: 'tab', fact: s.id})}/></svg><b>${i + 1}</b> ${esc(s.label)}</span>`).join('') + teethPicker() : '';
    const tray = (spec.tray || []).filter(id => !onBoard(id));
    $('.skit-tray').innerHTML = tray.length ? `<span class="skit-traylab">${esc(spec.trayLabel || 'Pieces')}</span>` + tray.map(id => pieceHTML(id, true)).join('') : `<span class="skit-traylab">${esc(spec.trayLabel || 'Pieces')}</span><span class="skit-empty">every piece is on the board</span>`;
    if (fresh){ const c = $(`.skit-sentence .chip[data-id="${CSS.escape(fresh)}"]`); if (c && !reduced()) c.classList.add('snapin'); }
    $('.skit-undo').disabled = !B.history.length || B.busy;
  }
  function changed(ev){ render(ev && (ev.type === 'snap' || ev.type === 'fix') ? ev.id : null); if (spec.onChange) spec.onChange(B.state, ev || {type: 'set'}); }
  function push(){ B.history.push(clone(B.state)); if (B.history.length > 60) B.history.shift(); }

  // ------------------------------------------------------------ the three moves: snap, refuse, unsnap
  function snap(id, idx){
    const P = spec.pieces[id]; if (!P) return {ok: false, why: 'Not a piece on this board.'};
    if (onBoard(id)) return {ok: true, dup: true};
    const F = spec.fit(id, P.rail, B.state);
    if (!F.ok) return F;
    push();
    const r = B.state[P.rail]; const rail = railOf(spec, P.rail);
    let swapped = [];
    if (rail.max && r.length >= rail.max) swapped = r.splice(0, r.length - rail.max + 1); // a one-piece rail swaps its piece
    r.splice(idx == null ? r.length : Math.max(0, Math.min(idx, r.length)), 0, id);
    changed({type: 'snap', id}); tick(true);
    say(`${P.label} snapped into ${rail.kw}.${swapped.length ? ' ' + swapped.map(x => spec.pieces[x].label).join(', ') + ' went back to the tray (one at a time here).' : ''} ${F.forecast || ''}`);
    if (swapped.length) toastIn(`${P.label} replaced ${swapped.map(x => spec.pieces[x].label).join(', ')}: ${rail.kw} holds one piece`);
    return F;
  }
  // a short visible note inside the board (the live region says the same for screen readers)
  function toastIn(t){ let n = root.querySelector('.skit-toast'); if (!n){ n = document.createElement('div'); n.className = 'skit-toast'; root.appendChild(n); } n.textContent = t; n.classList.remove('on'); void n.offsetWidth; n.classList.add('on'); clearTimeout(B.tt); B.tt = setTimeout(() => n.classList.remove('on'), 2600); }
  function unsnap(id){
    const w = where(id); if (!w) return false;
    push(); B.state[w.id] = B.state[w.id].filter(x => x !== id);
    if (spec.after) spec.after(B.state, {type: 'unsnap', id});
    changed({type: 'unsnap', id}); say(`${spec.pieces[id].label} taken out.`);
    return true;
  }
  function move(id, d){
    const w = where(id); if (!w) return; const a = B.state[w.id], i = a.indexOf(id), j = i + d;
    if (j < 0 || j >= a.length) return; push(); a.splice(i, 1); a.splice(j, 0, id); changed({type: 'move', id});
    const c = $(`.skit-sentence .chip[data-id="${CSS.escape(id)}"]`); c && c.focus();
  }
  function refuse(id, F, x, y){
    closePop();
    const P = spec.pieces[id];
    $$('.skit-sentence .chip').forEach(c => c.classList.toggle('clash', (F.clashes || []).includes(c.dataset.id)));
    const pop = document.createElement('div'); pop.className = 'snappop'; pop.setAttribute('role', 'alertdialog'); pop.setAttribute('aria-label', `${P.label} won’t fit`);
    pop.innerHTML = `<b>${esc(P.label)} won’t fit</b><p>${esc(F.plain || F.why)}</p>${F.plain && F.why && F.why !== F.plain ? `<details><summary>The technical reason</summary>${esc(F.why)}</details>` : ''}` +
      `<div class="acts">${(F.fixes || []).map((f, i) => `<button type="button" class="${f.go === false ? '' : 'go'}" data-fix="${i}">${esc(f.label)}</button>`).join('')}<button type="button" data-close>Leave it</button></div>`;
    const r = root.getBoundingClientRect();
    pop.style.left = Math.max(4, Math.min((x == null ? r.width / 3 : x - r.left), r.width - 390)) + 'px';
    pop.style.top = Math.max(4, (y == null ? 40 : y - r.top) + 8) + 'px';
    root.appendChild(pop);
    pop.addEventListener('click', e => {
      const fb = e.target.closest('[data-fix]');
      if (fb){ const f = F.fixes[+fb.dataset.fix]; push(); f.apply(B.state); closePop(); changed({type: 'fix', id}); tick(true); say(`${f.label}. Done.`); return; }
      if (e.target.closest('[data-close]')) closePop(true);
    });
    B.popFrom = document.activeElement;
    const first = pop.querySelector('button'); first && first.focus();
    tick(false); say(`${P.label} won’t fit. ${F.plain || F.why}`);
    if (spec.onRefuse) spec.onRefuse(id, F);
  }
  function closePop(restore){ const had = $$('.snappop'); had.forEach(p => p.remove()); $$('.chip.clash').forEach(c => c.classList.remove('clash')); if (restore && had.length && B.popFrom && document.contains(B.popFrom)) B.popFrom.focus(); }
  function tick(ok){
    if (window.FEEL && FEEL.snapped) return FEEL.snapped(ok); // the feel layer owns sound when it is on the page
    if (!B.sound) return;
    try { const C = B.ac || (B.ac = new (window.AudioContext || window.webkitAudioContext)()); const o = C.createOscillator(), g = C.createGain();
      o.frequency.value = ok ? 880 : 140; o.type = ok ? 'triangle' : 'sawtooth'; g.gain.setValueAtTime(.05, C.currentTime); g.gain.exponentialRampToValueAtTime(.0001, C.currentTime + (ok ? .07 : .2));
      o.connect(g); g.connect(C.destination); o.start(); o.stop(C.currentTime + .25); } catch (e) {}
  }
  // a piece parked off its home rail (a held value, say) goes home only if it fits now
  function goHome(id, idx, x, y){
    const P = spec.pieces[id], w = where(id); if (!w || w.id === P.rail) return {ok: true};
    const F = spec.fit(id, P.rail, B.state);
    if (!F.ok){ refuse(id, F, x, y); return F; }
    push(); B.state[w.id] = B.state[w.id].filter(x2 => x2 !== id); const r = B.state[P.rail];
    r.splice(idx == null ? r.length : Math.min(idx, r.length), 0, id);
    changed({type: 'snap', id}); tick(true); say(`${P.label} snapped in. ${F.forecast || ''}`);
    return F;
  }
  function attempt(id, idx, x, y){
    const F = snap(id, idx);
    if (!F.ok) refuse(id, F, x, y);
    return F;
  }

  // ------------------------------------------------------------ drag and drop (same feel as Build: gap, forecast, glow)
  let gap = null;
  function indexAt(chips, x, y, skip){
    const cs = [...chips.querySelectorAll('.chip')].filter(c => c.dataset.id !== skip);
    let i = 0; for (const c of cs){ const r = c.getBoundingClientRect(); if (y > r.bottom + 4) { i++; continue; } if (y >= r.top - 6 && x > r.left + r.width / 2) i++; }
    return i;
  }
  root.addEventListener('dragstart', e => {
    const c = e.target.closest('.chip'); if (!c || B.busy) return;
    const id = c.dataset.id, from = c.classList.contains('skit-in-tray') ? 'tray' : 'board';
    const parked = from === 'board' && where(id) && where(id).id !== spec.pieces[id].rail;
    const F = from === 'board' && !parked ? {ok: true} : spec.fit(id, spec.pieces[id].rail, B.state);
    B.drag = {id, from, F};
    try { e.dataTransfer.setData('text/plain', id); e.dataTransfer.effectAllowed = 'move'; } catch (err) {}
    root.classList.add('dragging'); c.classList.add('lifted');
    const rail = $(`.skit-rail[data-rail="${CSS.escape(spec.pieces[id].rail)}"]`); rail && rail.classList.add('target', F.ok ? 'fits' : 'locked');
    cast.innerHTML = from === 'board' && !parked ? '<b>Move it</b> · or drop it off the board to take it out' : F.ok ? `<b>Snaps in</b>${F.forecast ? ' · ' + esc(F.forecast) : ''}` : `<b>Won’t fit</b> · ${esc(F.plain || F.why)}`;
    cast.classList.toggle('no', !F.ok); cast.classList.add('on');
  });
  root.addEventListener('dragover', e => {
    if (!B.drag) return; e.preventDefault();
    const rail = e.target.closest('.skit-rail'), home = spec.pieces[B.drag.id].rail;
    $$('.skit-rail').forEach(r => r.classList.toggle('over', r === rail));
    if (rail && rail.dataset.rail === home && B.drag.F.ok){
      const chips = rail.querySelector('.chips'), i = indexAt(chips, e.clientX, e.clientY, B.drag.id);
      if (B.drag.idx !== i || !gap){ gap && gap.remove(); gap = document.createElement('span'); gap.className = 'gap';
        const cs = [...chips.querySelectorAll('.chip')].filter(c => c.dataset.id !== B.drag.id); chips.insertBefore(gap, cs[i] || null); requestAnimationFrame(() => gap && gap.classList.add('open')); B.drag.idx = i; }
    }
  });
  root.addEventListener('drop', e => {
    if (!B.drag) return; e.preventDefault();
    const {id, from, idx} = B.drag; const inSentence = e.target.closest('.skit-sentence');
    cleanup();
    if (from === 'board'){
      if (!inSentence) { unsnap(id); return; }
      const tr = e.target.closest('.skit-rail');
      if (tr && tr.dataset.rail === spec.pieces[id].rail && where(id).id !== tr.dataset.rail){ goHome(id, idx, e.clientX, e.clientY); return; }
      const w = where(id), a = B.state[w.id], i = a.indexOf(id); const j = idx == null ? i : idx;
      if (j !== i){ push(); a.splice(i, 1); a.splice(Math.min(j, a.length), 0, id); changed({type: 'move', id}); }
      return;
    }
    if (inSentence || e.target.closest('.skit-tray') === null) attempt(id, idx, e.clientX, e.clientY);
  });
  // a page can redraw a board's container (Staging does, per file): a detached board ignores the document from then on
  // a page can redraw a board's container (Staging does, per file): a detached board unhooks itself from the document
  const docOver = e => { if (!document.contains(root)) return unhook(); if (B.drag && B.drag.from === 'board' && !root.contains(e.target)) e.preventDefault(); };
  const docDrop = e => { if (!document.contains(root)) return unhook(); if (B.drag && B.drag.from === 'board' && !root.contains(e.target)){ e.preventDefault(); const id = B.drag.id; cleanup(); unsnap(id); } };
  const docEnd = () => { if (!document.contains(root)) return unhook(); if (B.drag) cleanup(); };
  function unhook(){ document.removeEventListener('dragover', docOver); document.removeEventListener('drop', docDrop); document.removeEventListener('dragend', docEnd); }
  document.addEventListener('dragover', docOver); document.addEventListener('drop', docDrop); document.addEventListener('dragend', docEnd);
  function cleanup(){ B.drag = null; root.classList.remove('dragging'); cast.classList.remove('on'); gap && gap.remove(); gap = null; $$('.skit-rail').forEach(r => r.classList.remove('target', 'fits', 'locked', 'over')); $$('.lifted').forEach(c => c.classList.remove('lifted')); }

  // ------------------------------------------------------------ clicks and keys (every move works without a mouse)
  root.addEventListener('click', e => {
    const out = e.target.closest('[data-out]'); if (out){ unsnap(out.dataset.out); return; }
    if (e.target.closest('.skit-replay')){ B.busy ? B.stop = true : replay(); return; }
    if (e.target.closest('.skit-undo')){ undo(); return; }
    const pk = e.target.closest('.skit-sentence .chip'); if (pk && !B.busy && where(pk.dataset.id) && where(pk.dataset.id).id !== spec.pieces[pk.dataset.id].rail){ const r = pk.getBoundingClientRect(); goHome(pk.dataset.id, null, r.left, r.bottom); return; }
    const t = e.target.closest('.skit-in-tray'); if (t && !B.busy){ const r = t.getBoundingClientRect(); attempt(t.dataset.id, null, r.left, r.bottom); }
  });
  root.addEventListener('keydown', e => {
    if (e.key === 'Escape' && root.querySelector('.snappop')){ closePop(true); return; }
    const c = e.target.classList && e.target.classList.contains('chip') ? e.target : null; if (!c || B.busy) return;
    const id = c.dataset.id;
    if (c.classList.contains('skit-in-tray') && (e.key === 'Enter' || e.key === ' ')){ e.preventDefault(); const r = c.getBoundingClientRect(); const F = attempt(id, null, r.left, r.bottom);
      if (F.ok){ const n = root.querySelector(`.skit-sentence .chip[data-id="${CSS.escape(id)}"]`); n && n.focus(); } return; }
    if (!c.classList.contains('skit-in-tray')){
      if ((e.key === 'Enter' || e.key === ' ') && where(id) && where(id).id !== spec.pieces[id].rail){ e.preventDefault(); const r = c.getBoundingClientRect(); goHome(id, null, r.left, r.bottom); return; }
      if (e.key === 'Delete' || e.key === 'Backspace'){ e.preventDefault();
        const all = [...root.querySelectorAll('.skit-sentence .chip')], i = all.indexOf(c), next = (all[i + 1] || all[i - 1] || {}).dataset;
        unsnap(id); const n = (next && root.querySelector(`.skit-sentence .chip[data-id="${CSS.escape(next.id)}"]`)) || root.querySelector('.skit-tray .chip'); n && n.focus(); }
      if (e.altKey && (e.key === 'ArrowLeft' || e.key === 'ArrowRight')){ e.preventDefault(); move(id, e.key === 'ArrowLeft' ? -1 : 1); }
    }
  });
  function undo(){ if (B.busy || !B.history.length) return; B.state = B.history.pop(); closePop(); changed({type: 'set'}); say('Undone.'); }

  // ------------------------------------------------------------ build it in front of me
  async function fly(id, rid){
    const src = root.querySelector(`.skit-tray .chip[data-id="${CSS.escape(id)}"]`) || root.querySelector('.skit-tray');
    const rail = root.querySelector(`.skit-rail[data-rail="${CSS.escape(rid || spec.pieces[id].rail)}"] .chips`);
    if (!src || !rail || reduced()) return;
    const a = src.getBoundingClientRect(), b = rail.getBoundingClientRect();
    const f = document.createElement('div'); f.className = 'snapfly'; f.textContent = spec.pieces[id].label;
    f.style.left = a.left + 'px'; f.style.top = a.top + 'px'; document.body.appendChild(f);
    await sleep(20); f.style.left = (b.left + Math.min(b.width - 80, rail.querySelectorAll('.chip').length * 130)) + 'px'; f.style.top = b.top + 'px';
    await sleep(440); f.remove();
  }
  async function replay(){
    if (B.busy) return; closePop();
    const target = clone(B.state), order = spec.rails.flatMap(r => target[r.id].map(id => [r.id, id]));
    B.busy = true; B.stop = false; root.classList.add('busy');
    const btn = $('.skit-replay'); btn.textContent = '■ Stop the replay';
    spec.rails.forEach(r => B.state[r.id] = []); changed({type: 'replay'});
    for (const [rid, id] of order){
      if (B.stop) break;
      await sleep(160); await fly(id, rid);
      B.state[rid].push(id); // back on the rail it was on (a fix can park a piece off its home rail, say in holds)
      changed({type: 'snap', id}); tick(true); await sleep(spec.replayPause || 380);
    }
    if (B.stop){ B.state = target; changed({type: 'set'}); }
    B.busy = false;   // the replay ends on the board it started from, so it adds no undo step
    root.classList.remove('busy'); btn.textContent = '▶ Snap it together'; render();
    if (spec.onChange) spec.onChange(B.state, {type: 'replayed'});
    say('Snapped together.');
    return B.state;
  }

  Object.assign(B, {snap, unsnap, goHome, attempt, refuse, move, undo, replay, render, closePop, where, onBoard,
    set(st){ if (B.busy) return; push(); B.state = clone(st); spec.rails.forEach(r => { if (!B.state[r.id]) B.state[r.id] = []; }); changed({type: 'set'}); },
    // the page changed the board's state from outside (Curate's cards, say): one undo step, no onChange echo
    adopt(st){ if (B.busy) return; push(); B.state = clone(st); render(); },
    fitOf: id => spec.fit(id, spec.pieces[id].rail, B.state), sound: false});
  render(); if (spec.onChange) spec.onChange(B.state, {type: 'set'});
  return B;
}

window.SnapKit = {board, cup, teethSVG, teethOf, esc, tooth: toothAttrs, toothLook, setTeeth, teethPicker, TEETH, shapes: SHAPES};
})();
