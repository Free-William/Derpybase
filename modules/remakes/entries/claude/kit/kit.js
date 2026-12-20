/* Claude's viz-making kit. Fields, shelves, options and looks are rows; the piece supplies draw().
   VK.init(cfg) -> kit. cfg: {title, sub, foot, fields, shelves, state, options, looks, table(), onChange(kit)} */
(function(){
'use strict';
const VK = window.VK = {};
const $ = (t, a = {}, ...kids) => { const e = document.createElement(t);
  for (const [k, v] of Object.entries(a)) { if (k === 'class') e.className = v; else if (k.startsWith('on')) e.addEventListener(k.slice(2), v); else if (v !== undefined && v !== null) e.setAttribute(k, v); }
  for (const k of kids.flat()) if (k != null) e.append(k.nodeType ? k : document.createTextNode(k)); return e; };
VK.el = $;
VK.reduced = matchMedia('(prefers-reduced-motion: reduce)').matches;
VK.css = n => getComputedStyle(document.querySelector('.vk')).getPropertyValue(n).trim();
VK.series = () => [1,2,3,4,5,6,7,8].map(i => VK.css('--c' + i));
VK.fmt = (v, unit) => { if (v == null || isNaN(v)) return 'held'; const a = Math.abs(v);
  const s = a >= 1e9 ? (v/1e9).toFixed(1)+'B' : a >= 1e6 ? (v/1e6).toFixed(1)+'M' : a >= 1e4 ? (v/1e3).toFixed(0)+'k' : a >= 100 ? Math.round(v).toLocaleString() : (+v.toFixed(a < 1 ? 3 : 1)).toString();
  return unit === '$' ? '$' + s : unit ? s + ' ' + unit : s; };

/* --- sound: tiny original blips, off by default, mute remembered --- */
let ac = null; const SKEY = 'vk-sound';
const LS = {get: k => { try { return localStorage.getItem(k); } catch (e) { return null; } }, set: (k, v) => { try { localStorage.setItem(k, v); } catch (e) {} }};
VK.soundOn = () => LS.get(SKEY) === 'on';
VK.blip = (f = 660, d = .06, type = 'sine', vol = .05) => { if (!VK.soundOn()) return; try {
  ac = ac || new AudioContext(); const o = ac.createOscillator(), g = ac.createGain(); o.type = type; o.frequency.value = f;
  g.gain.setValueAtTime(vol, ac.currentTime); g.gain.exponentialRampToValueAtTime(.0001, ac.currentTime + d);
  o.connect(g).connect(ac.destination); o.start(); o.stop(ac.currentTime + d); } catch (e) {} };

/* --- hash state: look, options, shelves --- */
function readHash(){ const h = {}; location.hash.slice(1).split('&').filter(Boolean).forEach(p => { const [k, v] = p.split('='); h[decodeURIComponent(k)] = decodeURIComponent(v || ''); }); return h; }

VK.init = function(cfg){
  const kit = { cfg, state: {}, opts: {}, listeners: [] };
  const h = readHash();
  cfg.shelves.forEach(s => kit.state[s.id] = (h[s.id] !== undefined ? h[s.id].split(',').filter(Boolean) : (cfg.state[s.id] || []).slice()));
  const on = h.opt !== undefined ? new Set(h.opt.split(',').filter(Boolean)) : null;
  cfg.options.forEach(o => kit.opts[o.id] = on ? on.has(o.id) : String(o.default) === '1');
  const look = h.look || LS.get('vk-look') || 'a';
  const field = id => cfg.fields.find(f => f.id === id);
  kit.field = field;
  const root = $('div', {class: 'vk', 'data-look': look});
  document.body.append(root);
  // top bar
  const lookBtn = l => $('button', {class: 'vk-btn', 'aria-pressed': String(look === l), 'data-l': l, title: l === 'a' ? 'Look A: right rail of slide-over drawers' : 'Look B: inline pills and a radial pocket (right-click or + key)',
    onclick: () => setLook(l)}, l === 'a' ? 'Look A · Drawer' : 'Look B · Pocket');
  const sndBtn = $('button', {class: 'vk-btn', 'aria-pressed': String(VK.soundOn()), title: 'Sound (off by default; remembered)', onclick: () => {
    LS.set(SKEY, VK.soundOn() ? 'off' : 'on'); sndBtn.setAttribute('aria-pressed', String(VK.soundOn())); VK.blip(880); }}, '♪');
  const themeBtn = $('button', {class: 'vk-btn', title: 'Light / dark', onclick: () => { const d = document.documentElement;
    const dark = d.dataset.theme ? d.dataset.theme === 'dark' : matchMedia('(prefers-color-scheme: dark)').matches; d.dataset.theme = dark ? 'light' : 'dark'; kit.emit(); }}, '◐');
  const tblBtn = $('button', {class: 'vk-btn', title: 'Table view (T)', onclick: () => toggleTable()}, '▦ Table');
  root.append($('div', {class: 'vk-top'}, $('h1', {}, cfg.title), $('div', {class: 'sub'}, cfg.sub || ''),
    $('div', {class: 'vk-tb'}, lookBtn('a'), lookBtn('b'), tblBtn, themeBtn, sndBtn)));
  // pills bar (look B)
  const pills = $('div', {class: 'vk-pills'});
  root.append(pills);
  const main = $('div', {class: 'vk-main'}); root.append(main);
  const stage = $('div', {class: 'vk-stage'}); main.append(stage);
  kit.stage = stage;
  kit.canvas = $('canvas'); stage.append(kit.canvas);
  kit.legend = $('div', {class: 'vk-legend'}); stage.append(kit.legend);
  kit.hover = $('div', {class: 'vk-hover', role: 'status'}); stage.append(kit.hover);
  const table = $('div', {class: 'vk-table', role: 'dialog', 'aria-label': 'Table view'}); stage.append(table);
  const toast = $('div', {class: 'vk-toast', role: 'status'}); stage.append(toast);
  kit.toast = (msg) => { toast.textContent = msg; toast.classList.add('on'); clearTimeout(kit._tt); kit._tt = setTimeout(() => toast.classList.remove('on'), 1800); };
  // rail + drawers (look A)
  const rail = $('div', {class: 'vk-rail', role: 'toolbar', 'aria-orientation': 'vertical'}); main.append(rail);
  const drawers = {};
  [['fields', '⊞', 'Fields from the semantic layer'], ['shelves', '☰', 'Shelves: what the viz is built from'], ['options', '✦', 'Options: every idea as a switch']].forEach(([id, ico, t]) => {
    const d = $('div', {class: 'vk-drawer', id: 'vk-d-' + id, 'aria-label': t}); main.append(d); drawers[id] = d;
    const b = $('button', {title: t, 'aria-label': t, 'aria-expanded': 'false', 'aria-controls': d.id, onclick: () => {
      const open = !d.classList.contains('open'); Object.values(drawers).forEach(x => x.classList.remove('open')); rail.querySelectorAll('button').forEach(x => x.setAttribute('aria-expanded', 'false'));
      if (open) { d.classList.add('open'); b.setAttribute('aria-expanded', 'true'); } VK.blip(open ? 520 : 390); }}, ico);
    rail.append(b);
  });
  root.append($('div', {class: 'vk-foot', html: ''}));
  root.lastChild.innerHTML = cfg.foot || '';
  // tooltip for chips
  const tip = $('div', {class: 'vk-tip', role: 'tooltip'}); document.body.append(tip);
  function showTip(f, x, y){ tip.innerHTML = ''; tip.append($('b', {}, f.label), f.meaning || '');
    const m = $('div', {class: 'meta'}); [['Kind', f.role], ['Unit', f.unit], ['Grain', f.grain], ['Source', f.source], ['Dataset', f.dataset], ['Sensitivity', f.sensitivity]].forEach(([k, v]) => { if (v) m.append($('span', {}, k), $('span', {}, v)); });
    tip.append(m); tip.style.left = Math.min(x + 12, innerWidth - 310) + 'px'; tip.style.top = (y + 14) + 'px'; tip.classList.add('on'); }
  const hideTip = () => tip.classList.remove('on');

  // chips + drag
  let dragId = null;
  function chip(f, shelfId){
    const c = $('span', {class: 'vk-chip' + (shelfId ? ' placed' : ''), tabindex: '0', draggable: 'true', role: 'button', 'data-role': f.role, 'data-id': f.id,
      'aria-label': f.label + ' (' + f.role + ')' + (shelfId ? ' on ' + shelfId : ''), 'aria-haspopup': 'menu'},
      $('span', {class: 'ico', 'aria-hidden': 'true'}, f.role === 'measure' ? '#' : f.role === 'time' ? '◷' : 'Ab'), f.label);
    if (shelfId) c.append($('button', {class: 'x', title: 'Remove', 'aria-label': 'Remove ' + f.label, onclick: e => { e.stopPropagation(); remove(shelfId, f.id); }}, '×'));
    c.addEventListener('dragstart', e => { dragId = f.id; e.dataTransfer.setData('text/plain', f.id); hideTip(); wants(f, true); });
    c.addEventListener('dragend', () => wants(null, false));
    c.addEventListener('mouseenter', e => showTip(f, e.clientX, e.clientY));
    c.addEventListener('mousemove', e => showTip(f, e.clientX, e.clientY));
    c.addEventListener('mouseleave', hideTip);
    c.addEventListener('focus', () => { const r = c.getBoundingClientRect(); showTip(f, r.left, r.bottom); });
    c.addEventListener('blur', hideTip);
    c.addEventListener('keydown', e => { if (e.key === 'Enter' || e.key === ' ') { e.preventDefault(); const r = c.getBoundingClientRect(); pocket(r.left + r.width / 2, r.top + r.height / 2, f); }
      if ((e.key === 'Delete' || e.key === 'Backspace') && shelfId) remove(shelfId, f.id); });
    c.addEventListener('click', e => { if (e.target.classList.contains('x')) return; const r = c.getBoundingClientRect(); pocket(r.left + r.width / 2, r.top + r.height / 2, f); });
    return c;
  }
  const accepts = (s, f) => s.accepts === 'any' || s.accepts.split('|').includes(f.role);
  function wants(f, on){ root.querySelectorAll('.vk-shelf').forEach(el => { const s = cfg.shelves.find(x => x.id === el.dataset.shelf); el.classList.toggle('want', !!(on && f && accepts(s, f))); }); }
  function place(shelfId, fid){ const s = cfg.shelves.find(x => x.id === shelfId), f = field(fid);
    if (!s || !f) return;
    if (!accepts(s, f)) { kit.toast(s.label + ' takes ' + s.accepts.replace('|', ' or ') + ' fields; ' + f.label + ' is a ' + f.role); VK.blip(180, .12, 'square', .03); return; }
    let cur = kit.state[shelfId].filter(x => x !== fid); cur.push(fid); if (s.max) cur = cur.slice(-s.max);
    Object.keys(kit.state).forEach(k => { if (k !== shelfId && cfg.shelves.find(x => x.id === k).exclusive) kit.state[k] = kit.state[k].filter(x => x !== fid); });
    kit.state[shelfId] = cur; kit.fresh = fid; VK.blip(740); kit.toast(f.label + ' → ' + s.label); kit.emit(); }
  function remove(shelfId, fid){ kit.state[shelfId] = kit.state[shelfId].filter(x => x !== fid); VK.blip(330); kit.emit(); }
  kit.place = place; kit.remove = remove;
  function shelfEl(s){
    const el = $('div', {class: 'vk-shelf', 'data-shelf': s.id, title: s.help || ''}, $('span', {class: 'lab'}, s.label));
    kit.state[s.id].forEach(id => { const f = field(id); if (f) { const c = chip(f, s.id); if (kit.fresh === id) c.classList.add('fresh'); el.append(c); } });
    if (!kit.state[s.id].length) el.append($('span', {class: 'vk-hint'}, s.empty || 'drop a field'));
    el.addEventListener('dragover', e => { const f = field(dragId); if (f && accepts(s, f)) { e.preventDefault(); el.classList.add('over'); } });
    el.addEventListener('dragleave', () => el.classList.remove('over'));
    el.addEventListener('drop', e => { e.preventDefault(); el.classList.remove('over'); place(s.id, e.dataTransfer.getData('text/plain')); });
    return el;
  }
  // radial pocket: field -> shelves, or (hub) -> fields
  const pk = $('div', {class: 'vk-pocket', role: 'menu'}); document.body.append(pk);
  function closePocket(){ pk.classList.remove('open'); setTimeout(() => { if (!pk.classList.contains('open')) pk.innerHTML = ''; }, 250); }
  function pocket(x, y, f){
    pk.innerHTML = ''; pk.style.left = x + 'px'; pk.style.top = y + 'px';
    const items = f ? cfg.shelves.filter(s => accepts(s, f)).map(s => ({label: (kit.state[s.id].includes(f.id) ? '✓ ' : '') + s.label, go: () => kit.state[s.id].includes(f.id) ? remove(s.id, f.id) : place(s.id, f.id)}))
                    : cfg.fields.map(ff => ({label: ff.label, go: () => setTimeout(() => pocket(x, y, ff), 30)}));
    const R = Math.max(70, 22 * items.length);
    pk.append($('button', {class: 'hub', title: 'Close', onclick: closePocket}, '×'));
    items.slice(0, 14).forEach((it, i, a) => { const ang = -Math.PI / 2 + i * 2 * Math.PI / a.length;
      const b = $('button', {role: 'menuitem', onclick: () => { closePocket(); it.go(); }}, it.label);
      b.style.left = (Math.cos(ang) * R) + 'px'; b.style.top = (Math.sin(ang) * R * .8) + 'px'; b.style.transitionDelay = (VK.reduced ? 0 : i * 18) + 'ms'; pk.append(b); });
    // keep on screen
    const pad = R + 90; pk.style.left = Math.max(pad, Math.min(innerWidth - pad, x)) + 'px'; pk.style.top = Math.max(R + 20, Math.min(innerHeight - R - 20, y)) + 'px';
    requestAnimationFrame(() => { pk.classList.add('open'); const first = pk.querySelector('[role=menuitem]'); first && first.focus(); });
    VK.blip(600, .05, 'triangle');
  }
  kit.pocket = pocket;
  addEventListener('keydown', e => { if (e.key === 'Escape') { closePocket(); table.classList.remove('on'); }
    if (e.target.tagName === 'INPUT') return;
    if (e.key === '+' && root.dataset.look === 'b') { const r = stage.getBoundingClientRect(); pocket(r.left + r.width / 2, r.top + r.height / 2, null); }
    if (e.key === 't' || e.key === 'T') toggleTable(); });
  stage.addEventListener('contextmenu', e => { if (root.dataset.look !== 'b') return; e.preventDefault(); pocket(e.clientX, e.clientY, null); });
  let lp; stage.addEventListener('pointerdown', e => { if (e.pointerType === 'touch' && root.dataset.look === 'b') lp = setTimeout(() => pocket(e.clientX, e.clientY, null), 550); });
  stage.addEventListener('pointerup', () => clearTimeout(lp)); stage.addEventListener('pointermove', () => clearTimeout(lp));
  document.addEventListener('pointerdown', e => { if (!pk.contains(e.target)) closePocket(); });

  function renderUI(){
    // drawers
    const df = drawers.fields; df.innerHTML = ''; df.append($('h2', {}, 'Fields · semantic layer'), $('div', {style: 'font-size:12px;color:var(--ink2)'}, cfg.layerNote || 'Hover a chip for its source. Drag it to a shelf, or press Enter on it.'));
    const fl = $('div', {class: 'vk-fields'});
    ['dim', 'time', 'measure'].forEach(role => { const fs = cfg.fields.filter(f => f.role === role); if (!fs.length) return;
      fl.append($('div', {class: 'grp'}, role === 'dim' ? 'Dimensions' : role === 'time' ? 'Time' : 'Measures')); fs.forEach(f => fl.append(chip(f))); });
    df.append(fl);
    const ds = drawers.shelves; ds.innerHTML = ''; ds.append($('h2', {}, 'Shelves')); cfg.shelves.forEach(s => ds.append(shelfEl(s)));
    const dop = drawers.options; dop.innerHTML = ''; dop.append($('h2', {}, 'Options · ideas as switches'));
    cfg.options.forEach(o => dop.append(optRow(o)));
    // pills (look B)
    pills.innerHTML = '';
    cfg.shelves.forEach(s => pills.append(shelfEl(s)));
    pills.append($('button', {class: 'vk-btn', title: 'Open the field pocket (+ or right-click the viz)', onclick: e => { const r = e.target.getBoundingClientRect(); pocket(r.left + 20, r.bottom + 90, null); }}, '+ fields'));
    const ob = $('button', {class: 'vk-btn', title: 'Options', onclick: e => { const r = e.target.getBoundingClientRect();
      pk.innerHTML = ''; const RR = Math.max(80, 20 * cfg.options.length); pk.style.left = Math.max(RR + 90, Math.min(innerWidth - RR - 90, r.left)) + 'px'; pk.style.top = Math.max(RR + 20, Math.min(innerHeight - RR - 20, r.bottom + RR)) + 'px';
      pk.append($('button', {class: 'hub', onclick: closePocket}, '×'));
      cfg.options.forEach((o, i, a) => { const ang = -Math.PI / 2 + i * 2 * Math.PI / a.length, R = Math.max(80, 20 * a.length);
        const b = $('button', {role: 'menuitemcheckbox', 'aria-checked': String(kit.opts[o.id]), title: o.what, onclick: () => { setOpt(o.id, !kit.opts[o.id]); b.setAttribute('aria-checked', String(kit.opts[o.id])); b.textContent = (kit.opts[o.id] ? '● ' : '○ ') + o.label; }}, (kit.opts[o.id] ? '● ' : '○ ') + o.label);
        b.style.left = Math.cos(ang) * R + 'px'; b.style.top = Math.sin(ang) * R * .8 + 'px'; pk.append(b); });
      requestAnimationFrame(() => pk.classList.add('open')); }}, '✦ options');
    pills.append(ob);
    kit.fresh = null;
  }
  function optRow(o){ const id = 'vk-o-' + o.id; const inp = $('input', {type: 'checkbox', id}); inp.checked = kit.opts[o.id];
    inp.addEventListener('change', () => setOpt(o.id, inp.checked));
    return $('label', {class: 'vk-opt', for: id}, inp, $('span', {style: 'flex:1'}, o.label, $('small', {}, o.what)), $('span', {class: 'who', title: 'Where the idea came from'}, o.credit || '')); }
  function setOpt(id, v){ kit.opts[id] = v; VK.blip(v ? 700 : 420); kit.emit(); }
  kit.setOpt = setOpt;
  function setLook(l){ root.dataset.look = l; LS.set('vk-look', l); root.querySelectorAll('[data-l]').forEach(b => b.setAttribute('aria-pressed', String(b.dataset.l === l))); VK.blip(l === 'a' ? 500 : 800); kit.emit(); }
  function toggleTable(){ const on = !table.classList.contains('on'); table.innerHTML = '';
    if (on && cfg.table) { const t = cfg.table(kit); const tb = $('table');
      tb.append($('thead', {}, $('tr', {}, t.cols.map(c => $('th', {}, c)))));
      const body = $('tbody'); t.rows.slice(0, 2000).forEach(r => body.append($('tr', {}, r.map(v => $('td', {class: typeof v === 'number' ? 'n' : ''}, typeof v === 'number' ? VK.fmt(v) : String(v))))));
      tb.append(body); table.append($('div', {style: 'display:flex;justify-content:space-between'}, $('b', {}, t.title || 'Table view'), $('button', {class: 'vk-btn', onclick: () => table.classList.remove('on')}, 'Close (Esc)')), tb); }
    table.classList.toggle('on', on); }
  function writeHash(){ const p = ['look=' + root.dataset.look, 'opt=' + Object.keys(kit.opts).filter(k => kit.opts[k]).join(',')];
    Object.entries(kit.state).forEach(([k, v]) => p.push(encodeURIComponent(k) + '=' + v.join(','))); try { history.replaceState(null, '', '#' + p.join('&')); } catch (e) {} }
  kit.look = () => root.dataset.look;
  kit.on = fn => kit.listeners.push(fn);
  kit.emit = () => { renderUI(); writeHash(); kit.listeners.forEach(fn => fn(kit)); };
  // canvas sizing
  kit.ctx = kit.canvas.getContext('2d');
  kit.size = () => { const r = stage.getBoundingClientRect(), d = devicePixelRatio || 1; kit.W = r.width; kit.H = r.height;
    if (kit.canvas.width !== Math.round(r.width * d) || kit.canvas.height !== Math.round(r.height * d)) { kit.canvas.width = Math.round(r.width * d); kit.canvas.height = Math.round(r.height * d); }
    kit.ctx.setTransform(d, 0, 0, d, 0, 0); };
  new ResizeObserver(() => { kit.size(); kit.listeners.forEach(fn => fn(kit)); }).observe(stage);
  kit.showHover = (x, y, html) => { const hv = kit.hover; if (!html) { hv.classList.remove('on'); return; } hv.innerHTML = html; hv.classList.add('on');
    const w = hv.offsetWidth, hh = hv.offsetHeight; hv.style.left = Math.min(kit.W - w - 6, x + 14) + 'px'; hv.style.top = Math.max(4, Math.min(kit.H - hh - 6, y + 14)) + 'px'; };
  kit.setLegend = (items, onToggle) => { kit.legend.innerHTML = ''; items.forEach(it => { const s = $('span', {class: it.off ? 'off' : '', tabindex: '0', role: 'button', 'aria-pressed': String(!it.off), title: 'Show or hide ' + it.label},
    $('i', {style: 'background:' + it.color}), it.label + (it.n != null ? ' · ' + VK.fmt(it.n) : ''));
    const go = () => { onToggle && onToggle(it.key); VK.blip(it.off ? 650 : 450); }; s.addEventListener('click', go); s.addEventListener('keydown', e => { if (e.key === 'Enter' || e.key === ' ') { e.preventDefault(); go(); } }); kit.legend.append(s); }); };
  setTimeout(() => { kit.size(); kit.emit(); }, 0);
  return kit;
};
VK.esc = s => String(s).replace(/[&<>"']/g, c => ({'&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;'}[c]));
/* seeded random for honest, repeatable synthetic touches */
VK.rng = seed => () => { seed |= 0; seed = seed + 0x6D2B79F5 | 0; let t = Math.imul(seed ^ seed >>> 15, 1 | seed); t = t + Math.imul(t ^ t >>> 7, 61 | t) ^ t; return ((t ^ t >>> 14) >>> 0) / 4294967296; };
VK.ease = t => t < .5 ? 4 * t * t * t : 1 - Math.pow(-2 * t + 2, 3) / 2;
})();
