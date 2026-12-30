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
const R = window.RELAY_ROWS || {steps: [], tasks: [], where: []};
const STEP = key => R.steps.find(s => s.look === 'link' && s.key === key) || {};
const TASK = R.tasks.find(t => t.id === 'link') || {};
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
// what the AI reads with studio_look: never data rows, only what the ask box would tell any model
function describe(){
  const board = (typeof state !== 'undefined' ? state.dash : []).map(t => t.title);
  return {studio: 'DERPYBase Studio, Dashboard tab', board, tiles_on_board: board.length,
          how_to_plan: window.BYOM ? BYOM.prompt() : '', note: 'Numbers are computed by Studio; your plan only chooses fields and charts. Every tile goes through the gates listed in how_to_plan.'};
}
async function tell(results){ if (L) await post('state', {code: L.code, token: L.token, state: describe(), results: results || []}); }

async function run(a){
  const who = 'your own AI (through the sandbox connector)';
  if (a.action === 'plan'){ note(`Your AI sent a plan: “${String((a.plan || {}).title || 'untitled').slice(0, 80)}”. Building it…`); const r = await BYOM.build(a.plan, a.ask, who); return Object.assign({id: a.id, action: 'plan'}, r); }
  if (a.action === 'remove_tile'){
    const i = state.dash.findIndex(t => t.title === a.tile);
    if (i < 0) return {id: a.id, action: a.action, done: false, why: `No tile titled “${a.tile}” is on the board`, board: state.dash.map(t => t.title)};
    state.dash.splice(i, 1); const n = $('#dashn'); n && (n.textContent = state.dash.length); window.renderDash && renderDash(); note(`Your AI took “${a.tile}” off the board.`); fx('close');
    return {id: a.id, action: a.action, done: true};
  }
  if (a.action === 'clear_board'){ state.dash.length = 0; const n = $('#dashn'); n && (n.textContent = 0); window.renderDash && renderDash(); note('Your AI cleared the board.'); fx('clear'); return {id: a.id, action: a.action, done: true}; }
  if (a.action === 'say'){ note('Your AI says: ' + String(a.text).slice(0, 280)); fx('note'); return {id: a.id, action: a.action, done: true}; }
  return {id: a.id, action: a.action, done: false, why: 'This page has no such action'};
}
async function loop(){
  const me = L;
  while (L === me && !me.stop){
    let a = null;
    try { a = (await post('next', {code: me.code, token: me.token})).action; }
    catch (e){ if (e.status === 404){ note('The link expired. Press Connect again for a new code.'); return end(false); } await new Promise(r => setTimeout(r, 3000)); continue; }
    if (!a || L !== me) continue;
    me.el.classList.add('link-live'); status('Your AI is working…');
    let res; try { res = await run(a); } catch (e){ res = {id: a.id, action: a.action, done: false, why: e.message}; }
    try { await tell([res]); } catch (e) {}
    status('Connected. Ask your AI for anything in your chat.');
  }
}
function note(t){ if (!L) return; const ul = L.el.querySelector('.link-log'); ul.insertAdjacentHTML('afterbegin', `<li>${esc(t)}</li>`); while (ul.children.length > 6) ul.lastChild.remove(); window.toast && toast(t); }
function status(t){ if (L) L.el.querySelector('.relay-status').textContent = t; }
async function copy(text, said){ try { await navigator.clipboard.writeText(text); status(said); fx('tap'); } catch (e){ status('Select the text and copy it.'); } }

async function connect(){
  if (L) return;
  let j; try { j = await post('new'); } catch (e){ window.toast && toast("Couldn't start a link: " + e.message); fx('refuse'); return; }
  const mcp = new URL(j.mcp || '/mcp', location.href).href, msg = String(TASK.lead || 'My Studio code is {code}.').replace('{code}', j.code);
  const el = document.createElement('section'); el.className = 'relay relay-card relay-pair'; el.setAttribute('role', 'dialog'); el.setAttribute('aria-label', 'Connect your own AI');
  const s1 = STEP('connector'), s2 = STEP('tell'), s3 = STEP('watch');
  el.innerHTML = `<div class="relay-head"><h4>Connect your own AI</h4><button type="button" class="relay-x" aria-label="Disconnect">✕</button></div>
    <p class="link-code" aria-label="Pairing code">${esc(j.code)}</p>
    <p class="relay-status" role="status" aria-live="polite">Waiting for your AI…</p><ul class="link-log" aria-label="What your AI did"></ul>
    <ol class="relay-steps">
      <li class="relay-step is-now"><span class="relay-n" aria-hidden="true">1</span><div><b>${esc(s1.title)}</b><p>${esc(s1.say)}</p><code class="link-url">${esc(mcp)}</code><button type="button" class="relay-link link-cu">${esc(s1.button)}</button></div></li>
      <li class="relay-step is-now"><span class="relay-n" aria-hidden="true">2</span><div><b>${esc(s2.title)}</b><p>${esc(s2.say)}</p><blockquote class="link-msg">${esc(msg)}</blockquote><button type="button" class="relay-link link-cm">${esc(s2.button)}</button></div></li>
      <li class="relay-step is-now"><span class="relay-n" aria-hidden="true">3</span><div><b>${esc(s3.title)}</b><p>${esc(s3.say)}</p><button type="button" class="btn link-off">${esc(s3.button)}</button></div></li>
    </ol>`;
  document.body.appendChild(el);
  L = {code: j.code, token: j.token, el, stop: false};
  el.querySelector('.link-cu').onclick = () => copy(mcp, 'Address copied.');
  el.querySelector('.link-cm').onclick = () => copy(msg, 'Message copied. Paste it to your AI.');
  el.querySelector('.link-off').onclick = () => end(true);
  el.querySelector('.relay-x').onclick = () => end(true);
  fx('open');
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
window.LINK = {linkable, connect, end, describe, run, offer, get code(){ return L && L.code; }};
})();
