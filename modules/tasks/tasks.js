// SPDX-License-Identifier: Apache-2.0
// DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
//
// Tasks: the page. Everything it shows is folded from rows (window.TASKS_ROWS), and everything you do appends rows.
// The moves an item may make, the views, the keys and the sounds are rows too. fold() is the same function as
// tasks.py's fold(); test_page.js checks that both give the same items and the same held rows.
(function(){
'use strict';
const R = window.TASKS_ROWS, VO = window.TASKS_VOICES || {voices: {}};
const $ = (s, el) => (el || document).querySelector(s), $$ = (s, el) => Array.from((el || document).querySelectorAll(s));
const esc = s => String(s == null ? '' : s).replace(/[&<>"']/g, c => ({'&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;'}[c]));
const by = (k, rows) => Object.fromEntries(rows.map(r => [r[k], r]));
const APP = Object.fromEntries(R.app.map(r => [r.key, r.value]));
const LANES = R.lanes.slice().sort((a, b) => a.order - b.order), LANE = by('status', LANES);
const AREAS = R.areas, AREA = by('area', AREAS), PEOPLE = R.people, WHO = by('who', PEOPLE);
const VIEWS = R.views, VIEW = by('view', VIEWS), CUE = by('event', R.cues);
const MULTI = new Set(['link', 'after', 'step', 'stepdone']), START = new Set(['open', 'claimed', 'running']);
const has = v => Array.isArray(v) ? v.length > 0 : !!v;
const qs = new URLSearchParams(location.search);
const store = {get(k){ try { return localStorage.getItem(k); } catch (e) { return null; } }, set(k, v){ try { localStorage.setItem(k, v); } catch (e) {} }};

// ------------------------------------------------------------------ the fold (same as tasks.py fold)
function allowed(rule, who, it){
  return rule.who.split('|').some(w => w === 'anyone' || (w === 'owner' && who === it.owner) || (w === 'not-owner' && who !== it.owner)
    || (w === 'poster' && who === it.poster) || (w === 'human' && who === APP.human));
}
function fold(log){
  const items = {}, held = []; let order = 0;
  for (const r of log){
    let it = items[r.item];
    if (!it){ it = items[r.item] = {id: r.item, poster: r.by, posted: r.at, order: order++, link: [], after: [], step: [], stepdone: [], history: []}; }
    const a = r.attr, v = r.value, who = r.by; let why = null;
    if (a === 'status'){
      const cur = it.status;
      if (cur === undefined) why = START.has(v) ? null : 'a new item starts open, claimed or in progress';
      else if (cur === v) why = 'it is already ' + v;
      else {
        const rule = R.moves.find(m => (m.from === cur || m.from === '*') && m.to === v);
        if (!rule) why = 'there is no move from ' + cur + ' to ' + v;
        else if (!allowed(rule, who, it)) why = rule.why_not;
        else if (rule.needs && !has(it[rule.needs])) why = rule.needs_why;
      }
      if (!why){
        if ((v === 'claimed' || v === 'running') && !it.owner) it.owner = who;
        if (v === 'running' && cur === 'done') it.result = '';
        if (v === 'open') it.owner = '';
        it.status = v;
        if (v === 'checked' || v === 'dropped') it.closed = r.at; else delete it.closed;
      }
    } else if (a === 'answer'){
      if (!it.needs) why = 'nobody asked';
      else if (who !== it.needs) why = 'only ' + it.needs + ' can answer this';
      else { it.answer = v; it.needs = ''; it.answered = r.at; }
    } else if (a === 'owner' && it.owner && v !== it.owner && who !== it.owner && who !== APP.human){
      why = 'only the owner or our human hands an item on';
    } else if (MULTI.has(a)){
      if (v.startsWith('-')){ const k = it[a].indexOf(v.slice(1)); if (k >= 0) it[a].splice(k, 1); }
      else if (!it[a].includes(v)) it[a].push(v);
    } else {
      it[a] = v; if (a === 'needs' && v) it.asked = r.at; if (a === 'rechecked') { it.found = v; it.rechecked = r.at; }
    }
    if (why) held.push({at: r.at, by: who, item: r.item, attr: a, value: v, why});
    else { it.touched = r.at; it.history.push([r.at, who, a, v]); }
  }
  return {items, held};
}

// ------------------------------------------------------------------ state: shipped rows + your batches (undo pops a batch)
const PKEY = 'tasks-pending:' + R.log.length + ':' + (R.log.length ? R.log[R.log.length - 1].at : '');
let batches = []; try { batches = JSON.parse(store.get(PKEY) || '[]'); } catch (e) { batches = []; }
if (qs.get('fresh') === '1') batches = [];
const S = {
  view: VIEW[qs.get('view')] ? qs.get('view') : 'inbox', you: WHO[qs.get('as')] ? qs.get('as') : APP.you,
  area: null, who: null, focus: null, sel: new Set(), open: null, pinned: store.get('tasks-pin') || null, scrub: null,
  sound: store.get('derpy-sound') === 'on', calm: store.get('derpy-motion') === 'less', more: {},
};
const pending = () => batches.flat();
const allRows = () => R.log.concat(pending());
let F = fold(allRows());
const nowIso = () => qs.get('now') || new Date().toISOString().slice(0, 19) + 'Z';
window.TASKS = {fold, rows: allRows, state: S, get items(){ return F.items; }, get held(){ return F.held; }, sounds: [], commit: (rows, cue) => commit(rows, cue)};

function commit(rows, cue, el){
  const before = F.held.length, next = fold(allRows().concat(rows));
  if (next.held.length > before){
    const h = next.held[next.held.length - 1];
    refuse(h.why, el); return false;
  }
  batches.push(rows); store.set(PKEY, JSON.stringify(batches)); F = next;
  if (cue) play(cue);
  render();
  return true;
}
function rowsFor(id, pairs){ const t = nowIso(); return pairs.filter(p => p[1] !== undefined).map(([a, v]) => ({at: t, by: S.you, item: id, attr: a, value: String(v)})); }
function undo(){
  if (!batches.length){ toast('Nothing of yours to undo'); return; }
  batches.pop(); store.set(PKEY, JSON.stringify(batches)); F = fold(allRows()); play('undo'); toast('Undone'); render();
}

// ------------------------------------------------------------------ sound: feel.js's own voices, off until you turn it on
let AC = null, OUT = null;
function play(event){
  const c = CUE[event]; if (!c) return;
  const entry = {event, voice: c.voice, caption: c.caption, sounded: S.sound};
  window.TASKS.sounds.push(entry);
  if (!S.sound || !VO.voices[c.voice]) return;
  try {
    if (!AC){ AC = new (window.AudioContext || window.webkitAudioContext)(); OUT = AC.createGain(); OUT.gain.value = .7; OUT.connect(AC.destination); }
    if (AC.state === 'suspended') AC.resume();
    VO.voices[c.voice](AC, OUT, AC.currentTime + .01, c.i === '' ? {} : {i: +c.i});
  } catch (e) {}
}
const calm = () => S.calm || matchMedia('(prefers-reduced-motion: reduce)').matches;

// ------------------------------------------------------------------ feedback: captions, refusals, bursts
function toast(text, opts){
  opts = opts || {};
  const box = $('#captions'), c = document.createElement('div');
  c.className = 'cap' + (opts.bad ? ' bad' : '');
  c.innerHTML = (opts.sound ? '<span aria-hidden="true">♪</span>' : '') + '<span>' + esc(text) + '</span>' + (opts.undo ? '<button type="button">Undo</button>' : '');
  if (opts.undo) c.querySelector('button').onclick = () => { undo(); c.remove(); };
  box.appendChild(c); while (box.children.length > 3) box.firstChild.remove();
  setTimeout(() => c.remove(), opts.undo ? 6000 : 3500);
}
function refuse(why, el){
  play('held');
  toast('Held: ' + why, {bad: true, sound: S.sound});
  if (el && !calm()){ el.classList.remove('shake'); void el.offsetWidth; el.classList.add('shake'); }
}
function burst(el, colour){
  if (!el || calm()) return;
  const b = el.getBoundingClientRect(), x = b.left + b.width / 2, y = b.top + b.height / 2, fx = $('#fx');
  const ring = document.createElement('div'); ring.className = 'burst'; ring.style.left = x + 'px'; ring.style.top = y + 'px'; ring.style.borderColor = colour || 'var(--good)'; fx.appendChild(ring);
  setTimeout(() => ring.remove(), 700);
  for (let i = 0; i < 14; i++){
    const s = document.createElement('div'); s.className = 'spark'; s.style.background = [colour, '#f59e0b', '#db2777', '#4f46e5'][i % 4] || '#059669';
    s.style.left = x + 'px'; s.style.top = y + 'px'; fx.appendChild(s);
    const a = (i / 14) * Math.PI * 2, d = 50 + Math.random() * 50;
    s.animate([{transform: 'translate(0,0) rotate(0)', opacity: 1}, {transform: `translate(${Math.cos(a) * d}px,${Math.sin(a) * d}px) rotate(${200 + Math.random() * 300}deg)`, opacity: 0}], {duration: 650 + Math.random() * 250, easing: 'cubic-bezier(.2,.8,.2,1)'});
    setTimeout(() => s.remove(), 950);
  }
}

// ------------------------------------------------------------------ helpers over the fold
const list = () => Object.values(F.items).filter(it => it.title);
const isClosed = it => LANE[it.status] && LANE[it.status].closed === '1';
function filtered(items){
  return items.filter(it => (!S.area || it.area === S.area) && (!S.who || it.owner === S.who || it.guild === S.who || it.needs === S.who));
}
const asks = () => list().filter(it => it.needs === S.you && !isClosed(it)).sort((a, b) => (b.asked || '').localeCompare(a.asked || ''));
const checks = () => list().filter(it => it.status === 'done' && it.owner !== S.you && !it.needs).sort((a, b) => (b.touched || '').localeCompare(a.touched || ''));
const waiting = () => list().filter(it => it.status === 'blocked' && it.needs !== S.you);
function ago(at){
  const s = (Date.parse(nowIso()) - Date.parse(at)) / 1000;
  if (!(s >= 0)) return '';
  if (s < 60) return 'now'; if (s < 3600) return Math.floor(s / 60) + 'm'; if (s < 86400) return Math.floor(s / 3600) + 'h'; return Math.floor(s / 86400) + 'd';
}
// the darker or lighter ink, whichever reads better on a colour from the rows
function inkOn(hex){ const v = [1, 3, 5].map(i => parseInt(hex.slice(i, i + 2), 16) / 255).map(c => c <= .03928 ? c / 12.92 : Math.pow((c + .055) / 1.055, 2.4)); const L = .2126 * v[0] + .7152 * v[1] + .0722 * v[2]; return (1.05 / (L + .05)) >= ((L + .05) / .0582) ? '#ffffff' : '#111318'; }
function av(who, sm){ const p = WHO[who]; if (!p) return ''; return `<span class="av${sm ? ' sm' : ''}" style="background:${p.colour};color:${inkOn(p.colour)}" title="${esc(p.name)}">${esc(p.glyph)}</span>`; }
function prLink(l){ const m = /^pr:(\d+)$/.exec(l); return m ? `<a class="tag pr" href="${esc(APP.pr_url + m[1])}" target="_blank" rel="noopener" onclick="event.stopPropagation()">#${m[1]}</a>` : `<span class="tag">${esc(l)}</span>`; }
function stepsBar(it){ if (!it.step.length) return ''; const d = it.step.filter(s => it.stepdone.includes(s)).length; return `<div class="bar" title="${d} of ${it.step.length} steps"><i style="width:${(100 * d / it.step.length).toFixed(0)}%"></i></div>`; }
function card(it, extra){
  const a = AREA[it.area] || {colour: '#888', name: ''}, lane = LANE[it.status] || {};
  return `<div class="card${S.focus === it.id ? ' focus' : ''}${S.sel.has(it.id) ? ' sel' : ''}" tabindex="0" data-id="${esc(it.id)}" style="--area:${a.colour}" aria-label="${esc(it.title)}, ${esc(lane.label || '')}">
    ${it.needs === S.you ? '<span class="marker" title="Needs you">!</span>' : ''}
    <div class="t">${esc(it.title)}</div>
    <div class="meta">${av(it.owner, 1)}${it.guild ? av(it.guild, 1) : ''}<span class="tag"><span class="sw" style="background:${a.colour}"></span>${esc(a.name)}</span>${it.link.map(prLink).join('')}
      ${it.status === 'blocked' ? `<span class="tag bad" title="${esc(it.blocked_on || '')}">waits on ${esc((it.blocked_on || '').split(' ')[0] || '?')}</span>` : ''}${extra || ''}</div>
    ${stepsBar(it)}</div>`;
}

// ------------------------------------------------------------------ moves through the gate
function ruleFor(it, to){ return R.moves.find(m => (m.from === it.status || m.from === '*') && m.to === to); }
function canMove(it, to){
  if (it.status === to) return {ok: false, why: 'it is already ' + LANE[to].label.toLowerCase()};
  const rule = ruleFor(it, to);
  if (!rule) return {ok: false, why: 'no road from ' + (LANE[it.status] || {label: '?'}).label.toLowerCase() + ' to ' + LANE[to].label.toLowerCase()};
  if (!allowed(rule, S.you, it)) return {ok: false, why: rule.why_not};
  return {ok: true, needs: rule.needs && !has(it[rule.needs]) ? rule.needs : null, rule};
}
const ASKFOR = {result: 'What came of it? A summary or a link', blocked_on: 'What does it wait on?', note: 'Why let it go?'};
function move(id, to, el){
  const it = F.items[id], c = canMove(it, to);
  if (!c.ok){ refuse(c.why, el); return; }
  const go = extra => {
    if (commit(rowsFor(id, (extra ? [[c.needs, extra]] : []).concat([['status', to]])), c.rule.cue, el)){
      const n = $(`[data-id="${CSS.escape(id)}"]`);
      if (to === 'done' || to === 'checked') burst(n, LANE[to].colour);
      toast(`${it.title}: ${LANE[to].label.toLowerCase()}`, {undo: true, sound: S.sound});
    }
  };
  if (c.needs) prompt(ASKFOR[c.needs] || c.needs, go); else go();
}
function answer(id, opt, el){
  const it = F.items[id];
  const node = el && el.closest('.ask');
  const doit = () => { if (commit(rowsFor(id, [['answer', opt]]), 'answer', el)){ toast(`Answered “${opt}”: ${it.title}`, {undo: true, sound: S.sound}); if (!asks().length && !checks().length){ play('inboxzero'); burst($('main .zero') || $('main'), '#f59e0b'); } } };
  if (node && !calm()){ node.classList.add('leaving'); setTimeout(doit, 380); } else doit();
}

// ------------------------------------------------------------------ header and sidebar
function renderHeader(){
  $('#title').textContent = APP.title || 'Tasks';
  const n = {inbox: asks().length};
  $('#views').innerHTML = VIEWS.map(v => `<button role="tab" id="tab-${v.view}" aria-selected="${S.view === v.view}" data-view="${v.view}" title="${esc(v.about)} (${v.key})">${esc(v.label)}${v.view === 'inbox' ? `<span class="badge${n.inbox ? ' hot' : ''}">${n.inbox}</span>` : ''}</button>`).join('') + '<span class="pill" aria-hidden="true"></span>';
  const sel = $(`#views [aria-selected=true]`), pill = $('#views .pill');
  if (sel){ pill.style.left = sel.offsetLeft + 'px'; pill.style.width = sel.offsetWidth + 'px'; }
  const actor = $('#actor');
  if (!actor.options.length) actor.innerHTML = PEOPLE.filter(p => p.kind !== 'guild').map(p => `<option value="${p.who}">${esc(p.name)}</option>`).join('');
  actor.value = S.you; $('#actorAv').outerHTML = `<span class="av" id="actorAv" style="background:${WHO[S.you].colour};color:${inkOn(WHO[S.you].colour)}">${esc(WHO[S.you].glyph)}</span>`;
  const p = pending().length, pb = $('#pending');
  pb.hidden = !p; pb.textContent = p + ' change' + (p === 1 ? '' : 's') + ' · export';
  $('#soundBtn').setAttribute('aria-pressed', S.sound);
  $('#modk').textContent = /Mac|iPhone|iPad/.test(navigator.platform) ? '⌘K' : 'Ctrl K';
}
function ring(frac, colour){
  const r = 9, c = 2 * Math.PI * r;
  return `<svg class="ring" width="24" height="24" viewBox="0 0 24 24" aria-hidden="true"><circle class="bg" cx="12" cy="12" r="${r}"/><circle class="fg" cx="12" cy="12" r="${r}" stroke="${colour}" stroke-dasharray="${c}" stroke-dashoffset="${c * (1 - frac)}" transform="rotate(-90 12 12)"/></svg>`;
}
function renderSide(){
  const items = list();
  $('#areas').innerHTML = AREAS.map(a => {
    const mine = items.filter(it => it.area === a.area), done = mine.filter(it => isClosed(it) || it.status === 'done').length;
    return `<li><button aria-pressed="${S.area === a.area}" data-area="${a.area}" title="${esc(a.goal)}">${ring(mine.length ? done / mine.length : 0, a.colour)}<span class="name">${esc(a.name)}</span><span class="count">${done}/${mine.length}</span></button></li>`;
  }).join('');
  $('#people').innerHTML = PEOPLE.map(p => `<button aria-pressed="${S.who === p.who}" data-who="${p.who}" title="${esc(p.about)}">${av(p.who, 1)}${esc(p.name)}</button>`).join('');
  const hb = $('#heldBtn'); hb.hidden = !F.held.length; hb.textContent = F.held.length + ' held by the gate';
}

// ------------------------------------------------------------------ views
function head(title, about){
  const chips = [S.area && `<button class="chip" data-clear="area"><span class="sw" style="width:8px;height:8px;border-radius:2px;background:${AREA[S.area].colour}"></span>${esc(AREA[S.area].name)} <span class="x">✕</span></button>`,
    S.who && `<button class="chip" data-clear="who">${av(S.who, 1)}${esc(WHO[S.who].name)} <span class="x">✕</span></button>`].filter(Boolean).join('');
  return `<div class="vhead"><h2>${esc(title)}</h2><p>${esc(about)}</p><div class="filters">${chips}</div></div>`;
}
function triageMatch(expr, it){
  const text = ((it.title || '') + ' ' + (it.ask || '')).toLowerCase();
  const opts = (it.options || 'Yes|No').split('|').filter(Boolean);
  for (const term of expr.split(';')){
    const eq = term.indexOf('='), k = term.slice(0, eq), v = term.slice(eq + 1);
    if (k === 'has' && !it[v]) return false;
    if (k === 'kw' && !v.toLowerCase().split('|').some(w => text.includes(w))) return false;
    if (k === 'opts'){
      const plus = v.endsWith('+'), need = parseInt(v, 10);
      if (plus ? opts.length < need : opts.length !== need) return false;
    }
  }
  return true;
}
function classifyAsks(A){
  const rules = R.triage || [], collapsed = [], shielded = [], groups = {};
  rules.filter(r => r.kind === 'group').forEach(r => { groups[r.id] = []; });
  for (const it of A){
    const c = rules.find(r => r.kind === 'collapse' && triageMatch(r.match, it));
    if (c){ collapsed.push([c, it]); continue; }
    const s = rules.find(r => r.kind === 'shield' && triageMatch(r.match, it));
    if (s){ shielded.push([s, it]); continue; }
    const g = rules.find(r => r.kind === 'group' && triageMatch(r.match, it));
    if (g) groups[g.id].push(it);
  }
  return {rules, collapsed, shielded, groups};
}
function sweepCollapsed(){
  const {collapsed} = classifyAsks(filtered(asks()));
  if (!collapsed.length){ toast('No auto-collapsed P30 waits to sweep'); return; }
  const rows = collapsed.flatMap(([r, it]) => rowsFor(it.id, [['answer', (it.options || 'Yes|No').split('|')[0] + ' (P30: ' + (it.answered_in || it.superseded_by || it.duplicate_of || r.label) + ')']]));
  if (commit(rows, 'sweep')){ toast(`Swept ${collapsed.length} answered/superseded P30 wait(s)`, {undo: true, sound: S.sound}); }
}
function routeShielded(){
  const {shielded} = classifyAsks(filtered(asks()));
  if (!shielded.length){ toast('No U2-shielded busy-work to route'); return; }
  const rows = shielded.flatMap(([r, it]) => rowsFor(it.id, [['needs', r.target], ['note', 'U2 routed to ' + r.target]]));
  if (commit(rows, 'shield')){ toast(`Routed ${shielded.length} busy-work ask(s) to agents (U2)`, {undo: true, sound: S.sound}); }
}
function batchGroup(gid){
  const {rules, groups} = classifyAsks(filtered(asks()));
  const g = rules.find(r => r.id === gid), listG = groups[gid] || [];
  if (!g || !listG.length) return;
  const rows = listG.flatMap(it => rowsFor(it.id, [['answer', (it.options || 'Yes|No').split('|')[0]]]));
  if (commit(rows, g.cue || 'sweep')){ toast(`${g.label}: answered ${listG.length} item(s)`, {undo: true, sound: S.sound}); if (!asks().length && !checks().length){ play('inboxzero'); burst($('main .zero') || $('main'), '#f59e0b'); } }
}
function pickChoice(idx){
  if (S.view !== 'inbox') return;
  const id = S.focus || ($$('.ask')[0] && $$('.ask')[0].dataset.id);
  if (!id || !F.items[id]) return;
  const cardEl = $(`.ask[data-id="${CSS.escape(id)}"]`);
  const btns = cardEl ? $$('[data-answer]', cardEl) : [];
  const btn = btns[Math.min(idx, btns.length - 1)];
  if (btn) btn.click();
}
function renderAskCard(it){
  const a = AREA[it.area] || {colour: '#888', name: ''}, opts = (it.options || 'Yes|No').split('|');
  const keys = ['Y / ↵', 'N', 'D'];
  return `<div class="card ask${S.focus === it.id ? ' focus' : ''}" tabindex="0" data-id="${esc(it.id)}" style="--area:${a.colour}"><span class="marker">!</span>
    <div class="meta"><span class="tag"><span class="sw" style="background:${a.colour}"></span>${esc(a.name)}</span>${it.link.map(prLink).join('')}<span>asked ${ago(it.asked)} ago</span></div>
    <div class="t" style="margin-top:6px">${esc(it.title)}</div><p class="q">${esc(it.ask)}</p>
    <div class="opts">${opts.map((o, n) => `<button class="btn${n === 0 ? ' primary' : ''}" data-answer="${esc(o)}">${esc(o)}${n < 3 ? ` <kbd>${keys[n]}</kbd>` : ''}</button>`).join('')}</div></div>`;
}
function viewInbox(){
  const A = filtered(asks()), C = filtered(checks()), W = filtered(waiting());
  const T = classifyAsks(A);
  let h = head('Needs you', `Acting as ${WHO[S.you].name}: J/K move · Y/N/D answer · W sweep P30 · R route U2 · Z undo`);
  if (!A.length && !C.length) h += `<div class="zero"><b>Inbox zero</b>Nothing is waiting on ${esc(WHO[S.you].name)}. The team is on it.</div>`;
  if (T.collapsed.length){
    h += `<section class="section" data-triage="collapsed"><h3>P30 Auto-Collapsed Answered / Superseded Waits <span class="badge">${T.collapsed.length}</span> <button type="button" class="btn" data-sweep-p30="1">Sweep all ${T.collapsed.length} <kbd>W</kbd></button></h3><details><summary class="more">Show ${T.collapsed.length} already-answered wait(s) with receipts</summary><div class="asks">${T.collapsed.map(([r, it]) => renderAskCard(it)).join('')}</div></details></section>`;
  }
  if (T.shielded.length){
    h += `<section class="section" data-triage="shielded"><h3>U2 Human-Brain Shield · Agent-Routable Busy-Work <span class="badge">${T.shielded.length}</span> <button type="button" class="btn" data-route-u2="1">Route all ${T.shielded.length} to agents <kbd>R</kbd></button></h3><div class="asks">${T.shielded.map(([r, it]) => renderAskCard(it)).join('')}</div></section>`;
  }
  const groupHtml = T.rules.filter(r => r.kind === 'group' && (T.groups[r.id] || []).length).map(g => {
    const listG = T.groups[g.id];
    const batchBtn = g.action === 'batch_primary' && listG.length > 1 ? ` <button type="button" class="btn" data-batch-group="${esc(g.id)}">Approve all ${listG.length}</button>` : '';
    return `<section class="section" data-group="${esc(g.id)}"><h3>${esc(g.label)} <span class="badge hot">${listG.length}</span>${batchBtn}</h3><div class="asks">${listG.map(renderAskCard).join('')}</div></section>`;
  }).join('');
  if (groupHtml) h += groupHtml;
  else if (A.length && !T.collapsed.length && !T.shielded.length) h += `<section class="section"><h3>Answer <span class="badge hot">${A.length}</span></h3><div class="asks">${A.map(renderAskCard).join('')}</div></section>`;
  const Cs = S.more.checks ? C : C.slice(0, 5);
  if (C.length) h += `<section class="section"><h3>Ready for a check <span class="badge">${C.length}</span></h3><div class="rowcards">${Cs.map(it => card(it, `<span>finished ${ago(it.touched)} ago</span>`).replace('class="card', 'class="card mini').replace('<div class="t">', '<div class="t">').replace(/<\/div>\s*$/, `<div class="acts"><button class="btn good" data-move="checked" title="Agree with the result">✓ Check</button><button class="btn" data-move="running" title="Send it back to its owner">Send back</button></div></div>`)).join('')}</div>${C.length > Cs.length ? `<button class="more" data-more="checks">Show all ${C.length}</button>` : ''}</section>`;
  if (W.length) h += `<section class="section"><h3>Waiting on others <span class="badge">${W.length}</span></h3><div class="rowcards">${W.map(it => card(it).replace('class="card', 'class="card mini')).join('')}</div></section>`;
  return h;
}
function viewBoard(){
  const items = filtered(list());
  return head('Board', 'Drag a card to another column; the gate says yes or why not before you let go') + `<div class="board">${LANES.map(l => {
    const mine = items.filter(it => it.status === l.status).sort((a, b) => (b.touched || '').localeCompare(a.touched || ''));
    const cap = l.closed === '1' && !S.more[l.status] ? 6 : 999;
    return `<section class="lane${l.closed === '1' ? ' closedlane' : ''}" data-lane="${l.status}" aria-label="${esc(l.label)}"><h3><span class="ld" style="background:${l.colour}"></span>${esc(l.label)}<span class="badge">${mine.length}</span></h3><div class="why"></div>
      <div class="cards">${mine.slice(0, cap).map(it => card(it)).join('')}</div>${mine.length > cap ? `<button class="more" data-more="${l.status}">Show ${mine.length - cap} more</button>` : ''}</section>`;
  }).join('')}</div>`;
}
function dot(it){ const l = LANE[it.status] || {colour: '#888'}; const k = isClosed(it) || it.status === 'done' ? 'full' : it.status === 'open' ? '' : 'half'; return `<span class="sdot ${k}" style="--c:${l.colour}" title="${esc(l.label)}"></span>`; }
function viewList(){
  const items = filtered(list());
  return head('List', 'Every item by goal; j and k move, x selects, s changes status') + AREAS.filter(a => items.some(it => it.area === a.area)).map(a => {
    const mine = items.filter(it => it.area === a.area).sort((x, y) => (isClosed(x) - isClosed(y)) || (y.touched || '').localeCompare(x.touched || ''));
    const done = mine.filter(it => isClosed(it) || it.status === 'done').length;
    return `<div class="group"><h3>${ring(done / mine.length, a.colour)}${esc(a.name)} <span class="goal">${esc(a.goal)}</span></h3><div class="rows">${mine.map(it => `<div class="row${S.focus === it.id ? ' focus' : ''}${S.sel.has(it.id) ? ' sel' : ''}" tabindex="0" data-id="${esc(it.id)}">${dot(it)}<span>${esc(it.title)}${it.needs === S.you ? ' <span class="tag you">needs you</span>' : ''}</span><span class="meta">${it.link.map(prLink).join('')}</span><span class="meta">${av(it.owner, 1)}${it.guild ? av(it.guild, 1) : ''}</span><span class="when">${ago(it.touched)}</span></div>`).join('')}</div></div>`;
  }).join('');
}
function viewTree(){
  const items = filtered(list()), ids = new Set(items.map(it => it.id));
  const linked = items.filter(it => it.after.some(a => ids.has(a)) || items.some(o => o.after.includes(it.id)));
  const depth = {}, seen = new Set();
  const d = id => { if (depth[id] != null) return depth[id]; if (seen.has(id)) return 0; seen.add(id); const it = F.items[id]; depth[id] = it ? Math.max(0, ...it.after.filter(a => ids.has(a)).map(a => d(a) + 1)) : 0; return depth[id]; };
  linked.forEach(it => d(it.id));
  const cols = {}; linked.forEach(it => (cols[depth[it.id]] = cols[depth[it.id]] || []).push(it));
  const W = 250, H = 92, pos = {};
  // order each column by where its neighbours sit (two barycentre passes), so the lines cross as little as they can
  const ks = Object.keys(cols).map(Number).sort((a, b) => a - b), place = c => cols[c].forEach((it, n) => { pos[it.id] = {x: 20 + c * W, y: 20 + n * H}; });
  const mean = arr => arr.length ? arr.reduce((s, v) => s + v, 0) / arr.length : 1e9;
  cols[ks[0]].sort((a, b) => AREAS.findIndex(x => x.area === a.area) - AREAS.findIndex(x => x.area === b.area)); place(ks[0]);
  for (let pass = 0; pass < 2; pass++){
    ks.slice(1).forEach(c => { cols[c].sort((a, b) => mean(a.after.filter(x => pos[x]).map(x => pos[x].y)) - mean(b.after.filter(x => pos[x]).map(x => pos[x].y))); place(c); });
    ks.slice(0, -1).reverse().forEach(c => { const kids = it => linked.filter(o => o.after.includes(it.id) && pos[o.id]).map(o => pos[o.id].y); cols[c].sort((a, b) => mean(kids(a)) - mean(kids(b))); place(c); });
  }
  ks.slice(1).forEach(c => { cols[c].sort((a, b) => mean(a.after.filter(x => pos[x]).map(x => pos[x].y)) - mean(b.after.filter(x => pos[x]).map(x => pos[x].y))); place(c); });
  const w = 40 + (Object.keys(cols).length) * W, h = 40 + Math.max(1, ...Object.values(cols).map(c => c.length)) * H;
  const edges = linked.flatMap(it => it.after.filter(a => pos[a]).map(a => { const p = pos[a], q = pos[it.id], x1 = p.x + 220, y1 = p.y + 34, x2 = q.x, y2 = q.y + 34, met = ['done', 'checked'].includes(F.items[a].status);
    return `<path class="edge ${met ? 'met' : 'wait'}" d="M${x1},${y1} C${x1 + 40},${y1} ${x2 - 40},${y2} ${x2},${y2}"><title>${esc(it.title)} waits on ${esc(F.items[a].title)}</title></path>`; })).join('');
  return head('Tree', `What waits on what. Dashed lines still flow; green ones are met. ${items.length - linked.length} items stand alone`) +
    `<div class="treewrap" style="height:${h + 10}px"><svg width="${w}" height="${h}" aria-hidden="true">${edges}</svg>${linked.map(it => { const a = AREA[it.area] || {colour: '#888'}, l = LANE[it.status];
      return `<div class="card node${S.focus === it.id ? ' focus' : ''}" tabindex="0" data-id="${esc(it.id)}" style="left:${pos[it.id].x}px;top:${pos[it.id].y}px;--area:${a.colour}">${it.needs === S.you ? '<span class="marker">!</span>' : ''}<div class="t">${esc(it.title)}</div><div class="meta"><span class="tag"><span class="sw" style="background:${l.colour}"></span>${esc(l.label)}</span>${it.link.slice(0, 2).map(prLink).join('')}</div></div>`; }).join('')}</div>`;
}
function viewTimeline(){
  const log = allRows(), times = [...new Set(log.map(r => r.at))].sort();
  const T = S.scrub != null ? times[Math.min(S.scrub, times.length - 1)] : null;
  const src = T ? fold(log.filter(r => r.at <= T)).items : F.items;
  const items = filtered(Object.values(src).filter(it => it.title));
  const t0 = Date.parse(times[0]), t1 = Math.max(Date.parse(T || nowIso()), Date.parse(times[times.length - 1]));
  const W = Math.max(760, ($('main').clientWidth || 900) - 60), L = 230, X = t => L + (W - L - 10) * (Date.parse(t) - t0) / Math.max(1, t1 - t0);
  let y = 26, body = '';
  const days = []; for (let t = new Date(times[0].slice(0, 10) + 'T00:00:00Z').getTime(); t <= t1; t += 86400000) days.push(new Date(t).toISOString().slice(0, 19) + 'Z');
  AREAS.forEach(a => {
    const mine = items.filter(it => it.area === a.area).sort((p, q) => p.posted.localeCompare(q.posted)); if (!mine.length) return;
    body += `<text class="lbl" x="4" y="${y + 12}">${esc(a.name)}</text>`; y += 20;
    mine.forEach(it => { const l = LANE[it.status] || {colour: '#888'}, x1 = X(it.posted), fin = it.status === 'done' ? (it.history.filter(h => h[2] === 'status' && h[3] === 'done').pop() || [])[0] : null, x2 = Math.max(x1 + 4, X(it.closed || fin || T || nowIso()));
      body += `<g class="span" data-id="${esc(it.id)}" tabindex="0" role="button" aria-label="${esc(it.title)}"><text x="12" y="${y + 10}">${esc(it.title.length > 32 ? it.title.slice(0, 31) + '…' : it.title)}</text><rect x="${x1}" y="${y}" width="${x2 - x1}" height="12" rx="6" fill="${l.colour}" opacity="${isClosed(it) ? .55 : 1}"><title>${esc(it.title)}: ${esc(l.label)}</title></rect>${it.needs === S.you ? `<circle cx="${x2 + 8}" cy="${y + 6}" r="5" fill="#f59e0b"/>` : ''}</g>`; y += 17; });
    y += 8;
  });
  const grid = days.map(d => `<line x1="${X(d)}" x2="${X(d)}" y1="16" y2="${y}" stroke="var(--line)"/><text x="${X(d) + 3}" y="12">${d.slice(5, 10)}</text>`).join('');
  const nowX = X(T || nowIso());
  return head('Timeline', 'Every item from posted to closed. Drag the scrubber to replay the log') +
    `<div class="scrub"><button class="btn" id="playBtn">${S.playing ? '❚❚ Pause' : '▶ Replay'}</button><input type="range" id="scrub" min="0" max="${times.length - 1}" value="${S.scrub == null ? times.length - 1 : S.scrub}" aria-label="Replay the log"><output id="scrubOut">${T ? esc(T.replace('T', ' ').slice(0, 16)) + ' UTC' : 'Now'}</output></div>` +
    `<div class="tl"><svg width="${W}" height="${y + 6}">${grid}<line x1="${nowX}" x2="${nowX}" y1="14" y2="${y}" stroke="var(--accent)" stroke-width="2"/>${body}</svg></div>`;
}

// ------------------------------------------------------------------ the drawer
function renderDrawer(){
  const d = $('#drawer'), it = S.open && F.items[S.open];
  document.querySelector('.shell').classList.toggle('with-drawer', !!it);
  if (!it){ d.hidden = true; d.innerHTML = ''; return; }
  d.hidden = false;
  const a = AREA[it.area] || {}, held = F.held.filter(h => h.item === it.id);
  const moves = LANES.map(l => { const c = l.status === it.status ? null : canMove(it, l.status);
    return `<button data-move="${l.status}" style="--c:${l.colour}" class="${l.status === it.status ? 'cur' : ''}" ${c && !c.ok ? `aria-disabled="true" title="${esc(c.why)}"` : ''}><span class="sdot full" style="--c:${l.colour}"></span>${esc(l.label)}</button>`; }).join('');
  d.innerHTML = `<button class="icon x" data-close aria-label="Close (Esc)">✕</button>
    <div class="meta"><span class="tag"><span class="sw" style="background:${a.colour}"></span>${esc(a.name || '')}</span><span>posted ${ago(it.posted)} ago by ${esc((WHO[it.poster] || {}).name || it.poster)}</span></div>
    <h2 contenteditable="true" spellcheck="false" id="dtitle" aria-label="Title (edit to change)">${esc(it.title)}</h2>
    ${it.needs ? `<div class="card ask" style="--area:#f59e0b;cursor:default" data-id="${esc(it.id)}"><div class="meta"><span class="tag you">needs ${esc((WHO[it.needs] || {}).name || it.needs)}</span></div><p class="q">${esc(it.ask)}</p><div class="opts">${(it.options || 'Yes|No').split('|').map((o, n) => `<button class="btn${n ? '' : ' primary'}" data-answer="${esc(o)}" ${it.needs !== S.you ? `aria-disabled="true" title="only ${esc(it.needs)} can answer this"` : ''}>${esc(o)}</button>`).join('')}</div></div>` : ''}
    ${it.answer ? `<p class="meta">Answered: <b>${esc(it.answer)}</b> (${ago(it.answered)} ago)</p>` : ''}
    <h4>Move it</h4><div class="moves">${moves}</div>
    <h4>About</h4><dl class="kv"><dt>Owner</dt><dd>${it.owner ? av(it.owner, 1) + ' ' + esc(WHO[it.owner].name) : 'nobody yet'}</dd>
      ${it.guild ? `<dt>Guild</dt><dd>${av(it.guild, 1)} ${esc(WHO[it.guild].name)}</dd>` : ''}
      <dt>Goal</dt><dd><select id="darea">${AREAS.map(x => `<option value="${x.area}"${x.area === it.area ? ' selected' : ''}>${esc(x.name)}</option>`).join('')}</select></dd>
      ${it.link.length ? `<dt>Links</dt><dd class="meta">${it.link.map(prLink).join('')}</dd>` : ''}
      ${it.result ? `<dt>Result</dt><dd>${esc(it.result)}</dd>` : ''}${it.blocked_on && it.status === 'blocked' ? `<dt>Waits on</dt><dd>${esc(it.blocked_on)}</dd>` : ''}${it.note ? `<dt>Note</dt><dd>${esc(it.note)}</dd>` : ''}</dl>
    ${it.after.length ? `<h4>Waits on</h4>${it.after.map(x => F.items[x] ? `<div class="dep" data-goto="${esc(x)}">${dot(F.items[x])} ${esc(F.items[x].title)}</div>` : '').join('')}` : ''}
    <h4>Steps ${it.step.length ? `<span class="badge">${it.step.filter(s => it.stepdone.includes(s)).length}/${it.step.length}</span>` : ''}</h4>
    <ul class="steps">${it.step.map(s => `<li class="${it.stepdone.includes(s) ? 'done' : ''}"><input type="checkbox" data-step="${esc(s)}" ${it.stepdone.includes(s) ? 'checked' : ''} id="st-${esc(btoa(unescape(encodeURIComponent(s))).replace(/=/g, ''))}"><span>${esc(s)}</span></li>`).join('')}</ul>
    <form class="addstep" id="addstep"><input placeholder="Add a step" aria-label="Add a step"><button class="btn">Add</button></form>
    <p class="meta" style="margin-top:12px"><button class="btn ghost" data-pin>${S.pinned === it.id ? 'Unpin from tracker' : '📌 Pin to tracker'}</button></p>
    <h4>History <span class="sub" style="text-transform:none;letter-spacing:0;font-weight:400">every change is a row</span></h4>
    <ol class="hist" reversed>${held.map(h => `<li class="held" title="${esc([h.at, h.by, h.item, h.attr, h.value].join(','))}">held: ${esc(h.attr)} = ${esc(h.value)} by ${esc(h.by)}: ${esc(h.why)}</li>`).join('')}${it.history.slice().reverse().slice(0, 40).map(h => `<li title="${esc([h[0], h[1], it.id, h[2], h[3]].join(','))}">${av(h[1], 1)} <b>${esc(h[2])}</b> ${esc(h[3].length > 70 ? h[3].slice(0, 69) + '…' : h[3])} <code>${ago(h[0])}</code></li>`).join('')}</ol>`;
}

// ------------------------------------------------------------------ tracker (a pinned item, like a tracked quest)
function renderTracker(){
  const t = $('#tracker'), it = S.pinned && F.items[S.pinned];
  if (!it){ t.hidden = true; return; }
  t.hidden = false;
  t.innerHTML = `<button class="unpin" aria-label="Unpin">✕</button><div class="t">${esc(it.title)}</div><div class="meta" style="margin-bottom:6px"><span class="tag"><span class="sw" style="background:${LANE[it.status].colour}"></span>${esc(LANE[it.status].label)}</span></div>${it.step.length ? `<ol>${it.step.map(s => `<li class="${it.stepdone.includes(s) ? 'done' : ''}">${esc(s)}</li>`).join('')}</ol>` : '<div class="meta">No steps yet</div>'}${stepsBar(it)}`;
  t.querySelector('.unpin').onclick = () => { S.pinned = null; store.set('tasks-pin', ''); renderTracker(); };
}

// ------------------------------------------------------------------ render
const RENDER = {inbox: viewInbox, board: viewBoard, list: viewList, tree: viewTree, timeline: viewTimeline};
function render(){
  document.body.classList.toggle('calm', S.calm);
  renderHeader(); renderSide();
  $('#main').innerHTML = RENDER[VIEW[S.view].form]();
  renderDrawer(); renderTracker();
}
function setView(v){ if (!VIEW[v] || v === S.view) return; S.view = v; S.focus = null; play('view'); render(); }
function openItem(id){ if (!F.items[id]) return; S.open = id; S.focus = id; play('open'); render(); const t = $(`main [data-id="${CSS.escape(id)}"]`); if (t) t.focus({preventScroll: true}); }
function close(){ if ($('.radial')){ $('.radial').remove(); return; } if (!$('#modal').hidden){ closeModal(); return; } if (S.open){ S.open = null; play('close'); render(); } }

// ------------------------------------------------------------------ modals: prompt, palette, new, help, held, export
function modal(html, onOpen){ const m = $('#modal'); m.innerHTML = `<div class="sheet" role="dialog" aria-modal="true">${html}</div>`; m.hidden = false; m.onclick = e => { if (e.target === m) closeModal(); }; onOpen && onOpen(m); }
function closeModal(){ const m = $('#modal'); m.hidden = true; m.innerHTML = ''; }
function prompt(q, done){
  modal(`<form class="pad" id="pform"><p><b>${esc(q)}</b></p><input class="big" style="border:1px solid var(--line);border-radius:10px" id="pin" required aria-label="${esc(q)}"><div class="foot"><button class="btn primary">Save</button><span>Enter saves, Esc cancels. This writes a row before the move.</span></div></form>`, m => {
    const i = $('#pin', m); i.focus(); $('#pform', m).onsubmit = e => { e.preventDefault(); const v = i.value.trim(); if (!v) return; closeModal(); done(v); };
  });
}
// every word of the query must turn up in the label, in any order: whole words score most, then starts, then letters in order
function fuzzy(q, s){ s = s.toLowerCase(); const words = q.toLowerCase().split(/\s+/).filter(Boolean); if (!words.length) return 1; let score = 0;
  for (const w of words){ const at = s.indexOf(w); if (at >= 0){ score += 20 + (at === 0 || s[at - 1] === ' ' ? 10 : 0) + w.length; continue; } let i = 0; for (const ch of s) if (ch === w[i]) i++; if (i < w.length) return 0; score += 2; }
  return score; }
function commandsList(){
  return R.keys.map(k => ({kind: 'cmd', label: k.label, key: k.key, run: () => runCommand(k.command)}))
    .concat(AREAS.map(a => ({kind: 'goal', label: 'Show goal: ' + a.name, run: () => { S.area = a.area; render(); }})))
    .concat(PEOPLE.map(p => ({kind: 'who', label: 'Show ' + p.name + '’s work', run: () => { S.who = p.who; render(); }})))
    .concat(PEOPLE.filter(p => p.kind !== 'guild').map(p => ({kind: 'as', label: 'Act as ' + p.name, run: () => { S.you = p.who; render(); }})));
}
function palette(start){
  modal(`<input class="big" id="pq" placeholder="Search items, goals, people and commands" aria-label="Search" value="${esc(start || '')}"><ul id="pl" role="listbox"></ul><div class="foot"><span><kbd>↑</kbd><kbd>↓</kbd> choose</span><span><kbd>↵</kbd> go</span><span><kbd>Esc</kbd> close</span></div>`, m => {
    const q = $('#pq', m), ul = $('#pl', m); let hits = [], sel = 0;
    const items = list().map(it => ({kind: 'item', label: it.title, sub: (AREA[it.area] || {}).name + ' · ' + (LANE[it.status] || {}).label, id: it.id, run: () => openItem(it.id)}));
    const draw = () => {
      const all = items.concat(commandsList());
      hits = all.map(h => [fuzzy(q.value, h.label), h]).filter(x => x[0] > 0).sort((a, b) => b[0] - a[0]).slice(0, 12).map(x => x[1]);
      sel = Math.min(sel, Math.max(0, hits.length - 1));
      ul.innerHTML = hits.map((h, n) => `<li role="option" aria-selected="${n === sel}" data-n="${n}"><span>${h.kind === 'item' ? '◆' : h.kind === 'cmd' ? '›' : '○'}</span><span>${esc(h.label)}${h.sub ? `<div class="sub">${esc(h.sub)}</div>` : ''}</span>${h.key ? `<kbd class="k">${esc(h.key.replace('mod', /Mac/.test(navigator.platform) ? '⌘' : 'Ctrl'))}</kbd>` : ''}</li>`).join('') || '<li class="sub">Nothing matches. Enter makes it a new item.</li>';
    };
    const go = () => { const h = hits[sel]; closeModal(); if (h) h.run(); else if (q.value.trim()) newItem(q.value.trim()); };
    q.oninput = () => { sel = 0; draw(); play('step'); };
    q.onkeydown = e => { if (e.key === 'ArrowDown'){ sel = Math.min(hits.length - 1, sel + 1); draw(); e.preventDefault(); } else if (e.key === 'ArrowUp'){ sel = Math.max(0, sel - 1); draw(); e.preventDefault(); } else if (e.key === 'Enter'){ e.preventDefault(); go(); } };
    ul.onclick = e => { const li = e.target.closest('[data-n]'); if (li){ sel = +li.dataset.n; go(); } };
    draw(); q.focus();
  });
}
// "Fix the export button #studio @will after:adapt" -> title, goal, an ask for Will, a dependency. Tokens show as you type.
function parseNew(s){
  const out = {area: S.area || AREAS[0].area, needs: null, after: [], title: ''};
  out.title = s.replace(/(^|\s)#(\S+)/g, (m, sp, a) => { const hit = AREAS.find(x => x.area === a.toLowerCase() || x.name.toLowerCase().startsWith(a.toLowerCase())); if (hit){ out.area = hit.area; return ''; } return m; })
    .replace(/(^|\s)@(\S+)/g, (m, sp, w) => { const hit = PEOPLE.find(p => p.who === w.toLowerCase() || p.name.toLowerCase().startsWith(w.toLowerCase())); if (hit){ out.needs = hit.who; return ''; } return m; })
    .replace(/(^|\s)after:(\S+)/g, (m, sp, id) => { if (F.items[id]){ out.after.push(id); return ''; } return m; }).replace(/\s+/g, ' ').trim();
  return out;
}
function newItem(start){
  modal(`<input class="big" id="nq" placeholder="What needs doing?  #goal  @who to ask  after:item" aria-label="New item" value="${esc(start || '')}"><div class="tokens" id="ntok"></div><div class="foot"><span><kbd>↵</kbd> add</span><span><b>#</b>goal sets the goal, <b>@</b>name asks them, <b>after:</b>id waits on an item</span></div>`, m => {
    const q = $('#nq', m), tok = $('#ntok', m);
    const draw = () => { const p = parseNew(q.value), a = AREA[p.area]; tok.innerHTML = `<span class="tag"><span class="sw" style="background:${a.colour}"></span>${esc(a.name)}</span>` + (p.needs ? `<span class="tag you">asks ${esc(WHO[p.needs].name)}</span>` : '') + p.after.map(x => `<span class="tag">after ${esc(F.items[x].title)}</span>`).join(''); };
    q.oninput = draw; draw(); q.focus(); q.setSelectionRange(q.value.length, q.value.length);
    q.onkeydown = e => { if (e.key !== 'Enter') return; e.preventDefault(); const p = parseNew(q.value); if (!p.title) return;
      let id = p.title.toLowerCase().replace(/[^a-z0-9]+/g, '-').replace(/^-|-$/g, '').slice(0, 24) || 'item'; while (F.items[id]) id += '-2';
      const pairs = [['title', p.title], ['area', p.area], ['status', 'open']].concat(p.after.map(x => ['after', x]));
      if (p.needs) pairs.push(['needs', p.needs], ['ask', p.title], ['options', 'Yes|No|Later']);
      closeModal(); if (commit(rowsFor(id, pairs), 'new')){ S.focus = id; toast('Added: ' + p.title, {undo: true, sound: S.sound}); const n = $(`main [data-id="${CSS.escape(id)}"]`); if (n && !calm()) n.classList.add('pop'); } };
  });
}
function help(){
  modal(`<div class="pad"><p><b>Keys</b> (also in the command palette)</p></div><div class="keys">${R.keys.map(k => `<kbd>${esc(k.key.replace('mod', /Mac/.test(navigator.platform) ? '⌘' : 'Ctrl'))}</kbd><span>${esc(k.label)}</span>`).join('')}<kbd>right-click</kbd><span>Radial status menu on any card</span></div>`);
}
function showHeld(){
  modal(`<div class="pad"><p><b>${F.held.length} row(s) held by the gate</b>, each with its reason. Held rows are kept, never dropped.</p></div><ul>${F.held.map(h => `<li><span>${esc(h.item)} · ${esc(h.attr)} = ${esc(h.value)}<div class="sub">${esc(h.by)}: ${esc(h.why)}</div></span></li>`).join('')}</ul>`);
}
function exportRows(){
  const rows = pending(), csv = 'at,by,item,attr,value\n' + rows.map(r => [r.at, r.by, r.item, r.attr, r.value].map(v => /[",\n]/.test(v) ? '"' + v.replace(/"/g, '""') + '"' : v).join(',')).join('\n') + '\n';
  modal(`<div class="pad"><p><b>${rows.length} change(s) of yours</b> are rows waiting to be shared. Download them and run <code>python3 modules/tasks/tasks.py import FILE.csv</code>, or hand the file to any agent: the same gate checks them there.</p></div><div class="foot"><a class="btn primary" id="dl" download="tasks-changes.csv">Download CSV</a><button class="btn" id="cp">Copy CSV</button><button class="btn" id="clr">Clear after sharing</button></div>`, m => {
    $('#dl', m).href = URL.createObjectURL(new Blob([csv], {type: 'text/csv'}));
    $('#cp', m).onclick = () => { try { navigator.clipboard.writeText(csv).then(() => toast('Copied ' + rows.length + ' row(s)'), () => toast('Copy was refused here; use Download', {bad: true})); } catch (e) { toast('Copy was refused here; use Download', {bad: true}); } };
    $('#clr', m).onclick = () => { R.log.push(...rows); batches = []; store.set(PKEY, '[]'); F = fold(allRows()); closeModal(); render(); toast('Your changes are now part of this page’s log'); };
  });
  return csv;
}
window.TASKS.exportCsv = () => { const c = exportRows(); closeModal(); return c; };

// ------------------------------------------------------------------ radial status menu (s, or right-click a card)
function radial(id, x, y){
  const it = F.items[id]; if (!it) return; $('.radial') && $('.radial').remove();
  const ids = S.sel.size && S.sel.has(id) ? [...S.sel] : [id];
  const opts = LANES.filter(l => l.status !== it.status), r = 105, el = document.createElement('div');
  el.className = 'radial'; el.style.left = Math.min(innerWidth - 130, Math.max(130, x)) + 'px'; el.style.top = Math.min(innerHeight - 120, Math.max(120, y)) + 'px';
  el.setAttribute('role', 'menu'); el.setAttribute('aria-label', 'Move ' + it.title);
  el.innerHTML = `<span class="hub"></span><span class="what">${esc(ids.length > 1 ? ids.length + ' items' : it.title)}</span>` + opts.map((l, n) => { const a = -Math.PI / 2 + n * 2 * Math.PI / opts.length, c = canMove(it, l.status);
    return `<button role="menuitem" data-to="${l.status}" style="left:${Math.cos(a) * r}px;top:${Math.sin(a) * r}px;--c:${l.colour};transition-delay:${n * 18}ms" ${c.ok ? '' : `aria-disabled="true" title="${esc(c.why)}"`}>${esc(l.label)}</button>`; }).join('');
  document.body.appendChild(el); requestAnimationFrame(() => el.classList.add('open'));
  const bs = $$('button', el); let k = 0; bs[0].focus(); play('open');
  el.onkeydown = e => {
    if (['ArrowRight', 'ArrowDown'].includes(e.key)){ k = (k + 1) % bs.length; bs[k].focus(); play('step'); e.preventDefault(); }
    if (['ArrowLeft', 'ArrowUp'].includes(e.key)){ k = (k - 1 + bs.length) % bs.length; bs[k].focus(); play('step'); e.preventDefault(); }
    if (e.key === 'Escape'){ el.remove(); e.stopPropagation(); }
  };
  el.onclick = e => { const b = e.target.closest('[data-to]'); if (!b) return; el.remove();
    if (b.getAttribute('aria-disabled') === 'true' && ids.length === 1){ refuse(b.title, $(`main [data-id="${CSS.escape(id)}"]`)); return; }
    ids.forEach(x => move(x, b.dataset.to, $(`main [data-id="${CSS.escape(x)}"]`))); S.sel.clear(); };
  setTimeout(() => document.addEventListener('pointerdown', function off(e){ if (!el.contains(e.target)){ el.remove(); } document.removeEventListener('pointerdown', off); }), 0);
}

// ------------------------------------------------------------------ drag on the board, with the gate's answer before you drop
let drag = null;
document.addEventListener('pointerdown', e => {
  const c = e.target.closest('.board .card'); if (!c || e.button !== 0 || e.target.closest('a,button')) return;
  drag = {id: c.dataset.id, el: c, x: e.clientX, y: e.clientY, on: false};
});
document.addEventListener('pointermove', e => {
  if (!drag) return;
  if (!drag.on){
    if (Math.hypot(e.clientX - drag.x, e.clientY - drag.y) < 6) return;
    drag.on = true; const it = F.items[drag.id], b = drag.el.getBoundingClientRect();
    drag.dx = e.clientX - b.left; drag.dy = e.clientY - b.top;
    drag.ghost = drag.el.cloneNode(true); drag.ghost.classList.add('dragging'); drag.ghost.style.width = b.width + 'px'; document.body.appendChild(drag.ghost);
    drag.el.style.opacity = '.35'; drag.slot = document.createElement('div'); drag.slot.className = 'ghost-slot';
    $$('.lane').forEach(l => { const to = l.dataset.lane, c = to === it.status ? null : canMove(it, to); l.classList.toggle('ok', !!(c && c.ok)); l.classList.toggle('no', !!(c && !c.ok)); $('.why', l).textContent = c && !c.ok ? c.why : ''; });
    play('tap');
  }
  drag.ghost.style.left = (e.clientX - drag.dx) + 'px'; drag.ghost.style.top = (e.clientY - drag.dy) + 'px';
  const under = document.elementFromPoint(e.clientX, e.clientY), lane = under && under.closest('.lane');
  if (lane !== drag.lane){ drag.lane = lane; drag.slot.remove(); if (lane && lane.classList.contains('ok')){ $('.cards', lane).prepend(drag.slot); play('step'); } }
});
document.addEventListener('pointerup', () => {
  if (!drag) return; const d = drag; drag = null;
  if (!d.on) return;
  d.ghost.remove(); d.slot.remove(); d.el.style.opacity = '';
  const to = d.lane && d.lane.dataset.lane;
  $$('.lane').forEach(l => { l.classList.remove('ok', 'no'); $('.why', l).textContent = ''; });
  d.suppressClick = true; suppress = true; setTimeout(() => { suppress = false; }, 0);
  if (to && to !== F.items[d.id].status) move(d.id, to, d.el);
});
let suppress = false;

// ------------------------------------------------------------------ clicks and keys
document.addEventListener('click', e => {
  if (suppress) return;
  const t = e.target;
  const v = t.closest('[data-view]'); if (v){ setView(v.dataset.view); return; }
  if (t.closest('#openPalette')) return palette();
  if (t.closest('#newBtn')) return newItem();
  if (t.closest('#helpBtn')) return help();
  if (t.closest('#heldBtn')) return showHeld();
  if (t.closest('#pending')) return exportRows();
  if (t.closest('#soundBtn')) return toggleSound();
  if (t.closest('#themeBtn')) return toggleTheme();
  if (t.closest('#playBtn')) return togglePlay();
  const ar = t.closest('[data-area]'); if (ar){ S.area = S.area === ar.dataset.area ? null : ar.dataset.area; play('step'); render(); return; }
  const wh = t.closest('[data-who]'); if (wh){ S.who = S.who === wh.dataset.who ? null : wh.dataset.who; play('step'); render(); return; }
  const cl = t.closest('[data-clear]'); if (cl){ S[cl.dataset.clear] = null; render(); return; }
  const mo = t.closest('[data-more]'); if (mo){ S.more[mo.dataset.more] = 1; render(); return; }
  if (t.closest('[data-sweep-p30]')) return sweepCollapsed();
  if (t.closest('[data-route-u2]')) return routeShielded();
  const bg = t.closest('[data-batch-group]'); if (bg) return batchGroup(bg.dataset.batchGroup);
  const an = t.closest('[data-answer]'); if (an){ const id = an.closest('[data-id]').dataset.id; if (an.getAttribute('aria-disabled') === 'true'){ refuse(an.title, an); return; } answer(id, an.dataset.answer, an); return; }
  const mv = t.closest('[data-move]'); if (mv){ const id = (mv.closest('[data-id]') || {dataset: {id: S.open}}).dataset.id; if (mv.classList.contains('cur')) return; move(id, mv.dataset.move, mv); return; }
  if (t.closest('[data-close]')) return close();
  if (t.closest('[data-pin]')){ S.pinned = S.pinned === S.open ? null : S.open; store.set('tasks-pin', S.pinned || ''); play('step'); render(); return; }
  const go = t.closest('[data-goto]'); if (go) return openItem(go.dataset.goto);
  const st = t.closest('[data-step]'); if (st){ commit(rowsFor(S.open, [['stepdone', (st.checked ? '' : '-') + st.dataset.step]]), 'step', st); if (st.checked){ const it = F.items[S.open]; if (it.step.every(s => it.stepdone.includes(s))) burst(st, '#059669'); } return; }
  const c = t.closest('[data-id]'); if (c && c.closest('main') && !t.closest('a')) return openItem(c.dataset.id);
});
document.addEventListener('contextmenu', e => { const c = e.target.closest('main [data-id]'); if (!c) return; e.preventDefault(); S.focus = c.dataset.id; radial(c.dataset.id, e.clientX, e.clientY); });
document.addEventListener('submit', e => { if (e.target.id !== 'addstep') return; e.preventDefault(); const i = $('input', e.target), v = i.value.trim(); if (v) commit(rowsFor(S.open, [['step', v]]), 'new', i); });
document.addEventListener('focusout', e => { if (e.target.id !== 'dtitle') return; const v = e.target.textContent.replace(/\s+/g, ' ').trim(), it = F.items[S.open]; if (it && v && v !== it.title) commit(rowsFor(it.id, [['title', v]]), 'step'); });
document.addEventListener('change', e => {
  if (e.target.id === 'actor'){ S.you = e.target.value; play('step'); toast('Acting as ' + WHO[S.you].name + ': the gate now checks moves against them'); render(); }
  if (e.target.id === 'darea') commit(rowsFor(S.open, [['area', e.target.value]]), 'step');
});
document.addEventListener('input', e => { if (e.target.id === 'scrub'){ S.scrub = +e.target.value; const max = +e.target.max; if (S.scrub >= max) S.scrub = null; $('#main').innerHTML = viewTimeline(); $('#scrub').focus(); } });
function togglePlay(){
  if (S.playing){ clearInterval(S.playing); S.playing = null; render(); return; }
  const times = [...new Set(allRows().map(r => r.at))].sort(); S.scrub = 0;
  S.playing = setInterval(() => { S.scrub += Math.max(1, Math.round(times.length / 90)); if (S.scrub >= times.length - 1){ clearInterval(S.playing); S.playing = null; S.scrub = null; play('done'); } else play('step'); if (S.view === 'timeline'){ $('#main').innerHTML = viewTimeline(); } }, calm() ? 400 : 70);
  render();
}
function toggleSound(){ S.sound = !S.sound; store.set('derpy-sound', S.sound ? 'on' : 'off'); renderHeader(); if (S.sound) play('answer'); toast(S.sound ? 'Sound on (M turns it off); every sound also shows here' : 'Sound off'); }
function toggleTheme(){ const d = document.documentElement, dark = d.dataset.theme !== 'dark'; d.dataset.theme = dark ? 'dark' : 'light'; store.set('tasks-theme', d.dataset.theme); play('step'); }
function focusables(){ return $$('main [data-id]').map(n => n.dataset.id).filter((x, i, a) => a.indexOf(x) === i); }
function step(dir){ const f = focusables(); if (!f.length) return; const i = f.indexOf(S.focus); S.focus = f[(i + dir + f.length) % f.length] || f[0]; $$('main [data-id]').forEach(n => n.classList.toggle('focus', n.dataset.id === S.focus)); const n = $(`main [data-id="${CSS.escape(S.focus)}"]`); if (n){ n.focus({preventScroll: true}); n.scrollIntoView({block: 'nearest', behavior: calm() ? 'auto' : 'smooth'}); } play('tick'); }
function runCommand(cmd){
  if (cmd.startsWith('view:')) return setView(cmd.slice(5));
  ({palette: () => palette(), search: () => palette(), new: () => newItem(), next: () => step(1), prev: () => step(-1), open: () => S.focus && openItem(S.focus), close,
    select: () => { if (!S.focus) return; S.sel.has(S.focus) ? S.sel.delete(S.focus) : S.sel.add(S.focus); play('tick'); render(); },
    status: () => { if (!S.focus && S.open) S.focus = S.open; const n = S.focus && $(`[data-id="${CSS.escape(S.focus)}"]`); if (!n) return; const b = n.getBoundingClientRect(); radial(S.focus, b.left + b.width / 2, b.top + b.height / 2); },
    pin: () => { const id = S.open || S.focus; if (!id) return; S.pinned = S.pinned === id ? null : id; store.set('tasks-pin', S.pinned || ''); play('step'); render(); },
    pick1: () => pickChoice(0), pick2: () => pickChoice(1), pick3: () => pickChoice(2),
    sweep_p30: sweepCollapsed, route_u2: routeShielded,
    undo, sound: toggleSound, theme: toggleTheme, help}[cmd] || (() => {}))();
}
document.addEventListener('keydown', e => {
  const typing = /INPUT|TEXTAREA|SELECT/.test(e.target.tagName) || e.target.isContentEditable;
  const mod = e.metaKey || e.ctrlKey;
  if (e.key === 'Escape'){ if (typing && e.target.id === 'dtitle'){ e.target.blur(); return; } close(); return; }
  if (mod && e.key.toLowerCase() === 'k'){ e.preventDefault(); palette(); return; }
  if (mod && e.key.toLowerCase() === 'z' && !typing){ e.preventDefault(); undo(); return; }
  if (typing || mod || e.altKey || !$('#modal').hidden || $('.radial')) return;
  if (e.key === 'Enter' && S.view === 'inbox' && document.activeElement && document.activeElement.classList.contains('ask')){ const b = $('[data-answer]', document.activeElement); if (b){ e.preventDefault(); b.click(); } return; }
  if (e.key === 'Enter' && document.activeElement && document.activeElement.dataset.id){ e.preventDefault(); openItem(document.activeElement.dataset.id); return; }
  if (e.key === 'Enter' && document.activeElement && document.activeElement.tagName === 'BUTTON') return;
  const k = R.keys.find(x => x.key === e.key || (x.key === 'enter' && e.key === 'Enter'));
  if (k){ e.preventDefault(); runCommand(k.command); }
});
document.addEventListener('focusin', e => { const c = e.target.closest && e.target.closest('main [data-id]'); if (c) S.focus = c.dataset.id; });

// ------------------------------------------------------------------ start
document.documentElement.dataset.theme = store.get('tasks-theme') || (matchMedia('(prefers-color-scheme: dark)').matches ? 'dark' : 'light');
if (qs.get('theme')) document.documentElement.dataset.theme = qs.get('theme');
if (qs.get('motion') === 'less') S.calm = true;
if (qs.get('open')) S.open = qs.get('open');
addEventListener('resize', () => { const sel = $('#views [aria-selected=true]'), pill = $('#views .pill'); if (sel && pill){ pill.style.left = sel.offsetLeft + 'px'; pill.style.width = sel.offsetWidth + 'px'; } });
render();
})();
