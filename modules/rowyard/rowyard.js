// SPDX-License-Identifier: Apache-2.0
// DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
//
// Rowyard's page. It draws whatever the rows say (levels, machines, sentences, dictionary, orders) and turns every
// click into one edit row. The yard on screen is always the fold of the edit log, so undo, replay and export are the
// same thing. Core (core.js) does all the working out; this file draws, animates and plays quiet sounds.
(function () {
  'use strict';
  const C = window.RowyardCore, M = C.model(window.ROWYARD_ROWS), $ = id => document.getElementById(id);
  const el = (tag, cls, text) => { const e = document.createElement(tag); if (cls) e.className = cls; if (text !== undefined) e.textContent = text; return e; };
  const DIRNAME = {E: 'east', S: 'south', W: 'west', N: 'north'}, STKEY = 'rowyard-v1';
  let saved = {}; try { saved = JSON.parse(localStorage.getItem(STKEY) || '{}') || {}; } catch (e) { saved = {}; }
  saved.logs = saved.logs || {}; saved.won = saved.won || {};
  const S = {level: M.by[saved.level] || M.levels[0], log: [], redo: [], sel: null, tool: 'select', dir: 'E', result: null, d: 1, busy: false, proposal: null};
  const sysCalm = window.matchMedia && window.matchMedia('(prefers-reduced-motion: reduce)').matches;
  let calm = saved.calm === undefined ? sysCalm : saved.calm, soundOn = !!saved.sound;
  const save = () => { saved.level = S.level.id; saved.logs[S.level.id] = S.log; saved.calm = calm; saved.sound = soundOn; try { localStorage.setItem(STKEY, JSON.stringify(saved)); } catch (e) {} };

  // ---- sound: synthesised, off until asked for, low and low-passed; every sound also has a caption line
  let AC = null, bus = null;
  function audio() { if (AC) return AC; const A = window.AudioContext || window.webkitAudioContext; if (!A) return null;
    try { AC = new A(); const lp = AC.createBiquadFilter(); lp.type = 'lowpass'; lp.frequency.value = 1900; bus = AC.createGain(); bus.gain.value = .12; bus.connect(lp); lp.connect(AC.destination); } catch (e) { AC = null; } return AC; }
  function tone(freq, delay, dur, type) { if (!soundOn || !audio()) return; try { const t = AC.currentTime + (delay || 0), o = AC.createOscillator(), g = AC.createGain(); o.type = type || 'sine'; o.frequency.value = freq;
    g.gain.setValueAtTime(0, t); g.gain.linearRampToValueAtTime(.8, t + .012); g.gain.exponentialRampToValueAtTime(.001, t + (dur || .16)); o.connect(g); g.connect(bus); o.start(t); o.stop(t + (dur || .16) + .02); } catch (e) {} }
  const PENTA = [262, 294, 330, 392, 440, 523, 587, 659, 784, 880];
  const SND = {place: () => tone(523, 0, .09, 'triangle'), turn: () => tone(440, 0, .07, 'triangle'), remove: () => tone(247, 0, .1, 'triangle'), word: () => { tone(587, 0, .08); tone(784, .06, .1); },
    step: d => tone(PENTA[d % PENTA.length], 0, .14), made: () => { tone(659, 0, .1); tone(784, .07, .1); tone(988, .14, .16); }, held: () => { tone(196, 0, .2, 'triangle'); tone(175, .12, .24, 'triangle'); },
    lost: () => { tone(220, 0, .2, 'triangle'); tone(185, .16, .3, 'triangle'); }, won: () => { [523, 659, 784, 1047].forEach((f, i) => tone(f, i * .09, .4)); }, define: () => { tone(392, 0, .1); tone(523, .08, .1); tone(659, .16, .2); }};
  function say(text, tone_) { const c = $('caption'); c.textContent = text; c.className = tone_ || ''; }

  // ---- state
  const state = () => C.fold(S.level, S.log);
  const tileAt = (x, y) => C.tileMap(S.level, state())[C.key(x, y)];
  let live = null; // the yard worked out quietly after every edit: feeds the sentence pickers and the in/out ledger
  const group = new Set();
  let multi = false, zoom = 1, playback = null, startPaused = false;
  function push(e, quiet) { if (S.busy) return; S.log.push(e); S.redo = []; changed(quiet); }
  function changed(keepResult) { if (!keepResult) { S.result = null; S.proposal = null; } for (const k in cells) cells[k].classList.remove('lit'); live = C.runAll(M, S.level, state()); save(); render(); }
  function openLevel(L) { if (S.busy) return; group.clear(); multi = false; S.level = L; S.log = (saved.logs[L.id] || []).slice(); S.redo = []; S.sel = null; S.dir = 'E'; S.tool = L.tools.length === 1 ? L.tools[0] : 'select'; S.result = null; S.d = 1; S.proposal = null;
    buildBoard(); changed(); say(''); }

  // ---- board
  const cells = {};
  function buildBoard() { const b = $('board'); b.textContent = ''; b.style.setProperty('--w', S.level.w); for (const k in cells) delete cells[k];
    for (let y = 0; y < S.level.h; y++) for (let x = 0; x < S.level.w; x++) { const c = el('button', 'cell'); c.type = 'button'; c.dataset.x = x; c.dataset.y = y; c.tabIndex = x === 0 && y === 0 ? 0 : -1; cells[C.key(x, y)] = c; b.appendChild(c); }
    size(); }
  function size() { const avail = $('boardpan').clientWidth - 14; const fit = Math.max(34, Math.min(64, Math.floor(avail / S.level.w)));
    const cell = Math.round(fit * zoom);
    document.documentElement.style.setProperty('--cell', cell + 'px'); const cv = $('fx'), r = $('board').getBoundingClientRect(), dpr = window.devicePixelRatio || 1; cv.width = Math.round(r.width * dpr); cv.height = Math.round(r.height * dpr); }
  function glyphOf(t) { const m = M.machines[t.kind]; return m ? m.glyph : '?'; }
  function drawCell(k, t, d) { const c = cells[k], x = +c.dataset.x, y = +c.dataset.y; const keep = ['pop', 'pulse', 'shake', 'winflash', 'lit'].filter(n => c.classList.contains(n));
    c.className = 'cell ' + keep.join(' '); c.textContent = ''; c.removeAttribute('data-ghost');
    const where = 'Column ' + (x + 1) + ', row ' + (y + 1) + ': ';
    if (!t) { c.classList.add('empty'); const m = M.machines[S.tool]; if (m) c.dataset.ghost = m.glyph; c.setAttribute('aria-label', where + 'empty'); }
    else { const m = M.machines[t.kind]; c.classList.add(t.kind, 'dir-' + t.dir); if (t.kind !== 'belt') c.classList.add(t.fixed ? 'fixed' : 'machine');
      const body = el('span', 'body');
      if (t.kind === 'belt') { const a = el('span', 'arrow', '›'); body.appendChild(a); }
      else if (t.kind === 'dock') { body.appendChild(document.createTextNode('IN')); body.appendChild(el('small', '', t.name)); }
      else if (t.kind === 'store' || t.kind === 'gate') body.textContent = m.glyph;
      else body.textContent = m.glyph;
      c.appendChild(body); if (t.kind !== 'belt' && t.kind !== 'store') c.appendChild(el('span', 'exit'));
      const I = d && d.res.info[k]; if (d && d.res.unset.indexOf(k) >= 0) c.classList.add('unset');
      if (I && S.result && t.kind !== 'belt' && t.kind !== 'dock') { const nin = I.main.length, nout = I.out.length; if (t.kind === 'store' || nin !== nout || I.side.length) { const bd = el('span', 'badge' + (nout > nin ? ' made' : nout < nin ? ' less' : ''), t.kind === 'store' ? String(nin) : nin + '›' + nout); c.appendChild(bd); } }
      c.setAttribute('aria-label', where + m.title.toLowerCase() + (t.name ? ' ' + t.name : '') + (t.kind === 'store' ? '' : ', sending ' + DIRNAME[t.dir]) + (t.fixed ? ', fixed' : '')); }
    if (S.sel && S.sel.x === x && S.sel.y === y) c.classList.add('sel');
    if (group.has(k)) c.classList.add('multi');
    c.setAttribute('aria-pressed', String(group.has(k) || !!(S.sel && S.sel.x === x && S.sel.y === y))); }
  function shownDelivery() { const src = S.result || live; return src && (src.deliveries[S.d - 1] || src.deliveries[0]); }
  function renderBoard() { const map = C.tileMap(S.level, state()), d = shownDelivery(); for (const k in cells) drawCell(k, map[k], d); $('board').classList.toggle('painting', S.tool === 'belt'); $('board').classList.toggle('selecting', S.tool === 'select'); }

  // ---- tools
  function renderTools() { const bar = $('tools'); bar.textContent = ''; const list = ['select'].concat(S.level.tools, ['erase']);
    list.forEach((k, i) => { const m = M.machines[k], b = el('button', 'tool'); b.type = 'button'; b.dataset.tool = k; b.setAttribute('aria-pressed', String(S.tool === k));
      b.appendChild(el('span', 'g', m ? m.glyph : k === 'select' ? '↖' : '×')); b.appendChild(el('span', '', m ? m.title : k === 'select' ? 'Select' : 'Erase')); b.appendChild(el('kbd', '', String(i + 1)));
      b.title = m ? m.about : k === 'select' ? 'Select a square to read or reword its sentence' : 'Remove what you placed'; b.disabled = S.busy; b.onclick = () => chooseTool(k); bar.appendChild(b); }); }

  function chooseTool(kind) {
    S.tool = kind;
    if (kind !== 'select') { multi = false; group.clear(); }
    render();
  }

  // ---- edits from the board
  function place(x, y, kind, dir) { push({act: 'place', x, y, kind, dir}); S.sel = {x, y}; bump(x, y, 'pop'); SND.place(); render(); }
  function turn(x, y) { if (S.busy) return; const t = tileAt(x, y); if (!t || t.fixed) return; const dir = C.TURN[(C.TURN.indexOf(t.dir) + 1) % 4]; S.dir = dir; push({act: 'turn', x, y, dir}); bump(x, y, 'pop'); SND.turn(); say(M.machines[t.kind].title + ' now sends ' + DIRNAME[dir] + '.'); }
  function removeAt(x, y) { if (S.busy) return; const t = tileAt(x, y); if (!t) return; if (t.fixed) { bump(x, y, 'shake'); say('The ' + M.machines[t.kind].title.toLowerCase() + ' is part of the yard and stays where it is.', 'bad'); return; }
    group.delete(C.key(x, y)); push({act: 'remove', x, y}); if (S.sel && S.sel.x === x && S.sel.y === y) S.sel = null; SND.remove(); render(); }
  function bump(x, y, cls) { const c = cells[C.key(x, y)]; if (!c || calm) return; c.classList.remove(cls); void c.offsetWidth; c.classList.add(cls); setTimeout(() => c.classList.remove(cls), 900); }
  function move(x, y, dx, dy) {
    if (S.busy || (!dx && !dy)) return;
    const k = C.key(x, y), folded = state();
    const sources = group.has(k) ? [...group] : [k];
    const fixed = Object.fromEntries(S.level.fixed.map(t => [C.key(t.x, t.y), t]));
    if (!C.moveTiles(S.level, folded.tiles, fixed, sources, dx, dy)) {
      say('Move blocked by the edge of the yard or an occupied square.', 'bad');
      return;
    }
    group.clear();
    if (sources.length > 1) for (const source of sources) {
      const [sx, sy] = source.split(',').map(Number);
      group.add(C.key(sx + dx, sy + dy));
    }
    S.sel = {x: x + dx, y: y + dy};
    push({act: 'move', x: dx, y: dy, key: sources.join(';')});
    const target = cells[C.key(S.sel.x, S.sel.y)];
    for (const c of Object.values(cells)) c.tabIndex = c === target ? 0 : -1;
    target.focus();
    SND.place();
    say(sources.length === 1 ? 'Moved one tile.' : 'Moved ' + sources.length + ' tiles together.');
  }
  function act(x, y, extend) {
    if (S.busy) return;
    const t = tileAt(x, y), k = C.key(x, y);
    if (S.tool === 'select' && (multi || extend) && t && !t.fixed) {
      if (extend && !group.size && S.sel) {
        const previous = tileAt(S.sel.x, S.sel.y);
        if (previous && !previous.fixed && C.key(S.sel.x, S.sel.y) !== k) group.add(C.key(S.sel.x, S.sel.y));
      }
      if (group.has(k)) group.delete(k); else group.add(k);
      S.sel = {x, y}; S.proposal = null; render();
      say(group.size + ' selected. Drag a tile or use Alt + arrow keys to move.');
      return;
    }
    group.clear();
    if (t) { if (S.tool === 'erase') return removeAt(x, y); if (S.sel && S.sel.x === x && S.sel.y === y && !t.fixed && S.tool === t.kind) return turn(x, y); S.sel = {x, y}; S.proposal = null; render(); return; }
    if (M.machines[S.tool]) return place(x, y, S.tool, S.dir); S.sel = null; render(); }
  let drag = null, longPress = null, suppressClick = false, target = null;
  function showDrop(cell) {
    if (target === cell) return;
    target?.classList.remove('drop-target');
    target = cell;
    target?.classList.add('drop-target');
  }
  const cellFrom = ev => { const e = document.elementFromPoint(ev.clientX, ev.clientY); return e && e.closest ? e.closest('.cell') : null; };
  $('board').addEventListener('pointerdown', ev => { const c = ev.target.closest('.cell'); if (!c || ev.button !== 0 || S.busy) return; suppressClick = false;
    const tile = tileAt(+c.dataset.x, +c.dataset.y);
    if (S.tool === 'select' && tile && !tile.fixed) drag = {x: +c.dataset.x, y: +c.dataset.y, moving: true};
    if (S.tool === 'belt') drag = {x: +c.dataset.x, y: +c.dataset.y, moved: false};
    if (ev.pointerType === 'touch') { clearTimeout(longPress); longPress = setTimeout(() => { suppressClick = true; drag = null; openMenu(+c.dataset.x, +c.dataset.y); }, 550); } });
  window.addEventListener('pointermove', ev => { if (!drag) return; const c = cellFrom(ev);
    if (drag.moving) {
      const destination = c && (+c.dataset.x !== drag.x || +c.dataset.y !== drag.y);
      if (!c || destination) { clearTimeout(longPress); drag.moved = true; suppressClick = true; }
      showDrop(destination ? c : null);
      return;
    }
    if (!c) return; const x = +c.dataset.x, y = +c.dataset.y, dx = x - drag.x, dy = y - drag.y;
    if (Math.abs(dx) + Math.abs(dy) !== 1) return;
    clearTimeout(longPress); const dir = dx === 1 ? 'E' : dx === -1 ? 'W' : dy === 1 ? 'S' : 'N'; S.dir = dir; const a = tileAt(drag.x, drag.y), b = tileAt(x, y);
    if (!a) push({act: 'place', x: drag.x, y: drag.y, kind: 'belt', dir}); else if (a.kind === 'belt' && a.dir !== dir) push({act: 'turn', x: drag.x, y: drag.y, dir});
    if (!b) { push({act: 'place', x, y, kind: 'belt', dir}); bump(x, y, 'pop'); SND.place(); }
    drag = {x, y, moved: true}; suppressClick = true; });
  window.addEventListener('pointerup', ev => {
    clearTimeout(longPress);
    const c = cellFrom(ev), origin = drag;
    drag = null;
    showDrop(null);
    if (origin?.moving && origin.moved) {
      if (c) move(origin.x, origin.y, +c.dataset.x - origin.x, +c.dataset.y - origin.y);
      else say('Move cancelled outside the yard.');
    }
  });
  window.addEventListener('pointercancel', () => { clearTimeout(longPress); drag = null; showDrop(null); });
  $('board').addEventListener('click', ev => { const c = ev.target.closest('.cell'); if (!c) return; if (suppressClick) { suppressClick = false; return; } act(+c.dataset.x, +c.dataset.y, ev.shiftKey || ev.ctrlKey || ev.metaKey); });
  $('board').addEventListener('contextmenu', ev => { const c = ev.target.closest('.cell'); if (!c) return; ev.preventDefault(); openMenu(+c.dataset.x, +c.dataset.y); });
  $('board').addEventListener('keydown', ev => { const c = ev.target.closest('.cell'); if (!c) return; const x = +c.dataset.x, y = +c.dataset.y; const mv = {ArrowRight: [1, 0], ArrowLeft: [-1, 0], ArrowDown: [0, 1], ArrowUp: [0, -1]}[ev.key];
    if (mv && ev.altKey && S.tool === 'select') { move(x, y, ...mv); ev.preventDefault(); }
    else if (mv) { const n = cells[C.key(x + mv[0], y + mv[1])]; if (n) { c.tabIndex = -1; n.tabIndex = 0; n.focus(); } ev.preventDefault(); }
    else if (ev.key === 'r' || ev.key === 'R') { turn(x, y); ev.preventDefault(); }
    else if (ev.key === 'Delete' || ev.key === 'Backspace') { removeAt(x, y); ev.preventDefault(); } });
  document.addEventListener('keydown', ev => { if (/^(INPUT|TEXTAREA|SELECT)$/.test(ev.target.tagName)) return;
    if ((ev.ctrlKey || ev.metaKey) && ev.key.toLowerCase() === 'z') { ev.preventDefault(); ev.shiftKey ? redo() : undo(); return; }
    if ((ev.ctrlKey || ev.metaKey) && ev.key.toLowerCase() === 'y') { ev.preventDefault(); redo(); return; }
    if (ev.key === 'Escape') closeMenu();
    if (S.busy || ev.ctrlKey || ev.metaKey || ev.altKey) return; const list = ['select'].concat(S.level.tools, ['erase']), i = +ev.key - 1; if (ev.key.length === 1 && i >= 0 && i < list.length) chooseTool(list[i]); });

  // ---- right-click menu (also long-press, and the keyboard's menu key)
  function openMenu(x, y) { if (S.busy) return; const m = $('menu'), t = tileAt(x, y); m.textContent = ''; const add = (label, fn) => { const b = el('button', '', label); b.type = 'button'; b.setAttribute('role', 'menuitem'); b.onclick = () => { closeMenu(); fn(); }; m.appendChild(b); };
    if (t) { add('Read its sentence', () => { S.sel = {x, y}; render(); $('inspector').scrollIntoView({block: 'nearest', behavior: calm ? 'auto' : 'smooth'}); });
      if (!t.fixed) { add('Turn it', () => { S.sel = {x, y}; turn(x, y); }); add('Remove it', () => removeAt(x, y)); } }
    else S.level.tools.forEach(k => add('Place a ' + M.machines[k].title.toLowerCase() + ' here', () => place(x, y, k, S.dir)));
    const r = cells[C.key(x, y)].getBoundingClientRect(); m.hidden = false; m.style.left = Math.min(window.scrollX + r.left + r.width / 2, window.scrollX + document.documentElement.clientWidth - 200) + 'px'; m.style.top = (window.scrollY + r.top + r.height / 2) + 'px';
    m.dataset.x = x; m.dataset.y = y; const first = m.querySelector('button'); if (first) first.focus(); }
  function closeMenu() { const m = $('menu'); if (m.hidden) return; m.hidden = true; const c = cells[C.key(m.dataset.x, m.dataset.y)]; if (c) c.focus(); }
  document.addEventListener('pointerdown', ev => { if (!$('menu').hidden && !ev.target.closest('#menu')) $('menu').hidden = true; });
  $('menu').addEventListener('keydown', ev => { const items = Array.from($('menu').querySelectorAll('button')), i = items.indexOf(document.activeElement);
    if (ev.key === 'ArrowDown') { items[(i + 1) % items.length].focus(); ev.preventDefault(); } else if (ev.key === 'ArrowUp') { items[(i - 1 + items.length) % items.length].focus(); ev.preventDefault(); } });

  // ---- the inspector: the selected square's sentence, with its words as controls
  function arriving(k) { const cols = [], vals = {}; const src = live ? live.deliveries : [];
    for (const d of src) { const I = d.res.info[k]; if (!I) continue; for (const r of I.main.concat(I.side)) for (const a in r.v) { if (cols.indexOf(a) < 0) cols.push(a); const v = vals[a] = vals[a] || []; if (r.v[a] !== '' && v.indexOf(r.v[a]) < 0) v.push(r.v[a]); } }
    if (!cols.length) for (const n in S.level.sources) for (const r of S.level.sources[n]) for (const a in r.v) { if (cols.indexOf(a) < 0) cols.push(a); const v = vals[a] = vals[a] || []; if (r.v[a] !== '' && v.indexOf(r.v[a]) < 0) v.push(r.v[a]); }
    return {cols, vals}; }
  function sentenceText(m, set) { return m.parts.map(p => p.text !== undefined ? p.text : (set[p.slot] !== undefined && set[p.slot] !== '' ? set[p.slot] : (m.slots.find(s => s.name === p.slot).words[0] || '…'))).join(''); }
  function renderInspector() { const box = $('inspector'); box.textContent = ''; if (!S.sel) { box.appendChild(el('h3', '', 'Nothing selected')); box.appendChild(el('p', 'about', 'Select a square to read its sentence. Every machine is one sentence, and changing a word changes what it does.')); return; }
    const {x, y} = S.sel, k = C.key(x, y), t = tileAt(x, y); if (!t) { S.sel = null; return renderInspector(); }
    const m = M.machines[t.kind]; box.appendChild(el('h3', '', m.title + (t.name ? ': ' + t.name : ''))); box.appendChild(el('p', 'about', m.about));
    const A = arriving(k), s = el('p', 'sentence');
    for (const p of m.parts) { if (p.text !== undefined) { s.appendChild(document.createTextNode(p.text)); continue; }
      const slot = m.slots.find(q => q.name === p.slot), cur = t.set[p.slot]; let ctl;
      if (slot.type === 'text') { ctl = el('input'); ctl.type = 'text'; ctl.size = 8; ctl.value = cur || ''; ctl.placeholder = 'a word'; ctl.setAttribute('list', 'words-' + p.slot);
        const dl = el('datalist'); dl.id = 'words-' + p.slot; const pool = live && live.deliveries[0].res.dict[t.set.col]; (Array.isArray(pool) ? pool : []).forEach(w => { const o = el('option'); o.value = w; dl.appendChild(o); }); s.appendChild(dl); }
      else { ctl = el('select'); let opts = slot.type === 'word' ? slot.words : slot.type === 'col' ? A.cols : (A.vals[t.set.col] || []); opts = opts.slice(); if (cur && opts.indexOf(cur) < 0) opts.push(cur);
        if (slot.type !== 'word') { const o = el('option', '', 'choose…'); o.value = ''; ctl.appendChild(o); }
        opts.forEach(w => { const o = el('option', '', w); o.value = w; ctl.appendChild(o); }); ctl.value = cur !== undefined ? cur : slot.type === 'word' ? slot.words[0] : ''; }
      ctl.id = 'slot-' + p.slot; ctl.setAttribute('aria-label', p.slot === 'col' || p.slot === 'col2' ? 'column' : p.slot === 'val' ? 'word to match' : p.slot === 'to' ? 'word to write' : 'word: ' + p.slot);
      if (slot.type !== 'word' && !cur) ctl.classList.add('blank');
      ctl.onchange = () => { push({act: 'set', x, y, key: p.slot, value: ctl.value}); SND.word(); say(m.title + ' now reads: ' + sentenceText(m, tileAt(x, y).set) + '.'); const again = $('slot-' + p.slot); if (again) again.focus(); };
      s.appendChild(ctl); }
    s.appendChild(document.createTextNode('.')); box.appendChild(s);
    const d = shownDelivery(), I = d && d.res.info[k];
    // before you commit: what this machine would send out under each other word, worked out without changing anything
    if (I && m.slots.some(q => q.type === 'word') && !(d.res.unset.indexOf(k) >= 0)) { const alts = [];
      for (const q of m.slots) { if (q.type !== 'word') continue; const now = t.set[q.name] !== undefined ? t.set[q.name] : q.words[0];
        for (const w of q.words) { if (w === now) continue; const trial = C.fold(S.level, S.log.concat([{act: 'set', x, y, key: q.name, value: w}])), r = C.evaluate(M, S.level, trial, d.n).info[k]; alts.push({w, out: r.out.length, held: r.held.length}); } }
      if (alts.length) { const P = el('p', 'preview'); P.id = 'preview'; P.appendChild(document.createTextNode('If it read ')); alts.forEach((a, i) => { if (i) P.appendChild(document.createTextNode(', or ')); P.appendChild(el('span', 'alt', '“' + a.w + '”')); P.appendChild(document.createTextNode(': out ' + a.out + (a.held ? ', held ' + a.held : ''))); }); P.appendChild(document.createTextNode('. Nothing changes until you pick the word.')); box.appendChild(P); } }
    if (I && t.kind !== 'store') { const L = el('p', 'ledger'), nin = I.main.length, nout = I.out.length; L.appendChild(document.createTextNode((S.level.deliveries > 1 ? 'Delivery ' + d.n + ': ' : '') + (t.kind === 'dock' ? 'unloads ' + nout : 'in ' + nin + (I.side.length ? ' (shelf ' + I.side.length + ')' : '') + ' · out ' + nout)));
      if (nout > nin && t.kind !== 'dock') { L.appendChild(document.createTextNode(' · ')); L.appendChild(el('b', '', 'made here ' + (nout - nin))); }
      if (I.dropped.length) { L.appendChild(document.createTextNode(' · ')); L.appendChild(el('i', '', 'dropped ' + I.dropped.length)); }
      if (I.held.length) { L.appendChild(document.createTextNode(' · ')); L.appendChild(el('i', '', 'held ' + I.held.length)); }
      if (I.spill && nout) { L.appendChild(document.createTextNode(' · ')); L.appendChild(el('i', '', nout + ' spill ' + I.spill)); }
      box.appendChild(L); }
    if (t.kind === 'dock' && d) { const rows = d.res.info[k].out; box.appendChild(rowTable(rows.map(r => ({v: r.v})), false)); const later = (S.level.sources[t.name] || []).filter(r => r.since > d.n).length; if (later) box.appendChild(el('p', 'quiet', later + ' more ' + (later === 1 ? 'row arrives' : 'rows arrive') + ' in a later delivery.')); }
    if (!t.fixed) { const bs = el('div', 'insbtns'); const b1 = el('button', 'btn', 'Turn (R)'); b1.onclick = () => turn(x, y); const b2 = el('button', 'btn', 'Remove (Del)'); b2.onclick = () => removeAt(x, y); bs.appendChild(b1); bs.appendChild(b2); box.appendChild(bs); }
    if (m.slots.length) { const f = el('form', 'say'), inp = el('input'); inp.type = 'text'; inp.id = 'sayit'; inp.placeholder = 'Or say it: ' + sentenceText(m, exampleSet(m, A)); inp.setAttribute('aria-label', 'Say what this machine should do');
      const go = el('button', 'btn', 'Propose'); go.type = 'submit'; f.appendChild(inp); f.appendChild(go);
      f.onsubmit = ev => { ev.preventDefault(); const set = C.propose(M, t.kind, inp.value, A.cols, c => A.vals[c] || []); S.proposal = {k, set, text: inp.value, heard: Object.keys(set).length}; renderInspector(); const a = $('approve'); if (a) a.focus(); };
      box.appendChild(f);
      if (S.proposal && S.proposal.k === k) { const P = el('div', 'proposal');
        if (!S.proposal.heard) P.appendChild(el('p', '', 'No word in that matched this machine. Try the words in its sentence.'));
        else { P.appendChild(el('span', 'st', 'proposed, from your words')); P.appendChild(el('p', '', sentenceText(m, Object.assign({}, t.set, S.proposal.set)) + '.'));
          const bs = el('div', 'insbtns'), ok = el('button', 'btn primary', 'Approve'); ok.id = 'approve'; ok.onclick = () => { const set = S.proposal.set; S.proposal = null; Object.keys(set).forEach((key, i, all) => { S.log.push({act: 'set', x, y, key, value: set[key]}); }); S.redo = []; changed(); SND.word(); say(m.title + ' now reads: ' + sentenceText(m, tileAt(x, y).set) + '.'); };
          const no = el('button', 'btn', 'Dismiss'); no.onclick = () => { S.proposal = null; renderInspector(); }; bs.appendChild(ok); bs.appendChild(no); P.appendChild(bs); }
        box.appendChild(P); } } }
  function exampleSet(m, A) { const set = {}; for (const s of m.slots) { if (s.type === 'word') set[s.name] = s.words[s.words.length - 1]; else if (s.type === 'col') set[s.name] = A.cols[s.name === 'col2' ? A.cols.length - 1 : Math.min(1, A.cols.length - 1)] || 'column'; }
    if (m.slots.some(s => s.name === 'val')) set.val = (A.vals[set.col] || [])[0] || 'word'; if (m.slots.some(s => s.name === 'to')) set.to = 'word'; return set; }

  // ---- paperwork: the order and what arrived, the holding yard, the dictionary, the build as rows
  const HUES = ['#7b61c9', '#c9772e', '#2f8f9d', '#b0497f', '#5d8f2f', '#4a6fd0', '#a85f5f', '#77808f'];
  function swatch(attr, value) { if (M.swatch[attr + '=' + value]) return M.swatch[attr + '=' + value]; let h = 0; const s = attr + '=' + value; for (let i = 0; i < s.length; i++) h = (h * 31 + s.charCodeAt(i)) >>> 0; return HUES[h % HUES.length]; }
  function rowTable(rows, withStatus, onPick) { const cols = []; rows.forEach(r => { for (const a in r.v) if (cols.indexOf(a) < 0) cols.push(a); }); const wrap = el('div', 'scroll'), tb = el('table', 'rows'), hr = el('tr');
    if (withStatus) hr.appendChild(el('th', '', '')); cols.forEach(c => hr.appendChild(el('th', '', c))); tb.appendChild(hr);
    rows.forEach(r => { const tr = el('tr', r.status || ''); if (withStatus) { const td = el('td'); td.appendChild(el('span', 'st ' + (r.status || 'want'), {ok: 'arrived', missing: 'missing', extra: 'not ordered', copied: 'one too many', want: 'wanted'}[r.status || 'want'])); tr.appendChild(td); }
      cols.forEach((c, i) => { const td = el('td'), v = r.v[c]; const dot = el('span', 'dot' + (v === '' || v === undefined ? ' blank' : '')); if (v) dot.style.background = swatch(c, v); td.appendChild(dot);
        if (i === 0 && r.row && onPick) { const b = el('button', 'linkish', v === '' ? '(blank)' : v); b.type = 'button'; b.title = 'Show where this row came from'; b.onclick = () => onPick(r.row); td.appendChild(b); } else td.appendChild(document.createTextNode(v === '' ? '(blank)' : v === undefined ? '' : v)); tr.appendChild(td); });
      tb.appendChild(tr); }); wrap.appendChild(tb); return wrap; }
  function renderPaperwork() { const tabs = $('dtabs'); tabs.textContent = ''; if (S.level.deliveries > 1) for (let n = 1; n <= S.level.deliveries; n++) { const b = el('button', 'btn', 'Delivery ' + n); b.setAttribute('aria-pressed', String(S.d === n)); b.onclick = () => { S.d = n; render(); }; tabs.appendChild(b); }
    const o = $('order'); o.textContent = ''; $('lineage').textContent = ''; const d = S.result && S.result.deliveries[S.d - 1];
    if (!d) { const want = C.wanted(S.level, S.d); o.appendChild(el('p', 'sum', 'Wanted ' + want.length + (want.length === 1 ? ' row' : ' rows') + '. Nothing has run yet.')); o.appendChild(rowTable(want.map(w => ({v: w.v})), true)); }
    else { const v = d.verdict, bits = ['wanted ' + v.want, 'arrived ' + v.got]; if (v.missing) bits.push('missing ' + v.missing); if (v.extra) bits.push('not ordered ' + v.extra); if (v.copied) bits.push('too many ' + v.copied); if (v.spilled) bits.push('spilled ' + v.spilled); if (v.held) bits.push('held ' + v.held);
      o.appendChild(el('p', 'sum', (v.ok ? 'Taken. ' : 'Refused. ') + bits.join(' · '))); o.appendChild(rowTable(v.rows, true, row => { light(row, d); $('lineage').textContent = 'Made from ' + row.src.join(' and ') + (row.was ? ', with "' + row.was + '" rewritten in staging' : '') + '.'; }));
      if (v.rows.some(r => r.row)) $('lineage').textContent = 'Select an arrived row to see which source rows made it.'; }
    const h = $('held'); h.textContent = ''; const heldNow = d ? d.res.held : [];
    if (!d) h.appendChild(el('p', 'quiet', 'Rows the gate will not admit wait here, each with its reason.')); else if (!heldNow.length) h.appendChild(el('p', 'quiet', 'Nothing was held in this delivery.'));
    heldNow.forEach(x => { const r = el('div', 'heldrow'); r.appendChild(el('code', '', Object.keys(x.row.v).map(a => a + ' ' + (x.row.v[a] === '' ? '(blank)' : x.row.v[a])).join(' · '))); const why = el('span'); why.appendChild(el('span', 'st held', 'held')); why.appendChild(document.createTextNode(' ' + x.reason)); r.appendChild(why);
      if (x.attr && x.value !== null) { const b = el('button', 'btn', 'Define "' + x.value + '" as a ' + x.attr); b.onclick = () => { push({act: 'define', key: x.attr, value: x.value}); SND.define(); say('You defined "' + x.value + '" as a ' + x.attr + '. The gate will know it on the next run.'); }; r.appendChild(b); } h.appendChild(r); });
    const dc = $('dict'); dc.textContent = ''; const st = state(), full = C.dictOf(S.level, st);
    Object.keys(full).forEach(a => { const r = el('div', 'dictrow'); r.appendChild(el('span', 'attr', a)); if (full[a] === '*') r.appendChild(el('span', 'quiet', 'any word'));
      else full[a].forEach(w => { const mine = st.defs.some(x => x.attr === a && x.value === w), chip = el('span', 'word' + (mine ? ' mine' : ''), w); if (mine) { chip.title = 'Supplied and approved by you'; const b = el('button', '', '×'); b.setAttribute('aria-label', 'Retire your definition of ' + w); b.onclick = () => { push({act: 'retire', key: a, value: w}); SND.remove(); say('You retired "' + w + '".'); }; chip.appendChild(b); } r.appendChild(chip); }); dc.appendChild(r); });
    if (document.activeElement !== $('csv')) $('csv').value = C.toCSV(['act', 'x', 'y', 'kind', 'dir', 'key', 'value'], S.log); }

  // looking, not changing: light every square a row (or the source rows that made it) passed through
  function light(row, d) { for (const k in cells) cells[k].classList.remove('lit'); if (!row) return; const mine = id => row.src.indexOf(id) >= 0; let n = 0;
    for (const k in d.res.info) { const I = d.res.info[k]; if (I.out.concat(I.main, I.side).some(r => r.src.some(mine))) { cells[k].classList.add('lit'); n++; } } return n; }
  // ---- header, level list, run bar
  function renderPlayback() {
    $('pause').disabled = !playback;
    $('pause').textContent = playback?.paused ? 'Resume' : 'Pause';
    $('step').disabled = S.busy && !playback;
    $('step').textContent = playback ? 'Step' : 'Step delivery';
  }
  function renderChrome() {
    renderPlayback();
    $('multi').setAttribute('aria-pressed', String(multi));
    $('inspector').inert = S.busy;
    for (const id of ['multi', 'zoomout', 'zoomin', 'zoomreset']) $(id).disabled = S.busy;
    const nav = $('levels'); nav.textContent = ''; M.levels.forEach(L => { const b = el('button', 'lv' + (L === S.level ? ' on' : '') + (saved.won[L.id] ? ' won' : '')); b.type = 'button'; b.disabled = S.busy; b.appendChild(el('b', '', String(L.n))); b.appendChild(document.createTextNode(L.title)); if (L === S.level) b.setAttribute('aria-current', 'true'); b.onclick = () => openLevel(L); nav.appendChild(b); });
    $('ltitle').textContent = S.level.n + '. ' + S.level.title; $('lbrief').textContent = S.level.brief; $('lhint').textContent = S.level.hint;
    $('run').textContent = S.level.deliveries > 1 ? 'Run both deliveries' : 'Run the delivery'; $('run').disabled = S.busy; $('undo').disabled = S.busy || !S.log.length; $('redo').disabled = S.busy || !S.redo.length; $('clear').disabled = S.busy || !S.log.length; $('next').disabled = S.busy; $('load').disabled = S.busy;
    $('tools').querySelectorAll('button').forEach(button => { button.disabled = S.busy; }); $('replay').disabled = !S.log.length || S.busy;
    $('edits').textContent = S.log.length + (S.log.length === 1 ? ' edit row' : ' edit rows'); const i = M.levels.indexOf(S.level); $('next').hidden = !(S.result && S.result.won && i < M.levels.length - 1);
    $('sound').setAttribute('aria-pressed', String(soundOn)); $('sound').textContent = soundOn ? 'Sound is on' : 'Sound is off'; $('calm').setAttribute('aria-pressed', String(calm)); document.body.classList.toggle('calm', calm); }
  function render() { renderChrome(); renderTools(); renderBoard(); renderInspector(); renderPaperwork(); }

  function undo() { if (!S.log.length || S.busy) return; group.clear(); S.sel = null; S.redo.push(S.log.pop()); changed(); say('Undone.'); }
  function redo() { if (!S.redo.length || S.busy) return; group.clear(); S.sel = null; S.log.push(S.redo.pop()); changed(); say('Redone.'); }
  $('undo').onclick = undo; $('redo').onclick = redo;
  $('clear').onclick = () => { if (S.busy) return; const old = S.log; group.clear(); S.log = []; S.redo = old.slice().reverse(); S.sel = null; changed(); say('Cleared. Redo brings it back one edit at a time.'); };
  $('replay').onclick = () => { if (S.busy || !S.log.length) return; const full = S.log, sel = S.sel; S.busy = true; S.sel = null; let i = 0; const step = () => { S.log = full.slice(0, i); live = C.runAll(M, S.level, state()); S.result = null; render(); say('Replaying edit ' + i + ' of ' + full.length + '.'); if (i < full.length) { i++; setTimeout(step, calm ? 0 : 140); } else { S.busy = false; S.sel = sel; changed(); say('Replayed ' + full.length + ' edit rows from an empty yard.'); } }; step(); };
  $('next').onclick = () => { const i = M.levels.indexOf(S.level); if (M.levels[i + 1]) openLevel(M.levels[i + 1]); $('ltitle').scrollIntoView({block: 'nearest'}); };
  $('sound').onclick = () => { soundOn = !soundOn; if (soundOn) { audio(); if (AC && AC.state === 'suspended') AC.resume(); SND.word(); } save(); renderChrome(); say(soundOn ? 'Sound is on. It stays quiet.' : 'Sound is off.'); };
  $('calm').onclick = () => { calm = !calm; save(); renderChrome(); say(calm ? 'Less motion: deliveries show their result at once.' : 'Motion is on.'); };
  $('copy').onclick = () => { const t = $('csv'); const done = () => say('Copied your build as ' + S.log.length + ' rows.'); if (navigator.clipboard && navigator.clipboard.writeText) navigator.clipboard.writeText(t.value).then(done, () => { t.select(); say('Select the rows and copy them.'); }); else { t.select(); say('Select the rows and copy them.'); } };
  $('load').onclick = () => { if (S.busy) return; let rows; try { rows = C.parseCSV($('csv').value); } catch (e) { rows = null; } const ACTS = ['place', 'move', 'remove', 'turn', 'set', 'define', 'retire'];
    if (!rows || rows.some(r => ACTS.indexOf(r.act) < 0)) { say('Those rows were not loaded: every row needs an act of place, move, remove, turn, set, define or retire.', 'bad'); return; } group.clear(); S.log = rows; S.redo = []; S.sel = null; changed(); say('Loaded ' + rows.length + ' edit rows.'); };

  // ---- running a delivery: the answer comes from Core at once; the animation only shows it
  const ctx = () => $('fx').getContext('2d');
  function centre(k) { const c = cells[k], b = $('board').getBoundingClientRect(), r = c.getBoundingClientRect(); return {x: r.left - b.left + r.width / 2, y: r.top - b.top + r.height / 2, s: r.width}; }
  function strip(g, row, x, y, s, alpha, ring) { const attrs = Object.keys(row.v).slice(0, 4), cw = Math.max(5, Math.min(9, s * .15)), w = attrs.length * cw + 4, h = cw + 4; g.globalAlpha = alpha; g.fillStyle = getComputedStyle(document.documentElement).getPropertyValue('--panel'); g.strokeStyle = ring || getComputedStyle(document.documentElement).getPropertyValue('--ink'); g.lineWidth = 1;
    g.beginPath(); g.rect(x - w / 2, y - h / 2, w, h); g.fill(); g.stroke(); attrs.forEach((a, i) => { const v = row.v[a]; if (v === '') return; g.fillStyle = swatch(a, v); g.fillRect(x - w / 2 + 2 + i * cw, y - h / 2 + 2, cw - 1, cw); }); g.globalAlpha = 1; }
  const STEP_MS = 430;
  function animate(d, done) { if (calm && !startPaused) return done(); const T = STEP_MS, items = [], cues = []; let maxDepth = 0; const css = n => getComputedStyle(document.documentElement).getPropertyValue(n).trim();
    for (const k in d.res.info) { const I = d.res.info[k]; if (!I.out.length && !I.dropped.length && !I.held.length) continue; const c = centre(k), t0 = I.depth * T; maxDepth = Math.max(maxDepth, I.depth); const dir = C.DIRS[I.tile.dir];
      if (I.tile.kind !== 'store') { const to = I.to ? centre(I.to) : {x: c.x + dir[0] * c.s * .7, y: c.y + dir[1] * c.s * .7}; I.out.forEach((r, i) => items.push({r, stage: I.depth, a: c, b: to, t0: t0 + (i / Math.max(1, I.out.length)) * T * .6, dur: T * .85, fade: !I.to, ring: I.to ? null : css('--bad')})); }
      else I.out.forEach(r => items.push({r, stage: I.depth, a: c, staticOnly: true}));
      I.dropped.forEach((r, i) => items.push({r, stage: I.depth, a: c, b: {x: c.x, y: c.y + c.s * .75}, t0: t0 + i * 40, dur: T, fade: true, ring: css('--hold')}));
      I.held.forEach((h, i) => items.push({r: h.row, stage: I.depth, a: c, b: {x: c.x, y: c.y - c.s * .8}, t0: t0 + i * 40, dur: T * 1.2, fade: true, ring: css('--hold')}));
      const nin = I.main.length, nout = I.out.length, kind = I.tile.kind; let label = '', col = css('--ink'), snd = () => SND.step(I.depth);
      if (I.held.length) { label = 'held ' + I.held.length; col = css('--hold'); snd = SND.held; } else if (kind !== 'dock' && kind !== 'store' && nout > nin) { label = '+' + (nout - nin); col = css('--made'); snd = SND.made; } else if (kind !== 'dock' && nout < nin) { label = '−' + (nin - nout); col = css('--hold'); }
      cues.push({k, t: t0, label, col, snd, c, fired: false, quiet: kind === 'belt'}); }
    const total = (maxDepth + 1) * T + 350, g = ctx(), cv = $('fx'), dpr = window.devicePixelRatio || 1, clock = {paused: startPaused, elapsed: 0, last: performance.now()}; playback = clock; renderPlayback();
    const ease = u => u < .5 ? 2 * u * u : 1 - Math.pow(-2 * u + 2, 2) / 2;
    (function frame(now) { if (!clock.paused) clock.elapsed += now - clock.last;
      clock.last = now;
      const t = clock.elapsed, stage = Math.max(0, Math.ceil(t / T) - 1); g.setTransform(dpr, 0, 0, dpr, 0, 0); g.clearRect(0, 0, cv.width, cv.height);
      for (const q of cues) { if (!q.fired && t >= q.t) { q.fired = true; if (!q.quiet && !calm) { bump.apply(null, q.k.split(',').map(Number).concat(['pulse'])); q.snd(); } }
        if (q.label && (calm ? q.t === stage * T : t >= q.t && t < q.t + 900)) { const u = calm ? 0 : (t - q.t) / 900; g.globalAlpha = 1 - u * u; g.fillStyle = q.col; g.font = '600 14px ' + css('--mono'); g.textAlign = 'center'; g.fillText(q.label, q.c.x, q.c.y - q.c.s * .42 - u * 14); g.globalAlpha = 1; } }
      if (calm) {
        const stacks = new Map();
        for (const it of items) {
          if (it.stage !== stage) continue;
          const offset = stacks.get(it.a) || 0;
          strip(g, it.r, it.a.x, it.a.y + Math.min(offset, 3) * 3, it.a.s, 1, it.ring);
          stacks.set(it.a, offset + 1);
        }
      } else for (const it of items) { if (it.staticOnly) continue; const u = (t - it.t0) / it.dur; if (u < 0 || u > 1) continue; const e = ease(u); strip(g, it.r, it.a.x + (it.b.x - it.a.x) * e, it.a.y + (it.b.y - it.a.y) * e, it.a.s, it.fade ? 1 - e : 1, it.ring); }
      if ((!calm || clock.paused) && t < total) requestAnimationFrame(frame); else { g.clearRect(0, 0, cv.width, cv.height); playback = null; done(); } })(clock.last); }
  function run() { if (S.busy) return; closeMenu(); const result = C.runAll(M, S.level, state()); S.busy = true; S.result = null; S.proposal = null; renderChrome(); let i = 0;
    const finish = () => { S.busy = false; S.result = result; const bad = result.deliveries.find(d => !d.verdict.ok); S.d = bad ? bad.n : result.deliveries.length; render(); const sk = result.deliveries[0].res.storeKey.split(',').map(Number);
      if (result.won) { saved.won[S.level.id] = true; save(); renderChrome(); SND.won(); bump(sk[0], sk[1], 'winflash'); say('The store took ' + (S.level.deliveries > 1 ? 'every delivery' : 'the delivery') + '. ' + S.level.title + ' is done.', 'good'); if (!$('next').hidden) $('next').focus(); }
      else { const v = bad.verdict, r = bad.res, why = r.errors[0] || (r.unset.length ? 'A machine has a blank in its sentence, so it passes every row.' : v.spilled ? v.spilled + (v.spilled === 1 ? ' row fell' : ' rows fell') + ' off a belt.' : v.held && v.missing ? 'The gate held ' + v.held + (v.held === 1 ? ' row' : ' rows') + '. Look in the holding yard.' : v.copied ? v.copied + (v.copied === 1 ? ' row arrived' : ' rows arrived') + ' more often than ordered.' : v.extra ? v.extra + (v.extra === 1 ? ' row' : ' rows') + ' arrived that nobody ordered.' : v.missing + (v.missing === 1 ? ' ordered row' : ' ordered rows') + ' did not arrive.');
        SND.lost(); bump(sk[0], sk[1], 'shake'); say('The store refused ' + (S.level.deliveries > 1 ? 'delivery ' + bad.n : 'the delivery') + (bad.n > 1 ? ', after taking the one before' : '') + '. ' + why, 'bad'); } };
    const next = () => { const d = result.deliveries[i]; if (!d) return finish(); S.d = d.n; if (S.level.deliveries > 1) say('Delivery ' + d.n + ' is on the belts.'); animate(d, () => { i++; if (!d.verdict.ok) finish(); else next(); }); }; next(); }
  $('run').onclick = () => { startPaused = false; run(); };
  $('pause').onclick = () => {
    if (!playback) return;
    playback.paused = !playback.paused;
    startPaused = playback.paused;
    renderPlayback();
    say(playback.paused ? 'Delivery paused.' : 'Delivery resumed.');
  };
  $('step').onclick = () => {
    startPaused = true;
    if (!S.busy) run();
    if (!playback) return;
    playback.paused = true;
    playback.elapsed += STEP_MS;
    renderPlayback();
    say('Delivery ' + S.d + ', step ' + Math.ceil(playback.elapsed / STEP_MS) + '. Paused.');
  };
  $('multi').onclick = () => {
    if (S.busy) return;
    multi = !multi; S.tool = 'select'; group.clear(); render();
    say(multi ? 'Multi-select on. Pick tiles, then drag to move them.' : 'Multi-select off.');
  };
  for (const [id, change] of Object.entries({zoomout: -.25, zoomin: .25, zoomreset: 0})) {
    $(id).onclick = () => {
      if (S.busy) return;
      zoom = change ? Math.max(.75, Math.min(2, zoom + change)) : 1;
      size();
      say('Yard zoom ' + Math.round(100 * zoom) + ' percent.');
    };
  }
  window.addEventListener('resize', () => { size(); });

  window.ROWYARD = {C, M, S, run, push, openLevel, state, get live() { return live; }, get calm() { return calm; }, get sound() { return soundOn; }, get audio() { return AC; }};
  openLevel(S.level);
})();
