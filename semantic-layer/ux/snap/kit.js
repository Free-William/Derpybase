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
(function(){
'use strict';
const esc = s => String(s == null ? '' : s).replace(/[&<>"']/g, c => ({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
const reduced = () => window.matchMedia && matchMedia('(prefers-reduced-motion: reduce)').matches;
const sleep = ms => new Promise(r => setTimeout(r, reduced() ? 0 : ms));
const clone = s => JSON.parse(JSON.stringify(s));
// the tooth: identical to snap.js keySVG's cup (x = 2 + i*18; 14 wide; 8 deep)
const cup = x => `M${x},0 V3 Q${x},8 ${x+5},8 H${x+9} Q${x+14},8 ${x+14},3 V0`;

function teethSVG(spec, id, st){
  const P = spec.pieces[id], rail = railOf(spec, P.rail), kind = rail ? rail.kind : 'plain';
  if (kind === 'plain' || !spec.slots.length) return '';
  const have = new Set(teethOf(spec, id, st)), w = 2 + spec.slots.length * 18;
  const parts = spec.slots.map((s, i) => {
    const x = 2 + i*18, t = spec.tooth ? (spec.tooth(id, s.id, st) || '') : '';
    if (kind === 'tab') return have.has(s.id) ? `<path class="t need${t ? ' ' + t : ''}" data-f="${esc(s.id)}" d="${cup(x)}"><title>${esc(s.label)}</title></path>` : '';
    return have.has(s.id) ? `<path class="s reach${t ? ' ' + t : ''}" data-f="${esc(s.id)}" d="${cup(x)}"><title>${esc(s.label)}</title></path>`
      : `<rect class="s miss${t ? ' ' + t : ''}" data-f="${esc(s.id)}" x="${x+3}" y="0" width="8" height="2.5"/>`;
  }).join('');
  const list = spec.slots.filter(s => have.has(s.id)).map(s => s.label).join(', ') || 'none';
  return `<svg class="teeth" viewBox="0 0 ${w} 9" width="${w}" height="9" style="width:${w}px" aria-hidden="true"><title>${esc(P.label)} ${kind === 'tab' ? 'needs' : 'has'}: ${esc(list)}</title>${parts}</svg>`;
}
const railOf = (spec, r) => spec.rails.find(x => x.id === r);
// a piece's teeth: a list, or a function of the board (an "as of" piece can add a socket to the grain, say)
const teethOf = (spec, id, st) => { const t = spec.pieces[id].teeth; return (typeof t === 'function' ? t(st) : t) || []; };

function board(root, spec){
  const B = {spec, state: clone(spec.state || {}), busy: false, history: []};
  spec.rails.forEach(r => { if (!B.state[r.id]) B.state[r.id] = []; });
  root.classList.add('skit', 'snapboard');
  root.innerHTML = `<div class="skit-sentence" role="group" aria-label="${esc(spec.name || 'Snap board')}"></div>
    <div class="skit-tray" aria-label="Pieces you can snap in"></div>
    <div class="skit-tools"><button class="chipbtn skit-replay" type="button">▶ Snap it together</button><button class="chipbtn skit-undo" type="button" disabled>Undo</button></div>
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
    const aria = `${P.label}${P.tip ? ', ' + P.tip : ''}. ${inTray ? (F.ok ? 'Enter snaps it in.' : 'Won’t fit: ' + (F.plain || F.why)) : 'Delete takes it out, Alt and an arrow key moves it.'}`;
    return `<span class="chip${inTray ? ' skit-in-tray' : ''}${inTray && !F.ok ? ' skit-nofit' : ''}" draggable="true" tabindex="0" role="group" aria-label="${esc(aria)}" data-kind="${dk}" data-id="${esc(id)}" title="${esc(P.tip || '')}">` +
      `<span class="cb"><i style="background:${esc(P.hue || '#9c9ca8')}"></i></span><span class="skit-lab">${esc(P.label)}</span>${P.note ? `<span class="skit-note">${esc(P.note)}</span>` : ''}` +
      (inTray ? '' : `<button class="x" type="button" data-out="${esc(id)}" aria-label="Take out ${esc(P.label)}">×</button>`) + teethSVG(spec, id, B.state) + '</span>';
  }
  function render(fresh){
    $('.skit-sentence').innerHTML = spec.rails.map(r => `<div class="shelf skit-rail" data-rail="${esc(r.id)}"${r.flex ? ` style="flex:${esc(r.flex)}"` : ''}><h4><span class="kw">${esc(r.kw)}</span><span class="what">${esc(r.what || '')}</span></h4><div class="chips">${B.state[r.id].map(id => pieceHTML(id)).join('') || `<span class="skit-empty">${esc(r.empty || 'drop a piece here')}</span>`}</div></div>`).join('');
    const tray = (spec.tray || []).filter(id => !onBoard(id));
    $('.skit-tray').innerHTML = tray.length ? `<span class="skit-traylab">${esc(spec.trayLabel || 'Pieces')}</span>` + tray.map(id => pieceHTML(id, true)).join('') : `<span class="skit-traylab">${esc(spec.trayLabel || 'Pieces')}</span><span class="skit-empty">every piece is on the board</span>`;
    if (fresh){ const c = $(`.skit-sentence .chip[data-id="${CSS.escape(fresh)}"]`); if (c && !reduced()) c.classList.add('snapin'); }
    $('.skit-undo').disabled = !B.history.length;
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
    if (rail.max && r.length >= rail.max) r.splice(0, r.length - rail.max + 1); // a one-piece rail swaps its piece
    r.splice(idx == null ? r.length : Math.max(0, Math.min(idx, r.length)), 0, id);
    changed({type: 'snap', id}); tick(true); say(`${P.label} snapped in. ${F.forecast || ''}`);
    return F;
  }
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
    pop.innerHTML = `<b>${esc(P.label)} won’t fit</b><p>${esc(F.plain || F.why)}</p>${F.plain && F.why && F.why !== F.plain ? `<details><summary>In the store’s words</summary>${esc(F.why)}</details>` : ''}` +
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
    if (!B.sound) return;
    try { const C = B.ac || (B.ac = new (window.AudioContext || window.webkitAudioContext)()); const o = C.createOscillator(), g = C.createGain();
      o.frequency.value = ok ? 880 : 140; o.type = ok ? 'triangle' : 'sawtooth'; g.gain.setValueAtTime(.05, C.currentTime); g.gain.exponentialRampToValueAtTime(.0001, C.currentTime + (ok ? .07 : .2));
      o.connect(g); g.connect(C.destination); o.start(); o.stop(C.currentTime + .25); } catch (e) {}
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
    const F = from === 'board' ? {ok: true} : spec.fit(id, spec.pieces[id].rail, B.state);
    B.drag = {id, from, F};
    try { e.dataTransfer.setData('text/plain', id); e.dataTransfer.effectAllowed = 'move'; } catch (err) {}
    root.classList.add('dragging'); c.classList.add('lifted');
    const rail = $(`.skit-rail[data-rail="${CSS.escape(spec.pieces[id].rail)}"]`); rail && rail.classList.add('target', F.ok ? 'fits' : 'locked');
    cast.innerHTML = from === 'board' ? '<b>Move it</b> · or drop it off the board to take it out' : F.ok ? `<b>Snaps in</b>${F.forecast ? ' · ' + esc(F.forecast) : ''}` : `<b>Won’t fit</b> · ${esc(F.plain || F.why)}`;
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
      const w = where(id), a = B.state[w.id], i = a.indexOf(id); const j = idx == null ? i : idx;
      if (j !== i){ push(); a.splice(i, 1); a.splice(Math.min(j, a.length), 0, id); changed({type: 'move', id}); }
      return;
    }
    if (inSentence || e.target.closest('.skit-tray') === null) attempt(id, idx, e.clientX, e.clientY);
  });
  // a page can redraw a board's container (Staging does, per file): a detached board ignores the document from then on
  document.addEventListener('dragover', e => { if (!document.contains(root)) return; if (B.drag && B.drag.from === 'board' && !root.contains(e.target)) e.preventDefault(); });
  document.addEventListener('drop', e => { if (!document.contains(root)) return; if (B.drag && B.drag.from === 'board' && !root.contains(e.target)){ e.preventDefault(); const id = B.drag.id; cleanup(); unsnap(id); } });
  document.addEventListener('dragend', () => { if (B.drag) cleanup(); });
  function cleanup(){ B.drag = null; root.classList.remove('dragging'); cast.classList.remove('on'); gap && gap.remove(); gap = null; $$('.skit-rail').forEach(r => r.classList.remove('target', 'fits', 'locked', 'over')); $$('.lifted').forEach(c => c.classList.remove('lifted')); }

  // ------------------------------------------------------------ clicks and keys (every move works without a mouse)
  root.addEventListener('click', e => {
    const out = e.target.closest('[data-out]'); if (out){ unsnap(out.dataset.out); return; }
    if (e.target.closest('.skit-replay')){ B.busy ? B.stop = true : replay(); return; }
    if (e.target.closest('.skit-undo')){ undo(); return; }
    const t = e.target.closest('.skit-in-tray'); if (t && !B.busy){ const r = t.getBoundingClientRect(); attempt(t.dataset.id, null, r.left, r.bottom); }
  });
  root.addEventListener('keydown', e => {
    if (e.key === 'Escape' && root.querySelector('.snappop')){ closePop(true); return; }
    const c = e.target.classList && e.target.classList.contains('chip') ? e.target : null; if (!c || B.busy) return;
    const id = c.dataset.id;
    if (c.classList.contains('skit-in-tray') && (e.key === 'Enter' || e.key === ' ')){ e.preventDefault(); const r = c.getBoundingClientRect(); const F = attempt(id, null, r.left, r.bottom);
      if (F.ok){ const n = root.querySelector(`.skit-sentence .chip[data-id="${CSS.escape(id)}"]`); n && n.focus(); } return; }
    if (!c.classList.contains('skit-in-tray')){
      if (e.key === 'Delete' || e.key === 'Backspace'){ e.preventDefault(); unsnap(id); const n = root.querySelector('.skit-sentence .chip') || root.querySelector('.skit-tray .chip'); n && n.focus(); }
      if (e.altKey && (e.key === 'ArrowLeft' || e.key === 'ArrowRight')){ e.preventDefault(); move(id, e.key === 'ArrowLeft' ? -1 : 1); }
    }
  });
  function undo(){ if (!B.history.length) return; B.state = B.history.pop(); closePop(); changed({type: 'set'}); say('Undone.'); }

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
    const before = clone(B.state); B.busy = true; B.stop = false; root.classList.add('busy');
    const btn = $('.skit-replay'); btn.textContent = '■ Stop';
    spec.rails.forEach(r => B.state[r.id] = []); changed({type: 'replay'});
    for (const [rid, id] of order){
      if (B.stop) break;
      await sleep(160); await fly(id, rid);
      B.state[rid].push(id); // back on the rail it was on (a fix can park a piece off its home rail, say in holds)
      changed({type: 'snap', id}); tick(true); await sleep(spec.replayPause || 380);
    }
    if (B.stop){ B.state = target; changed({type: 'set'}); }
    B.history.push(before); B.busy = false; root.classList.remove('busy'); btn.textContent = '▶ Snap it together'; render();
    if (spec.onChange) spec.onChange(B.state, {type: 'replayed'});
    say('Snapped together.');
    return B.state;
  }

  Object.assign(B, {snap, unsnap, attempt, refuse, move, undo, replay, render, closePop, where, onBoard,
    set(st){ push(); B.state = clone(st); spec.rails.forEach(r => { if (!B.state[r.id]) B.state[r.id] = []; }); changed({type: 'set'}); },
    fitOf: id => spec.fit(id, spec.pieces[id].rail, B.state), sound: false});
  render(); if (spec.onChange) spec.onChange(B.state, {type: 'set'});
  return B;
}

window.SnapKit = {board, cup, teethSVG, teethOf, esc};
})();
