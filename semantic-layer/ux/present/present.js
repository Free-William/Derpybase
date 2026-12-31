// SPDX-License-Identifier: Apache-2.0
// DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
// Present and export: the dashboard off the screen. Everything it can do is a row in present/*.csv (window.PRESENT_ROWS):
// the modes, the export targets, the keys, the slide's regions and tones, and the Ctrl K actions. This file only
// reads those rows, draws slides with Studio's own engine, and writes the files (a stored zip for .pptx and .zip, a
// small PDF of JPEG pages). It runs last and wraps renderDash and commands; it edits neither.
(function () {
  'use strict';
  const R = window.PRESENT_ROWS || {};
  const by = (t, k) => Object.fromEntries((R[t] || []).map(r => [r[k], r]));
  const MODES = by('modes', 'mode'), EXPORTS = by('exports', 'id'), REG = by('slide', 'region'), TONE = by('tones', 'tone');
  const KEYS = Object.fromEntries((R.keys || []).map(r => [r.key, r.action]));
  const SW = 1920, SH = 1080;
  // a mode draws its chart this many times smaller than the space it gets, then scales it up, so axis text reads from the back of a room
  const zoom = m => +(MODES[m] || {}).zoom || 1;
  const calm = () => (window.FEEL && FEEL.calm) ? FEEL.calm() : matchMedia('(prefers-reduced-motion: reduce)').matches;
  const play = (c, o) => { try { if (window.FEEL && FEEL.play) FEEL.play(c, o); } catch (e) { /* sound is optional */ } };
  const tone = t => (TONE[t] || {}).hex || '#1f1f2e';
  const E = s => (typeof esc === 'function' ? esc(s) : String(s).replace(/[&<>"']/g, c => ({'&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;'})[c]));
  let live; const say = t => { if (!live){ live = document.createElement('div'); live.className = 'pr-sr'; live.setAttribute('aria-live', 'polite'); document.body.appendChild(live); } live.textContent = ''; setTimeout(() => { live.textContent = t; }, 30); };

  // ------------------------------------------------------------ what a slide says, from the tile's own rows
  const nm = id => (FB[id] && (FB[id].caption || FB[id].name)) || id;
  const TIME = new Set(['month', 'year']);
  // a dimension value as people read it: payer codes become their names (SRC_NAME), everything else as stored
  const show = (d, v) => d === 'payer' && typeof SRC_NAME === 'object' && SRC_NAME[v] ? SRC_NAME[v] : v;
  const median = a => { const s = a.slice().sort((x, y) => x - y), k = s.length >> 1; return s.length % 2 ? s[k] : (s[k - 1] + s[k]) / 2; };
  // highest against lowest, in words a person would say out loud
  function compare(n, hi, lo, F, typical){
    const x = lo.v > 0 ? hi.v / lo.v : null, t = typical ? ' in a typical month' : '';
    const gap = x && isFinite(x) && x >= 1.05 && x < 20 ? (x >= 2 ? `, ${x >= 10 ? Math.round(x) : x.toFixed(1)} times` : `, ${Math.round((x - 1) * 100)}% above`) : '';
    return `${hi.lab} has the highest ${n}${t} at ${F(hi.v)}${gap ? gap + ' the lowest' : ''}${gap ? ', ' : '; the lowest is '}${lo.lab} at ${F(lo.v)}`;
  }
  function takeaway(Q){
    const m = Q.meas[0]; if (!m) return '';
    const n = nm(m), F = v => fmt(m, v);
    const rows = Q.rows.map(r => ({kv: r.kv.map((v, i) => show(Q.dims[i], v)), v: val(Q, m, r.k)})).filter(r => r.v != null && isFinite(r.v));
    const held = Q.heldWithheld ? '' : Q.held && Q.held.length ? ` ${Q.held.length} held chain${Q.held.length > 1 ? 's are' : ' is'} not in these totals.` : '';
    if (!rows.length) return `No eligible result for ${n} with these filters.`;
    if (!Q.dims.length){ const t = totalOf(Q, m); return `${n}: ${F(t != null ? t : rows[0].v)}.${held}`; }
    const lab = r => r.kv.filter(x => x != null && x !== '').join(' · ');
    rows.forEach(r => { r.lab = lab(r); });
    const ti = Q.dims.findIndex(d => TIME.has(d));
    if (ti >= 0 && Q.dims.length === 1 && rows.length > 1){ // a trend: first, last, change, peak
      const s = rows.slice().sort((a, b) => String(a.kv[ti]).localeCompare(String(b.kv[ti]))), a = s[0], b = s[s.length - 1];
      const ch = a.v ? (b.v - a.v) / Math.abs(a.v) : null, peak = s.reduce((p, r) => r.v > p.v ? r : p, s[0]);
      return `${n} went from ${F(a.v)} in ${a.lab} to ${F(b.v)} in ${b.lab}${ch != null && isFinite(ch) ? ` (${ch >= 0 ? '+' : '−'}${Math.abs(Math.round(ch * 100))}%)` : ''}; the peak was ${peak.lab} at ${F(peak.v)}.${held}`;
    }
    if (ti >= 0 && Q.dims.length === 2){ // a category over time: compare the categories' typical month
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
  // a headline: the same reading as the sentence, said short, from present/headlines.csv (templates, never a model)
  const HL = Object.fromEntries((R.headlines || []).map(r => [r.kind, r.template]));
  const fillHL = (k, o) => (HL[k] || '').replace(/\{(\w+)\}/g, (_, x) => o[x] != null ? o[x] : '');
  function headline(Q){
    const m = Q.meas[0]; if (!m) return '';
    const n = nm(m).replace(/\s*\([^)]*\)/g, '').trim() || nm(m), F = v => fmt(m, v);   // a headline drops the measure's bracketed gloss; the sentence keeps it
    const rows = Q.rows.map(r => ({kv: r.kv.map((v, i) => show(Q.dims[i], v)), v: val(Q, m, r.k)})).filter(r => r.v != null && isFinite(r.v));
    if (!rows.length) return fillHL('none', {n});
    if (!Q.dims.length){ const t = totalOf(Q, m); return fillHL('one', {n, v: F(t != null ? t : rows[0].v)}); }
    rows.forEach(r => { r.lab = r.kv.filter(x => x != null && x !== '').join(' · '); });
    const ti = Q.dims.findIndex(d => TIME.has(d)), big = (hi, lo) => { const x = lo.v > 0 ? hi.v / lo.v : null; return x && isFinite(x) && x >= 2 && x < 20 ? (x >= 10 ? String(Math.round(x)) : x.toFixed(1)) : ''; };
    if (ti >= 0 && Q.dims.length === 1 && rows.length > 1){
      const s = rows.slice().sort((a, b) => String(a.kv[ti]).localeCompare(String(b.kv[ti]))), a = s[0], b = s[s.length - 1], ch = a.v ? (b.v - a.v) / Math.abs(a.v) : null;
      const pct = ch != null && isFinite(ch) ? Math.abs(Math.round(ch * 100)) : 0;
      return fillHL(pct < 2 ? 'trend_flat' : ch > 0 ? 'trend_up' : 'trend_down', {n, pct, first: a.lab, last: b.lab});
    }
    let s;
    if (ti >= 0 && Q.dims.length === 2){ const ci = 1 - ti, g = {}; rows.forEach(r => { (g[r.kv[ci]] = g[r.kv[ci]] || []).push(r.v); }); s = Object.entries(g).map(([k, v]) => ({lab: k, v: median(v)})).sort((a, b) => b.v - a.v); }
    else s = rows.slice().sort((a, b) => b.v - a.v);
    if (s.length === 1) return fillHL('single', {hi: s[0].lab, n, v: F(s[0].v)});
    const pos = s.filter(r => r.v > 0), hi = s[0], lo = pos.length > 1 ? pos[pos.length - 1] : s[s.length - 1], x = big(hi, lo);
    if (Q.dims.length > 1 && ti < 0) return fillHL('top_of', {hi: hi.lab, n, count: s.length});
    return fillHL(x ? 'compare_big' : 'compare', {hi: hi.lab, lo: lo.lab, n, x});
  }
  function footerOf(t, Q){
    const parts = [t.cutoff];
    const sl = (state.slicers || []).filter(x => x && (x.values ? x.values.length : x.lo || x.hi));
    if (sl.length) parts.push('Filtered: ' + sl.map(x => nm(x.dim || x.id || '')).join(', '));
    if (state.dashFocus) parts.push('Cross-filtered');
    if ((t.filters || []).length) parts.push((t.filters || []).map(nm).join(', '));
    if (Q && Q.held && Q.held.length && !Q.heldWithheld) parts.push(`⏸ ${Q.held.length} held, not in totals`);
    parts.push('Invented data · DERPYBase Studio');
    return parts.filter(Boolean).join(' · ');
  }
  function slideOf(t, i){
    return withSpec(t, () => { const Q = runQuery(); return {i, t, title: t.title, sentence: takeaway(Q), headline: headline(Q), footer: footerOf(t, Q)}; });
  }
  const deck = () => state.dash.map(slideOf);
  // the chart for a slide, drawn by the same engine at the size it will be shown
  function chartOf(t, W, H, anim){
    const r = withSpec(t, () => { const Q = runQuery(), ok = vizOptions(Q).find(o => o[0] === t.viz && o[2]);
      if (t.viz !== 'table' && ok){ const res = drawViz(Q, t.viz, t.vz || {}, {width: W, height: H, tile: true, anim, replay: anim}); return res.refused ? {html: `<div class="vrefuse">${E(res.refused)}</div>`} : {html: res.html, res}; }
      return null; });
    return r || {html: tileBody(t).body, table: true};
  }

  // ------------------------------------------------------------ Present: one tile at a time
  const P = {on: false, i: 0, mode: 'present', auto: 0, timer: 0, t0: 0, blank: false, hide: 0, back: null};
  function el(){
    let o = document.getElementById('present'); if (o) return o;
    o = document.createElement('div'); o.id = 'present'; o.hidden = true; o.setAttribute('role', 'dialog'); o.setAttribute('aria-modal', 'true'); o.setAttribute('aria-label', 'Present');
    o.innerHTML = `<div class="pr-stage"><div class="pr-slide" aria-live="polite"></div></div><div class="pr-prog" aria-hidden="true"><i></i></div>
      <div class="pr-bar" role="toolbar" aria-label="Present controls">
        <button data-pr="prev" title="Previous tile (←)" aria-label="Previous tile">◀</button><span class="pr-dots" role="tablist" aria-label="Tiles"></span><button data-pr="next" title="Next tile (→ or Space)" aria-label="Next tile">▶</button>
        <span class="pr-sep"></span><button data-pr="auto" class="pr-auto" title="Play as a story: moves on by itself (A)" aria-pressed="false">⏵ Auto</button>
        <button data-pr="full" title="Full screen (F)">⛶ Full screen</button>
        <span class="pr-exp"><button data-pr="export" aria-haspopup="menu" aria-expanded="false" title="Export (E)">⇩ Export</button><span class="pr-menu" role="menu" hidden></span></span>
        <button data-pr="help" title="Keys (?)" aria-label="Keys">?</button><button data-pr="exit" title="Back to the dashboard (Esc)">✕ Esc</button>
      </div><div class="pr-help" hidden></div><div class="pr-blank" hidden></div>`;
    document.body.appendChild(o);
    o.addEventListener('click', e => { const b = e.target.closest('[data-pr]'); if (b) act(b.dataset.pr); const d = e.target.closest('[data-prgo]'); if (d) go(+d.dataset.prgo); const x = e.target.closest('[data-prexp]'); if (x){ menu(false); exportAs(x.dataset.prexp); } if (e.target.closest('.pr-blank')) act('blank'); });
    o.addEventListener('pointermove', wake); o.addEventListener('focusin', wake);
    return o;
  }
  function wake(){ const o = el(); o.classList.remove('pr-idle'); clearTimeout(P.hide); P.hide = setTimeout(() => { if (!o.contains(document.activeElement) || document.activeElement === document.body || document.activeElement.closest('.pr-slide')) o.classList.add('pr-idle'); }, 2600); }
  function drawSlide(dir){
    const o = el(), s = slideOf(state.dash[P.i], P.i), box = o.querySelector('.pr-slide');
    // two passes: lay out the words, measure the space left for the chart, then draw the chart to fit it
    box.innerHTML = `<h1 class="pr-title">${E(s.title)}</h1><p class="pr-sent">${E(s.sentence)}</p><div class="pr-chart"></div><div class="pr-foot"><span>${E(s.footer)}</span><b>${P.i + 1} / ${state.dash.length}</b></div>`;
    const cb = box.querySelector('.pr-chart'), z = zoom(P.mode), bw = cb.clientWidth || innerWidth - 120, bh = Math.max(200, (cb.clientHeight || innerHeight - 320) - 64);
    const c = chartOf(s.t, Math.round(bw / z), Math.round(bh / z), !calm());
    cb.innerHTML = c.html; if (c.table) cb.classList.add('pr-table');
    const sv = cb.querySelector('svg.dv-svg'); if (sv){ sv.style.maxHeight = bh + 'px'; }
    if (c.res && c.res.marks && c.res.marks.length && window.DViz && DViz.wire) try { DViz.wire(box, c.res, {}); } catch (e) { /* hover is a bonus */ }
    box.classList.remove('pr-in', 'pr-in-back'); if (dir && !calm()){ void box.offsetWidth; box.classList.add(dir > 0 ? 'pr-in' : 'pr-in-back'); }
    o.querySelector('.pr-dots').innerHTML = state.dash.map((t, i) => `<button role="tab" data-prgo="${i}" aria-selected="${i === P.i}" title="${E(t.title)}" aria-label="Tile ${i + 1}: ${E(t.title)}"${i === P.i ? ' class="on"' : ''}></button>`).join('');
    o.dataset.mode = P.mode; say(`Tile ${P.i + 1} of ${state.dash.length}: ${s.title}. ${s.sentence}`);
    if (P.auto) restartAuto();
  }
  function go(i, dir){ const n = state.dash.length; if (!n) return; const j = Math.max(0, Math.min(n - 1, i)); if (j === P.i && dir !== 0){ play('bonk'); return; } const d = dir != null ? dir : Math.sign(j - P.i); P.i = j; play('tab'); drawSlide(d); }
  function restartAuto(){ clearTimeout(P.timer); const o = el(), bar = o.querySelector('.pr-prog i'); o.classList.toggle('pr-playing', !!P.auto);
    o.querySelector('.pr-auto').setAttribute('aria-pressed', String(!!P.auto)); o.querySelector('.pr-auto').textContent = P.auto ? '⏸ Pause' : '⏵ Auto';
    if (!P.auto) return; bar.style.transition = 'none'; bar.style.width = '0%'; void bar.offsetWidth; bar.style.transition = `width ${P.auto}ms linear`; bar.style.width = '100%';
    P.timer = setTimeout(() => { if (!P.on || !P.auto) return; if (P.i < state.dash.length - 1) go(P.i + 1, 1); else go(0, 1); }, P.auto); }
  function open(mode, i){
    if (!state.dash.length){ toast('Pin a view or ask the AI first: there is nothing on the dashboard to present.'); play('refuse'); return; }
    P.mode = MODES[mode] ? mode : 'present'; P.i = Math.max(0, Math.min(state.dash.length - 1, i || 0)); P.back = document.activeElement; P.on = true;
    P.auto = +(MODES[P.mode] || {}).auto_ms || 0;
    const o = el(); o.hidden = false; document.body.classList.add('pr-open'); play('open'); drawSlide(0); wake();
    o.querySelector(P.mode === 'spotlight' ? '[data-pr="exit"]' : '[data-pr="next"]').focus({preventScroll: true});
    if (P.mode !== 'spotlight' && !calm() && document.documentElement.requestFullscreen && P.mode === 'story') document.documentElement.requestFullscreen().catch(() => {});
  }
  function close(){ if (!P.on) return; P.on = false; P.auto = 0; clearTimeout(P.timer); const o = el(); o.hidden = true; o.querySelector('.pr-help').hidden = true; o.querySelector('.pr-blank').hidden = true; menu(false);
    document.body.classList.remove('pr-open'); if (document.fullscreenElement) document.exitFullscreen().catch(() => {}); play('close');
    const t = document.querySelector(`#tiles .tile[data-ti="${P.i}"]`); if (t){ t.scrollIntoView({block: 'nearest', behavior: calm() ? 'auto' : 'smooth'}); }
    if (P.back && P.back.focus) P.back.focus({preventScroll: true}); }
  function menu(on){ const o = el(), m = o.querySelector('.pr-menu'), b = o.querySelector('[data-pr="export"]'); on = on == null ? m.hidden : on; m.hidden = !on; b.setAttribute('aria-expanded', String(on));
    if (on){ m.innerHTML = (R.exports || []).map(x => `<button role="menuitem" data-prexp="${x.id}" title="${E(x.what)}">${E(x.label)}<small>${E(x.ext || '')}</small></button>`).join(''); m.querySelector('button').focus(); play('open'); } }
  function help(){ const o = el(), h = o.querySelector('.pr-help'); h.hidden = !h.hidden;
    if (!h.hidden){ const seen = {}; h.innerHTML = '<b>Keys</b>' + (R.keys || []).filter(r => r.label).map(r => `<div><kbd>${E(r.key === ' ' ? 'Space' : r.key.replace('Arrow', ''))}</kbd>${(R.keys || []).filter(x => x.action === r.action && x.key !== r.key && !seen[x.key] && (seen[x.key] = 1)).map(x => `<kbd>${E(x.key === ' ' ? 'Space' : x.key.replace('Arrow', ''))}</kbd>`).join('')}<span>${E(r.label)}</span></div>`).join(''); } }
  function act(a){
    const o = el();
    if (a === 'next') go(P.i + 1, 1); else if (a === 'prev') go(P.i - 1, -1); else if (a === 'first') go(0, -1); else if (a === 'last') go(state.dash.length - 1, 1);
    else if (a === 'auto'){ P.auto = P.auto ? 0 : (+(MODES.story || {}).auto_ms || 8000); play('toggle'); say(P.auto ? 'Playing as a story.' : 'Paused.'); restartAuto(); }
    else if (a === 'full'){ if (document.fullscreenElement) document.exitFullscreen().catch(() => {}); else if (document.documentElement.requestFullscreen) document.documentElement.requestFullscreen().catch(() => toast('This browser kept full screen to itself. F11 works too.')); }
    else if (a === 'blank'){ P.blank = !P.blank; o.querySelector('.pr-blank').hidden = !P.blank; }
    else if (a === 'export') menu(); else if (a === 'help') help(); else if (a === 'exit') close();
  }
  document.addEventListener('keydown', e => {
    // Ctrl P on the dashboard (or in Present) prints the slides: the browser would print anyway; this makes the shortcut ours, so it can be checked
    if (window.FRONT && FRONT.state.on && !P.on) return;   // the front page has its own keys (present/front.js)
    if ((e.ctrlKey || e.metaKey) && !e.altKey && !e.shiftKey && e.key.toLowerCase() === 'p' && (P.on || state.tab === 'dash')){ e.preventDefault(); e.stopPropagation(); window.print(); return; }
    if (!P.on) { // P on the dashboard opens Present, as F7 does in Tableau
      if (e.key.toLowerCase() === 'p' && !e.ctrlKey && !e.metaKey && !e.altKey && state.tab === 'dash' && !/^(INPUT|TEXTAREA|SELECT)$/.test((e.target.tagName || '')) && !e.target.isContentEditable){ e.preventDefault(); open('present', 0); }
      return; }
    const o = el();
    if (e.key === 'Escape' && !o.querySelector('.pr-menu').hidden){ e.preventDefault(); e.stopPropagation(); menu(false); o.querySelector('[data-pr="export"]').focus(); return; }
    if (e.key === 'Escape' && !o.querySelector('.pr-help').hidden){ e.preventDefault(); e.stopPropagation(); help(); return; }
    if (e.target.closest && e.target.closest('.pr-bar,.pr-menu') && (e.key === 'Enter' || e.key === ' ')) return; // a focused button keeps its own press
    if (e.ctrlKey || e.metaKey || e.altKey) return;
    let a = KEYS[e.key] || KEYS[e.key.toLowerCase()];
    if (!a && /^[1-9]$/.test(e.key)){ e.preventDefault(); go(+e.key - 1); return; }
    if (!a) return; e.preventDefault(); e.stopPropagation(); wake();
    if (P.blank && a !== 'blank'){ act('blank'); return; }
    if (P.auto && /^(next|prev|first|last)$/.test(a)){ P.auto = 0; restartAuto(); }  // any move takes the wheel back
    act(a);
  }, true);
  addEventListener('resize', () => { if (P.on) drawSlide(0); });

  // ------------------------------------------------------------ pictures of slides
  const PROPS = ['display', 'position', 'top', 'left', 'right', 'bottom', 'width', 'height', 'min-width', 'max-width', 'margin', 'padding', 'box-sizing', 'border', 'border-radius', 'border-collapse',
    'background-color', 'background-image', 'color', 'opacity', 'visibility', 'overflow', 'font-family', 'font-size', 'font-weight', 'font-style', 'font-variant-numeric', 'line-height', 'letter-spacing',
    'text-align', 'text-transform', 'text-decoration', 'text-overflow', 'white-space', 'vertical-align', 'flex-direction', 'flex-wrap', 'flex', 'align-items', 'justify-content', 'gap',
    'grid-template-columns', 'grid-template-rows', 'transform', 'transform-origin', 'fill', 'fill-opacity', 'stroke', 'stroke-width', 'stroke-opacity', 'stroke-dasharray', 'stroke-linecap', 'stroke-linejoin',
    'text-anchor', 'dominant-baseline', 'paint-order', 'mix-blend-mode', 'filter', 'clip-path'];
  function inline(src, dst){
    if (src.nodeType !== 1) return; const cs = getComputedStyle(src); let s = '';
    for (const p of PROPS){ const v = cs.getPropertyValue(p); if (v !== '') s += p + ':' + v + ';'; }
    dst.setAttribute('style', s + 'animation:none;transition:none;');
    for (let i = 0; i < src.children.length; i++) inline(src.children[i], dst.children[i]);
  }
  const loadImg = url => new Promise((ok, no) => { const im = new Image(); im.onload = () => ok(im); im.onerror = () => no(new Error('picture did not load')); im.src = url; });
  // the chart drawn off screen at its slide size, then made a picture: as SVG when it is one, through foreignObject otherwise
  async function chartPicture(t, W, H){
    const host = document.createElement('div'); host.className = 'pr-off'; host.style.cssText = `position:fixed;left:-${W + 400}px;top:0;width:${W}px;background:#fff;color:${tone('ink')}`;
    const c = chartOf(t, W, H, false); host.innerHTML = `<div class="pr-chart pr-paper${c.table ? ' pr-table' : ''}">${c.html}</div>`; document.body.appendChild(host);
    try {
      const root = host.firstElementChild, w = Math.ceil(root.scrollWidth), h = Math.ceil(root.scrollHeight);
      const clone = root.cloneNode(true); inline(root, clone);
      const svgs = root.querySelectorAll('svg');
      if (svgs.length === 1 && !root.querySelector('table') && root.textContent.trim() === svgs[0].textContent.trim()){
        const s = svgs[0], sc = s.cloneNode(true); inline(s, sc); const b = s.getBoundingClientRect();
        sc.setAttribute('xmlns', 'http://www.w3.org/2000/svg'); sc.setAttribute('width', Math.round(b.width)); sc.setAttribute('height', Math.round(b.height)); sc.style.position = 'static';
        return {img: await loadImg('data:image/svg+xml;charset=utf-8,' + encodeURIComponent(new XMLSerializer().serializeToString(sc))), w: b.width, h: b.height, alt: c.res && c.res.summary || ''};
      }
      clone.setAttribute('xmlns', 'http://www.w3.org/1999/xhtml');
      const svg = `<svg xmlns="http://www.w3.org/2000/svg" width="${w}" height="${h}"><foreignObject x="0" y="0" width="${w}" height="${h}">${new XMLSerializer().serializeToString(clone)}</foreignObject></svg>`;
      return {img: await loadImg('data:image/svg+xml;charset=utf-8,' + encodeURIComponent(svg)), w, h, alt: c.res && c.res.summary || ''};
    } finally { host.remove(); }
  }
  function wrap(g, text, maxW, lines){
    const words = String(text || '').split(/\s+/), out = []; let cur = '';
    for (const w of words){ const t = cur ? cur + ' ' + w : w; if (g.measureText(t).width > maxW && cur){ out.push(cur); cur = w; } else cur = t; }
    if (cur) out.push(cur);
    if (out.length > lines){ const keep = out.slice(0, lines); let last = keep[lines - 1] + '…'; while (g.measureText(last).width > maxW && last.length > 2) last = last.slice(0, -2) + '…'; keep[lines - 1] = last; return keep; }
    return out;
  }
  const FONT = '"Segoe UI", system-ui, -apple-system, Roboto, Helvetica, Arial, sans-serif';
  function text(g, region, s){
    const r = REG[region]; if (!r || !s) return; let size = +r.size; const lines = +r.lines || 1, min = +r.min || size;
    const fit = () => { g.font = `${r.weight || 400} ${size}px ${FONT}`; return wrap(g, s, +r.w, 99).length <= lines; };
    while (!fit() && size > min) size -= 2;  // shrink to fit its lines first (slide.csv min), cut with … only below that
    g.fillStyle = tone(r.tone); g.textBaseline = 'top'; g.textAlign = r.align === 'right' ? 'right' : 'left';
    const x = r.align === 'right' ? +r.x + +r.w : +r.x;
    wrap(g, s, +r.w, lines).forEach((ln, k) => g.fillText(ln, x, +r.y + k * size * 1.25));
  }
  // one slide: paper, title, a rule, the sentence, the chart fitted into its region, footer and count
  async function slideCanvas(s, n, pic){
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
  function save(blob, name){ const a = document.createElement('a'); a.href = URL.createObjectURL(blob); a.download = name; document.body.appendChild(a); a.click(); setTimeout(() => { URL.revokeObjectURL(a.href); a.remove(); }, 4000); }
  const stamp = () => new Date().toISOString().slice(0, 10);
  const fileName = ext => `DERPYBase dashboard ${stamp()}${ext}`;

  // ------------------------------------------------------------ files: a stored zip, PowerPoint parts, a PDF of pages
  const CRC = (() => { const t = new Uint32Array(256); for (let n = 0; n < 256; n++){ let c = n; for (let k = 0; k < 8; k++) c = c & 1 ? 0xEDB88320 ^ (c >>> 1) : c >>> 1; t[n] = c >>> 0; } return t; })();
  function crc32(b){ let c = 0xFFFFFFFF; for (let i = 0; i < b.length; i++) c = CRC[(c ^ b[i]) & 255] ^ (c >>> 8); return (c ^ 0xFFFFFFFF) >>> 0; }
  function zip(files){
    const enc = new TextEncoder(), parts = [], cen = []; let off = 0;
    for (const f of files){
      const nmb = enc.encode(f.name), d = typeof f.data === 'string' ? enc.encode(f.data) : f.data, crc = crc32(d);
      const h = new DataView(new ArrayBuffer(30)); [[0, 0x04034b50, 4], [4, 20, 2], [6, 0x0800, 2], [8, 0, 2], [10, 0, 2], [12, 33, 2], [14, crc, 4], [18, d.length, 4], [22, d.length, 4], [26, nmb.length, 2], [28, 0, 2]].forEach(([o, v, n]) => n === 4 ? h.setUint32(o, v, true) : h.setUint16(o, v, true));
      const c = new DataView(new ArrayBuffer(46)); [[0, 0x02014b50, 4], [4, 20, 2], [6, 20, 2], [8, 0x0800, 2], [10, 0, 2], [12, 0, 2], [14, 33, 2], [16, crc, 4], [20, d.length, 4], [24, d.length, 4], [28, nmb.length, 2], [30, 0, 2], [32, 0, 2], [34, 0, 2], [36, 0, 2], [38, 0, 4], [42, off, 4]].forEach(([o, v, n]) => n === 4 ? c.setUint32(o, v, true) : c.setUint16(o, v, true));
      parts.push(new Uint8Array(h.buffer), nmb, d); cen.push(new Uint8Array(c.buffer), nmb); off += 30 + nmb.length + d.length;
    }
    const cs = cen.reduce((a, b) => a + b.length, 0), e = new DataView(new ArrayBuffer(22));
    e.setUint32(0, 0x06054b50, true); e.setUint16(8, files.length, true); e.setUint16(10, files.length, true); e.setUint32(12, cs, true); e.setUint32(16, off, true);
    return new Blob([...parts, ...cen, new Uint8Array(e.buffer)], {type: 'application/zip'});
  }
  const X = s => String(s == null ? '' : s).replace(/[&<>"']/g, c => ({'&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;'})[c]).replace(/[\u0000-\u0008\u000B\u000C\u000E-\u001F]/g, '');
  const NS = 'xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main" xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships" xmlns:p="http://schemas.openxmlformats.org/presentationml/2006/main"';
  const HEAD = '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>\n';
  const RELS = list => HEAD + '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">' + list.map(([id, type, target]) => `<Relationship Id="${id}" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/${type}" Target="${target}"/>`).join('') + '</Relationships>';
  const GRP = '<p:nvGrpSpPr><p:cNvPr id="1" name=""/><p:cNvGrpSpPr/><p:nvPr/></p:nvGrpSpPr><p:grpSpPr><a:xfrm><a:off x="0" y="0"/><a:ext cx="0" cy="0"/><a:chOff x="0" y="0"/><a:chExt cx="0" cy="0"/></a:xfrm></p:grpSpPr>';
  const EMU = 6350; // 12192000 EMU across 1920 slide pixels
  const xfrm = (x, y, w, h) => `<a:xfrm><a:off x="${Math.round(x * EMU)}" y="${Math.round(y * EMU)}"/><a:ext cx="${Math.round(w * EMU)}" cy="${Math.round(h * EMU)}"/></a:xfrm>`;
  function box(id, region, s){
    const r = REG[region]; if (!r || !s) return '';
    return `<p:sp><p:nvSpPr><p:cNvPr id="${id}" name="${X(region)}"/><p:cNvSpPr txBox="1"/><p:nvPr/></p:nvSpPr><p:spPr>${xfrm(+r.x, +r.y, +r.w, +r.h)}<a:prstGeom prst="rect"><a:avLst/></a:prstGeom><a:noFill/></p:spPr>`
      + `<p:txBody><a:bodyPr wrap="square" lIns="0" tIns="0" rIns="0" bIns="0" anchor="t"><a:normAutofit/></a:bodyPr><a:lstStyle/><a:p><a:pPr algn="${r.align === 'right' ? 'r' : 'l'}"/><a:r><a:rPr lang="en-US" sz="${Math.round(+r.size * 50)}"${+r.weight >= 600 ? ' b="1"' : ''} dirty="0"><a:solidFill><a:srgbClr val="${tone(r.tone).slice(1).toUpperCase()}"/></a:solidFill><a:latin typeface="Segoe UI"/></a:rPr><a:t>${X(s)}</a:t></a:r></a:p></p:txBody></p:sp>`;
  }
  function slideXml(s, n, pic){
    const C = REG.chart, k = Math.min(+C.w / pic.w, +C.h / pic.h, 2), w = pic.w * k, h = pic.h * k, T = REG.title;
    return HEAD + `<p:sld ${NS}><p:cSld><p:spTree>${GRP}`
      + `<p:pic><p:nvPicPr><p:cNvPr id="2" name="Chart" descr="${X(pic.alt || s.sentence)}"/><p:cNvPicPr><a:picLocks noChangeAspect="1"/></p:cNvPicPr><p:nvPr/></p:nvPicPr><p:blipFill><a:blip r:embed="rId2"/><a:stretch><a:fillRect/></a:stretch></p:blipFill><p:spPr>${xfrm(+C.x + (+C.w - w) / 2, +C.y + (+C.h - h) / 2, w, h)}<a:prstGeom prst="rect"><a:avLst/></a:prstGeom></p:spPr></p:pic>`
      + box(3, 'title', s.title) + `<p:sp><p:nvSpPr><p:cNvPr id="4" name="Rule"/><p:cNvSpPr/><p:nvPr/></p:nvSpPr><p:spPr>${xfrm(+T.x, +T.y + +T.h, 96, 6)}<a:prstGeom prst="rect"><a:avLst/></a:prstGeom><a:solidFill><a:srgbClr val="${tone('accent').slice(1).toUpperCase()}"/></a:solidFill><a:ln><a:noFill/></a:ln></p:spPr></p:sp>`
      + box(5, 'sentence', s.sentence) + box(6, 'footer', s.footer) + box(7, 'count', `${s.i + 1} / ${n}`)
      + '</p:spTree></p:cSld><p:clrMapOvr><a:masterClrMapping/></p:clrMapOvr></p:sld>';
  }
  const THEME = HEAD + '<a:theme xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main" name="DERPYBase"><a:themeElements><a:clrScheme name="DERPYBase"><a:dk1><a:srgbClr val="1F1F2E"/></a:dk1><a:lt1><a:srgbClr val="FFFFFF"/></a:lt1><a:dk2><a:srgbClr val="2E2E44"/></a:dk2><a:lt2><a:srgbClr val="F4F4F8"/></a:lt2>'
    + ['4B3FD1', '1A9E77', 'D95F02', '7570B3', 'E7298A', '66A61E'].map((c, i) => `<a:accent${i + 1}><a:srgbClr val="${c}"/></a:accent${i + 1}>`).join('') + '<a:hlink><a:srgbClr val="4B3FD1"/></a:hlink><a:folHlink><a:srgbClr val="7570B3"/></a:folHlink></a:clrScheme>'
    + '<a:fontScheme name="DERPYBase"><a:majorFont><a:latin typeface="Segoe UI"/><a:ea typeface=""/><a:cs typeface=""/></a:majorFont><a:minorFont><a:latin typeface="Segoe UI"/><a:ea typeface=""/><a:cs typeface=""/></a:minorFont></a:fontScheme>'
    + '<a:fmtScheme name="DERPYBase"><a:fillStyleLst>' + '<a:solidFill><a:schemeClr val="phClr"/></a:solidFill>'.repeat(3) + '</a:fillStyleLst><a:lnStyleLst>' + [6350, 12700, 19050].map(w => `<a:ln w="${w}"><a:solidFill><a:schemeClr val="phClr"/></a:solidFill></a:ln>`).join('')
    + '</a:lnStyleLst><a:effectStyleLst>' + '<a:effectStyle><a:effectLst/></a:effectStyle>'.repeat(3) + '</a:effectStyleLst><a:bgFillStyleLst>' + '<a:solidFill><a:schemeClr val="phClr"/></a:solidFill>'.repeat(3) + '</a:bgFillStyleLst></a:fmtScheme></a:themeElements><a:objectDefaults/><a:extraClrSchemeLst/></a:theme>';
  function pptx(slides){ // slides: [{s, png: Uint8Array, pic}]
    const n = slides.length, f = [];
    f.push({name: '[Content_Types].xml', data: HEAD + '<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types"><Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/><Default Extension="xml" ContentType="application/xml"/><Default Extension="png" ContentType="image/png"/>'
      + '<Override PartName="/ppt/presentation.xml" ContentType="application/vnd.openxmlformats-officedocument.presentationml.presentation.main+xml"/><Override PartName="/ppt/slideMasters/slideMaster1.xml" ContentType="application/vnd.openxmlformats-officedocument.presentationml.slideMaster+xml"/>'
      + '<Override PartName="/ppt/slideLayouts/slideLayout1.xml" ContentType="application/vnd.openxmlformats-officedocument.presentationml.slideLayout+xml"/><Override PartName="/ppt/theme/theme1.xml" ContentType="application/vnd.openxmlformats-officedocument.theme+xml"/>'
      + slides.map((x, i) => `<Override PartName="/ppt/slides/slide${i + 1}.xml" ContentType="application/vnd.openxmlformats-officedocument.presentationml.slide+xml"/>`).join('')
      + '<Override PartName="/docProps/core.xml" ContentType="application/vnd.openxmlformats-package.core-properties+xml"/><Override PartName="/docProps/app.xml" ContentType="application/vnd.openxmlformats-officedocument.extended-properties+xml"/></Types>'});
    f.push({name: '_rels/.rels', data: HEAD + '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships"><Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/officeDocument" Target="ppt/presentation.xml"/><Relationship Id="rId2" Type="http://schemas.openxmlformats.org/package/2006/relationships/metadata/core-properties" Target="docProps/core.xml"/><Relationship Id="rId3" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/extended-properties" Target="docProps/app.xml"/></Relationships>'});
    f.push({name: 'docProps/core.xml', data: HEAD + `<cp:coreProperties xmlns:cp="http://schemas.openxmlformats.org/package/2006/metadata/core-properties" xmlns:dc="http://purl.org/dc/elements/1.1/" xmlns:dcterms="http://purl.org/dc/terms/" xmlns:xsi="http://www.w3.org/2001/XMLSchema-instance"><dc:title>DERPYBase dashboard</dc:title><dc:creator>DERPYBase Studio</dc:creator><dcterms:created xsi:type="dcterms:W3CDTF">${new Date().toISOString().slice(0, 19)}Z</dcterms:created></cp:coreProperties>`});
    f.push({name: 'docProps/app.xml', data: HEAD + `<Properties xmlns="http://schemas.openxmlformats.org/officeDocument/2006/extended-properties"><Application>DERPYBase Studio</Application><Slides>${n}</Slides></Properties>`});
    f.push({name: 'ppt/presentation.xml', data: HEAD + `<p:presentation ${NS} saveSubsetFonts="1"><p:sldMasterIdLst><p:sldMasterId id="2147483648" r:id="rId1"/></p:sldMasterIdLst><p:sldIdLst>${slides.map((x, i) => `<p:sldId id="${256 + i}" r:id="rId${i + 3}"/>`).join('')}</p:sldIdLst><p:sldSz cx="12192000" cy="6858000"/><p:notesSz cx="6858000" cy="9144000"/></p:presentation>`});
    f.push({name: 'ppt/_rels/presentation.xml.rels', data: RELS([['rId1', 'slideMaster', 'slideMasters/slideMaster1.xml'], ['rId2', 'theme', 'theme/theme1.xml'], ...slides.map((x, i) => [`rId${i + 3}`, 'slide', `slides/slide${i + 1}.xml`])])});
    f.push({name: 'ppt/slideMasters/slideMaster1.xml', data: HEAD + `<p:sldMaster ${NS}><p:cSld><p:bg><p:bgRef idx="1001"><a:schemeClr val="bg1"/></p:bgRef></p:bg><p:spTree>${GRP}</p:spTree></p:cSld><p:clrMap bg1="lt1" tx1="dk1" bg2="lt2" tx2="dk2" accent1="accent1" accent2="accent2" accent3="accent3" accent4="accent4" accent5="accent5" accent6="accent6" hlink="hlink" folHlink="folHlink"/><p:sldLayoutIdLst><p:sldLayoutId id="2147483649" r:id="rId1"/></p:sldLayoutIdLst><p:txStyles><p:titleStyle><a:lvl1pPr><a:defRPr sz="3200"/></a:lvl1pPr></p:titleStyle><p:bodyStyle><a:lvl1pPr><a:defRPr sz="1800"/></a:lvl1pPr></p:bodyStyle><p:otherStyle><a:lvl1pPr><a:defRPr sz="1800"/></a:lvl1pPr></p:otherStyle></p:txStyles></p:sldMaster>`});
    f.push({name: 'ppt/slideMasters/_rels/slideMaster1.xml.rels', data: RELS([['rId1', 'slideLayout', '../slideLayouts/slideLayout1.xml'], ['rId2', 'theme', '../theme/theme1.xml']])});
    f.push({name: 'ppt/slideLayouts/slideLayout1.xml', data: HEAD + `<p:sldLayout ${NS} type="blank" preserve="1"><p:cSld name="Blank"><p:spTree>${GRP}</p:spTree></p:cSld><p:clrMapOvr><a:masterClrMapping/></p:clrMapOvr></p:sldLayout>`});
    f.push({name: 'ppt/slideLayouts/_rels/slideLayout1.xml.rels', data: RELS([['rId1', 'slideMaster', '../slideMasters/slideMaster1.xml']])});
    f.push({name: 'ppt/theme/theme1.xml', data: THEME});
    slides.forEach((x, i) => {
      f.push({name: `ppt/slides/slide${i + 1}.xml`, data: slideXml(x.s, n, x.pic)});
      f.push({name: `ppt/slides/_rels/slide${i + 1}.xml.rels`, data: RELS([['rId1', 'slideLayout', '../slideLayouts/slideLayout1.xml'], ['rId2', 'image', `../media/image${i + 1}.png`]])});
      f.push({name: `ppt/media/image${i + 1}.png`, data: x.png});
    });
    return new Blob([zip(f)], {type: 'application/vnd.openxmlformats-officedocument.presentationml.presentation'});
  }
  function pdf(pages, title){ // pages: [{jpg: Uint8Array, w, h}], each drawn on a 960 by 540 pt landscape page
    const enc = new TextEncoder(), parts = [], offs = []; let len = 0;
    const put = x => { const b = typeof x === 'string' ? enc.encode(x) : x; parts.push(b); len += b.length; };
    const obj = (n, body) => { offs[n] = len; put(`${n} 0 obj\n`); body(); put('\nendobj\n'); };
    const n = pages.length, kids = pages.map((p, i) => `${4 + i * 3} 0 R`).join(' ');
    const hex = s => '<FEFF' + [...String(s)].map(ch => { const c = ch.codePointAt(0); return c > 0xFFFF ? [0xD800 + ((c - 0x10000) >> 10), 0xDC00 + ((c - 0x10000) & 1023)].map(u => u.toString(16).padStart(4, '0')).join('') : c.toString(16).padStart(4, '0'); }).join('').toUpperCase() + '>';
    put('%PDF-1.4\n%\xE2\xE3\xCF\xD3\n');
    obj(1, () => put('<< /Type /Catalog /Pages 2 0 R >>'));
    obj(2, () => put(`<< /Type /Pages /Kids [${kids}] /Count ${n} >>`));
    obj(3, () => put(`<< /Title ${hex(title)} /Producer (DERPYBase Studio) /Creator (DERPYBase Studio) >>`));
    pages.forEach((p, i) => { const o = 4 + i * 3, cs = `q 960 0 0 540 0 0 cm /Im0 Do Q`;
      obj(o, () => put(`<< /Type /Page /Parent 2 0 R /MediaBox [0 0 960 540] /Resources << /XObject << /Im0 ${o + 2} 0 R >> >> /Contents ${o + 1} 0 R >>`));
      obj(o + 1, () => put(`<< /Length ${cs.length} >>\nstream\n${cs}\nendstream`));
      obj(o + 2, () => { put(`<< /Type /XObject /Subtype /Image /Width ${p.w} /Height ${p.h} /ColorSpace /DeviceRGB /BitsPerComponent 8 /Filter /DCTDecode /Length ${p.jpg.length} >>\nstream\n`); put(p.jpg); put('\nendstream'); }); });
    const total = 3 + n * 3, xref = len;
    put(`xref\n0 ${total + 1}\n0000000000 65535 f \n` + Array.from({length: total}, (_, i) => String(offs[i + 1]).padStart(10, '0') + ' 00000 n \n').join(''));
    put(`trailer\n<< /Size ${total + 1} /Root 1 0 R /Info 3 0 R >>\nstartxref\n${xref}\n%%EOF\n`);
    return new Blob(parts, {type: 'application/pdf'});
  }

  // ------------------------------------------------------------ print: one tile per landscape page, as vectors
  function buildPrint(){
    let p = document.getElementById('prprint'); if (!p){ p = document.createElement('div'); p.id = 'prprint'; p.setAttribute('aria-hidden', 'true'); document.body.appendChild(p); }
    const d = deck();
    p.innerHTML = d.map(s => { const z = zoom('print'), c = chartOf(s.t, Math.round(1540 / z), Math.round(590 / z), false);
      return `<section class="prp"><h1>${E(s.title)}</h1><p class="prp-sent">${E(s.sentence)}</p><div class="pr-chart pr-paper${c.table ? ' pr-table' : ''}">${c.html}</div><div class="prp-foot"><span>${E(s.footer)}</span><b>${s.i + 1} / ${d.length}</b></div></section>`; }).join('');
    return d.length;
  }
  addEventListener('beforeprint', () => { if (state.tab === 'dash' || P.on) { if (buildPrint()) document.body.classList.add('pr-printing'); } });
  addEventListener('afterprint', () => { document.body.classList.remove('pr-printing'); const p = document.getElementById('prprint'); if (p) p.innerHTML = ''; });

  // ------------------------------------------------------------ export: the same sequence, to a file
  let busy = false;
  async function exportAs(id){
    const x = EXPORTS[id]; if (!x) return;
    if (!state.dash.length){ toast('Nothing on the dashboard to export yet.'); play('refuse'); return; }
    if (x.builder === 'print'){ play('tap'); setTimeout(() => window.print(), 30); return; }
    if (busy){ toast('An export is already running.'); return; }
    busy = true; const all = deck(), one = /^(png|copy)$/.test(x.builder), list = one ? [all[P.on ? P.i : 0]] : all;
    const chip = progress(x.label); play('start');
    try {
      const out = [];
      for (let k = 0; k < list.length; k++){ chip.step(k, list.length, list[k].title); const s = list[k], C = REG.chart, pic = await chartPicture(s.t, Math.round(+C.w / (+C.zoom || 1)), Math.round(+C.h / (+C.zoom || 1)));
        const cv = await slideCanvas(s, all.length, pic), r = {s, pic, cv};
        if (x.builder === 'pptx'){ const cc = document.createElement('canvas'); cc.width = Math.round(pic.w * 2); cc.height = Math.round(pic.h * 2); const g = cc.getContext('2d'); g.fillStyle = '#fff'; g.fillRect(0, 0, cc.width, cc.height); g.drawImage(pic.img, 0, 0, cc.width, cc.height); r.png = await bytes(await blobOf(cc, 'image/png')); }
        out.push(r); await new Promise(f => setTimeout(f, 0)); }
      let blob, name;
      if (x.builder === 'pptx'){ blob = pptx(out); name = fileName('.pptx'); }
      else if (x.builder === 'pdf'){ const pages = []; for (const r of out) pages.push({jpg: await bytes(await blobOf(r.cv, 'image/jpeg', .92)), w: SW, h: SH}); blob = pdf(pages, 'DERPYBase dashboard ' + stamp()); name = fileName('.pdf'); }
      else if (x.builder === 'pngzip'){ const f = []; for (const r of out) f.push({name: `${String(r.s.i + 1).padStart(2, '0')} ${r.s.title.replace(/[\\/:*?"<>|]+/g, '-').slice(0, 80)}.png`, data: await bytes(await blobOf(r.cv, 'image/png'))}); blob = zip(f); name = fileName(' images.zip'); }
      else if (x.builder === 'png'){ blob = await blobOf(out[0].cv, 'image/png'); name = fileName(` tile ${out[0].s.i + 1}.png`); }
      else if (x.builder === 'copy'){ blob = await blobOf(out[0].cv, 'image/png');
        try { await navigator.clipboard.write([new ClipboardItem({'image/png': blob})]); chip.done('Copied. Paste it into a deck, chat or email.'); play('done'); window.__presentLast = {id, size: blob.size, type: blob.type}; return; }
        catch (e){ name = fileName(` tile ${out[0].s.i + 1}.png`); toast('This browser would not let the page copy a picture, so it is downloading instead.'); } }
      window.__presentLast = {id, name, size: blob.size, type: blob.type, slides: out.length, blob};
      save(blob, name); chip.done(`${x.label}: ${out.length} ${out.length === 1 ? 'slide' : 'slides'} saved as “${name}”.`); play('done');
    } catch (e){ chip.fail(e); play('refuse'); window.__presentLast = {id, error: String(e && e.message || e)}; }
    finally { busy = false; }
  }
  function progress(label){
    const c = document.createElement('div'); c.className = 'pr-chip'; c.setAttribute('role', 'status'); c.innerHTML = `<b>${E(label)}</b><span></span><i><u></u></i>`; document.body.appendChild(c);
    const t = c.querySelector('span'), u = c.querySelector('u'), end = ms => setTimeout(() => c.remove(), ms);
    return {step(k, n, title){ t.textContent = `Drawing ${k + 1} of ${n}: ${title}`; u.style.width = Math.round(100 * k / n) + '%'; },
      done(msg){ t.textContent = msg; u.style.width = '100%'; c.classList.add('ok'); say(msg); end(3600); },
      fail(e){ t.textContent = 'Export stopped: ' + (e && e.message || e) + '. Print (Ctrl P) still works.'; c.classList.add('bad'); say(t.textContent); end(7000); }};
  }

  // ------------------------------------------------------------ the dashboard: buttons, ⛶ on tiles, new tiles arrive in view
  const arriving = new Set();
  function dashHead(){
    const h = document.querySelector('#v-dash .dashhead'); if (!h || h.querySelector('.pr-head')) return;
    const g = document.createElement('div'); g.className = 'pr-head';
    g.innerHTML = `<button class="btn pr-go" data-prdo="present" title="One tile at a time, full screen, with its sentence (P)">▶ Present</button><button class="btn" data-prdo="front" title="The dashboard as a newspaper front page: a headline per tile, printable on one page">📰 Front page</button><span class="pr-exp"><button class="btn" data-prdo="menu" aria-haspopup="menu" aria-expanded="false" title="Slides, PDF, images or print">⇩ Export</button><span class="pr-menu" role="menu" hidden></span></span>`;
    h.appendChild(g);
    g.addEventListener('click', e => { const b = e.target.closest('[data-prdo]'), m = g.querySelector('.pr-menu');
      if (b && b.dataset.prdo === 'present') open('present', 0);
      if (b && b.dataset.prdo === 'front' && window.FRONT) FRONT.open();
      if (b && b.dataset.prdo === 'menu'){ const on = m.hidden; m.hidden = !on; b.setAttribute('aria-expanded', String(on)); if (on){ m.innerHTML = (R.exports || []).filter(x => x.builder !== 'copy' && x.builder !== 'png').map(x => `<button role="menuitem" data-prexp="${x.id}" title="${E(x.what)}">${E(x.label)}<small>${E(x.ext || '')}</small></button>`).join(''); m.querySelector('button').focus(); play('open'); } }
      const x = e.target.closest('[data-prexp]'); if (x){ m.hidden = true; g.querySelector('[data-prdo="menu"]').setAttribute('aria-expanded', 'false'); exportAs(x.dataset.prexp); } });
    g.addEventListener('keydown', e => { const m = g.querySelector('.pr-menu'); if (m.hidden) return; const items = [...m.querySelectorAll('button')], k = items.indexOf(document.activeElement);
      if (e.key === 'Escape'){ e.preventDefault(); e.stopPropagation(); m.hidden = true; g.querySelector('[data-prdo="menu"]').focus(); }
      else if (e.key === 'ArrowDown' || e.key === 'ArrowUp'){ e.preventDefault(); items[(k + (e.key === 'ArrowDown' ? 1 : -1) + items.length) % items.length].focus(); } });
    document.addEventListener('pointerdown', e => { if (!e.target.closest('.pr-head')){ const m = g.querySelector('.pr-menu'); if (!m.hidden){ m.hidden = true; g.querySelector('[data-prdo="menu"]').setAttribute('aria-expanded', 'false'); } } });
  }
  function tileButtons(){
    document.querySelectorAll('#tiles .tile').forEach(t => { const tb = t.querySelector('.tb'), i = +t.dataset.ti; if (!tb || tb.querySelector('[data-prbig]')) return;
      const b = document.createElement('button'); b.dataset.prbig = i; b.textContent = '⛶'; b.title = 'Make it big: this chart full screen, for a projector (Esc comes back)'; b.setAttribute('aria-label', 'Make it big: ' + (state.dash[i] || {}).title);
      tb.insertBefore(b, tb.firstChild); const h = t.querySelector('h5'); if (h){ h.title = 'Double-click to make it big'; } });
  }
  document.addEventListener('click', e => { const b = e.target.closest('#tiles [data-prbig]'); if (b){ e.stopPropagation(); open('spotlight', +b.dataset.prbig); } }, true);
  document.addEventListener('dblclick', e => { const h = e.target.closest('#tiles .tile h5'); if (h){ const t = h.closest('.tile'); open('spotlight', +t.dataset.ti); } });
  function arrive(){
    if (state.tab !== 'dash' || !arriving.size) return;
    const els = [...document.querySelectorAll('#tiles .tile')].filter(t => arriving.has((state.dash[+t.dataset.ti] || {}).id));
    if (!els.length) return; arriving.clear();
    const last = els[els.length - 1], r = last.getBoundingClientRect(), off = r.top > innerHeight - 120 || r.bottom < 60;
    if (off) last.scrollIntoView({block: 'center', behavior: calm() ? 'auto' : 'smooth'});
    els.forEach(t => { t.classList.remove('pr-arrive'); void t.offsetWidth; t.classList.add('pr-arrive'); const tag = document.createElement('span'); tag.className = 'pr-newtag'; tag.textContent = 'New'; const h = t.querySelector('h5'); if (h) h.insertBefore(tag, h.firstChild); else t.appendChild(tag); setTimeout(() => { t.classList.remove('pr-arrive'); tag.remove(); }, 6000); });
    play('drop'); say(`${els.length === 1 ? 'A new tile arrived' : els.length + ' new tiles arrived'} on the dashboard${off ? ', scrolled into view' : ''}: ${els.map(t => (state.dash[+t.dataset.ti] || {}).title).join('; ')}.`);
  }
  if (typeof renderDash === 'function'){
    const was = renderDash;
    renderDash = function(){ state.dash.forEach(t => { if (t.fresh) arriving.add(t.id); }); const r = was.apply(this, arguments); dashHead(); tileButtons(); setTimeout(arrive, 60); return r; };
  }
  if (typeof switchTab === 'function'){ const was = switchTab; switchTab = function(t){ const r = was.apply(this, arguments); if (t === 'dash') setTimeout(arrive, 120); return r; }; }

  // ------------------------------------------------------------ Ctrl K: the actions, from present/actions.csv
  const RUN = {present: () => open('present', 0), front: () => window.FRONT && FRONT.open(), story: () => open('story', 0), spotlight: i => open('spotlight', i),
    replay: i => { if (typeof switchTab === 'function') switchTab('dash'); setTimeout(() => { const b = document.querySelector(`[data-treplay="${i}"]`); if (b) b.click(); }, 80); }};
  function actions(){
    const out = [];
    for (const a of (R.actions || [])){
      const run = a.run.startsWith('export:') ? () => exportAs(a.run.slice(7)) : RUN[a.run]; if (!run) continue;
      if (a.per === 'tile') state.dash.forEach((t, i) => { if (a.run === 'replay' && !t.steps) return; out.push({k: a.k, t: a.t.replace('{title}', t.title), d: a.d, w: a.w, run: () => { if (state.tab !== 'dash' && typeof switchTab === 'function') switchTab('dash'); run(i); }}); });
      else if (state.dash.length) out.push({k: a.k, t: a.t, d: a.d, w: a.w, run: () => { if (state.tab !== 'dash' && typeof switchTab === 'function') switchTab('dash'); run(); }});
    }
    return out;
  }
  if (typeof commands === 'function'){ const was = commands; commands = function(){ return [...actions(), ...was.apply(this, arguments)]; }; }

  window.PRESENT = {open, close, go, exportAs, deck, takeaway, headline, slideOf, chartOf, actions, zip, pdf, pptx, crc32, state: P, rows: R, buildPrint};
  if (document.getElementById('tiles') && state.dash && state.dash.length){ dashHead(); tileButtons(); }
})();
