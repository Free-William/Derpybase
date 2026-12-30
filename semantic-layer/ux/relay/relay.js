// SPDX-License-Identifier: Apache-2.0
// DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
//
// Relay: let a visitor's own AI chat (ChatGPT, Claude, Gemini, Copilot, any other) do a demo page's AI part, with no
// key, no install and no account of ours. The page writes the question, copies it and opens the visitor's AI in a new
// tab (typed in for them where the site takes it from the link); the visitor presses Enter there, copies the answer and
// pastes it back. The page then checks the answer exactly as it checks any model's: nothing a chat says is trusted.
//
// Everything a person reads, every AI site, both looks and where the offer shows are rows (relay/*.csv); this file only
// reads them. RELAY.ask(...) is the one entry point and returns a Promise of the pasted text.
(function(){
'use strict';
const R = window.RELAY_ROWS || {sites: [], tasks: [], looks: [], steps: [], where: []};
const SITES = R.sites.slice().sort((a, b) => +a.order - +b.order);
const LOOKS = R.looks.slice().sort((a, b) => +a.order - +b.order);
const TASK = id => R.tasks.find(t => t.id === id) || {id, expect: 'text', timeout_min: '20'};
const SITE = id => SITES.find(s => s.id === id);
const STEP = (look, key) => R.steps.find(s => s.look === look && s.key === key) || {};
const LS = 'derpybase.relay';
// esc is Studio's own (a top-level const in the main script, shared by name like FIELDS), not another copy
if (typeof esc !== 'function') throw new Error('relay.js needs the page\'s esc()');
const fill = (s, site) => String(s || '').replace(/\{site\}/g, site ? site.name : 'your AI');
const fx = n => { try { window.FEEL && FEEL.play(n); } catch (e) {} };
const $ = s => document.querySelector(s);

function prefs(){ let p = {}; try { p = JSON.parse(localStorage.getItem(LS) || '{}'); } catch (e) {} return {look: (LOOKS.find(l => l.id === p.look) || LOOKS.find(l => l.default === 'yes') || LOOKS[0] || {}).id, site: SITE(p.site) ? p.site : ''}; }
function setPrefs(c){ const p = Object.assign(prefs(), c); localStorage.setItem(LS, JSON.stringify(p)); return p; }

// the text the visitor carries over: a friendly opening, the page's own instructions, their words, how to answer
function compose(task, system, user){
  const t = TASK(task);
  return [t.lead, system, user ? 'My question: ' + user : '', t.tail].filter(Boolean).join('\n\n');
}
// where the offer shows: the demo sites (relay/where.csv), or any page opened with ?relay=1
function offered(loc){
  loc = loc || location;
  if (/[?&]relay=1\b/.test(loc.search || '')) return true;
  return R.where.some(w => w.offer === 'yes' && (loc.hostname || '') === w.host);
}
function linkFor(site, text){
  if (!site || !site.open_url) return '';
  if (site.prefill_url && text.length <= +site.prefill_max) return site.prefill_url.replace('{q}', encodeURIComponent(text));
  return site.open_url;
}
// copy without asking for any permission: the async clipboard when the page may, a hidden text box otherwise
async function copy(text){
  try { if (navigator.clipboard && window.isSecureContext){ await navigator.clipboard.writeText(text); return true; } } catch (e) {}
  const ta = document.createElement('textarea'); ta.value = text; ta.setAttribute('readonly', ''); ta.style.cssText = 'position:fixed;left:-9999px;top:0';
  document.body.appendChild(ta); ta.select(); let ok = false; try { ok = document.execCommand('copy'); } catch (e) {} ta.remove(); return ok;
}

// ---------------------------------------------------------------- one relay at a time
let cur = null;   // {task, text, accept, resolve, reject, look, site, el, stage}

function ask(o){
  if (cur) cur.reject(Object.assign(new Error('replaced by a new question'), {stopped: true}));
  return new Promise((resolve, reject) => {
    const p = prefs();
    cur = {task: o.task, text: compose(o.task, o.system || '', o.user || ''), accept: o.accept || (() => ({ok: true})), resolve, reject,
           look: o.look || p.look, site: SITE(p.site) || null, title: o.title || 'Ask your own AI', stage: 'pick'};
    const stop = () => finish(null, 'stopped');
    if (o.signal){ if (o.signal.aborted) return stop(); o.signal.addEventListener('abort', stop, {once: true}); cur.unhook = () => o.signal.removeEventListener('abort', stop); }
    draw(); fx('open');
  });
}
function finish(text, why){
  const c = cur; if (!c) return;
  cur = null; c.unhook && c.unhook(); document.removeEventListener('paste', onPaste, true); window.removeEventListener('focus', onBack);
  const el = c.el;
  if (text != null){
    el && el.classList.add('relay-done'); el && (el.querySelector('.relay-status').textContent = TASK(c.task).ok_say || fill(STEP(c.look, 'done').title, c.site));
    fx('done'); setTimeout(() => el && el.remove(), matchMedia('(prefers-reduced-motion: reduce)').matches ? 0 : 700);
    c.resolve(text);
  } else {
    el && el.remove(); fx('close');
    c.reject(Object.assign(new Error(why === 'stopped' ? 'stopped' : why), {stopped: true}));
  }
}
// a pasted answer: checked by the page's own accept() before anything is built
function offer(text){
  if (!cur || !String(text || '').trim()) return;
  const v = cur.accept(String(text));
  if (v && v.ok) return finish(String(text));
  const s = cur.el && cur.el.querySelector('.relay-status');
  if (s){ s.textContent = (v && v.say) || TASK(cur.task).bad_say || "That doesn't look like the answer yet."; s.className = 'relay-status bad'; }
  cur.el && cur.el.classList.remove('relay-shake'); void (cur.el && cur.el.offsetWidth); cur.el && cur.el.classList.add('relay-shake');
  fx('refuse');
}
function onPaste(e){
  if (!cur || cur.stage === 'pick') return;
  const t = e.target, mine = cur.el && cur.el.contains(t);
  if (!mine && t && (t.isContentEditable || /^(INPUT|TEXTAREA|SELECT)$/.test(t.tagName))) return;   // their paste into another box is theirs
  const text = (e.clipboardData || window.clipboardData).getData('text');
  if (!text) return;
  e.preventDefault(); const box = cur.el.querySelector('textarea'); if (box) box.value = text; offer(text);
}
function onBack(){ if (!cur || cur.stage === 'pick' || !cur.el) return; cur.el.classList.add('relay-back'); const b = cur.el.querySelector('.relay-paste'); b && b.focus({preventScroll: true}); setTimeout(() => cur && cur.el && cur.el.classList.remove('relay-back'), 1600); }
async function readClip(){
  try { const t = await navigator.clipboard.readText(); if (t) return offer(t); } catch (e) {}
  const s = cur && cur.el.querySelector('.relay-status'); if (s){ s.textContent = 'Your browser kept the clipboard private. Click in the box and press Ctrl+V (Cmd+V on a Mac), or press and hold, then Paste.'; s.className = 'relay-status'; }
  const box = cur && cur.el.querySelector('textarea'); box && box.focus();
}
async function go(site){
  if (!cur) return;
  cur.site = site; setPrefs({site: site.id});
  // the copy starts while this tab still has focus, and the new tab opens inside the press, so no pop-up blocker stops it
  const url = linkFor(site, cur.text), copying = copy(cur.text);
  if (url) window.open(url, '_blank', 'noopener');
  const copied = await copying;
  cur.copied = copied; cur.typed = !!(url && url !== site.open_url);
  stage('ask'); fx('snap');
  document.addEventListener('paste', onPaste, true); window.addEventListener('focus', onBack);
}
function stage(s){ if (!cur) return; cur.stage = s; draw(); }

// ---------------------------------------------------------------- look 1: three steps in a panel on the right
function card(c){
  const step = (key, n, body) => { const r = STEP('card', key), done = key === 'pick' && c.stage !== 'pick', now = c.stage === 'pick' ? key === 'pick' : key !== 'pick';
    return `<li class="relay-step ${done ? 'is-done' : ''} ${now ? 'is-now' : ''}" data-step="${key}"><span class="relay-n" aria-hidden="true">${done ? '✓' : n}</span><div><b>${esc(fill(r.title, c.site))}</b><p>${esc(fill(r.say, c.site))}</p>${body || ''}</div></li>`; };
  const sites = SITES.map(s => `<button type="button" class="relay-site ${c.site && c.site.id === s.id ? 'is-mine' : ''}" data-site="${esc(s.id)}" title="${esc(s.about)}"><span class="relay-mark" aria-hidden="true">${esc(s.mark)}</span>${esc(s.name)}${s.account ? `<small>${esc(s.account)}</small>` : ''}</button>`).join('');
  const said = c.stage === 'pick' ? '' : `<p class="relay-said">${c.typed ? `Your question is typed in for you in ${esc(c.site.name)}, and copied too.` : c.copied ? 'Your question is copied.' : 'Copy the question below, then paste it there.'}</p>`;
  return `<div class="relay-head"><h4>${esc(c.title)}</h4><button type="button" class="relay-x" aria-label="Stop and close">✕</button></div>
    <ol class="relay-steps">
      ${step('pick', 1, c.stage === 'pick' ? `<div class="relay-sites">${sites}</div>` : `<button type="button" class="relay-link relay-change">Use a different AI</button>`)}
      ${step('ask', 2, c.stage === 'pick' ? '' : said + `<button type="button" class="relay-link relay-again">${esc(STEP('card', 'ask').button)}</button>`)}
      ${step('back', 3, c.stage === 'pick' ? '' : `<textarea class="relay-in" rows="4" placeholder="Paste your AI's answer here" aria-label="Your AI's answer"></textarea><div class="relay-row"><button type="button" class="relay-paste btn tiger">${esc(STEP('card', 'back').button)}</button></div>`)}
    </ol>
    <p class="relay-status" role="status" aria-live="polite"></p>
    <details class="relay-what"><summary>What you'll be pasting</summary><p>Your words, and the names and meanings of the fields Studio would use. No data rows. Your AI's answer only proposes; Studio checks every part and computes every number itself.</p><pre>${esc(c.text)}</pre></details>`;
}
// ---------------------------------------------------------------- look 2: one pill in the corner
function baton(c){
  const site = c.site || SITES[0], r = STEP('baton', c.stage === 'pick' ? 'go' : 'wait');
  if (c.stage === 'pick'){
    const menu = SITES.map(s => `<button type="button" role="menuitem" class="relay-site" data-site="${esc(s.id)}" title="${esc(s.about)}"><span class="relay-mark" aria-hidden="true">${esc(s.mark)}</span>${esc(s.name)}</button>`).join('');
    return `<button type="button" class="relay-go btn tiger" data-site="${esc(site.id)}" title="${esc(fill(r.say, site))}"><span class="relay-mark" aria-hidden="true">${esc(site.mark)}</span>${esc(fill(r.title, site))}</button>
      <button type="button" class="relay-more" aria-haspopup="menu" aria-expanded="false" aria-label="Choose another AI">▾</button>
      <div class="relay-menu" role="menu" hidden>${menu}</div><button type="button" class="relay-x" aria-label="Stop">✕</button><p class="relay-status" role="status" aria-live="polite"></p>`;
  }
  return `<span class="relay-ring" aria-hidden="true"></span><span class="relay-wait"><b>${esc(fill(r.title, site))}</b><small>${esc(fill(r.say, site))}</small></span>
    <button type="button" class="relay-paste btn tiger">${esc(r.button)}</button><button type="button" class="relay-x" aria-label="Stop">✕</button>
    <textarea class="relay-in relay-hidden" aria-label="Your AI's answer" rows="1"></textarea><p class="relay-status" role="status" aria-live="polite"></p>`;
}
function draw(){
  const c = cur; if (!c) return;
  let el = c.el;
  if (!el){ el = c.el = document.createElement('section'); el.setAttribute('role', 'dialog'); el.setAttribute('aria-label', c.title); document.body.appendChild(el); }
  el.className = 'relay relay-' + c.look + ' at-' + c.stage;
  el.innerHTML = c.look === 'baton' ? baton(c) : card(c);
  el.querySelectorAll('[data-site]').forEach(b => b.onclick = () => go(SITE(b.dataset.site)));
  el.querySelectorAll('.relay-x').forEach(b => b.onclick = () => finish(null, 'stopped'));
  const more = el.querySelector('.relay-more'); if (more) more.onclick = () => { const m = el.querySelector('.relay-menu'); m.hidden = !m.hidden; more.setAttribute('aria-expanded', String(!m.hidden)); fx(m.hidden ? 'close' : 'open'); };
  const ch = el.querySelector('.relay-change'); if (ch) ch.onclick = () => stage('pick');
  const ag = el.querySelector('.relay-again'); if (ag) ag.onclick = async () => { const ok = await copy(c.text); const s = el.querySelector('.relay-status'); s.textContent = ok ? 'Copied again.' : 'Select the text under "What you\'ll be pasting" and copy it.'; s.className = 'relay-status'; fx('tap'); };
  const ps = el.querySelector('.relay-paste'); if (ps) ps.onclick = readClip;
  const box = el.querySelector('textarea.relay-in');
  if (box){ let tm; box.addEventListener('input', () => { clearTimeout(tm); tm = setTimeout(() => offer(box.value), 350); }); }
  const first = el.querySelector(c.stage === 'pick' ? '[data-site]' : '.relay-paste'); first && first.focus({preventScroll: true});
}
document.addEventListener('keydown', e => { if (e.key === 'Escape' && cur && cur.el && cur.el.contains(document.activeElement)){ e.stopPropagation(); finish(null, 'stopped'); } }, true);

window.RELAY = {rows: R, sites: SITES, looks: LOOKS, task: TASK, ask, compose, offered, linkFor, prefs, setPrefs, offer, get open(){ return !!cur; }, limit: id => (+TASK(id).timeout_min || 20) * 60000};
})();
