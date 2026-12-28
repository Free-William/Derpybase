// SPDX-License-Identifier: Apache-2.0
// DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
//
// Rig (family "rig"): the page grows pieces around the chart, so a work style changes where things are and how they
// open, not only how they look. A rig is a list of pieces (forms/rig_pieces.csv); its words (rig_words.csv) and its
// slots (rig_hotbar.csv) are rows too. Pieces:
//   codex    the field list opens a second step: every field as a card (what it means, its shape, whether it is in use),
//            in tabs by kind, over the chart. A press adds it; Esc steps back to the list;
//   outline  a column on the right of what is in play: measures, splits, conditions, how it is drawn, locks;
//   drawer   a drawer along the bottom: one line at rest (the newest step), tabs for every step (a press goes back to
//            it), why the page changed (the adapt ledger) and pinned views. Press a tab to open it, again for half
//            the window, again to close;
//   hand     next steps dealt as cards along the bottom: fields that fit what is on the shelves and the suggested
//            chart. Playing one does what its card says; the others are dealt again from what is now in play;
//   hotbar   numbered slots that press the page's own buttons (Alt and the number);
//   bench    the drop zones as crafting slots (CSS only);
//   angelhair / rivers  a bundle of wiggling angel hair, or a wide flowing rainbow river, from each field in the list
//            to its chip;
//   pastabars the chart's bars as sheets of flat pasta in shop shades (rig_pasta.csv), legend swatches to match;
//   googly   two eyes on every chip on the shelves, following the pointer.
// Every piece presses the page's own controls or calls its own functions, so nothing here is a second way to change
// the view, only a second place to reach it. Nothing moves a control's home.
(function(){
'use strict';
const F = window.FORMS; if (!F) return;
const R = F.ROWS, body = document.body, $ = s => document.querySelector(s), $$ = s => [...document.querySelectorAll(s)];
const PIECES = R.rig_pieces || [], WORDS = R.rig_words || [], SLOTS = R.rig_hotbar || [];
const {esc} = F;   // forms.js's one escaper
const calm = () => { try { return matchMedia('(prefers-reduced-motion: reduce)').matches; } catch (e) { return false; } };
const cue = n => { try { window.FEEL && FEEL.play && FEEL.play(n); } catch (e) {} };
const rig = () => F.get('rig') || 'none';
const pieces = () => PIECES.filter(p => p.rig === rig());
const piece = k => pieces().find(p => p.piece === k);
const word = (part, d) => { const w = WORDS.find(x => x.rig === rig() && x.part === part); return w ? w.label : d; };
// the page's own top-level names (const/let are not on window), read by name with no eval, so a strict CSP holds
const PAGE = {FB: () => FB, state: () => state, VIZ_META: () => VIZ_META, renderWiki: () => renderWiki, openDrawer: () => openDrawer,
              HIST: () => HIST, FIELDS: () => FIELDS, REFS: () => REFS, compat: () => compat, inProject: () => inProject,
              sparkHTML: () => sparkHTML, DIM: () => DIM, distrHTML: () => distrHTML, addToCanvas: () => addToCanvas, restore: () => restore};
const G = n => { try { return PAGE[n] ? PAGE[n]() : undefined; } catch (e) { return undefined; } };
const fb = id => { const FB = G('FB'); return FB && FB[id]; };
const nm = id => { const f = fb(id); return f ? (f.caption || f.name) : id; };
const st = () => G('state') || {};
const onBuild = () => st().tab === 'build';
const vizName = v => { const M = G('VIZ_META'); return (M && M[v] && M[v][0]) || v || ''; };
const ROLE = {measure: 'M', dimension: 'D', attribute: 'A', filter: 'F'};

// ------------------------------------------------------------ mounting: one element per piece, made once
const EL = {};
function mk(id, cls, host){ let e = document.getElementById(id); if (!e){ e = document.createElement('div'); e.id = id; e.className = cls; (host || $('.app') || body).appendChild(e); } return e; }

// ------------------------------------------------------------ outline
function outline(){
  const p = piece('outline'), e = EL.outline = mk('rg-outline', 'rg-outline'); if (!p){ e.hidden = true; return; }
  const s = st(), locks = (F.hold && F.hold.keys) ? F.hold.keys() : [];
  const grp = (part, d, ids, kind) => `<section class="rg-og" data-part="${part}"><h5>${esc(word(part, d))}<b>${ids.length}</b></h5>${ids.length ? ids.map(x => `<button type="button" class="rg-oi" data-rgid="${esc(x)}" data-rgkind="${kind}"><i class="rg-r rg-r-${esc((fb(x) || {}).role || kind)}">${esc(ROLE[(fb(x) || {}).role] || '·')}</i>${esc(nm(x))}</button>`).join('') : '<span class="rg-none">none yet</span>'}</section>`;
  e.hidden = false;
  e.innerHTML = `<h4>${esc(p.label)}</h4>` + grp('vals', 'Show', s.vals || [], 'measure') + grp('rows', 'By', s.rows || [], 'dimension') + grp('filters', 'Only', s.filters || [], 'filter')
    + `<section class="rg-og" data-part="viz"><h5>${esc(word('viz', 'Drawn as'))}</h5><span class="rg-viz">${esc(vizName(s.viz))}</span></section>`
    + (locks.length ? `<section class="rg-og" data-part="locks"><h5>${esc(word('locks', 'Locked'))}<b>${locks.length}</b></h5>${locks.map(k => `<span class="rg-lock">🔒 ${esc(k)}</span>`).join('')}</section>` : '');
}
// a press on a thing in play opens its field page, the same as its chip's "Open its field page"
function openPage(id){ try { const s = st(); s.sel = id; G('renderWiki')(); G('openDrawer')(true); cue('pick'); } catch (e) {} }

// ------------------------------------------------------------ drawer
let dOpen = 0, dTab = 'story';
function hist(){
  const H = G('HIST'); if (!H) return [];
  return H.stack.map((s, j) => { let o = {}; try { o = JSON.parse(s); } catch (e) {}
    const v = (o.vals || []).map(nm).join(', '), r = (o.rows || []).map(nm).join(' and '), f = (o.filters || []).map(nm).join(', ');
    const txt = !v && !r ? 'An empty page' : `${v || 'nothing measured'}${r ? ' by ' + r : ''}${f ? ', only ' + f : ''} · ${vizName(o.viz)}`;
    return {j, txt, now: j === H.i}; });
}
function drawer(){
  const p = piece('drawer'), e = EL.drawer = mk('rg-drawer', 'rg-drawer'); body.classList.toggle('rig-drawer', !!p); if (!p){ e.hidden = true; return; }
  e.hidden = false; e.dataset.open = String(dOpen); e.setAttribute('aria-label', p.label);
  body.classList.toggle('rig-dopen', dOpen > 0);   // an open drawer and the hand would cover each other: the hand waits
  const H = hist(), led = (window.ADAPT && ADAPT.S && ADAPT.S.ledger) || [], pins = st().dash || [];
  const tabs = [['story', word('story', 'Steps'), H.length], ['why', word('why', 'Why it changed'), led.length], ['pins', word('pins', 'Pinned'), pins.length]];
  if (rig() === 'workshop') tabs.unshift(tabs.splice(2, 1)[0]);
  const last = H[H.length - 1];
  let list = '';
  if (dTab === 'story') list = H.slice().reverse().map(h => `<button type="button" class="rg-dl${h.now ? ' now' : ''}" data-rgback="${h.j}"><span class="rg-dn">${h.j + 1}</span>${esc(h.txt)}${h.now ? '<em>you are here</em>' : ''}</button>`).join('');
  if (dTab === 'why') list = led.slice().reverse().map(x => `<div class="rg-dl"><span class="rg-dn">${esc(x.rule || x.who || '')}</span>${esc(x.reason || '')}<em>${esc(x.status || '')}</em></div>`).join('') || '<div class="rg-dl">Nothing has changed the page by itself yet.</div>';
  if (dTab === 'pins') list = pins.map(t => `<div class="rg-dl rg-pin"><span class="rg-dn">📌</span>${esc(t.title || '')}</div>`).join('') || '<div class="rg-dl">Nothing pinned yet: 📌 Pin keeps a view here.</div>';
  e.innerHTML = `<div class="rg-dbar" role="tablist">${tabs.map(([k, l, n]) => `<button type="button" role="tab" class="rg-dt${k === dTab && dOpen ? ' on' : ''}" data-rgtab="${k}" aria-selected="${k === dTab && dOpen > 0}">${esc(l)} <b>${n}</b></button>`).join('')}<span class="rg-dnow">${last ? esc(last.txt) : ''}</span><button type="button" class="rg-dx" data-rgsize aria-label="${dOpen ? 'Close the drawer' : 'Open the drawer'}">${dOpen ? '▾' : '▴'}</button></div>`
    + (dOpen ? `<div class="rg-dlist" role="tabpanel">${list}</div>` : '');
}
function tab(k){ if (k === dTab && dOpen){ dOpen = dOpen === 1 ? 2 : 0; } else { dTab = k; if (!dOpen) dOpen = 1; } cue(dOpen ? 'open' : 'close'); drawer(); fit(); }

// ------------------------------------------------------------ hand: next steps as cards
let dealt = [];
function deal(){
  const s = st(), FIELDS = G('FIELDS') || [], REFS = G('REFS') || {}, compat = G('compat'), inP = G('inProject');
  const used = new Set([...(s.vals || []), ...(s.rows || []), ...(s.filters || [])]);
  const need = !(s.vals || []).length ? ['measure'] : !(s.rows || []).length ? ['dimension', 'attribute'] : ['dimension', 'attribute', 'filter', 'measure'];
  const ok = f => { try { return (!inP || inP(f.id)) && f.status === 'built' && !used.has(f.id) && need.includes(f.role) && (!compat || compat(f).ok); } catch (e) { return false; } };
  const pool = FIELDS.filter(ok).sort((a, b) => (REFS[b.id] || 0) - (REFS[a.id] || 0));
  const n = Math.max(2, parseInt(F.token('rig', 'cards', 3), 10) || 3), out = [], roles = {};
  for (const f of pool){ if (out.length >= n - 1) break; if ((roles[f.role] || 0) >= 2 && pool.length > n) continue; roles[f.role] = (roles[f.role] || 0) + 1; out.push({k: 'f', id: f.id}); }
  const sug = $('#vizbar .vcard.sug:not(.on):not([aria-disabled])') || (out.length < n ? null : null);
  if (sug && (s.vals || []).length) out.push({k: 'v', v: sug.dataset.viz});
  while (out.length < n && pool[out.length]) out.push({k: 'f', id: pool[out.length].id});
  return out.slice(0, n);
}
const shelfOf = f => f.role === 'measure' ? 'Show' : f.role === 'filter' ? 'only' : 'by';
function hand(){
  const p = piece('hand'), e = EL.hand = mk('rg-hand', 'rg-hand'); body.classList.toggle('rig-hand', !!p); if (!p || !onBuild()){ e.hidden = true; return; }
  dealt = deal(); e.hidden = !dealt.length; e.setAttribute('aria-label', p.label);
  const mid = (dealt.length - 1) / 2;
  e.innerHTML = `<span class="rg-hl">${esc(p.label)}</span>` + dealt.map((c, i) => {
    const tilt = `--i:${(i - mid).toFixed(2)};--a:${Math.abs(i - mid).toFixed(2)}`;
    if (c.k === 'v') return `<button type="button" class="rg-card rg-cv" style="${tilt}" data-rgplay="${i}"><span class="rg-ck">Draw it as</span><b>${esc(vizName(c.v))}</b><span class="rg-cm">The chart Studio suggests for what is on the shelves</span></button>`;
    const f = fb(c.id) || {}; let mini = '';
    try { mini = f.role === 'measure' ? G('sparkHTML')(c.id) : G('DIM')[c.id] ? G('distrHTML')(c.id) : ''; } catch (e2) {}
    return `<button type="button" class="rg-card" style="${tilt}" data-rgplay="${i}"><span class="rg-ck"><i class="rg-r rg-r-${esc(f.role)}">${esc(ROLE[f.role] || '')}</i>Add to ${esc(shelfOf(f))}</span><b>${esc(nm(c.id))}</b><span class="rg-cm">${esc(String(f.meaning || '').slice(0, 90))}</span><span class="rg-mini">${mini}</span></button>`;
  }).join('');
}
function play(i, btn){
  const c = dealt[i]; if (!c) return; cue('pick');
  const go = () => { if (c.k === 'v'){ const b = $(`#vizbar [data-viz="${c.v}"]`); if (b) b.click(); } else { try { G('addToCanvas')(c.id); } catch (e) {} } };
  if (calm() || !btn){ go(); return; }
  btn.classList.add('played'); setTimeout(go, 240);
}

// ------------------------------------------------------------ hotbar
function hotbar(){
  const p = piece('hotbar'), e = EL.hotbar = mk('rg-hotbar', 'rg-hotbar'); body.classList.toggle('rig-hotbar', !!p); if (!p || !onBuild()){ e.hidden = true; return; }
  const slots = SLOTS.filter(r => r.rig === rig()); e.hidden = false; e.dataset.place = p.place; e.setAttribute('role', 'toolbar'); e.setAttribute('aria-label', p.label);
  e.innerHTML = `<span class="rg-hl">${esc(p.label)}</span>` + slots.map(r => { const t = $(r.press); const on = t && (t.classList.contains('on') || t.getAttribute('aria-pressed') === 'true'); const off = !t || t.disabled;
    return `<button type="button" class="rg-slot${on ? ' on' : ''}" style="--n:${esc(r.slot)}" data-rgslot="${esc(r.slot)}" ${off ? 'aria-disabled="true"' : ''} title="${esc(r.label)} (Alt+${esc(r.slot)})"><span class="rg-si">${esc(r.icon)}</span><span class="rg-sl">${esc(r.label)}</span><kbd>${esc(r.slot)}</kbd></button>`; }).join('');
}
function press(slot){ const r = SLOTS.find(x => x.rig === rig() && x.slot === String(slot)); const t = r && $(r.press); if (!t || t.disabled) return false; cue('pick'); t.click(); return true; }

// ------------------------------------------------------------ codex: the field list's second step
let cOpen = false, cTab = 'all', cQ = '';
function codexBtn(){
  // a small button in the list's own toolbar, not a row of its own: the field list keeps its height
  const p = piece('codex'), head = $('#dbar') || $('.pane.left .treehead'); let b = $('#rg-codexbtn');
  if (!p || !head){ if (b) b.remove(); return; }
  if (!b){ b = document.createElement('button'); b.type = 'button'; b.id = 'rg-codexbtn'; b.className = 'rg-codexbtn'; const t = document.getElementById('dtuckbtn'); head.insertBefore(b, t && t.parentElement === head ? t : null); b.onclick = () => codex(!cOpen); }
  b.textContent = cOpen ? '◂' : '📖'; b.setAttribute('aria-expanded', String(cOpen));
  b.title = cOpen ? 'Back to the list' : `Open the ${p.label.toLowerCase()}`; b.setAttribute('aria-label', b.title);
}
function codex(on){
  const p = piece('codex'), host = $('.pane.center'); cOpen = !!(on && p && host);
  const e = EL.codex = mk('rg-codex', 'rg-codex', host); e.hidden = !cOpen; body.classList.toggle('rig-codex', cOpen); codexBtn();
  if (!cOpen) return; cue('open');
  const s = st(), used = new Set([...(s.vals || []), ...(s.rows || []), ...(s.filters || [])]), inP = G('inProject');
  const all = (G('FIELDS') || []).filter(f => { try { return !inP || inP(f.id); } catch (x) { return true; } });
  const kinds = [['all', 'Every field'], ['measure', 'Measures'], ['dimension', 'Dimensions'], ['attribute', 'Attributes'], ['filter', 'Conditions'], ['used', 'In use']];
  const keep = f => (cTab === 'all' || (cTab === 'used' ? used.has(f.id) : f.role === cTab)) && (!cQ || (f.name + ' ' + (f.meaning || '')).toLowerCase().includes(cQ));
  const list = all.filter(keep);
  e.innerHTML = `<div class="rg-ch"><h3>${esc(p.label)}</h3><input type="search" id="rg-cq" placeholder="Find a field" value="${esc(cQ)}" aria-label="Find a field"><div class="rg-ctabs" role="tablist">${kinds.map(([k, l]) => `<button type="button" role="tab" data-rgkind="${k}" aria-selected="${k === cTab}" class="${k === cTab ? 'on' : ''}">${esc(l)} <b>${k === 'all' ? all.length : k === 'used' ? all.filter(f => used.has(f.id)).length : all.filter(f => f.role === k).length}</b></button>`).join('')}</div><button type="button" class="rg-cx" data-rgclose aria-label="Close">×</button></div>`
    + `<div class="rg-cgrid">${list.map(f => { let mini = ''; try { mini = f.role === 'measure' && f.status === 'built' ? G('sparkHTML')(f.id) : G('DIM')[f.id] ? G('distrHTML')(f.id) : ''; } catch (x) {}
      return `<div class="rg-cc${used.has(f.id) ? ' used' : ''}${f.status !== 'built' ? ' unbuilt' : ''}" data-rgf="${esc(f.id)}"><span class="rg-ck"><i class="rg-r rg-r-${esc(f.role)}">${esc(ROLE[f.role] || '')}</i>${esc(f.role)}${used.has(f.id) ? '<em>in use</em>' : ''}</span><b>${esc(f.caption || f.name)}</b><span class="rg-cm">${esc(String(f.meaning || '').slice(0, 120))}</span><span class="rg-mini">${mini}</span><span class="rg-cb"><button type="button" data-rgadd="${esc(f.id)}" ${used.has(f.id) || f.status !== 'built' ? 'disabled' : ''}>Add to ${esc(shelfOf(f))}</button><button type="button" data-rgpage="${esc(f.id)}">Page</button></span></div>`; }).join('') || '<p class="rg-none">No field matches.</p>'}</div>`;
}

// ------------------------------------------------------------ wiring over the page: angel hair, or rainbow rivers
// one strand or river from each field in the list (or the list's edge, while the field is scrolled away) to its chip
let nT = 0;
const wireKind = () => piece('angelhair') ? 'angelhair' : piece('rivers') ? 'rivers' : '';
function curve(a, b, sag, wig, ph){
  const pts = [], N = 30, dx = b.x - a.x;
  for (let i = 0; i <= N; i++){ const t = i / N, u = 1 - t;
    const x = u*u*u*a.x + 3*u*u*t*(a.x + dx*.35) + 3*u*t*t*(b.x - dx*.35) + t*t*t*b.x;
    const y = u*u*u*a.y + 3*u*u*t*(a.y + sag) + 3*u*t*t*(b.y + sag) + t*t*t*b.y;
    pts.push([x, y + Math.sin(t * Math.PI * 5 + ph) * wig * Math.sin(t * Math.PI)]); }
  return 'M' + pts.map(q => q[0].toFixed(1) + ',' + q[1].toFixed(1)).join(' L');
}
function wires(){
  const kind = wireKind(); let svg = $('#rg-wires');
  body.classList.toggle('rig-wires', !!kind && onBuild()); body.dataset.rgwire = kind;
  if (!kind || !onBuild()){ if (svg) svg.remove(); return; }
  if (!svg){ svg = document.createElementNS('http://www.w3.org/2000/svg', 'svg'); svg.id = 'rg-wires'; svg.setAttribute('aria-hidden', 'true'); body.appendChild(svg); }
  const W = innerWidth, H = innerHeight, tree = $('#tree'), tb = tree ? tree.getBoundingClientRect() : null, moving = !calm();
  const defs = kind === 'rivers'
    ? `<defs><linearGradient id="rg-rain" gradientUnits="userSpaceOnUse" x1="0" y1="0" x2="420" y2="140" spreadMethod="repeat">${['#ff4d4d', '#ffa53a', '#ffe14d', '#4dd97a', '#4db8ff', '#8a6cff', '#ff4dc4', '#ff4d4d'].map((c, i) => `<stop offset="${(i / 7).toFixed(3)}" stop-color="${c}"/>`).join('')}${moving ? '<animateTransform attributeName="gradientTransform" type="translate" from="0 0" to="420 140" dur="2.2s" repeatCount="indefinite"/>' : ''}</linearGradient></defs>`
    : '';
  let out = '', k = 0;
  for (const ch of $$('#buildpane .shelves .chip[data-id]')){
    const id = ch.dataset.id, c = ch.getBoundingClientRect(); if (!c.width) continue;
    const row = tree && tree.querySelector(`.obj[data-id="${CSS.escape(id)}"]`); let a;
    if (row && tb){ const r = row.getBoundingClientRect(); const vis = r.height && r.bottom > tb.top && r.top < tb.bottom; a = {x: (vis ? r.right : tb.right) - 4, y: vis ? r.top + r.height / 2 : (r.top < tb.top ? tb.top + 12 : tb.bottom - 12)}; }
    else a = {x: 8, y: H * .5};
    const b = {x: c.left + 6, y: c.top + c.height / 2}, sag = 50 + 26 * (k % 3);
    if (kind === 'angelhair'){
      // a little bundle of thin strands; each wiggles between two shapes of itself
      for (let s2 = 0; s2 < 4; s2++){
        const off = (s2 - 1.5) * 2.2, A = {x: a.x, y: a.y + off}, B = {x: b.x, y: b.y + off * .6};
        const d1 = curve(A, B, sag + s2 * 5, 5 + s2, s2), d2 = curve(A, B, sag + s2 * 5, 5 + s2, s2 + Math.PI);
        out += `<path class="rg-hair" d="${d1}">${moving ? `<animate attributeName="d" dur="${(1.6 + s2 * .25 + (k % 3) * .2).toFixed(2)}s" repeatCount="indefinite" values="${d1};${d2};${d1}" calcMode="spline" keySplines=".45 0 .55 1;.45 0 .55 1"/>` : ''}</path>`;
      }
      out += `<circle cx="${a.x}" cy="${a.y}" r="4" class="rg-twirl"/><circle cx="${b.x}" cy="${b.y}" r="4" class="rg-twirl"/>`;
    } else {
      const d = curve(a, b, sag, 9, k);
      out += `<path d="${d}" class="rg-river"/><path d="${d}" class="rg-glint" style="animation-delay:${-k * .3}s"/>`;
      for (let s3 = 0; s3 < 3; s3++){ const t = (s3 + 1) / 4; out += `<text x="${(a.x + (b.x - a.x) * t).toFixed(0)}" y="${(a.y + (b.y - a.y) * t + sag * .6).toFixed(0)}" class="rg-spark" style="animation-delay:${-(k + s3) * .4}s">✦</text>`; }
    }
    k++;
  }
  svg.setAttribute('viewBox', `0 0 ${W} ${H}`); svg.setAttribute('width', W); svg.setAttribute('height', H);
  svg.innerHTML = defs + out;
}
const wiresSoon = () => { if (nT) return; nT = requestAnimationFrame(() => { nT = 0; wires(); }); };

// ------------------------------------------------------------ flat pasta bars: the chart's bars become pasta sheets
// each colour the chart uses gets the next shade from rig_pasta.csv, the same shade on its legend swatch
const SHADES = R.rig_pasta || [], shadeOf = {};
function shade(col){ col = String(col || '').toLowerCase(); if (!(col in shadeOf)) shadeOf[col] = Object.keys(shadeOf).length % Math.max(1, SHADES.length); return SHADES[shadeOf[col]]; }
function pasta(){
  if (!piece('pastabars') || !onBuild()) return;
  for (const svg of $$('#vizbox svg')){
    const bars = [...svg.querySelectorAll('rect.dv-bar')]; if (!bars.length) continue;
    let defs = svg.querySelector('defs.rg-pz'); if (!defs){ defs = document.createElementNS('http://www.w3.org/2000/svg', 'defs'); defs.setAttribute('class', 'rg-pz'); svg.insertBefore(defs, svg.firstChild); }
    defs.innerHTML = SHADES.map((s, i) => `<pattern id="rg-pz${i}" width="8" height="5" patternUnits="userSpaceOnUse"><rect width="8" height="5" fill="${s.base}"/><rect y="0" width="8" height="1.4" fill="${s.ridge}" opacity=".85"/><circle cx="${2 + (i % 3)}" cy="3.3" r=".45" fill="#fff" opacity=".35"/></pattern>`).join('');
    for (const r of bars){
      const was = r.dataset.rgFill || r.getAttribute('fill'); r.dataset.rgFill = was; const sh = shade(was); if (!sh) continue;
      const i = SHADES.indexOf(sh); r.setAttribute('fill', `url(#rg-pz${i})`); r.setAttribute('stroke', 'rgba(110,70,20,.45)'); r.setAttribute('stroke-width', '.8'); r.setAttribute('rx', '2.5');
      r.classList.add('rg-sheet'); r.setAttribute('aria-description', sh.name + ' pasta');
      // ruffled ends: a zig-zag down each short side of a sheet tall enough to carry one
      const h = +r.getAttribute('height'), w = +r.getAttribute('width'), x = +r.getAttribute('x'), y = +r.getAttribute('y');
      if (!(h > 7 && w > 14) || r.nextElementSibling && r.nextElementSibling.classList && r.nextElementSibling.classList.contains('rg-ruffle')) continue;
      const zig = (x0, dir) => { let d = `M${x0},${y}`; for (let yy = y, j = 0; yy < y + h; yy += 3, j++) d += ` L${x0 + dir * (j % 2 ? 2.6 : 0)},${Math.min(y + h, yy + 3)}`; return d; };
      const ru = document.createElementNS('http://www.w3.org/2000/svg', 'path'); ru.setAttribute('class', 'rg-ruffle'); ru.setAttribute('d', zig(x + 1, 1) + ' ' + zig(x + w - 1, -1)); ru.setAttribute('stroke', sh.ridge); ru.setAttribute('fill', 'none'); ru.setAttribute('stroke-width', '1.2'); ru.setAttribute('pointer-events', 'none');
      r.after(ru);
    }
  }
  for (const sw of $$('#vizbox .dv-sw')){ const was = sw.dataset.rgFill || sw.style.background; sw.dataset.rgFill = was; const sh = shade(rgbHex(was)); if (sh){ sw.style.background = `repeating-linear-gradient(${sh.ridge} 0 1.4px, ${sh.base} 1.4px 5px)`; sw.title = sh.name + ' pasta'; } }
}
function rgbHex(c){ const m = String(c).match(/rgba?\((\d+),\s*(\d+),\s*(\d+)/); return m ? '#' + [m[1], m[2], m[3]].map(n => (+n).toString(16).padStart(2, '0')).join('') : c; }

// ------------------------------------------------------------ googly eyes: every chip on the shelves looks at the pointer
let gx = innerWidth / 2, gy = innerHeight / 2, gT = 0;
function googly(){
  const on = !!piece('googly') && onBuild(); body.classList.toggle('rig-googly', on);
  if (!on){ $$('.rg-eyes').forEach(e => e.remove()); return; }
  for (const ch of $$('#buildpane .shelves .chip[data-id]')) if (!ch.querySelector('.rg-eyes')){ const e = document.createElement('span'); e.className = 'rg-eyes'; e.setAttribute('aria-hidden', 'true'); e.innerHTML = '<i><b></b></i><i><b></b></i>'; ch.appendChild(e); }
  look();
}
function look(){
  if (calm()) return;
  for (const eye of $$('.rg-eyes i')){ const r = eye.getBoundingClientRect(); if (!r.width) continue; const a = Math.atan2(gy - (r.top + r.height / 2), gx - (r.left + r.width / 2)); eye.firstChild.style.transform = `translate(${(Math.cos(a) * 2.4).toFixed(1)}px,${(Math.sin(a) * 2.4).toFixed(1)}px)`; }
}
addEventListener('pointermove', e => { gx = e.clientX; gy = e.clientY; if (!gT && body.classList.contains('rig-googly')) gT = requestAnimationFrame(() => { gT = 0; look(); }); }, {passive: true});

// ------------------------------------------------------------ the whole rig
function fit(){
  const p = pieces(), has = k => p.some(x => x.piece === k), top = ($('.main') || body).getBoundingClientRect().top;
  body.style.setProperty('--rg-top', top + 'px');
  const d = EL.drawer && !EL.drawer.hidden ? EL.drawer.offsetHeight : 0; body.style.setProperty('--rg-dh', d + 'px');
  body.classList.toggle('rig-right', has('outline'));
}
function paint(){
  const r = rig(); body.dataset.rig = r;
  for (const k of ['outline', 'drawer', 'hand', 'hotbar']) body.classList.toggle('rig-' + k, !!piece(k));
  body.classList.toggle('rig-bench', !!piece('bench'));
  outline(); drawer(); hand(); hotbar(); codexBtn(); if (cOpen) codex(true); pasta(); googly(); fit(); wires();
  if (EL.outline) EL.outline.hidden = !piece('outline');
}
let pT = 0; const soon = () => { if (pT) return; pT = requestAnimationFrame(() => { pT = 0; paint(); }); };

// a redraw of Build or of everything repaints the rig after it
for (const n of ['renderBuild', 'renderAll']){
  const was = window[n]; if (typeof was !== 'function') continue;
  window[n] = function(){ const out = was.apply(this, arguments); if (rig() !== 'none') soon(); return out; };
}
F.on(f => { if (f === 'rig' || f === 'hold'){ if (f === 'rig') cOpen = false; soon(); } });

document.addEventListener('click', ev => {
  const t = ev.target.closest && ev.target.closest('[data-rgid],[data-rgtab],[data-rgsize],[data-rgback],[data-rgplay],[data-rgslot],[data-rgkind],[data-rgadd],[data-rgpage],[data-rgclose]'); if (!t) return;
  const d = t.dataset;
  if (d.rgid != null && t.closest('#rg-outline')) return openPage(d.rgid);
  if (d.rgtab) return tab(d.rgtab);
  if (d.rgsize != null){ dOpen = dOpen ? 0 : 1; drawer(); fit(); return; }
  if (d.rgback != null){ const H = G('HIST'); if (H) G('restore')(+d.rgback - H.i); return; }
  if (d.rgplay != null) return play(+d.rgplay, t);
  if (d.rgslot) return press(d.rgslot);
  if (d.rgkind && t.closest('#rg-codex')){ cTab = d.rgkind; codex(true); return; }
  if (d.rgadd){ try { G('addToCanvas')(d.rgadd); cue('pick'); } catch (e) {} return; }
  if (d.rgpage) return openPage(d.rgpage);
  if (d.rgclose != null) return codex(false);
});
document.addEventListener('dblclick', ev => { if (ev.target.closest && ev.target.closest('#rg-drawer .rg-dbar') && !ev.target.closest('button')){ dOpen = dOpen === 2 ? 0 : 2; drawer(); fit(); } });
document.addEventListener('input', ev => { if (ev.target.id === 'rg-cq'){ cQ = ev.target.value.trim().toLowerCase(); const pos = ev.target.selectionStart; codex(true); const q = $('#rg-cq'); if (q){ q.focus(); q.setSelectionRange(pos, pos); } } });
document.addEventListener('keydown', ev => {
  if (ev.key === 'Escape' && cOpen){ ev.stopPropagation(); codex(false); const b = $('#rg-codexbtn'); if (b) b.focus(); return; }
  if (ev.altKey && !ev.ctrlKey && !ev.metaKey && /^[1-9]$/.test(ev.key) && piece('hotbar') && onBuild()){ if (press(ev.key)) ev.preventDefault(); }
}, true);
addEventListener('resize', () => { if (rig() !== 'none'){ fit(); wiresSoon(); } });
document.addEventListener('scroll', () => { if (wireKind()) wiresSoon(); }, true);
// switching tabs shows or hides the Build-only pieces
document.addEventListener('click', ev => { if (ev.target.closest && ev.target.closest('#tabs [data-tab]')) setTimeout(soon, 30); });

F.rig = {paint, pieces, deal, press, codex: on => codex(on), drawer: (k, n) => { if (k) dTab = k; dOpen = n == null ? 1 : n; drawer(); fit(); }, hist, wires, pasta, googly};
if (rig() !== 'none') setTimeout(paint, 0);
})();
