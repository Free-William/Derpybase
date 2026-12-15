// SPDX-License-Identifier: Apache-2.0
// TUCK: parts of a page that wait in a chip and pop out over the page when wanted, as rows (hybrids/tuck.csv).
//
// Will, 2026-12-15: the top half of the Hybrids screen was "the same sort of UX clutter our Adaptive UX is designed to
// avoid. Have the extra info pop out and back in." Each row names a part (a CSS selector), the dock its chip sits in,
// whether it rests tucked or out, what else pops it (a build), how long it stays after, and why it was tucked.
//
// TUCK.parts(root, rows, opts) -> api
//   api.pop(part, on)      pop a tucked part out over the page (on = true), or tuck it back (false); toggles when omitted
//   api.keep(part, out)    yours: keep it out in the page (📌), or tuck it away (⤓). Remembered on this browser.
//   api.during(part)       a build is running: pop the part out; the returned function lets it step back after back_after
//   api.label(part, text)  a chip that names what it holds (the open form) changes its words
//   api.state(part)        {mode: 'tucked'|'out', open, origin, opens}
//   api.log                append-only rows: {at, part, op, origin, why}
// It learns, and says so: a part you pop out stay_after times stays out, with that reason on its bar and ⤓ to undo.
// Once you tuck a part yourself it does not learn on that part again: yours wins, as in the adapt layer's promises.
// Esc or a click outside tucks an open part back and gives focus to its chip. Reduced motion: no grow, no pulse.
'use strict';
(function (root) {
  if (root.TUCK) return;
  // everything here is built with textContent, so no text from the rows is ever parsed as markup
  const mk = (doc, tag, cls, text, attrs) => { const e = doc.createElement(tag); if (cls) e.className = cls; if (text != null) e.textContent = text; Object.entries(attrs || {}).forEach(([k, v]) => e.setAttribute(k, v)); return e; };
  const play = n => { try { root.FEEL && root.FEEL.play && root.FEEL.play(n); } catch (e) {} };
  const store = {
    get(k) { try { return JSON.parse(root.localStorage.getItem('tuck:' + k) || 'null'); } catch (e) { return null; } },
    set(k, v) { try { v == null ? root.localStorage.removeItem('tuck:' + k) : root.localStorage.setItem('tuck:' + k, JSON.stringify(v)); } catch (e) {} },
  };
  const ALL = [];

  // looks (tuck_looks.csv): where the chips wait and how a part comes out. Two heavily different ones, so a demo can
  // show both and a person can pick: a right rail of tabs whose parts slide over as glassy drawers, or pills in place
  // whose parts drop down as solid cards.
  function lookOf(looks, name) { looks = looks || []; return looks.find(l => l.look === name) || looks.find(l => +l.default) || looks[0] || {look: 'inline', dock: 'inline', pop: 'drop', shape: 'pill', glass: '1', depth: 'flat'}; }

  function parts(rootEl, rows, opts = {}) {
    const doc = rootEl.ownerDocument, P = {}, log = [], uid = 'tk' + Math.random().toString(36).slice(2, 7);
    const looks = opts.looks || root.HTUCK_LOOKS || [], lookKey = opts.lookKey || 'look';
    let L = lookOf(looks, opts.look || (store.get(lookKey) || {}).look), rail = null;
    const say = opts.say || (() => {});
    const note = (part, op, origin, why) => log.push({at: new Date().toISOString(), part, op, origin, why: why || ''});
    (rows || []).forEach(r => {
      const el = rootEl.querySelector(r.selector), dock = rootEl.querySelector(r.dock);
      if (!el || !dock) return;
      if (!el.id) el.id = uid + '-' + r.part;
      const kept = store.get(r.part) || {};
      const p = P[r.part] = {r, el, dock, mode: kept.mode || (r.rest === 'out' ? 'out' : 'tucked'), origin: kept.origin || 'rows', open: false, opens: kept.opens || 0, by: null, t: null};
      const chip = p.chip = doc.createElement('button');
      chip.type = 'button'; chip.className = 'tk-chip'; chip.dataset.tk = r.part;
      chip.setAttribute('aria-controls', el.id);
      chip.title = r.title + (r.why ? ': tucked here because ' + r.why.charAt(0).toLowerCase() + r.why.slice(1) : '');
      chip.append(mk(doc, 'span', 'tk-i', r.icon, {'aria-hidden': 'true'}), mk(doc, 'span', 'tk-l', r.chip === '{form}' ? r.title : r.chip),
        mk(doc, 'span', 'tk-s', r.short || '', {'aria-hidden': 'true'}), mk(doc, 'span', 'tk-dot', null, {'aria-hidden': 'true'}));
      // the bar on a part: its name, why it is where it is, and the hands to move it
      const bar = p.bar = doc.createElement('span');
      bar.className = 'tk-bar';
      el.prepend(bar);
      chip.addEventListener('click', e => { e.stopPropagation(); p.mode === 'out' ? flash(p) : pop(r.part); });
      bar.addEventListener('click', e => {
        const b = e.target.closest('[data-tkdo]'); if (!b) return; e.stopPropagation();
        const d = b.dataset.tkdo; if (d === 'keep') keep(r.part, true); else if (d === 'tuck') keep(r.part, false); else pop(r.part, false, true);
      });
      // a tucked part that changes says so on its chip, once, without moving anything
      if (root.MutationObserver) new MutationObserver(ms => {
        if (!p.armed || p.mode !== 'tucked' || p.open || ms.every(m => bar.contains(m.target) || m.target === el && [...m.addedNodes, ...m.removedNodes].every(n => n === bar))) return;
        chip.classList.remove('tk-new'); void chip.offsetWidth; chip.classList.add('tk-new');
      }).observe(el, {childList: true, subtree: true, characterData: true});
    });
    setLook(L.look, true);
    setTimeout(() => Object.values(P).forEach(p => { p.armed = true; }), 800);   // what the page writes as it opens is not news

    // where the chips wait: in place (each row's dock) or in one rail on the right edge, in row order
    function setLook(name, quiet) {
      L = lookOf(looks, name);
      Object.values(P).forEach(p => { if (p.open) { p.open = false; p.by = null; unplace(p); } });
      if (!opts.bare) {   // a page part (the tab's intro) keeps plain cards and leaves the look to the workbench inside it
        [...rootEl.classList].filter(c => /^tk-(look|shape|depth|pop)-/.test(c)).forEach(c => rootEl.classList.remove(c));
        rootEl.classList.add('tk-look-' + L.look, 'tk-shape-' + (L.shape || 'pill'), 'tk-depth-' + (L.depth || 'flat'), 'tk-pop-' + (L.pop || 'drop'));
        rootEl.style.setProperty('--tk-glass', String(L.glass || 1));
      }
      const inRail = L.dock === 'rail' && !opts.bare;
      if (inRail && !rail) { rail = doc.createElement('nav'); rail.className = 'tk-rail'; rail.setAttribute('aria-label', 'Parts that pop out'); rootEl.append(rail); }
      if (rail) rail.hidden = !inRail;
      Object.values(P).forEach(p => {
        p.chip.querySelector('.tk-l').dataset.inrail = inRail ? '1' : '';
        if (inRail) rail.append(p.chip); else p.r.at === 'end' ? p.dock.append(p.chip) : p.dock.prepend(p.chip);
        paint(p);
      });
      if (inRail && opts.railEnd) rail.append(...opts.railEnd);
      if (!quiet) { store.set(lookKey, {look: L.look}); note('*', 'look', 'you', L.look); say(`${L.title}: ${L.about}`); play('morph'); }
      opts.onLook && opts.onLook(L);
      return L;
    }

    function paint(p) {
      const {el, chip, bar, r} = p, tucked = p.mode === 'tucked';
      el.classList.toggle('tk-tucked', tucked && !p.open);
      el.classList.toggle('tk-pop', tucked && p.open);
      el.classList.toggle('tk-out', !tucked);
      chip.setAttribute('aria-expanded', String(!tucked || p.open));
      chip.classList.toggle('tk-on', !tucked || p.open);
      chip.classList.toggle('tk-kept', !tucked);
      if (tucked && p.open) chip.classList.remove('tk-new');
      const why = !tucked ? (p.origin === 'learned' ? `Stays out: you opened it ${p.opens} times.` : p.origin === 'you' ? 'Kept out by you.' : '') : p.by === 'build' ? 'Out while the build runs.' : '';
      const doc = el.ownerDocument, hands = mk(doc, 'span', 'tk-hands'), hand = (d, t, title, label) => hands.append(mk(doc, 'button', null, t, {type: 'button', 'data-tkdo': d, title, 'aria-label': label}));
      if (tucked) { hand('keep', '📌', 'Keep it out in the page', `Keep ${r.title} out in the page`); hand('close', '×', 'Tuck it back (Esc)', `Tuck ${r.title} back`); }
      else hand('tuck', '⤓', 'Tuck it away into its chip', `Tuck ${r.title} away`);
      bar.replaceChildren(mk(doc, 'b', null, `${r.icon} ${r.title}`), ...(why ? [mk(doc, 'span', 'tk-why', why)] : []), hands);
      rootEl.classList.toggle('tk-' + r.part + '-out', !tucked);
    }
    function place(p) {
      const {el, chip} = p, R = rootEl.getBoundingClientRect(), C = chip.getBoundingClientRect();
      if (rail && !rail.hidden && rail.contains(chip)) {   // a drawer: beside the rail, from the chip's height down
        // a part a build brings out stands beside the picture (opts.buildBelow), never over the pieces being moved
        const floor = p.by === 'build' && opts.buildBelow && rootEl.querySelector(opts.buildBelow), fy = floor ? floor.getBoundingClientRect().top - R.top : 0;
        const top = Math.max(8, fy, Math.min(C.top - R.top - 8, R.height - 220));
        el.style.top = top + 'px'; el.style.left = ''; el.style.right = (R.right - C.left + 8) + 'px'; el.style.transformOrigin = 'right center';
        el.style.maxHeight = Math.max(200, R.height - top - 12) + 'px'; return;
      }
      const floor = p.by === 'build' && opts.buildBelow && rootEl.querySelector(opts.buildBelow);
      el.style.top = Math.max(C.bottom - R.top + 6, floor ? floor.getBoundingClientRect().top - R.top : 0) + 'px';
      const right = opts.align ? opts.align === 'right' : C.left + C.width / 2 > R.left + R.width / 2;
      el.style.left = right ? '' : Math.max(8, C.left - R.left) + 'px';
      el.style.right = right ? Math.max(8, R.right - C.right) + 'px' : '';
      el.style.transformOrigin = (right ? 'top right' : 'top left');
    }
    function unplace(p) { ['top', 'left', 'right', 'transformOrigin', 'maxHeight'].forEach(k => { p.el.style[k] = ''; }); }
    function flash(p) { p.el.classList.remove('tk-flash'); void p.el.offsetWidth; p.el.classList.add('tk-flash'); p.el.scrollIntoView && p.el.scrollIntoView({block: 'nearest'}); }

    // pop a part out over the page, or tuck it back; a pop by you counts toward learning
    function pop(part, on, focusChip, by) {
      const p = P[part]; if (!p || p.mode === 'out') return false;
      on = on == null ? !p.open : !!on; if (on === p.open) { if (on && by !== 'build') p.by = null; paint(p); return true; }
      if (on) {
        Object.values(P).forEach(q => { if (q !== p && q.open && q.by !== 'build') pop(q.r.part, false); });
        p.open = true; p.by = by || null; place(p); play('open');
        if (!by) {
          p.opens++; const n = +p.r.stay_after || 0;
          if (n && p.opens >= n && p.origin !== 'you') { note(part, 'out', 'learned', `opened ${p.opens} times`); p.open = false; p.mode = 'out'; p.origin = 'learned'; unplace(p); store.set(part, {mode: 'out', origin: 'learned', opens: p.opens}); say(`${p.r.title} stays out now: you opened it ${p.opens} times. ⤓ on it tucks it again.`); paint(p); flash(p); return true; }
          if (p.origin !== 'you') store.set(part, {mode: 'tucked', origin: p.origin, opens: p.opens});
        }
        note(part, 'pop', by || 'you'); say(`${p.r.title}, out.`);
        const f = !by && (p.el.querySelector('[aria-selected="true"]') || p.el.querySelector('button:not([data-tkdo]),a,input,summary')); if (f) setTimeout(() => f.focus({preventScroll: true}), 0);
      } else {
        p.open = false; p.by = null; unplace(p); play('close'); note(part, 'tuck', 'you'); if (focusChip) p.chip.focus();
      }
      paint(p); return true;
    }
    function keep(part, out) {
      const p = P[part]; if (!p) return false;
      p.open = false; p.by = null; unplace(p); p.mode = out ? 'out' : 'tucked'; p.origin = 'you'; if (!out) p.opens = 0;
      store.set(part, {mode: p.mode, origin: 'you', opens: p.opens}); note(part, out ? 'keep' : 'tuck', 'you');
      play(out ? 'snap' : 'unsnap'); say(out ? `${p.r.title} stays out in the page.` : `${p.r.title} tucked into its chip.`);
      paint(p); if (!out) p.chip.focus(); else flash(p); return true;
    }
    // a build pops what the rows say it pops, then lets it step back unless you took it in hand meanwhile
    function during(part) {
      const p = P[part]; if (!p || p.r.pops_on !== 'build' || p.mode === 'out') return () => {};
      if (rootEl.getBoundingClientRect().width < (opts.buildMin != null ? opts.buildMin : 700)) return () => {};   // on a phone a drawer would cover the controls
      clearTimeout(p.t); const was = p.open; if (!was) pop(part, true, false, 'build');
      return () => { if (was) return; clearTimeout(p.t); p.t = setTimeout(() => { if (p.open && p.by === 'build') pop(part, false); }, +p.r.back_after || 0); };
    }
    function label(part, text) { const p = P[part]; if (p) p.chip.querySelector('.tk-l').textContent = text; }
    function state(part) { const p = P[part]; return p && {mode: p.mode, open: p.open, origin: p.origin, opens: p.opens, by: p.by}; }

    // Esc and a click outside tuck back what is open (not what a build holds out)
    const gone = () => { if (rootEl.isConnected) return false; api.dispose(); return true; };   // a redrawn picture drops its old parts
    const onKey = e => { if (gone()) return; if (e.key !== 'Escape') return; const o = Object.values(P).find(p => p.open && (p.el.contains(e.target) || p.chip === e.target || p.by !== 'build')); if (o) { e.stopPropagation(); e.preventDefault(); pop(o.r.part, false, true); } };
    const onDown = e => { if (gone()) return; Object.values(P).forEach(p => { if (p.open && p.by !== 'build' && !p.el.contains(e.target) && !p.chip.contains(e.target)) pop(p.r.part, false); }); };
    doc.addEventListener('keydown', onKey, true);
    doc.addEventListener('pointerdown', onDown, true);
    root.addEventListener && root.addEventListener('resize', () => Object.values(P).forEach(p => { if (p.open) place(p); }));

    const api = {pop, keep, during, label, state, log, parts: P, rows: rows || [], root: rootEl, setLook, look: () => L, looks,
      dispose() { doc.removeEventListener('keydown', onKey, true); doc.removeEventListener('pointerdown', onDown, true); const i = ALL.indexOf(api); if (i >= 0) ALL.splice(i, 1); }};
    ALL.push(api);
    return api;
  }

  // CSV rows as objects (quoted fields allowed), for pages that inline tuck.csv as text
  function csv(text) {
    const out = [], rows = []; let f = '', row = [], q = false;
    for (let i = 0; i < text.length; i++) {
      const c = text[i];
      if (q) { if (c === '"' && text[i + 1] === '"') { f += '"'; i++; } else if (c === '"') q = false; else f += c; }
      else if (c === '"') q = true; else if (c === ',') { row.push(f); f = ''; } else if (c === '\n' || c === '\r') { if (c === '\r' && text[i + 1] === '\n') i++; row.push(f); f = ''; if (row.some(x => x)) rows.push(row); row = []; } else f += c;
    }
    if (f || row.length) { row.push(f); if (row.some(x => x)) rows.push(row); }
    const [h, ...rest] = rows; (rest || []).forEach(r => out.push(Object.fromEntries(h.map((k, i) => [k, r[i] || '']))));
    return out;
  }
  root.TUCK = {parts, csv, all: ALL, store, lookOf};
})(typeof window !== 'undefined' ? window : globalThis);
