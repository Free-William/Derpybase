// SPDX-License-Identifier: Apache-2.0
// DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
//
// Groovy, the arrangement: tracks down the side, bars across. A clip is one clips row (a track playing a pattern
// for some bars); moving, stretching, copying, splitting and deleting it are edits to that row. The ruler holds the
// playhead and the loop range (params rows of the song). A track can open an automation lane: the points of one dial
// (automation rows) on a line you can drag. The strip above the ruler is the whole song as a heat chart from Studio's
// chart engine (notes per bar per track), used as a map: the box on it is what the lanes show.
'use strict';
(function(){
const LOFT = window.LOFT; if (!LOFT) return;
const h = LOFT.h, clamp = LOFT.clamp, FEEL = window.FEEL;
const KEY = 'groovy-loft-arrange';
const MIME = 'application/x-loft';
const num = v => +v;
const tracks = () => LOFT.R.tracks.slice().sort((a, b) => a.order - b.order);
const chan = t => LOFT.find('channels', {channel: t}) || {};
const strip = t => LOFT.find('strips', {strip: t}) || {};
const pat = p => LOFT.find('patterns', {pattern: p}) || {};
const clipRow = id => LOFT.find('clips', {clip: id});
const endOf = c => +c.bar + +c.bars;      // the first bar after the clip
const songBars = () => LOFT.val('song', 'bars');
const playBar = () => Math.floor(LOFT.pos() / 16) + 1;
function newClipId(){ let n = 0; LOFT.R.clips.forEach(c => { const m = /^c(\d+)$/.exec(c.clip); if (m) n = Math.max(n, +m[1]); }); return 'c' + String(n + 1).padStart(2, '0'); }
// the free bars on a track around a bar: [first free bar, first taken bar after], ignoring one clip (the one being moved)
function gapAt(track, bar, skip){ let lo = 1, hi = songBars() + 1; for (const c of LOFT.all('clips', {track})){ if (c.clip === skip) continue; if (endOf(c) <= bar) lo = Math.max(lo, endOf(c)); else if (+c.bar > bar) hi = Math.min(hi, +c.bar); else return null; } return [lo, hi]; }
const overlaps = c => LOFT.all('clips', {track: c.track}).some(o => o.clip !== c.clip && +o.bar < endOf(c) && +c.bar < endOf(o));
const clipSays = c => `${chan(c.track).name || c.track}, ${pat(c.pattern).name || c.pattern}, ${+c.bars === 1 ? 'bar ' + c.bar : 'bars ' + c.bar + ' to ' + (endOf(c) - 1)}${c.mute === '1' ? ', muted' : ''}`;

// ---- the dials a track can automate: its strip's level and pan, and every plain dial of its insert effects
function targetsOf(track){ const out = [], R = LOFT.R;
  R.controls.filter(c => c.panel === 'strip' && (c.param === 'level' || c.param === 'pan')).forEach(c => out.push({owner: 'strip:' + track, param: c.param, c, label: c.label}));
  LOFT.all('inserts', {strip: track}).sort((a, b) => a.slot - b.slot).forEach(x => { const u = LOFT.find('units', {unit: x.unit}) || {};
    R.controls.filter(c => c.panel === 'unit:' + x.unit && c.kind !== 'select').forEach(c => out.push({owner: track + '#' + x.slot, param: c.param, c, label: (u.name || x.unit) + ' ' + c.label.toLowerCase()})); });
  out.forEach(t => { t.key = t.owner + '|' + t.param; t.n = R.automation.filter(a => a.owner === t.owner && a.param === t.param).length; });
  return out; }
const toN = (c, v) => clamp(c.curve === 'log' ? Math.log(v / c.lo) / Math.log(c.hi / c.lo) : (v - c.lo) / (c.hi - c.lo), 0, 1);
function fromN(c, n){ n = clamp(n, 0, 1); let v = c.curve === 'log' ? c.lo * Math.pow(c.hi / c.lo, n) : +c.lo + n * (c.hi - c.lo); v = c.curve === 'log' ? +v.toPrecision(3) : Math.round(v / c.step) * c.step; return clamp(+v.toFixed(4), +c.lo, +c.hi); }

LOFT.view('arrange', body => {
  let saved = {}; try { saved = JSON.parse(localStorage.getItem(KEY) || '{}'); } catch (e) {} if (!saved || typeof saved !== 'object' || Array.isArray(saved)) saved = {};   // a damaged store reads as nothing kept
  const S = {ppb: clamp(+saved.ppb || 36, 12, 120), follow: saved.follow !== false, open: saved.open || {}, target: saved.target || {}, focus: null, drag: null, ghost: null};
  const keep = () => { try { localStorage.setItem(KEY, JSON.stringify({ppb: S.ppb, follow: S.follow, open: S.open, target: S.target})); } catch (e) {} };
  body.classList.add('ar-body');

  // ---------------------------------------------------------------- the frame
  const zoomOut = h('button', {type: 'button', title: 'Show more bars (Ctrl + wheel also zooms)', 'aria-label': 'Zoom out', onclick: () => zoom(S.ppb / 1.3)}, '−');
  const zoomIn = h('button', {type: 'button', title: 'Show fewer, wider bars (Ctrl + wheel also zooms)', 'aria-label': 'Zoom in', onclick: () => zoom(S.ppb * 1.3)}, '+');
  const fitB = h('button', {type: 'button', title: 'Fit the whole song in view', onclick: () => zoom((scroll.clientWidth - headW() - 4) / songBars())}, 'Fit');
  const followB = h('button', {type: 'button', 'aria-pressed': String(S.follow), title: 'Keep the playhead in view while the song plays', onclick: () => { S.follow = !S.follow; followB.setAttribute('aria-pressed', String(S.follow)); keep(); FEEL.play('toggle', {on: S.follow}); }}, 'Follow');
  const barsIn = h('input', {type: 'number', min: 4, max: 256, step: 1, inputmode: 'numeric', 'aria-label': 'Song length in bars', title: 'How many bars the song has',
    onchange: () => { const last = LOFT.R.clips.reduce((m, c) => Math.max(m, endOf(c) - 1), 1), v = clamp(Math.round(+barsIn.value) || 32, 4, 256);
      if (v < last){ LOFT.toast('Not done: a clip still plays in bar ' + last + ', so the song can\'t end before it'); FEEL.play('refuse'); barsIn.value = songBars(); return; }
      LOFT.edit('Song length ' + v + ' bars', () => { LOFT.setVal('song', 'bars', v); if (LOFT.val('song', 'loop_to') > v) LOFT.setVal('song', 'loop_to', v); if (LOFT.val('song', 'loop_from') > v) LOFT.setVal('song', 'loop_from', v); }); },
    onfocus: () => LOFT.lens({table: 'params', key: 'owner=song · param=bars', col: 'value', value: songBars()})});
  const patChip = h('span.ar-pat');
  const tip = h('span.lf-hint.ar-tip', {text: 'Drag a clip to move it, an edge to stretch it, Ctrl-drag to copy. Double-click a lane for a new clip.'});
  body.appendChild(h('div.ar-tools', {}, h('span.ar-zoom', {role: 'group', 'aria-label': 'Zoom'}, zoomOut, zoomIn, fitB), followB, h('label.ar-len', {}, 'Bars ', barsIn), patChip, tip));
  const miniHost = h('div.ar-minichart'), miniView = h('div.ar-miniview', {'aria-hidden': 'true'}), miniHead = h('div.ar-minihead');
  const miniWrap = h('div.ar-miniwrap', {title: 'The whole song: darker means more notes in that bar. Click to go there.'}, miniHost, miniView, miniHead);
  body.appendChild(h('div.ar-mini', {}, h('div.ar-minilabel', {text: 'Whole song'}), miniWrap));
  const sheet = h('div.ar-sheet'), scroll = h('div.ar-scroll', {}, sheet);
  body.appendChild(scroll);
  const playhead = h('div.ar-playhead', {'aria-hidden': 'true'}), loopBand = h('div.ar-loopband', {'aria-hidden': 'true'}), ghost = h('div.ar-ghost', {'aria-hidden': 'true', hidden: true});
  const headW = () => parseFloat(getComputedStyle(sheet).getPropertyValue('--ar-head')) || 150;
  const W = () => songBars() * S.ppb;
  const laneEls = () => [...sheet.querySelectorAll('.ar-lane')];
  function zoom(v, anchorX){ const old = S.ppb; S.ppb = clamp(v, 12, 120); if (S.ppb === old) return; const ax = anchorX == null ? (scroll.clientWidth - headW()) / 2 : anchorX, bar = (scroll.scrollLeft + ax) / old; keep(); paint(); scroll.scrollLeft = bar * S.ppb - ax; paintMiniView(); }
  scroll.addEventListener('wheel', e => { if (!e.ctrlKey && !e.metaKey) return; e.preventDefault(); zoom(S.ppb * (e.deltaY < 0 ? 1.15 : 1 / 1.15), e.clientX - scroll.getBoundingClientRect().left - headW()); }, {passive: false});
  scroll.addEventListener('scroll', () => paintMiniView());

  // ---------------------------------------------------------------- the map: Studio's chart engine, as a heat mark
  let miniSig = '';
  function paintMini(force){ const ts = tracks(), bars = songBars(), rows = [], w = Math.max(120, miniWrap.clientWidth);
    const steps = {}; LOFT.R.patterns.forEach(p => steps[p.pattern] = +p.steps);
    const per = {}; LOFT.R.notes.forEach(n => { const k = n.pattern + '|' + n.channel; (per[k] = per[k] || []).push(+n.step); });
    ts.forEach(t => { const count = {}; LOFT.all('clips', {track: t.track}).forEach(c => { if (c.mute === '1') return; const ns = per[c.pattern + '|' + t.track] || [], st = steps[c.pattern] || 16;
        for (let b = +c.bar; b < endOf(c) && b <= bars; b++){ const from = (b - c.bar) * 16; let n = 0; for (let s = from; s < from + 16; s++){ const local = s % st; ns.forEach(x => { if (x === local) n++; }); } if (n) count[b] = (count[b] || 0) + n; } });
      for (let b = 1; b <= bars; b++) if (count[b]) rows.push({track: chan(t.track).name || t.track, bar: String(b), notes: count[b]}); });
    const sig = JSON.stringify([rows, w, bars]); if (!force && sig === miniSig) return; miniSig = sig;
    const order = []; for (let b = 1; b <= bars; b++) order.push(String(b));
    const res = LOFT.chart(miniHost, rows, {dims: ['track', 'bar'], meas: ['notes'], fields: {track: {name: 'Track', order: ts.map(t => chan(t.track).name || t.track)}, bar: {name: 'Bar', order}, notes: {name: 'Notes'}}},
      {mark: 'heat', y: ['notes']}, {mini: true, width: w, height: 40, anim: false});
    miniWrap.classList.toggle('ar-minirefused', !!(res && res.refused)); const sv = miniHost.querySelector('svg'); if (sv) sv.setAttribute('preserveAspectRatio', 'none'); paintMiniView(); }
  function paintMiniView(){ const w = miniWrap.clientWidth, tot = W() || 1, vis = Math.max(0, scroll.clientWidth - headW());
    miniView.style.left = clamp(scroll.scrollLeft / tot, 0, 1) * w + 'px'; miniView.style.width = clamp(vis / tot, 0, 1) * w + 'px'; }
  let miniDrag = false;
  const miniGo = e => { const r = miniWrap.getBoundingClientRect(), f = clamp((e.clientX - r.left) / r.width, 0, 1); scroll.scrollLeft = f * W() - (scroll.clientWidth - headW()) / 2; return f; };
  miniWrap.addEventListener('pointerdown', e => { miniDrag = true; miniWrap.setPointerCapture(e.pointerId); const f = miniGo(e); LOFT.seek(Math.floor(f * songBars()) * 16); });
  miniWrap.addEventListener('pointermove', e => { if (miniDrag) miniGo(e); });
  miniWrap.addEventListener('pointerup', () => { miniDrag = false; });

  // ---------------------------------------------------------------- drawing the sheet from rows
  function notePath(c, w, hgt){ // a clip's notes as one path: x by step, y by pitch (or the middle for a drum), length by gate
    const p = pat(c.pattern), st = +p.steps || 16, ch = chan(c.track), ns = LOFT.R.notes.filter(n => n.pattern === c.pattern && n.channel === c.track); if (!ns.length) return '';
    const total = +c.bars * 16, sw = w / total, drum = ch.kind === 'drum'; let lo = 127, hi = 0;
    if (!drum) ns.forEach(n => { const m = LOFT.midi(n.pitch); if (m != null){ lo = Math.min(lo, m); hi = Math.max(hi, m); } });
    const top = 15, room = Math.max(4, hgt - top - 5); let d = '';
    for (let rep = 0; rep * st < total; rep++) ns.forEach(n => { const s = rep * st + +n.step; if (s >= total) return; const x = s * sw, m = drum ? null : LOFT.midi(n.pitch);
      const y = drum ? top + room / 2 - 1 : top + room - 2 - (hi > lo ? (m - lo) / (hi - lo) : .5) * (room - 2), len = Math.max(1.5, Math.min(drum ? sw * .7 : +n.gate * sw, w - x) - .5), th = drum ? 2 + 3 * +n.velocity : 2;
      d += `M${x.toFixed(1)} ${(y - (drum ? th / 2 - 1 : 0)).toFixed(1)}h${len.toFixed(1)}v${th.toFixed(1)}h${(-len).toFixed(1)}z`; });
    return d; }
  function clipEl(c){ const p = pat(c.pattern), w = +c.bars * S.ppb - 2, muted = c.mute === '1', notes = LOFT.R.notes.some(n => n.pattern === c.pattern && n.channel === c.track);
    const el = h('div.ar-clip', {role: 'button', tabindex: -1, 'data-clip': c.clip, 'aria-label': clipSays(c) + (notes ? '' : ', no notes for this track in this pattern'), 'aria-pressed': String(LOFT.sel.clip === c.clip),
      style: `left:${(c.bar - 1) * S.ppb + 1}px;width:${w}px;--pc:${p.color || '#555'}`},
      h('span.ar-clipname', {text: (muted ? '🔇 ' : '') + (p.name || c.pattern)}),
      h('svg.ar-notes', {'aria-hidden': 'true', width: w, height: 34, viewBox: `0 0 ${w} 34`, preserveAspectRatio: 'none'}, h('path', {d: notePath(c, w, 34)})),
      h('i.ar-edge.ar-edge-l'), h('i.ar-edge.ar-edge-r'));
    if (muted) el.classList.add('ar-muted'); if (!notes) el.classList.add('ar-empty'); if (LOFT.sel.clip === c.clip) el.classList.add('ar-sel'); if (LOFT.sel.pattern === c.pattern) el.classList.add('ar-samepat');
    if (S.drag && S.drag.id === c.clip){ el.classList.add('ar-dragging'); if (overlaps(c)) el.classList.add('ar-bad'); }
    return el; }
  function headEl(t){ const ch = chan(t.track), st = strip(t.track), g = LOFT.find('strips', {strip: t.group}) || {}, inst = LOFT.find('instruments', {channel: t.track});
    const nAuto = LOFT.R.automation.filter(a => a.owner === 'strip:' + t.track || a.owner.indexOf(t.track + '#') === 0).length;
    const tog = (col, on, word) => () => { LOFT.edit(`${ch.name} ${on ? 'un' + word : word}`, () => { strip(t.track)[col] = on ? '0' : '1'; }); FEEL.play('toggle', {on: !on}); };
    const lensS = col => () => LOFT.lens({table: 'strips', key: 'strip=' + t.track, col, value: st[col]});
    const el = h('div.ar-head', {'data-track': t.track, style: '--tc:' + (ch.color || '#666')},
      h('button.ar-name', {type: 'button', 'aria-pressed': String(LOFT.sel.track === t.track), title: `${ch.name}: ${inst ? 'played by the instrument ' + inst.name : 'plays the sound ' + ch.sound}. Goes to ${g.name || t.group}. Drop a sound here to change it.`,
        onclick: () => { LOFT.select('track', t.track); FEEL.play('tick'); }, onfocus: () => LOFT.lens({table: 'tracks', key: 'track=' + t.track, col: 'group', value: t.group}), onpointerenter: () => LOFT.lens({table: 'channels', key: 'channel=' + t.track, col: inst ? 'kind' : 'sound', value: inst ? ch.kind + ' (instrument ' + inst.instrument + ')' : ch.sound})},
        h('i.ar-chip'), h('span.ar-nm', {}, h('b', {text: ch.name || t.track}), h('small', {text: g.name || t.group}))),
      h('button.ar-ms', {type: 'button', 'aria-pressed': String(st.mute === '1'), 'aria-label': 'Mute ' + ch.name, title: 'Mute this track', onclick: tog('mute', st.mute === '1', 'muted'), onfocus: lensS('mute'), onpointerenter: lensS('mute')}, 'M'),
      h('button.ar-ms.ar-solo', {type: 'button', 'aria-pressed': String(st.solo === '1'), 'aria-label': 'Solo ' + ch.name, title: 'Solo: hear only the soloed tracks', onclick: tog('solo', st.solo === '1', 'soloed'), onfocus: lensS('solo'), onpointerenter: lensS('solo')}, 'S'),
      h('button.ar-ms.ar-autob', {type: 'button', 'aria-expanded': String(!!S.open[t.track]), 'aria-label': 'Automation lane for ' + ch.name + (nAuto ? ', ' + nAuto + ' points' : ''), title: nAuto ? 'A dial on this track moves with the song (' + nAuto + ' points). Show or hide the line' : 'Make a dial on this track move with the song',
        onclick: () => { S.open[t.track] = !S.open[t.track]; keep(); paint(); FEEL.play('toggle', {on: !!S.open[t.track]}); const b = sheet.querySelector(`.ar-head[data-track="${t.track}"] .ar-autob`); if (b) b.focus(); }}, '∿', nAuto ? h('sup', {text: nAuto}) : null));
    if (LOFT.sel.track === t.track) el.classList.add('ar-seltrack'); if (st.mute === '1' || (st.solo !== '1' && LOFT.R.strips.some(s => s.kind === 'channel' && s.solo === '1'))) el.classList.add('ar-quiet');
    LOFT.menuOn(el, () => ({head: ch.name, items: [{t: st.mute === '1' ? 'Unmute' : 'Mute', run: tog('mute', st.mute === '1', 'muted')}, {t: st.solo === '1' ? 'Unsolo' : 'Solo', run: tog('solo', st.solo === '1', 'soloed')},
      {t: S.open[t.track] ? 'Hide the automation lane' : 'Show the automation lane', run: () => { S.open[t.track] = !S.open[t.track]; keep(); paint(); }}, , LOFT.cross ? LOFT.cross.item(t.track) : null, '-',
      {t: 'Mute every clip on this track', off: !LOFT.all('clips', {track: t.track}).some(c => c.mute !== '1'), why: 'Every clip here is muted already', run: () => LOFT.edit('Mute every clip on ' + ch.name, R => R.clips.forEach(c => { if (c.track === t.track) c.mute = '1'; }))},
      {t: 'Unmute every clip on this track', off: !LOFT.all('clips', {track: t.track}).some(c => c.mute === '1'), why: 'No clip here is muted', run: () => LOFT.edit('Unmute every clip on ' + ch.name, R => R.clips.forEach(c => { if (c.track === t.track) c.mute = '0'; }))},
      {t: 'Delete every clip on this track', off: !LOFT.all('clips', {track: t.track}).length, why: 'This track has no clips', run: () => { LOFT.edit('Delete every clip on ' + ch.name, R => { for (let i = R.clips.length - 1; i >= 0; i--) if (R.clips[i].track === t.track) R.clips.splice(i, 1); }); FEEL.play('unsnap'); }}]}));
    el.addEventListener('dragover', e => { const d = LOFT.dragging; if (!d || d.kind !== 'sound') return; e.preventDefault(); el.classList.add('ar-dropon'); });
    el.addEventListener('dragleave', () => el.classList.remove('ar-dropon'));
    el.addEventListener('drop', e => { el.classList.remove('ar-dropon'); const d = dropData(e); if (!d || d.kind !== 'sound') return; e.preventDefault(); setSound(t.track, d.id); });
    return el; }
  function autoRow(t){ const ts = targetsOf(t.track), ch = chan(t.track); let cur = ts.find(x => x.key === S.target[t.track]) || ts.find(x => x.n) || ts[0];
    const pts = () => LOFT.R.automation.filter(a => a.owner === cur.owner && a.param === cur.param).sort((a, b) => a.bar - b.bar);
    const sel = h('select', {'aria-label': 'Which dial of ' + ch.name + ' the line moves', onchange: () => { S.target[t.track] = sel.value; keep(); paint(); const s = sheet.querySelector(`.ar-autohead[data-track="${t.track}"] select`); if (s) s.focus(); }},
      ts.map(x => h('option', {value: x.key, text: x.label + (x.n ? ' (' + x.n + ')' : '')}))); sel.value = cur.key;
    const head = h('div.ar-head.ar-autohead', {'data-track': t.track, style: '--tc:' + (ch.color || '#666')}, sel);
    const Hh = 56, pad = 7, w = W(), x = b => (b - 1) * S.ppb, y = v => pad + (1 - toN(cur.c, v)) * (Hh - 2 * pad), P = pts();
    const svg = h('svg.ar-autosvg', {width: w, height: Hh, 'aria-hidden': 'true'});
    if (P.length){ const d = `M0 ${y(+P[0].value).toFixed(1)} ` + P.map(p => `L${x(+p.bar).toFixed(1)} ${y(+p.value).toFixed(1)}`).join(' ') + ` L${w} ${y(+P[P.length - 1].value).toFixed(1)}`;
      svg.appendChild(h('path.ar-autofill', {d: d + ` L${w} ${Hh} L0 ${Hh} Z`})); svg.appendChild(h('path.ar-autoline', {d})); }
    else { const v = LOFT.val(cur.owner, cur.param); svg.appendChild(h('line.ar-autorest', {x1: 0, x2: w, y1: y(v), y2: y(v)})); }
    const lane = h('div.ar-auto', {'data-track': t.track, 'data-key': cur.key, style: `width:${w}px;--tc:${ch.color || '#666'}`, role: 'group', 'aria-label': `${ch.name} ${cur.label} over the song: ${P.length} points. Double-click to add a point.`}, svg);
    const says = p => `${cur.label} at bar ${+(+p.bar).toFixed(2)}: ${LOFT.fmtVal(cur.c, +p.value)}`;
    P.forEach((p, i) => { const dot = h('button.ar-pt', {type: 'button', 'data-bar': p.bar, 'aria-label': says(p) + '. Arrows move it, Delete removes it', title: says(p), style: {left: x(+p.bar) + 'px', top: y(+p.value) + 'px'}});
      const lens = () => LOFT.lens({table: 'automation', key: `owner=${cur.owner} · param=${cur.param} · bar=${p.bar}`, col: 'value', value: LOFT.fmtVal(cur.c, +p.value)});
      dot.addEventListener('focus', lens); dot.addEventListener('pointerenter', lens);
      dot.addEventListener('pointerdown', e => { if (e.button) return; e.preventDefault(); e.stopPropagation(); dot.focus(); startPoint(e, t.track, cur, +p.bar); });
      dot.addEventListener('keydown', e => { const row = () => LOFT.R.automation.find(a => a.owner === cur.owner && a.param === cur.param && +a.bar === +p.bar), n = toN(cur.c, +p.value);
        const refocus = bar => { const d = sheet.querySelector(`.ar-auto[data-track="${t.track}"] .ar-pt[data-bar="${bar}"]`); if (d) d.focus(); };
        if (e.key === 'Delete' || e.key === 'Backspace'){ e.preventDefault(); LOFT.edit('Remove a point from ' + ch.name + ' ' + cur.label.toLowerCase(), R => { const j = R.automation.indexOf(row()); if (j >= 0) R.automation.splice(j, 1); }); FEEL.play('unsnap'); const l = sheet.querySelector(`.ar-auto[data-track="${t.track}"] .ar-pt`); if (l) l.focus(); return; }
        const dv = {ArrowUp: .04, ArrowDown: -.04, PageUp: .2, PageDown: -.2}[e.key], db = {ArrowLeft: -.25, ArrowRight: .25}[e.key];
        if (dv != null){ e.preventDefault(); const v = fromN(cur.c, n + dv); LOFT.edit(`${ch.name} ${cur.label.toLowerCase()} at bar ${+p.bar}: ${LOFT.fmtVal(cur.c, v)}`, () => { row().value = String(v); }); refocus(p.bar); }
        else if (db != null){ e.preventDefault(); const nb = clamp(+p.bar + db, 1, songBars() + 1); if (LOFT.edit(`Move a point of ${ch.name} ${cur.label.toLowerCase()} to bar ${nb}`, () => { row().bar = String(nb); })) refocus(String(nb)); else refocus(p.bar); } });
      LOFT.menuOn(dot, () => ({head: says(p), items: [{t: 'Remove this point', run: () => { LOFT.edit('Remove a point from ' + ch.name + ' ' + cur.label.toLowerCase(), R => { const j = R.automation.findIndex(a => a.owner === cur.owner && a.param === cur.param && +a.bar === +p.bar); if (j >= 0) R.automation.splice(j, 1); }); FEEL.play('unsnap'); }},
        {t: 'Remove every point of this line', run: () => LOFT.edit('Stop moving ' + ch.name + ' ' + cur.label.toLowerCase(), R => { for (let j = R.automation.length - 1; j >= 0; j--) if (R.automation[j].owner === cur.owner && R.automation[j].param === cur.param) R.automation.splice(j, 1); })}]}));
      lane.appendChild(dot); });
    lane.appendChild(h('i.ar-autonow', {hidden: true}));
    lane.addEventListener('dblclick', e => { if (e.target.closest('.ar-pt')) return; const r = lane.getBoundingClientRect(), bar = clamp(Math.round(((e.clientX - r.left) / S.ppb + 1) * 4) / 4, 1, songBars() + 1), v = fromN(cur.c, 1 - (e.clientY - r.top - pad) / (Hh - 2 * pad));
      if (LOFT.edit(`${ch.name} ${cur.label.toLowerCase()} at bar ${bar}: ${LOFT.fmtVal(cur.c, v)}`, R => R.automation.push({owner: cur.owner, param: cur.param, bar: String(bar), value: String(v)}))) FEEL.play('drop'); });
    lane.addEventListener('pointermove', e => { if (S.drag || e.target.closest('.ar-pt')) return; const r = lane.getBoundingClientRect(), bar = (e.clientX - r.left) / S.ppb + 1, v = LOFT.autoAt(bar)[cur.key];
      LOFT.lens({table: 'automation', key: `owner=${cur.owner} · param=${cur.param}`, col: 'value at bar ' + bar.toFixed(2), value: v == null ? 'no points yet (the dial stays at ' + LOFT.fmtVal(cur.c, LOFT.val(cur.owner, cur.param)) + ')' : LOFT.fmtVal(cur.c, v), note: 'a straight line between points'}); });
    return h('div.ar-row.ar-autorow', {}, head, lane); }
  function paintRuler(ruler){ const bars = songBars(), every = S.ppb >= 26 ? 1 : S.ppb >= 16 ? 2 : 4;
    for (let b = 1; b <= bars; b++) if ((b - 1) % every === 0) ruler.appendChild(h('span.ar-barno' + ((b - 1) % 4 === 0 ? '.ar-bar4' : ''), {style: {left: (b - 1) * S.ppb + 'px'}, text: b}));
    const lf = LOFT.val('song', 'loop_from'), lt = LOFT.val('song', 'loop_to'), onL = !!+LOFT.val('song', 'loop');
    ruler.appendChild(h('i.ar-loop' + (onL ? '.ar-loopon' : ''), {style: {left: (lf - 1) * S.ppb + 'px', width: (lt - lf + 1) * S.ppb + 'px'}}, h('b.ar-loopgrip.ar-loopgrip-l'), h('b.ar-loopgrip.ar-loopgrip-r')));
    loopBand.style.left = headW() + (lf - 1) * S.ppb + 'px'; loopBand.style.width = (lt - lf + 1) * S.ppb + 'px'; loopBand.classList.toggle('ar-loopon', onL);
    ruler.setAttribute('aria-valuemin', 1); ruler.setAttribute('aria-valuemax', bars); }
  let ruler;
  function paint(){ const keepFocus = sheet.contains(document.activeElement) ? document.activeElement : null, fClip = keepFocus && keepFocus.dataset.clip, fPt = keepFocus && keepFocus.classList.contains('ar-pt') ? [keepFocus.closest('.ar-auto').dataset.track, keepFocus.dataset.bar] : null, fRuler = keepFocus && keepFocus.classList.contains('ar-ruler');
    while (sheet.firstChild) sheet.removeChild(sheet.firstChild);
    const w = W(); sheet.style.width = headW() + w + 'px'; sheet.style.setProperty('--ppb', S.ppb + 'px');
    ruler = h('div.ar-ruler', {role: 'slider', tabindex: 0, 'aria-label': 'Playhead and loop range', 'aria-orientation': 'horizontal', style: {width: w + 'px'},
      title: 'Click to move the playhead. Drag to mark the bars to loop. Arrows move the playhead; [ and ] mark the loop from here.'});
    paintRuler(ruler); sheet.appendChild(h('div.ar-row.ar-rulerrow', {}, h('div.ar-head.ar-corner', {}, h('span', {text: 'Tracks'}), h('small', {text: LOFT.R.clips.length + ' clips'})), ruler));
    const lanes = h('div.ar-lanes', {role: 'group', 'aria-label': 'Clips. Arrows move between clips, Alt with arrows moves the clip, Shift with left and right stretches it, Delete removes it, M mutes it, D copies it, S splits it at the playhead.'});
    const all = LOFT.R.clips, first = S.focus && clipRow(S.focus) ? S.focus : (all.slice().sort((a, b) => a.bar - b.bar)[0] || {}).clip;
    tracks().forEach(t => { const lane = h('div.ar-lane', {'data-track': t.track, style: `width:${w}px;--tc:${chan(t.track).color || '#666'}`});
      LOFT.all('clips', {track: t.track}).forEach(c => { const el = clipEl(c); if (c.clip === first) el.tabIndex = 0; lane.appendChild(el); });
      if (LOFT.sel.track === t.track) lane.classList.add('ar-seltrack');
      lanes.appendChild(h('div.ar-row', {}, headEl(t), lane)); if (S.open[t.track]) lanes.appendChild(autoRow(t)); });
    if (!all.length) lanes.tabIndex = 0;
    sheet.appendChild(lanes); sheet.appendChild(loopBand); sheet.appendChild(ghost); sheet.appendChild(playhead);
    barsIn.value = songBars(); if (document.activeElement === barsIn) barsIn.value = songBars();
    const sp = LOFT.sel.pattern && pat(LOFT.sel.pattern); while (patChip.firstChild) patChip.removeChild(patChip.firstChild);
    if (sp && sp.pattern){ patChip.appendChild(h('i', {style: {background: sp.color}})); patChip.appendChild(document.createTextNode('New clips play ' + sp.name)); }
    movePlayhead(LOFT.pos(), true);
    if (fClip){ const el = sheet.querySelector(`.ar-clip[data-clip="${fClip}"]`) || sheet.querySelector('.ar-clip[tabindex="0"]'); if (el) el.focus({preventScroll: true}); }
    else if (fPt){ const el = sheet.querySelector(`.ar-auto[data-track="${fPt[0]}"] .ar-pt[data-bar="${fPt[1]}"]`); if (el) el.focus({preventScroll: true}); }
    else if (fRuler) ruler.focus({preventScroll: true}); }

  // ---------------------------------------------------------------- the playhead
  let lastX = -1;
  function movePlayhead(pos, force){ const x = pos / 16 * S.ppb; if (!force && Math.abs(x - lastX) < .25) return; lastX = x; playhead.style.transform = `translateX(${(headW() + x).toFixed(1)}px)`;
    if (ruler){ const b = Math.floor(pos / 16) + 1; ruler.setAttribute('aria-valuenow', b); ruler.setAttribute('aria-valuetext', 'Bar ' + b + (+LOFT.val('song', 'loop') ? ', looping bars ' + LOFT.val('song', 'loop_from') + ' to ' + LOFT.val('song', 'loop_to') : '')); }
    miniHead.style.left = clamp(pos / 16 / songBars(), 0, 1) * 100 + '%'; }
  LOFT.on('frame', d => { movePlayhead(LOFT.calm() && d.on ? Math.floor(d.pos / 4) * 4 : d.pos);
    if (d.on && S.follow && !S.drag){ const x = d.pos / 16 * S.ppb, vis = scroll.clientWidth - headW(); if (x < scroll.scrollLeft || x > scroll.scrollLeft + vis * .88) scroll.scrollLeft = Math.max(0, x - vis * .12); }
    if (d.on){ const bar = d.pos / 16 + 1, au = LOFT.autoAt(bar); sheet.querySelectorAll('.ar-auto').forEach(l => { const now = l.querySelector('.ar-autonow'), v = au[l.dataset.key]; if (v == null){ now.hidden = true; return; }
        const t = targetsOf(l.dataset.track).find(x => x.key === l.dataset.key); if (!t) return; now.hidden = false; now.style.left = (bar - 1) * S.ppb + 'px'; now.style.top = 7 + (1 - toN(t.c, v)) * 42 + 'px'; }); }
    else if (wasOn) sheet.querySelectorAll('.ar-autonow').forEach(n => { n.hidden = true; });
    wasOn = d.on; });
  let wasOn = false;
  LOFT.on('step', d => { if (LOFT.calm()) return; const seen = new Set(); d.hits.forEach(hh => seen.add(hh.clip)); seen.forEach(id => { const el = sheet.querySelector(`.ar-clip[data-clip="${id}"]`); if (!el) return; el.classList.remove('ar-hit'); void el.offsetWidth; el.classList.add('ar-hit'); }); });

  // ---------------------------------------------------------------- the ruler: seek, and drag out a loop
  const barAtX = (clientX, el) => { const r = (el || ruler).getBoundingClientRect(); return clamp(Math.floor((clientX - r.left) / S.ppb) + 1, 1, songBars()); };
  sheet.addEventListener('pointerdown', e => { const rl = e.target.closest('.ar-ruler'); if (!rl || e.button) return; e.preventDefault(); rl.focus({preventScroll: true});
    const grip = e.target.closest('.ar-loopgrip'), b0 = grip ? (grip.classList.contains('ar-loopgrip-l') ? LOFT.val('song', 'loop_to') : LOFT.val('song', 'loop_from')) : barAtX(e.clientX, rl), x0 = e.clientX; let moved = !!grip;
    const move = ev => { if (!moved && Math.abs(ev.clientX - x0) < 5) return; if (!moved){ moved = true; LOFT.begin(); } else LOFT.begin(); const b = barAtX(ev.clientX), a = Math.min(b0, b), z = Math.max(b0, b);
      if (LOFT.val('song', 'loop_from') === a && LOFT.val('song', 'loop_to') === z && +LOFT.val('song', 'loop')) return;
      LOFT.setVal('song', 'loop_from', a); LOFT.setVal('song', 'loop_to', z); LOFT.setVal('song', 'loop', 1); S.drag = {kind: 'loop'}; LOFT.live(['params']);
      LOFT.lens({table: 'params', key: 'owner=song · param=loop_from, loop_to', col: 'value', value: a + ' to ' + z, note: (z - a + 1) + ' bars'}); };
    const up = ev => { window.removeEventListener('pointermove', move); window.removeEventListener('pointerup', up); S.drag = null;
      if (moved){ if (LOFT.commit('Loop bars ' + LOFT.val('song', 'loop_from') + ' to ' + LOFT.val('song', 'loop_to'))) FEEL.play('snap'); else paint(); }
      else { LOFT.seek((barAtX(ev.clientX) - 1) * 16); FEEL.play('tick'); } };
    window.addEventListener('pointermove', move); window.addEventListener('pointerup', up); });
  sheet.addEventListener('keydown', e => { if (!e.target.classList.contains('ar-ruler')) return; const b = playBar(), go = n => { e.preventDefault(); LOFT.seek((clamp(n, 1, songBars()) - 1) * 16); };
    if (e.key === 'ArrowLeft') go(b - (e.shiftKey ? 4 : 1)); else if (e.key === 'ArrowRight') go(b + (e.shiftKey ? 4 : 1)); else if (e.key === 'Home') go(1); else if (e.key === 'End') go(songBars()); else if (e.key === 'PageUp') go(b - 4); else if (e.key === 'PageDown') go(b + 4);
    else if (e.key === '['){ e.preventDefault(); LOFT.edit('Loop from bar ' + b, () => { LOFT.setVal('song', 'loop_from', b); if (LOFT.val('song', 'loop_to') < b) LOFT.setVal('song', 'loop_to', b); LOFT.setVal('song', 'loop', 1); }); }
    else if (e.key === ']'){ e.preventDefault(); LOFT.edit('Loop to bar ' + b, () => { LOFT.setVal('song', 'loop_to', b); if (LOFT.val('song', 'loop_from') > b) LOFT.setVal('song', 'loop_from', b); LOFT.setVal('song', 'loop', 1); }); } });

  // ---------------------------------------------------------------- clips: pointer
  const laneAt = y => { let best = null; laneEls().forEach(l => { const r = l.getBoundingClientRect(); if (y >= r.top && y < r.bottom) best = l; }); return best; };
  sheet.addEventListener('pointerdown', e => { const el = e.target.closest('.ar-clip'); if (!el || e.button) return; const c = clipRow(el.dataset.clip); if (!c) return; e.preventDefault();
    const edge = e.target.classList.contains('ar-edge-l') ? 'l' : e.target.classList.contains('ar-edge-r') ? 'r' : null, copy = !edge && (e.ctrlKey || e.altKey || e.metaKey);
    const d = S.drag = {kind: 'clip', id: c.clip, mode: edge || 'move', x0: e.clientX, y0: e.clientY, bar: +c.bar, bars: +c.bars, track: c.track, moved: false, copy, from: c.clip};
    S.focus = c.clip; LOFT.select('clip', c.clip); LOFT.select('track', c.track); LOFT.select('pattern', c.pattern); lensClip(c);
    const move = ev => { const dx = ev.clientX - d.x0, db = Math.round(dx / S.ppb); if (!d.moved && Math.abs(dx) < 4 && Math.abs(ev.clientY - d.y0) < 6) return;
      LOFT.begin();
      if (!d.moved){ d.moved = true; if (d.copy){ const src = clipRow(d.from), nc = Object.assign({}, src, {clip: newClipId()}); LOFT.R.clips.push(nc); d.id = nc.clip; S.focus = nc.clip; } }
      const row = clipRow(d.id); if (!row) return; const before = row.bar + '|' + row.bars + '|' + row.track;
      if (d.mode === 'move'){ row.bar = String(clamp(d.bar + db, 1, songBars() - d.bars + 1)); const l = laneAt(ev.clientY); if (l) row.track = l.dataset.track; }
      else if (d.mode === 'r') row.bars = String(clamp(d.bars + db, 1, Math.min(64, songBars() - d.bar + 1)));
      else { const nb = clamp(d.bar + db, 1, d.bar + d.bars - 1); row.bar = String(nb); row.bars = String(d.bar + d.bars - nb); }
      if (before !== row.bar + '|' + row.bars + '|' + row.track){ LOFT.live(['clips']); lensClip(row, overlaps(row) ? 'another clip is here: letting go will put it back' : d.copy ? 'copying' : ''); if (!LOFT.calm()) FEEL.play('tick'); } };
    const up = () => { window.removeEventListener('pointermove', move); window.removeEventListener('pointerup', up); window.removeEventListener('pointercancel', up); S.drag = null;
      if (!d.moved){ paint(); const f = sheet.querySelector(`.ar-clip[data-clip="${d.id}"]`); if (f) f.focus({preventScroll: true}); return; }
      const row = clipRow(d.id), verb = d.copy ? 'Copy' : d.mode === 'move' ? 'Move' : 'Stretch', ok = LOFT.commit(`${verb} ${pat(row.pattern).name} on ${chan(row.track).name} to ${+row.bars === 1 ? 'bar ' + row.bar : 'bars ' + row.bar + ' to ' + (endOf(row) - 1)}`);
      if (ok){ FEEL.play('snap'); LOFT.select('clip', d.id); LOFT.select('track', row.track); } else { S.focus = d.from; paint(); }
      const f = sheet.querySelector(`.ar-clip[data-clip="${ok ? d.id : d.from}"]`); if (f){ f.focus({preventScroll: true}); if (ok && !LOFT.calm()){ f.classList.add('ar-landed'); setTimeout(() => f.classList.remove('ar-landed'), 320); } } };
    window.addEventListener('pointermove', move); window.addEventListener('pointerup', up); window.addEventListener('pointercancel', up); });
  function lensClip(c, note){ LOFT.lens({table: 'clips', key: 'clip=' + c.clip, col: 'track, pattern, bar, bars', value: `${c.track}, ${c.pattern}, ${c.bar}, ${c.bars}`, note: note || (c.mute === '1' ? 'muted' : '')}); }
  sheet.addEventListener('pointerover', e => { if (S.drag) return; const el = e.target.closest('.ar-clip'); if (el){ const c = clipRow(el.dataset.clip); if (c) lensClip(c); } });
  sheet.addEventListener('focusin', e => { const el = e.target.closest('.ar-clip'); if (el){ const c = clipRow(el.dataset.clip); if (c){ S.focus = c.clip; sheet.querySelectorAll('.ar-clip[tabindex="0"]').forEach(x => { if (x !== el) x.tabIndex = -1; }); el.tabIndex = 0; lensClip(c); } } });
  sheet.addEventListener('dblclick', e => { const lane = e.target.closest('.ar-lane'); if (!lane || e.target.closest('.ar-clip')) return; addClip(LOFT.sel.pattern, lane.dataset.track, barAtX(e.clientX, lane)); });

  // ---------------------------------------------------------------- clips: what you can do to one
  function addClip(pattern, track, bar, bars){ track = track || LOFT.sel.track || (tracks()[0] || {}).track; if (!track) return false;
    if (!pattern){ const mine = LOFT.all('clips', {track}).sort((a, b) => Math.abs(a.bar - bar) - Math.abs(b.bar - bar))[0]; pattern = mine ? mine.pattern : (LOFT.R.patterns[0] || {}).pattern; }
    bar = clamp(bar || playBar(), 1, songBars()); const p = pat(pattern), ch = chan(track), gap = gapAt(track, bar);
    if (!gap){ LOFT.toast(`Not done: ${ch.name} already plays a clip in bar ${bar}; a track plays one clip at a time`); FEEL.play('refuse'); return false; }
    const want = bars || Math.max(Math.ceil(+p.steps / 16), 4), n = clamp(Math.min(want, gap[1] - bar), 1, 64), id = newClipId();
    const ok = LOFT.edit(`New clip: ${p.name} on ${ch.name}, ${n === 1 ? 'bar ' + bar : 'bars ' + bar + ' to ' + (bar + n - 1)}`, R => R.clips.push({clip: id, track, pattern, bar: String(bar), bars: String(n), mute: '0'}));
    if (ok){ FEEL.play('drop'); S.focus = id; LOFT.select('clip', id); paint(); const el = sheet.querySelector(`.ar-clip[data-clip="${id}"]`); if (el && !LOFT.calm()){ el.classList.add('ar-landed'); setTimeout(() => el.classList.remove('ar-landed'), 320); }
      if (!LOFT.R.notes.some(x => x.pattern === pattern && x.channel === track)) LOFT.toast(`${p.name} has no notes for ${ch.name} yet, so this clip is silent`); }
    return ok ? id : false; }
  function setSound(track, sound){ const ch = chan(track), s = LOFT.find('sounds', {sound}); if (!s || !ch.channel) return false;
    const no = why => { LOFT.toast('Not done: ' + why); FEEL.play('refuse'); return false; };
    if (LOFT.find('instruments', {channel: track})) return no(`${ch.name} is played by an instrument, not a sound`);
    if (s.kind !== ch.kind) return no(`${s.name} is a ${s.kind} sound and ${ch.name} is a ${ch.kind} channel`);
    if (ch.sound === sound) return no(`${ch.name} already plays ${s.name}`);
    const ok = LOFT.edit(`${ch.name} plays ${s.name}`, () => { chan(track).sound = sound; }); if (ok){ FEEL.play('snap'); LOFT.audition(track, ch.kind === 'drum' ? null : LOFT.midi(ch.root)); } return ok; }
  const act = {
    mute(c){ const on = c.mute === '1'; LOFT.edit((on ? 'Unmute ' : 'Mute ') + pat(c.pattern).name + ' on ' + chan(c.track).name, () => { clipRow(c.clip).mute = on ? '0' : '1'; }); FEEL.play('toggle', {on}); },
    remove(c){ const next = neighbour(c, 1) || neighbour(c, -1); LOFT.edit('Delete ' + pat(c.pattern).name + ' on ' + chan(c.track).name, R => { const i = R.clips.findIndex(x => x.clip === c.clip); if (i >= 0) R.clips.splice(i, 1); }); FEEL.play('unsnap'); S.focus = next ? next.clip : null; paint(); focusClip(S.focus); },
    copy(c){ const gap = gapAt(c.track, endOf(c)); if (endOf(c) > songBars() || !gap || gap[1] - endOf(c) < 1){ LOFT.toast('Not done: there is no free bar after this clip for a copy'); FEEL.play('refuse'); return; }
      const id = newClipId(), n = Math.min(+c.bars, gap[1] - endOf(c)); if (LOFT.edit('Copy ' + pat(c.pattern).name + ' on ' + chan(c.track).name + ' to bar ' + endOf(c), R => R.clips.push(Object.assign({}, c, {clip: id, bar: String(endOf(c)), bars: String(n)})))){ FEEL.play('snap'); S.focus = id; paint(); focusClip(id); } },
    canSplit(c){ const b = playBar(); return b > +c.bar && b < endOf(c); },
    split(c){ const b = playBar(); if (!act.canSplit(c)){ LOFT.toast('Not done: the playhead (bar ' + b + ') is not inside this clip, past its first bar'); FEEL.play('refuse'); return; }
      const id = newClipId(); if (LOFT.edit('Split ' + pat(c.pattern).name + ' on ' + chan(c.track).name + ' at bar ' + b, R => { const row = clipRow(c.clip), end = endOf(row); row.bars = String(b - row.bar); R.clips.push(Object.assign({}, row, {clip: id, bar: String(b), bars: String(end - b)})); })) FEEL.play('snap'); },
    setPattern(c, p){ LOFT.edit(chan(c.track).name + ' bar ' + c.bar + ' plays ' + pat(p).name, () => { clipRow(c.clip).pattern = p; }); FEEL.play('snap'); },
    shift(c, db, dt){ const ts = tracks().map(t => t.track), ti = clamp(ts.indexOf(c.track) + dt, 0, ts.length - 1), nb = clamp(+c.bar + db, 1, songBars() - c.bars + 1); if (nb === +c.bar && ts[ti] === c.track) return;
      if (LOFT.edit(`Move ${pat(c.pattern).name} on ${chan(ts[ti]).name} to bar ${nb}`, () => { const r = clipRow(c.clip); r.bar = String(nb); r.track = ts[ti]; })) FEEL.play('tick'); },
    stretch(c, d){ const n = clamp(+c.bars + d, 1, Math.min(64, songBars() - c.bar + 1)); if (n === +c.bars) return; if (LOFT.edit(`Stretch ${pat(c.pattern).name} on ${chan(c.track).name} to ${n} ${n === 1 ? 'bar' : 'bars'}`, () => { clipRow(c.clip).bars = String(n); })) FEEL.play('tick'); },
  };
  function neighbour(c, dir){ const cs = LOFT.all('clips', {track: c.track}).sort((a, b) => a.bar - b.bar), i = cs.findIndex(x => x.clip === c.clip); return cs[i + dir] || null; }
  function across(c, dir){ const ts = tracks().map(t => t.track); let i = ts.indexOf(c.track) + dir; for (; i >= 0 && i < ts.length; i += dir){ const cs = LOFT.all('clips', {track: ts[i]}); if (cs.length) return cs.sort((a, b) => Math.abs(a.bar - c.bar) - Math.abs(b.bar - c.bar))[0]; } return null; }
  function focusClip(id){ const el = id && sheet.querySelector(`.ar-clip[data-clip="${id}"]`); if (el){ el.focus(); el.scrollIntoView({block: 'nearest', inline: 'nearest'}); } else { const any = sheet.querySelector('.ar-clip[tabindex="0"]') || sheet.querySelector('.ar-lanes'); if (any && any.focus) any.focus(); } }
  sheet.addEventListener('keydown', e => { const el = e.target.closest('.ar-clip'); if (!el || e.ctrlKey || e.metaKey) return; const c = clipRow(el.dataset.clip); if (!c) return; const k = e.key;
    const arrows = {ArrowLeft: [-1, 0], ArrowRight: [1, 0], ArrowUp: [0, -1], ArrowDown: [0, 1]}[k];
    if (arrows){ e.preventDefault(); if (e.altKey){ act.shift(c, arrows[0], arrows[1]); focusClip(c.clip); } else if (e.shiftKey && arrows[0]){ act.stretch(c, arrows[0]); focusClip(c.clip); }
      else { const to = arrows[0] ? neighbour(c, arrows[0]) : across(c, arrows[1]); if (to) focusClip(to.clip); else FEEL.play('bonk'); } return; }
    if (e.altKey) return;
    if (k === 'Home' || k === 'End'){ e.preventDefault(); const cs = LOFT.all('clips', {track: c.track}).sort((a, b) => a.bar - b.bar); focusClip(cs[k === 'Home' ? 0 : cs.length - 1].clip); }
    else if (k === 'Enter' || k === ' '){ e.preventDefault(); e.stopPropagation(); LOFT.select('clip', c.clip); LOFT.select('track', c.track); LOFT.select('pattern', c.pattern); LOFT.seek((c.bar - 1) * 16); FEEL.play('tick'); focusClip(c.clip); }
    else if (k === 'Delete' || k === 'Backspace'){ e.preventDefault(); act.remove(c); }
    else if (k === 'm' || k === 'M'){ e.preventDefault(); act.mute(c); focusClip(c.clip); }
    else if (k === 'd' || k === 'D'){ e.preventDefault(); act.copy(c); }
    else if (k === 's' || k === 'S'){ e.preventDefault(); act.split(c); focusClip(c.clip); } });
  LOFT.menuOn(sheet, e => { const el = e.target.closest('.ar-clip'); if (el){ const c = clipRow(el.dataset.clip); if (!c) return null; S.focus = c.clip;
      return {head: clipSays(c), items: [{t: c.mute === '1' ? 'Unmute' : 'Mute', hint: 'M', run: () => { act.mute(c); focusClip(c.clip); }}, {t: 'Copy to the bars after it', hint: 'D', run: () => act.copy(c)},
        {t: 'Split at the playhead', hint: 'S', off: !act.canSplit(c), why: 'The playhead (bar ' + playBar() + ') is not inside this clip, past its first bar', run: () => { act.split(c); focusClip(c.clip); }}, '-',
        ...LOFT.R.patterns.map(p => ({t: 'Play ' + p.name, tick: p.pattern === c.pattern, hint: LOFT.R.notes.some(n => n.pattern === p.pattern && n.channel === c.track) ? '' : 'no notes here', run: () => { if (p.pattern !== c.pattern) act.setPattern(c, p.pattern); focusClip(c.clip); }})), '-',
        {t: 'Delete', hint: 'Del', run: () => act.remove(c)}]}; }
    const lane = e.target.closest('.ar-lane'); if (lane && e.clientX){ const bar = barAtX(e.clientX, lane), ch = chan(lane.dataset.track);
      return {head: ch.name + ', bar ' + bar, items: LOFT.R.patterns.map(p => ({t: 'New clip: ' + p.name, hint: LOFT.R.notes.some(n => n.pattern === p.pattern && n.channel === lane.dataset.track) ? '' : 'no notes here', run: () => addClip(p.pattern, lane.dataset.track, bar)}))}; }
    return null; });

  // ---------------------------------------------------------------- automation points: pointer
  function startPoint(e, track, cur, bar0){ const lane = e.target.closest('.ar-auto'), r = () => lane.isConnected ? lane.getBoundingClientRect() : sheet.querySelector(`.ar-auto[data-track="${track}"]`).getBoundingClientRect(); let bar = bar0, moved = false;
    S.drag = {kind: 'point'}; const row = () => LOFT.R.automation.find(a => a.owner === cur.owner && a.param === cur.param && +a.bar === bar);
    const move = ev => { const rc = r(), nb = clamp(Math.round(((ev.clientX - rc.left) / S.ppb + 1) * 4) / 4, 1, songBars() + 1), v = fromN(cur.c, 1 - (ev.clientY - rc.top - 7) / 42), a = row(); if (!a) return;
      if (+a.bar === nb && +a.value === v) return; LOFT.begin(); moved = true;
      if (!LOFT.R.automation.some(o => o !== a && o.owner === cur.owner && o.param === cur.param && +o.bar === nb)){ a.bar = String(nb); bar = nb; } a.value = String(v); LOFT.live(['automation']);
      LOFT.lens({table: 'automation', key: `owner=${cur.owner} · param=${cur.param} · bar=${a.bar}`, col: 'value', value: LOFT.fmtVal(cur.c, v)}); };
    const up = () => { window.removeEventListener('pointermove', move); window.removeEventListener('pointerup', up); S.drag = null; if (moved){ if (LOFT.commit(`${chan(track).name} ${cur.label.toLowerCase()} at bar ${bar}: ${LOFT.fmtVal(cur.c, +row().value)}`)) FEEL.play('snap'); }
      const d = sheet.querySelector(`.ar-auto[data-track="${track}"] .ar-pt[data-bar="${bar}"]`); if (d) d.focus({preventScroll: true}); };
    window.addEventListener('pointermove', move); window.addEventListener('pointerup', up); }

  // ---------------------------------------------------------------- drops from the browser
  function dropData(e){ try { const raw = e.dataTransfer.getData(MIME) || e.dataTransfer.getData('text/plain'); const d = JSON.parse(raw); return d && d.kind ? d : LOFT.dragging; } catch (err) { return LOFT.dragging || null; } }
  function showGhost(lane, bar, p){ const gap = gapAt(lane.dataset.track, bar), n = gap ? clamp(Math.min(Math.max(Math.ceil(+p.steps / 16), 4), gap[1] - bar), 1, 64) : 1, lr = lane.getBoundingClientRect(), sr = sheet.getBoundingClientRect();
    ghost.hidden = false; ghost.style.left = lr.left - sr.left + (bar - 1) * S.ppb + 'px'; ghost.style.top = lr.top - sr.top + 'px'; ghost.style.width = n * S.ppb + 'px'; ghost.style.height = lr.height + 'px'; ghost.style.setProperty('--pc', p.color || '#555');
    ghost.classList.toggle('ar-bad', !gap); ghost.textContent = gap ? p.name : 'Taken';
    LOFT.lens({table: 'clips', key: 'a new row', col: 'track, pattern, bar, bars', value: `${lane.dataset.track}, ${p.pattern}, ${bar}, ${n}`, note: gap ? 'let go to add it' : 'a clip already plays here'}); }
  sheet.addEventListener('dragover', e => { const d = LOFT.dragging, lane = e.target.closest('.ar-lane'); if (!d || d.kind !== 'pattern' || !lane){ ghost.hidden = true; return; } e.preventDefault(); e.dataTransfer.dropEffect = 'copy'; showGhost(lane, barAtX(e.clientX, lane), pat(d.id)); });
  sheet.addEventListener('dragleave', e => { if (!sheet.contains(e.relatedTarget)) ghost.hidden = true; });
  sheet.addEventListener('drop', e => { ghost.hidden = true; const lane = e.target.closest('.ar-lane'), d = dropData(e); if (!lane || !d || d.kind !== 'pattern') return; e.preventDefault(); addClip(d.id, lane.dataset.track, barAtX(e.clientX, lane)); });
  document.addEventListener('dragend', () => { ghost.hidden = true; });

  // ---------------------------------------------------------------- keeping in step
  LOFT.on('change', () => { paint(); paintMini(); });
  LOFT.on('live', d => { if (!d.tables || d.tables.some(t => t === 'clips' || t === 'automation' || t === 'params' || t === 'strips')) paint(); });
  LOFT.on('select', d => { if (d.kind === 'pattern' || d.kind === 'track' || d.kind === 'clip'){ if (!S.drag) paint(); if (d.kind === 'track' && d.id){ const hd = sheet.querySelector(`.ar-head[data-track="${d.id}"]`); if (hd && !sheet.contains(document.activeElement)) hd.scrollIntoView({block: 'nearest'}); } } });
  LOFT.on('seek', () => movePlayhead(LOFT.pos(), true));
  LOFT.on('resize', () => { paintMini(); paintMiniView(); });
  if (window.ResizeObserver) new ResizeObserver(() => { paintMini(); paintMiniView(); }).observe(miniWrap);
  LOFT.arrange = {addClip, setSound, act, state: S, zoom, paint};
  paint(); paintMini(true);
  return {show(){ paintMini(true); paintMiniView(); }};
});
})();
