// SPDX-License-Identifier: Apache-2.0
// DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
//
// Relay: let a visitor's own AI chat (ChatGPT, Claude, Gemini, Copilot, any other) do a demo page's AI part, with no
// key, no install and no account of ours. The page writes the question, copies it and opens the visitor's AI in a new
// tab (typed in for them where the site takes it from the link); the visitor presses Enter there, copies the answer and
// pastes it back. The page then checks the answer exactly as it checks any model's: nothing a chat says is trusted.
//
// Everything a person reads, every AI site, both looks, every diagnostic message and where the offer shows are rows
// (relay/*.csv); this file only reads them. RELAY.ask(...) is the one entry point and returns a Promise of the pasted text.
(function(){
'use strict';
const R = window.RELAY_ROWS || {sites: [], tasks: [], looks: [], steps: [], where: [], messages: []};
const SITES = R.sites.slice().sort((a, b) => +a.order - +b.order);
const LOOKS = R.looks.slice().sort((a, b) => +a.order - +b.order);
const TASK = id => R.tasks.find(t => t.id === id) || {id, expect: 'text', timeout_min: '20'};
const SITE = id => SITES.find(s => s.id === id);
const STEP = (look, key) => R.steps.find(s => s.look === look && s.key === key) || {};
const MSG_MAP = Object.fromEntries((R.messages || []).map(m => [m.id, m.say]));
const MSG = (id, site, fallback) => fill(MSG_MAP[id] || fallback || '', site);
const LS = 'derpybase.relay';
const MAX_PASTE = 262144;
// esc is Studio's own (a top-level const in the main script, shared by name like FIELDS), not another copy
if (typeof esc !== 'function') throw new Error('relay.js needs the page\'s esc()');
const fill = (s, site) => String(s || '').replace(/\{site\}/g, site ? site.name : 'your AI');
const fx = n => { try { window.FEEL && FEEL.play(n); } catch (e) {} };
const safeHttps = u => /^https:\/\/[^\s]+$/i.test(String(u || '').trim()) ? String(u).trim() : '';

// In-memory fallback so sandboxed iframes / strict-storage browsers never throw SecurityError
let memPrefs = {};
function prefs(){
  let p = {};
  try { p = JSON.parse(localStorage.getItem(LS) || '{}'); } catch (e) { p = memPrefs; }
  return {look: (LOOKS.find(l => l.id === p.look) || LOOKS.find(l => l.default === 'yes') || LOOKS[0] || {}).id, site: SITE(p.site) ? p.site : ''};
}
function setPrefs(c){
  const p = Object.assign(prefs(), c);
  memPrefs = p;
  try { localStorage.setItem(LS, JSON.stringify(p)); } catch (e) {}
  return p;
}

// the text the visitor carries over: a friendly opening, the page's own instructions, their words, how to answer
function compose(task, system, user){
  const t = TASK(task);
  return [t.lead, system, user ? 'My question: ' + user : '', t.tail].filter(Boolean).join('\n\n');
}
// where the offer shows: the demo sites (relay/where.csv), or any page opened with ?relay=1
function offered(loc){
  loc = loc || location;
  if (/[?&]relay=1\b/.test(loc.search || '')) return true;
  const host = String(loc.hostname || '').toLowerCase();
  return R.where.some(w => w.offer === 'yes' && host === String(w.host || '').toLowerCase());
}
// Runtime https-only guard + encoded URL length bound (prevents HTTP 414 on Unicode/punctuation expansion)
function linkFor(site, text){
  if (!site) return '';
  const openUrl = safeHttps(site.open_url);
  if (!openUrl) return '';
  const prefill = safeHttps(site.prefill_url), max = +site.prefill_max || 0;
  if (prefill && prefill.includes('{q}') && max > 0){
    const raw = String(text || ''), enc = encodeURIComponent(raw);
    if (raw.length <= max && enc.length <= max) return prefill.replace('{q}', () => enc);
  }
  return openUrl;
}
// copy without asking for any permission: the async clipboard when the page may, a hidden text box otherwise
async function copy(text){
  try { if (navigator.clipboard && window.isSecureContext){ await navigator.clipboard.writeText(text); return true; } } catch (e) {}
  const ta = document.createElement('textarea'); ta.value = text; ta.setAttribute('readonly', ''); ta.style.cssText = 'position:fixed;left:-9999px;top:0';
  document.body.appendChild(ta); ta.select(); let ok = false; try { ok = document.execCommand('copy'); } catch (e) {} ta.remove(); return ok;
}

// Self-paste detection: catches the #1 first-time mistake (pasting Studio's own outgoing prompt back instead of the AI reply)
function isSelfPaste(raw, expectedPrompt){
  const a = String(raw || '').replace(/\r\n/g, '\n').trim();
  const b = String(expectedPrompt || '').replace(/\r\n/g, '\n').trim();
  if (!a || !b) return false;
  if (a === b) return true;
  if (b.length >= 80 && (a.includes(b) || (a.length >= 80 && b.includes(a)))) return true;
  // Also catch prompt pasted with minor whitespace edits (e.g. mobile copy trimming lead/tail)
  const lead = b.slice(0, 60), tail = b.slice(-60);
  return b.length >= 160 && a.includes(lead) && a.includes(tail);
}

// ---------------------------------------------------------------- one relay at a time
let cur = null;   // {task, text, accept, resolve, reject, look, site, el, stage, opener, copied, typed, url, showBox}

function ask(o){
  if (cur) finish(null, 'replaced by a new question');
  return new Promise((resolve, reject) => {
    const p = prefs();
    const wantLook = (LOOKS.find(l => l.id === o.look) || {}).id || p.look;
    cur = {task: o.task, text: compose(o.task, o.system || '', o.user || ''), accept: o.accept || (() => ({ok: true})), resolve, reject,
           look: wantLook, site: SITE(p.site) || null, title: o.title || MSG('default_title', null, 'Ask your own AI'),
           stage: 'pick', opener: document.activeElement, showBox: false};
    const stop = () => finish(null, 'stopped');
    if (o.signal){ if (o.signal.aborted) return stop(); o.signal.addEventListener('abort', stop, {once: true}); cur.unhook = () => o.signal.removeEventListener('abort', stop); }
    draw(); fx('open');
  });
}
function finish(text, why){
  const c = cur; if (!c) return;
  cur = null; c.unhook && c.unhook();
  document.removeEventListener('paste', onPaste, true);
  window.removeEventListener('focus', onBack);
  document.removeEventListener('pointerdown', onOutside, true);
  const el = c.el;
  const restoreFocus = () => { try { if (c.opener && typeof c.opener.focus === 'function' && document.body.contains(c.opener)) c.opener.focus({preventScroll: true}); } catch (e) {} };
  if (text != null){
    el && el.classList.add('relay-done');
    const st = el && el.querySelector('.relay-status');
    if (st) st.textContent = TASK(c.task).ok_say || fill(STEP(c.look, 'done').title || 'Got it.', c.site);
    fx('done');
    setTimeout(() => { el && el.remove(); restoreFocus(); }, matchMedia('(prefers-reduced-motion: reduce)').matches ? 0 : 700);
    c.resolve(text);
  } else {
    el && el.remove(); fx('close'); restoreFocus();
    c.reject(Object.assign(new Error(why === 'stopped' ? 'stopped' : why), {stopped: true}));
  }
}
function showBad(msg){
  if (!cur || !cur.el) return;
  const s = cur.el.querySelector('.relay-status');
  if (s){ s.textContent = msg; s.className = 'relay-status bad'; }
  cur.el.classList.remove('relay-shake'); void cur.el.offsetWidth; cur.el.classList.add('relay-shake');
  fx('refuse');
}
// a pasted answer: checked for size & self-paste, then by the page's own accept() before anything is built
function offer(text){
  if (!cur) return;
  const raw = String(text || '');
  if (!raw.trim()) return;
  if (raw.length > MAX_PASTE) return showBad(MSG('too_big', cur.site, "That paste is too large to be a dashboard plan."));
  if (isSelfPaste(raw, cur.text)) return showBad(MSG('self_paste', cur.site, "That's the question you copied for your AI, not its answer."));
  const v = cur.accept(raw, {task: cur.task, text: cur.text, site: cur.site, msg: id => MSG(id, cur.site)});
  if (v && v.ok) return finish(String(text));
  const say = (v && v.say) ? fill(v.say, cur.site) : (TASK(cur.task).bad_say || MSG('bad_default', cur.site, "That doesn't look like the answer yet."));
  showBad(say);
}
function onPaste(e){
  if (!cur || cur.stage === 'pick') return;
  const t = e.target, mine = cur.el && cur.el.contains(t);
  if (!mine && t && (t.isContentEditable || /^(INPUT|TEXTAREA|SELECT)$/.test(t.tagName))) return;   // their paste into another box is theirs
  const text = (e.clipboardData || window.clipboardData).getData('text');
  if (!text) return;
  e.preventDefault(); const box = cur.el.querySelector('textarea'); if (box) box.value = text; offer(text);
}
function onBack(){
  if (!cur || cur.stage === 'pick' || !cur.el) return;
  cur.el.classList.add('relay-back');
  const b = cur.el.querySelector('.relay-paste'); b && b.focus({preventScroll: true});
  setTimeout(() => cur && cur.el && cur.el.classList.remove('relay-back'), 1600);
}
function onOutside(e){
  if (!cur || !cur.el) return;
  const m = cur.el.querySelector('.relay-menu'), more = cur.el.querySelector('.relay-more');
  if (m && !m.hidden && !m.contains(e.target) && (!more || !more.contains(e.target))){
    m.hidden = true; more && more.setAttribute('aria-expanded', 'false');
  }
}
async function readClip(){
  try {
    if (navigator.clipboard && navigator.clipboard.readText){
      const t = await navigator.clipboard.readText();
      if (t){ const box = cur && cur.el && cur.el.querySelector('textarea'); if (box) box.value = t; return offer(t); }
    }
  } catch (e) {}
  if (!cur || !cur.el) return;
  // In baton look, reveal the paste textarea so mobile / Firefox / Safari / sandboxed-iframe visitors actually have a box to paste into!
  const box = cur.el.querySelector('textarea.relay-in');
  if (box && box.classList.contains('relay-hidden')){
    cur.showBox = true;
    box.classList.remove('relay-hidden');
    box.removeAttribute('tabindex');
    box.removeAttribute('aria-hidden');
    box.setAttribute('placeholder', MSG('paste_placeholder', cur.site, "Paste your AI's answer here"));
    box.setAttribute('rows', '3');
  }
  const s = cur.el.querySelector('.relay-status');
  if (s){ s.textContent = MSG('clip_private', cur.site, 'Your browser kept the clipboard private. Click in the box below and press Ctrl+V (Cmd+V on a Mac), or press and hold, then Paste.'); s.className = 'relay-status'; }
  box && box.focus();
}
async function go(site){
  if (!cur || !site) return;
  cur.site = site; setPrefs({site: site.id});
  // the copy starts while this tab still has focus, and the new tab opens inside the press, so no pop-up blocker stops it
  const url = linkFor(site, cur.text), copying = copy(cur.text);
  if (url) window.open(url, '_blank', 'noopener');
  const copied = await copying;
  if (!cur) return;
  cur.url = url; cur.copied = copied; cur.typed = !!(url && url !== safeHttps(site.open_url));
  stage('ask'); fx('snap');
  document.addEventListener('paste', onPaste, true);
  window.addEventListener('focus', onBack);
}
function stage(s){
  if (!cur) return;
  cur.stage = s;
  if (s === 'pick'){
    document.removeEventListener('paste', onPaste, true);
    window.removeEventListener('focus', onBack);
    cur.showBox = false;
  }
  draw();
}
function switchLook(nextLook){
  if (!cur || !LOOKS.some(l => l.id === nextLook)) return;
  cur.look = nextLook; setPrefs({look: nextLook}); draw(); fx('toggle');
}

// ---------------------------------------------------------------- look 1: three steps in a panel on the right
function card(c){
  const askKey = c.site && !safeHttps(c.site.open_url) ? 'ask_local' : 'ask';
  const step = (key, n, body) => {
    const r = STEP('card', key === 'ask' ? askKey : key);
    const done = key === 'pick' && c.stage !== 'pick';
    // Only ONE active pulsing step at a time: step 1 while picking, step 3 while waiting for the pasted answer
    const now = c.stage === 'pick' ? key === 'pick' : key === 'back';
    const ready = c.stage !== 'pick' && key === 'ask';
    return `<li class="relay-step ${done ? 'is-done' : ''} ${now ? 'is-now' : ''} ${ready ? 'is-ready' : ''}" data-step="${key}"><span class="relay-n" aria-hidden="true">${done ? '✓' : n}</span><div><b>${esc(fill(r.title, c.site))}</b><p>${esc(fill(r.say, c.site))}</p>${body || ''}</div></li>`;
  };
  const sites = SITES.map(s => `<button type="button" class="relay-site ${c.site && c.site.id === s.id ? 'is-mine' : ''}" data-site="${esc(s.id)}" title="${esc(s.about)}"><span class="relay-mark" aria-hidden="true">${esc(s.mark)}</span>${esc(s.name)}${s.account ? `<small>${esc(s.account)}</small>` : ''}</button>`).join('');
  const hasUrl = !!(c.site && safeHttps(c.site.open_url));
  const said = c.stage === 'pick' ? '' : `<p class="relay-said ${c.copied || c.typed ? '' : 'is-warn'}">${esc(c.typed ? MSG(c.copied ? 'said_typed' : 'said_typed_only', c.site) : c.copied ? MSG(hasUrl ? 'said_copied' : 'said_notab', c.site) : MSG('said_copy_fail', c.site))}</p>`;
  const reopen = c.stage !== 'pick' && c.url ? ` <a class="relay-link relay-reopen" href="${esc(c.url)}" target="_blank" rel="noopener">${esc(MSG('reopen_site', c.site, 'Open ' + c.site.name + ' again ↗'))}</a>` : '';
  const openWhat = c.stage !== 'pick' && !c.copied && !c.typed ? ' open' : '';
  return `<div class="relay-head"><h4>${esc(c.title)}</h4><div class="relay-hacts"><button type="button" class="relay-link relay-switch" data-look="baton">${esc(MSG('switch_baton', c.site, 'Compact pill'))}</button><button type="button" class="relay-x" aria-label="Stop and close">✕</button></div></div>
    <ol class="relay-steps">
      ${step('pick', 1, c.stage === 'pick' ? `<div class="relay-sites">${sites}</div>` : `<button type="button" class="relay-link relay-change">${esc(MSG('change_ai', c.site, 'Use a different AI'))}</button>`)}
      ${step('ask', 2, c.stage === 'pick' ? '' : said + `<div class="relay-actions"><button type="button" class="relay-link relay-again">${esc(STEP('card', 'ask').button)}</button>${reopen}</div>`)}
      ${step('back', 3, c.stage === 'pick' ? '' : `<textarea class="relay-in" rows="4" placeholder="${esc(MSG('paste_placeholder', c.site, "Paste your AI's answer here"))}" aria-label="${esc(MSG('paste_label', c.site, "Your AI's answer"))}"></textarea><div class="relay-row"><button type="button" class="relay-paste btn tiger">${esc(STEP('card', 'back').button)}</button></div>`)}
    </ol>
    <p class="relay-status" role="status" aria-live="polite"></p>
    <details class="relay-what"${openWhat}><summary>${esc(MSG('what_summary', c.site, "What you'll be pasting"))}</summary><p>${esc(MSG('what_about', c.site))}</p><pre>${esc(c.text)}</pre></details>`;
}
// ---------------------------------------------------------------- look 2: one pill in the corner
function baton(c){
  const site = c.site || SITES[0];
  const goKey = site && !safeHttps(site.open_url) ? 'go_local' : 'go';
  const r = STEP('baton', c.stage === 'pick' ? goKey : 'wait');
  if (c.stage === 'pick'){
    const menu = SITES.map(s => `<button type="button" role="menuitem" class="relay-site" data-site="${esc(s.id)}" title="${esc(s.about)}"><span class="relay-mark" aria-hidden="true">${esc(s.mark)}</span>${esc(s.name)}</button>`).join('');
    return `<button type="button" class="relay-go btn tiger" data-site="${esc(site.id)}" title="${esc(fill(r.say, site))}"><span class="relay-mark" aria-hidden="true">${esc(site.mark)}</span>${esc(fill(r.title, site))}</button>
      <button type="button" class="relay-more" aria-haspopup="menu" aria-expanded="false" aria-label="Choose another AI">▾</button>
      <div class="relay-menu" role="menu" hidden>${menu}</div><button type="button" class="relay-link relay-switch" data-look="card">${esc(MSG('switch_card', site, 'Steps'))}</button><button type="button" class="relay-x" aria-label="Stop">✕</button><p class="relay-status" role="status" aria-live="polite"></p>`;
  }
  const taCls = c.showBox ? 'relay-in' : 'relay-in relay-hidden';
  const taExtra = c.showBox ? `placeholder="${esc(MSG('paste_placeholder', site, "Paste your AI's answer here"))}" rows="3"` : 'tabindex="-1" aria-hidden="true" rows="1"';
  return `<span class="relay-ring" aria-hidden="true"></span><span class="relay-wait"><b>${esc(fill(r.title, site))}</b><small>${esc(fill(r.say, site))}</small></span>
    <button type="button" class="relay-paste btn tiger">${esc(r.button)}</button><button type="button" class="relay-link relay-switch" data-look="card">${esc(MSG('switch_card', site, 'Steps'))}</button><button type="button" class="relay-x" aria-label="Stop">✕</button>
    <textarea class="${taCls}" aria-label="${esc(MSG('paste_label', site, "Your AI's answer"))}" ${taExtra}></textarea><p class="relay-status" role="status" aria-live="polite"></p>`;
}
function draw(){
  const c = cur; if (!c) return;
  let el = c.el;
  if (!el){
    el = c.el = document.createElement('section');
    el.setAttribute('role', 'dialog');
    el.setAttribute('aria-modal', 'false');
    el.setAttribute('aria-label', c.title);
    document.body.appendChild(el);
    document.addEventListener('pointerdown', onOutside, true);
  }
  el.className = 'relay relay-' + c.look + ' at-' + c.stage;
  el.innerHTML = c.look === 'baton' ? baton(c) : card(c);
  el.querySelectorAll('[data-site]').forEach(b => b.onclick = () => go(SITE(b.dataset.site)));
  el.querySelectorAll('.relay-x').forEach(b => b.onclick = () => finish(null, 'stopped'));
  el.querySelectorAll('.relay-switch').forEach(b => b.onclick = () => switchLook(b.dataset.look));
  const more = el.querySelector('.relay-more');
  if (more) more.onclick = () => {
    const m = el.querySelector('.relay-menu');
    m.hidden = !m.hidden;
    more.setAttribute('aria-expanded', String(!m.hidden));
    fx(m.hidden ? 'close' : 'open');
    if (!m.hidden){ const it = m.querySelector('[role=menuitem]'); it && it.focus({preventScroll: true}); }
  };
  const menu = el.querySelector('.relay-menu');
  if (menu) menu.addEventListener('keydown', e => {
    const items = Array.from(menu.querySelectorAll('[role=menuitem]'));
    const idx = items.indexOf(document.activeElement);
    if (e.key === 'ArrowDown' && items.length){ e.preventDefault(); items[(idx + 1 + items.length) % items.length].focus(); }
    else if (e.key === 'ArrowUp' && items.length){ e.preventDefault(); items[(idx - 1 + items.length) % items.length].focus(); }
  });
  const ch = el.querySelector('.relay-change'); if (ch) ch.onclick = () => stage('pick');
  const ag = el.querySelector('.relay-again'); if (ag) ag.onclick = async () => {
    const ok = await copy(c.text);
    const s = el.querySelector('.relay-status');
    s.textContent = ok ? MSG('copied_again', c.site, 'Copied again.') : MSG('copy_again_fail', c.site, 'Select the text under "What you\'ll be pasting" and copy it.');
    s.className = 'relay-status';
    if (!ok){ const d = el.querySelector('details.relay-what'); d && d.setAttribute('open', ''); }
    fx('tap');
  };
  const ps = el.querySelector('.relay-paste'); if (ps) ps.onclick = readClip;
  const box = el.querySelector('textarea.relay-in');
  if (box){ let tm; box.addEventListener('input', () => { clearTimeout(tm); tm = setTimeout(() => offer(box.value), 350); }); }
  const first = el.querySelector(c.stage === 'pick' ? '[data-site]' : '.relay-paste'); first && first.focus({preventScroll: true});
}
document.addEventListener('keydown', e => {
  if (e.key !== 'Escape' || !cur || !cur.el || !cur.el.contains(document.activeElement)) return;
  const m = cur.el.querySelector('.relay-menu');
  if (m && !m.hidden){
    e.stopPropagation();
    m.hidden = true;
    const more = cur.el.querySelector('.relay-more');
    if (more){ more.setAttribute('aria-expanded', 'false'); more.focus({preventScroll: true}); }
    fx('close');
    return;
  }
  e.stopPropagation(); finish(null, 'stopped');
}, true);

window.RELAY = {rows: R, sites: SITES, looks: LOOKS, task: TASK, msg: MSG, ask, compose, offered, linkFor, prefs, setPrefs, offer, isSelfPaste, get open(){ return !!cur; }, limit: id => (+TASK(id).timeout_min || 20) * 60000};
})();
