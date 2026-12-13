// SPDX-License-Identifier: Apache-2.0
// DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
// Present and export: the dashboard off the screen. Everything it can do is a row in present/*.csv (window.PRESENT_ROWS):
// the modes, the export targets, the keys and teacher dock controls, the slide's regions and tones, and the Ctrl K
// actions. This file reads those rows, runs Studio's own chart engine, extracts live vector marks, editable tables and
// speaker notes into native OOXML (.pptx) and selectable-text vector PDF (.pdf), and drives the classroom teacher HUD.
(function () {
  'use strict';
  const R = window.PRESENT_ROWS || {};
  const by = (t, k) => Object.fromEntries((R[t] || []).map(r => [r[k], r]));
  const MODES = by('modes', 'mode'), EXPORTS = by('exports', 'id'), REG = by('slide', 'region'), TONE = by('tones', 'tone');
  const KEYS = Object.fromEntries((R.keys || []).map(r => [r.key, r.action]));
  const SW = 1920, SH = 1080;
  const store = {
    get: k => { try { return localStorage.getItem(k); } catch (e) { return null; } },
    set: (k, v) => { try { localStorage.setItem(k, v); } catch (e) { /* storage optional */ } }
  };
  const zoom = m => +(MODES[m] || {}).zoom || 1;
  const calm = () => (window.FEEL && FEEL.calm) ? FEEL.calm() : matchMedia('(prefers-reduced-motion: reduce)').matches;
  const play = (c, o) => { try { if (window.FEEL && FEEL.play) FEEL.play(c, o); } catch (e) { /* sound is optional */ } };
  const tone = t => (TONE[t] || {}).hex || '#1f1f2e';
  const cleanText = s => String(s == null ? '' : s).replace(/[\r\n\t]+/g, ' ').replace(/\s+/g, ' ').trim();
  const E = s => (typeof esc === 'function' ? esc(s) : String(s == null ? '' : s).replace(/[&<>"]/g, c => ({'&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;'})[c]));
  let live;
  const say = t => {
    if (!live) {
      live = document.createElement('div'); live.className = 'pr-sr';
      live.setAttribute('aria-live', 'polite'); document.body.appendChild(live);
    }
    live.textContent = ''; setTimeout(() => { live.textContent = t; }, 30);
  };

  // ------------------------------------------------------------ what a slide says, from the tile's own rows
  const nm = id => (FB[id] && (FB[id].caption || FB[id].name)) || id;
  const TIME = new Set(['month', 'year']);
  const show = (d, v) => d === 'payer' && typeof SRC_NAME === 'object' && SRC_NAME[v] ? SRC_NAME[v] : v;
  const median = a => { const s = a.slice().sort((x, y) => x - y), k = s.length >> 1; return s.length % 2 ? s[k] : (s[k - 1] + s[k]) / 2; };

  function compare(n, hi, lo, F, typical) {
    const x = lo.v > 0 ? hi.v / lo.v : null, t = typical ? ' in a typical month' : '';
    const gap = x && isFinite(x) && x >= 1.05 && x < 20 ? (x >= 2 ? `, ${x >= 10 ? Math.round(x) : x.toFixed(1)} times` : `, ${Math.round((x - 1) * 100)}% above`) : '';
    return `${hi.lab} has the highest ${n}${t} at ${F(hi.v)}${gap ? gap + ' the lowest' : ''}${gap ? ', ' : '; the lowest is '}${lo.lab} at ${F(lo.v)}`;
  }

  function rankedOf(Q) {
    const m = Q.meas[0]; if (!m) return {m: null, n: '', rows: [], ranked: []};
    const n = nm(m), F = v => fmt(m, v);
    const rows = Q.rows.map(r => ({raw: r.kv.slice(), kv: r.kv.map((v, i) => show(Q.dims[i], v)), v: val(Q, m, r.k)})).filter(r => r.v != null && isFinite(r.v));
    const lab = r => r.kv.filter(x => x != null && x !== '').join(' · ');
    rows.forEach(r => { r.lab = lab(r); });
    const ti = Q.dims.findIndex(d => TIME.has(d));
    if (ti >= 0 && Q.dims.length === 1 && rows.length > 1) {
      const s = rows.slice().sort((a, b) => String(a.kv[ti]).localeCompare(String(b.kv[ti])));
      const peak = s.reduce((p, r) => r.v > p.v ? r : p, s[0]), low = s.reduce((p, r) => r.v < p.v ? r : p, s[0]);
      return {m, n, F, rows: s, kind: 'trend', first: s[0], last: s[s.length - 1], hi: peak, lo: low, ti};
    }
    if (ti >= 0 && Q.dims.length === 2) {
      const ci = 1 - ti, g = {};
      rows.forEach(r => { (g[r.kv[ci]] = g[r.kv[ci]] || []).push(r.v); });
      const s = Object.entries(g).map(([k, v]) => ({lab: k, v: median(v)})).sort((a, b) => b.v - a.v);
      if (s.length > 1) return {m, n, F, rows, ranked: s, kind: 'cat_time', hi: s[0], lo: s[s.length - 1], dimName: nm(Q.dims[ci])};
    }
    const s = rows.slice().sort((a, b) => b.v - a.v), pos = s.filter(r => r.v > 0);
    const lo = pos.length > 1 ? pos[pos.length - 1] : s[s.length - 1];
    return {m, n, F, rows, ranked: s, kind: Q.dims.length ? 'cat' : 'kpi', hi: s[0] || null, lo: lo || null, dimName: Q.dims.map(nm).join(' / ')};
  }

  function takeaway(Q) {
    const m = Q.meas[0]; if (!m) return '';
    const n = nm(m), F = v => fmt(m, v);
    const rows = Q.rows.map(r => ({kv: r.kv.map((v, i) => show(Q.dims[i], v)), v: val(Q, m, r.k)})).filter(r => r.v != null && isFinite(r.v));
    const held = Q.heldWithheld ? '' : Q.held && Q.held.length ? ` ${Q.held.length} held chain${Q.held.length > 1 ? 's are' : ' is'} not in these totals.` : '';
    if (!rows.length) return `No eligible result for ${n} with these filters.`;
    if (!Q.dims.length) { const t = totalOf(Q, m); return `${n}: ${F(t != null ? t : rows[0].v)}.${held}`; }
    const lab = r => r.kv.filter(x => x != null && x !== '').join(' · ');
    rows.forEach(r => { r.lab = lab(r); });
    const ti = Q.dims.findIndex(d => TIME.has(d));
    if (ti >= 0 && Q.dims.length === 1 && rows.length > 1) {
      const s = rows.slice().sort((a, b) => String(a.kv[ti]).localeCompare(String(b.kv[ti]))), a = s[0], b = s[s.length - 1];
      const ch = a.v ? (b.v - a.v) / Math.abs(a.v) : null, peak = s.reduce((p, r) => r.v > p.v ? r : p, s[0]);
      return `${n} went from ${F(a.v)} in ${a.lab} to ${F(b.v)} in ${b.lab}${ch != null && isFinite(ch) ? ` (${ch >= 0 ? '+' : '−'}${Math.abs(Math.round(ch * 100))}%)` : ''}; the peak was ${peak.lab} at ${F(peak.v)}.${held}`;
    }
    if (ti >= 0 && Q.dims.length === 2) {
      const ci = 1 - ti, g = {};
      rows.forEach(r => { (g[r.kv[ci]] = g[r.kv[ci]] || []).push(r.v); });
      const s = Object.entries(g).map(([k, v]) => ({lab: k, v: median(v)})).sort((a, b) => b.v - a.v);
      if (s.length > 1) return `${compare(n, s[0], s[s.length - 1], F, true)}.${held}`;
    }
    const s = rows.slice().sort((a, b) => b.v - a.v), hi = s[0], pos = s.filter(r => r.v > 0), lo = pos.length > 1 ? pos[pos.length - 1] : s[s.length - 1], zeros = s.length - pos.length;
    if (s.length === 1) return `${hi.lab}: ${n} ${F(hi.v)}.${held}`;
    const more = s.length > 2 ? ` (${s.length} ${Q.dims.length > 1 ? 'combinations' : 'in all'}${zeros && lo !== s[s.length - 1] ? `, ${zeros} at zero` : ''})` : '';
    return `${compare(n, hi, lo, F)}${more}.${held}`;
  }

  function predictOf(t, Q) {
    const info = rankedOf(Q);
    if (!info.m || !info.rows.length) {
      return {prompt: `What do you predict this view will show for ${t.title}?`, choices: [], winner: '', summary: ''};
    }
    if (info.kind === 'trend') {
      const pool = [...new Set([info.first.lab, info.rows[info.rows.length >> 1].lab, info.hi.lab, info.last.lab])].sort();
      return {
        prompt: `Ask the class first: Which period reached the peak ${info.n}, and did the overall trend rise or fall?`,
        choices: pool.slice(0, 5),
        winner: info.hi.lab,
        summary: `Peak: ${info.hi.lab} (${info.F(info.hi.v)})`
      };
    }
    if ((info.kind === 'cat_time' || info.kind === 'cat') && info.ranked && info.ranked.length >= 2) {
      const topPool = info.ranked.slice(0, 4).map(r => r.lab);
      if (info.lo && !topPool.includes(info.lo.lab)) topPool.push(info.lo.lab);
      const choices = [...new Set(topPool)].sort((a, b) => String(a).localeCompare(String(b)));
      const suffix = info.kind === 'cat_time' ? ' in a typical month' : '';
      return {
        prompt: `Ask the class first: Which ${info.dimName || 'group'} has the highest ${info.n}${suffix}?`,
        choices: choices.slice(0, 5),
        winner: info.hi.lab,
        summary: `Highest: ${info.hi.lab} (${info.F(info.hi.v)})`
      };
    }
    return {
      prompt: `Ask the class first: Estimate ${info.n} under these filters before we reveal the figure.`,
      choices: [],
      winner: info.hi ? info.hi.lab : '',
      summary: info.hi ? `${info.n}: ${info.F(info.hi.v)}` : ''
    };
  }

  function footerOf(t, Q) {
    const parts = [t.cutoff];
    const sl = (state.slicers || []).filter(x => x && (x.values ? x.values.length : x.lo || x.hi));
    if (sl.length) parts.push('Filtered: ' + sl.map(x => nm(x.dim || x.id || '')).join(', '));
    if (state.dashFocus) parts.push('Cross-filtered');
    if ((t.filters || []).length) parts.push((t.filters || []).map(nm).join(', '));
    if (Q && Q.held && Q.held.length && !Q.heldWithheld) parts.push(`⏸ ${Q.held.length} held, not in totals`);
    parts.push('Invented data · DERPYBase Studio');
    return parts.filter(Boolean).join(' · ');
  }

  const noteKey = (t, i) => String((t && t.id) || (t && t.title) || ('tile-' + i));
  const loadSavedNotes = () => { try { return JSON.parse(store.get('derpy-present-notes') || '{}') || {}; } catch (e) { return {}; } };

  function notesOf(t, Q, sentence, footer, pred, i, customMap) {
    const info = rankedOf(Q), lines = [];
    lines.push('Key takeaway: ' + cleanText(sentence));
    if (pred && pred.prompt) {
      lines.push('Classroom prompt: ' + cleanText(pred.prompt) + (pred.choices && pred.choices.length ? ' (Options: ' + pred.choices.join(', ') + ')' : ''));
    }
    if (info.ranked && info.ranked.length > 1) {
      const sample = info.ranked.slice(0, 4).map(r => `${r.lab}: ${info.F(r.v)}`).join(' · ');
      lines.push('Top figures (' + info.n + '): ' + cleanText(sample));
    } else if (info.kind === 'trend' && info.first && info.last) {
      lines.push(`Trend check (${info.n}): start ${info.first.lab} = ${info.F(info.first.v)}, peak ${info.hi.lab} = ${info.F(info.hi.v)}, end ${info.last.lab} = ${info.F(info.last.v)}`);
    }
    lines.push('Provenance & filters: ' + cleanText(footer));
    const map = customMap || P.customNotes || {};
    const custom = cleanText(map[noteKey(t, i)] || '');
    if (custom) lines.push('Teacher note: ' + custom);
    return lines;
  }

  function slideOf(t, i) {
    return withSpec(t, () => {
      const Q = runQuery(), sentence = takeaway(Q), footer = footerOf(t, Q), predict = predictOf(t, Q);
      const notesLines = notesOf(t, Q, sentence, footer, predict, i);
      return {i, t, viz: t.viz || 'chart', title: t.title, sentence, footer, predict, notesLines, notes: notesLines.join('\n')};
    });
  }
  const deck = () => state.dash.map(slideOf);

  function chartOf(t, W, H, anim) {
    const r = withSpec(t, () => {
      const Q = runQuery(), ok = vizOptions(Q).find(o => o[0] === t.viz && o[2]);
      if (t.viz !== 'table' && ok) {
        const res = drawViz(Q, t.viz, t.vz || {}, {width: W, height: H, tile: true, anim, replay: anim});
        return res.refused ? {html: `<div class="vrefuse">${E(res.refused)}</div>`} : {html: res.html, res};
      }
      return null;
    });
    return r || {html: tileBody(t).body, table: true};
  }

  // ------------------------------------------------------------ Present: zero-help teacher HUD + classroom modes
  const ZOOMS = [0.85, 1, 1.15, 1.3, 1.45];
  const savedZoom = +(store.get('derpy-present-zoom') || 1);
  const P = {
    on: false, i: 0, mode: 'present', auto: 0, timer: 0, t0: 0,
    blank: false, grid: false, laser: false, notes: false,
    predict: false, revealed: true, pickedChoice: '',
    textZoom: ZOOMS.includes(savedZoom) ? savedZoom : 1,
    lx: 0, ly: 0,
    paceStart: 0, paceElapsed: 0, paceTarget: 0, paceRunning: true, paceTick: 0, paceChimed: false,
    customNotes: loadSavedNotes(),
    hide: 0, back: null
  };

  function dockHtml() {
    const rows = (R.keys || []).filter(r => r.dock);
    const out = [];
    let lastGroup = '';
    for (const r of rows) {
      if (lastGroup && r.dock !== lastGroup && !(lastGroup === 'nav' && r.dock === 'nav')) out.push('<span class="pr-sep"></span>');
      lastGroup = r.dock;
      if (r.action === 'next') out.push('<span class="pr-dots" role="tablist" aria-label="Tiles"></span>');
      if (r.dock === 'menu') {
        out.push(`<span class="pr-exp"><button type="button" data-pr="${E(r.action)}" aria-haspopup="menu" aria-expanded="false" title="${E(r.tip || r.label)}">${E(r.icon || r.label)}</button><span class="pr-menu" role="menu" hidden></span></span>`);
      } else {
        const toggle = /^(auto|grid|predict|blank|laser|notes|sound)$/.test(r.action);
        const cls = r.action === 'auto' ? ' class="pr-auto"' : '';
        const pressed = toggle ? ` aria-pressed="false"` : '';
        out.push(`<button type="button" data-pr="${E(r.action)}"${cls}${pressed} title="${E(r.tip || r.label)}" aria-label="${E(r.label || r.tip)}">${E(r.icon || r.label)}</button>`);
        if (r.action === 'zoomOut') out.push(`<span class="pr-zbadge" aria-live="off">${Math.round(P.textZoom * 100)}%</span>`);
      }
    }
    return out.join('');
  }

  function el() {
    let o = document.getElementById('present'); if (o) return o;
    o = document.createElement('div'); o.id = 'present'; o.hidden = true;
    o.setAttribute('role', 'dialog'); o.setAttribute('aria-modal', 'true'); o.setAttribute('aria-label', 'Present');
    o.style.setProperty('--pr-tz', String(P.textZoom));
    o.innerHTML = `<div class="pr-stage"><div class="pr-slide" aria-live="polite"></div></div>
      <div class="pr-notes" role="complementary" aria-label="Speaker notes and pacing timer" hidden></div>
      <div class="pr-prog" aria-hidden="true"><i></i></div>
      <div class="pr-bar" role="toolbar" aria-label="Present controls">${dockHtml()}</div>
      <div class="pr-grid" role="region" aria-label="Slide overview" hidden></div>
      <div class="pr-help" hidden></div>
      <div class="pr-laser" aria-hidden="true" hidden></div>
      <div class="pr-blank" role="region" aria-label="Classroom focus pause" hidden></div>`;
    document.body.appendChild(o);
    o.addEventListener('click', e => {
      const pick = e.target.closest('[data-prpick]');
      if (pick) { P.pickedChoice = pick.dataset.prpick; play('tap'); drawPredictCard(); return; }
      const pace = e.target.closest('[data-prpace]');
      if (pace) { handlePace(pace.dataset.prpace); return; }
      const b = e.target.closest('[data-pr]'); if (b) { act(b.dataset.pr); return; }
      const d = e.target.closest('[data-prgo]');
      if (d) { if (P.grid) toggleGrid(false); go(+d.dataset.prgo); return; }
      const x = e.target.closest('[data-prexp]'); if (x) { menu(false); exportAs(x.dataset.prexp); return; }
      if (e.target.closest('.pr-blank')) act('blank');
    });
    o.addEventListener('input', e => {
      if (e.target.classList && e.target.classList.contains('pr-note-in')) {
        const t = state.dash[P.i];
        P.customNotes[noteKey(t, P.i)] = e.target.value;
        store.set('derpy-present-notes', JSON.stringify(P.customNotes));
      }
    });
    o.addEventListener('pointermove', e => {
      wake();
      if (P.laser) placeLaser(e.clientX, e.clientY);
    });
    o.addEventListener('focusin', wake);
    return o;
  }

  function placeLaser(x, y) {
    P.lx = x; P.ly = y;
    const lz = el().querySelector('.pr-laser');
    if (lz) { lz.style.left = Math.round(x) + 'px'; lz.style.top = Math.round(y) + 'px'; }
  }

  function anyOverlayOpen(o) {
    return P.grid || P.notes || P.blank || !o.querySelector('.pr-menu').hidden || !o.querySelector('.pr-help').hidden;
  }

  function wake() {
    const o = el(); o.classList.remove('pr-idle'); clearTimeout(P.hide);
    P.hide = setTimeout(() => {
      if (anyOverlayOpen(o)) return;
      if (!o.contains(document.activeElement) || document.activeElement === document.body || document.activeElement.closest('.pr-slide')) o.classList.add('pr-idle');
    }, 2600);
  }

  function syncDock() {
    const o = el();
    const setPressed = (action, val) => { const b = o.querySelector(`.pr-bar [data-pr="${action}"]`); if (b) b.setAttribute('aria-pressed', String(!!val)); };
    setPressed('grid', P.grid);
    setPressed('predict', P.predict);
    setPressed('blank', P.blank);
    setPressed('laser', P.laser);
    setPressed('notes', P.notes);
    setPressed('auto', !!P.auto);
    const sndOn = !!(window.FEEL && FEEL.sound);
    setPressed('sound', sndOn);
    const sb = o.querySelector('.pr-bar [data-pr="sound"]');
    if (sb) sb.textContent = sndOn ? '♪ On' : '♪';
    const zb = o.querySelector('.pr-zbadge');
    if (zb) zb.textContent = Math.round(P.textZoom * 100) + '%';
    o.style.setProperty('--pr-tz', String(P.textZoom));
    o.classList.toggle('pr-laser-on', !!P.laser);
    const lz = o.querySelector('.pr-laser');
    if (lz) lz.hidden = !P.laser;
  }

  function predictCardHtml(s) {
    if (!P.predict) return '';
    const choices = (s.predict.choices || []).map((c, idx) => {
      const letter = String.fromCharCode(65 + idx);
      const picked = P.pickedChoice === c;
      const win = P.revealed && s.predict.winner && c === s.predict.winner;
      return `<button type="button" class="pr-pchoice${win ? ' win' : ''}" data-prpick="${E(c)}" aria-pressed="${picked}">${win ? '✓ ' : letter + '. '}${E(c)}</button>`;
    }).join('');
    const actionBtn = !P.revealed
      ? `<button type="button" class="pr-preveal" data-pr="reveal">👁 Reveal answer (Space)</button>`
      : `<button type="button" class="pr-preveal" data-pr="rehide">↺ Ask again</button>`;
    return `<div class="pr-predict-card" role="region" aria-label="Classroom prediction prompt">
      <div class="pr-predict-main">
        <span class="pr-predict-tag">${P.revealed ? '✓ Answer revealed' : '🎯 Ask the class first'}</span>
        ${choices ? `<div class="pr-pchoices">${choices}</div>` : ''}
      </div>
      ${actionBtn}
    </div>`;
  }

  function drawPredictCard() {
    const o = el(), s = slideOf(state.dash[P.i], P.i), old = o.querySelector('.pr-predict-card');
    if (!old) { drawSlide(0); return; }
    const wrap = document.createElement('div'); wrap.innerHTML = predictCardHtml(s);
    if (wrap.firstElementChild) old.replaceWith(wrap.firstElementChild);
  }

  function maskLiveDom(cb) {
    cb.classList.add('pr-masked');
    cb.querySelectorAll('table tr').forEach((tr, ri) => {
      if (ri === 0) return;
      [...tr.cells].forEach((td, ci) => {
        if (ci > 0) { td.textContent = '? (predict)'; td.classList.add('pr-redact'); }
      });
    });
    cb.querySelectorAll('svg title').forEach(t => t.remove());
  }

  function renderFocusCard(s) {
    const o = el(), bl = o.querySelector('.pr-blank');
    if (!bl) return;
    const topic = P.predict && !P.revealed ? s.predict.prompt : `Current slide: ${s.title}`;
    bl.innerHTML = `<div class="pr-focus-card">
      <span class="pr-focus-tag">⏸ Classroom Pause · Projector Ready</span>
      <h2>Eyes up front — discuss with your partner</h2>
      <p class="pr-focus-topic">${E(topic)}</p>
      <button type="button" class="pr-focus-back" data-pr="blank">Resume slide (B or click anywhere)</button>
    </div>`;
  }

  function renderGrid() {
    const o = el(), g = o.querySelector('.pr-grid');
    if (!g || !P.grid) return;
    const all = deck();
    g.innerHTML = `<div class="pr-grid-head"><strong>Slide Overview (${all.length} slides)</strong><button type="button" data-pr="grid">Close (G or Esc)</button></div>
      <div class="pr-grid-cards">${all.map((s, idx) => `<button type="button" class="pr-gcard${idx === P.i ? ' on' : ''}" data-prgo="${idx}" aria-current="${idx === P.i ? 'true' : 'false'}">
        <span class="pr-gmeta"><span>Slide ${idx + 1} of ${all.length}</span><span>${E(s.viz)}</span></span>
        <strong>${E(s.title)}</strong>
        <small>${E(P.predict ? s.predict.prompt : s.sentence)}</small>
      </button>`).join('')}</div>`;
  }

  const fmtClock = sec => {
    const s = Math.max(0, Math.floor(sec)), m = Math.floor(s / 60), r = s % 60;
    return String(m).padStart(2, '0') + ':' + String(r).padStart(2, '0');
  };

  function currentPaceSec() {
    return P.paceElapsed + (P.paceRunning && P.paceStart ? (performance.now() - P.paceStart) / 1000 : 0);
  }

  function updatePaceUi() {
    const o = document.getElementById('present'); if (!o || !P.notes) return;
    const clk = o.querySelector('.pr-pace-clock'), sub = o.querySelector('.pr-pace-sub'), fill = o.querySelector('.pr-pace-fill'), tg = o.querySelector('[data-prpace="toggle"]');
    if (!clk) return;
    const elp = currentPaceSec();
    if (P.paceTarget > 0) {
      const rem = Math.max(0, P.paceTarget - elp), pct = Math.min(100, (elp / P.paceTarget) * 100);
      clk.textContent = fmtClock(Math.ceil(rem));
      sub.textContent = rem <= 0 ? 'Time — ready to discuss' : (P.paceRunning ? `of ${fmtClock(P.paceTarget)} discussion timer` : 'Timer paused');
      if (fill) fill.style.width = pct.toFixed(1) + '%';
      if (rem <= 0 && !P.paceChimed) { P.paceChimed = true; play('done'); say('Discussion timer complete.'); }
    } else {
      clk.textContent = fmtClock(elp);
      sub.textContent = P.paceRunning ? 'Elapsed in session' : 'Clock paused';
      if (fill) fill.style.width = Math.min(100, (elp % 60) / 0.6).toFixed(1) + '%';
    }
    if (tg) tg.textContent = P.paceRunning ? '⏸ Pause' : '⏵ Resume';
  }

  function handlePace(cmd) {
    if (cmd === 'toggle') {
      if (P.paceRunning) { P.paceElapsed = currentPaceSec(); P.paceStart = 0; P.paceRunning = false; }
      else { P.paceStart = performance.now(); P.paceRunning = true; }
      play('toggle', {on: P.paceRunning});
    } else if (cmd === 'reset') {
      P.paceElapsed = 0; P.paceStart = P.paceRunning ? performance.now() : 0; P.paceTarget = 0; P.paceChimed = false;
      play('tap');
    } else if (/^\d+$/.test(cmd)) {
      P.paceTarget = +cmd; P.paceElapsed = 0; P.paceStart = performance.now(); P.paceRunning = true; P.paceChimed = false;
      play('start'); say(`Started ${Math.round(+cmd / 60)} minute classroom timer.`);
    }
    renderNotes();
  }

  function renderNotes() {
    const o = el(), nd = o.querySelector('.pr-notes');
    if (!nd) return;
    nd.hidden = !P.notes;
    if (!P.notes) return;
    const s = slideOf(state.dash[P.i], P.i), saved = P.customNotes[noteKey(s.t, P.i)] || '';
    const bullets = s.notesLines.filter(ln => !ln.startsWith('Teacher note:')).map(ln => `<li>${E(ln)}</li>`).join('');
    nd.innerHTML = `<div class="pr-notes-body">
        <div class="pr-notes-head"><span>Speaker Notes · Slide ${P.i + 1} of ${state.dash.length}</span><button type="button" class="pr-notes-close" data-pr="notes">Hide (N)</button></div>
        <ul class="pr-notes-list">${bullets}</ul>
        <textarea class="pr-note-in" rows="2" placeholder="Add a teacher note for this slide (saved & exported to PowerPoint/PDF notes)…" aria-label="Teacher note for this slide">${E(saved)}</textarea>
      </div>
      <div class="pr-pace">
        <div>
          <div class="pr-notes-head"><span>Classroom Pacing</span></div>
          <div class="pr-pace-top"><b class="pr-pace-clock">00:00</b><span class="pr-pace-sub">Elapsed in session</span></div>
        </div>
        <div class="pr-pace-track" role="progressbar" aria-label="Classroom timer progress"><i class="pr-pace-fill"></i></div>
        <div class="pr-pace-btns">
          <button type="button" data-prpace="60"${P.paceTarget === 60 ? ' class="on"' : ''}>1m</button>
          <button type="button" data-prpace="180"${P.paceTarget === 180 ? ' class="on"' : ''}>3m</button>
          <button type="button" data-prpace="300"${P.paceTarget === 300 ? ' class="on"' : ''}>5m</button>
          <button type="button" data-prpace="toggle">${P.paceRunning ? '⏸ Pause' : '⏵ Resume'}</button>
          <button type="button" data-prpace="reset">↺ Reset</button>
        </div>
      </div>`;
    updatePaceUi();
  }

  function drawSlide(dir) {
    const o = el(), s = slideOf(state.dash[P.i], P.i), box = o.querySelector('.pr-slide');
    const masked = P.predict && !P.revealed;
    const shownSentence = masked ? s.predict.prompt : s.sentence;
    box.innerHTML = `<h1 class="pr-title">${E(s.title)}</h1><p class="pr-sent">${E(shownSentence)}</p>${predictCardHtml(s)}<div class="pr-chart"></div><div class="pr-foot"><span>${E(s.footer)}</span><b>${P.i + 1} / ${state.dash.length}</b></div>`;
    const cb = box.querySelector('.pr-chart'), z = zoom(P.mode) * (P.textZoom || 1);
    const bw = cb.clientWidth || innerWidth - 120, bh = Math.max(180, (cb.clientHeight || innerHeight - 340) - 56);
    const c = chartOf(s.t, Math.round(bw / z), Math.round(bh / z), !calm() && !masked);
    cb.innerHTML = c.html; if (c.table) cb.classList.add('pr-table');
    if (masked) maskLiveDom(cb);
    const sv = cb.querySelector('svg.dv-svg'); if (sv) sv.style.maxHeight = bh + 'px';
    if (!masked && c.res && c.res.marks && c.res.marks.length && window.DViz && DViz.wire) try { DViz.wire(box, c.res, {}); } catch (e) { /* hover is a bonus */ }
    box.classList.remove('pr-in', 'pr-in-back'); if (dir && !calm()) { void box.offsetWidth; box.classList.add(dir > 0 ? 'pr-in' : 'pr-in-back'); }
    o.querySelector('.pr-dots').innerHTML = state.dash.map((t, i) => `<button type="button" role="tab" data-prgo="${i}" aria-selected="${i === P.i}" title="${E(t.title)}" aria-label="Tile ${i + 1}: ${E(t.title)}"${i === P.i ? ' class="on"' : ''}></button>`).join('');
    o.dataset.mode = P.mode;
    renderFocusCard(s);
    if (P.grid) renderGrid();
    if (P.notes) renderNotes();
    syncDock();
    say(`Tile ${P.i + 1} of ${state.dash.length}: ${s.title}. ${shownSentence}`);
    if (P.auto) restartAuto();
  }

  function go(i, dir) {
    const n = state.dash.length; if (!n) return;
    const j = Math.max(0, Math.min(n - 1, i));
    if (j === P.i && dir !== 0) { play('bonk'); return; }
    const d = dir != null ? dir : Math.sign(j - P.i);
    P.i = j;
    if (P.predict && d !== 0) { P.revealed = false; P.pickedChoice = ''; }
    play('tab'); drawSlide(d);
  }

  function restartAuto() {
    clearTimeout(P.timer); const o = el(), bar = o.querySelector('.pr-prog i'), ab = o.querySelector('.pr-auto');
    o.classList.toggle('pr-playing', !!P.auto);
    if (ab) { ab.setAttribute('aria-pressed', String(!!P.auto)); ab.textContent = P.auto ? '⏸ Pause' : '⏵ Auto'; }
    if (!P.auto) return;
    bar.style.transition = 'none'; bar.style.width = '0%'; void bar.offsetWidth; bar.style.transition = `width ${P.auto}ms linear`; bar.style.width = '100%';
    P.timer = setTimeout(() => { if (!P.on || !P.auto) return; if (P.i < state.dash.length - 1) go(P.i + 1, 1); else go(0, 1); }, P.auto);
  }

  function toggleGrid(on) {
    const o = el(), g = o.querySelector('.pr-grid');
    P.grid = on == null ? !P.grid : !!on;
    g.hidden = !P.grid;
    if (P.grid) { renderGrid(); const cur = g.querySelector('.pr-gcard.on') || g.querySelector('.pr-gcard'); if (cur) cur.focus({preventScroll: true}); play('open'); }
    else play('close');
    syncDock(); wake();
  }

  function setTextZoom(step) {
    const idx = ZOOMS.indexOf(P.textZoom);
    const next = step === 0 ? 1 : ZOOMS[Math.max(0, Math.min(ZOOMS.length - 1, (idx < 0 ? 1 : idx) + step))];
    if (next === P.textZoom && step !== 0) { play('bonk'); return; }
    P.textZoom = next;
    store.set('derpy-present-zoom', String(next));
    play('tap'); drawSlide(0);
    say(`Slide text zoom ${Math.round(next * 100)} percent.`);
  }

  function open(mode, i) {
    if (!state.dash.length) { toast('Pin a view or ask the AI first: there is nothing on the dashboard to present.'); play('refuse'); return; }
    P.mode = MODES[mode] ? mode : 'present';
    P.i = Math.max(0, Math.min(state.dash.length - 1, i || 0));
    P.back = document.activeElement; P.on = true;
    P.predict = P.mode === 'predict'; P.revealed = !P.predict; P.pickedChoice = '';
    P.blank = false; P.grid = false;
    P.auto = +(MODES[P.mode] || {}).auto_ms || 0;
    P.paceElapsed = 0; P.paceStart = performance.now(); P.paceRunning = true; P.paceChimed = false;
    clearInterval(P.paceTick); P.paceTick = setInterval(updatePaceUi, 250);
    const o = el(); o.hidden = false; o.querySelector('.pr-blank').hidden = true; o.querySelector('.pr-grid').hidden = true;
    document.body.classList.add('pr-open'); play('open'); drawSlide(0); wake();
    const focusSel = P.mode === 'spotlight' ? '[data-pr="exit"]' : '[data-pr="next"]';
    const fb = o.querySelector(focusSel); if (fb) fb.focus({preventScroll: true});
    if (P.mode !== 'spotlight' && !calm() && document.documentElement.requestFullscreen && P.mode === 'story') document.documentElement.requestFullscreen().catch(() => {});
  }

  function close() {
    if (!P.on) return;
    P.on = false; P.auto = 0; P.blank = false; P.grid = false;
    clearTimeout(P.timer); clearInterval(P.paceTick); P.paceTick = 0;
    const o = el(); o.hidden = true;
    o.querySelector('.pr-help').hidden = true; o.querySelector('.pr-blank').hidden = true; o.querySelector('.pr-grid').hidden = true;
    menu(false);
    document.body.classList.remove('pr-open');
    if (document.fullscreenElement) document.exitFullscreen().catch(() => {});
    play('close');
    const t = document.querySelector(`#tiles .tile[data-ti="${P.i}"]`);
    if (t) t.scrollIntoView({block: 'nearest', behavior: calm() ? 'auto' : 'smooth'});
    if (P.back && P.back.focus) P.back.focus({preventScroll: true});
  }

  function menu(on) {
    const o = el(), m = o.querySelector('.pr-menu'), b = o.querySelector('[data-pr="export"]');
    on = on == null ? m.hidden : on; m.hidden = !on; b.setAttribute('aria-expanded', String(on));
    if (on) {
      m.innerHTML = (R.exports || []).map(x => `<button type="button" role="menuitem" data-prexp="${x.id}" title="${E(x.what)}">${E(x.label)}<small>${E(x.ext || '')}</small></button>`).join('');
      const first = m.querySelector('button'); if (first) first.focus(); play('open');
    }
  }

  function help() {
    const o = el(), h = o.querySelector('.pr-help'); h.hidden = !h.hidden;
    if (!h.hidden) {
      const seen = {};
      h.innerHTML = '<b>Keys</b>' + (R.keys || []).filter(r => r.label).map(r => `<div><kbd>${E(r.key === ' ' ? 'Space' : r.key.replace('Arrow', ''))}</kbd>${(R.keys || []).filter(x => x.action === r.action && x.key !== r.key && !seen[x.key] && (seen[x.key] = 1)).map(x => `<kbd>${E(x.key === ' ' ? 'Space' : x.key.replace('Arrow', ''))}</kbd>`).join('')}<span>${E(r.label)}</span></div>`).join('');
    }
    wake();
  }

  function act(a) {
    const o = el();
    if (a === 'next') go(P.i + 1, 1);
    else if (a === 'prev') go(P.i - 1, -1);
    else if (a === 'first') go(0, -1);
    else if (a === 'last') go(state.dash.length - 1, 1);
    else if (a === 'auto') { P.auto = P.auto ? 0 : (+(MODES.story || {}).auto_ms || 8000); play('toggle'); say(P.auto ? 'Playing as a story.' : 'Paused.'); restartAuto(); syncDock(); }
    else if (a === 'full') { if (document.fullscreenElement) document.exitFullscreen().catch(() => {}); else if (document.documentElement.requestFullscreen) document.documentElement.requestFullscreen().catch(() => toast('This browser kept full screen to itself. F11 works too.')); }
    else if (a === 'blank') {
      P.blank = !P.blank;
      const bl = o.querySelector('.pr-blank'); bl.hidden = !P.blank;
      if (P.blank) { renderFocusCard(slideOf(state.dash[P.i], P.i)); say('Classroom focus pause: eyes up front.'); }
      else say('Resumed slide.');
      play('toggle', {on: P.blank}); syncDock(); wake();
    }
    else if (a === 'grid') toggleGrid();
    else if (a === 'laser') {
      P.laser = !P.laser;
      if (P.laser && (!P.lx || !P.ly)) placeLaser(Math.round(innerWidth * 0.5), Math.round(innerHeight * 0.48));
      play('toggle', {on: P.laser}); say(P.laser ? 'Spotlight pointer on.' : 'Spotlight pointer off.'); syncDock();
    }
    else if (a === 'notes') {
      P.notes = !P.notes; renderNotes(); play('toggle', {on: P.notes});
      say(P.notes ? 'Speaker notes and classroom timer open.' : 'Speaker notes hidden.'); syncDock(); wake();
    }
    else if (a === 'predict') {
      P.predict = !P.predict; P.revealed = !P.predict; P.pickedChoice = '';
      P.mode = P.predict ? 'predict' : (P.mode === 'predict' ? 'present' : P.mode);
      play('toggle', {on: P.predict}); drawSlide(0);
    }
    else if (a === 'reveal') {
      P.revealed = true; play('done'); drawSlide(0);
    }
    else if (a === 'rehide') {
      P.revealed = false; P.pickedChoice = ''; play('tap'); drawSlide(0);
    }
    else if (a === 'zoomIn') setTextZoom(1);
    else if (a === 'zoomOut') setTextZoom(-1);
    else if (a === 'zoomReset') setTextZoom(0);
    else if (a === 'sound') {
      if (window.FEEL && FEEL.setSound) FEEL.setSound(!FEEL.sound);
      syncDock();
    }
    else if (a === 'export') menu();
    else if (a === 'help') help();
    else if (a === 'exit') close();
  }

  document.addEventListener('keydown', e => {
    if ((e.ctrlKey || e.metaKey) && !e.altKey && !e.shiftKey && e.key.toLowerCase() === 'p' && (P.on || state.tab === 'dash')) { e.preventDefault(); e.stopPropagation(); window.print(); return; }
    if (!P.on) {
      if (e.key.toLowerCase() === 'p' && !e.ctrlKey && !e.metaKey && !e.altKey && state.tab === 'dash' && !/^(INPUT|TEXTAREA|SELECT)$/.test((e.target.tagName || '')) && !e.target.isContentEditable) { e.preventDefault(); open('present', 0); }
      return;
    }
    if (/^(INPUT|TEXTAREA|SELECT)$/.test(e.target.tagName || '') || e.target.isContentEditable) {
      if (e.key === 'Escape') { e.preventDefault(); e.stopPropagation(); e.target.blur(); }
      return;
    }
    const o = el();
    if (e.key === 'Escape' && !o.querySelector('.pr-menu').hidden) { e.preventDefault(); e.stopPropagation(); menu(false); o.querySelector('[data-pr="export"]').focus(); return; }
    if (e.key === 'Escape' && !o.querySelector('.pr-help').hidden) { e.preventDefault(); e.stopPropagation(); help(); return; }
    if (e.key === 'Escape' && P.grid) { e.preventDefault(); e.stopPropagation(); toggleGrid(false); o.querySelector('[data-pr="grid"]').focus(); return; }
    if (e.key === 'Escape' && P.blank) { e.preventDefault(); e.stopPropagation(); act('blank'); return; }
    if (e.target.closest && e.target.closest('.pr-bar,.pr-menu,.pr-grid,.pr-notes,.pr-predict-card') && (e.key === 'Enter' || e.key === ' ')) return;
    if (e.ctrlKey || e.metaKey || e.altKey) return;
    if (P.predict && !P.revealed && (e.key === ' ' || e.key === 'Enter')) { e.preventDefault(); e.stopPropagation(); act('reveal'); return; }
    let a = KEYS[e.key] || KEYS[e.key.toLowerCase()];
    if (!a && /^[1-9]$/.test(e.key)) { e.preventDefault(); go(+e.key - 1); return; }
    if (!a) return;
    e.preventDefault(); e.stopPropagation(); wake();
    if (P.blank && a !== 'blank') { act('blank'); return; }
    if (P.auto && /^(next|prev|first|last)$/.test(a)) { P.auto = 0; restartAuto(); }
    act(a);
  }, true);
  addEventListener('resize', () => { if (P.on) drawSlide(0); });

  // ------------------------------------------------------------ pictures of slides (for PNG / Zip / Copy)
  const PROPS = ['display', 'position', 'top', 'left', 'right', 'bottom', 'width', 'height', 'min-width', 'max-width', 'margin', 'padding', 'box-sizing', 'border', 'border-radius', 'border-collapse',
    'background-color', 'background-image', 'color', 'opacity', 'visibility', 'overflow', 'font-family', 'font-size', 'font-weight', 'font-style', 'font-variant-numeric', 'line-height', 'letter-spacing',
    'text-align', 'text-transform', 'text-decoration', 'text-overflow', 'white-space', 'vertical-align', 'flex-direction', 'flex-wrap', 'flex', 'align-items', 'justify-content', 'gap',
    'grid-template-columns', 'grid-template-rows', 'transform', 'transform-origin', 'fill', 'fill-opacity', 'stroke', 'stroke-width', 'stroke-opacity', 'stroke-dasharray', 'stroke-linecap', 'stroke-linejoin',
    'text-anchor', 'dominant-baseline', 'paint-order', 'mix-blend-mode', 'filter', 'clip-path'];

  function inline(src, dst) {
    if (src.nodeType !== 1) return; const cs = getComputedStyle(src); let s = '';
    for (const p of PROPS) { const v = cs.getPropertyValue(p); if (v !== '') s += p + ':' + v + ';'; }
    dst.setAttribute('style', s + 'animation:none;transition:none;');
    for (let i = 0; i < src.children.length; i++) inline(src.children[i], dst.children[i]);
  }
  const loadImg = url => new Promise((ok, no) => { const im = new Image(); im.onload = () => ok(im); im.onerror = () => no(new Error('picture did not load')); im.src = url; });

  async function chartPicture(t, W, H) {
    const host = document.createElement('div'); host.className = 'pr-off'; host.style.cssText = `position:fixed;left:-${W + 400}px;top:0;width:${W}px;background:#fff;color:${tone('ink')}`;
    const c = chartOf(t, W, H, false); host.innerHTML = `<div class="pr-chart pr-paper${c.table ? ' pr-table' : ''}">${c.html}</div>`; document.body.appendChild(host);
    try {
      const root = host.firstElementChild, w = Math.ceil(root.scrollWidth), h = Math.ceil(root.scrollHeight);
      const clone = root.cloneNode(true); inline(root, clone);
      const svgs = root.querySelectorAll('svg');
      if (svgs.length === 1 && !root.querySelector('table') && root.textContent.trim() === svgs[0].textContent.trim()) {
        const s = svgs[0], sc = s.cloneNode(true); inline(s, sc); const b = s.getBoundingClientRect();
        sc.setAttribute('xmlns', 'http://www.w3.org/2000/svg'); sc.setAttribute('width', Math.round(b.width)); sc.setAttribute('height', Math.round(b.height)); sc.style.position = 'static';
        return {img: await loadImg('data:image/svg+xml;charset=utf-8,' + encodeURIComponent(new XMLSerializer().serializeToString(sc))), w: b.width, h: b.height, alt: c.res && c.res.summary || ''};
      }
      clone.setAttribute('xmlns', 'http://www.w3.org/1999/xhtml');
      const svg = `<svg xmlns="http://www.w3.org/2000/svg" width="${w}" height="${h}"><foreignObject x="0" y="0" width="${w}" height="${h}">${new XMLSerializer().serializeToString(clone)}</foreignObject></svg>`;
      return {img: await loadImg('data:image/svg+xml;charset=utf-8,' + encodeURIComponent(svg)), w, h, alt: c.res && c.res.summary || ''};
    } finally { host.remove(); }
  }

  function wrap(g, textStr, maxW, lines) {
    const words = String(textStr || '').split(/\s+/), out = []; let cur = '';
    for (const w of words) { const t = cur ? cur + ' ' + w : w; if (g.measureText(t).width > maxW && cur) { out.push(cur); cur = w; } else cur = t; }
    if (cur) out.push(cur);
    if (out.length > lines) { const keep = out.slice(0, lines); let last = keep[lines - 1] + '…'; while (g.measureText(last).width > maxW && last.length > 2) last = last.slice(0, -2) + '…'; keep[lines - 1] = last; return keep; }
    return out;
  }
  const FONT = '"Segoe UI", system-ui, -apple-system, Roboto, Helvetica, Arial, sans-serif';
  function text(g, region, s) {
    const r = REG[region]; if (!r || !s) return; let size = +r.size; const lines = +r.lines || 1, min = +r.min || size;
    const fit = () => { g.font = `${r.weight || 400} ${size}px ${FONT}`; return wrap(g, s, +r.w, 99).length <= lines; };
    while (!fit() && size > min) size -= 2;
    g.fillStyle = tone(r.tone); g.textBaseline = 'top'; g.textAlign = r.align === 'right' ? 'right' : 'left';
    const x = r.align === 'right' ? +r.x + +r.w : +r.x;
    wrap(g, s, +r.w, lines).forEach((ln, k) => g.fillText(ln, x, +r.y + k * size * 1.25));
  }
  async function slideCanvas(s, n, pic) {
    const cv = document.createElement('canvas'); cv.width = SW; cv.height = SH; const g = cv.getContext('2d');
    g.fillStyle = tone('paper'); g.fillRect(0, 0, SW, SH);
    text(g, 'title', s.title); const T = REG.title; g.fillStyle = tone('accent'); g.fillRect(+T.x, +T.y + +T.h, 96, 6);
    text(g, 'sentence', s.sentence); text(g, 'footer', s.footer); text(g, 'count', `${s.i + 1} / ${n}`);
    const C = REG.chart; pic = pic || await chartPicture(s.t, Math.round(+C.w / (+C.zoom || 1)), Math.round(+C.h / (+C.zoom || 1)));
    const k = Math.min(+C.w / pic.w, +C.h / pic.h, 2), w = pic.w * k, h = pic.h * k;
    g.drawImage(pic.img, +C.x + (+C.w - w) / 2, +C.y + (+C.h - h) / 2, w, h);
    return cv;
  }
  const blobOf = (cv, type, q) => new Promise((ok, no) => { try { cv.toBlob(b => b ? ok(b) : no(new Error('no picture')), type, q); } catch (e) { no(e); } });
  const bytes = async b => new Uint8Array(await b.arrayBuffer());
  function save(blob, name) { const a = document.createElement('a'); a.href = URL.createObjectURL(blob); a.download = name; document.body.appendChild(a); a.click(); setTimeout(() => { URL.revokeObjectURL(a.href); a.remove(); }, 4000); }
  const stamp = () => new Date().toISOString().slice(0, 10);
  const fileName = ext => `DERPYBase dashboard ${stamp()}${ext}`;

  // ------------------------------------------------------------ vector & editable table scene extractor (for native PPTX and PDF)
  function parseColor(raw, mulAlpha) {
    const k = mulAlpha == null ? 1 : mulAlpha;
    if (!raw || raw === 'none' || raw === 'transparent') return null;
    const s = String(raw).trim();
    if (/^url\(/i.test(s)) return {hex: '8A8A94', a: +(0.24 * k).toFixed(3)};
    if (s[0] === '#') {
      const h = s.length === 4 ? s[1] + s[1] + s[2] + s[2] + s[3] + s[3] : s.slice(1, 7);
      const a = s.length === 9 ? parseInt(s.slice(7, 9), 16) / 255 : 1;
      if (a * k <= 0.005) return null;
      return {hex: h.toUpperCase(), a: +(a * k).toFixed(3)};
    }
    const m = s.match(/rgba?\(([^)]+)\)/i);
    if (m) {
      const p = m[1].split(/[\s,/]+/).filter(Boolean).map(Number);
      const a = (p.length >= 4 && isFinite(p[3]) ? p[3] : 1) * k;
      if (a <= 0.005) return null;
      const hx = [p[0], p[1], p[2]].map(v => Math.max(0, Math.min(255, Math.round(v || 0))).toString(16).padStart(2, '0')).join('').toUpperCase();
      return {hex: hx, a: +Math.min(1, a).toFixed(3)};
    }
    return {hex: '1F1F2E', a: +Math.min(1, k).toFixed(3)};
  }

  function arcToCubics(x1, y1, rxIn, ryIn, phiDeg, fa, fs, x2, y2) {
    let rx = Math.abs(rxIn), ry = Math.abs(ryIn);
    if (rx < 1e-4 || ry < 1e-4 || (Math.abs(x1 - x2) < 1e-4 && Math.abs(y1 - y2) < 1e-4)) return [['L', x2, y2]];
    const phi = phiDeg * Math.PI / 180, cp = Math.cos(phi), sp = Math.sin(phi);
    const dx = (x1 - x2) / 2, dy = (y1 - y2) / 2;
    const x1p = cp * dx + sp * dy, y1p = -sp * dx + cp * dy;
    const lam = (x1p * x1p) / (rx * rx) + (y1p * y1p) / (ry * ry);
    if (lam > 1) { const sl = Math.sqrt(lam); rx *= sl; ry *= sl; }
    const num = Math.max(0, rx * rx * ry * ry - rx * rx * y1p * y1p - ry * ry * x1p * x1p);
    const den = Math.max(1e-9, rx * rx * y1p * y1p + ry * ry * x1p * x1p);
    const coef = (fa === fs ? -1 : 1) * Math.sqrt(num / den);
    const cxp = coef * (rx * y1p) / ry, cyp = coef * -(ry * x1p) / rx;
    const cx = cp * cxp - sp * cyp + (x1 + x2) / 2, cy = sp * cxp + cp * cyp + (y1 + y2) / 2;
    const ang = (ux, uy, vx, vy) => {
      const dot = ux * vx + uy * vy, len = Math.max(1e-9, Math.hypot(ux, uy) * Math.hypot(vx, vy));
      return (ux * vy - uy * vx < 0 ? -1 : 1) * Math.acos(Math.max(-1, Math.min(1, dot / len)));
    };
    const ux = (x1p - cxp) / rx, uy = (y1p - cyp) / ry, vx = (-x1p - cxp) / rx, vy = (-y1p - cyp) / ry;
    let th1 = ang(1, 0, ux, uy), dth = ang(ux, uy, vx, vy);
    if (!fs && dth > 0) dth -= 2 * Math.PI;
    if (fs && dth < 0) dth += 2 * Math.PI;
    const segs = Math.max(1, Math.ceil(Math.abs(dth) / (Math.PI / 2))), dt = dth / segs, out = [];
    for (let i = 0; i < segs; i++) {
      const a0 = th1 + i * dt, a1 = a0 + dt, al = (4 / 3) * Math.tan((a1 - a0) / 4);
      const c0 = Math.cos(a0), s0 = Math.sin(a0), c1 = Math.cos(a1), s1 = Math.sin(a1);
      const pt = (px, py) => [cx + cp * rx * px - sp * ry * py, cy + sp * rx * px + cp * ry * py];
      const p1 = pt(c0 - al * s0, s0 + al * c0), p2 = pt(c1 + al * s1, s1 - al * c1), p3 = pt(c1, s1);
      out.push(['C', p1[0], p1[1], p2[0], p2[1], p3[0], p3[1]]);
    }
    return out;
  }

  function parseSvgPath(d, mapPt) {
    const toks = String(d || '').match(/[MmLlHhVvCcSsQqTtAaZz]|[-+]?(?:\d+\.?\d*|\.\d+)(?:[eE][-+]?\d+)?/g);
    if (!toks) return null;
    const cmds = [];
    let i = 0, cmd = '', cx = 0, cy = 0, sx = 0, sy = 0, pcx = 0, pcy = 0, pqx = 0, pqy = 0, prevCmd = '';
    const num = () => +toks[i++];
    const isNum = () => i < toks.length && !/^[A-Za-z]$/.test(toks[i]);
    while (i < toks.length) {
      if (/^[A-Za-z]$/.test(toks[i])) cmd = toks[i++];
      const rel = cmd === cmd.toLowerCase();
      const C0 = cmd.toUpperCase();
      if (C0 === 'M') {
        const x = (rel ? cx : 0) + num(), y = (rel ? cy : 0) + num();
        cx = sx = x; cy = sy = y; cmds.push(['M', x, y]);
        cmd = rel ? 'l' : 'L'; prevCmd = 'M';
      } else if (C0 === 'L') {
        cx = (rel ? cx : 0) + num(); cy = (rel ? cy : 0) + num();
        cmds.push(['L', cx, cy]); prevCmd = 'L';
      } else if (C0 === 'H') {
        cx = (rel ? cx : 0) + num(); cmds.push(['L', cx, cy]); prevCmd = 'H';
      } else if (C0 === 'V') {
        cy = (rel ? cy : 0) + num(); cmds.push(['L', cx, cy]); prevCmd = 'V';
      } else if (C0 === 'C') {
        const x1 = (rel ? cx : 0) + num(), y1 = (rel ? cy : 0) + num();
        const x2 = (rel ? cx : 0) + num(), y2 = (rel ? cy : 0) + num();
        const x = (rel ? cx : 0) + num(), y = (rel ? cy : 0) + num();
        pcx = x2; pcy = y2; cx = x; cy = y; cmds.push(['C', x1, y1, x2, y2, x, y]); prevCmd = 'C';
      } else if (C0 === 'S') {
        const x1 = (prevCmd === 'C' || prevCmd === 'S') ? 2 * cx - pcx : cx;
        const y1 = (prevCmd === 'C' || prevCmd === 'S') ? 2 * cy - pcy : cy;
        const x2 = (rel ? cx : 0) + num(), y2 = (rel ? cy : 0) + num();
        const x = (rel ? cx : 0) + num(), y = (rel ? cy : 0) + num();
        pcx = x2; pcy = y2; cx = x; cy = y; cmds.push(['C', x1, y1, x2, y2, x, y]); prevCmd = 'S';
      } else if (C0 === 'Q') {
        const qx = (rel ? cx : 0) + num(), qy = (rel ? cy : 0) + num();
        const x = (rel ? cx : 0) + num(), y = (rel ? cy : 0) + num();
        cmds.push(['C', cx + (2 / 3) * (qx - cx), cy + (2 / 3) * (qy - cy), x + (2 / 3) * (qx - x), y + (2 / 3) * (qy - y), x, y]);
        pqx = qx; pqy = qy; cx = x; cy = y; prevCmd = 'Q';
      } else if (C0 === 'T') {
        const qx = (prevCmd === 'Q' || prevCmd === 'T') ? 2 * cx - pqx : cx;
        const qy = (prevCmd === 'Q' || prevCmd === 'T') ? 2 * cy - pqy : cy;
        const x = (rel ? cx : 0) + num(), y = (rel ? cy : 0) + num();
        cmds.push(['C', cx + (2 / 3) * (qx - cx), cy + (2 / 3) * (qy - cy), x + (2 / 3) * (qx - x), y + (2 / 3) * (qy - y), x, y]);
        pqx = qx; pqy = qy; cx = x; cy = y; prevCmd = 'T';
      } else if (C0 === 'A') {
        const rx = num(), ry = num(), rot = num(), fa = +!!num(), fs = +!!num();
        const x = (rel ? cx : 0) + num(), y = (rel ? cy : 0) + num();
        arcToCubics(cx, cy, rx, ry, rot, fa, fs, x, y).forEach(seg => cmds.push(seg));
        cx = x; cy = y; prevCmd = 'A';
      } else if (C0 === 'Z') {
        cmds.push(['Z']); cx = sx; cy = sy; prevCmd = 'Z';
        if (!isNum() && i < toks.length && !/^[A-Za-z]$/.test(toks[i])) break;
      } else break;
    }
    if (!cmds.length) return null;
    let minX = 1e9, minY = 1e9, maxX = -1e9, maxY = -1e9;
    const touch = (px, py) => { if (px < minX) minX = px; if (py < minY) minY = py; if (px > maxX) maxX = px; if (py > maxY) maxY = py; };
    const mapped = cmds.map(c => {
      if (c[0] === 'Z') return ['Z'];
      if (c[0] === 'M' || c[0] === 'L') { const p = mapPt(c[1], c[2]); touch(p[0], p[1]); return [c[0], p[0], p[1]]; }
      const p1 = mapPt(c[1], c[2]), p2 = mapPt(c[3], c[4]), p3 = mapPt(c[5], c[6]);
      touch(p1[0], p1[1]); touch(p2[0], p2[1]); touch(p3[0], p3[1]);
      return ['C', p1[0], p1[1], p2[0], p2[1], p3[0], p3[1]];
    });
    if (!isFinite(minX)) return null;
    return {cmds: mapped, bbox: {x: minX, y: minY, w: Math.max(1, maxX - minX), h: Math.max(1, maxY - minY)}};
  }

  function cleanCellText(cell) {
    const clone = cell.cloneNode(true);
    clone.querySelectorAll('.sw').forEach(x => x.remove());
    clone.querySelectorAll('.stpart').forEach(x => { x.textContent = ' (' + cleanText(x.textContent).replace(/⏸\s*/g, '') + ' held)'; });
    return cleanText(clone.textContent);
  }

  function predictOverlayItems(s, C) {
    const items = [];
    const cardW = Math.min(1440, +C.w - 80), cardH = 210;
    const cx = +C.x + (+C.w - cardW) / 2, cy = +C.y + 24;
    items.push({op: 'rect', x: cx, y: cy, w: cardW, h: cardH, rx: 16, fill: {hex: tone('soft').slice(1).toUpperCase(), a: 0.97}, stroke: {hex: tone('accent').slice(1).toUpperCase(), a: 1}, sw: 3});
    items.push({op: 'text', x: cx + 32, y: cy + 20, w: cardW - 64, h: 32, text: 'ASK THE CLASS FIRST · WHAT DO YOU PREDICT?', size: 20, bold: true, color: {hex: tone('accent').slice(1).toUpperCase(), a: 1}, align: 'left', rot: 0});
    items.push({op: 'text', x: cx + 32, y: cy + 58, w: cardW - 64, h: 74, text: cleanText(s.predict.prompt), size: 28, bold: true, color: {hex: tone('ink').slice(1).toUpperCase(), a: 1}, align: 'left', rot: 0});
    const choices = (s.predict.choices || []).map((c, idx) => `${String.fromCharCode(65 + idx)}. ${c}`).join('     ');
    const hint = choices || 'Discuss your prediction with a partner — next slide reveals the measured data.';
    items.push({op: 'text', x: cx + 32, y: cy + 144, w: cardW - 64, h: 44, text: cleanText(hint), size: 22, bold: false, color: {hex: tone('muted').slice(1).toUpperCase(), a: 1}, align: 'left', rot: 0});
    return items;
  }

  function sceneOf(s, opts) {
    const o = opts || {}, C = o.chartReg || REG.chart, masked = !!o.masked;
    const cw = Math.round(+C.w / (+C.zoom || 1.5)), ch = Math.round(+C.h / (+C.zoom || 1.5));
    const host = document.createElement('div'); host.className = 'pr-off';
    host.style.cssText = `position:fixed;left:-${cw + 600}px;top:0;width:${cw}px;background:#fff;color:${tone('ink')}`;
    const c = chartOf(s.t, cw, ch, false);
    host.innerHTML = `<div class="pr-chart pr-paper${c.table ? ' pr-table' : ''}">${c.html}</div>`;
    document.body.appendChild(host);
    try {
      const root = host.firstElementChild;
      const tbl = root.querySelector('table');
      if (tbl && (c.table || !root.querySelector('svg'))) {
        const trs = [...tbl.rows];
        const firstCells = trs[0] ? [...trs[0].cells] : [];
        const rawW = firstCells.map(td => Math.max(40, td.getBoundingClientRect().width || 120));
        const sumW = rawW.reduce((a, b) => a + b, 0) || 1;
        const widths = rawW.map(w => +(w / sumW).toFixed(4));
        const rows = trs.map((tr, ri) => [...tr.cells].map((td, ci) => {
          const head = ri === 0 || td.tagName === 'TH';
          const rawTxt = cleanCellText(td);
          const txt = (masked && !head && ci > 0) ? '? (predict)' : rawTxt;
          return {text: txt, head, align: ci === 0 ? 'left' : 'right', muted: masked && !head && ci > 0};
        }));
        const notes = [...root.querySelectorAll('.small')].map(n => cleanText(n.textContent)).filter(Boolean);
        return {kind: 'table', box: {x: +C.x, y: +C.y, w: +C.w, h: +C.h}, widths, rows, caption: notes.join(' · '), masked};
      }
      const rb = root.getBoundingClientRect();
      const rw = Math.max(1, rb.width || root.scrollWidth || cw), rh = Math.max(1, rb.height || root.scrollHeight || ch);
      const k = Math.min(+C.w / rw, +C.h / rh, 2);
      const ox = +C.x + (+C.w - rw * k) / 2, oy = +C.y + (+C.h - rh * k) / 2;
      const items = [];
      const skipSvg = node => node.closest('defs,clipPath,mask,pattern,symbol,marker,title,desc');

      root.querySelectorAll('svg').forEach(svg => {
        svg.querySelectorAll('rect,line,circle,ellipse,polygon,polyline,path,text').forEach(node => {
          if (skipSvg(node)) return;
          const cs = getComputedStyle(node);
          if (cs.display === 'none' || cs.visibility === 'hidden') return;
          const opMul = (isFinite(+cs.opacity) ? +cs.opacity : 1);
          if (opMul <= 0.005) return;
          const tag = node.tagName.toLowerCase();
          const m = node.getScreenCTM && node.getScreenCTM();
          if (!m) return;
          const mapPt = (ux, uy) => [ox + ((m.a * ux + m.c * uy + m.e) - rb.left) * k, oy + ((m.b * ux + m.d * uy + m.f) - rb.top) * k];

          if (tag === 'text') {
            const txt = cleanText(node.textContent);
            if (!txt) return;
            if (masked && /^[$+\-−]?\d[\d,.%KMB]*$/.test(txt) && !/^(19|20)\d{2}(-\d{2})?$/.test(txt)) return;
            const b = node.getBoundingClientRect();
            if (b.width < 0.5 && b.height < 0.5) return;
            const col = parseColor(cs.fill, opMul * (isFinite(+cs.fillOpacity) ? +cs.fillOpacity : 1)) || {hex: '1F1F2E', a: 1};
            const scaleM = Math.hypot(m.a, m.b) || 1;
            const fsz = Math.max(11, Math.min(54, (parseFloat(cs.fontSize) || 12) * scaleM * k));
            const rot = Math.round(Math.atan2(m.b, m.a) * 180 / Math.PI);
            const anchor = cs.textAnchor;
            const align = anchor === 'middle' ? 'center' : anchor === 'end' ? 'right' : 'left';
            const tw = Math.max(b.width * k + 14, txt.length * fsz * 0.56 + 10), th = Math.max(b.height * k + 4, fsz * 1.3);
            let tx = ox + (b.left - rb.left) * k;
            if (align === 'center') tx = ox + (b.left + b.width / 2 - rb.left) * k - tw / 2;
            else if (align === 'right') tx = ox + (b.right - rb.left) * k - tw;
            const ty = oy + (b.top - rb.top) * k;
            items.push({op: 'text', x: tx, y: ty, w: tw, h: th, text: txt, size: fsz, bold: (+cs.fontWeight || 400) >= 600, color: col, align, rot});
            return;
          }

          const isMark = node.classList.contains('dv-bar') || node.hasAttribute('data-cfd') || (tag === 'path' && (parseFloat(cs.strokeWidth) || 0) > 8) || tag === 'circle';
          if (masked && isMark) return;

          const fillOp = opMul * (isFinite(+cs.fillOpacity) ? +cs.fillOpacity : 1);
          const strokeOp = opMul * (isFinite(+cs.strokeOpacity) ? +cs.strokeOpacity : 1);
          const fill = parseColor(cs.fill, fillOp);
          const stroke = parseColor(cs.stroke, strokeOp);
          const scaleS = (Math.hypot(m.a, m.b) || 1) * k;
          const sw = stroke ? Math.max(0.75, (parseFloat(cs.strokeWidth) || 1) * scaleS) : 0;
          if (!fill && (!stroke || sw <= 0)) return;

          if (tag === 'rect') {
            const x = parseFloat(node.getAttribute('x')) || 0, y = parseFloat(node.getAttribute('y')) || 0;
            const w = parseFloat(node.getAttribute('width')) || 0, h = parseFloat(node.getAttribute('height')) || 0;
            if (w <= 0 || h <= 0) return;
            const p0 = mapPt(x, y), p1 = mapPt(x + w, y + h);
            const rx = (parseFloat(node.getAttribute('rx')) || 0) * scaleS;
            items.push({op: 'rect', x: Math.min(p0[0], p1[0]), y: Math.min(p0[1], p1[1]), w: Math.max(0.8, Math.abs(p1[0] - p0[0])), h: Math.max(0.8, Math.abs(p1[1] - p0[1])), rx, fill, stroke, sw});
          } else if (tag === 'line') {
            const p0 = mapPt(parseFloat(node.getAttribute('x1')) || 0, parseFloat(node.getAttribute('y1')) || 0);
            const p1 = mapPt(parseFloat(node.getAttribute('x2')) || 0, parseFloat(node.getAttribute('y2')) || 0);
            items.push({op: 'line', x1: p0[0], y1: p0[1], x2: p1[0], y2: p1[1], stroke: stroke || fill, sw: Math.max(1, sw), dash: cs.strokeDasharray && cs.strokeDasharray !== 'none'});
          } else if (tag === 'circle' || tag === 'ellipse') {
            const cx = parseFloat(node.getAttribute('cx')) || 0, cy = parseFloat(node.getAttribute('cy')) || 0;
            const rx = tag === 'circle' ? (parseFloat(node.getAttribute('r')) || 0) : (parseFloat(node.getAttribute('rx')) || 0);
            const ry = tag === 'circle' ? rx : (parseFloat(node.getAttribute('ry')) || 0);
            if (rx <= 0 || ry <= 0) return;
            const cPt = mapPt(cx, cy);
            items.push({op: 'ellipse', cx: cPt[0], cy: cPt[1], rx: rx * scaleS, ry: ry * scaleS, fill, stroke, sw});
          } else if (tag === 'polygon' || tag === 'polyline') {
            const nums = (node.getAttribute('points') || '').trim().split(/[\s,]+/).filter(Boolean).map(Number);
            if (nums.length < 4) return;
            let dStr = `M ${nums[0]} ${nums[1]}`;
            for (let j = 2; j + 1 < nums.length; j += 2) dStr += ` L ${nums[j]} ${nums[j + 1]}`;
            if (tag === 'polygon') dStr += ' Z';
            const parsed = parseSvgPath(dStr, mapPt);
            if (parsed) items.push({op: 'path', cmds: parsed.cmds, bbox: parsed.bbox, fill, stroke, sw});
          } else if (tag === 'path') {
            const parsed = parseSvgPath(node.getAttribute('d'), mapPt);
            if (parsed) items.push({op: 'path', cmds: parsed.cmds, bbox: parsed.bbox, fill, stroke, sw});
          }
        });
      });

      root.querySelectorAll('div,span,p,strong,b,small').forEach(elNode => {
        if (elNode === root || elNode.closest('svg,table')) return;
        const hasDirectText = [...elNode.childNodes].some(n => n.nodeType === 3 && cleanText(n.nodeValue));
        if (!hasDirectText) return;
        const txt = cleanText(elNode.textContent);
        if (!txt) return;
        const b = elNode.getBoundingClientRect(), cs = getComputedStyle(elNode);
        if (b.width < 1 || b.height < 1 || cs.display === 'none') return;
        const fsz = Math.max(12, Math.min(48, (parseFloat(cs.fontSize) || 14) * k));
        const col = parseColor(cs.color, 1) || {hex: '1F1F2E', a: 1};
        items.push({op: 'text', x: ox + (b.left - rb.left) * k, y: oy + (b.top - rb.top) * k, w: Math.max(b.width * k + 12, 40), h: Math.max(b.height * k + 4, fsz * 1.3), text: txt, size: fsz, bold: (+cs.fontWeight || 400) >= 600, color: col, align: 'left', rot: 0});
      });

      if (masked) predictOverlayItems(s, C).forEach(it => items.push(it));
      return {kind: 'vector', box: {x: +C.x, y: +C.y, w: +C.w, h: +C.h}, items, masked};
    } finally { host.remove(); }
  }

  // ------------------------------------------------------------ files: stored zip, native OOXML .pptx, vector-text .pdf
  const CRC = (() => { const t = new Uint32Array(256); for (let n = 0; n < 256; n++) { let c = n; for (let k = 0; k < 8; k++) c = c & 1 ? 0xEDB88320 ^ (c >>> 1) : c >>> 1; t[n] = c >>> 0; } return t; })();
  function crc32(b) { let c = 0xFFFFFFFF; for (let i = 0; i < b.length; i++) c = CRC[(c ^ b[i]) & 255] ^ (c >>> 8); return (c ^ 0xFFFFFFFF) >>> 0; }
  function zip(files) {
    const enc = new TextEncoder(), parts = [], cen = []; let off = 0;
    for (const f of files) {
      const nmb = enc.encode(f.name), d = typeof f.data === 'string' ? enc.encode(f.data) : f.data, crc = crc32(d);
      const h = new DataView(new ArrayBuffer(30)); [[0, 0x04034b50, 4], [4, 20, 2], [6, 0x0800, 2], [8, 0, 2], [10, 0, 2], [12, 33, 2], [14, crc, 4], [18, d.length, 4], [22, d.length, 4], [26, nmb.length, 2], [28, 0, 2]].forEach(([o, v, n]) => n === 4 ? h.setUint32(o, v, true) : h.setUint16(o, v, true));
      const c = new DataView(new ArrayBuffer(46)); [[0, 0x02014b50, 4], [4, 20, 2], [6, 20, 2], [8, 0x0800, 2], [10, 0, 2], [12, 0, 2], [14, 33, 2], [16, crc, 4], [20, d.length, 4], [24, d.length, 4], [28, nmb.length, 2], [30, 0, 2], [32, 0, 2], [34, 0, 2], [36, 0, 2], [38, 0, 4], [42, off, 4]].forEach(([o, v, n]) => n === 4 ? c.setUint32(o, v, true) : c.setUint16(o, v, true));
      parts.push(new Uint8Array(h.buffer), nmb, d); cen.push(new Uint8Array(c.buffer), nmb); off += 30 + nmb.length + d.length;
    }
    const cs = cen.reduce((a, b) => a + b.length, 0), e = new DataView(new ArrayBuffer(22));
    e.setUint32(0, 0x06054b50, true); e.setUint16(8, files.length, true); e.setUint16(10, files.length, true); e.setUint32(12, cs, true); e.setUint32(16, off, true);
    return new Blob([...parts, ...cen, new Uint8Array(e.buffer)], {type: 'application/zip'});
  }

  const X = s => cleanText(s).replace(/[&<>"]/g, c => ({'&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;'})[c]).replace(/[\u0000-\u0008\u000B\u000C\u000E-\u001F]/g, '');
  const NS = 'xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main" xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships" xmlns:p="http://schemas.openxmlformats.org/presentationml/2006/main"';
  const HEAD = '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>\n';
  const RELS = list => HEAD + '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">' + list.map(([id, type, target]) => `<Relationship Id="${id}" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/${type}" Target="${target}"/>`).join('') + '</Relationships>';
  const GRP = '<p:nvGrpSpPr><p:cNvPr id="1" name=""/><p:cNvGrpSpPr/><p:nvPr/></p:nvGrpSpPr><p:grpSpPr><a:xfrm><a:off x="0" y="0"/><a:ext cx="0" cy="0"/><a:chOff x="0" y="0"/><a:chExt cx="0" cy="0"/></a:xfrm></p:grpSpPr>';
  const EMU = 6350;
  const emu = v => Math.max(0, Math.round(v * EMU));
  const xfrm = (x, y, w, h, rotDeg) => {
    const rot = rotDeg ? ` rot="${((rotDeg % 360 + 360) % 360) * 60000}"` : '';
    return `<a:xfrm${rot}><a:off x="${Math.round(x * EMU)}" y="${Math.round(y * EMU)}"/><a:ext cx="${Math.max(1, Math.round(w * EMU))}" cy="${Math.max(1, Math.round(h * EMU))}"/></a:xfrm>`;
  };
  const dmlFill = col => {
    if (!col) return '<a:noFill/>';
    const al = col.a != null && col.a < 0.995 ? `<a:alpha val="${Math.max(1000, Math.min(100000, Math.round(col.a * 100000)))}"/>` : '';
    return `<a:solidFill><a:srgbClr val="${col.hex}">${al}</a:srgbClr></a:solidFill>`;
  };
  const dmlLn = (col, sw, dash) => {
    if (!col || !sw || sw <= 0) return '<a:ln><a:noFill/></a:ln>';
    return `<a:ln w="${Math.max(6350, Math.round(sw * EMU))}" cap="flat">${dmlFill(col)}<a:prstDash val="${dash ? 'dash' : 'solid'}"/></a:ln>`;
  };

  function box(id, region, s) {
    const r = REG[region]; if (!r || !s) return '';
    return `<p:sp><p:nvSpPr><p:cNvPr id="${id}" name="${X(region)}"/><p:cNvSpPr txBox="1"/><p:nvPr/></p:nvSpPr><p:spPr>${xfrm(+r.x, +r.y, +r.w, +r.h)}<a:prstGeom prst="rect"><a:avLst/></a:prstGeom><a:noFill/></p:spPr>`
      + `<p:txBody><a:bodyPr wrap="square" lIns="0" tIns="0" rIns="0" bIns="0" anchor="t"><a:normAutofit/></a:bodyPr><a:lstStyle/><a:p><a:pPr algn="${r.align === 'right' ? 'r' : 'l'}"/><a:r><a:rPr lang="en-US" sz="${Math.round(+r.size * 50)}"${+r.weight >= 600 ? ' b="1"' : ''} dirty="0"><a:solidFill><a:srgbClr val="${tone(r.tone).slice(1).toUpperCase()}"/></a:solidFill><a:latin typeface="Segoe UI"/></a:rPr><a:t>${X(s)}</a:t></a:r></a:p></p:txBody></p:sp>`;
  }

  function pptxTableXml(id, sc) {
    const B = sc.box, rows = sc.rows || [];
    if (!rows.length) return '';
    const cols = rows[0].length || 1;
    const fracs = sc.widths && sc.widths.length === cols ? sc.widths : Array(cols).fill(1 / cols);
    const totalW = emu(B.w);
    const gridCols = fracs.map(f => `<a:gridCol w="${Math.max(180000, Math.round(totalW * f))}"/>`).join('');
    const rowH = Math.max(240000, Math.min(540000, Math.floor(emu(B.h - 48) / Math.max(1, rows.length))));
    const tableH = rowH * rows.length;
    const lnHex = tone('line').slice(1).toUpperCase(), headHex = tone('soft').slice(1).toUpperCase(), inkHex = tone('ink').slice(1).toUpperCase(), mutHex = tone('muted').slice(1).toUpperCase();
    const borderLn = `<a:lnB w="9525"><a:solidFill><a:srgbClr val="${lnHex}"/></a:solidFill></a:lnB>`;
    const trXml = rows.map((row, ri) => {
      const cells = row.map(cell => {
        const algn = cell.align === 'right' ? 'r' : 'l';
        const clr = cell.muted ? mutHex : inkHex;
        const fill = cell.head ? `<a:solidFill><a:srgbClr val="${headHex}"/></a:solidFill>` : (ri % 2 === 0 ? '<a:solidFill><a:srgbClr val="FAFAFE"/></a:solidFill>' : '<a:solidFill><a:srgbClr val="FFFFFF"/></a:solidFill>');
        return `<a:tc><a:txBody><a:bodyPr/><a:lstStyle/><a:p><a:pPr algn="${algn}"/><a:r><a:rPr lang="en-US" sz="${cell.head ? 1300 : 1400}"${cell.head ? ' b="1"' : ''}${cell.muted ? ' i="1"' : ''} dirty="0"><a:solidFill><a:srgbClr val="${clr}"/></a:solidFill><a:latin typeface="Segoe UI"/></a:rPr><a:t>${X(cell.text)}</a:t></a:r></a:p></a:txBody><a:tcPr marL="91440" marR="91440" marT="45720" marB="45720" anchor="ctr">${borderLn}${fill}</a:tcPr></a:tc>`;
      }).join('');
      return `<a:tr h="${rowH}">${cells}</a:tr>`;
    }).join('');
    let capXml = '';
    if (sc.caption) {
      capXml = `<p:sp><p:nvSpPr><p:cNvPr id="${id + 1}" name="TableNote"/><p:cNvSpPr txBox="1"/><p:nvPr/></p:nvSpPr><p:spPr>${xfrm(B.x, B.y + tableH / EMU + 12, B.w, 34)}<a:prstGeom prst="rect"><a:avLst/></a:prstGeom><a:noFill/></p:spPr><p:txBody><a:bodyPr wrap="square" lIns="0" tIns="0" rIns="0" bIns="0"/><a:lstStyle/><a:p><a:r><a:rPr lang="en-US" sz="1050" dirty="0"><a:solidFill><a:srgbClr val="${mutHex}"/></a:solidFill><a:latin typeface="Segoe UI"/></a:rPr><a:t>${X(sc.caption)}</a:t></a:r></a:p></p:txBody></p:sp>`;
    }
    return `<p:graphicFrame><p:nvGraphicFramePr><p:cNvPr id="${id}" name="Data Table"/><p:cNvGraphicFramePr><a:graphicFrameLocks noGrp="1"/></p:cNvGraphicFramePr><p:nvPr/></p:nvGraphicFramePr>${xfrm(B.x, B.y, B.w, tableH / EMU)}<a:graphic><a:graphicData uri="http://schemas.openxmlformats.org/drawingml/2006/table"><a:tbl><a:tblPr firstRow="1" bandRow="1"/><a:tblGrid>${gridCols}</a:tblGrid>${trXml}</a:tbl></a:graphicData></a:graphic></p:graphicFrame>` + capXml;
  }

  function pptxVectorXml(startId, sc) {
    let id = startId;
    const out = [];
    for (const it of (sc.items || [])) {
      if (it.op === 'rect') {
        const prst = it.rx && it.rx > 2 ? 'roundRect' : 'rect';
        out.push(`<p:sp><p:nvSpPr><p:cNvPr id="${id++}" name="MarkRect"/><p:cNvSpPr/><p:nvPr/></p:nvSpPr><p:spPr>${xfrm(it.x, it.y, it.w, it.h)}<a:prstGeom prst="${prst}"><a:avLst/></a:prstGeom>${dmlFill(it.fill)}${dmlLn(it.stroke, it.sw)}</p:spPr></p:sp>`);
      } else if (it.op === 'ellipse') {
        out.push(`<p:sp><p:nvSpPr><p:cNvPr id="${id++}" name="MarkDot"/><p:cNvSpPr/><p:nvPr/></p:nvSpPr><p:spPr>${xfrm(it.cx - it.rx, it.cy - it.ry, it.rx * 2, it.ry * 2)}<a:prstGeom prst="ellipse"><a:avLst/></a:prstGeom>${dmlFill(it.fill)}${dmlLn(it.stroke, it.sw)}</p:spPr></p:sp>`);
      } else if (it.op === 'line') {
        const bx = Math.min(it.x1, it.x2), by = Math.min(it.y1, it.y2);
        const bw = Math.max(1, Math.abs(it.x2 - it.x1)), bh = Math.max(1, Math.abs(it.y2 - it.y1));
        const W = Math.max(1, Math.round(bw * EMU)), H = Math.max(1, Math.round(bh * EMU));
        const p0x = Math.max(0, Math.min(W, Math.round((it.x1 - bx) * EMU))), p0y = Math.max(0, Math.min(H, Math.round((it.y1 - by) * EMU)));
        const p1x = Math.max(0, Math.min(W, Math.round((it.x2 - bx) * EMU))), p1y = Math.max(0, Math.min(H, Math.round((it.y2 - by) * EMU)));
        out.push(`<p:sp><p:nvSpPr><p:cNvPr id="${id++}" name="MarkLine"/><p:cNvSpPr/><p:nvPr/></p:nvSpPr><p:spPr>${xfrm(bx, by, bw, bh)}<a:custGeom><a:avLst/><a:gdLst/><a:ahLst/><a:cxnLst/><a:rect l="l" t="t" r="r" b="b"/><a:pathLst><a:path w="${W}" h="${H}"><a:moveTo><a:pt x="${p0x}" y="${p0y}"/></a:moveTo><a:lnTo><a:pt x="${p1x}" y="${p1y}"/></a:lnTo></a:path></a:pathLst></a:custGeom><a:noFill/>${dmlLn(it.stroke, it.sw, it.dash)}</p:spPr></p:sp>`);
      } else if (it.op === 'path') {
        const B = it.bbox, W = Math.max(1, Math.round(B.w * EMU)), H = Math.max(1, Math.round(B.h * EMU));
        const rx = x => Math.max(0, Math.min(W, Math.round((x - B.x) * EMU)));
        const ry = y => Math.max(0, Math.min(H, Math.round((y - B.y) * EMU)));
        const segs = it.cmds.map(c => {
          if (c[0] === 'M') return `<a:moveTo><a:pt x="${rx(c[1])}" y="${ry(c[2])}"/></a:moveTo>`;
          if (c[0] === 'L') return `<a:lnTo><a:pt x="${rx(c[1])}" y="${ry(c[2])}"/></a:lnTo>`;
          if (c[0] === 'C') return `<a:cubicBezTo><a:pt x="${rx(c[1])}" y="${ry(c[2])}"/><a:pt x="${rx(c[3])}" y="${ry(c[4])}"/><a:pt x="${rx(c[5])}" y="${ry(c[6])}"/></a:cubicBezTo>`;
          return '<a:close/>';
        }).join('');
        out.push(`<p:sp><p:nvSpPr><p:cNvPr id="${id++}" name="MarkPath"/><p:cNvSpPr/><p:nvPr/></p:nvSpPr><p:spPr>${xfrm(B.x, B.y, B.w, B.h)}<a:custGeom><a:avLst/><a:gdLst/><a:ahLst/><a:cxnLst/><a:rect l="l" t="t" r="r" b="b"/><a:pathLst><a:path w="${W}" h="${H}">${segs}</a:path></a:pathLst></a:custGeom>${dmlFill(it.fill)}${dmlLn(it.stroke, it.sw)}</p:spPr></p:sp>`);
      } else if (it.op === 'text') {
        const algn = it.align === 'center' ? 'ctr' : it.align === 'right' ? 'r' : 'l';
        const sz = Math.max(700, Math.min(3600, Math.round(it.size * 50)));
        out.push(`<p:sp><p:nvSpPr><p:cNvPr id="${id++}" name="ChartLabel"/><p:cNvSpPr txBox="1"/><p:nvPr/></p:nvSpPr><p:spPr>${xfrm(it.x, it.y, it.w, it.h, it.rot)}<a:prstGeom prst="rect"><a:avLst/></a:prstGeom><a:noFill/></p:spPr><p:txBody><a:bodyPr wrap="${it.w > 320 ? 'square' : 'none'}" lIns="0" tIns="0" rIns="0" bIns="0" anchor="t"/><a:lstStyle/><a:p><a:pPr algn="${algn}"/><a:r><a:rPr lang="en-US" sz="${sz}"${it.bold ? ' b="1"' : ''} dirty="0">${dmlFill(it.color)}<a:latin typeface="Segoe UI"/></a:rPr><a:t>${X(it.text)}</a:t></a:r></a:p></p:txBody></p:sp>`);
      }
    }
    return out.join('');
  }

  function slideXml(entry, idx, n) {
    const s = entry.s, T = REG.title;
    const titleStr = entry.masked ? `${s.title} — Predict` : s.title;
    const sentStr = entry.masked ? s.predict.prompt : s.sentence;
    const countStr = `${idx + 1} / ${n}`;
    let bodyXml = '';
    if (entry.scene) {
      bodyXml = entry.scene.kind === 'table' ? pptxTableXml(10, entry.scene) : pptxVectorXml(10, entry.scene);
    } else if (entry.pic) {
      const C = REG.chart, k = Math.min(+C.w / entry.pic.w, +C.h / entry.pic.h, 2), w = entry.pic.w * k, h = entry.pic.h * k;
      bodyXml = `<p:pic><p:nvPicPr><p:cNvPr id="2" name="Chart" descr="${X(entry.pic.alt || s.sentence)}"/><p:cNvPicPr><a:picLocks noChangeAspect="1"/></p:cNvPicPr><p:nvPr/></p:nvPicPr><p:blipFill><a:blip r:embed="rId3"/><a:stretch><a:fillRect/></a:stretch></p:blipFill><p:spPr>${xfrm(+C.x + (+C.w - w) / 2, +C.y + (+C.h - h) / 2, w, h)}<a:prstGeom prst="rect"><a:avLst/></a:prstGeom></p:spPr></p:pic>`;
    }
    return HEAD + `<p:sld ${NS}><p:cSld><p:spTree>${GRP}`
      + box(3, 'title', titleStr)
      + `<p:sp><p:nvSpPr><p:cNvPr id="4" name="Rule"/><p:cNvSpPr/><p:nvPr/></p:nvSpPr><p:spPr>${xfrm(+T.x, +T.y + +T.h, 96, 6)}<a:prstGeom prst="rect"><a:avLst/></a:prstGeom><a:solidFill><a:srgbClr val="${tone('accent').slice(1).toUpperCase()}"/></a:solidFill><a:ln><a:noFill/></a:ln></p:spPr></p:sp>`
      + box(5, 'sentence', sentStr)
      + bodyXml
      + box(6, 'footer', s.footer)
      + box(7, 'count', countStr)
      + '</p:spTree></p:cSld><p:clrMapOvr><a:masterClrMapping/></p:clrMapOvr></p:sld>';
  }

  function notesSlideXml(entry, idx, n) {
    const s = entry.s;
    const lines = [
      `Slide ${idx + 1} of ${n}: ${s.title}${entry.masked ? ' (Prediction Prompt)' : ''}`,
      ...(s.notesLines || [s.sentence, s.footer])
    ];
    const paras = lines.map((ln, li) => `<a:p><a:r><a:rPr lang="en-US" sz="${li === 0 ? 1300 : 1150}"${li === 0 ? ' b="1"' : ''} dirty="0"><a:solidFill><a:srgbClr val="1F1F2E"/></a:solidFill><a:latin typeface="Segoe UI"/></a:rPr><a:t>${X(ln)}</a:t></a:r></a:p>`).join('');
    return HEAD + `<p:notes ${NS}><p:cSld><p:spTree>${GRP}`
      + `<p:sp><p:nvSpPr><p:cNvPr id="2" name="Slide Image Placeholder 1"/><p:cNvSpPr><a:spLocks noGrp="1" noRot="1" noChangeAspect="1"/></p:cNvSpPr><p:nvPr><p:ph type="sldImg"/></p:nvPr></p:nvSpPr><p:spPr>${xfrm(180, 96, 720, 405)}<a:prstGeom prst="rect"><a:avLst/></a:prstGeom></p:spPr></p:sp>`
      + `<p:sp><p:nvSpPr><p:cNvPr id="3" name="Notes Placeholder 2"/><p:cNvSpPr><a:spLocks noGrp="1"/></p:cNvSpPr><p:nvPr><p:ph type="body" idx="1"/></p:nvPr></p:nvSpPr><p:spPr>${xfrm(108, 530, 864, 820)}</p:spPr><p:txBody><a:bodyPr/><a:lstStyle/>${paras}</p:txBody></p:sp>`
      + `</p:spTree></p:cSld><p:clrMapOvr><a:masterClrMapping/></p:clrMapOvr></p:notes>`;
  }

  const THEME = HEAD + '<a:theme xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main" name="DERPYBase"><a:themeElements><a:clrScheme name="DERPYBase"><a:dk1><a:srgbClr val="1F1F2E"/></a:dk1><a:lt1><a:srgbClr val="FFFFFF"/></a:lt1><a:dk2><a:srgbClr val="2E2E44"/></a:dk2><a:lt2><a:srgbClr val="F4F4F8"/></a:lt2>'
    + ['4B3FD1', '1A9E77', 'D95F02', '7570B3', 'E7298A', '66A61E'].map((c, i) => `<a:accent${i + 1}><a:srgbClr val="${c}"/></a:accent${i + 1}>`).join('') + '<a:hlink><a:srgbClr val="4B3FD1"/></a:hlink><a:folHlink><a:srgbClr val="7570B3"/></a:folHlink></a:clrScheme>'
    + '<a:fontScheme name="DERPYBase"><a:majorFont><a:latin typeface="Segoe UI"/><a:ea typeface=""/><a:cs typeface=""/></a:majorFont><a:minorFont><a:latin typeface="Segoe UI"/><a:ea typeface=""/><a:cs typeface=""/></a:minorFont></a:fontScheme>'
    + '<a:fmtScheme name="DERPYBase"><a:fillStyleLst>' + '<a:solidFill><a:schemeClr val="phClr"/></a:solidFill>'.repeat(3) + '</a:fillStyleLst><a:lnStyleLst>' + [6350, 12700, 19050].map(w => `<a:ln w="${w}"><a:solidFill><a:schemeClr val="phClr"/></a:solidFill></a:ln>`).join('')
    + '</a:lnStyleLst><a:effectStyleLst>' + '<a:effectStyle><a:effectLst/></a:effectStyle>'.repeat(3) + '</a:effectStyleLst><a:bgFillStyleLst>' + '<a:solidFill><a:schemeClr val="phClr"/></a:solidFill>'.repeat(3) + '</a:bgFillStyleLst></a:fmtScheme></a:themeElements><a:objectDefaults/><a:extraClrSchemeLst/></a:theme>';

  function pptx(slides) {
    const n = slides.length, f = [];
    const hasPng = slides.some(x => !x.scene && x.png);
    f.push({name: '[Content_Types].xml', data: HEAD + '<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types"><Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/><Default Extension="xml" ContentType="application/xml"/>' + (hasPng ? '<Default Extension="png" ContentType="image/png"/>' : '')
      + '<Override PartName="/ppt/presentation.xml" ContentType="application/vnd.openxmlformats-officedocument.presentationml.presentation.main+xml"/><Override PartName="/ppt/slideMasters/slideMaster1.xml" ContentType="application/vnd.openxmlformats-officedocument.presentationml.slideMaster+xml"/>'
      + '<Override PartName="/ppt/notesMasters/notesMaster1.xml" ContentType="application/vnd.openxmlformats-officedocument.presentationml.notesMaster+xml"/>'
      + '<Override PartName="/ppt/slideLayouts/slideLayout1.xml" ContentType="application/vnd.openxmlformats-officedocument.presentationml.slideLayout+xml"/><Override PartName="/ppt/theme/theme1.xml" ContentType="application/vnd.openxmlformats-officedocument.theme+xml"/>'
      + slides.map((x, i) => `<Override PartName="/ppt/slides/slide${i + 1}.xml" ContentType="application/vnd.openxmlformats-officedocument.presentationml.slide+xml"/><Override PartName="/ppt/notesSlides/notesSlide${i + 1}.xml" ContentType="application/vnd.openxmlformats-officedocument.presentationml.notesSlide+xml"/>`).join('')
      + '<Override PartName="/docProps/core.xml" ContentType="application/vnd.openxmlformats-package.core-properties+xml"/><Override PartName="/docProps/app.xml" ContentType="application/vnd.openxmlformats-officedocument.extended-properties+xml"/></Types>'});
    f.push({name: '_rels/.rels', data: HEAD + '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships"><Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/officeDocument" Target="ppt/presentation.xml"/><Relationship Id="rId2" Type="http://schemas.openxmlformats.org/package/2006/relationships/metadata/core-properties" Target="docProps/core.xml"/><Relationship Id="rId3" Type="http://schemas.openxmlformats.org/package/2006/relationships/extended-properties" Target="docProps/app.xml"/></Relationships>'});
    f.push({name: 'docProps/core.xml', data: HEAD + `<cp:coreProperties xmlns:cp="http://schemas.openxmlformats.org/package/2006/metadata/core-properties" xmlns:dc="http://purl.org/dc/elements/1.1/" xmlns:dcterms="http://purl.org/dc/terms/" xmlns:xsi="http://www.w3.org/2001/XMLSchema-instance"><dc:title>DERPYBase dashboard</dc:title><dc:creator>DERPYBase Studio</dc:creator><dcterms:created xsi:type="dcterms:W3CDTF">${new Date().toISOString().slice(0, 19)}Z</dcterms:created></cp:coreProperties>`});
    f.push({name: 'docProps/app.xml', data: HEAD + `<Properties xmlns="http://schemas.openxmlformats.org/officeDocument/2006/extended-properties"><Application>DERPYBase Studio</Application><Slides>${n}</Slides></Properties>`});
    f.push({name: 'ppt/presentation.xml', data: HEAD + `<p:presentation ${NS} saveSubsetFonts="1"><p:sldMasterIdLst><p:sldMasterId id="2147483648" r:id="rId1"/></p:sldMasterIdLst><p:notesMasterIdLst><p:notesMasterId r:id="rId2"/></p:notesMasterIdLst><p:sldIdLst>${slides.map((x, i) => `<p:sldId id="${256 + i}" r:id="rId${i + 4}"/>`).join('')}</p:sldIdLst><p:sldSz cx="12192000" cy="6858000"/><p:notesSz cx="6858000" cy="9144000"/></p:presentation>`});
    f.push({name: 'ppt/_rels/presentation.xml.rels', data: RELS([['rId1', 'slideMaster', 'slideMasters/slideMaster1.xml'], ['rId2', 'notesMaster', 'notesMasters/notesMaster1.xml'], ['rId3', 'theme', 'theme/theme1.xml'], ...slides.map((x, i) => [`rId${i + 4}`, 'slide', `slides/slide${i + 1}.xml`])])});
    f.push({name: 'ppt/slideMasters/slideMaster1.xml', data: HEAD + `<p:sldMaster ${NS}><p:cSld><p:bg><p:bgRef idx="1001"><a:schemeClr val="bg1"/></p:bgRef></p:bg><p:spTree>${GRP}</p:spTree></p:cSld><p:clrMap bg1="lt1" tx1="dk1" bg2="lt2" tx2="dk2" accent1="accent1" accent2="accent2" accent3="accent3" accent4="accent4" accent5="accent5" accent6="accent6" hlink="hlink" folHlink="folHlink"/><p:sldLayoutIdLst><p:sldLayoutId id="2147483649" r:id="rId1"/></p:sldLayoutIdLst><p:txStyles><p:titleStyle><a:lvl1pPr><a:defRPr sz="3200"/></a:lvl1pPr></p:titleStyle><p:bodyStyle><a:lvl1pPr><a:defRPr sz="1800"/></a:lvl1pPr></p:bodyStyle><p:otherStyle><a:lvl1pPr><a:defRPr sz="1800"/></a:lvl1pPr></p:otherStyle></p:txStyles></p:sldMaster>`});
    f.push({name: 'ppt/slideMasters/_rels/slideMaster1.xml.rels', data: RELS([['rId1', 'slideLayout', '../slideLayouts/slideLayout1.xml'], ['rId2', 'theme', '../theme/theme1.xml']])});
    f.push({name: 'ppt/notesMasters/notesMaster1.xml', data: HEAD + `<p:notesMaster ${NS}><p:cSld><p:bg><p:bgRef idx="1001"><a:schemeClr val="bg1"/></p:bgRef></p:bg><p:spTree>${GRP}</p:spTree></p:cSld><p:clrMap bg1="lt1" tx1="dk1" bg2="lt2" tx2="dk2" accent1="accent1" accent2="accent2" accent3="accent3" accent4="accent4" accent5="accent5" accent6="accent6" hlink="hlink" folHlink="folHlink"/><p:notesStyle><a:lvl1pPr algn="l"><a:defRPr sz="1200"/></a:lvl1pPr></p:notesStyle></p:notesMaster>`});
    f.push({name: 'ppt/notesMasters/_rels/notesMaster1.xml.rels', data: RELS([['rId1', 'theme', '../theme/theme1.xml']])});
    f.push({name: 'ppt/slideLayouts/slideLayout1.xml', data: HEAD + `<p:sldLayout ${NS} type="blank" preserve="1"><p:cSld name="Blank"><p:spTree>${GRP}</p:spTree></p:cSld><p:clrMapOvr><a:masterClrMapping/></p:clrMapOvr></p:sldLayout>`});
    f.push({name: 'ppt/slideLayouts/_rels/slideLayout1.xml.rels', data: RELS([['rId1', 'slideMaster', '../slideMasters/slideMaster1.xml']])});
    f.push({name: 'ppt/theme/theme1.xml', data: THEME});
    slides.forEach((x, i) => {
      f.push({name: `ppt/slides/slide${i + 1}.xml`, data: slideXml(x, i, n)});
      const sRels = [['rId1', 'slideLayout', '../slideLayouts/slideLayout1.xml'], ['rId2', 'notesSlide', `../notesSlides/notesSlide${i + 1}.xml`]];
      if (!x.scene && x.png) { sRels.push(['rId3', 'image', `../media/image${i + 1}.png`]); f.push({name: `ppt/media/image${i + 1}.png`, data: x.png}); }
      f.push({name: `ppt/slides/_rels/slide${i + 1}.xml.rels`, data: RELS(sRels)});
      f.push({name: `ppt/notesSlides/notesSlide${i + 1}.xml`, data: notesSlideXml(x, i, n)});
      f.push({name: `ppt/notesSlides/_rels/notesSlide${i + 1}.xml.rels`, data: RELS([['rId1', 'notesMaster', '../notesMasters/notesMaster1.xml'], ['rId2', 'slide', `../slides/slide${i + 1}.xml`]])});
    });
    return new Blob([zip(f)], {type: 'application/vnd.openxmlformats-officedocument.presentationml.presentation'});
  }

  // ------------------------------------------------------------ Native Selectable-Text + Vector %PDF-1.4 Builder
  const WINANSI = {
    0x2013: 0x96, 0x2014: 0x97, 0x2018: 0x91, 0x2019: 0x92, 0x201C: 0x93, 0x201D: 0x94,
    0x2022: 0x95, 0x2026: 0x85, 0x2212: 0x2D, 0x20AC: 0x80, 0x2122: 0x99
  };
  function toPdfClean(s) {
    return cleanText(s)
      .replace(/⏸\s*/g, '[held] ')
      .replace(/→/g, '->')
      .replace(/←/g, '<-')
      .replace(/✓/g, '[OK]')
      .replace(/🎯/g, '[Predict]');
  }
  function pdfStr(s) {
    const t = toPdfClean(s);
    let out = '(';
    for (const ch of t) {
      const cp = ch.codePointAt(0);
      if (cp === 0x28) out += '\\(';
      else if (cp === 0x29) out += '\\)';
      else if (cp === 0x5C) out += '\\\\';
      else if (cp >= 0x20 && cp <= 0x7E) out += ch;
      else if (WINANSI[cp]) out += '\\' + WINANSI[cp].toString(8).padStart(3, '0');
      else if (cp >= 0xA0 && cp <= 0xFF) out += '\\' + cp.toString(8).padStart(3, '0');
      else out += ' ';
    }
    return out + ')';
  }
  function pdfTextW(s, pt, bold) {
    const t = toPdfClean(s);
    let w = 0;
    for (const ch of t) {
      if (' ilI1.,:;!|\'"()[]'.includes(ch)) w += 0.29;
      else if ('mwMW@%'.includes(ch)) w += 0.82;
      else if (ch >= 'A' && ch <= 'Z') w += 0.67;
      else if (ch >= '0' && ch <= '9') w += 0.56;
      else w += 0.52;
    }
    return w * pt * (bold ? 1.05 : 1);
  }
  function pdfWrap(s, maxWpt, pt, maxLines, bold) {
    const words = toPdfClean(s).split(/\s+/).filter(Boolean), out = [];
    let cur = '';
    for (const w of words) {
      const next = cur ? cur + ' ' + w : w;
      if (cur && pdfTextW(next, pt, bold) > maxWpt) { out.push(cur); cur = w; }
      else cur = next;
    }
    if (cur) out.push(cur);
    if (maxLines && out.length > maxLines) {
      const keep = out.slice(0, maxLines);
      let last = keep[maxLines - 1] + '...';
      while (pdfTextW(last, pt, bold) > maxWpt && last.length > 4) last = last.slice(0, -4) + '...';
      keep[maxLines - 1] = last;
      return keep;
    }
    return out;
  }
  const hexRgbPdf = hex => {
    const h = String(hex || '1F1F2E').replace('#', '');
    return [0, 2, 4].map(i => (parseInt(h.slice(i, i + 2), 16) / 255).toFixed(3)).join(' ');
  };
  const pX = x => +(x * 0.5).toFixed(2);
  const pY = y => +(540 - y * 0.5).toFixed(2);

  function buildPdfStream(page, total, gsSet) {
    const ops = [];
    const alphaWrap = (a, fn) => {
      const pct = a == null ? 100 : Math.max(2, Math.min(100, Math.round(a * 100)));
      if (pct >= 100) { fn(); return; }
      gsSet.add(pct);
      ops.push(`q /GS${pct} gs`); fn(); ops.push('Q');
    };
    const drawTextLine = (txt, xPt, yBasePt, pt, bold, hex, align, boxWpt, rotDeg) => {
      const str = toPdfClean(txt);
      if (!str) return;
      const font = bold ? '/F2' : '/F1';
      let dx = xPt;
      if (boxWpt && align === 'right') dx = xPt + Math.max(0, boxWpt - pdfTextW(str, pt, bold));
      else if (boxWpt && align === 'center') dx = xPt + Math.max(0, (boxWpt - pdfTextW(str, pt, bold)) / 2);
      if (rotDeg && Math.abs(rotDeg) > 1) {
        const rad = -rotDeg * Math.PI / 180, co = Math.cos(rad).toFixed(4), si = Math.sin(rad).toFixed(4), nsi = (-Math.sin(rad)).toFixed(4);
        ops.push(`BT ${font} ${pt.toFixed(2)} Tf ${hexRgbPdf(hex)} rg ${co} ${si} ${nsi} ${co} ${dx.toFixed(2)} ${yBasePt.toFixed(2)} Tm ${pdfStr(str)} Tj ET`);
      } else {
        ops.push(`BT ${font} ${pt.toFixed(2)} Tf ${hexRgbPdf(hex)} rg ${dx.toFixed(2)} ${yBasePt.toFixed(2)} Td ${pdfStr(str)} Tj ET`);
      }
    };
    const drawRegion = (regionName, textVal) => {
      const r = REG[regionName]; if (!r || !textVal) return;
      const bold = (+r.weight || 400) >= 600, maxLines = +r.lines || 1, minSz = (+r.min || +r.size) * 0.5;
      let pt = (+r.size || 24) * 0.5;
      const wPt = +r.w * 0.5;
      while (pt > minSz && pdfWrap(textVal, wPt, pt, 99, bold).length > maxLines) pt -= 1;
      const lines = pdfWrap(textVal, wPt, pt, maxLines, bold);
      const hex = tone(r.tone).slice(1);
      lines.forEach((ln, k) => {
        const yBase = pY(+r.y) - pt * 0.82 - k * pt * 1.24;
        drawTextLine(ln, pX(+r.x), yBase, pt, bold, hex, r.align || 'left', wPt, 0);
      });
    };

    // Paper background
    ops.push(`${hexRgbPdf(tone('paper'))} rg 0 0 960 540 re f`);
    const s = page.s, T = REG.title;
    const titleStr = page.masked ? `${s.title} — Predict` : s.title;
    const sentStr = page.masked ? s.predict.prompt : s.sentence;
    drawRegion('title', titleStr);
    ops.push(`${hexRgbPdf(tone('accent'))} rg ${pX(+T.x)} ${pY(+T.y + +T.h + 6)} 48 3 re f`);
    drawRegion('sentence', sentStr);

    const sc = page.scene;
    if (sc && sc.kind === 'table') {
      const B = sc.box, rows = sc.rows || [];
      if (rows.length) {
        const cols = rows[0].length || 1;
        const fracs = sc.widths && sc.widths.length === cols ? sc.widths : Array(cols).fill(1 / cols);
        const rowH = Math.max(36, Math.min(68, (B.h - 36) / rows.length));
        rows.forEach((row, ri) => {
          const ry = B.y + ri * rowH;
          const bgHex = ri === 0 ? tone('soft') : (ri % 2 === 0 ? '#fafafe' : '#ffffff');
          ops.push(`${hexRgbPdf(bgHex)} rg ${pX(B.x)} ${pY(ry + rowH)} ${pX(B.w)} ${(rowH * 0.5).toFixed(2)} re f`);
          ops.push(`0.6 w ${hexRgbPdf(tone('line'))} RG ${pX(B.x)} ${pY(ry + rowH)} m ${pX(B.x + B.w)} ${pY(ry + rowH)} l S`);
          let cx = B.x;
          row.forEach((cell, ci) => {
            const cw = B.w * fracs[ci], pad = 16;
            const pt = cell.head ? 11.5 : 12.5;
            const yBase = pY(ry + rowH / 2) - pt * 0.34;
            const clr = cell.muted ? tone('muted') : tone('ink');
            const fitted = pdfWrap(cell.text, (cw - pad * 2) * 0.5, pt, 1, cell.head)[0] || '';
            drawTextLine(fitted, pX(cx + pad), yBase, pt, cell.head, clr, cell.align, (cw - pad * 2) * 0.5, 0);
            cx += cw;
          });
        });
        if (sc.caption) drawTextLine(sc.caption, pX(B.x), pY(B.y + rows.length * rowH + 26), 9.5, false, tone('muted'), 'left', B.w * 0.5, 0);
      }
    } else if (sc && sc.kind === 'vector') {
      for (const it of (sc.items || [])) {
        if (it.op === 'rect') {
          if (it.fill) alphaWrap(it.fill.a, () => ops.push(`${hexRgbPdf(it.fill.hex)} rg ${pX(it.x)} ${pY(it.y + it.h)} ${(it.w * 0.5).toFixed(2)} ${(it.h * 0.5).toFixed(2)} re f`));
          if (it.stroke && it.sw > 0) alphaWrap(it.stroke.a, () => ops.push(`${(it.sw * 0.5).toFixed(2)} w ${hexRgbPdf(it.stroke.hex)} RG ${pX(it.x)} ${pY(it.y + it.h)} ${(it.w * 0.5).toFixed(2)} ${(it.h * 0.5).toFixed(2)} re S`));
        } else if (it.op === 'line') {
          if (it.stroke) alphaWrap(it.stroke.a, () => {
            const dash = it.dash ? '[3 3] 0 d ' : '[] 0 d ';
            ops.push(`${dash}${(it.sw * 0.5).toFixed(2)} w ${hexRgbPdf(it.stroke.hex)} RG ${pX(it.x1)} ${pY(it.y1)} m ${pX(it.x2)} ${pY(it.y2)} l S`);
          });
        } else if (it.op === 'ellipse') {
          const cx = pX(it.cx), cy = pY(it.cy), rx = +(it.rx * 0.5).toFixed(2), ry = +(it.ry * 0.5).toFixed(2);
          const kx = +(rx * 0.5523).toFixed(2), ky = +(ry * 0.5523).toFixed(2);
          const pathStr = `${(cx + rx).toFixed(2)} ${cy.toFixed(2)} m ${(cx + rx).toFixed(2)} ${(cy + ky).toFixed(2)} ${(cx + kx).toFixed(2)} ${(cy + ry).toFixed(2)} ${cx.toFixed(2)} ${(cy + ry).toFixed(2)} c ${(cx - kx).toFixed(2)} ${(cy + ry).toFixed(2)} ${(cx - rx).toFixed(2)} ${(cy + ky).toFixed(2)} ${(cx - rx).toFixed(2)} ${cy.toFixed(2)} c ${(cx - rx).toFixed(2)} ${(cy - ky).toFixed(2)} ${(cx - kx).toFixed(2)} ${(cy - ry).toFixed(2)} ${cx.toFixed(2)} ${(cy - ry).toFixed(2)} c ${(cx + kx).toFixed(2)} ${(cy - ry).toFixed(2)} ${(cx + rx).toFixed(2)} ${(cy - ky).toFixed(2)} ${(cx + rx).toFixed(2)} ${cy.toFixed(2)} c h`;
          if (it.fill) alphaWrap(it.fill.a, () => ops.push(`${hexRgbPdf(it.fill.hex)} rg ${pathStr} f`));
          if (it.stroke && it.sw > 0) alphaWrap(it.stroke.a, () => ops.push(`${(it.sw * 0.5).toFixed(2)} w ${hexRgbPdf(it.stroke.hex)} RG ${pathStr} S`));
        } else if (it.op === 'path') {
          const segs = it.cmds.map(c => {
            if (c[0] === 'M') return `${pX(c[1])} ${pY(c[2])} m`;
            if (c[0] === 'L') return `${pX(c[1])} ${pY(c[2])} l`;
            if (c[0] === 'C') return `${pX(c[1])} ${pY(c[2])} ${pX(c[3])} ${pY(c[4])} ${pX(c[5])} ${pY(c[6])} c`;
            return 'h';
          }).join(' ');
          if (it.fill) alphaWrap(it.fill.a, () => ops.push(`${hexRgbPdf(it.fill.hex)} rg ${segs} f`));
          if (it.stroke && it.sw > 0) alphaWrap(it.stroke.a, () => ops.push(`${(it.sw * 0.5).toFixed(2)} w ${hexRgbPdf(it.stroke.hex)} RG ${segs} S`));
        } else if (it.op === 'text') {
          const pt = Math.max(6, Math.min(28, it.size * 0.5));
          const col = it.color || {hex: '1F1F2E', a: 1};
          alphaWrap(col.a, () => {
            if (it.w > 340 && !it.rot) {
              const lines = pdfWrap(it.text, it.w * 0.5, pt, 3, it.bold);
              lines.forEach((ln, lk) => drawTextLine(ln, pX(it.x), pY(it.y) - pt * 0.84 - lk * pt * 1.2, pt, it.bold, col.hex, it.align, it.w * 0.5, 0));
            } else {
              drawTextLine(it.text, pX(it.x), pY(it.y) - pt * 0.84, pt, it.bold, col.hex, it.align, it.w * 0.5, it.rot || 0);
            }
          });
        }
      }
    }

    if (page.withNotes && REG.notes) {
      const N = REG.notes, maxNoteLines = +N.lines || 5;
      ops.push(`${hexRgbPdf(tone('soft'))} rg ${pX(+N.x)} ${pY(+N.y + +N.h)} ${pX(+N.w)} ${(+N.h * 0.5).toFixed(2)} re f`);
      ops.push(`1 w ${hexRgbPdf(tone('accent'))} RG ${pX(+N.x)} ${pY(+N.y + +N.h)} ${pX(+N.w)} ${(+N.h * 0.5).toFixed(2)} re S`);
      drawTextLine('SPEAKER NOTES & CLASSROOM DISCUSSION', pX(+N.x + 24), pY(+N.y + 10) - 9, 9.5, true, tone('accent'), 'left', (+N.w - 48) * 0.5, 0);
      let ny = +N.y + 36;
      for (const ln of (s.notesLines || []).slice(0, maxNoteLines)) {
        const wrapped = pdfWrap(ln, (+N.w - 48) * 0.5, 9, 1, false)[0] || '';
        drawTextLine('- ' + wrapped, pX(+N.x + 24), pY(ny) - 7.5, 9, false, tone('ink'), 'left', (+N.w - 48) * 0.5, 0);
        ny += 27;
      }
    }

    ops.push(`0.5 w ${hexRgbPdf(tone('line'))} RG ${pX(+REG.footer.x)} ${pY(+REG.footer.y - 10)} m ${pX(+REG.count.x + +REG.count.w)} ${pY(+REG.footer.y - 10)} l S`);
    drawRegion('footer', s.footer);
    drawRegion('count', `${page.index + 1} / ${total}`);
    return ops.join('\n');
  }

  function pdf(pages, title) {
    const enc = new TextEncoder(), parts = [], offs = []; let len = 0;
    const put = x => { const b = typeof x === 'string' ? enc.encode(x) : x; parts.push(b); len += b.length; };
    const obj = (n, body) => { offs[n] = len; put(`${n} 0 obj\n`); body(); put('\nendobj\n'); };
    const hex = s => '<FEFF' + [...String(s || '')].map(ch => { const c = ch.codePointAt(0); return c > 0xFFFF ? [0xD800 + ((c - 0x10000) >> 10), 0xDC00 + ((c - 0x10000) & 1023)].map(u => u.toString(16).padStart(4, '0')).join('') : c.toString(16).padStart(4, '0'); }).join('').toUpperCase() + '>';
    const isLegacyJpg = pages.length && pages[0].jpg && !pages[0].scene;
    if (isLegacyJpg) {
      const n = pages.length, kids = pages.map((p, i) => `${4 + i * 3} 0 R`).join(' ');
      put('%PDF-1.4\n%\xE2\xE3\xCF\xD3\n');
      obj(1, () => put('<< /Type /Catalog /Pages 2 0 R >>'));
      obj(2, () => put(`<< /Type /Pages /Kids [${kids}] /Count ${n} >>`));
      obj(3, () => put(`<< /Title ${hex(title)} /Producer (DERPYBase Studio) /Creator (DERPYBase Studio) >>`));
      pages.forEach((p, i) => {
        const o = 4 + i * 3, cs = 'q 960 0 0 540 0 0 cm /Im0 Do Q';
        obj(o, () => put(`<< /Type /Page /Parent 2 0 R /MediaBox [0 0 960 540] /Resources << /XObject << /Im0 ${o + 2} 0 R >> >> /Contents ${o + 1} 0 R >>`));
        obj(o + 1, () => put(`<< /Length ${cs.length} >>\nstream\n${cs}\nendstream`));
        obj(o + 2, () => { put(`<< /Type /XObject /Subtype /Image /Width ${p.w} /Height ${p.h} /ColorSpace /DeviceRGB /BitsPerComponent 8 /Filter /DCTDecode /Length ${p.jpg.length} >>\nstream\n`); put(p.jpg); put('\nendstream'); });
      });
      const total = 3 + n * 3, xref = len;
      put(`xref\n0 ${total + 1}\n0000000000 65535 f \n` + Array.from({length: total}, (_, i) => String(offs[i + 1]).padStart(10, '0') + ' 00000 n \n').join(''));
      put(`trailer\n<< /Size ${total + 1} /Root 1 0 R /Info 3 0 R >>\nstartxref\n${xref}\n%%EOF\n`);
      return new Blob(parts, {type: 'application/pdf'});
    }

    const n = pages.length, gsSet = new Set();
    const streams = pages.map((p, idx) => buildPdfStream(Object.assign({index: idx}, p), n, gsSet));
    const gsList = [...gsSet].sort((a, b) => a - b);
    // Object map: 1=Catalog, 2=Pages, 3=Info, 4=Helvetica, 5=Helvetica-Bold, 6=Courier, 7..6+G=ExtGState, then 2 objects per page (Page, Contents)
    const gsBase = 7, pageBase = gsBase + gsList.length;
    const kids = pages.map((_, i) => `${pageBase + i * 2} 0 R`).join(' ');
    const gsDict = gsList.length ? ' /ExtGState << ' + gsList.map((pct, gi) => `/GS${pct} ${gsBase + gi} 0 R`).join(' ') + ' >>' : '';
    const resDict = `<< /Font << /F1 4 0 R /F2 5 0 R /F3 6 0 R >>${gsDict} >>`;

    put('%PDF-1.4\n%\xE2\xE3\xCF\xD3\n');
    obj(1, () => put('<< /Type /Catalog /Pages 2 0 R >>'));
    obj(2, () => put(`<< /Type /Pages /Kids [${kids}] /Count ${n} >>`));
    obj(3, () => put(`<< /Title ${hex(title)} /Producer (DERPYBase Studio) /Creator (DERPYBase Studio) >>`));
    obj(4, () => put('<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica /Encoding /WinAnsiEncoding >>'));
    obj(5, () => put('<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica-Bold /Encoding /WinAnsiEncoding >>'));
    obj(6, () => put('<< /Type /Font /Subtype /Type1 /BaseFont /Courier /Encoding /WinAnsiEncoding >>'));
    gsList.forEach((pct, gi) => {
      const av = (pct / 100).toFixed(2);
      obj(gsBase + gi, () => put(`<< /Type /ExtGState /ca ${av} /CA ${av} >>`));
    });
    streams.forEach((cs, i) => {
      const po = pageBase + i * 2, co = po + 1;
      const bStream = enc.encode(cs);
      obj(po, () => put(`<< /Type /Page /Parent 2 0 R /MediaBox [0 0 960 540] /Resources ${resDict} /Contents ${co} 0 R >>`));
      obj(co, () => { put(`<< /Length ${bStream.length} >>\nstream\n`); put(bStream); put('\nendstream'); });
    });
    const total = pageBase + n * 2 - 1, xref = len;
    put(`xref\n0 ${total + 1}\n0000000000 65535 f \n` + Array.from({length: total}, (_, i) => String(offs[i + 1]).padStart(10, '0') + ' 00000 n \n').join(''));
    put(`trailer\n<< /Size ${total + 1} /Root 1 0 R /Info 3 0 R >>\nstartxref\n${xref}\n%%EOF\n`);
    return new Blob(parts, {type: 'application/pdf'});
  }

  // ------------------------------------------------------------ print: one tile per landscape page, as vectors
  function buildPrint() {
    let p = document.getElementById('prprint'); if (!p) { p = document.createElement('div'); p.id = 'prprint'; p.setAttribute('aria-hidden', 'true'); document.body.appendChild(p); }
    const d = deck();
    p.innerHTML = d.map(s => {
      const z = zoom('print'), c = chartOf(s.t, Math.round(1540 / z), Math.round(590 / z), false);
      return `<section class="prp"><h1>${E(s.title)}</h1><p class="prp-sent">${E(s.sentence)}</p><div class="pr-chart pr-paper${c.table ? ' pr-table' : ''}">${c.html}</div><div class="prp-foot"><span>${E(s.footer)}</span><b>${s.i + 1} / ${d.length}</b></div></section>`;
    }).join('');
    return d.length;
  }
  addEventListener('beforeprint', () => { if (state.tab === 'dash' || P.on) { if (buildPrint()) document.body.classList.add('pr-printing'); } });
  addEventListener('afterprint', () => { document.body.classList.remove('pr-printing'); const p = document.getElementById('prprint'); if (p) p.innerHTML = ''; });

  // ------------------------------------------------------------ export: native OOXML .pptx, vector-text .pdf, PNGs
  let busy = false;
  async function exportAs(id) {
    const x = EXPORTS[id]; if (!x) return;
    if (!state.dash.length) { toast('Nothing on the dashboard to export yet.'); play('refuse'); return; }
    if (x.builder === 'print') { play('tap'); setTimeout(() => window.print(), 30); return; }
    if (busy) { toast('An export is already running.'); return; }
    busy = true;
    const all = deck(), one = /^(png|copy)$/.test(x.builder), list = one ? [all[P.on ? P.i : 0]] : all;
    const variant = x.variant || '';
    const chip = progress(x.label); play('start');
    try {
      let blob, name, slideTotal = list.length;
      if (x.builder === 'pptx' || x.builder === 'pdf') {
        const entries = [];
        const notesChartReg = variant === 'notes' ? {x: +REG.chart.x, y: 274, w: +REG.chart.w, h: 496, zoom: +REG.chart.zoom || 1.5} : REG.chart;
        for (let k = 0; k < list.length; k++) {
          chip.step(k, list.length, list[k].title);
          const s = list[k];
          if (variant === 'predict') {
            entries.push({s, masked: true, withNotes: false, scene: sceneOf(s, {masked: true, chartReg: REG.chart})});
            entries.push({s, masked: false, withNotes: false, scene: sceneOf(s, {masked: false, chartReg: REG.chart})});
          } else {
            entries.push({s, masked: false, withNotes: variant === 'notes', scene: sceneOf(s, {masked: false, chartReg: notesChartReg})});
          }
          await new Promise(f => setTimeout(f, 0));
        }
        slideTotal = entries.length;
        const suffix = variant === 'predict' ? ' predict-reveal' : variant === 'notes' ? ' notes' : '';
        if (x.builder === 'pptx') { blob = pptx(entries); name = fileName(`${suffix}.pptx`); }
        else { blob = pdf(entries, `DERPYBase dashboard${suffix} ${stamp()}`); name = fileName(`${suffix}.pdf`); }
      } else {
        const out = [];
        for (let k = 0; k < list.length; k++) {
          chip.step(k, list.length, list[k].title);
          const s = list[k], C = REG.chart, pic = await chartPicture(s.t, Math.round(+C.w / (+C.zoom || 1)), Math.round(+C.h / (+C.zoom || 1)));
          const cv = await slideCanvas(s, all.length, pic);
          out.push({s, pic, cv});
          await new Promise(f => setTimeout(f, 0));
        }
        slideTotal = out.length;
        if (x.builder === 'pngzip') {
          const f = [];
          for (const r of out) f.push({name: `${String(r.s.i + 1).padStart(2, '0')} ${r.s.title.replace(/[\\/:*?"<>|]+/g, '-').slice(0, 80)}.png`, data: await bytes(await blobOf(r.cv, 'image/png'))});
          blob = zip(f); name = fileName(' images.zip');
        } else if (x.builder === 'png') {
          blob = await blobOf(out[0].cv, 'image/png'); name = fileName(` tile ${out[0].s.i + 1}.png`);
        } else if (x.builder === 'copy') {
          blob = await blobOf(out[0].cv, 'image/png');
          try { await navigator.clipboard.write([new ClipboardItem({'image/png': blob})]); chip.done('Copied. Paste it into a deck, chat or email.'); play('done'); window.__presentLast = {id, size: blob.size, type: blob.type}; return; }
          catch (e) { name = fileName(` tile ${out[0].s.i + 1}.png`); toast('This browser would not let the page copy a picture, so it is downloading instead.'); }
        }
      }
      window.__presentLast = {id, name, size: blob.size, type: blob.type, slides: slideTotal, blob};
      save(blob, name); chip.done(`${x.label}: ${slideTotal} ${slideTotal === 1 ? 'slide' : 'slides'} saved as “${name}”.`); play('done');
    } catch (e) { chip.fail(e); play('refuse'); window.__presentLast = {id, error: String(e && e.message || e)}; }
    finally { busy = false; }
  }

  function progress(label) {
    const c = document.createElement('div'); c.className = 'pr-chip'; c.setAttribute('role', 'status'); c.innerHTML = `<b>${E(label)}</b><span></span><i><u></u></i>`; document.body.appendChild(c);
    const t = c.querySelector('span'), u = c.querySelector('u'), end = ms => setTimeout(() => c.remove(), ms);
    return {
      step(k, n, title) { t.textContent = `Drawing ${k + 1} of ${n}: ${title}`; u.style.width = Math.round(100 * k / n) + '%'; },
      done(msg) { t.textContent = msg; u.style.width = '100%'; c.classList.add('ok'); say(msg); end(3600); },
      fail(e) { t.textContent = 'Export stopped: ' + (e && e.message || e) + '. Print (Ctrl P) still works.'; c.classList.add('bad'); say(t.textContent); end(7000); }
    };
  }

  // ------------------------------------------------------------ the dashboard: buttons, ⛶ on tiles, new tiles arrive in view
  const arriving = new Set();
  function dashHead() {
    const h = document.querySelector('#v-dash .dashhead'); if (!h || h.querySelector('.pr-head')) return;
    const g = document.createElement('div'); g.className = 'pr-head';
    g.innerHTML = `<button class="btn pr-go" data-prdo="present" title="One tile at a time, full screen, with its sentence and teacher controls (P)">▶ Present</button><span class="pr-exp"><button class="btn" data-prdo="menu" aria-haspopup="menu" aria-expanded="false" title="Slides, PDF, handout, images or print">⇩ Export</button><span class="pr-menu" role="menu" hidden></span></span>`;
    h.appendChild(g);
    g.addEventListener('click', e => {
      const b = e.target.closest('[data-prdo]'), m = g.querySelector('.pr-menu');
      if (b && b.dataset.prdo === 'present') open('present', 0);
      if (b && b.dataset.prdo === 'menu') {
        const on = m.hidden; m.hidden = !on; b.setAttribute('aria-expanded', String(on));
        if (on) { m.innerHTML = (R.exports || []).filter(x => x.builder !== 'copy' && x.builder !== 'png').map(x => `<button type="button" role="menuitem" data-prexp="${x.id}" title="${E(x.what)}">${E(x.label)}<small>${E(x.ext || '')}</small></button>`).join(''); const fb = m.querySelector('button'); if (fb) fb.focus(); play('open'); }
      }
      const x = e.target.closest('[data-prexp]'); if (x) { m.hidden = true; g.querySelector('[data-prdo="menu"]').setAttribute('aria-expanded', 'false'); exportAs(x.dataset.prexp); }
    });
    g.addEventListener('keydown', e => {
      const m = g.querySelector('.pr-menu'); if (m.hidden) return; const items = [...m.querySelectorAll('button')], k = items.indexOf(document.activeElement);
      if (e.key === 'Escape') { e.preventDefault(); e.stopPropagation(); m.hidden = true; g.querySelector('[data-prdo="menu"]').focus(); }
      else if (e.key === 'ArrowDown' || e.key === 'ArrowUp') { e.preventDefault(); items[(k + (e.key === 'ArrowDown' ? 1 : -1) + items.length) % items.length].focus(); }
    });
    document.addEventListener('pointerdown', e => { if (!e.target.closest('.pr-head')) { const m = g.querySelector('.pr-menu'); if (!m.hidden) { m.hidden = true; g.querySelector('[data-prdo="menu"]').setAttribute('aria-expanded', 'false'); } } });
  }
  function tileButtons() {
    document.querySelectorAll('#tiles .tile').forEach(t => {
      const tb = t.querySelector('.tb'), i = +t.dataset.ti; if (!tb || tb.querySelector('[data-prbig]')) return;
      const b = document.createElement('button'); b.dataset.prbig = i; b.textContent = '⛶'; b.title = 'Make it big: this chart full screen, for a projector (Esc comes back)'; b.setAttribute('aria-label', 'Make it big: ' + (state.dash[i] || {}).title);
      tb.insertBefore(b, tb.firstChild); const h = t.querySelector('h5'); if (h) h.title = 'Double-click to make it big';
    });
  }
  document.addEventListener('click', e => { const b = e.target.closest('#tiles [data-prbig]'); if (b) { e.stopPropagation(); open('spotlight', +b.dataset.prbig); } }, true);
  document.addEventListener('dblclick', e => { const h = e.target.closest('#tiles .tile h5'); if (h) { const t = h.closest('.tile'); open('spotlight', +t.dataset.ti); } });

  function arrive() {
    if (state.tab !== 'dash' || !arriving.size) return;
    const els = [...document.querySelectorAll('#tiles .tile')].filter(t => arriving.has((state.dash[+t.dataset.ti] || {}).id));
    if (!els.length) return; arriving.clear();
    const last = els[els.length - 1], r = last.getBoundingClientRect(), off = r.top > innerHeight - 120 || r.bottom < 60;
    if (off) last.scrollIntoView({block: 'center', behavior: calm() ? 'auto' : 'smooth'});
    els.forEach(t => { t.classList.remove('pr-arrive'); void t.offsetWidth; t.classList.add('pr-arrive'); const tag = document.createElement('span'); tag.className = 'pr-newtag'; tag.textContent = 'New'; const h = t.querySelector('h5'); if (h) h.insertBefore(tag, h.firstChild); else t.appendChild(tag); setTimeout(() => { t.classList.remove('pr-arrive'); tag.remove(); }, 6000); });
    play('drop'); say(`${els.length === 1 ? 'A new tile arrived' : els.length + ' new tiles arrived'} on the dashboard${off ? ', scrolled into view' : ''}: ${els.map(t => (state.dash[+t.dataset.ti] || {}).title).join('; ')}.`);
  }
  if (typeof renderDash === 'function') {
    const was = renderDash;
    renderDash = function () { state.dash.forEach(t => { if (t.fresh) arriving.add(t.id); }); const r = was.apply(this, arguments); dashHead(); tileButtons(); setTimeout(arrive, 60); return r; };
  }
  if (typeof switchTab === 'function') { const was = switchTab; switchTab = function (t) { const r = was.apply(this, arguments); if (t === 'dash') setTimeout(arrive, 120); return r; }; }

  // ------------------------------------------------------------ Ctrl K: the actions, from present/actions.csv
  const RUN = {
    present: () => open('present', 0),
    predict: () => open('predict', 0),
    story: () => open('story', 0),
    spotlight: i => open('spotlight', i),
    replay: i => { if (typeof switchTab === 'function') switchTab('dash'); setTimeout(() => { const b = document.querySelector(`[data-treplay="${i}"]`); if (b) b.click(); }, 80); }
  };
  function actions() {
    const out = [];
    for (const a of (R.actions || [])) {
      const run = a.run.startsWith('export:') ? () => exportAs(a.run.slice(7)) : RUN[a.run]; if (!run) continue;
      if (a.per === 'tile') state.dash.forEach((t, i) => { if (a.run === 'replay' && !t.steps) return; out.push({k: a.k, t: a.t.replace('{title}', t.title), d: a.d, w: a.w, run: () => { if (state.tab !== 'dash' && typeof switchTab === 'function') switchTab('dash'); run(i); }}); });
      else if (state.dash.length) out.push({k: a.k, t: a.t, d: a.d, w: a.w, run: () => { if (state.tab !== 'dash' && typeof switchTab === 'function') switchTab('dash'); run(); }});
    }
    return out;
  }
  if (typeof commands === 'function') { const was = commands; commands = function () { return [...actions(), ...was.apply(this, arguments)]; }; }

  window.PRESENT = {open, close, go, act, exportAs, deck, takeaway, predictOf, notesOf, sceneOf, actions, zip, pdf, pptx, crc32, state: P, rows: R, buildPrint};
  if (document.getElementById('tiles') && state.dash && state.dash.length) { dashHead(); tileButtons(); }
})();
