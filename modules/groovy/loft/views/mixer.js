// SPDX-License-Identifier: Apache-2.0
// DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
//
// Groovy, the mixer: one strip per strips row. Level, pan and the three tone bands are columns of that row; the
// effects are inserts rows (their dials are tall params rows, drawn from the control rows of panel "unit:<kind>"); a
// send is a routes row and the output picker rewrites the strip's main routes row. Nothing here touches the sound:
// it edits rows, and the core's engine follows. Meters read the engine back (LOFT.meter) once a frame.
'use strict';
(function(){
const LOFT = window.LOFT, FEEL = window.FEEL; if (!LOFT) return;
// rows are read through LOFT.all, which always sees the live tables (a refused edit swaps the store's tables for the old ones)
const T = t => LOFT.all(t, {});
const h = LOFT.h, KINDS = [['channel', 'Channels'], ['group', 'Groups'], ['send', 'Sends'], ['master', 'Master']];
const S = id => LOFT.find('strips', {strip: id}), nameOf = id => (S(id) || {}).name || id;
const insertsOf = id => LOFT.all('inserts', {strip: id}).sort((a, b) => a.slot - b.slot);
const sendsOf = id => T('routes').filter(r => r.from === id && r.kind === 'send');
const mainOf = id => T('routes').find(r => r.from === id && r.kind === 'main');
const unitName = u => (LOFT.find('units', {unit: u}) || {}).name || u;
const db = v => v > 0.00001 ? 20 * Math.log10(v) : -Infinity, dbText = v => isFinite(db(v)) ? (db(v) >= 0 ? '+' : '') + db(v).toFixed(1) + ' dB' : '−∞ dB';
const frac = v => LOFT.clamp((db(v) + 54) / 60, 0, 1); // −54 dB at the foot, +6 dB at the top

// ---- row edits shared with the routing view (LOFT.mix)
// A starting value for a new unit's dial: what a shipped insert of that unit has, else the middle of the dial's range.
function startValue(unit, c, strip){ if (c.param === 'mix' && (S(strip) || {}).kind === 'send') return 1;
  const like = LOFT.SHIPPED.inserts.find(i => i.unit === unit), p = like && LOFT.SHIPPED.params.find(x => x.owner === like.strip + '#' + like.slot && x.param === c.param); if (p) return +p.value;
  const lo = +c.lo, hi = +c.hi, st = +c.step, mid = c.curve === 'log' ? Math.sqrt(lo * hi) : (lo + hi) / 2; return +(Math.round(mid / st) * st).toFixed(4); }
function addInsert(strip, unit){ const used = new Set(insertsOf(strip).map(i => +i.slot)); let slot = 1; while (used.has(slot)) slot++;
  if (slot > 8){ LOFT.toast(nameOf(strip) + ' has all 8 effect slots full'); FEEL.play('refuse'); return null; }
  if (!LOFT.find('units', {unit})){ LOFT.toast('There is no effect called ' + unit); FEEL.play('refuse'); return null; }
  const ok = LOFT.edit(unitName(unit) + ' added to ' + nameOf(strip), R => { R.inserts.push({strip, slot: String(slot), unit, on: '1'});
    R.controls.filter(c => c.panel === 'unit:' + unit).forEach(c => R.params.push({owner: strip + '#' + slot, param: c.param, value: String(startValue(unit, c, strip))})); });
  if (ok){ FEEL.play('snap'); return strip + '#' + slot; } return null; }
function removeInsert(key){ const [strip, slot] = key.split('#'), x = LOFT.find('inserts', {strip, slot}); if (!x) return false;
  const ok = LOFT.edit(unitName(x.unit) + ' removed from ' + nameOf(strip), R => { const drop = (t, f) => { for (let i = R[t].length - 1; i >= 0; i--) if (f(R[t][i])) R[t].splice(i, 1); };
    drop('inserts', r => r.strip === strip && String(r.slot) === String(slot)); drop('params', r => r.owner === key); drop('automation', r => r.owner === key); });
  if (ok) FEEL.play('unsnap'); return ok; }
// two effects of one strip change places: the slot numbers swap, and so do the owners of their dials and automation
function swapSlots(strip, a, b){ const A = strip + '#' + a, B = strip + '#' + b, xa = LOFT.find('inserts', {strip, slot: a}); if (!xa || String(a) === String(b)) return false;
  const ok = LOFT.edit(unitName(xa.unit) + ' moved to slot ' + b + ' on ' + nameOf(strip), R => { const sw = o => o === A ? B : o === B ? A : o;
    R.inserts.forEach(r => { if (r.strip === strip) r.slot = String(r.slot) === String(a) ? String(b) : String(r.slot) === String(b) ? String(a) : r.slot; });
    R.params.forEach(r => { r.owner = sw(r.owner); }); R.automation.forEach(r => { r.owner = sw(r.owner); }); });
  if (ok) FEEL.play('snap'); return ok; }
function toggleInsert(key){ const [strip, slot] = key.split('#'), x = LOFT.find('inserts', {strip, slot}); if (!x) return;
  LOFT.edit(unitName(x.unit) + ' on ' + nameOf(strip) + (x.on === '1' ? ' bypassed' : ' switched on'), R => { const r = R.inserts.find(i => i.strip === strip && String(i.slot) === String(slot)); r.on = r.on === '1' ? '0' : '1'; }); FEEL.play('toggle'); }
function addSend(from, to, amount){ if (LOFT.find('routes', {from, to})){ LOFT.toast(nameOf(from) + ' already goes to ' + nameOf(to)); FEEL.play('refuse'); return false; }
  const ok = LOFT.edit(nameOf(from) + ' sends to ' + nameOf(to), R => R.routes.push({from, to, kind: 'send', amount: String(amount == null ? .25 : amount)})); if (ok) FEEL.play('snap'); return ok; }
function removeRoute(from, to){ const r = LOFT.find('routes', {from, to}); if (!r) return false;
  if (r.kind === 'main'){ LOFT.toast(nameOf(from) + ' needs one way out. Point it somewhere else instead of removing it'); FEEL.play('refuse'); return false; }
  const ok = LOFT.edit(nameOf(from) + ' no longer sends to ' + nameOf(to), R => { const i = R.routes.findIndex(x => x.from === from && x.to === to); R.routes.splice(i, 1); const o = 'route:' + from + '>' + to; for (let j = R.automation.length - 1; j >= 0; j--) if (R.automation[j].owner === o) R.automation.splice(j, 1); });
  if (ok) FEEL.play('unsnap'); return ok; }
// the strip's main route goes somewhere else; the rules refuse a circle or a channel as the target, in words
function setOutput(from, to){ const m = mainOf(from); if (!m || m.to === to) return false;
  if (LOFT.find('routes', {from, to})){ LOFT.toast(nameOf(from) + ' already sends to ' + nameOf(to) + '. Remove that send first'); FEEL.play('refuse'); return false; }
  const ok = LOFT.edit(nameOf(from) + ' plays into ' + nameOf(to), R => { R.routes.find(r => r.from === from && r.kind === 'main').to = to; }); if (ok) FEEL.play('snap'); return ok; }
function flip(id, col){ const s = S(id); if (!s) return; LOFT.edit(s.name + (col === 'mute' ? (s.mute === '1' ? ' unmuted' : ' muted') : (s.solo === '1' ? ' solo off' : ' solo')), R => { const r = R.strips.find(x => x.strip === id); r[col] = r[col] === '1' ? '0' : '1'; }); FEEL.play('toggle'); }
const anySolo = () => T('strips').some(s => s.kind === 'channel' && s.solo === '1');
const audible = s => s.mute !== '1' && !(s.kind === 'channel' && anySolo() && s.solo !== '1');
LOFT.mix = {addInsert, removeInsert, swapSlots, toggleInsert, addSend, removeRoute, setOutput, flip, audible, nameOf, unitName, dbText};

LOFT.view('mixer', body => {
  let cur = null; // the insert whose dials are open, as 'strip#slot'
  const strips = h('div.mx-strips', {role: 'group', 'aria-label': 'Mixer strips'}), fx = h('aside.mx-fx', {'aria-label': 'Effect dials'});
  body.classList.add('mx-body'); body.appendChild(strips); body.appendChild(fx);
  const M = {}; // per strip: the meter's elements and its held peak
  const ctlRow = (panel, param) => T('controls').find(c => c.panel === panel && c.param === param);
  const sig = () => JSON.stringify([T('strips').map(s => [s.strip, s.name, s.kind, s.color, s.order]), T('inserts').map(i => [i.strip, i.slot, i.unit]), T('routes').map(r => [r.from, r.to, r.kind]), T('units').length]);
  let drawn = '';

  function stripMenu(id){ const s = S(id), sends = T('strips').filter(x => x.kind === 'send' && x.strip !== id && !LOFT.find('routes', {from: id, to: x.strip}));
    return {head: s.name, items: [{t: 'Mute', tick: s.mute === '1', run: () => flip(id, 'mute')}, s.kind === 'channel' ? {t: 'Solo', tick: s.solo === '1', run: () => flip(id, 'solo')} : null, s.kind === 'channel' && LOFT.cross ? LOFT.cross.item(id) : null, '-']
      .concat(T('units').map(u => ({t: 'Add ' + u.name, hint: 'effect', run: () => { const k = addInsert(id, u.unit); if (k) open(k); }})))
      .concat(s.kind === 'master' || s.kind === 'send' ? [] : ['-'].concat(sends.length ? sends.map(x => ({t: 'Send to ' + x.name, run: () => addSend(id, x.strip)})) : [{t: 'Send to…', off: true, why: s.name + ' already sends to every send strip'}]))}; }
  function slotMenu(key){ const [strip, slot] = key.split('#'), x = LOFT.find('inserts', {strip, slot}), list = insertsOf(strip), i = list.findIndex(r => String(r.slot) === String(slot)); if (!x) return null;
    return {head: unitName(x.unit) + ' on ' + nameOf(strip), items: [{t: 'Show its dials', run: () => open(key)}, {t: 'Bypass', tick: x.on !== '1', run: () => toggleInsert(key)}, '-',
      {t: 'Move earlier', off: i === 0, why: 'It is already first in the chain', run: () => { const o = list[i - 1].slot; if (swapSlots(strip, slot, o)) open(strip + '#' + o, true); }},
      {t: 'Move later', off: i === list.length - 1, why: 'It is already last in the chain', run: () => { const o = list[i + 1].slot; if (swapSlots(strip, slot, o)) open(strip + '#' + o, true); }}, '-',
      {t: 'Remove', run: () => { if (cur === key) cur = null; removeInsert(key); }}]}; }
  function open(key, quiet){ cur = key; paintFx(); strips.querySelectorAll('.mx-pill').forEach(p => p.setAttribute('aria-pressed', String(p.dataset.key === key))); if (!quiet) FEEL.play('open'); }

  function strip(s){ const id = s.strip, el = h('div.mx-strip', {'data-strip': id, 'data-kind': s.kind, role: 'group', 'aria-label': s.name + ' strip'}); el.style.setProperty('--c', s.color);
    const lensRow = (col) => () => { const r = S(id); if (r) LOFT.lens({table: 'strips', key: 'strip=' + id, col, value: r[col]}); };
    const nameB = h('button.mx-name', {type: 'button', title: s.name + ': a ' + s.kind + ' strip. Arrow keys move between strips; the menu key adds effects and sends', onclick: () => { LOFT.select('strip', id); if (s.kind === 'channel') LOFT.select('track', id); },
      onfocus: lensRow('name'), onpointerenter: lensRow('name')}, h('i.mx-chip'), h('span', {text: s.name}));
    nameB.addEventListener('keydown', e => { if (e.key !== 'ArrowLeft' && e.key !== 'ArrowRight' && e.key !== 'Home' && e.key !== 'End') return; const all = [...strips.querySelectorAll('.mx-name')], i = all.indexOf(nameB), j = e.key === 'Home' ? 0 : e.key === 'End' ? all.length - 1 : LOFT.clamp(i + (e.key === 'ArrowLeft' ? -1 : 1), 0, all.length - 1); e.preventDefault(); all[j].focus(); all[j].scrollIntoView({block: 'nearest', inline: 'nearest'}); });
    LOFT.menuOn(nameB, () => stripMenu(id)); el.appendChild(nameB);
    // effects: one pill per inserts row, in slot order
    const ins = h('div.mx-ins', {role: 'group', 'aria-label': s.name + ' effects'});
    insertsOf(id).forEach(x => { const key = id + '#' + x.slot, show = () => LOFT.lens({table: 'inserts', key: 'strip=' + id + ' · slot=' + x.slot, col: 'unit', value: x.unit, note: (LOFT.find('inserts', {strip: id, slot: x.slot}) || {}).on === '1' ? 'on' : 'bypassed'});
      const row = h('div.mx-slot', {'data-key': key, draggable: 'true'},
        h('button.mx-dot', {type: 'button', 'data-key': key, 'aria-pressed': String(x.on === '1'), 'aria-label': unitName(x.unit) + ' on ' + s.name + ': on', title: 'Switch this effect on or off', onclick: () => toggleInsert(key), onfocus: show}),
        h('button.mx-pill', {type: 'button', 'data-key': key, 'aria-pressed': String(cur === key), title: unitName(x.unit) + ': press for its dials, drag to reorder, right-click for more', onclick: () => open(key), onfocus: show, onpointerenter: show}, unitName(x.unit)));
      LOFT.menuOn(row, () => slotMenu(key));
      row.addEventListener('dragstart', e => { e.dataTransfer.setData('application/x-loft', JSON.stringify({kind: 'slot', id: key})); e.dataTransfer.effectAllowed = 'move'; row.classList.add('drag'); });
      row.addEventListener('dragend', () => row.classList.remove('drag'));
      ins.appendChild(row); });
    ins.appendChild(h('button.mx-add', {type: 'button', 'aria-haspopup': 'menu', 'aria-label': 'Add an effect to ' + s.name, title: 'Add an effect', onclick: e => { const r = e.currentTarget.getBoundingClientRect(); LOFT.menu(r.left, r.bottom + 2, {head: 'Add to ' + s.name, items: T('units').map(u => ({t: u.name, hint: u.about.length > 34 ? '' : u.about, run: () => { const k = addInsert(id, u.unit); if (k) open(k); }}))}); }}, '+ effect'));
    el.appendChild(ins);
    // tone and pan: columns of the strips row
    el.appendChild(h('div.mx-tone', {}, ['high', 'mid', 'low', 'pan'].map(p => LOFT.control(ctlRow('strip', p), 'strip:' + id, {who: s.name}))));
    // sends: one small knob per send route from this strip
    if (s.kind !== 'master' && s.kind !== 'send'){ const sd = h('div.mx-sends', {role: 'group', 'aria-label': s.name + ' sends'});
      sendsOf(id).forEach(r => { const k = LOFT.control(Object.assign({}, ctlRow('route', 'amount'), {label: nameOf(r.to), tip: 'How much of ' + s.name + ' is sent to ' + nameOf(r.to)}), 'route:' + id + '>' + r.to, {who: s.name + ' send to ' + nameOf(r.to)}); k.classList.add('mx-send'); k.style.setProperty('--c', (S(r.to) || {}).color || '');
        LOFT.menuOn(k, () => ({head: s.name + ' → ' + nameOf(r.to), items: [{t: 'Remove this send', run: () => removeRoute(id, r.to)}]})); sd.appendChild(k); });
      const free = T('strips').filter(x => x.kind === 'send' && !LOFT.find('routes', {from: id, to: x.strip}));
      if (free.length) sd.appendChild(h('button.mx-add', {type: 'button', 'aria-haspopup': 'menu', 'aria-label': 'Add a send from ' + s.name, title: 'Send some of this strip to a send strip', onclick: e => { const r = e.currentTarget.getBoundingClientRect(); LOFT.menu(r.left, r.bottom + 2, {head: 'Send ' + s.name + ' to', items: free.map(x => ({t: x.name, run: () => addSend(id, x.strip)}))}); }}, '+ send'));
      el.appendChild(sd); }
    // level and meter
    const fill = h('i.mx-rms'), peak = h('i.mx-peak'), clip = h('i.mx-clip', {title: 'Lights when this strip goes over full level'}), num = h('output.mx-num', {'aria-hidden': 'true'});
    const fader = LOFT.control(ctlRow('strip', 'level'), 'strip:' + id, {who: s.name});
    el.appendChild(h('div.mx-level', {}, fader, h('div.mx-meter', {role: 'img', 'aria-label': s.name + ' level meter'}, clip, h('span.mx-bar', {}, fill, peak)), num));
    M[id] = {el, fill, peak, clip, num, hold: 0, holdT: 0, clipT: 0, last: ''};
    if (s.kind === 'master'){ const gr = h('i'), grn = h('output', {'aria-hidden': 'true'}), cv = h('canvas', {width: 132, height: 44, 'aria-hidden': 'true'});
      el.appendChild(h('div.mx-master', {}, h('div.mx-gr', {title: 'How hard the limiter is holding the peaks down'}, h('span', {text: 'Limiter'}), h('span.mx-grbar', {}, gr), grn), h('div.mx-spec', {role: 'img', 'aria-label': 'Spectrum of the whole mix'}, cv, h('small', {text: 'low · high'}))));
      M[id].gr = gr; M[id].grn = grn; M[id].cv = cv; }
    // mute, solo, output
    const mute = h('button.mx-ms.mx-mute', {type: 'button', 'data-col': 'mute', 'aria-pressed': 'false', 'aria-label': 'Mute ' + s.name, title: 'Mute', onclick: () => flip(id, 'mute'), onfocus: lensRow('mute'), onpointerenter: lensRow('mute')}, 'M');
    const solo = s.kind === 'channel' ? h('button.mx-ms.mx-solo', {type: 'button', 'data-col': 'solo', 'aria-pressed': 'false', 'aria-label': 'Solo ' + s.name, title: 'Solo: only soloed channels play (solo wins over mute elsewhere)', onclick: () => flip(id, 'solo'), onfocus: lensRow('solo'), onpointerenter: lensRow('solo')}, 'S') : null;
    el.appendChild(h('div.mx-btns', {}, mute, solo));
    if (s.kind !== 'master'){ const showOut = () => { const m = mainOf(id); if (m) LOFT.lens({table: 'routes', key: 'from=' + id + ' · to=' + m.to, col: 'kind', value: 'main', note: 'where this strip plays into'}); };
      const out = h('select.mx-out', {'aria-label': s.name + ' plays into', title: 'Where this strip plays into (its main route)', onchange: () => { if (!setOutput(id, out.value)) light(); }, onfocus: showOut, onpointerenter: showOut},
        T('strips').filter(x => x.kind !== 'channel' && x.strip !== id).map(x => h('option', {value: x.strip, text: '→ ' + x.name})));
      el.appendChild(out); }
    // a unit (from the browser) or one of this strip's own effects dropped here
    el.addEventListener('dragover', e => { if ([...e.dataTransfer.types].includes('application/x-loft')){ e.preventDefault(); el.classList.add('drop'); } });
    el.addEventListener('dragleave', e => { if (!el.contains(e.relatedTarget)) el.classList.remove('drop'); });
    el.addEventListener('drop', e => { el.classList.remove('drop'); let d = null; try { d = JSON.parse(e.dataTransfer.getData('application/x-loft')); } catch (err) {} if (!d) return; e.preventDefault();
      if (d.kind === 'unit'){ const k = addInsert(id, d.id); if (k) open(k); }
      else if (d.kind === 'slot'){ const [st, sl] = d.id.split('#'), over = e.target.closest('.mx-slot');
        if (st !== id){ LOFT.toast('An effect stays on its strip. Add a ' + unitName((LOFT.find('inserts', {strip: st, slot: sl}) || {}).unit) + ' here from the + effect menu'); FEEL.play('refuse'); }
        else if (over && over.dataset.key !== d.id){ const to = over.dataset.key.split('#')[1]; if (swapSlots(id, sl, to) && cur) open(cur === d.id ? id + '#' + to : cur === id + '#' + to ? d.id : cur, true); } }
      else { LOFT.toast('A mixer strip takes effects. That is a ' + d.kind); FEEL.play('refuse'); } });
    return el; }

  function build(){ const act = document.activeElement, fk = act && strips.contains(act) ? (act.dataset.key ? '[data-key="' + act.dataset.key + '"].' + act.className.split(' ')[0] : act.dataset.owner ? '[data-owner="' + act.dataset.owner + '"][data-param="' + act.dataset.param + '"]' : null) : null, sx = strips.scrollLeft;
    while (strips.firstChild) strips.removeChild(strips.firstChild); for (const k in M) delete M[k];
    KINDS.forEach(([kind, label]) => { const rows = T('strips').filter(s => s.kind === kind).sort((a, b) => a.order - b.order); if (!rows.length) return;
      strips.appendChild(h('div.mx-group', {'data-kind': kind, role: 'group', 'aria-label': label}, h('h3', {text: label}), h('div.mx-row', {}, rows.map(strip)))); });
    drawn = sig(); strips.scrollLeft = sx; if (cur && !LOFT.find('inserts', {strip: cur.split('#')[0], slot: cur.split('#')[1]})) cur = null;
    light(); paintFx(); if (fk){ const t = strips.querySelector(fk); if (t) t.focus({preventScroll: true}); } }
  // the parts that change without the strips changing shape: mute, solo, bypass dots, outputs, the selected strip
  function light(){ T('strips').forEach(s => { const m = M[s.strip]; if (!m) return; const el = m.el;
      el.classList.toggle('sel', LOFT.sel.strip === s.strip); el.classList.toggle('quiet', !audible(s));
      el.querySelectorAll('.mx-ms').forEach(b => b.setAttribute('aria-pressed', String(s[b.dataset.col] === '1')));
      const out = el.querySelector('.mx-out'), mn = mainOf(s.strip); if (out && mn) out.value = mn.to; });
    strips.querySelectorAll('.mx-dot').forEach(d => { const [st, sl] = d.dataset.key.split('#'), x = LOFT.find('inserts', {strip: st, slot: sl}); if (!x) return; d.setAttribute('aria-pressed', String(x.on === '1')); d.setAttribute('aria-label', unitName(x.unit) + ' on ' + nameOf(st) + (x.on === '1' ? ': on' : ': bypassed')); d.parentNode.classList.toggle('off', x.on !== '1'); });
    strips.querySelectorAll('.mx-pill').forEach(p => p.setAttribute('aria-pressed', String(p.dataset.key === cur))); }
  function paintFx(){ while (fx.firstChild) fx.removeChild(fx.firstChild);
    const x = cur && LOFT.find('inserts', {strip: cur.split('#')[0], slot: cur.split('#')[1]});
    if (!x){ fx.appendChild(h('p.lf-hint', {text: 'Press an effect on a strip to see its dials here. Each dial is a params row; the effect itself is an inserts row.'})); return; }
    const key = cur, strip = x.strip, s = S(strip); fx.style.setProperty('--c', s.color);
    fx.appendChild(h('div.mx-fx-h', {}, h('i.mx-chip'), h('b', {text: unitName(x.unit)}), h('span', {text: ' on ' + s.name + ', slot ' + x.slot}),
      h('button.mx-fx-on', {type: 'button', 'aria-pressed': String(x.on === '1'), title: 'Switch this effect on or off', onclick: () => toggleInsert(key)}, x.on === '1' ? 'On' : 'Bypassed')));
    fx.appendChild(h('p.lf-hint', {text: (LOFT.find('units', {unit: x.unit}) || {}).about || ''}));
    fx.appendChild(h('div.mx-fx-dials', {}, LOFT.controls('unit:' + x.unit, null, key, {who: s.name + ' ' + unitName(x.unit).toLowerCase()})));
    fx.appendChild(h('div.mx-fx-acts', {}, h('button', {type: 'button', 'aria-haspopup': 'menu', onclick: e => { const r = e.currentTarget.getBoundingClientRect(), sp = slotMenu(key); if (sp) LOFT.menu(r.left, r.bottom + 2, sp); }}, 'More ▾'),
      h('button', {type: 'button', onclick: () => { cur = null; removeInsert(key); }}, 'Remove'))); }

  // meters, once a frame while the mixer is showing
  let lastNum = 0, wasOn = false;
  function meters(on){ if (!body.offsetParent) return; const now = performance.now(), calm = LOFT.calm(), txt = now - lastNum > 240; if (txt) lastNum = now;
    for (const id in M){ const m = M[id], v = LOFT.meter(id), s = S(id); let state = v ? (calm ? 'calm' : 'live') : 'off';
      if (m.last !== state){ m.el.dataset.meter = state; m.last = state; if (state !== 'live'){ m.fill.style.transform = 'scaleY(0)'; m.peak.style.opacity = 0; } }
      if (!v){ if (txt) m.num.textContent = s && !audible(s) ? 'muted' : FEEL.sound ? '' : 'silent'; continue; }
      if (v.peak >= m.hold || now - m.holdT > 900){ m.hold = now - m.holdT > 900 && v.peak < m.hold ? Math.max(v.peak, m.hold * .9) : v.peak; if (v.peak >= m.hold) m.holdT = now; }
      if (v.peak >= .999) m.clipT = now; const cl = now - m.clipT < 1500; if (m.clip.classList.contains('on') !== cl) m.clip.classList.toggle('on', cl);
      if (state === 'live'){ m.fill.style.transform = 'scaleY(' + frac(v.rms).toFixed(3) + ')'; m.peak.style.opacity = m.hold > .002 ? 1 : 0; m.peak.style.bottom = (frac(m.hold) * 100).toFixed(1) + '%'; }
      if (txt) m.num.textContent = v.peak < .0005 ? (s && !audible(s) ? 'muted' : '−∞ dB') : dbText(calm ? v.peak : m.hold);
      if (m.gr && txt){ const u = LOFT.graph && LOFT.graph.units['master#1'], red = u && u.reduction ? u.reduction() : 0; m.gr.style.transform = 'scaleX(' + LOFT.clamp(-red / 12, 0, 1).toFixed(3) + ')'; m.grn.textContent = u && u.reduction ? (red < -.05 ? red.toFixed(1) + ' dB' : 'resting') : LOFT.graph ? 'off' : ''; }
      if (m.cv && !calm && on) spectrum(m.cv); }
    if (wasOn && !on) for (const id in M){ const m = M[id]; if (m.cv) m.cv.getContext('2d').clearRect(0, 0, m.cv.width, m.cv.height); }
    wasOn = on; }
  function spectrum(cv){ const sp = LOFT.spectrum(); if (!sp) return; const g = cv.getContext('2d'), W = cv.width, H = cv.height, n = 22, lo = Math.log(40), hi = Math.log(16000);
    g.clearRect(0, 0, W, H); g.fillStyle = getComputedStyle(cv).color;
    for (let i = 0; i < n; i++){ const a = Math.exp(lo + (hi - lo) * i / n) / sp.hzPerBin, b = Math.exp(lo + (hi - lo) * (i + 1) / n) / sp.hzPerBin; let mx = 0; for (let k = Math.floor(a); k <= Math.min(sp.data.length - 1, Math.ceil(b)); k++) mx = Math.max(mx, sp.data[k]);
      const bh = Math.max(1, mx / 255 * H); g.fillRect(i * W / n + 1, H - bh, W / n - 2, bh); } }

  build();
  LOFT.on('change', d => { if (sig() !== drawn) build(); else { light(); if (cur && d && d.tables && d.tables.has && d.tables.has('inserts')) paintFx(); } });
  LOFT.on('select', d => { if (d.kind !== 'strip' && d.kind !== 'track') return; light(); const m = M[LOFT.sel.strip]; if (m && body.offsetParent) m.el.scrollIntoView({block: 'nearest', inline: 'nearest', behavior: LOFT.calm() ? 'auto' : 'smooth'}); });
  LOFT.on('frame', d => meters(d.on));
  return {show(){ light(); const m = M[LOFT.sel.strip]; if (m) m.el.scrollIntoView({block: 'nearest', inline: 'nearest'}); }, open};
});
})();
