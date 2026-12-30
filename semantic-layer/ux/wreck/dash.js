// SPDX-License-Identifier: Apache-2.0
// DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
// The dashboard around the flow (Will 12-30 04:06Z): the patient flow is one tile of four (flow, full patient
// dashboard, condition network, tall attribute filter), one contiguous grid. ?fly=1 opens zoomed in on the flow
// with an unreasonable crowd and a plain semantic layer; zooming out brings the other tiles AND the layer objects
// they use into view. Two cameras (rows/dash.csv): dolly (a camera move) and unfold (a layout move).
// The flow itself gets the low-bar pieces from Patient journeys: KPI tiles per band, a big clock and a census strip.
// The tall filter asks in words: rows/asks.csv turns "two visits in a year" into the attribute, operator and value.
(function () {
  'use strict';
  const R = window.WRECK_ROWS, K = window.WRECK_KIT, $ = q => document.querySelector(q);
  const { h, s, clear, fmt, play, calm } = K;
  const Q = new URLSearchParams(location.search || window.WRECK_Q || '');   // WRECK_Q: a copy of the page can open as a fly-away without a query string
  const D = R.dash, CAMS = D.filter(r => r.kind === 'cam'), TALL = R.tall, ASK = R.asks;
  const fly = Q.has('fly') && Q.get('fly') !== '0', dash = fly || (Q.has('dash') && Q.get('dash') !== '0');
  let B = (Q.get('fly') || Q.get('dash')) === 'board' ? 'board' : 'flow';   // which board: the flow one, or the classic one
  const SETG = key => { const r = D.find(x => x.kind === 'set' && x.key === key && x.board === B) || D.find(x => x.kind === 'set' && x.key === key && !x.board); return r ? r.value.replace(/;/g, ',') : ''; };
  const TILES = () => D.filter(r => r.kind === 'tile' && r.board === B);
  let cam = CAMS.some(c => c.key === Q.get('cam')) ? Q.get('cam') : CAMS[0].key;
  const ms = k => calm() ? 0 : +SETG(k);
  if (dash) window.WRECK_START = { n: +(Q.get('dots') || SETG('start_dots')), who: +SETG('start_who') };
  else if (Q.get('dots')) window.WRECK_START = { n: +Q.get('dots') };

  // ---------- the flow's low bar, from Patient journeys: KPI tiles per band, a big clock, a census strip ----------
  const t1r = $('.t1right'), jwrap = $('#jwrap');
  const bands = [...new Set(R.journey.map(r => r.band))];
  const kpi = h('div', { class: 'jkpi', role: 'group', 'aria-label': 'Patients in each part of care right now; press one to ring its places on the flow' });
  const clock = h('div', { class: 'jclock', 'aria-live': 'off' }, [h('b', { text: '—' }), h('span', { text: 'on the flow' })]);
  const census = h('canvas', { class: 'census', 'aria-label': 'Census: how many patients sit in each part of care as the clock plays; click to jump there' });
  t1r.insertBefore(h('div', { class: 'jtop' }, [kpi, clock]), t1r.firstChild);
  t1r.insertBefore(census, $('.jctl'));
  const ring = s('svg', { class: 'jring', 'aria-hidden': 'true' }); jwrap.append(ring);
  const bandCol = b => { const r = R.journey.find(x => x.band === b), st = R.settings.find(x => x.setting === r.node); return st ? st.color : '#64748b'; };
  const KP = bands.map(b => ({ band: b, label: b === 'Community' ? 'Home' : b === 'After' ? 'Died or not in the plan' : b, col: bandCol(b), n: 0, el: null }));
  let ringBand = null;
  for (const k of KP) {
    k.el = h('button', { type: 'button', class: 'kp', 'aria-pressed': 'false', style: '--kc:' + k.col, on: { click: () => { ringBand = ringBand === k.band ? null : k.band; KP.forEach(x => x.el.setAttribute('aria-pressed', x.band === ringBand)); play(ringBand ? 'mark' : 'clear'); paintCensus(); if (window.WRECK) WRECK.kick(); } } },
      [h('b', { text: '—' }), h('span', { text: k.label })]);
    kpi.append(k.el);
  }
  const CN = 240; let cens = [], censKey = '';
  function paintCensus() {
    const r = census.getBoundingClientRect(), dpr = Math.min(2, window.devicePixelRatio || 1), W = Math.max(50, Math.round(r.width * dpr)), H = Math.max(20, Math.round(r.height * dpr));
    if (census.width !== W || census.height !== H) { census.width = W; census.height = H; }
    const g = census.getContext('2d'); g.clearRect(0, 0, W, H);
    let mx = 1; for (const c of cens) if (c) { const t = c.reduce((a, v, i) => a + (KP[i].band === 'After' || KP[i].band === 'Community' ? 0 : v), 0); if (t > mx) mx = t; }
    // stacked bands of people in care (home and after are left out: they would flatten the rest)
    const order = KP.map((k, i) => i).filter(i => KP[i].band !== 'After' && KP[i].band !== 'Community');
    const base = new Float32Array(CN);
    for (const i of order) {
      g.beginPath(); let started = false;
      for (let x = 0; x < CN; x++) { const c = cens[x]; if (!c) { started = false; continue; } const X = x / (CN - 1) * W, Y = H - (base[x] + c[i]) / mx * (H - 2); if (!started) { g.moveTo(X, H - base[x] / mx * (H - 2)); started = true; } g.lineTo(X, Y); }
      for (let x = CN - 1; x >= 0; x--) { const c = cens[x]; if (!c) continue; g.lineTo(x / (CN - 1) * W, H - base[x] / mx * (H - 2)); }
      g.globalAlpha = ringBand && ringBand !== KP[i].band ? 0.18 : 0.75; g.fillStyle = KP[i].col; g.fill();
      for (let x = 0; x < CN; x++) if (cens[x]) base[x] += cens[x][i];
    }
    g.globalAlpha = 1;
    if (window.WRECK) { const v = +$('#tday').value / 1000, X = v * W; g.fillStyle = getComputedStyle(document.body).getPropertyValue('--ink'); g.fillRect(X - dpr * 0.75, 0, dpr * 1.5, H); }
  }
  census.addEventListener('click', ev => { const r = census.getBoundingClientRect(), t = $('#tday'); t.value = Math.round((ev.clientX - r.left) / r.width * 1000); t.dispatchEvent(new Event('input')); });
  const MONTHS = ['Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun', 'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec'];
  function onFrame(cnt, J) {
    const W = WRECK.W, NS = WRECK.NS, nodeOf = r => r.node === 'gone' ? NS : r.node === 'outside' ? NS + 1 : W.sIdx[r.node];
    const per = KP.map(k => R.journey.filter(r => r.band === k.band).reduce((a, r) => a + cnt[nodeOf(r)], 0));
    KP.forEach((k, i) => { if (k.n !== per[i]) { k.n = per[i]; k.el.firstChild.textContent = fmt(per[i]); } });
    const d = Math.floor(J.t);
    if (J.cal) { const x = new Date(Date.UTC(2016, 0, 1) + Math.max(0, d) * 864e5); clock.firstChild.textContent = MONTHS[x.getUTCMonth()] + ' ' + x.getUTCFullYear(); clock.lastChild.textContent = fmt(J.sample) + ' patients on one calendar'; }
    else { clock.firstChild.textContent = d < 0 ? 'before' : 'day ' + fmt(d); clock.lastChild.textContent = fmt(J.sample) + ' patients, each on their own clock'; }
    const key = J.sample + '|' + J.cal + '|' + J.who + '|' + JSON.stringify([WRECK.S.terms, WRECK.S.tall, WRECK.S.dx]);
    if (key !== censKey) { censKey = key; cens = []; }
    const b = Math.max(0, Math.min(CN - 1, Math.round(+$('#tday').value / 1000 * (CN - 1))));
    cens[b] = per; paintCensus();
    // rings around the places of the pressed band
    clear(ring);
    if (ringBand) {
      const dpr = WRECK.jdpr(), ext = new Float32Array(W.mem.buffer, W.E.wb_ext() >>> 0, 18);
      ring.setAttribute('viewBox', '0 0 ' + jwrap.clientWidth + ' ' + jwrap.clientHeight);
      for (const r of R.journey.filter(x => x.band === ringBand)) { const n = nodeOf(r), [x, y] = WRECK.nodeXY(n), sx = jwrap.clientWidth / (jwrap.getBoundingClientRect().width || 1); ring.append(s('circle', { cx: x / dpr * sx, cy: y / dpr * sx, r: (ext[n] / dpr + 8) * sx, stroke: KP.find(k => k.band === ringBand).col })); }
    }
  }

  // ---------- the tall attribute filter (lower left; rows/tall.csv) ----------
  const tall = h('section', { id: 'tallf', class: 'tallf', 'aria-label': 'Tall attribute filter' });
  const askIn = h('input', { type: 'text', class: 'askin', 'aria-label': 'Ask for patients in words', placeholder: 'Ask: what if we only included people with two visits in a year?' });
  const reading = h('div', { class: 'reading', 'aria-live': 'polite' });
  const chips = h('div', { class: 'tchips' }), list = h('div', { class: 'tlist' });
  const wideBtn = h('button', { type: 'button', class: 'wide', 'aria-expanded': 'false', title: 'Spread the tall filter over the left side (W)', text: '⇤ Expand' });
  const askBtn = h('button', { type: 'submit', class: 'askgo', text: 'Ask' });
  tall.append(h('div', { class: 'thead' }, [h('span', { class: 'm', text: 'attributes derived per patient from every claim · ask in words or press a bar' }), wideBtn]),
    h('form', { class: 'ask', on: { submit: e => { e.preventDefault(); ask(askIn.value); } } }, [askIn, askBtn]), reading, chips, list);
  const MEAS = TALL.map((t, slot) => ({ ...t, slot, bins: +t.bins, bin: +t.bin, max: null, hist: null, row: null }));
  let showAll = false;
  function maskOf(t) { let m = 0; for (const p of t.places.split(' ').filter(Boolean)) { const i = WRECK.W.sIdx[p]; if (i == null) throw new Error('rows/tall.csv names an unknown place: ' + p); m |= 1 << i; } return (t.places ? m : 0xFFFF) >>> 0; }
  function measure(m) {
    if (m.max != null) return m.max;
    const t0 = performance.now(); m.max = WRECK.W.E.wb_tall(m.slot, +m.kind, maskOf(m)) >>> 0; m.ms = performance.now() - t0; return m.max;
  }
  function hist(m) { const E = WRECK.W.E; E.wb_tall_hist(m.slot, m.bins, m.bin); const u = WRECK.W.outU(m.bins * 2); m.hist = Array.from(u.slice(0, m.bins)); m.sel = Array.from(u.slice(m.bins)); }
  const binLabel = (m, i) => { const lo = i * m.bin, hi = (i + 1) * m.bin - 1; return i === m.bins - 1 ? fmt(lo) + '+' : m.bin === 1 ? fmt(lo) : fmt(lo) + '–' + fmt(hi); };
  function paintRow(m) {
    const row = m.row; if (!row) return;
    const svg = row.querySelector('svg'); clear(svg);
    if (!m.hist) { svg.append(s('text', { x: 4, y: 16, class: 'm', text: 'measuring…' })); return; }
    const W = 240, H = 30, n = m.bins, bw = W / n, mx = Math.max(1, ...m.hist), term = WRECK.S.tall.find(t => t.slot === m.slot);
    m.hist.forEach((v, i) => {
      const hh = v ? Math.max(1, Math.sqrt(v / mx) * H) : 0, hs = m.sel[i] ? Math.max(1, Math.sqrt(m.sel[i] / mx) * H) : 0;
      const on = term && i * m.bin <= term.hi && (i === n - 1 ? 65535 : (i + 1) * m.bin - 1) >= term.lo;
      const g = s('g', { class: 'tb' + (on ? ' on' : ''), on: { click: e => barPick(m, i, e.shiftKey) } });
      g.append(s('rect', { class: 'hit', x: i * bw, y: 0, width: bw, height: H + 2 }), s('rect', { class: 'all', x: i * bw + 0.5, y: H - hh, width: Math.max(0.8, bw - 1), height: hh }), s('rect', { class: 'sel', x: i * bw + 0.5, y: H - hs, width: Math.max(0.8, bw - 1), height: hs }));
      g.addEventListener('mousemove', ev => WRECK.tip(ev, [h('b', { text: binLabel(m, i) + ' ' + m.unit }), h('div', { class: 'm', text: fmt(v) + ' of everyone · ' + fmt(m.sel[i]) + ' in the patients shown now' }), h('div', { class: 'm', text: 'press: only these · shift-press: stretch the range' })]));
      g.addEventListener('mouseleave', WRECK.untip);
      svg.append(g);
    });
    row.querySelector('.rng').textContent = '0–' + fmt(m.max) + (m.ms != null ? ' · ' + m.ms.toFixed(0) + ' ms' : '');
  }
  function paintList() {
    clear(list);
    for (const m of MEAS) {
      if (m.show !== '1' && !showAll && !WRECK_ready_tall(m)) continue;
      m.row = h('div', { class: 'trow' + (WRECK.S.tall.some(t => t.slot === m.slot) ? ' on' : ''), title: m.how }, [
        h('div', { class: 'tl' }, [h('span', { class: 'tn', text: m.label }), h('span', { class: 'rng m' })]),
        s('svg', { viewBox: '0 0 240 32', preserveAspectRatio: 'none', role: 'group', 'aria-label': m.label + ': patients per value; press a bar to keep only those' })]);
      list.append(m.row); paintRow(m);
    }
    const more = MEAS.filter(m => m.show !== '1').length;
    list.append(h('button', { type: 'button', class: 'more', text: showAll ? 'fewer attributes ▴' : '+ ' + more + ' more obscure attributes ▾', on: { click: () => { showAll = !showAll; play(showAll ? 'open' : 'close'); paintList(); measureAll(); } } }));
  }
  const WRECK_ready_tall = m => WRECK.S.tall.some(t => t.slot === m.slot);
  let measuring = false;
  async function measureAll() {
    if (measuring) return; measuring = true;
    for (const m of MEAS) {
      if (m.show !== '1' && !showAll && !WRECK_ready_tall(m)) continue;
      if (m.hist) continue;
      await new Promise(r => setTimeout(r, 0)); measure(m); hist(m); paintRow(m);
    }
    measuring = false; WRECK.drawLayer();
  }
  function rangeOf(op, n) { return op === '>=' ? [n, 65535] : op === '>' ? [n + 1, 65535] : op === '<' ? [0, Math.max(0, n - 1)] : op === '<=' ? [0, n] : op === '=0' ? [0, 0] : [n, n]; }
  const OPW = { '>=': 'at least', '>': 'more than', '<': 'fewer than', '<=': 'at most', '=': 'exactly', '=0': 'none', 'in': 'in' };
  const valText = (m, v) => m.attr === 't.patient.county' ? (R.counties[v] || {}).label || v : m.attr === 't.patient.sex' ? (v ? 'female' : 'male') : fmt(v);
  function termText(t) {
    const m = MEAS[t.slot];
    if (m.dyn) return m.label;
    if ((m.attr === 't.patient.county' || m.attr === 't.patient.sex') && t.lo === t.hi) return m.label + ': ' + valText(m, t.lo);
    return m.label + ' ' + (t.op === 'in' ? fmt(t.lo) + (t.hi >= 65535 ? '+' : t.hi !== t.lo ? '–' + fmt(t.hi) : '') : t.op === '=0' ? '= 0' : OPW[t.op] + ' ' + fmt(t.n));
  }
  // a measure made on the spot (a place-of-care press on the board): kept beside the rows' measures, same engine call
  function dynSlot(kind, places, label, how) {
    let m = MEAS.find(x => x.dyn && x.kind === String(kind) && x.places === places);
    if (!m) { if (MEAS.length >= 24) return null; m = { attr: 'derived.' + kind + '.' + places.replace(/ /g, '_'), kind: String(kind), places, label, unit: 'days', bin: 1, bins: 20, show: '0', words: '', alt: '', how, slot: MEAS.length, dyn: true, max: null, hist: null, row: null }; MEAS.push(m); }
    return m;
  }
  function setTall(terms, why) {
    const before = WRECK.counts(), was = before ? (WRECK.S.terms.length ? before.yes : (before.all != null ? before.all : WRECK.W.np)) : WRECK.W.np;
    for (const t of terms) measure(MEAS[t.slot]);
    WRECK.S.tall = terms; const t0 = performance.now(); WRECK.afterFilter(); const took = performance.now() - t0;
    const c = WRECK.counts(), nowN = WRECK.S.terms.length ? c.yes : (c.all != null ? c.all : WRECK.W.np);
    paintChips(was, nowN, took, why);
  }
  function paintChips(was, nowN, took, why) {
    clear(chips);
    WRECK.S.tall.forEach((t, i) => chips.append(h('span', { class: 'chip' }, [termText(t), h('button', { type: 'button', 'aria-label': 'Remove ' + termText(t), text: '✕', on: { click: () => { const nt = WRECK.S.tall.slice(); nt.splice(i, 1); play('clear'); setTall(nt); } } })])));
    if (was != null) chips.append(h('span', { class: 'delta' }, [fmt(was) + ' → ', h('b', { text: fmt(nowN) }), ' patients' + (took != null ? ' · ' + took.toFixed(0) + ' ms, flow and tiles redrawn' : '')]));
    if (why) chips.append(h('span', { class: 'm', text: why }));
  }
  function barPick(m, i, stretch) {
    const lo = i * m.bin, hi = i === m.bins - 1 ? 65535 : (i + 1) * m.bin - 1;
    const terms = WRECK.S.tall.filter(t => t.slot !== m.slot), old = WRECK.S.tall.find(t => t.slot === m.slot);
    const t = stretch && old ? { slot: m.slot, op: 'in', lo: Math.min(old.lo, lo), hi: Math.max(old.hi, hi) } : { slot: m.slot, op: 'in', lo, hi };
    play('wave'); setTall(terms.concat([t]));
  }

  // ---------- asking in words: every word the reader knows is a row in rows/asks.csv or rows/tall.csv ----------
  const NUM = Object.fromEntries(ASK.filter(r => r.kind === 'number').map(r => [r.phrase, +r.value]));
  const OPS = ASK.filter(r => r.kind === 'op').sort((a, b) => b.phrase.length - a.phrase.length);
  const NOTS = ASK.filter(r => r.kind === 'not').map(r => r.phrase), SKIP = ASK.filter(r => r.kind === 'skip').map(r => r.phrase);
  const DEF = ASK.find(r => r.kind === 'default');
  const words = t => t.split(/\s+/).filter(Boolean);
  function findAll(toks, phrase) { const p = words(phrase), out = []; for (let i = 0; i + p.length <= toks.length; i++) if (p.every((w, j) => toks[i + j] === w)) out.push([i, i + p.length]); return out; }
  function read(text) {
    let t = ' ' + text.toLowerCase().replace(/[?!.,;:]/g, ' ').replace(/(\d)\s*\+/g, '$1 or more') + ' ';
    for (const p of SKIP) t = t.split(' ' + p + ' ').join(' ');
    const toks = words(t), used = new Array(toks.length).fill(false), out = { terms: [], conds: [], notes: [] };
    // attributes: the longest phrase wins where two overlap
    const hits = [];
    for (const m of MEAS) for (const w of m.words.split('|').filter(Boolean)) for (const [a, b] of findAll(toks, w)) hits.push({ m, a, b, len: b - a, w });
    hits.sort((x, y) => y.len - x.len || x.a - y.a);
    for (const hit of hits) {
      if (used.slice(hit.a, hit.b).some(Boolean)) continue;
      for (let i = hit.a; i < hit.b; i++) used[i] = true;
      // the number nearest the phrase (before first, then after), and an operator within four words
      let n = null, nAt = -1;
      const isNum = i => /^\d+$/.test(toks[i]) ? +toks[i] : (toks[i] in NUM ? NUM[toks[i]] : null);
      for (let i = hit.a - 1; i >= Math.max(0, hit.a - 5) && n == null; i--) if (!used[i] && isNum(i) != null && !(toks[i] === 'year' && hit.m.attr !== 't.patient.gap')) { n = isNum(i); nAt = i; }
      for (let i = hit.b; i < Math.min(toks.length, hit.b + 4) && n == null; i++) if (!used[i] && /^\d+$/.test(toks[i])) { n = +toks[i]; nAt = i; }
      let op = null;
      for (const o of OPS) { for (const [a, b] of findAll(toks, o.phrase)) if (!op && b <= hit.b + 4 && a >= hit.a - 6 && !used.slice(a, b).some(Boolean)) { op = o.value; for (let i = a; i < b; i++) used[i] = true; } }
      if (nAt >= 0) used[nAt] = true;
      if (op === '=0') n = 0;
      if (n == null) { out.notes.push('“' + hit.w + '” needs a number'); continue; }
      out.terms.push({ slot: hit.m.slot, op: op || DEF.phrase, n, bare: !op, alt: hit.m.alt });
    }
    // values named outright (women, men) and counties by name (rows/counties.csv)
    const vals = ASK.filter(r => r.kind === 'value').map(r => { const [a, v] = r.value.split('='); return [r.phrase, MEAS.find(m => m.attr === a), +v]; })
      .concat(R.counties.map((c, i) => [c.label.toLowerCase(), MEAS.find(m => m.attr === 't.patient.county'), i]));
    vals.sort((a, b) => b[0].length - a[0].length);
    for (const [ph, m, v] of vals) for (const [a, b] of findAll(toks, ph)) {
      if (!m || used.slice(a, b).some(Boolean) || out.terms.some(t => t.slot === m.slot)) continue;
      for (let i = a; i < b; i++) used[i] = true;
      if (toks[b] === 'county') used[b] = true;
      out.terms.push({ slot: m.slot, op: '=', n: v, named: true });
    }
    // conditions: labels from rows/dx.csv plus the synonyms in rows/asks.csv; "without" / "no" just before flips them
    const cands = WRECK.DX.map((d, i) => [d.label.toLowerCase(), i]).concat(ASK.filter(r => r.kind === 'cond').map(r => [r.phrase, WRECK.W.dIdx[r.value]]));
    cands.sort((a, b) => b[0].length - a[0].length);
    for (const [ph, dx] of cands) for (const [a, b] of findAll(toks, ph)) {
      if (used.slice(a, b).some(Boolean) || dx == null) continue;
      for (let i = a; i < b; i++) used[i] = true;
      const neg = [a - 1, a - 2].some(i => i >= 0 && NOTS.includes(toks[i]));
      out.conds.push({ dx, want: !neg });
    }
    return out;
  }
  let lastRead = null;
  function ask(text) {
    if (!text.trim()) return;
    const r = read(text); lastRead = { text, r };
    if (!r.terms.length && !r.conds.length) { play('refuse'); paintReading(r, 'I didn’t find an attribute or a condition I know in that. Try “at least 3 ER visits”, “no clinic visits”, “more than 10 providers”, “with diabetes”.'); return; }
    applyRead(r);
  }
  function applyRead(r) {
    const S = WRECK.S;
    const tallT = WRECK.S.tall.filter(t => !r.terms.some(x => x.slot === t.slot)).concat(r.terms.map(t => { const [lo, hi] = rangeOf(t.op, t.n); return { slot: t.slot, op: t.op, n: t.n, lo, hi }; }));
    for (const c of r.conds) { S.terms = S.terms.filter(t => t.dx !== 'brush' && t.dx !== c.dx); S.terms.push({ dx: c.dx, want: c.want }); }
    if (r.conds.length && S.side === 4) S.side = 0;
    play('wave'); setTall(tallT, 'read from your words; ✕ undoes any piece');
    paintReading(r);
  }
  function paintReading(r, msg) {
    clear(reading);
    if (msg) { reading.append(h('span', { class: 'm', text: msg })); return; }
    const parts = [h('span', { class: 'm', text: 'I read that as ' })];
    r.terms.forEach((t, i) => {
      if (i) parts.push(' and ');
      parts.push(h('span', { class: 'obj', title: MEAS[t.slot].how, text: MEAS[t.slot].attr }), ' ', h('b', { text: t.op === '=0' ? '= 0' : t.op + ' ' + (t.named ? valText(MEAS[t.slot], t.n) : t.n) }));
    });
    r.conds.forEach((c, i) => { if (i || r.terms.length) parts.push(' and '); parts.push(h('span', { class: 'obj', text: 'yes plane · ' + WRECK.DX[c.dx].label }), ' ', h('b', { text: c.want ? 'has it' : 'not' })); });
    reading.append(...parts);
    // the other readings, one press away: "at least" beside a bare number, and the row's sibling attribute
    const alts = [];
    for (const t of r.terms) {
      if (t.bare && t.op === DEF.phrase) alts.push(['at least ' + t.n + ' instead', () => alt(r, t, { op: DEF.value })]);
      if (t.bare && t.op === DEF.value) alts.push(['exactly ' + t.n + ' instead', () => alt(r, t, { op: DEF.phrase })]);
      if (t.alt) { const m2 = MEAS.find(m => m.attr === t.alt); if (m2) alts.push([m2.label.toLowerCase() + ' instead', () => alt(r, t, { slot: m2.slot, alt: MEAS[t.slot].attr })]); }
    }
    if (alts.length) reading.append(h('span', { class: 'alts' }, [h('span', { class: 'm', text: ' · or: ' }), ...alts.map(([lab, fn]) => h('button', { type: 'button', text: lab, on: { click: fn } }))]));
  }
  function alt(r, t, change) { const r2 = { ...r, terms: r.terms.map(x => x === t ? { ...x, ...change } : x) }; WRECK.S.tall = WRECK.S.tall.filter(x => x.slot !== t.slot); play('toggle'); applyRead(r2); }
  function setWide(on) {
    tall.classList.toggle('wide', on); wideBtn.setAttribute('aria-expanded', on); wideBtn.textContent = on ? '⇥ Fold back' : '⇤ Expand';
    document.body.dataset.tallwide = on ? 'open' : '';
    if (on) { WRECK.setLayer(false); showAll = true; paintList(); measureAll(); } else { showAll = false; paintList(); }
    play(on ? 'open' : 'close');
  }
  wideBtn.addEventListener('click', () => setWide(!tall.classList.contains('wide')));
  tall.style.setProperty('--wide', SETG('wide_px') + 'px');

  // ---------- the dashboard: tiles in one grid (rows/dash.csv: the flow board, or the classic board) ----------
  const qEl = {};
  let state = 'tabs', home = null;
  const cardEl = $('#card');
  function areasOf() { return SETG('areas').split('|').map(r => r.trim().split(/\s+/)); }
  function buildDash() {
    const v = $('#v-map'), t1 = v.querySelector('.t1'), mapbar = $('.mapbar'), dxmap = $('#dxmap');
    home = { t1, card: [cardEl.parentNode, cardEl.nextSibling], mapbar: [mapbar.parentNode, mapbar.nextSibling], dxmap: [dxmap.parentNode, dxmap.nextSibling], t1r: [t1r.parentNode, t1r.nextSibling] };
    const grid = h('div', { id: 'dash', class: 'dash board-' + B });
    grid.style.gridTemplateColumns = SETG('cols'); grid.style.gridTemplateRows = SETG('rows');
    grid.style.gridTemplateAreas = areasOf().map(r => '"' + r.join(' ') + '"').join(' ');
    for (const qd of TILES()) {
      const lights = qd.lights.split(' ');
      const head = h('div', { class: 'qhead' }, [h('i', { style: 'background:' + qd.value }), h('b', { text: qd.label }),
        h('span', { class: 'uses' }, lights.map(id => { const o = R.layer.find(x => x.id === id); return h('button', { type: 'button', class: 'use', 'data-id': id, style: '--qc:' + qd.value, title: o ? o.label + ': ' + o.about : id, text: o ? o.label : id, on: { mouseenter: () => litObj(id, true), mouseleave: () => litObj(id, false), focus: () => litObj(id, true), blur: () => litObj(id, false), click: () => { if (window.WRECK) { WRECK.setLayer(true); setTimeout(() => litObj(id, true), 360); } } } }); })),
        h('button', { type: 'button', class: 'datab', title: 'Every row behind this tile, its layer objects and the patients under each mark', 'aria-label': 'Data behind ' + qd.label, text: '≡ data', on: { click: () => openData(qd.key) } }),
        h('button', { type: 'button', class: 'zoomq', title: 'Fill the screen with this tile', 'aria-label': 'Zoom to ' + qd.label, text: '⤢', on: { click: () => focusQuad(qd.key) } })]);
      const q = h('section', { class: 'q q-' + qd.key, style: '--qc:' + qd.value + ';grid-area:' + qd.area, 'aria-label': qd.label }, [head]);
      qEl[qd.key] = q; grid.append(q);
    }
    if (B === 'flow') {
      const more = h('button', { type: 'button', class: 'jmore', 'aria-expanded': 'false', title: 'Clock, colour, who, dots and drawing choices', text: '⚙', on: { click: () => { const o = !t1r.classList.contains('more'); t1r.classList.toggle('more', o); more.setAttribute('aria-expanded', o); play(o ? 'open' : 'close'); } } });
      $('.jctl').append(more);
      qEl.flow.append(t1r); qEl.sheet.append(cardEl); qEl.net.append(mapbar, dxmap);
    } else {
      for (const k of ['kpis', 'bar', 'line', 'map', 'table']) if (qEl[k]) qEl[k].append(h('div', { class: 'viz viz-' + k }), h('div', { class: 'depth m' }));
    }
    if (qEl.tall) qEl.tall.append(tall);
    t1.style.display = 'none'; v.append(grid);
    document.body.classList.add('dashmode'); document.body.dataset.board = B;
    state = 'out';
    if (B === 'board') new ResizeObserver(() => { if (window.WRECK && state !== 'tabs') requestAnimationFrame(paintBoard); }).observe(grid);
  }
  function unbuildDash() {
    closeData();
    const [p1, n1] = home.t1r; p1.insertBefore(t1r, n1);
    for (const [k, el] of [['card', cardEl], ['mapbar', $('.mapbar')], ['dxmap', $('#dxmap')]]) { const [p, n] = home[k]; p.insertBefore(el, n); }
    if ($('.jmore')) $('.jmore').remove();
    if (tall.parentNode) tall.remove();
    $('#dash').remove(); home.t1.style.display = ''; document.body.classList.remove('dashmode', 'pre', 'unfold'); delete document.body.dataset.board; state = 'tabs'; clearLinks();
    for (const k in qEl) delete qEl[k];
  }

  // ---------- the camera ----------
  const views = () => $('#dash');
  let settleT = 0, foldT = 0;
  function fit(el) {
    const g = views(), W = g.clientWidth, H = g.clientHeight, rw = el.offsetWidth, rh = el.offsetHeight, sc = Math.min(W / rw, H / rh);
    return { s: sc, x: -el.offsetLeft * sc + (W - rw * sc) / 2, y: -el.offsetTop * sc + (H - rh * sc) / 2 };
  }
  function setCam(t, dur) {
    const g = views(); if (!g) return;
    g.style.transition = dur ? 'transform ' + dur + 'ms cubic-bezier(.65,0,.25,1)' : 'none';
    g.style.transform = t.s === 1 && !t.x && !t.y ? '' : 'translate(' + t.x.toFixed(1) + 'px,' + t.y.toFixed(1) + 'px) scale(' + t.s.toFixed(4) + ')';
    clearTimeout(settleT); settleT = setTimeout(() => { if (window.WRECK) { WRECK.redrawAll(); paintCensus(); paintBoard(); drawLinks(); } }, (dur || 0) + 40);
  }
  function focusQuad(k) {
    if (state === 'tabs' || !qEl[k] && k !== 'all') return;
    play('whoosh', { v: 0.6 });
    if (state === 'pre') { document.body.classList.remove('pre', 'unfold'); views().style.gridTemplateColumns = SETG('cols'); views().style.gridTemplateRows = SETG('rows'); revealAll(); }
    state = 'out';
    setCam(k === 'all' ? { s: 1, x: 0, y: 0 } : fit(qEl[k]), ms('stagger_ms') * 6 + 350);
  }
  function tracksFor(start) {   // unfold: only the start tile's column and row tracks are open
    const A = areasOf(), cols = SETG('cols').split(/\s+(?![^(]*\))/), rows = SETG('rows').split(/\s+(?![^(]*\))/);
    const c = cols.map((_, i) => A.some(r => r[i] === start) ? '1fr' : '0fr'), r = rows.map((_, i) => A[i].includes(start) ? '1fr' : '0fr');
    return [c.join(' '), r.join(' ')];
  }
  function enterPre() {
    document.body.classList.add('pre'); state = 'pre';
    const start = SETG('start'), g = views();
    if (cam === 'dolly') { document.body.classList.remove('unfold'); g.style.transition = 'none'; g.style.gridTemplateColumns = SETG('cols'); g.style.gridTemplateRows = SETG('rows'); setCam(fit(qEl[start]), 0); }
    else { document.body.classList.add('unfold'); setCam({ s: 1, x: 0, y: 0 }, 0); g.style.transition = 'none'; const [c, r] = tracksFor(start); g.style.gridTemplateColumns = c; g.style.gridTemplateRows = r; }
    for (const k in qEl) qEl[k].classList.toggle('start', k === start);
    farLayer(true);
  }
  function zoomOut() {
    if (state !== 'pre') { focusQuad('all'); return; }
    state = 'out'; play('whoosh');
    const dur = ms('ms_' + cam);
    document.body.classList.remove('pre');
    if (cam === 'dolly') setCam({ s: 1, x: 0, y: 0 }, dur);
    else {
      const g = views(); g.style.transition = calm() ? 'none' : 'grid-template-columns ' + dur + 'ms cubic-bezier(.65,0,.25,1), grid-template-rows ' + dur + 'ms cubic-bezier(.65,0,.25,1)';
      void g.offsetWidth; g.style.gridTemplateColumns = SETG('cols'); g.style.gridTemplateRows = SETG('rows');
      setTimeout(() => { document.body.classList.remove('unfold'); if (window.WRECK) { WRECK.redrawAll(); paintBoard(); drawLinks(); } }, dur + 60);
    }
    // the tiles' layer objects come into view in tile order, then their lines; the layer folds away after a while
    TILES().forEach((qd, i) => setTimeout(() => { revealLights(qd, i === TILES().length - 1); play('pop', { v: 0.35 }); }, dur * 0.55 + i * ms('stagger_ms') * 2));
    clearTimeout(foldT); foldT = setTimeout(() => { if (!layerTouched && window.WRECK) WRECK.setLayer(false); }, dur + ms('fold_ms'));
    paintHud();
  }
  CAMS.forEach(c => D.push({ kind: 'set', key: 'ms_' + c.key, value: c.value, board: '' }));

  // ---------- the layer objects each tile uses: the enhanced ones hidden before the zoom, lines after ----------
  const allIds = () => R.layer.map(o => o.id);
  let revealed = new Set(allIds()), layerTouched = false;
  function farLayer(on) { const hid = new Set(SETG('pre_hidden').split(' ')); revealed = new Set(on ? allIds().filter(id => !hid.has(id)) : allIds()); paintFar(); }
  function revealLights(qd, last) { for (const id of qd.lights.split(' ')) revealed.add(id); if (last) allIds().forEach(id => revealed.add(id)); paintFar(); drawLinks(); }
  function revealAll() { revealed = new Set(allIds()); paintFar(); }
  function paintFar() {
    const L = $('#lsvg'); if (!L) return;
    L.querySelectorAll('.obj[data-id]').forEach(g => g.classList.toggle('far', !revealed.has(g.dataset.id)));
    L.querySelectorAll('[data-a]').forEach(e => e.classList.toggle('far', !revealed.has(e.dataset.a) || !revealed.has(e.dataset.b)));
  }
  const links = s('svg', { class: 'dlinks', 'aria-hidden': 'true' }); document.body.append(links);
  function clearLinks() { clear(links); }
  function drawLinks() {
    clear(links);
    if (state !== 'out' || !window.WRECK || $('#layer').dataset.open !== 'true') return;
    links.setAttribute('viewBox', '0 0 ' + innerWidth + ' ' + innerHeight);
    TILES().forEach((qd, qi) => {
      if (!qEl[qd.key]) return;
      const q = qEl[qd.key].querySelector('.qhead').getBoundingClientRect();
      qd.lights.split(' ').forEach((id, k) => {
        if (!revealed.has(id)) return;
        const r = document.querySelector('#lsvg .obj[data-id="' + id + '"] rect'); if (!r) return;
        const a = r.getBoundingClientRect(), x1 = a.right, y1 = a.top + a.height / 2, x2 = q.left + 4, y2 = q.top + q.height / 2 + (k - 2) * 2;
        links.append(s('path', { d: `M${x1},${y1} C${x1 + 90},${y1} ${x2 - 90},${y2} ${x2},${y2}`, stroke: qd.value, 'data-id': id, style: 'animation-delay:' + (qi * 90 + k * 30) + 'ms' }));
      });
    });
  }
  function litObj(id, on) {
    if (!window.WRECK) return;
    WRECK.focusObj(id, on);
    links.querySelectorAll('path').forEach(p => p.classList.toggle('hot', on && p.dataset.id === id));
    document.querySelectorAll('.qhead .use[data-id="' + id + '"], .ddraw .use[data-id="' + id + '"]').forEach(b => b.classList.toggle('hot', on));
  }

  // ---------- the classic board's tiles: one engine pass (wb_board) feeds every tile ----------
  let BD = null;
  const svgIn = (el) => { clear(el); const w = Math.max(60, el.clientWidth), hh = Math.max(40, el.clientHeight); const sv = s('svg', { viewBox: `0 0 ${w} ${hh}`, width: w, height: hh }); el.append(sv); return [sv, w, hh]; };
  const FIELDS = F => ({ patients: F[496], claims: F[497], paid: F[498], er: F[499], died: F[500], female: F[501] });
  function evalFormula(f, V) {   // rows/board.csv formulas: field names, numbers, * and / only
    const t = f.split(/\s+/); let v = t[0] in V ? V[t[0]] : +t[0];
    for (let i = 1; i < t.length; i += 2) { const x = t[i + 1] in V ? V[t[i + 1]] : +t[i + 1]; v = t[i] === '*' ? v * x : t[i] === '/' ? (x ? v / x : 0) : NaN; }
    return v;
  }
  const fmtK = (v, f) => f === 'money' ? WRECK.money(v) : f === 'dec' ? v.toFixed(1) : fmt(v);
  function boardPass() {
    const W = WRECK.W, t0 = performance.now(); W.E.wb_board(); const F = Array.from(W.outF(512)); W.E.wb_dxcounts(); const dx = Array.from(W.outU(W.ND));
    BD = { F, dx, V: FIELDS(F), ms: performance.now() - t0 };
  }
  function depth(k, rowsN, extra) { const q = qEl[k]; if (!q) return; q.querySelector('.depth').textContent = 'behind it: ' + rowsN + ' rows · ' + fmt(BD.V.claims) + ' claim lines · ' + fmt(BD.V.patients) + ' patients · one pass ' + BD.ms.toFixed(0) + ' ms' + (extra ? ' · ' + extra : ''); }
  const tipOf = (ev, kids) => WRECK.tip(ev, kids);
  function paintBoard() {
    if (B !== 'board' || state === 'tabs' || !window.WRECK || !qEl.bar) return;
    if (!BD) boardPass();
    const W = WRECK.W, F = BD.F, DX = WRECK.DX, S = WRECK.S;
    // headline cards
    const kv = clear(qEl.kpis.querySelector('.viz'));
    for (const r of R.board) {
      const v = evalFormula(r.formula, BD.V), sp = r.spark === 'paid' ? F.slice(0, 120) : r.spark === 'claims' ? F.slice(128, 248) : r.spark === 'er' ? F.slice(368, 488) : null;
      const c = h('button', { type: 'button', class: 'kcard', title: r.how + ' · formula: ' + r.formula, on: { click: () => openData('kpis', r.id) } }, [h('span', { class: 'm', text: r.label }), h('b', { text: fmtK(v, r.format) })]);
      if (sp) { const mx = Math.max(1, ...sp), sv = s('svg', { viewBox: '0 0 120 22', preserveAspectRatio: 'none' }); sv.append(s('path', { d: 'M0,22 L' + sp.map((x, i) => i + ',' + (21 - 20 * x / mx).toFixed(1)).join(' L') + ' L119,22 Z' })); c.append(sv); }
      kv.append(c);
    }
    depth('kpis', R.board.length, 'six formulas from rows/board.csv');
    // bars: patients with each condition as a primary diagnosis, in the selection
    {
      const [sv, w, hh] = svgIn(qEl.bar.querySelector('.viz')), ord = DX.map((d, i) => i).sort((a, b) => BD.dx[b] - BD.dx[a]).slice(0, Math.max(6, Math.min(DX.length, Math.floor(hh / 19))));
      const mx = Math.max(1, BD.dx[ord[0]]), rowH = hh / ord.length, lw = Math.min(150, w * 0.38);
      ord.forEach((d, i) => {
        const on = S.terms.some(t => t.dx === d), bw = (w - lw - 58) * BD.dx[d] / mx, y = i * rowH;
        const g = s('g', { class: 'bbar' + (on ? ' on' : ''), tabindex: 0, role: 'button', 'aria-label': DX[d].label + ': ' + fmt(BD.dx[d]) + ' patients; press to filter' });
        g.append(s('rect', { class: 'hit', x: 0, y, width: w, height: rowH }), s('text', { x: lw - 6, y: y + rowH * 0.68, 'text-anchor': 'end', text: DX[d].label }),
          s('rect', { class: 'b', x: lw, y: y + rowH * 0.16, width: Math.max(1, bw), height: rowH * 0.68, rx: 3, fill: WRECK.R.groups.find(x => x.group === DX[d].group).glass }), s('text', { class: 'v', x: lw + bw + 5, y: y + rowH * 0.68, text: fmt(BD.dx[d]) }));
        const act = () => toggleCond(d);
        g.addEventListener('click', act); g.addEventListener('keydown', e => { if (e.key === 'Enter' || e.key === ' ') { e.preventDefault(); act(); } });
        g.addEventListener('mousemove', ev => tipOf(ev, [h('b', { text: DX[d].label }), h('div', { class: 'm', text: fmt(BD.dx[d]) + ' patients had it as a primary diagnosis · ICD-10 ' + DX[d].icd10 }), h('div', { class: 'm', text: 'press: filter every tile · ≡ data: all 40 with the four planes' })]));
        g.addEventListener('mouseleave', WRECK.untip);
        sv.append(g);
      });
      depth('bar', DX.length, 'four planes each');
    }
    // the trend: paid per month, ten years
    {
      const [sv, w, hh] = svgIn(qEl.line.querySelector('.viz')), P = F.slice(0, 120), C2 = F.slice(128, 248), mx = Math.max(1, ...P), L = 38, Bt = 16;
      const X = i => L + (w - L - 6) * i / 119, Y = v => 6 + (hh - Bt - 8) * (1 - v / mx);
      sv.append(s('path', { class: 'area', d: 'M' + X(0) + ',' + Y(0) + ' L' + P.map((v, i) => X(i).toFixed(1) + ',' + Y(v).toFixed(1)).join(' L') + ' L' + X(119) + ',' + Y(0) + ' Z' }),
        s('path', { class: 'ln', d: 'M' + P.map((v, i) => X(i).toFixed(1) + ',' + Y(v).toFixed(1)).join(' L') }));
      for (let yr = 0; yr < 10; yr++) sv.append(s('text', { class: 'ax', x: X(yr * 12 + 6), y: hh - 3, 'text-anchor': 'middle', text: "'" + String(16 + yr) }));
      sv.append(s('text', { class: 'ax', x: 2, y: 14, text: WRECK.money(mx) }), s('text', { class: 'ax', x: 2, y: hh - Bt, text: '$0' }));
      const cross = s('line', { class: 'cross', x1: 0, x2: 0, y1: 4, y2: hh - Bt, opacity: 0 }); sv.append(cross);
      sv.addEventListener('mousemove', ev => {
        const r = sv.getBoundingClientRect(), i = Math.max(0, Math.min(119, Math.round(((ev.clientX - r.left) / r.width * w - L) / (w - L - 6) * 119)));
        cross.setAttribute('x1', X(i)); cross.setAttribute('x2', X(i)); cross.setAttribute('opacity', 1);
        tipOf(ev, [h('b', { text: MONTHS[i % 12] + ' ' + (2016 + Math.floor(i / 12)) }), h('div', { class: 'm', text: WRECK.money(P[i]) + ' paid · ' + fmt(C2[i]) + ' claim lines · ' + fmt(F[368 + i]) + ' ER visits' })]);
      });
      sv.addEventListener('mouseleave', () => { cross.setAttribute('opacity', 0); WRECK.untip(); });
      sv.addEventListener('click', () => openData('line'));
      depth('line', 120, 'paid, lines and ER per month');
    }
    // the map: counties at their lon/lat, size = patients, shade = paid per patient
    {
      const [sv, w, hh] = svgIn(qEl.map.querySelector('.viz')), CT = R.counties, lon = CT.map(c => +c.lon), lat = CT.map(c => +c.lat);
      const x0 = Math.min(...lon), x1 = Math.max(...lon), y0 = Math.min(...lat), y1 = Math.max(...lat), pad = 34;
      const sc = Math.min((w - 2 * pad) / (x1 - x0), (hh - 2 * pad) / (y1 - y0));
      const X = v => pad + (v - x0) * sc + ((w - 2 * pad) - (x1 - x0) * sc) / 2, Y = v => pad + (y1 - v) * sc + ((hh - 2 * pad) - (y1 - y0) * sc) / 2;
      const pts = CT.map((c, i) => F[256 + i]), ppp = CT.map((c, i) => F[256 + i] ? F[288 + i] / F[256 + i] : 0), mx = Math.max(1, ...pts), pmx = Math.max(1, ...ppp), pmn = Math.min(...ppp.filter(v => v > 0), pmx);
      const term = S.tall.find(t => MEAS[t.slot].attr === 't.patient.county');
      CT.forEach((c, i) => {
        const r = 4 + 20 * Math.sqrt(pts[i] / mx), k = pmx > pmn ? (ppp[i] - pmn) / (pmx - pmn) : 0.5, on = term && term.lo === i;
        const g = s('g', { class: 'cty' + (on ? ' on' : ''), tabindex: 0, role: 'button', 'aria-label': c.label + ': ' + fmt(pts[i]) + ' patients' });
        g.append(s('circle', { cx: X(lon[i]), cy: Y(lat[i]), r, 'fill-opacity': 0.25 + 0.65 * k }), s('text', { x: X(lon[i]), y: Y(lat[i]) + r + 11, 'text-anchor': 'middle', text: c.label }));
        g.addEventListener('click', () => toggleCounty(i)); g.addEventListener('keydown', e => { if (e.key === 'Enter') toggleCounty(i); });
        g.addEventListener('mousemove', ev => tipOf(ev, [h('b', { text: c.label + ' County' }), h('div', { class: 'm', text: fmt(pts[i]) + ' patients · ' + WRECK.money(F[288 + i]) + ' paid · ' + WRECK.money(ppp[i]) + ' a patient' }), h('div', { class: 'm', text: 'press: keep this county (a tall attribute)' })]));
        g.addEventListener('mouseleave', WRECK.untip);
        sv.append(g);
      });
      depth('map', CT.length, 'shade = paid per patient');
    }
    // the table: each place of care
    {
      const el = clear(qEl.table.querySelector('.viz')), ST = WRECK.ST, rowsP = ST.map((st, i) => ({ st, i, pts: F[352 + i], lines: F[336 + i], paid: F[320 + i] })).filter(r => r.lines > 0).sort((a, b) => b.paid - a.paid);
      const mx = Math.max(1, ...rowsP.map(r => r.paid));
      const tb = h('table', { class: 'btab' }, [h('tr', {}, ['Place', 'Patients', 'Lines', 'Paid', ''].map(t => h('th', { text: t })))]);
      for (const r of rowsP) {
        const on = S.tall.some(t => MEAS[t.slot].dyn && MEAS[t.slot].places === r.st.setting);
        tb.append(h('tr', { class: on ? 'on' : '', tabindex: 0, title: 'Press: keep patients who used ' + r.st.label.toLowerCase(), on: { click: () => togglePlace(r.st), keydown: e => { if (e.key === 'Enter') togglePlace(r.st); } } }, [
          h('td', {}, [h('i', { style: 'background:' + r.st.color }), r.st.label]), h('td', { text: fmt(r.pts) }), h('td', { text: fmt(r.lines) }), h('td', { text: WRECK.money(r.paid) }),
          h('td', { class: 'barc' }, [h('span', { style: 'width:' + (100 * r.paid / mx).toFixed(1) + '%;background:' + r.st.color })])]));
      }
      el.append(tb);
      depth('table', rowsP.length, 'press a row to filter');
    }
  }
  function toggleCond(d) {
    const S = WRECK.S, i = S.terms.findIndex(t => t.dx === d);
    if (i >= 0) S.terms.splice(i, 1); else { S.terms = S.terms.filter(t => t.dx !== 'brush'); S.terms.push({ dx: d, want: true }); }
    S.side = S.terms.length ? 0 : 4; play(i >= 0 ? 'clear' : 'wave'); setTall(WRECK.S.tall, i >= 0 ? null : 'pressed a bar: the condition planes filter every tile');
  }
  function toggleCounty(i) {
    const m = MEAS.find(x => x.attr === 't.patient.county'), had = WRECK.S.tall.find(t => t.slot === m.slot && t.lo === i);
    play(had ? 'clear' : 'wave');
    setTall(WRECK.S.tall.filter(t => t.slot !== m.slot).concat(had ? [] : [{ slot: m.slot, op: '=', n: i, lo: i, hi: i }]), had ? null : 'pressed a county: a tall attribute');
  }
  function togglePlace(st) {
    const m = dynSlot(1, st.setting, 'Used ' + st.label.toLowerCase(), 'Distinct days with a kept claim at ' + st.label.toLowerCase() + ' (made on the spot from the place-of-care table)'); if (!m) return;
    const had = WRECK.S.tall.find(t => t.slot === m.slot);
    play(had ? 'clear' : 'wave');
    setTall(WRECK.S.tall.filter(t => t.slot !== m.slot).concat(had ? [] : [{ slot: m.slot, op: '>=', n: 1, lo: 1, hi: 65535 }]), had ? null : 'pressed a place: a tall attribute measured on the spot');
  }

  // ---------- the data behind any tile: its layer objects, its rule, every row, and the patients under a row ----------
  const drawer = h('aside', { class: 'ddraw', 'aria-label': 'The data behind a tile', hidden: '' }); document.body.append(drawer);
  let dataKey = null, cardIn = false;
  function closeData() { if (cardIn) { const [p, n] = home && home.card ? [B === 'flow' && qEl.sheet ? qEl.sheet : home.card[0], null] : [null, null]; if (p) p.insertBefore(cardEl, n); cardIn = false; } drawer.hidden = true; dataKey = null; }
  function tileData(k) {
    const W = WRECK.W, F = BD ? BD.F : null, DX = WRECK.DX, P = WRECK.profileNow || [];
    if (k === 'bar' || k === 'net') return { cols: ['Condition', 'ICD-10', 'Primary dx, shown', 'Has it (yes)', "Don't know", 'Held'], rows: DX.map((d, i) => [d.label, d.icd10, BD ? BD.dx[i] : '', P[300 + i], W.np - (P[364 + i] || 0) - (P[428 + i] || 0), P[428 + i]]), who: i => p => (WRECK.CC().y[p] >> BigInt(i)) & 1n };
    if (k === 'map') return { cols: ['County', 'Patients', 'Paid', 'Paid a patient'], rows: R.counties.map((c, i) => [c.label, F[256 + i], WRECK.money(F[288 + i]), F[256 + i] ? WRECK.money(F[288 + i] / F[256 + i]) : '—']), who: i => p => WRECK.CC().cty[p] === i };
    if (k === 'line') return { cols: ['Month', 'Paid', 'Claim lines', 'ER visits'], rows: F.slice(0, 120).map((v, i) => [MONTHS[i % 12] + ' ' + (2016 + Math.floor(i / 12)), WRECK.money(v), F[128 + i], F[368 + i]]) };
    if (k === 'table') return { cols: ['Place', 'Patients who used it', 'Claim lines', 'Paid'], rows: WRECK.ST.map((st, i) => [st.label, F[352 + i], F[336 + i], WRECK.money(F[320 + i])]) };
    if (k === 'kpis') return { cols: ['Card', 'Value', 'Formula', 'Rule'], rows: R.board.map(r => [r.label, fmtK(evalFormula(r.formula, BD.V), r.format), r.formula, r.how]) };
    if (k === 'tall') return { cols: ['Attribute', 'Rule', 'Largest'], rows: MEAS.map(m => [m.label, m.how, m.max == null ? 'not measured yet' : m.max]) };
    if (k === 'flow') return { cols: ['Part of care', 'Patients now'], rows: KP.map(x => [x.label, x.n]) };
    if (k === 'sheet') { const p = WRECK.S.robot, C = WRECK.CC(); if (p < 0) return { cols: ['—'], rows: [] }; const out = []; for (let c = C.first[p]; c < C.first[p + 1] && out.length < 400; c++) out.push([new Date(Date.UTC(2016, 0, 1) + C.day[c] * 864e5).toISOString().slice(0, 10), WRECK.ST[C.set[c]].label, DX[C.dx1[c]] ? DX[C.dx1[c]].label : '', WRECK.money(C.paid[c]), C.flag[c] & 63 ? 'held' : 'kept']); return { cols: ['Day', 'Place', 'Primary dx', 'Paid', 'Gate'], rows: out }; }
    return { cols: [], rows: [] };
  }
  function openData(k, focusRow) {
    if (!window.WRECK) return;
    if (!BD && B === 'board') boardPass();
    if (B === 'flow' && !BD) boardPass();
    WRECK.profile().then(P => { WRECK.profileNow = P; paintData(k, focusRow); });
  }
  function paintData(k, focusRow) {
    dataKey = k; drawer.hidden = false; play('open');
    const qd = D.find(r => r.kind === 'tile' && r.key === k && r.board === B), d = tileData(k);
    clear(drawer).append(h('div', { class: 'dh' }, [h('i', { style: 'background:' + qd.value }), h('b', { text: qd.label }), h('button', { type: 'button', class: 'x', 'aria-label': 'Close', text: '✕', on: { click: () => { play('close'); closeData(); } } })]),
      h('div', { class: 'm', text: qd.why }),
      h('div', { class: 'sec', text: 'Behind it in the semantic layer' }),
      h('div', { class: 'uses' }, qd.lights.split(' ').map(id => { const o = R.layer.find(x => x.id === id); return h('button', { type: 'button', class: 'use', 'data-id': id, style: '--qc:' + qd.value, title: o ? o.about : id, text: o ? o.label : id, on: { mouseenter: () => litObj(id, true), mouseleave: () => litObj(id, false), click: () => { WRECK.setLayer(true); setTimeout(() => litObj(id, true), 360); } } }); })),
      h('div', { class: 'sec', text: 'Every row (' + fmt(d.rows.length) + ')' + (d.who ? ' · press a row for its patients' : '') }));
    const tb = h('table', { class: 'dtab' }, [h('tr', {}, d.cols.map(c => h('th', { text: c })))]);
    d.rows.forEach((r, i) => tb.append(h('tr', { class: focusRow != null && R.board[i] && R.board[i].id === focusRow ? 'on' : '', tabindex: d.who ? 0 : -1, on: d.who ? { click: () => patients(d, i, r[0]) } : {} }, r.map(v => h('td', { text: typeof v === 'number' ? fmt(v) : String(v == null ? '' : v) })))));
    drawer.append(h('div', { class: 'dscroll' }, [tb]), h('div', { class: 'plist' }));
  }
  function patients(d, i, label) {
    const W = WRECK.W, C = WRECK.CC(), pick = d.who(i), out = [];
    for (let p0 = 0; out.length < 60 && p0 < W.np;) {
      const n = W.E.wb_selpat(p0, 4000) >>> 0; if (!n) break;
      const ids = Array.from(W.outU(n)); for (const p of ids) if (pick(p)) { out.push(p); if (out.length >= 60) break; }
      p0 = ids[n - 1] + 1;
    }
    const pl = clear(drawer.querySelector('.plist'));
    pl.append(h('div', { class: 'sec', text: label + ': the first ' + out.length + ' patients in the selection · press one for their full dashboard' }));
    for (const p of out) pl.append(h('button', { type: 'button', class: 'prow', on: { click: () => sheetIn(p) } }, [h('b', { text: WRECK.robotName(p) }), h('span', { class: 'm', text: C.age[p] + ' · ' + R.counties[C.cty[p]].label + ' · ' + (C.first[p + 1] - C.first[p]) + ' claims · ' + WRECK.money(C.ppaid[p]) })]));
    play('pop', { v: 0.4 });
  }
  function sheetIn(p) {
    const pl = clear(drawer.querySelector('.plist'));
    pl.append(h('button', { type: 'button', class: 'more', text: '‹ back to the rows', on: { click: () => { closeData(); openData(dataKey); } } }), cardEl);
    cardIn = true; WRECK.S.sheet = true; WRECK.pickRobot(p);
    drawer.querySelector('.dscroll').hidden = true;
  }

  // ---------- small camera HUD on the right (controls stay small and on the right) ----------
  const hud = h('div', { class: 'camhud', role: 'group', 'aria-label': 'Camera' });
  function paintHud() {
    clear(hud);
    if (state === 'tabs') {
      hud.append(h('button', { type: 'button', text: '▦ Dashboards', title: 'The flow as one tile of four, or a classic dashboard where every tile opens its data', on: { click: () => { buildDash(); afterBuild(); } } }));
      return;
    }
    const bsel = h('select', { 'aria-label': 'Which dashboard' }, [h('option', { value: 'flow', text: 'Flow board' }), h('option', { value: 'board', text: 'Classic board' })]);
    bsel.value = B; bsel.addEventListener('change', () => { unbuildDash(); B = bsel.value; buildDash(); play('tab'); afterBuild(); enterPre(); paintHud(); setTimeout(zoomOut, 500); });
    hud.append(bsel);
    if (state === 'pre') hud.append(h('button', { type: 'button', class: 'big', text: '⊖ Zoom out', title: 'Pull back to the whole dashboard (Z, or scroll down)', on: { click: zoomOut } }));
    else {
      hud.append(h('button', { type: 'button', text: '⊖ All', title: 'The whole dashboard (Z)', on: { click: () => focusQuad('all') } }));
      for (const qd of TILES()) hud.append(h('button', { type: 'button', style: '--qc:' + qd.value, class: 'qb', title: 'Fill the screen with ' + qd.label, text: qd.short, on: { click: () => focusQuad(qd.key) } }));
    }
    const sel = h('select', { 'aria-label': 'How the camera moves' }, CAMS.map(c => h('option', { value: c.key, text: c.label, title: c.why })));
    sel.value = cam; sel.addEventListener('change', () => { cam = sel.value; play('toggle'); enterPre(); paintHud(); setTimeout(zoomOut, 450); });
    hud.append(sel, h('button', { type: 'button', text: '▭ Tabs', title: 'Back to the tabbed views', on: { click: () => { unbuildDash(); paintHud(); WRECK.redrawAll(); } } }));
  }
  $('.ctl').prepend(hud);
  function afterBuild() {
    if (!window.WRECK) return;
    BD = null; WRECK.setLayer(true); farLayer(false); paintList(); measureAll(); paintHud();
    if (B === 'flow') pinPatient(); else { closeData(); }
    WRECK.redrawAll(); paintBoard(); setTimeout(drawLinks, 400);
  }

  document.addEventListener('keydown', e => {
    if (e.target.closest('input, select, textarea') || state === 'tabs' || e.ctrlKey || e.metaKey || e.altKey) return;
    const k = e.key.toLowerCase(), byKey = { f: 'flow', p: 'sheet', n: 'net', t: 'tall', b: 'bar', m: 'map', k: 'kpis' };
    if (k === 'z' || k === '-') zoomOut();
    else if (byKey[k] && qEl[byKey[k]]) focusQuad(byKey[k]);
    else if (k === 'w') setWide(!tall.classList.contains('wide'));
    else if (k === 'escape') { if (!drawer.hidden) closeData(); else if (tall.classList.contains('wide')) setWide(false); }
  });
  document.addEventListener('wheel', e => { if (state === 'pre' && e.deltaY > 0 && e.target.closest('#dash')) { e.preventDefault(); zoomOut(); } }, { passive: false });

  // the flow re-draws while the unfold camera reshapes its tile
  let roT = 0;
  new ResizeObserver(() => { if (!window.WRECK || roT) return; roT = requestAnimationFrame(() => { roT = 0; WRECK.drawJBg(); WRECK.drawNow(); paintCensus(); }); }).observe(jwrap);
  window.addEventListener('resize', () => { if (state === 'pre') enterPre(); setTimeout(() => { paintBoard(); drawLinks(); }, 200); });

  if (dash) buildDash();
  paintHud();
  if (fly) enterPre();

  // ---------- once the engine has made the patients ----------
  function busiest() {
    const W = WRECK.W, n = Math.min(400, WRECK.J.sample); if (!n) return -1;
    const ids = new Uint32Array(W.mem.buffer, W.E.wb_jsample_ptr() >>> 0, n), C = WRECK.CC();
    let best = -1, bn = -1; for (let i = 0; i < n; i++) { const p = ids[i], c = C.first[p + 1] - C.first[p]; if (c > bn && C.y[p] && C.attr[p] !== 0xFFFFFFFF) { bn = c; best = p; } }
    return best;
  }
  function pinPatient() { if (state === 'tabs' || B !== 'flow') return; const p = busiest(); if (p >= 0) { WRECK.S.sheet = true; WRECK.pickRobot(p); } }
  window.addEventListener('wreck-ready', () => {
    const H = WRECK.HOOK;
    H.frame.push(onFrame);
    H.layer.push(() => { paintFar(); drawLinks(); });
    H.filter.push(() => { BD = null; MEAS.forEach(m => { if (m.hist) { hist(m); paintRow(m); } }); paintBoard(); if (dataKey && !cardIn) paintData(dataKey); setTimeout(pinPatient, 30); });
    H.tallMini = () => { const m = MEAS[0]; return m.hist ? m.hist.slice(0, 16) : null; };
    new MutationObserver(() => { setTimeout(drawLinks, 380); }).observe($('#layer'), { attributes: true, attributeFilter: ['data-open'] });
    $('#layer').addEventListener('pointerdown', () => { layerTouched = true; });
    if (state !== 'tabs') { WRECK.setLayer(true); paintList(); pinPatient(); }
    if (state === 'pre') { enterPre(); }
    WRECK.redrawAll(); paintBoard(); WRECK.drawLayer();
    setTimeout(measureAll, 400);
    if (fly && Q.get('auto') === '1') setTimeout(zoomOut, +SETG('hold_ms'));
    window.DASH = { zoomOut, focusQuad, ask, read, setWide, openData, closeData, state: () => state, cam: () => cam, board: () => B, MEAS, paintHud, enterPre, paintBoard };
  });
})();
