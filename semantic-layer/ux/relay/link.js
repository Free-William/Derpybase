// SPDX-License-Identifier: Apache-2.0
// DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
//
// Studio link: the visitor's own AI (Claude, ChatGPT... with the sandbox's MCP connector) drives this page. The
// visitor presses Connect; the page gets a pairing code from the site it is served by (modules/sandbox-mcp/link.py),
// describes itself (fields, board, how a plan must look) and waits for actions. The AI calls studio_look,
// studio_plan and studio_do with the code; each action arrives here and goes through the same gates and the same
// visible build as the ask box, so the visitor watches every step. Only on a site that serves /link (where.csv
// link=yes, or ?link=1). Words are rows (relay/steps.csv look=link, relay/tasks.csv id=link).
(function(){
'use strict';
const R = window.RELAY_ROWS || {steps: [], tasks: [], where: [], link_looks: []};
const fx = n => { try { window.FEEL && FEEL.play(n); } catch (e) {} };
const $ = s => document.querySelector(s);
const hasOwn = (o, k) => !!o && Object.prototype.hasOwnProperty.call(o, k);
const ID_RE = /^[A-Za-z0-9_.:-]{1,60}$/;
const clip = (s, n) => String(s == null ? '' : s).slice(0, n);
let L = null;   // {code, token, el, stop, results, doneSteps}
let connecting = false;

function linkable(loc){
  loc = loc || location;
  if (!/^https?:$/.test(loc.protocol || '')) return false;
  if (/[?&]link=1\b/.test(loc.search || '')) return true;
  return R.where.some(w => w.link === 'yes' && (loc.hostname || '') === w.host);
}
async function post(what, body, signal){
  const opts = {method: 'POST', headers: {'content-type': 'application/json'}, body: JSON.stringify(body || {})};
  if (signal) opts.signal = signal;
  const r = await fetch('/link/' + what, opts);
  const j = await r.json().catch(() => ({}));
  if (!r.ok) throw Object.assign(new Error(j.error || ('HTTP ' + r.status)), {status: r.status});
  return j;
}
// what the AI reads with studio_look: never data rows, only what the ask box would tell any model, plus the board's shape
// Studio's shared top-level consts, read by name (absent when this file runs on its own)
const SHARED = {state: () => state, FB: () => FB, FILT: () => FILT, KEY_ATTRS: () => KEY_ATTRS, NO_CF: () => NO_CF, LAYERS: () => LAYERS,
  specLayers: () => specLayers, SRC_NAME: () => SRC_NAME, atomSet: () => atomSet,
  withSpec: () => withSpec, runQuery: () => runQuery, vizOptions: () => vizOptions};
const G = name => { try { return SHARED[name](); } catch (e) { return undefined; } };
function describe(){
  const st = G('state'), FBx = G('FB') || {}, FILTx = G('FILT') || {}, KA = G('KEY_ATTRS') || {}, NOCF = G('NO_CF') || [], LY = G('LAYERS') || {}, SL = G('specLayers'), SRC = G('SRC_NAME') || {};
  const dash = st ? st.dash : [], name = id => (hasOwn(FBx, id) && (FBx[id].caption || FBx[id].name)) || id;
  const F = st && st.dashFocus;
  const focus = F && F.attr && ID_RE.test(String(F.attr)) && F.value != null
    ? {field: String(F.attr), value: clip(F.attr === 'payer' && hasOwn(SRC, F.value) ? SRC[F.value] : F.value, 80)} : null;
  const shownDash = dash.slice(0, 40);
  return {board: shownDash.map(t => clip(t.title, 160)), tiles_on_board: Math.min(dash.length, 1000),
          tiles: shownDash.map(t => ({title: clip(t.title, 160), chart: ID_RE.test(String(t.viz || '')) ? String(t.viz) : 'table',
                                 rows: (t.rows || []).filter(i => ID_RE.test(String(i))).slice(0, 12),
                                 vals: (t.vals || []).filter(i => ID_RE.test(String(i))).slice(0, 12),
                                 filters: (t.filters || []).filter(i => ID_RE.test(String(i))).slice(0, 12),
                                 layers: (SL ? SL(t).map(l => clip((hasOwn(LY, l) && LY[l].name) || l, 40)) : []).slice(0, 4)})),
          charts: VIZ().filter(i => ID_RE.test(i)).slice(0, 20),
          filters: DICT_FILTERS().slice(0, 40).map(id => ({id, name: clip(name(id), 80)})),
          focus_fields: Object.keys(KA).filter(k => !NOCF.includes(k) && ID_RE.test(k)).slice(0, 40).map(id => ({id, name: clip(KA[id], 80)})),
          payers: Object.entries(SRC).filter(([c]) => !['RF', 'NONE'].includes(c)).slice(0, 20).map(([, n]) => clip(n, 160)),
          focus,
          how_to_plan: window.BYOM ? clip(BYOM.prompt(), 16000) : ''};   // keys and caps: modules/sandbox-mcp/rows/link_shape.csv (the server refuses anything else)
}
const DICT_FILTERS = () => { const FILTx = G('FILT') || {}, FBx = G('FB') || {}; return Object.keys(FILTx).filter(id => /^f_/.test(id) && hasOwn(FBx, id)); };   // the dictionary's own, not the board's slicers
const VIZ = () => { const r = ((window.BYOM && BYOM.rows.contract) || []).find(c => c.key === 'viz'); return r ? r.allowed.split('|') : []; };
function fitResult(r){
  if (!r || typeof r !== 'object') return null;
  const out = {id: Number.isInteger(r.id) ? Math.max(0, Math.min(r.id, 1000000)) : 0, action: String(r.action || 'say')};
  if (typeof r.done === 'boolean') out.done = r.done;
  if (r.why != null) out.why = clip(r.why, 400);
  if (Array.isArray(r.built)) out.built = r.built.slice(0, 40).map(x => clip(x, 160));
  if (Array.isArray(r.held)) out.held = r.held.slice(0, 40).map(h => ({gate: ID_RE.test(String(h && h.gate || '')) ? String(h.gate) : 'shape', why: clip(h && h.why, 400)}));
  if (r.chart != null && ID_RE.test(String(r.chart))) out.chart = String(r.chart);
  if (r.filter != null && ID_RE.test(String(r.filter))) out.filter = String(r.filter);
  if (typeof r.on === 'boolean') out.on = r.on;
  if (r.focus && typeof r.focus === 'object' && ID_RE.test(String(r.focus.field || ''))) out.focus = {field: String(r.focus.field), value: clip(r.focus.value, 80)};
  if (Array.isArray(r.board)) out.board = r.board.slice(0, 40).map(x => clip(x, 160));
  if (Array.isArray(r.charts)) out.charts = r.charts.filter(x => ID_RE.test(String(x))).slice(0, 20);
  if (Array.isArray(r.filters)) out.filters = r.filters.filter(x => ID_RE.test(String(x))).slice(0, 40);
  if (Array.isArray(r.focus_fields)) out.focus_fields = r.focus_fields.filter(x => ID_RE.test(String(x))).slice(0, 40);
  return out;
}
async function tell(results, me){
  const t = me || L;
  if (!t || L !== t || t.stop) return;
  await post('state', {code: t.code, token: t.token, state: describe(), results: (results || []).map(fitResult).filter(Boolean)}, t.ac && t.ac.signal);
}

function tileOf(title){
  const d = G('state').dash, t = String(title || '');
  let i = d.findIndex(x => x.title === t); if (i < 0) i = d.findIndex(x => x.title.toLowerCase() === t.trim().toLowerCase());
  return i;
}
function redraw(){ const n = $('#dashn'); n && (n.textContent = G('state').dash.length); window.renderDash && renderDash(); }
function glow(i){ const el = document.querySelector(`#tiles .tile[data-ti="${i}"]`); if (!el) return; el.classList.remove('link-glow'); void el.offsetWidth; el.classList.add('link-glow'); setTimeout(() => el.classList.remove('link-glow'), 1800); }
const no = (a, why, more) => Object.assign({id: a.id, action: a.action, done: false, why}, more || {});
const ok = (a, more) => Object.assign({id: a.id, action: a.action, done: true}, more || {});

async function run(a){
  const who = 'your own AI (through the sandbox connector)', st = G('state');
  if (a.action === 'plan'){ note(`Your AI sent a plan: “${String((a.plan || {}).title || 'untitled').slice(0, 80)}”. Building it…`); const r = await BYOM.build(a.plan, a.ask, who); return Object.assign({id: a.id, action: 'plan'}, r); }
  if (a.action === 'say'){ note('Your AI says: ' + String(a.text).slice(0, 280)); fx('note'); return ok(a); }
  if (a.action === 'clear_board'){ st.dash.length = 0; redraw(); note('Your AI cleared the board.'); fx('clear'); return ok(a); }
  if (a.action === 'clear_focus'){ st.dashFocus = null; redraw(); note('Your AI took the board’s cross-filter off.'); fx('close'); return ok(a); }
  if (a.action === 'focus_board'){
    const KA = G('KEY_ATTRS') || {}, NOCF = G('NO_CF') || [], SRC = G('SRC_NAME') || {};
    const f = Object.keys(KA).find(k => k === a.field || KA[k].toLowerCase() === String(a.field).toLowerCase());
    if (!f || NOCF.includes(f)) return no(a, `“${clip(a.field, 80)}” isn't a field the board can focus on`, {focus_fields: Object.keys(KA).filter(k => !NOCF.includes(k))});
    let v = String(a.value).trim();
    if (!v || v === '*any*' || v === '*lacks*') return no(a, `“${clip(a.value, 80)}” isn't a member value for ${KA[f]}`);
    if (f === 'payer'){
      const c = Object.keys(SRC).filter(k => !['RF', 'NONE'].includes(k)).find(k => k === v || SRC[k].toLowerCase() === v.toLowerCase());
      if (c) v = c;
      else if (['RF', 'NONE'].includes(v)) return no(a, `No member has ${KA[f]} = “${clip(a.value, 80)}”`);
    }
    const AS = G('atomSet');
    if (AS && !AS({op: 'AND', attr: f, value: v}).size) return no(a, `No member has ${KA[f]} = “${clip(a.value, 80)}”`);
    const shown = f === 'payer' && hasOwn(SRC, v) ? SRC[v] : v;
    st.dashFocus = {attr: f, value: v}; redraw(); note(`Your AI focused the board on ${KA[f]} = ${shown}.`); fx('tap');
    return ok(a, {focus: {field: f, value: clip(shown, 80)}});
  }
  // the rest change one tile
  const i = tileOf(a.tile);
  if (i < 0) return no(a, `No tile titled “${clip(a.tile, 120)}” is on the board`, {board: st.dash.slice(0, 40).map(t => clip(t.title, 160))});
  const t = st.dash[i];
  if (a.action === 'remove_tile'){ st.dash.splice(i, 1); redraw(); note(`Your AI took “${t.title}” off the board.`); fx('close'); return ok(a); }
  if (a.action === 'change_chart'){
    const viz = String(a.viz).trim().toLowerCase();
    if (!VIZ().includes(viz)) return no(a, `Studio doesn't draw “${clip(a.viz, 60)}”`, {charts: VIZ()});
    if (t.special) return no(a, 'This tile is a special view and keeps its own chart');
    const {held} = BYOM.check({title: t.title, tiles: [{title: t.title, rows: t.rows, vals: t.vals, viz, why: 'The visitor’s AI asked for another chart.'}]});
    if (held.length) return no(a, held.map(h => `Held by the ${h.gate} gate: ${h.say}`).join(' '));
    const WS = G('withSpec'), RQ = G('runQuery'), VO = G('vizOptions');   // the chart menu's own rule for this tile's data (e.g. no donut of a ratio)
    const opt = WS && RQ && VO ? WS(t, () => VO(RQ()).find(o => o[0] === viz)) : [viz, viz, true];
    if (!opt || !opt[2]) return no(a, `Studio won't draw this tile as ${viz}: ${(opt && opt[3]) || 'that chart does not fit these fields'}`, {charts: VIZ()});
    const was = t.viz; t.viz = viz; redraw(); glow(i); note(`Your AI redrew “${t.title}” as ${viz} (was ${was}).`); fx('done');
    return ok(a, {chart: viz});
  }
  if (a.action === 'filter_tile'){
    if (t.special) return no(a, 'This tile is a special view and keeps its own filters');
    const FILTx = G('FILT') || {}, FBx = G('FB') || {};
    const id = DICT_FILTERS().find(k => k === a.filter || (hasOwn(FBx, k) && FBx[k].name.toLowerCase() === String(a.filter).toLowerCase()));
    if (!id) return no(a, `“${clip(a.filter, 80)}” isn't one of the dictionary's filters`, {filters: DICT_FILTERS()});
    t.filters = t.filters || []; const on = !t.filters.includes(id);
    t.filters = on ? [...t.filters, id] : t.filters.filter(x => x !== id);
    redraw(); glow(i); note(`Your AI ${on ? 'added' : 'took off'} the filter “${(hasOwn(FBx, id) && FBx[id].name) || id}” on “${t.title}”.`); fx('tap');
    return ok(a, {filter: id, on});
  }
  return no(a, 'This page has no such action');
}
async function loop(me){
  me = me || L;
  while (me && L === me && !me.stop){
    let a = null;
    try { a = (await post('next', {code: me.code, token: me.token}, me.ac && me.ac.signal)).action; }
    catch (e){
      if (L !== me || me.stop) return;
      if (e.status === 404){ note('The link expired. Press Connect again for a new code.', me); return end(false, me); }
      await new Promise(r => setTimeout(r, 3000)); continue;
    }
    if (L !== me || me.stop) return;
    if (!a) continue;
    markStep('connector'); markStep('tell'); markStep('watch');
    busy(true, me); status('Your AI is working…', me);
    let res; try { res = await run(a); } catch (e){ res = {id: a.id, action: a.action, done: false, why: clip(e && e.message || String(e), 400)}; }
    if (L !== me || me.stop) return;
    try { await tell([res], me); } catch (e) {
      if (L !== me || me.stop) return;
      if (e && e.status === 400) try { await tell([{id: a.id, action: a.action, done: false, why: 'Result could not be reported'}], me); } catch (e2) {}
    }
    if (L !== me || me.stop) return;
    busy(false, me); status('Connected. Ask your AI for anything in your chat.', me);
  }
}
function busy(on, me){ const x = me || L; if (x && L === x && x.el) x.el.classList.toggle('link-live', on); }
function note(t, me){
  const x = me || L; if (!x || L !== x || !x.el) return;
  const ul = x.el.querySelector('.link-log');
  if (ul){ ul.insertAdjacentHTML('afterbegin', `<li>${esc(t)}</li>`); while (ul.children.length > 6) ul.lastChild.remove(); }
  const b = x.el.querySelector('.link-bubble');
  if (b){ b.textContent = t; b.classList.remove('is-on'); void b.offsetWidth; b.classList.add('is-on'); clearTimeout(x.bt); x.bt = setTimeout(() => b.classList.remove('is-on'), 7000); }
  x.said = [t, ...(x.said || [])].slice(0, 6);
  window.toast && x.look === 'card' && toast(t);
}
function status(t, me){ const x = me || L; if (!x || L !== x || !x.el) return; const s = x.el.querySelector('.relay-status'); if (s) s.textContent = t; }
async function copy(text, said, me){ const x = me || L; try { await navigator.clipboard.writeText(text); status(said, x); fx('tap'); } catch (e){ status('Select the text and copy it.', x); } }

const LOOKS = () => (R.link_looks || []).slice().sort((a, b) => a.order - b.order);
function pickLook(){ let v = null; try { v = localStorage.getItem('derpy.link.look'); } catch (e) {} return LOOKS().some(l => l.id === v) ? v : ((LOOKS().find(l => l.default === 'yes') || {id: 'card'}).id); }
function setLook(id){ try { localStorage.setItem('derpy.link.look', id); } catch (e) {} if (L){ L.el && L.el.remove(); draw(id); } }
function markStep(key){
  if (!L) return;
  L.doneSteps = L.doneSteps || new Set();
  L.doneSteps.add(key);
  paintSteps();
}
function paintSteps(){
  if (!L || !L.el) return;
  const done = L.doneSteps || new Set(), order = ['connector', 'tell', 'watch'];
  let nextNow = order.find(k => !done.has(k)) || 'watch';
  order.forEach(k => {
    const li = L.el.querySelector(`.relay-step[data-lstep="${k}"]`); if (!li) return;
    li.classList.toggle('is-done', done.has(k));
    li.classList.toggle('is-now', !done.has(k) && k === nextNow);
    const n = li.querySelector('.relay-n'); if (n) n.textContent = done.has(k) ? '✓' : String(order.indexOf(k) + 1);
  });
}
function draw(look){
  const j = L, step = (lk, key) => R.steps.find(s => s.look === lk && s.key === key) || {};
  const el = document.createElement('section'); el.setAttribute('role', 'dialog'); el.setAttribute('aria-label', 'Connect your own AI');
  if (look === 'pill'){
    const s = step('pill', 'setup');
    el.className = 'relay relay-pill link-pill';
    el.innerHTML = `<p class="link-bubble" role="status" aria-live="polite"></p>
      <span class="link-dot" aria-hidden="true"></span><span class="link-code" aria-label="Pairing code" title="${esc(s.say)}">${esc(j.code)}</span>
      <button type="button" class="btn link-cs" title="${esc(s.say)}">${esc(s.button)}</button>
      <button type="button" class="link-more" title="${esc(step('pill', 'more').button)}" aria-label="${esc(step('pill', 'more').button)}">⤢</button>
      <button type="button" class="relay-x link-off" aria-label="${esc(step('pill', 'off').button)}">✕</button>
      <span class="relay-status sr" role="status" aria-live="polite"></span>`;
    el.querySelector('.link-cs').onclick = () => { if (L !== j) return; markStep('connector'); markStep('tell'); copy(j.setup, 'Setup copied. Paste it into your AI.', j); };
    el.querySelector('.link-more').onclick = () => { if (L === j) setLook('card'); };
  } else {
    const sf = step('link', 'fast'), sr = step('link', 'rotate'), s1 = step('link', 'connector'), s2 = step('link', 'tell'), s3 = step('link', 'watch');
    el.className = 'relay relay-card relay-pair';
    el.innerHTML = `<div class="relay-head"><h4>Connect your own AI</h4><button type="button" class="link-new" title="${esc(sr.say || 'Get a fresh code')}">${esc(sr.button || 'New code')}</button><button type="button" class="link-less" title="Make it a small pill">Smaller</button><button type="button" class="relay-x" aria-label="Disconnect">✕</button></div>
      <p class="link-code" aria-label="Pairing code">${esc(j.code)}</p>
      <div class="link-fast-box"><button type="button" class="btn link-fast" title="${esc(sf.say || '')}">${esc(sf.button || 'Copy setup (address + code)')}</button><p class="link-fast-hint">${esc(sf.say || '')}</p></div>
      <p class="relay-status" role="status" aria-live="polite">Waiting for your AI…</p><ul class="link-log" aria-label="What your AI did">${(j.said || []).map(t => `<li>${esc(t)}</li>`).join('')}</ul>
      <ol class="relay-steps">
        <li class="relay-step is-now" data-lstep="connector"><span class="relay-n" aria-hidden="true">1</span><div><b>${esc(s1.title)}</b><p>${esc(s1.say)}</p><code class="link-url">${esc(j.mcp)}</code><button type="button" class="relay-link link-cu">${esc(s1.button)}</button></div></li>
        <li class="relay-step" data-lstep="tell"><span class="relay-n" aria-hidden="true">2</span><div><b>${esc(s2.title)}</b><p>${esc(s2.say)}</p><blockquote class="link-msg">${esc(j.msg)}</blockquote><button type="button" class="relay-link link-cm">${esc(s2.button)}</button></div></li>
        <li class="relay-step" data-lstep="watch"><span class="relay-n" aria-hidden="true">3</span><div><b>${esc(s3.title)}</b><p>${esc(s3.say)}</p><button type="button" class="btn link-off">${esc(s3.button)}</button></div></li>
      </ol>`;
    el.querySelector('.link-fast').onclick = () => { if (L !== j) return; markStep('connector'); markStep('tell'); copy(j.setup, 'Setup copied (address + code). Paste it straight into your AI.', j); fx('done'); };
    el.querySelector('.link-cu').onclick = () => { if (L !== j) return; markStep('connector'); copy(j.mcp, 'Address copied.', j); };
    el.querySelector('.link-cm').onclick = () => { if (L !== j) return; markStep('connector'); markStep('tell'); copy(j.msg, 'Message copied. Paste it to your AI.', j); };
    el.querySelector('.link-new').onclick = () => { if (L === j) rotate(); };
    el.querySelector('.relay-x').onclick = () => end(true, j);
    el.querySelector('.link-less').onclick = () => { if (L === j) setLook('pill'); };
  }
  el.querySelector('.link-off').onclick = () => end(true, j);
  document.body.appendChild(el); j.el = el; j.look = look;
  paintSteps();
}

async function rotate(){
  if (!L || connecting) return;
  connecting = true;
  const oldLook = L.look;
  try { await end(true); }
  finally { connecting = false; }
  await connect(oldLook);
}

async function connect(forcedLook){
  if (L || connecting) return;
  connecting = true;
  let j;
  try { j = await post('new'); }
  catch (e){ window.toast && toast("Couldn't start a link: " + e.message); fx('refuse'); return; }
  finally { connecting = false; }
  if (L) { post('drop', {code: j.code, token: j.token}).catch(() => {}); return; }
  const mcp = new URL(j.mcp || '/mcp', location.href).href, task = id => (R.tasks.find(t => t.id === id) || {}).lead || '';
  const me = {code: j.code, token: j.token, stop: false, mcp, doneSteps: new Set(),
       ac: typeof AbortController !== 'undefined' ? new AbortController() : null,
       msg: String(task('link') || 'My Studio code is {code}.').replace('{code}', j.code),
       setup: String(task('link-setup') || task('link')).replace('{code}', j.code).replace('{url}', mcp)};
  L = me;
  const look = typeof forcedLook === 'string' && LOOKS().some(l => l.id === forcedLook) ? forcedLook : pickLook();
  draw(look); fx('open');
  try { await tell(null, me); } catch (e) {}
  if (L !== me || me.stop) return;
  me.beat = setInterval(() => tell(null, me).catch(() => {}), 60000);   // keeps the code alive while the page is open
  loop(me);
}
function end(drop, only){
  if (!L || (only && L !== only)) return Promise.resolve();
  const me = L; L = null; me.stop = true; clearInterval(me.beat); clearTimeout(me.bt);
  if (me.ac) try { me.ac.abort(); } catch (e) {}
  me.el && me.el.remove(); fx('close');
  return drop ? post('drop', {code: me.code, token: me.token}).catch(() => {}) : Promise.resolve();
}
function offer(){
  const anchor = $('#relayoffer') || $('#aiwho'); if (!anchor || $('#linkoffer') || !linkable()) return;
  anchor.insertAdjacentHTML('afterend', '<button type="button" class="btn byom-offer" id="linkoffer" title="Let your own AI (Claude, ChatGPT…) work on this page through the sandbox connector">🔗 Connect your AI <small>it builds here</small></button>');
  $('#linkoffer').onclick = () => connect();
}
addEventListener('pagehide', () => { if (L && navigator.sendBeacon) try { navigator.sendBeacon('/link/drop', new Blob([JSON.stringify({code: L.code, token: L.token})], {type: 'application/json'})); } catch (e) {} });
window.LINK = {linkable, connect, rotate, end, describe, run, offer, setLook, looks: LOOKS, get code(){ return L && L.code; }, get look(){ return L && L.look; }};
})();
