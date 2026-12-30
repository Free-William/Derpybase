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
let L = null;   // {code, token, el, stop, results}

function linkable(loc){
  loc = loc || location;
  if (!/^https?:$/.test(loc.protocol || '')) return false;
  if (/[?&]link=1\b/.test(loc.search || '')) return true;
  return R.where.some(w => w.link === 'yes' && (loc.hostname || '') === w.host);
}
async function post(what, body){
  const r = await fetch('/link/' + what, {method: 'POST', headers: {'content-type': 'application/json'}, body: JSON.stringify(body || {})});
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
  const dash = st ? st.dash : [], name = id => (FBx[id] && (FBx[id].caption || FBx[id].name)) || id;
  const F = st && st.dashFocus;
  return {board: dash.map(t => t.title), tiles_on_board: dash.length,
          tiles: dash.map(t => ({title: t.title, chart: t.viz, rows: t.rows, vals: t.vals, filters: t.filters || [],
                                 layers: SL ? SL(t).map(l => (LY[l] && LY[l].name) || l) : []})),
          charts: VIZ(), filters: DICT_FILTERS().map(id => ({id, name: name(id)})),
          focus_fields: Object.keys(KA).filter(k => !NOCF.includes(k)).map(id => ({id, name: KA[id]})),
          payers: Object.entries(SRC).filter(([c]) => !['RF', 'NONE'].includes(c)).map(([, n]) => n),
          focus: F ? {field: F.attr, value: F.attr === 'payer' ? (SRC[F.value] || F.value) : F.value} : null,
          how_to_plan: window.BYOM ? BYOM.prompt().slice(0, 16000) : ''};   // keys and caps: modules/sandbox-mcp/rows/link_shape.csv (the server refuses anything else)
}
const DICT_FILTERS = () => { const FILTx = G('FILT') || {}, FBx = G('FB') || {}; return Object.keys(FILTx).filter(id => /^f_/.test(id) && FBx[id]); };   // the dictionary's own, not the board's slicers
const VIZ = () => { const r = ((window.BYOM && BYOM.rows.contract) || []).find(c => c.key === 'viz'); return r ? r.allowed.split('|') : []; };
async function tell(results){ if (L) await post('state', {code: L.code, token: L.token, state: describe(), results: results || []}); }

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
    if (!f || NOCF.includes(f)) return no(a, `“${a.field}” isn't a field the board can focus on`, {focus_fields: Object.keys(KA).filter(k => !NOCF.includes(k))});
    let v = String(a.value).trim();
    if (f === 'payer'){ const c = Object.keys(SRC).find(k => k === v || SRC[k].toLowerCase() === v.toLowerCase()); if (c) v = c; }
    const AS = G('atomSet');
    if (AS && !AS({op: 'AND', attr: f, value: v}).size) return no(a, `No member has ${KA[f]} = “${a.value}”`);
    st.dashFocus = {attr: f, value: v}; redraw(); note(`Your AI focused the board on ${KA[f]} = ${f === 'payer' ? (SRC[v] || v) : v}.`); fx('tap');
    return ok(a, {focus: {field: f, value: a.value}});
  }
  // the rest change one tile
  const i = tileOf(a.tile);
  if (i < 0) return no(a, `No tile titled “${a.tile}” is on the board`, {board: st.dash.map(t => t.title)});
  const t = st.dash[i];
  if (a.action === 'remove_tile'){ st.dash.splice(i, 1); redraw(); note(`Your AI took “${t.title}” off the board.`); fx('close'); return ok(a); }
  if (a.action === 'change_chart'){
    const viz = String(a.viz).trim().toLowerCase();
    if (!VIZ().includes(viz)) return no(a, `Studio doesn't draw “${a.viz}”`, {charts: VIZ()});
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
    const FILTx = G('FILT') || {}, FBx = G('FB') || {};
    const id = DICT_FILTERS().find(k => k === a.filter || (FBx[k] && FBx[k].name.toLowerCase() === String(a.filter).toLowerCase()));
    if (!id) return no(a, `“${a.filter}” isn't one of the dictionary's filters`, {filters: DICT_FILTERS()});
    t.filters = t.filters || []; const on = !t.filters.includes(id);
    t.filters = on ? [...t.filters, id] : t.filters.filter(x => x !== id);
    redraw(); glow(i); note(`Your AI ${on ? 'added' : 'took off'} the filter “${(FBx[id] && FBx[id].name) || id}” on “${t.title}”.`); fx('tap');
    return ok(a, {filter: id, on});
  }
  return no(a, 'This page has no such action');
}
async function loop(){
  const me = L;
  while (L === me && !me.stop){
    let a = null;
    try { a = (await post('next', {code: me.code, token: me.token})).action; }
    catch (e){ if (e.status === 404){ note('The link expired. Press Connect again for a new code.'); return end(false); } await new Promise(r => setTimeout(r, 3000)); continue; }
    if (!a || L !== me) continue;
    busy(true); status('Your AI is working…');
    let res; try { res = await run(a); } catch (e){ res = {id: a.id, action: a.action, done: false, why: e.message}; }
    try { await tell([res]); } catch (e) {}
    busy(false); status('Connected. Ask your AI for anything in your chat.');
  }
}
function busy(on){ if (L) L.el.classList.toggle('link-live', on); }
function note(t){
  if (!L) return;
  const ul = L.el.querySelector('.link-log');
  if (ul){ ul.insertAdjacentHTML('afterbegin', `<li>${esc(t)}</li>`); while (ul.children.length > 6) ul.lastChild.remove(); }
  const b = L.el.querySelector('.link-bubble');
  if (b){ b.textContent = t; b.classList.remove('is-on'); void b.offsetWidth; b.classList.add('is-on'); clearTimeout(L.bt); L.bt = setTimeout(() => b.classList.remove('is-on'), 7000); }
  L.said = [t, ...(L.said || [])].slice(0, 6);
  window.toast && L.look === 'card' && toast(t);
}
function status(t){ if (!L) return; const s = L.el.querySelector('.relay-status'); if (s) s.textContent = t; }
async function copy(text, said){ try { await navigator.clipboard.writeText(text); status(said); fx('tap'); } catch (e){ status('Select the text and copy it.'); } }

const LOOKS = () => (R.link_looks || []).slice().sort((a, b) => a.order - b.order);
function pickLook(){ let v = null; try { v = localStorage.getItem('derpy.link.look'); } catch (e) {} return LOOKS().some(l => l.id === v) ? v : ((LOOKS().find(l => l.default === 'yes') || {id: 'card'}).id); }
function setLook(id){ try { localStorage.setItem('derpy.link.look', id); } catch (e) {} if (L){ L.el.remove(); draw(id); } }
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
    el.querySelector('.link-cs').onclick = () => copy(j.setup, 'Setup copied. Paste it into your AI.');
    el.querySelector('.link-more').onclick = () => setLook('card');
  } else {
    const s1 = step('link', 'connector'), s2 = step('link', 'tell'), s3 = step('link', 'watch');
    el.className = 'relay relay-card relay-pair';
    el.innerHTML = `<div class="relay-head"><h4>Connect your own AI</h4><button type="button" class="link-less" title="Make it a small pill">Smaller</button><button type="button" class="relay-x" aria-label="Disconnect">✕</button></div>
      <p class="link-code" aria-label="Pairing code">${esc(j.code)}</p>
      <p class="relay-status" role="status" aria-live="polite">Waiting for your AI…</p><ul class="link-log" aria-label="What your AI did">${(j.said || []).map(t => `<li>${esc(t)}</li>`).join('')}</ul>
      <ol class="relay-steps">
        <li class="relay-step is-now"><span class="relay-n" aria-hidden="true">1</span><div><b>${esc(s1.title)}</b><p>${esc(s1.say)}</p><code class="link-url">${esc(j.mcp)}</code><button type="button" class="relay-link link-cu">${esc(s1.button)}</button></div></li>
        <li class="relay-step is-now"><span class="relay-n" aria-hidden="true">2</span><div><b>${esc(s2.title)}</b><p>${esc(s2.say)}</p><blockquote class="link-msg">${esc(j.msg)}</blockquote><button type="button" class="relay-link link-cm">${esc(s2.button)}</button></div></li>
        <li class="relay-step is-now"><span class="relay-n" aria-hidden="true">3</span><div><b>${esc(s3.title)}</b><p>${esc(s3.say)}</p><button type="button" class="btn link-off">${esc(s3.button)}</button></div></li>
      </ol>`;
    el.querySelector('.link-cu').onclick = () => copy(j.mcp, 'Address copied.');
    el.querySelector('.link-cm').onclick = () => copy(j.msg, 'Message copied. Paste it to your AI.');
    el.querySelector('.relay-x').onclick = () => end(true);
    el.querySelector('.link-less').onclick = () => setLook('pill');
  }
  el.querySelector('.link-off').onclick = () => end(true);
  document.body.appendChild(el); j.el = el; j.look = look;
}

async function connect(){
  if (L) return;
  let j; try { j = await post('new'); } catch (e){ window.toast && toast("Couldn't start a link: " + e.message); fx('refuse'); return; }
  const mcp = new URL(j.mcp || '/mcp', location.href).href, task = id => (R.tasks.find(t => t.id === id) || {}).lead || '';
  L = {code: j.code, token: j.token, stop: false, mcp,
       msg: String(task('link') || 'My Studio code is {code}.').replace('{code}', j.code),
       setup: String(task('link-setup') || task('link')).replace('{code}', j.code).replace('{url}', mcp)};
  draw(pickLook()); fx('open');
  try { await tell(); } catch (e) {}
  L.beat = setInterval(() => tell().catch(() => {}), 60000);   // keeps the code alive while the page is open
  loop();
}
function end(drop){
  if (!L) return; const me = L; L = null; me.stop = true; clearInterval(me.beat);
  if (drop) post('drop', {code: me.code, token: me.token}).catch(() => {});
  me.el.remove(); fx('close');
}
function offer(){
  const anchor = $('#relayoffer') || $('#aiwho'); if (!anchor || $('#linkoffer') || !linkable()) return;
  anchor.insertAdjacentHTML('afterend', '<button type="button" class="btn byom-offer" id="linkoffer" title="Let your own AI (Claude, ChatGPT…) work on this page through the sandbox connector">🔗 Connect your AI <small>it builds here</small></button>');
  $('#linkoffer').onclick = connect;
}
addEventListener('pagehide', () => { if (L && navigator.sendBeacon) try { navigator.sendBeacon('/link/drop', new Blob([JSON.stringify({code: L.code, token: L.token})], {type: 'application/json'})); } catch (e) {} });
window.LINK = {linkable, connect, end, describe, run, offer, setLook, looks: LOOKS, get code(){ return L && L.code; }, get look(){ return L && L.look; }};
})();
