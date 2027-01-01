// SPDX-License-Identifier: Apache-2.0
// DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
//
// Watch a number. Right-click a mark on a dashboard tile (a bar, a point, a table cell) and choose "Watch this
// number": it goes to a small tracker in the corner, like a tracked quest in a game. Found by the terrain module
// (modules/terrain, node s.11, dashboard x games); scored "build first" by Codex and Antigravity, whose risks it answers:
//   - A watch is a row, saved in this browser: what was watched (the mark's own words), the value, the tile, the
//     cutoff and the filters in force when it was pinned. The pinned value never changes.
//   - Locked versus live is on screen: each watch shows its pinned value, and below it what the same mark reads now,
//     under today's filters, with the filters named when they differ. Gone is said, never guessed.
//   - Click a watch to jump back to its tile and flash the mark. Esc closes the tracker's focus; x removes a watch.
'use strict';
// esc is the page's own (app.html), as dock.js uses it
(function(){
  const KEY = 'derpy-studio-watch', $ = s => document.querySelector(s);
  let rows = []; try { rows = JSON.parse(localStorage.getItem(KEY) || '[]'); } catch (e) { rows = []; }
  const save = () => { try { localStorage.setItem(KEY, JSON.stringify(rows)); } catch (e) {} };
  const live = t => { let l = $('#watchlive'); if (!l){ l = document.createElement('div'); l.id = 'watchlive'; l.className = 'dsl-sr'; l.setAttribute('aria-live', 'polite'); l.setAttribute('role', 'status'); document.body.appendChild(l); } l.textContent = ''; setTimeout(() => { l.textContent = t; }, 30); };

  // what a mark says: "2024-01 · Bluebonnet Mutual, PMPM (paid per member per month): $102.32, = Paid amount ..."
  function read(mark){
    const lab = (mark.getAttribute('aria-label') || '').replace(/\s+/g, ' ').trim();
    const m = lab.match(/^(.*?):\s*([-$€£]?\d[\d,]*(?:\.\d+)?[%kKmM]?)/);
    if (m) return {what: m[1], value: m[2]};
    const txt = mark.textContent.replace(/\s+/g, ' ').trim();
    const num = txt.match(/[-$€£]?\d[\d,]*(?:\.\d+)?[%kKmM]?/);
    return {what: lab.split(':')[0] || txt.slice(0, 60), value: num ? num[0] : txt.slice(0, 24)};
  }
  const tileOf = mark => mark.closest('#tiles .tile[data-ti]');
  const titleOf = tile => ((tile && tile.querySelector('h5')) || {}).textContent || 'Tile';
  const cutOf = tile => { const m = ((tile && tile.textContent) || '').match(/CUT-[\w-]+/); return m ? m[0] : (typeof state !== 'undefined' && state.cutoff) || ''; };
  function filtersNow(){
    if (typeof state === 'undefined') return '';
    const D = window.DASH || {}, act = s => (typeof D.active === 'function' ? D.active(s) : true);
    const sl = (state.slicers || []).filter(s => act(s) && ((s.values && s.values.length) || s.from || s.to))
      .map(s => s.dim + ' = ' + (s.values && s.values.length ? s.values.join(' or ') : (s.from || '…') + ' to ' + (s.to || '…')));
    const f = state.dashFocus && state.dashFocus.picks && state.dashFocus.picks.length ? ['clicked: ' + state.dashFocus.picks.map(p => Object.values(p).join(' · ')).join(' or ')] : [];
    return sl.concat(f).join('; ');
  }
  // A title is a caption. Only a unique tile with unchanged shelves can supply a live value.
  function binding(tile){
    const t = tile && state.dash[+tile.dataset.ti];
    if (!state.dashboardId || !t || t.id == null || state.dash.filter(x => x && x.id === t.id).length !== 1) return null;
    return JSON.stringify([state.dashboardId, t.id, t.rows, t.vals, (t.vals || []).map(v => (t.agg || {})[v])]);
  }
  function find(w){
    if (!w.binding) return {};
    const tile = [...document.querySelectorAll('#tiles .tile[data-ti]')].find(t => binding(t) === w.binding);
    if (!tile) return {};
    const matches = [...tile.querySelectorAll('[data-cfk]')].filter(m =>
      m.dataset.cfk === w.key && read(m).what === (w.target || w.what));
    return {tile, mark: matches.length === 1 ? matches[0] : null};
  }

  let pending = null, seq = 0;
  function add(mark){
    const tile = tileOf(mark), r = read(mark), b = binding(tile);
    if (!b) return live('This tile needs a unique ID before it can be watched.');
    const w = {id: 'w' + Date.now().toString(36) + '-' + seq++, binding: b, tile: titleOf(tile), key: mark.dataset.cfk || '', what: r.what, value: r.value,
      cutoff: cutOf(tile), filters: filtersNow(), at: new Date().toISOString().slice(0, 16).replace('T', ' ')};
    const old = rows.find(x => x.id === pending);
    if (rows.some(x => x !== old && x.binding === b && x.key === w.key && (x.target || x.what) === r.what && x.filters === (old || w).filters)){
      live('Already watching that number'); open(true); return;
    }
    if (old){
      Object.assign(old, {binding: b, key: w.key, target: r.what, tile: w.tile});
      pending = null; save(); paint(); live('Watch reconnected. Original snapshot kept.'); return;
    }
    rows.push(w); save(); paint(); open(true); live(`Watching ${w.what}: ${w.value}`);
  }
  function remove(id){ if (pending === id) pending = null; rows = rows.filter(w => w.id !== id); save(); paint(); live('Stopped watching'); }
  function jump(id){
    const w = rows.find(x => x.id === id); if (!w) return;
    if (typeof switchTab === 'function' && typeof state !== 'undefined' && state.tab !== 'dash') switchTab('dash');
    setTimeout(() => { const f = find(w), el = f.mark || f.tile; if (!el){ live(`${w.tile} is not on the dashboard any more`); return; }
      (f.tile || el).scrollIntoView({block: 'center', behavior: matchMedia('(prefers-reduced-motion: reduce)').matches ? 'auto' : 'smooth'});
      el.classList.add('watch-flash'); setTimeout(() => el.classList.remove('watch-flash'), 1600);
      live(f.mark ? `${w.what}, on ${w.tile}` : `${w.tile}: that number is not drawn under the filters now`); }, 60);
  }

  let box, isOpen = true;
  function open(on){ isOpen = on == null ? !isOpen : on; if (box){ box.classList.toggle('shut', !isOpen); const b = box.querySelector('.watch-head'); b && b.setAttribute('aria-expanded', isOpen); } }
  function paint(){
    if (!box){ box = document.createElement('aside'); box.id = 'watchbox'; box.setAttribute('aria-label', 'Watched numbers'); document.body.appendChild(box);
      box.addEventListener('click', e => { const t = e.target.closest('[data-wx],[data-wgo],[data-wbind],.watch-head'); if (!t) return;
        if (t.dataset.wbind){
          pending = pending === t.dataset.wbind ? null : t.dataset.wbind;
          paint(); live(pending ? 'Right-click a mark and choose Rebind here.' : 'Rebind cancelled'); return;
        }
        if (t.dataset.wx) remove(t.dataset.wx); else if (t.dataset.wgo) jump(t.dataset.wgo); else open(); });
      box.addEventListener('keydown', e => { if (e.key === 'Escape'){ pending = null; paint(); open(false); box.querySelector('.watch-head').focus(); } });
    }
    box.hidden = !rows.length;
    const nowF = filtersNow();
    box.innerHTML = `<button type="button" class="watch-head" aria-expanded="${isOpen}"><span aria-hidden="true">◎</span> Watching ${rows.length}</button><ol class="watch-list">` + rows.map(w => {
      const f = find(w), now = f.mark ? read(f.mark).value : null, same = now === w.value;
      const state_ = pending === w.id ? 'Right-click a mark and choose Rebind here' : !w.binding ? 'choose a tile to reconnect' : !f.tile ? `<span class="watch-gone">tile missing or changed</span>` : now == null ? `<span class="watch-gone">not drawn under today's filters</span>`
        : same ? `<span class="watch-same">same now</span>` : `<span class="watch-now">now ${esc(now)}</span>`;
      const fl = w.filters || 'no filters';
      const drift = nowF !== w.filters ? ` <span class="watch-drift" title="Filters now: ${esc(nowF || 'none')}">filters changed</span>` : '';
      return `<li><button type="button" class="watch-go" data-wgo="${esc(w.id)}" title="Jump to it on ${esc(w.tile)}"><span class="watch-what">${esc(w.what)}</span>
        <span class="watch-val">${esc(w.value)}</span><span class="watch-meta">${esc(w.cutoff)} · ${esc(fl)} · pinned ${esc(w.at)}</span>
        <span class="watch-state">${state_}${drift}</span></button>
        ${!f.tile || pending === w.id ? `<button type="button" data-wbind="${esc(w.id)}">${pending === w.id ? 'Cancel' : 'Rebind'}</button>` : ''}
        <button type="button" class="watch-x" data-wx="${esc(w.id)}" aria-label="Stop watching ${esc(w.what)}">×</button></li>`;
    }).join('') + `</ol>`;
    open(isOpen);
  }
  let t; const soon = () => { clearTimeout(t); t = setTimeout(paint, 120); };

  // the right-click menu: one more item on a dashboard tile when the click lands on a mark
  function hook(){
    const D = window.DOCK; if (!D || !D.MENUS) return setTimeout(hook, 200);
    const m = D.MENUS.find(x => x.sel === '#tiles .tile[data-ti]'); if (!m || m.watch) return;
    const of = m.of; m.watch = true;
    m.of = (el, target) => { const spec = of(el, target); const mark = target && target.closest && target.closest('[data-cfk]');
      if (spec && mark){ const r = read(mark); spec.items.splice(spec.items.indexOf('-'), 0, {ic: '◎', t: pending ? `Rebind here (${r.what}: ${r.value})` : `Watch this number (${r.value})`, run: () => add(mark)}); }
      return spec; };
  }
  hook();
  const obs = new MutationObserver(soon);
  const start = () => { const tl = $('#tiles'); if (tl) obs.observe(tl, {childList: true, subtree: true, attributes: true, attributeFilter: ['aria-label']}); paint(); };
  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', start); else start();
  window.WATCH = {add, remove, jump, rows: () => rows.slice(), paint, read, KEY};
})();
