// SPDX-License-Identifier: Apache-2.0
// DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
//
// Groovy Loft, the Instrument panel: a sampler drawn from rows. The wave is the sample's partials rows rendered by the
// core; the flags on it are a zones row's start and end; the recipe is the partials rows as bars you can drag; each
// envelope picture is four params rows (attack, decay, sustain, release) with handles; the filter curve is computed
// from the cutoff, resonance and shape rows; the effects are the channel strip's inserts rows; the keyboard plays the
// channel through the core's engine. Nothing here touches the audio graph: every gesture edits rows.
'use strict';
(function(){
const L = window.LOFT; if (!L) return; const h = L.h, clamp = L.clamp, FEEL = window.FEEL;
const LO = 36, HI = 96, WW = 24;                       // the keyboard: C2 to C7, white keys 24px wide
const ZCOL = ['#0f7a8c', '#b8401f', '#5b45c9', '#2e7a3c', '#93378a', '#9a5a00'];
const BLACK = {1: 1, 3: 1, 6: 1, 8: 1, 10: 1};
const WHITE_KEYS = ['a', 's', 'd', 'f', 'g', 'h', 'j', 'k', 'l', ';'], WHITE_SEMI = [0, 2, 4, 5, 7, 9, 11, 12, 14, 16];
const BLACK_KEYS = {w: 1, e: 3, t: 6, y: 8, u: 10, o: 13, p: 15};
// every row of a table as it stands now (asked of the core each time: a refused edit swaps the rows underneath)
const rows = t => L.all(t, {});
const cssVar = (n, d) => (getComputedStyle(document.body).getPropertyValue(n) || '').trim() || d;
const toNorm = (c, v) => clamp(c.curve === 'log' ? Math.log(v / c.lo) / Math.log(c.hi / c.lo) : (v - c.lo) / (c.hi - c.lo), 0, 1);
function fromNorm(c, n){ n = clamp(n, 0, 1); let v = c.curve === 'log' ? c.lo * Math.pow(c.hi / c.lo, n) : +c.lo + n * (c.hi - c.lo); const st = +c.step; if (c.curve !== 'log' || st >= 1) v = Math.round(v / st) * st; else v = +v.toPrecision(3); return clamp(+v.toFixed(4), +c.lo, +c.hi); }
// a drag with pointer capture: start(e) may return false to refuse; move(e); end(moved)
function dragOn(el, o){ let on = false, moved = false, x0 = 0, y0 = 0;
  el.addEventListener('pointerdown', e => { if (e.button) return; if (o.start && o.start(e) === false) return; e.preventDefault(); e.stopPropagation(); on = true; moved = false; x0 = e.clientX; y0 = e.clientY; try { el.setPointerCapture(e.pointerId); } catch (err) {} if (el.focus) el.focus(); el.classList.add('on'); });
  el.addEventListener('pointermove', e => { if (!on) return; if (Math.abs(e.clientX - x0) + Math.abs(e.clientY - y0) > 1) moved = true; if (moved) o.move(e); });
  const up = () => { if (!on) return; on = false; el.classList.remove('on'); o.end(moved); }; el.addEventListener('pointerup', up); el.addEventListener('pointercancel', up); }

L.view('instrument', body => {
  let inst = L.sel.instrument || (rows('instruments')[0] || {}).instrument, zoneN = null, voiceTrack = null, recTab = 'values', oct = 4, sig = '', paints = [], keyEls = {}, lfoT0 = performance.now(), focusKey = 60;
  const root = h('div.in-root'); body.appendChild(root); body.classList.add('in-body');
  const I = () => L.find('instruments', {instrument: inst}), zonesOf = () => L.all('zones', {instrument: inst}).sort((a, b) => a.zone - b.zone);
  const Z = () => { const zs = zonesOf(); return zs.find(z => String(z.zone) === String(zoneN)) || zs[0]; };
  const ctl = p => rows('controls').find(c => c.panel === 'sampler' && c.param === p);
  const P = p => L.val(inst, p), who = () => (I() || {}).name || inst;
  const lensP = p => { const c = ctl(p); L.lens({table: 'params', key: 'owner=' + inst + ' · param=' + p, col: 'value', value: c ? L.fmtVal(c, P(p)) : P(p)}); };
  function setP(p, v, done){ const c = ctl(p); L.begin(); L.setVal(inst, p, v); if (done) L.commit(who() + ' ' + (c ? c.tip.split(':')[0].toLowerCase() + ' ' + L.fmtVal(c, v) : p + ' ' + v)); else L.live(['params']); lensP(p); }
  const nudge = (p, d, done) => { const c = ctl(p); let v = fromNorm(c, toNorm(c, P(p)) + d); if (v === P(p)) v = clamp(P(p) + Math.sign(d) * +c.step, +c.lo, +c.hi); setP(p, v, done !== false); };
  const svgPt = (svg, e, W, H) => { const r = svg.getBoundingClientRect(); return [(e.clientX - r.left) / r.width * W, (e.clientY - r.top) / r.height * H]; };

  // ---------------------------------------------------------------- 1. the wave, its flags and the zones
  function waveCard(){ const z = Z(); if (!z) return h('section.in-card.in-wavecard', {'aria-label': 'Wave'}, h('h3', {text: 'Wave'}), h('p.lf-hint', {text: 'This instrument has no zones, so it plays nothing.'}), addZoneBtn());
    const cv = h('canvas.in-wave', {'aria-hidden': 'true'}), shadeA = h('i.in-shade'), shadeB = h('i.in-shade');
    const flag = (which, label) => { const f = h('div.in-flag', {role: 'slider', tabindex: 0, 'data-flag': which, 'aria-label': 'Zone ' + label, 'aria-valuemin': 0, 'aria-valuemax': 1, title: 'Where the zone ' + (which === 'start' ? 'starts' : 'stops') + ' in the sample (drag, or arrow keys)'}, h('b', {text: which === 'start' ? '▸' : '◂'}));
      const put = (v, done) => { const zz = Z(); L.begin(); zz[which] = String(+clamp(v, 0, 1).toFixed(3)); if (done){ if (L.commit(who() + ' zone ' + zz.zone + ' ' + label + ' ' + Math.round(zz[which] * 100) + '%')) FEEL.play('snap'); } else L.live(['zones']); show(); };
      const show = () => { const zz = Z(); L.lens({table: 'zones', key: 'instrument=' + inst + ' · zone=' + zz.zone, col: which, value: zz[which], note: (zz[which] * L.find('samples', {sample: zz.sample}).seconds).toFixed(2) + ' s into ' + zz.sample}); };
      dragOn(f, {start: () => { L.begin(); }, move: e => { const r = wrap.getBoundingClientRect(); put((e.clientX - r.left) / r.width, false); }, end: m => { if (m){ if (L.commit(who() + ' zone ' + Z().zone + ' ' + label + ' ' + Math.round(Z()[which] * 100) + '%')) FEEL.play('snap'); } else L.commit(''); }});
      f.addEventListener('keydown', e => { const d = {ArrowLeft: -.01, ArrowRight: .01, PageUp: .1, PageDown: -.1}[e.key]; if (d != null){ e.preventDefault(); put(+Z()[which] + d, true); } else if (e.key === 'Home'){ e.preventDefault(); put(which === 'start' ? 0 : +Z().start + .01, true); } else if (e.key === 'End'){ e.preventDefault(); put(which === 'end' ? 1 : +Z().end - .01, true); } });
      f.addEventListener('focus', show); f.addEventListener('pointerenter', show); return f; };
    const fs = flag('start', 'start'), fe = flag('end', 'end'), wrap = h('div.in-wavewrap', {}, cv, shadeA, shadeB, fs, fe), cap = h('span.in-cap');
    paints.push(() => { const zz = Z(); if (!zz) return; const d = L.wave(zz.sample), smp = L.find('samples', {sample: zz.sample}), dpr = window.devicePixelRatio || 1, w = Math.max(60, wrap.clientWidth), hh = Math.max(40, wrap.clientHeight);
      cv.width = w * dpr; cv.height = hh * dpr; const g = cv.getContext('2d'); g.setTransform(dpr, 0, 0, dpr, 0, 0); g.clearRect(0, 0, w, hh);
      g.strokeStyle = cssVar('--f-line', '#d9d6ce'); g.lineWidth = 1; g.beginPath(); g.moveTo(0, hh / 2); g.lineTo(w, hh / 2); g.stroke();
      let sum = 0; if (d){ const col = ZCOL[(zonesOf().indexOf(zz)) % ZCOL.length]; g.fillStyle = col; const per = d.length / w;
        for (let x = 0; x < w; x++){ let mn = 1, mx = -1; const a = Math.floor(x * per), b = Math.min(d.length, Math.floor((x + 1) * per) + 1); for (let i = a; i < b; i += Math.max(1, Math.floor(per / 64))){ const v = d[i]; if (v < mn) mn = v; if (v > mx) mx = v; } sum += mx - mn; g.fillRect(x, hh / 2 - mx * (hh / 2 - 3), 1, Math.max(1, (mx - mn) * (hh / 2 - 3))); } }
      cv.dataset.sig = sum.toFixed(3); cv.dataset.sample = zz.sample;
      fs.style.left = zz.start * 100 + '%'; fe.style.left = zz.end * 100 + '%'; shadeA.style.width = zz.start * 100 + '%'; shadeB.style.left = zz.end * 100 + '%'; shadeB.style.width = (1 - zz.end) * 100 + '%';
      fs.setAttribute('aria-valuenow', zz.start); fe.setAttribute('aria-valuenow', zz.end); fs.setAttribute('aria-valuetext', Math.round(zz.start * 100) + '%'); fe.setAttribute('aria-valuetext', Math.round(zz.end * 100) + '%');
      cap.textContent = smp.name + ' · ' + smp.seconds + ' s · root ' + smp.root + ' · ' + L.all('partials', {sample: zz.sample}).length + ' partials'; });
    const list = h('div.in-zones', {role: 'group', 'aria-label': 'Zones'});
    zonesOf().forEach((zz, i) => { const b = h('button.in-zone', {type: 'button', 'aria-pressed': String(zz === z), 'data-zone': zz.zone, style: '--zc:' + ZCOL[i % ZCOL.length], title: 'Zone ' + zz.zone + ': plays ' + zz.sample + ' from ' + zz.low + ' to ' + zz.high + '. Press to edit it',
        onclick: () => { zoneN = zz.zone; L.select('sample', zz.sample); FEEL.play('tick'); refresh(true); }, onfocus: () => L.lens({table: 'zones', key: 'instrument=' + inst + ' · zone=' + zz.zone, col: 'sample', value: zz.sample, note: zz.low + ' to ' + zz.high})}, h('i'), h('span'));
      paints.push(() => { const cur = L.find('zones', {instrument: inst, zone: zz.zone}); if (cur) b.lastChild.textContent = cur.sample + ' · ' + cur.low + '–' + cur.high + ' · ×' + (+cur.gain); });
      L.menuOn(b, () => ({head: 'Zone ' + zz.zone, items: [{t: 'Remove this zone', off: zonesOf().length < 2, why: 'An instrument needs at least one zone to make a sound', run: () => removeZone(zz.zone)}]})); list.appendChild(b); });
    const pick = h('select', {'aria-label': 'Sample of this zone', title: 'Which sample this zone plays', onchange: () => { const zz = Z(); L.edit(who() + ' zone ' + zz.zone + ' plays ' + pick.value, () => { Z().sample = pick.value; }); L.select('sample', pick.value); refresh(true); }}, rows('samples').map(s => h('option', {value: s.sample, text: s.name})));
    const gain = h('input', {type: 'number', min: 0, max: 2, step: .05, 'aria-label': 'Zone loudness', title: 'How loud this zone is (0 to 2)', onchange: () => { const zz = Z(); L.edit(who() + ' zone ' + zz.zone + ' loudness ' + gain.value, () => { Z().gain = String(gain.value); }); }});
    paints.push(() => { const zz = Z(); if (!zz) return; pick.value = zz.sample; if (document.activeElement !== gain) gain.value = zz.gain; });
    return h('section.in-card.in-wavecard', {'aria-label': 'Wave'}, h('h3', {}, 'Wave ', cap), wrap, h('div.in-zonebar', {}, list, addZoneBtn()),
      h('div.in-zoneedit', {}, h('label', {}, 'Sample ', pick), h('label', {}, 'Loudness ', gain), h('button', {type: 'button', title: 'Hear this zone at its root', onclick: () => { const s = L.find('samples', {sample: Z().sample}); press(L.midi(s.root), .8); }}, '▶ Hear'))); }
  function addZoneBtn(){ return h('button.in-add', {type: 'button', 'aria-haspopup': 'menu', title: 'Add a zone: another sample layered on, or covering other keys', onclick: e => { const r = e.currentTarget.getBoundingClientRect();
    L.menu(r.left, r.bottom + 4, {head: 'Add a zone playing', items: rows('samples').map(s => ({t: s.name, hint: s.about.slice(0, 34), run: () => { const n = Math.max(0, ...zonesOf().map(z => +z.zone)) + 1; if (L.edit(who() + ' gains a zone playing ' + s.sample, R => { R.zones.push({instrument: inst, zone: String(n), sample: s.sample, low: 'C1', high: 'C8', start: '0', end: '1', gain: '1'}); })){ zoneN = n; FEEL.play('snap'); } refresh(true); }}))}); }}, '+ zone'); }
  function removeZone(n){ if (zonesOf().length < 2){ L.toast('An instrument needs at least one zone to make a sound'); FEEL.play('refuse'); return; } if (L.edit(who() + ' loses zone ' + n, R => { const i = R.zones.findIndex(z => z.instrument === inst && String(z.zone) === String(n)); if (i >= 0) R.zones.splice(i, 1); })){ zoneN = null; FEEL.play('unsnap'); } refresh(true); }

  // ---------------------------------------------------------------- 2. the recipe: partials as bars
  function recipeCard(){ const z = Z(); if (!z) return null; const sample = z.sample, W = 300, H = 128, PADX = 16, TOP = 10, BASE = H - 20;
    const parts = () => L.all('partials', {sample}).sort((a, b) => a.partial - b.partial), part = n => L.find('partials', {sample, partial: n});
    const x = r => PADX + Math.log(r / .25) / Math.log(256) * (W - 2 * PADX), y = a => BASE - a * (BASE - TOP), rOf = px => clamp(+(.25 * Math.pow(256, (px - PADX) / (W - 2 * PADX))).toPrecision(4), .25, 64);
    const svg = h('svg.in-recipe', {viewBox: '0 0 ' + W + ' ' + H, role: 'group', 'aria-label': 'Partials of ' + sample + ': each bar is a row. Drag a bar up or down for loudness, sideways for where it sits'}), grid = h('g', {'aria-hidden': 'true'}), marks = h('g');
    [.5, 1, 2, 4, 8, 16, 32].forEach(r => { grid.appendChild(h('line', {x1: x(r), x2: x(r), y1: TOP, y2: BASE, class: 'in-grid' + (r === 1 ? ' in-grid1' : '')})); grid.appendChild(h('text', {x: x(r), y: H - 6, class: 'in-tick', 'text-anchor': 'middle', text: r + '×'})); });
    grid.appendChild(h('line', {x1: PADX - 6, x2: W - PADX + 6, y1: BASE, y2: BASE, class: 'in-base'})); svg.appendChild(grid); svg.appendChild(marks);
    const lensPart = (p, col) => L.lens({table: 'partials', key: 'sample=' + sample + ' · partial=' + p.partial, col, value: p[col], note: p.kind + ' at ' + (+p.ratio) + '× the note, fading over ' + (+p.decay) + ' s'});
    const els = {}; parts().forEach((p0, idx) => { const n = p0.partial, g = h('g.in-part', {'data-partial': n, 'data-kind': p0.kind, tabindex: idx ? -1 : 0, role: 'slider', 'aria-orientation': 'vertical', 'aria-valuemin': 0, 'aria-valuemax': 1}), tail = h('path', {class: 'in-tail'}), stem = h('line', {class: 'in-stem'}), head = p0.kind === 'noise' ? h('rect', {class: 'in-head', width: 9, height: 9, rx: 1.5}) : h('circle', {class: 'in-head', r: 5}), hit = h('rect', {class: 'in-hit', width: 20}), tt = h('title');
      g.appendChild(tt); g.appendChild(tail); g.appendChild(stem); g.appendChild(head); g.appendChild(hit); marks.appendChild(g); els[n] = g;
      const paint = () => { const p = part(n); if (!p) return; const px = x(+p.ratio), py = y(+p.amp), tl = 6 + Math.min(1, +p.decay / 4) * 46;
        stem.setAttribute('x1', px); stem.setAttribute('x2', px); stem.setAttribute('y1', BASE); stem.setAttribute('y2', py);
        if (p.kind === 'noise'){ head.setAttribute('x', px - 4.5); head.setAttribute('y', py - 4.5); } else { head.setAttribute('cx', px); head.setAttribute('cy', py); }
        tail.setAttribute('d', `M${px} ${py} L${px + tl} ${BASE} L${px} ${BASE} Z`); hit.setAttribute('x', px - 10); hit.setAttribute('y', Math.min(py - 10, BASE - 24)); hit.setAttribute('height', BASE - Math.min(py - 10, BASE - 24) + 4);
        const txt = 'Partial ' + n + ', ' + p.kind + ', ' + (+p.ratio) + ' times the note, loudness ' + (+p.amp); g.setAttribute('aria-label', txt); g.setAttribute('aria-valuenow', p.amp); g.setAttribute('aria-valuetext', txt); tt.textContent = txt + '. Drag up or down for loudness, sideways to move it; arrows do the same; Delete removes it'; };
      paints.push(paint);
      dragOn(g, {start: () => { L.begin(); roving(n); }, move: e => { const [mx, my] = svgPt(svg, e, W, H), p = part(n); if (!p) return; p.amp = String(+clamp((BASE - my) / (BASE - TOP), 0, 1).toFixed(3)); if (!e.shiftKey) p.ratio = String(rOf(mx)); L.live(['partials']); lensPart(p, 'amp'); },
        end: m => { const p = part(n); if (m && p){ if (L.commit(sample + ' partial ' + n + ' at ' + (+p.ratio) + '×, loudness ' + (+p.amp))) FEEL.play('tick'); } else L.commit(''); }});
      g.addEventListener('keydown', e => { const p = part(n); if (!p) return; const fine = e.shiftKey ? .2 : 1, ks = Object.keys(els);
        if (e.key === 'ArrowUp' || e.key === 'ArrowDown'){ e.preventDefault(); L.edit(sample + ' partial ' + n + ' loudness', () => { const q = part(n); q.amp = String(+clamp(+q.amp + (e.key === 'ArrowUp' ? .02 : -.02) * fine, 0, 1).toFixed(3)); }); lensPart(part(n), 'amp'); }
        else if ((e.key === 'ArrowLeft' || e.key === 'ArrowRight') && e.altKey){ e.preventDefault(); L.edit(sample + ' partial ' + n + ' moves', () => { const q = part(n); q.ratio = String(clamp(+(+q.ratio * Math.pow(e.key === 'ArrowRight' ? 1.03 : 1 / 1.03, fine)).toPrecision(4), .25, 64)); }); lensPart(part(n), 'ratio'); }
        else if (e.key === 'ArrowLeft' || e.key === 'ArrowRight'){ e.preventDefault(); const j = ks.indexOf(String(n)) + (e.key === 'ArrowRight' ? 1 : -1); if (ks[j] != null){ roving(ks[j]); els[ks[j]].focus(); } }
        else if (e.key === 'Delete' || e.key === 'Backspace'){ e.preventDefault(); removePart(n); } });
      g.addEventListener('focus', () => lensPart(part(n), 'amp')); g.addEventListener('pointerenter', () => { const p = part(n); if (p) lensPart(p, 'amp'); });
      L.menuOn(g, () => ({head: 'Partial ' + n, items: [{t: part(n).kind === 'sine' ? 'Make it a band of noise' : 'Make it a sine', run: () => { L.edit(sample + ' partial ' + n + ' kind', () => { const q = part(n); q.kind = q.kind === 'sine' ? 'noise' : 'sine'; }); refresh(true); }}, {t: 'Remove this partial', run: () => removePart(n)}]})); });
    const roving = n => { for (const k in els) els[k].setAttribute('tabindex', String(k) === String(n) ? 0 : -1); };
    function removePart(n){ if (L.edit(sample + ' loses partial ' + n, R => { const i = R.partials.findIndex(p => p.sample === sample && String(p.partial) === String(n)); if (i >= 0) R.partials.splice(i, 1); })) FEEL.play('unsnap'); refresh(true); }
    function addPart(){ const ps = parts(), n = Math.max(0, ...ps.map(p => +p.partial)) + 1; let r = 1; while (ps.some(p => Math.abs(+p.ratio - r) < .05) && r < 64) r++;
      if (L.edit(sample + ' gains partial ' + n + ' at ' + r + '×', R => { R.partials.push({sample, partial: String(n), kind: 'sine', ratio: String(r), amp: '0.2', decay: '0.5', attack: '0.002'}); })) FEEL.play('snap'); refresh(true); }
    // the same rows as exact values, or through Studio's chart engine (the stress test)
    const side = h('div.in-recside');
    const tabs = h('div.in-rectabs', {role: 'group', 'aria-label': 'Beside the recipe'}, [['values', 'Values', 'The partials rows as numbers you can type'], ['chart', "Studio's charts", "The same rows drawn by Studio's chart engine"]].map(([id, t, tip]) => h('button', {type: 'button', 'aria-pressed': String(recTab === id), 'data-rectab': id, title: tip, onclick: () => { recTab = id; FEEL.play('tab'); refresh(true); }}, t)));
    if (recTab === 'values'){ const tb = h('tbody'); parts().forEach(p0 => { const n = p0.partial, cell = (col, lo, hi, st) => { const i = h('input', {type: 'number', min: lo, max: hi, step: st, 'aria-label': 'Partial ' + n + ' ' + col, 'data-col': col, onchange: () => { L.edit(sample + ' partial ' + n + ' ' + col + ' ' + i.value, () => { part(n)[col] = String(i.value); }); paintAll(); }, onfocus: () => lensPart(part(n), col)}); paints.push(() => { const p = part(n); if (p && document.activeElement !== i) i.value = p[col]; }); return h('td', {}, i); };
        tb.appendChild(h('tr', {'data-row': n}, h('th', {scope: 'row', text: (p0.kind === 'noise' ? '▪ ' : '● ') + n, title: p0.kind}), cell('ratio', .25, 64, .01), cell('amp', 0, 1, .01), cell('decay', .005, 8, .01), cell('attack', .0005, 4, .001), h('td', {}, h('button.in-x', {type: 'button', 'aria-label': 'Remove partial ' + n, title: 'Remove this partial', onclick: () => removePart(n)}, '×')))); });
      side.appendChild(h('div.in-ptablewrap', {}, h('table.in-ptable', {}, h('thead', {}, h('tr', {}, ['#', 'ratio', 'amp', 'decay', 'attack', ''].map(c => h('th', {scope: 'col', text: c})))), tb))); }
    else { const c1 = h('div.in-dv'), c2 = h('div.in-dv'); side.appendChild(h('div.in-dvwrap', {}, c1, c2));
      const drawCharts = () => { if (!c1.isConnected) return;
        L.chart(c1, parts().map(p => ({partial: '#' + p.partial, amp: +p.amp})), {dims: ['partial'], meas: ['amp'], fields: {partial: {name: 'Partial'}, amp: {name: 'Loudness'}}}, {mark: 'bar', x: 'partial', y: ['amp']}, {width: 250, height: 118, anim: false});
        const d = L.wave(sample) || [], n = 90, rows = []; for (let i = 0; i < n; i++){ const a = Math.floor(i * d.length / n); rows.push({t: String(i).padStart(2, '0'), level: +(d[a] || 0).toFixed(3)}); }
        const fr = {dims: ['t'], meas: ['level'], fields: {t: {name: 'Time', order: rows.map(r => r.t)}, level: {name: 'Wave'}}};
        const res = L.chart(c2, rows, fr, {mark: 'area', x: 't', y: ['level']}, {width: 250, height: 118, anim: false}); c2.dataset.area = res.refused ? 'refused' : 'drawn';
        if (res.refused){ const why = res.refused, r2 = L.chart(c2, rows, fr, {mark: 'line', x: 't', y: ['level']}, {width: 250, height: 104, anim: false}); c2.dataset.line = r2.refused ? 'refused' : 'drawn'; c2.appendChild(h('p.in-dvnote', {text: 'Asked for an area of the wave; the engine said no (' + why + ') so this is its line.'})); } };
      let last = ''; paints.push(() => { const s = JSON.stringify(parts()); if (s !== last && !dragging()){ last = s; drawCharts(); } }); }
    return h('section.in-card.in-recipecard', {'aria-label': 'Recipe'}, h('h3', {}, 'Recipe ', h('span.in-cap', {text: sample + ': a sample is rows'}), h('button.in-add', {type: 'button', title: 'Add a partial at the next free whole multiple of the note', onclick: addPart}, '+ partial')), h('div.in-recrow', {}, h('div.in-recpic', {}, svg), h('div.in-recright', {}, tabs, side))); }
  const dragging = () => !!root.querySelector('.on');

  // ---------------------------------------------------------------- 3. envelopes and the filter curve
  function envPic(pre, title){ const W = 168, H = 62, X0 = 7, SEG = (W - 14) / 4, YB = H - 7, YT = 7, ids = {a: pre + '_a', d: pre + '_d', s: pre + '_s', r: pre + '_r'};
    const svg = h('svg.in-env', {viewBox: '0 0 ' + W + ' ' + H, 'data-env': pre, role: 'group', 'aria-label': title + ' envelope: drag the four points'}), area = h('path', {class: 'in-envfill'}), line = h('path', {class: 'in-envline'}); svg.appendChild(area); svg.appendChild(line);
    const geo = () => { const na = toNorm(ctl(ids.a), P(ids.a)), nd = toNorm(ctl(ids.d), P(ids.d)), s = P(ids.s), nr = toNorm(ctl(ids.r), P(ids.r)), xa = X0 + SEG * Math.max(.04, na), xd = xa + SEG * Math.max(.04, nd), xs = xd + SEG, xr = xs + SEG * Math.max(.04, nr), ys = YB - s * (YB - YT); return {xa, xd, xs, xr, ys}; };
    const names = {a: 'attack', d: 'decay', s: 'sustain', r: 'release'}, hs = {};
    ['a', 'd', 's', 'r'].forEach(k => { const g = h('g.in-envh', {'data-h': k, tabindex: 0, role: 'slider', 'aria-label': title + ' ' + names[k], title: title + ' ' + names[k] + ': drag' + (k === 'd' ? ' sideways for time, up or down for sustain' : k === 's' ? ' up or down' : ' sideways') + ' (arrow keys work too)'}, h('circle', {r: 11, class: 'in-envhit'}), h('circle', {r: 4.5, class: 'in-envdot'})); hs[k] = g; svg.appendChild(g);
      const timeP = k === 's' ? null : ids[k], fromX = mx => { const G = geo(), x0 = k === 'a' ? X0 : k === 'd' ? G.xa : G.xs; return clamp((mx - x0) / SEG, 0, 1); };
      dragOn(g, {start: () => { L.begin(); }, move: e => { const [mx, my] = svgPt(svg, e, W, H); if (timeP) L.setVal(inst, timeP, fromNorm(ctl(timeP), fromX(mx))); if (k === 'd' || k === 's') L.setVal(inst, ids.s, +clamp((YB - my) / (YB - YT), 0, 1).toFixed(3)); L.live(['params']); lensP(timeP || ids.s); },
        end: m => { if (m){ const p = timeP || ids.s; if (L.commit(who() + ' ' + title.toLowerCase() + ' ' + names[k] + ' ' + L.fmtVal(ctl(p), P(p)))) FEEL.play('tick'); } else L.commit(''); }});
      g.addEventListener('keydown', e => { const d = {ArrowRight: .02, ArrowLeft: -.02, ArrowUp: .02, ArrowDown: -.02}[e.key]; if (d == null) return; const horiz = e.key === 'ArrowRight' || e.key === 'ArrowLeft'; e.preventDefault();
        if (horiz && timeP) nudge(timeP, d); else if (!horiz && (k === 'd' || k === 's')) nudge(ids.s, d); else if (timeP) nudge(timeP, d); else nudge(ids.s, d); });
      g.addEventListener('focus', () => lensP(timeP || ids.s)); g.addEventListener('pointerenter', () => lensP(timeP || ids.s)); });
    paints.push(() => { const G = geo(), d = `M${X0} ${YB} L${G.xa.toFixed(1)} ${YT} L${G.xd.toFixed(1)} ${G.ys.toFixed(1)} L${G.xs.toFixed(1)} ${G.ys.toFixed(1)} L${G.xr.toFixed(1)} ${YB}`; line.setAttribute('d', d); area.setAttribute('d', d + ' Z');
      const at = {a: [G.xa, YT], d: [G.xd, G.ys], s: [G.xs, G.ys], r: [G.xr, YB]}; for (const k in hs){ hs[k].setAttribute('transform', `translate(${at[k][0].toFixed(1)} ${at[k][1].toFixed(1)})`); const p = k === 's' ? ids.s : ids[k]; hs[k].setAttribute('aria-valuenow', P(p)); hs[k].setAttribute('aria-valuetext', L.fmtVal(ctl(p), P(p))); hs[k].dataset.x = at[k][0].toFixed(1); hs[k].dataset.y = at[k][1].toFixed(1); } });
    return svg; }
  // the filter's response: how loud each frequency comes through (20 Hz to 20 kHz, log), now and at the envelope's peak
  function mag(type, f0, res, f){ const sr = 44100, w0 = 2 * Math.PI * clamp(f0, 20, 20000) / sr, c = Math.cos(w0), q = type === 2 ? Math.max(.1, res) : Math.pow(10, res / 20), al = Math.sin(w0) / (2 * q);
    const b = type === 0 ? [(1 - c) / 2, 1 - c, (1 - c) / 2] : type === 1 ? [(1 + c) / 2, -(1 + c), (1 + c) / 2] : [al, 0, -al], a = [1 + al, -2 * c, 1 - al], w = 2 * Math.PI * f / sr;
    const re = (k, ph) => k[0] + k[1] * Math.cos(ph) + k[2] * Math.cos(2 * ph), im = (k, ph) => -(k[1] * Math.sin(ph) + k[2] * Math.sin(2 * ph)); return 20 * Math.log10(Math.max(1e-6, Math.hypot(re(b, w), im(b, w)) / Math.hypot(re(a, w), im(a, w)))); }
  function filterPic(){ const W = 168, H = 62, x = f => 6 + Math.log(f / 20) / Math.log(1000) * (W - 12), y = db => clamp(8 + (24 - db) / 60 * (H - 14), 2, H - 2), fOf = px => clamp(20 * Math.pow(1000, (px - 6) / (W - 12)), 40, 16000);
    const svg = h('svg.in-fcurve', {viewBox: '0 0 ' + W + ' ' + H, role: 'group', 'aria-label': 'Filter response: what the filter lets through, low notes on the left'}), g0 = h('g', {'aria-hidden': 'true'});
    [100, 1000, 10000].forEach(f => { g0.appendChild(h('line', {x1: x(f), x2: x(f), y1: 4, y2: H - 4, class: 'in-grid'})); g0.appendChild(h('text', {x: x(f) + 2, y: H - 3, class: 'in-tick', text: f >= 1000 ? f / 1000 + 'k' : f})); }); g0.appendChild(h('line', {x1: 4, x2: W - 4, y1: y(0), y2: y(0), class: 'in-base'}));
    const ghost = h('path', {class: 'in-fghost'}), fill = h('path', {class: 'in-envfill'}), line = h('path', {class: 'in-envline'}), dot = h('g.in-envh', {'data-h': 'cut', tabindex: 0, role: 'slider', 'aria-label': 'Filter cutoff and resonance', title: 'Drag sideways for the cutoff, up or down for the resonance (arrow keys work too)'}, h('circle', {r: 11, class: 'in-envhit'}), h('circle', {r: 4.5, class: 'in-envdot'}));
    svg.appendChild(g0); svg.appendChild(ghost); svg.appendChild(fill); svg.appendChild(line); svg.appendChild(dot);
    const path = f0 => { let d = ''; const t = Math.round(P('f_type')), r = P('res'); for (let i = 0; i <= 80; i++){ const f = 20 * Math.pow(1000, i / 80); d += (i ? ' L' : 'M') + x(f).toFixed(1) + ' ' + y(mag(t, f0, r, f)).toFixed(1); } return d; };
    dragOn(dot, {start: () => { L.begin(); }, move: e => { const [mx, my] = svgPt(svg, e, W, H); L.setVal(inst, 'cutoff', fromNorm(ctl('cutoff'), toNorm(ctl('cutoff'), fOf(mx)))); L.setVal(inst, 'res', fromNorm(ctl('res'), clamp(1 - (my - 6) / (H - 20), 0, 1))); L.live(['params']); lensP('cutoff'); },
      end: m => { if (m){ if (L.commit(who() + ' filter cutoff ' + L.fmtVal(ctl('cutoff'), P('cutoff')) + ', resonance ' + P('res'))) FEEL.play('tick'); } else L.commit(''); }});
    dot.addEventListener('keydown', e => { if (e.key === 'ArrowLeft' || e.key === 'ArrowRight'){ e.preventDefault(); nudge('cutoff', e.key === 'ArrowRight' ? .02 : -.02); } else if (e.key === 'ArrowUp' || e.key === 'ArrowDown'){ e.preventDefault(); nudge('res', e.key === 'ArrowUp' ? .04 : -.04); } });
    dot.addEventListener('focus', () => lensP('cutoff')); dot.addEventListener('pointerenter', () => lensP('cutoff'));
    paints.push(() => { const c = P('cutoff'), d = path(c); line.setAttribute('d', d); fill.setAttribute('d', d + ` L${W - 6} ${H - 2} L6 ${H - 2} Z`); const env = P('f_env'); ghost.setAttribute('d', Math.abs(env) > .01 ? path(clamp(c * Math.pow(2, env), 30, 18000)) : '');
      const dy = y(mag(Math.round(P('f_type')), c, P('res'), c)); dot.setAttribute('transform', `translate(${x(c).toFixed(1)} ${dy.toFixed(1)})`); dot.setAttribute('aria-valuenow', c); dot.setAttribute('aria-valuetext', L.fmtVal(ctl('cutoff'), c) + ', resonance ' + P('res')); svg.dataset.d = d.slice(0, 400); });
    return svg; }
  function section(id, title, col, pic){ const dials = h('div.in-dials'); L.controls('sampler', id, inst, {who: who()}).forEach(c => dials.appendChild(c));
    return h('section.in-card.in-sec', {'aria-label': title, 'data-sec': id, style: '--c:' + col}, h('h3', {text: title}), pic ? h('div.in-pics', {}, pic) : null, dials); }

  // ---------------------------------------------------------------- 4. the LFO
  function lfoPic(){ const W = 150, H = 50, svg = h('svg.in-lfo', {viewBox: '0 0 ' + W + ' ' + H, 'aria-hidden': 'true'}), line = h('path', {class: 'in-envline'}), dot = h('circle', {r: 4.5, class: 'in-lfodot'}); svg.appendChild(h('line', {x1: 0, x2: W, y1: H / 2, y2: H / 2, class: 'in-base'})); svg.appendChild(line); svg.appendChild(dot);
    const f = (t, w) => { const p = t - Math.floor(t); return w === 0 ? Math.sin(2 * Math.PI * p) : w === 1 ? (p < .25 ? p * 4 : p < .75 ? 2 - p * 4 : p * 4 - 4) : w === 2 ? (p < .5 ? 1 : -1) : 1 - 2 * p; };
    const at = t => [4 + (t % 2) / 2 * (W - 8), H / 2 - f(t, Math.round(P('l_wave'))) * (H / 2 - 6)];
    paints.push(() => { let d = ''; for (let i = 0; i <= 120; i++){ const a = at(i / 60 * .9999); d += (i ? ' L' : 'M') + a[0].toFixed(1) + ' ' + a[1].toFixed(1); } line.setAttribute('d', d); const a = at(.25); dot.setAttribute('cx', a[0]); dot.setAttribute('cy', a[1]); svg.dataset.wave = Math.round(P('l_wave')); });
    L.on('frame', () => { if (!svg.isConnected || L.calm() || svg.closest('[hidden]')) return; const a = at(((performance.now() - lfoT0) / 1000 * P('l_rate')) % 2); dot.setAttribute('cx', a[0].toFixed(1)); dot.setAttribute('cy', a[1].toFixed(1)); });
    const goes = h('div.in-goes', {role: 'group', 'aria-label': 'Where the wobble goes'}); [['p_lfo', 'Pitch', 12], ['f_lfo', 'Filter', 3], ['a_lfo', 'Loudness', 1]].forEach(([p, t, mx]) => { const bar = h('i'), b = h('button.in-go', {type: 'button', 'data-go': p, title: 'How far the wobble moves the ' + t.toLowerCase() + '. Press to go to its dial', onfocus: () => lensP(p), onpointerenter: () => lensP(p), onclick: () => { const k = root.querySelector('.lf-ctl[data-param="' + p + '"]'); if (k){ k.scrollIntoView({block: 'nearest', inline: 'center', behavior: L.calm() ? 'auto' : 'smooth'}); k.focus(); } }}, h('span', {text: t}), h('em', {}, bar));
      paints.push(() => { bar.style.width = clamp(P(p) / mx, 0, 1) * 100 + '%'; b.classList.toggle('off', P(p) <= 0); b.setAttribute('aria-label', t + ': ' + L.fmtVal(ctl(p), P(p))); }); goes.appendChild(b); });
    return [svg, goes]; }

  // ---------------------------------------------------------------- 5. effects: the channel strip's inserts
  function fxCards(){ const strip = I().channel, ins = L.all('inserts', {strip}).sort((a, b) => a.slot - b.slot);
    if (!ins.length) return [h('section.in-card.in-fx', {'aria-label': 'Effects'}, h('h3', {text: 'Effects'}), h('p.lf-hint', {text: 'No effects on this strip yet. Add one in the Mixer.'}))];
    return ins.map((x, i) => { const key = strip + '#' + x.slot, unit = L.find('units', {unit: x.unit}), dials = h('div.in-dials'); L.controls('unit:' + x.unit, null, key, {who: who() + ' ' + unit.name.toLowerCase()}).forEach(c => dials.appendChild(c));
      const tog = h('button.in-onoff', {type: 'button', 'data-fx': key, title: unit.about + '. Press to switch it on or off', onclick: () => { const cur = L.find('inserts', {strip, slot: x.slot}), to = cur.on === '1' ? '0' : '1'; L.edit(who() + ' ' + unit.name.toLowerCase() + (to === '1' ? ' on' : ' off'), () => { L.find('inserts', {strip, slot: x.slot}).on = to; }); FEEL.play('toggle', {on: to === '1'}); },
        onfocus: () => L.lens({table: 'inserts', key: 'strip=' + strip + ' · slot=' + x.slot, col: 'on', value: L.find('inserts', {strip, slot: x.slot}).on, note: unit.about})});
      const card = h('section.in-card.in-fx', {'aria-label': 'Effect ' + String.fromCharCode(65 + i) + ': ' + unit.name, style: '--c:#22689e'}, h('h3', {}, 'FX ' + String.fromCharCode(65 + i) + ' · ' + unit.name + ' ', tog), dials);
      paints.push(() => { const cur = L.find('inserts', {strip, slot: x.slot}); if (!cur) return; const on = cur.on === '1'; tog.setAttribute('aria-pressed', String(on)); tog.textContent = on ? 'On' : 'Off'; card.classList.toggle('in-bypassed', !on); }); return card; }); }

  // ---------------------------------------------------------------- 6. the keyboard
  const whiteIndex = m => { let n = 0; for (let k = LO; k < m; k++) if (!BLACK[k % 12]) n++; return n; };
  const xOf = m => whiteIndex(m) * WW - (BLACK[m % 12] ? 7 : 0), wOf = m => BLACK[m % 12] ? 14 : WW;
  function light(m, vel, mine){ const k = keyEls[m]; if (!k) return; k.classList.remove('on', 'song'); if (!L.calm()) void k.offsetWidth; k.classList.add(mine ? 'on' : 'song'); k.style.setProperty('--v', (vel == null ? .8 : vel).toFixed(2)); clearTimeout(k._t); k._t = setTimeout(() => k.classList.remove('on', 'song'), mine ? 260 : 180); }
  function press(m, vel){ const it = I(); if (!it) return false; let ok = false; try { ok = L.audition(it.channel, m, vel, .5); } catch (e) { ok = false; }
    light(m, vel, true); const zs = zonesOf().filter(z => L.midi(z.low) <= m && m <= L.midi(z.high)); root.dataset.last = m + '|' + (+vel).toFixed(2) + '|' + (ok ? 'heard' : 'silent');
    L.lens({table: 'zones', key: 'instrument=' + inst + ' · key=' + L.nameOf(m), col: 'plays', value: zs.length ? zs.map(z => z.sample).join(' + ') : 'nothing (no zone covers it)', note: 'velocity ' + Math.round(vel * 100) + '%' + (ok ? '' : ' · sound is off, so nothing is heard')}); return ok; }
  function keyboard(){ const nWhite = whiteIndex(HI) + 1, kb = h('div.in-kb', {style: {width: nWhite * WW + 'px'}}), bars = h('div.in-zbars', {style: {width: nWhite * WW + 'px'}, role: 'group', 'aria-label': 'Key range of each zone'}), range = h('i.in-range', {title: 'The keys this channel\'s notes may use in the song'}); keyEls = {};
    for (let m = LO; m <= HI; m++){ const bl = BLACK[m % 12], k = h('div.in-key' + (bl ? '.b' : '.w'), {'data-midi': m, role: 'button', tabindex: m === focusKey ? 0 : -1, 'aria-label': L.nameOf(m), style: {left: xOf(m) + 'px', width: wOf(m) + 'px'}}, m % 12 === 0 ? h('span', {text: L.nameOf(m)}) : null); keyEls[m] = k; kb.appendChild(k); }
    let down = false, last = null; const hitKey = e => { const el = document.elementFromPoint(e.clientX, e.clientY), k = el && el.closest && el.closest('.in-key'); if (!k || !kb.contains(k)) return null; const r = k.getBoundingClientRect(); return {m: +k.dataset.midi, vel: clamp(.25 + .75 * (e.clientY - r.top) / r.height, .2, 1)}; };
    kb.addEventListener('pointerdown', e => { if (e.button) return; const k = hitKey(e); if (!k) return; e.preventDefault(); down = true; last = k.m; try { kb.setPointerCapture(e.pointerId); } catch (err) {} setFocus(k.m, true); press(k.m, k.vel); });
    kb.addEventListener('pointermove', e => { if (!down) return; const k = hitKey(e); if (k && k.m !== last){ last = k.m; press(k.m, k.vel); } });
    const up = () => { down = false; last = null; }; kb.addEventListener('pointerup', up); kb.addEventListener('pointercancel', up);
    const setFocus = (m, quiet) => { m = clamp(m, LO, HI); if (keyEls[focusKey]) keyEls[focusKey].tabIndex = -1; focusKey = m; keyEls[m].tabIndex = 0; if (!quiet || document.activeElement !== keyEls[m]) keyEls[m].focus({preventScroll: quiet}); if (!quiet) keyEls[m].scrollIntoView({block: 'nearest', inline: 'nearest'}); };
    kb.addEventListener('keydown', e => { const d = {ArrowRight: 1, ArrowLeft: -1, ArrowUp: 12, ArrowDown: -12}[e.key]; if (d != null){ e.preventDefault(); e.stopPropagation(); setFocus(focusKey + d); } else if (e.key === 'Home'){ e.preventDefault(); setFocus(LO); } else if (e.key === 'End'){ e.preventDefault(); setFocus(HI); } else if (e.key === 'Enter' || e.key === ' '){ e.preventDefault(); e.stopPropagation(); press(focusKey, .8); } });
    kb.addEventListener('focusin', e => { const k = e.target.closest('.in-key'); if (k) L.lens({table: 'zones', key: 'instrument=' + inst + ' · key=' + k.getAttribute('aria-label'), col: 'plays', value: zonesOf().filter(z => L.midi(z.low) <= +k.dataset.midi && +k.dataset.midi <= L.midi(z.high)).map(z => z.sample).join(' + ') || 'nothing', note: 'Enter or Space plays it'}); });
    // zone bars: one per zone, ends draggable to a key
    const midiAt = cx => { const r = kb.getBoundingClientRect(), px = cx - r.left; let best = LO, bd = 1e9; for (let m = LO; m <= HI; m++){ const d = Math.abs(xOf(m) + wOf(m) / 2 - px); if (d < bd - (BLACK[m % 12] ? 0 : .01)){ bd = d; best = m; } } return best; };
    zonesOf().forEach((z0, i) => { const n = z0.zone, bar = h('div.in-zbar', {'data-zone': n, style: '--zc:' + ZCOL[i % ZCOL.length] + ';top:' + (3 + i * 13) + 'px', title: 'Zone ' + n + ' (' + z0.sample + '): the keys it covers. Drag an end to change them'}), zrow = () => L.find('zones', {instrument: inst, zone: n});
      const end = which => { const e1 = h('b.in-zend', {'data-end': which, role: 'slider', tabindex: 0, 'aria-label': 'Zone ' + n + (which === 'low' ? ' lowest key' : ' highest key')});
        dragOn(e1, {start: () => { L.begin(); }, move: e => { const z = zrow(), m = midiAt(e.clientX); z[which] = L.nameOf(which === 'low' ? Math.min(m, L.midi(z.high)) : Math.max(m, L.midi(z.low))); L.live(['zones']); L.lens({table: 'zones', key: 'instrument=' + inst + ' · zone=' + n, col: which, value: z[which]}); },
          end: m => { if (m){ if (L.commit(who() + ' zone ' + n + ' ' + which + ' key ' + zrow()[which])) FEEL.play('snap'); } else L.commit(''); }});
        e1.addEventListener('keydown', e => { const d = {ArrowRight: 1, ArrowLeft: -1, ArrowUp: 12, ArrowDown: -12}[e.key]; if (d == null) return; e.preventDefault(); e.stopPropagation(); L.edit(who() + ' zone ' + n + ' ' + which + ' key', () => { const z = zrow(); z[which] = L.nameOf(clamp(L.midi(z[which]) + d, 12, 108)); }); L.lens({table: 'zones', key: 'instrument=' + inst + ' · zone=' + n, col: which, value: zrow()[which]}); });
        e1.addEventListener('focus', () => L.lens({table: 'zones', key: 'instrument=' + inst + ' · zone=' + n, col: which, value: zrow()[which]})); return e1; };
      bar.appendChild(end('low')); bar.appendChild(end('high')); bar.addEventListener('click', e => { if (e.target === bar && String(zoneN) !== String(n)){ zoneN = n; refresh(true); } }); bars.appendChild(bar);
      paints.push(() => { const z = zrow(); if (!z) return; const lo = L.midi(z.low), hi = L.midi(z.high), a = clamp(lo, LO, HI), b = clamp(hi, LO, HI); bar.style.left = xOf(a) + 'px'; bar.style.width = Math.max(10, xOf(b) + wOf(b) - xOf(a)) + 'px'; bar.classList.toggle('more-l', lo < LO); bar.classList.toggle('more-r', hi > HI); bar.classList.toggle('sel', String(Z().zone) === String(n));
        bar.querySelector('[data-end=low]').setAttribute('aria-valuetext', z.low); bar.querySelector('[data-end=high]').setAttribute('aria-valuetext', z.high); bar.dataset.low = z.low; bar.dataset.high = z.high; }); });
    bars.style.height = zonesOf().length * 13 + 3 + 'px';
    paints.push(() => { const c = L.find('channels', {channel: I().channel}), lo = clamp(L.midi(c.low), LO, HI), hi = clamp(L.midi(c.high), LO, HI); range.style.left = xOf(lo) + 'px'; range.style.width = xOf(hi) + wOf(hi) - xOf(lo) + 'px'; range.title = 'The song\'s notes for ' + c.name + ' run from ' + c.low + ' to ' + c.high; });
    const octLab = h('output.in-oct'); paints.push(() => { octLab.textContent = 'C' + oct; });
    const help = h('div.in-kbhelp', {}, h('span', {text: 'Keys A to ; play the white keys, W E T Y U O P the black ones'}), h('button', {type: 'button', title: 'One octave down (Z)', 'aria-label': 'Octave down', onclick: () => shift(-1)}, 'Z ◂'), octLab, h('button', {type: 'button', title: 'One octave up (X)', 'aria-label': 'Octave up', onclick: () => shift(1)}, '▸ X'));
    return h('section.in-keys', {'aria-label': 'Keyboard'}, help, h('div.in-kbscroll', {}, h('div.in-kbin', {}, bars, h('div.in-kbwrap', {}, kb, range)))); }
  const shift = d => { oct = clamp(oct + d, 2, 6); paintAll(); L.say('Keys start at C' + oct); FEEL.play('tick'); };
  root.addEventListener('keydown', e => { if (e.ctrlKey || e.metaKey || e.altKey) return; const tag = (e.target.tagName || '').toLowerCase(); if (tag === 'input' || tag === 'select' || tag === 'textarea') return; const k = e.key.toLowerCase(), base = 12 * (oct + 1);
    if (k === 'z' || k === 'x'){ e.preventDefault(); e.stopPropagation(); shift(k === 'z' ? -1 : 1); return; }
    const wi = WHITE_KEYS.indexOf(k), m = wi >= 0 ? base + WHITE_SEMI[wi] : BLACK_KEYS[k] != null ? base + BLACK_KEYS[k] : null; if (m == null || !I()) return; e.preventDefault(); e.stopPropagation(); if (!e.repeat) press(m, e.shiftKey ? 1 : .75); });
  L.on('step', d => { const it = I(); if (!it || !root.isConnected || voiceTrack) return; d.hits.forEach(hh => { if (hh.channel === it.channel && hh.midi != null) light(hh.midi + (hh.semi || 0), hh.vel, false); }); });

  // ---------------------------------------------------------------- the panel
  const signature = () => JSON.stringify([inst, voiceTrack, zoneN, recTab, zonesOf().map(z => [z.zone, z.sample]), Z() ? L.all('partials', {sample: Z().sample}).map(p => [p.partial, p.kind]) : 0, I() ? L.all('inserts', {strip: I().channel}).map(x => [x.slot, x.unit]) : 0, rows('instruments').map(i => i.instrument)]);
  function paintAll(){ paints.forEach(p => { try { p(); } catch (e) { console.error('instrument paint', e); } }); }
  function build(){ const keep = document.activeElement && root.contains(document.activeElement) ? document.activeElement : null, keepSel = keep && (keep.dataset.rectab ? '[data-rectab="' + keep.dataset.rectab + '"]' : keep.dataset.zone && keep.classList.contains('in-zone') ? '.in-zone[data-zone="' + keep.dataset.zone + '"]' : null);
    while (root.firstChild) root.removeChild(root.firstChild); paints = []; sig = signature(); if (!I()) inst = (rows('instruments')[0] || {}).instrument;
    const pick = h('div.in-pick', {role: 'radiogroup', 'aria-label': 'Instrument'}, rows('instruments').map(i => { const ch = L.find('channels', {channel: i.channel}); return h('button', {type: 'button', role: 'radio', 'aria-checked': String(!voiceTrack && i.instrument === inst), 'data-inst': i.instrument, style: '--zc:' + (ch ? ch.color : '#666'), title: i.name + ': a ' + i.kind + ' that plays the ' + (ch ? ch.name : i.channel) + ' channel',
      onclick: () => { voiceTrack = null; inst = i.instrument; zoneN = null; L.select('instrument', inst); FEEL.play('tab'); refresh(true); }, onfocus: () => L.lens({table: 'instruments', key: 'instrument=' + i.instrument, col: 'channel', value: i.channel, note: i.kind})}, h('i'), i.name); }));
    const top = h('div.in-top', {}, pick); root.appendChild(top);
    if (voiceTrack){ const c = L.find('channels', {channel: voiceTrack}), s = c && L.find('sounds', {sound: c.sound});
      root.appendChild(h('div.in-voice', {role: 'note'}, h('h3', {text: (c ? c.name : voiceTrack) + ' has no sampler'}), h('p', {}, 'It is played by one of Groovy\'s own synthesised voices: the sounds row ', h('b', {text: c ? c.sound : '?'}), s ? ' (' + s.name + ', voice "' + s.voice + '": ' + s.about + ').' : '.', ' Its dials are the tones rows in Groovy. Pick an instrument above to see a sampler.'),
        s ? h('div.lf-tablewrap', {}, h('table.lf-table', {}, h('thead', {}, h('tr', {}, L.COLS.sounds.map(k => h('th', {scope: 'col', text: k})))), h('tbody', {}, h('tr', {}, L.COLS.sounds.map(k => h('td', {text: s[k]})))))) : null)); return; }
    if (!I()){ root.appendChild(h('p.lf-hint', {text: 'There are no instruments rows.'})); return; }
    const it = I(), ch = L.find('channels', {channel: it.channel}); top.appendChild(h('span.in-what', {}, 'plays the ', h('b', {text: ch.name}), ' channel'));
    const jump = h('nav.in-jump', {'aria-label': 'Sections of the instrument'}); top.appendChild(jump);
    const master = h('div.in-master'); L.controls('sampler', 'master', inst, {who: who()}).forEach(c => master.appendChild(c)); top.appendChild(master);
    const lf = lfoPic(), row = h('div.in-row', {}, waveCard(), recipeCard(), section('pitch', 'Pitch', '#5b45c9', envPic('p', 'Pitch')), section('filter', 'Filter', '#1d7468', [filterPic(), envPic('f', 'Filter')]), section('amp', 'Loudness', '#b8401f', envPic('a', 'Loudness')), section('lfo', 'Wobble (LFO)', '#93378a', lf), fxCards());
    [...row.children].forEach(card => { const t = card.getAttribute('aria-label').replace(/^Effect (\w): /, 'FX $1 '); jump.appendChild(h('button', {type: 'button', title: 'Go to ' + t, onclick: () => { card.scrollIntoView({block: 'nearest', inline: 'start', behavior: L.calm() ? 'auto' : 'smooth'}); const f = card.querySelector('[tabindex="0"], button, select, input'); if (f) f.focus({preventScroll: true}); FEEL.play('tick'); }}, t)); });
    paints.push(() => { root.classList.toggle('in-tall', body.clientHeight > 560 && innerWidth > 760); root.classList.toggle('in-short', body.clientHeight < 400 && innerWidth > 760); });
    root.appendChild(row); root.appendChild(keyboard()); paintAll(); requestAnimationFrame(paintAll);
    if (keepSel){ const k = root.querySelector(keepSel); if (k) k.focus(); } }
  function refresh(force){ if (force || signature() !== sig) build(); else paintAll(); }
  L.on('change', () => { if (root.isConnected) refresh(false); }); L.on('live', () => { if (root.isConnected) paintAll(); }); L.on('resize', () => { if (root.isConnected) paintAll(); });
  L.on('select', d => { if (d.kind === 'instrument' && d.id && d.id !== inst){ inst = d.id; voiceTrack = null; zoneN = null; refresh(true); }
    else if (d.kind === 'track' && d.id){ const i = L.find('instruments', {channel: d.id}); if (i){ if (voiceTrack || i.instrument !== inst){ voiceTrack = null; inst = i.instrument; zoneN = null; refresh(true); } } else if (voiceTrack !== d.id){ voiceTrack = d.id; refresh(true); } } });
  build(); return {show: paintAll};
});
})();
