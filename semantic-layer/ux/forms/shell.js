// SPDX-License-Identifier: Apache-2.0
// DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
//
// Shell forms: the Build tab as five different pages made of the same parts. Nothing is copied and nothing leaves its
// parent: shell.css lays the same elements out again under body[data-fm-shell], so every command, drop zone and menu
// is the one desk has, and going back to desk is taking the attribute away.
//   desk     as Studio ships (this file and shell.css do nothing);
//   stage    the chart fills the page. The Data panel waits behind a tab on the left edge and the sentence (toolbar,
//            drop zones, key set, chart types) behind a tab on the top edge. A tab opens on hover, on a press (which
//            keeps it open), and when the keyboard's focus moves into what it holds; a drag from the Data panel opens
//            the sentence so there is somewhere to drop. Edges are rows (forms/shell_edges.csv);
//   ledger   the table of numbers leads, always shown, with the chart beside it. The table is the page's own (#res,
//            which renderBuild fills on every change whatever the chart type); only its wrapper is un-hidden;
//   guide    the drop zones become numbered steps down the side, each with what it is for (forms/shell_steps.csv, and
//            the step-* rows in forms/tokens.csv), the next step to do marked;
//   cockpit  everything at once: Data panel, chart, the table along the chart's foot, field pages and the Tools bar
//            docked on the right. The field pages and the Tools bar are opened through the page's own switches
//            (openDrawer, ADAPT's dock) and put back as they were on leaving.
// What CSS cannot do is here: the two tabs and when they open, the step texts, and the cockpit's two switches.
(function(){
'use strict';
const F = window.FORMS; if (!F) return;
const R = F.ROWS, body = document.body, $ = s => document.querySelector(s), $$ = s => [...document.querySelectorAll(s)];
const STEPS = R.shell_steps || [], EDGES = R.shell_edges || [], WAS = 'derpy-shell-was';
const esc = t => String(t == null ? '' : t).replace(/[&<>"]/g, c => ({'&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;'}[c]));
const form = () => F.get('shell');
// a form is live only on Build's own surface (another tab, or an Adapt workspace with its own kit, keeps its layout)
const live = f => form() === f && body.classList.contains('on-build') && !body.classList.contains('adkit');
const onBuild = () => { try { return state.tab === 'build'; } catch (e) { return false; } };
const refit = () => requestAnimationFrame(() => { try { if (onBuild()) renderBuild(); } catch (e) {} });

// ------------------------------------------------------------ stage: a tab on each edge
const E = {};   // edge -> {row, tab, open, pin, t}
let px = -1, py = -1, dragging = false;
const holds = k => $$(E[k].row.holds).filter(e => e.offsetParent || e.getClientRects().length);
const within = (k, el) => !!el && el !== body && $$(E[k].row.holds).some(h => h.contains(el));
const menuOpen = () => { const m = document.getElementById('ctxmenu'); return !!m && !m.hidden; };
// the keyboard holds an edge open only while the keyboard is what the person is using: focus left behind in a field
// (a menu closed with Esc puts it back there) must not pin the panel wide once the pointer is moving again
let keysLast = false;
addEventListener('keydown', e => { if (e.key !== 'Escape') keysLast = true; }, true); addEventListener('pointerdown', () => { keysLast = false; }, true); addEventListener('pointermove', e => { if (e.movementX || e.movementY) keysLast = false; }, {capture: true, passive: true});
const byKeys = k => { if (!keysLast) return false; const a = document.activeElement; try { return within(k, a) && a.matches(':focus-visible'); } catch (e) { return within(k, a); } };
const over = k => [...holds(k), E[k].tab].some(e => { const r = e.getBoundingClientRect(); return r.width > 0 && px >= r.left - 16 && px <= r.right + 16 && py >= r.top - 16 && py <= r.bottom + 16; });
const kept = k => E[k].pin || dragging || menuOpen() || byKeys(k);
function show(k, on, pin){
  const e = E[k]; clearTimeout(e.t); e.t = 0; e.open = !!on; e.pin = !!(on && pin);
  // two open at once cover each other and the chart's own bar: opening one puts the other away, unless a drag needs both
  if (on && !dragging) for (const o in E) if (o !== k && E[o].open && !E[o].pin) show(o, false);
  body.classList.toggle('shl-' + k, e.open);
  e.tab.setAttribute('aria-expanded', String(e.open)); e.tab.setAttribute('aria-pressed', String(e.pin));
  e.tab.title = e.row.about + (e.pin ? ' (kept open: press to put it away)' : e.open ? ' (press to keep it open)' : '');
}
// a tab opened by hover goes back once the pointer has been away from it and from what it holds for a moment
function settle(k){
  const e = E[k]; if (!e.open || kept(k) || over(k)){ clearTimeout(e.t); e.t = 0; return; }
  if (!e.t) e.t = setTimeout(() => { e.t = 0; if (e.open && !kept(k) && !over(k)) show(k, false); }, 340);
}
const settleAll = () => { for (const k in E) settle(k); };
function title(){ const t = E.top; if (!t) return; let s = ''; try { s = chartTitle(); } catch (e) {} const el = t.tab.querySelector('.shl-s'); if (el && el.textContent !== s) el.textContent = s; }
function mountEdges(){
  const main = $('.main'); if (!main || !EDGES.length || $('.shl-h')) return;
  for (const row of EDGES){
    const b = document.createElement('button'); b.type = 'button'; b.className = 'shl-h'; b.id = 'shl-h-' + row.edge; b.dataset.shlSide = row.side; b.dataset.shlForm = row.form;
    b.innerHTML = `<span class="shl-g" aria-hidden="true"></span><span class="shl-t">${esc(row.label)}</span><span class="shl-s"></span>`;
    b.setAttribute('aria-label', `${row.label}: ${row.about}`); b.setAttribute('aria-expanded', 'false'); b.setAttribute('aria-pressed', 'false'); b.title = row.about;
    main.prepend(b); E[row.edge] = {row, tab: b, open: false, pin: false, t: 0};
    b.addEventListener('pointerenter', e => { if (e.pointerType !== 'touch' && !E[row.edge].open && !(row.edge === 'data' && body.classList.contains('dtuck'))) show(row.edge, true, false); });
    b.addEventListener('click', e => {
      const s = E[row.edge];
      // a tucked Data panel comes back first (dock.js owns tucking); the tab then widens it as usual
      if (row.edge === 'data' && body.classList.contains('dtuck') && window.DOCK && DOCK.tuck){ DOCK.tuck(false); show('data', false); return; }
      show(row.edge, !s.pin, !s.pin);
      if (s.open && e.detail === 0){ const f = $(row.focus) || holds(row.edge)[0]; f && f.focus && f.focus(); }   // from the keyboard: go in
      if (!s.open){ px = py = -1; }
    });
  }
  document.addEventListener('pointermove', e => { px = e.clientX; py = e.clientY; if (live('stage')) settleAll(); }, {passive: true});
  document.addEventListener('focusin', e => { if (!live('stage')) return; let keys = false; try { keys = e.target.matches(':focus-visible') && !e.target.matches('input, textarea, select'); } catch (x) {}
    for (const k in E) if (within(k, e.target) && !E[k].open){ if (keys && !(k === 'data' && body.classList.contains('dtuck'))) show(k, true, false); } else if (!within(k, e.target)) settle(k); });
  document.addEventListener('focusout', () => { if (live('stage')) setTimeout(settleAll, 0); });
  // a drag lands on the line as it is: opening the sentence mid-drag would move the very zone the hand is heading for.
  // Whatever is open when a drag starts stays open while it lasts
  document.addEventListener('dragstart', () => { if (live('stage')) dragging = true; }, true);
  const dragEnd = e => { if (!dragging) return; dragging = false; if (e.clientX || e.clientY){ px = e.clientX; py = e.clientY; } setTimeout(settleAll, 60); };
  document.addEventListener('dragend', dragEnd, true); document.addEventListener('drop', dragEnd, true);
  // the Data panel's own "hide" button and Ctrl+B stay dock.js's: tucked is tucked in every layout. Tucking closes the wide panel first
  addEventListener('click', e => { if (live('stage') && E.data && E.data.open && e.target.closest && e.target.closest('.pane.left [data-dtuck]')) show('data', false); }, true);
  // a plain wheel over a line that holds more than fits moves it sideways (a wheel has no sideways of its own)
  // a piece dragged to the end of a line that holds more than it shows moves the line along, so a neighbour that is out of
  // sight can still be dropped on in the one drag
  document.addEventListener('dragover', e => { const c = e.target.closest && e.target.closest('#buildpane>.shelves .chips'); if (!c || c.scrollWidth <= c.clientWidth + 1 || getComputedStyle(c).overflowX !== 'auto') return; const r = c.getBoundingClientRect(), edge = 28; if (e.clientX < r.left + edge) c.scrollLeft -= 14; else if (e.clientX > r.right - edge) c.scrollLeft += 14; }, true);
  document.addEventListener('wheel', e => { if (e.ctrlKey || Math.abs(e.deltaX) > Math.abs(e.deltaY)) return; const c = e.target.closest && e.target.closest('#buildpane>.shelves .chips'); if (!c || c.scrollWidth <= c.clientWidth + 1 || getComputedStyle(c).overflowX !== 'auto') return; const was = c.scrollLeft; c.scrollLeft += e.deltaY; if (c.scrollLeft !== was) e.preventDefault(); }, {passive: false});
  // Esc puts both away, unless Esc is closing something else first (asked on the way down, before that thing closes)
  addEventListener('keydown', e => {
    if (e.key !== 'Escape' || !live('stage') || menuOpen() || $('#cmdk.on') || ($('#fmpanel') && !$('#fmpanel').hidden) || body.classList.contains('dfull')) return;
    for (const k in E) if (E[k].open){ const inside = within(k, document.activeElement); show(k, false); if (inside) E[k].tab.focus(); }
  }, true);
}
function stage(on){
  for (const k in E) show(k, false);
  body.classList.remove('shl-hello');
  if (on){ void body.offsetWidth; body.classList.add('shl-hello'); setTimeout(() => body.classList.remove('shl-hello'), 1400); title(); }
}

// ------------------------------------------------------------ the picture fills its box
// dock.js sizes the chart's box to the window and draws the picture at DOCK.chartH(height), shrinking it when it does
// not fit; it never draws it bigger. A form gives the box far more room than desk does, so here the height asked for
// is multiplied until the picture fills the room it has. Each new picture starts again at 1, so dock.js's own fitting
// meets the same picture desk would give it, and desk itself never passes through this.
const shaped = () => form() !== F.def('shell') && body.classList.contains('on-build') && !body.classList.contains('adkit');
const picture = () => { try { return JSON.stringify([state.rows, state.vals, state.filters, state.viz, state.vz, state.cutoff, state.compare, state.preview, state.vzTable]); } catch (e) { return ''; } };
let G = 1, gPic = '', gFor = '', gTries = 0, growing = false;
if (window.DOCK && typeof DOCK.chartH === 'function'){ const base = DOCK.chartH; DOCK.chartH = h => { const v = base(h); if (!shaped()) return v; const k = picture(); if (k !== gPic){ gPic = k; G = 1; } return Math.round(v * G); }; }
function grow(){
  if (growing || !shaped()) return;
  const vb = $('#vizbox'), ch = vb && vb.querySelector(':scope>.vchart'); if (!ch || !vb.classList.contains('on') || !vb.classList.contains('dfit') || !vb.firstElementChild) return;
  const k = [gPic, form(), vb.clientWidth, vb.clientHeight].join('|'); if (k !== gFor){ gFor = k; gTries = 0; } if (gTries >= 2) return;
  const cs = getComputedStyle(vb), room = vb.clientHeight - parseFloat(cs.paddingTop) - parseFloat(cs.paddingBottom);
  const used = vb.lastElementChild.getBoundingClientRect().bottom - vb.firstElementChild.getBoundingClientRect().top, slack = room - used, h = ch.offsetHeight;
  if (slack < 48 || h < 40 || vb.scrollHeight > vb.clientHeight + 2) return;
  gTries++; G = Math.min(8, G * (h + slack - 22) / h);
  growing = true; try { renderBuild(); } catch (e) {} finally { growing = false; }
}

// ------------------------------------------------------------ guide: numbered steps with what each is for
function steps(){
  const on = live('guide'), rows = STEPS.filter(s => s.form === 'guide');
  let cur = null;
  for (const s of rows){
    const el = $(s.selector); if (!el) continue; const h = el.querySelector('h4');
    const put = (node, k, v) => { if (!node) return; if (v == null || v === ''){ if (node.hasAttribute(k)) node.removeAttribute(k); } else if (node.getAttribute(k) !== v) node.setAttribute(k, v); };
    if (!on){ for (const k of ['data-shl-n', 'data-shl-cur', 'data-shl-done']) put(el, k, null); for (const k of ['data-shl-say', 'data-shl-hint']) put(h, k, null); continue; }
    const filled = s.step === 'as' ? onBuild() && state.viz !== 'table' : !!el.querySelector('.chips .chip[data-id]');
    if (s.n && !filled && !cur) cur = s.step;
    put(el, 'data-shl-n', s.n); put(el, 'data-shl-done', filled ? '1' : null);
    put(h, 'data-shl-say', F.token('shell', s.token, s.say)); put(h, 'data-shl-hint', s.hint);
    el.__shl = s.step;
  }
  if (!on) return;
  if (!cur) cur = (rows.filter(s => s.n).pop() || {}).step;   // every step done: the last one, the picture, is where you are
  for (const s of rows){ const el = $(s.selector); if (!el) continue; const v = s.step === cur ? '1' : null; if (v){ if (el.getAttribute('data-shl-cur') !== v) el.setAttribute('data-shl-cur', v); } else if (el.hasAttribute('data-shl-cur')) el.removeAttribute('data-shl-cur'); }
}

// ------------------------------------------------------------ cockpit: field pages and the Tools bar, both open
const store = {get: () => { try { return JSON.parse(sessionStorage.getItem(WAS) || 'null'); } catch (e) { return null; } }, set: v => { try { v ? sessionStorage.setItem(WAS, JSON.stringify(v)) : sessionStorage.removeItem(WAS); } catch (e) {} }};
let cock = false;
function cockpit(on){
  if (on === cock) return; cock = on;
  const A = window.ADAPT;
  try {
    if (on){
      const was = store.get() || {drawer: !!state.drawer, dock: !!(A && A.S.dock), open: !!(A && A.S.open)}; store.set(was);
      const sideDock = F.get('deck') === 'side';
      const roomDock = innerWidth >= +F.token('shell', sideDock ? 'wide-side-min' : 'wide-min', sideDock ? 1660 : 1400);   // the two side lists join only where there is room for them beside the chart
      if (!state.drawer && roomDock) openDrawer(true);
      if (A && !A.S.dock && roomDock){ A.S.dock = true; A.open(true, false); }
    } else {
      const was = store.get(); store.set(null); if (!was) return;
      if (!!state.drawer !== was.drawer) openDrawer(was.drawer);
      if (A && (A.S.dock !== was.dock || A.S.open !== was.open)){ A.S.dock = was.dock; A.open(was.dock || was.open, false); }
    }
  } catch (e) { console.error('shell cockpit', e); }
  refit();
}

// ------------------------------------------------------------ keeping up with the page
let last = null, queued = 0;
function sync(){
  queued = 0;
  const f = body.classList.contains('on-build') && !body.classList.contains('adkit') ? form() : 'off';
  if (f !== last){ const was = last; last = f; if (f === 'stage' || was === 'stage') stage(f === 'stage'); cockpit(f === 'cockpit'); if (was === 'off' && f !== F.def('shell')) refit(); }   // Build came back after its own first draw: fit the chart to this form
  steps(); if (f === 'stage') title();
  grow();
}
const soon = () => { if (!queued) queued = requestAnimationFrame(sync); };
F.on(fam => { if (fam !== 'shell') return; sync(); refit(); });
function start(){
  mountEdges();
  new MutationObserver(soon).observe(body, {attributes: true, attributeFilter: ['class']});
  const bp = $('#buildpane'); if (bp) new MutationObserver(soon).observe(bp, {childList: true, subtree: true});
  sync();
}
if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', start); else start();
addEventListener('load', () => { sync(); if (form() !== F.def('shell')) refit(); });
F.shell = {edges: E, show, steps: () => STEPS.filter(s => s.form === form()), live, sync};
})();
