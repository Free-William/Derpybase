// SPDX-License-Identifier: Apache-2.0
// DotFlow: a reusable viz type for "many individuals moving between places over time".
// One dot per item. Items carry a path ([[zone, t_enter], ...]), static attributes and time series
// (step series such as a status, linear series such as cost so far). Zones sit on an abstract map: not
// geography, just where things collect. The clock can be stretched (log time) so minutes and weeks share one loop.
// The engine knows nothing about healthcare: the dataset's config names zones, fields, colours and cards.
//
//   const ctl = DotFlow.mount(element, config)   // ctl: play(), pause(), seek(u), set({color, size, focus}), hover(id), state
//
// Draws to one canvas (dots, links, zones, labels) plus a little HTML for controls and cards. No dependencies.
(function (root) {
  'use strict';
  const TAU = Math.PI * 2, GOLD = Math.PI * (3 - Math.sqrt(5));
  const css = `
.dfv{--dfv-ink:#1c1c21;--dfv-ink2:#45454d;--dfv-muted:#76767f;--dfv-line:#e4e2dc;--dfv-bg:#f6f5f2;--dfv-panel:#fff;--dfv-acc:#4b3fd1;
  font:13px/1.4 Inter,ui-sans-serif,system-ui,-apple-system,"Segoe UI",Roboto,sans-serif;color:var(--dfv-ink);display:grid;grid-template-columns:1fr 300px;gap:12px;padding:12px 14px 18px;background:var(--dfv-bg);box-sizing:border-box}
.dfv *{box-sizing:border-box}
.dfv button{font:inherit;cursor:pointer}
.dfv .dfv-main{min-width:0;display:flex;flex-direction:column;gap:8px}
.dfv .dfv-head{display:flex;align-items:flex-end;gap:12px;flex-wrap:wrap}
.dfv .dfv-title{font-size:19px;font-weight:700;letter-spacing:-.2px}
.dfv .dfv-sub{color:var(--dfv-muted);font-size:12.5px}
.dfv .dfv-syn{background:#fff3cf;color:#6a4b00;border:1px solid #f0d58a;border-radius:5px;font-size:10.5px;font-weight:700;padding:1px 6px;letter-spacing:.3px}
.dfv .dfv-kpis{display:flex;gap:8px;flex-wrap:wrap;flex:1;min-width:0}.dfv .dfv-kpi{flex:1 1 0}
.dfv .dfv-kpi{background:var(--dfv-panel);border:1px solid var(--dfv-line);border-radius:10px;padding:6px 10px;min-width:92px;text-align:left;color:inherit}
.dfv .dfv-kpi b{display:block;font-size:18px;font-variant-numeric:tabular-nums;line-height:1.15}
.dfv .dfv-kpi span{font-size:11px;color:var(--dfv-muted)}
.dfv .dfv-kpi.click{cursor:pointer}.dfv .dfv-kpi.click:hover{border-color:#c9c6f2}
.dfv .dfv-kpi.on{border-color:var(--dfv-acc);box-shadow:0 0 0 2px #e3e0ff}
.dfv .dfv-stage{position:relative;background:var(--dfv-panel);border:1px solid var(--dfv-line);border-radius:14px;overflow:hidden;touch-action:pan-y}
.dfv canvas{display:block;width:100%;max-width:100%}
.dfv{min-width:0;max-width:100%}
.dfv .dfv-row{display:flex;gap:10px;align-items:flex-end}.dfv .dfv-clock{margin-left:auto;text-align:right;min-width:150px;max-width:205px;flex:none}
.dfv .dfv-clock b{display:block;font-size:26px;font-weight:700;letter-spacing:-.5px;font-variant-numeric:tabular-nums}
.dfv .dfv-clock span{font-size:11px;color:var(--dfv-muted)}
.dfv .dfv-time{position:relative;background:var(--dfv-panel);border:1px solid var(--dfv-line);border-radius:12px;padding:6px 10px 4px 46px;user-select:none}
.dfv .dfv-time canvas{cursor:ew-resize}
.dfv .dfv-play{position:absolute;left:8px;top:50%;transform:translateY(-50%);width:30px;height:30px;border-radius:50%;border:0;background:var(--dfv-ink);color:#fff;font-size:12px;display:grid;place-items:center}
.dfv .dfv-side{display:flex;flex-direction:column;gap:10px;min-width:0}
.dfv .dfv-card{background:var(--dfv-panel);border:1px solid var(--dfv-line);border-radius:12px;padding:10px 11px}
.dfv .dfv-card h4{margin:0 0 6px;font-size:11px;letter-spacing:.5px;text-transform:uppercase;color:var(--dfv-muted);font-weight:700}
.dfv .dfv-opts{display:flex;flex-wrap:wrap;gap:4px}
.dfv .dfv-opt{border:1px solid var(--dfv-line);background:#fafaf8;border-radius:7px;padding:3px 8px 3px 5px;font-size:12px;display:inline-flex;align-items:center;gap:5px;color:var(--dfv-ink2)}
.dfv .dfv-opt i{width:4px;height:14px;border-radius:2px;display:inline-flex;flex-direction:column;overflow:hidden}
.dfv .dfv-opt i em{flex:1}
.dfv .dfv-opt.on{background:var(--dfv-ink);color:#fff;border-color:var(--dfv-ink)}
.dfv .dfv-lg{display:flex;flex-direction:column;gap:2px;margin-top:8px}
.dfv .dfv-lgi{display:flex;align-items:center;gap:7px;font-size:12px;padding:2px 4px;border-radius:6px;cursor:pointer;border:0;background:none;text-align:left;color:inherit}
.dfv .dfv-lgi:hover{background:#f3f2ee}
.dfv .dfv-lgi.off{opacity:.35}
.dfv .dfv-lgi s{width:10px;height:10px;border-radius:50%;flex:none;text-decoration:none}
.dfv .dfv-lgi u{margin-left:auto;text-decoration:none;color:var(--dfv-muted);font-variant-numeric:tabular-nums;font-size:11px}
.dfv .dfv-ramp{height:8px;border-radius:4px;margin:8px 0 2px}
.dfv .dfv-rampl{display:flex;justify-content:space-between;font-size:11px;color:var(--dfv-muted)}
.dfv .dfv-note{font-size:11px;color:var(--dfv-muted);margin-top:6px}
.dfv-tip{position:fixed;z-index:400;width:330px;background:#fff;border:1px solid #e4e2dc;border-radius:12px;box-shadow:0 18px 50px rgba(20,20,40,.22);padding:11px 12px;font:12px/1.4 Inter,ui-sans-serif,system-ui,sans-serif;color:#1c1c21;pointer-events:none;display:none}
.dfv .dfv-pick{margin-left:auto;display:flex;gap:8px;flex-wrap:wrap;justify-content:flex-end}
.dfv .dfv-lay{display:inline-flex;background:#ecebe6;border-radius:9px;padding:2px;gap:2px}
.dfv .dfv-lay button{border:0;background:none;border-radius:7px;padding:4px 10px;font-size:12px;color:var(--dfv-ink2)}
.dfv .dfv-lay button.on{background:#fff;color:var(--dfv-ink);box-shadow:0 1px 3px rgba(0,0,0,.12);font-weight:600}
.dfv .dfv-q{width:100%;margin-top:8px;border:1px solid var(--dfv-line);border-radius:8px;padding:5px 8px;font:inherit;font-size:12.5px;background:#fafaf8;color:var(--dfv-ink)}
.dfv .dfv-q:focus{outline:2px solid #c9c6f2;border-color:var(--dfv-acc);background:#fff}
.dfv .dfv-qn{font-size:11px;color:var(--dfv-muted);margin-top:3px;min-height:15px}
.dfv .dfv-fin{position:absolute;right:12px;top:50%;transform:translateY(-50%);width:390px;max-width:calc(100% - 24px);max-height:calc(100% - 16px);overflow:auto;background:rgba(255,255,255,.97);border:1px solid var(--dfv-line);border-radius:14px;box-shadow:0 18px 50px rgba(20,20,40,.18);padding:12px 14px;opacity:0;pointer-events:none;transition:opacity .5s}
.dfv .dfv-fin.on{opacity:1;pointer-events:auto}
.dfv .dfv-fin.off{transition:none}
.dfv .dfv-fin .dfv-x{position:absolute;right:8px;top:6px;border:0;background:none;font-size:16px;color:var(--dfv-muted);line-height:1}
.dfv.dfv-thin .dfv-fin{top:8px;bottom:8px;transform:none;left:8px;right:8px;width:auto;max-width:none;overflow:auto}
.dfv .dfv-lab{font-size:10.5px;color:var(--dfv-muted);align-self:center;margin-right:-4px}
.dfv-tip.on{display:block}
.dfv-tip.pin{pointer-events:auto}
.dfv-tip h5{margin:0 0 2px;font-size:14px;display:flex;align-items:center;gap:6px}
.dfv-tip .dfv-chip{font-size:10.5px;border-radius:9px;padding:0 7px;line-height:17px;color:#fff;font-weight:600}
.dfv-tip .dfv-r{display:flex;gap:7px;padding:2px 0;align-items:baseline}
.dfv-tip .dfv-r i{width:3px;align-self:stretch;border-radius:2px;flex:none}
.dfv-tip .dfv-r span{color:#76767f;min-width:108px;flex:none}
.dfv-tip .dfv-r b{font-weight:600}
.dfv-tip .dfv-mix{display:flex;height:9px;border-radius:5px;overflow:hidden;margin:3px 0 6px;background:#eee}
.dfv-tip .dfv-mixl{display:flex;flex-wrap:wrap;gap:2px 9px;font-size:11px;color:#45454d}
.dfv-tip .dfv-mixl s{display:inline-block;width:8px;height:8px;border-radius:50%;margin-right:3px;text-decoration:none}
.dfv-tip .dfv-small{font-size:11px;color:#76767f}
.dfv.dfv-narrow{grid-template-columns:1fr}.dfv.dfv-narrow .dfv-side{display:grid;grid-template-columns:repeat(auto-fill,minmax(270px,1fr));align-items:start}
@media (max-width:820px){.dfv-tip.on{left:2vw!important;right:2vw;top:auto!important;bottom:8px;width:auto;max-height:44vh;overflow:auto;pointer-events:auto}.dfv{grid-template-columns:1fr;padding:8px}.dfv .dfv-row{flex-direction:column-reverse;align-items:stretch}.dfv .dfv-clock{text-align:left}.dfv .dfv-clock b{font-size:19px}.dfv .dfv-kpi{min-width:0;flex:1 1 30%;padding:5px 7px}.dfv .dfv-kpi b{font-size:15px}.dfv-tip{width:min(330px,94vw)}.dfv .dfv-lay button{min-height:34px}}
`;
  function injectCSS() { if (document.getElementById('dfv-css')) return; const s = document.createElement('style'); s.id = 'dfv-css'; s.textContent = css; document.head.appendChild(s); }
  const esc = s => String(s == null ? '' : s).replace(/[&<>"']/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' })[c]);
  const clamp = (x, a, b) => Math.max(a, Math.min(b, x));
  const ease = x => x < .5 ? 2 * x * x : 1 - Math.pow(-2 * x + 2, 2) / 2;

  // ---------------------------------------------------------------- time series helpers
  function stepAt(s, t) { let v = s.length ? s[0][1] : null; for (let i = 0; i < s.length && s[i][0] <= t; i++) v = s[i][1]; return v; }
  function linAt(s, t) {
    if (!s.length) return 0; if (t <= s[0][0]) return s[0][1];
    for (let i = 1; i < s.length; i++) if (s[i][0] >= t) { const a = s[i - 1], b = s[i]; return a[1] + (b[1] - a[1]) * (t - a[0]) / Math.max(1e-9, b[0] - a[0]); }
    return s[s.length - 1][1];
  }
  function segAt(path, t) { let k = 0; for (let i = 0; i < path.length && path[i][1] <= t; i++) k = i; return k; }

  // ---------------------------------------------------------------- the clock: log-stretched so minutes and days share one loop
  // With a knee ({t, u}) the log part ends at minute t, placed at clock position u, and the rest runs linearly to the
  // horizon: the long quiet tail (days 10 to 30, say) is squeezed instead of drifting.
  function Clock(c) {
    const tau = c.tau || 30, T = c.horizon, pre = c.pre || 0.03, pm = c.preMinutes || 60, k = c.knee;
    const ku = k ? k.u : 1, kt = k ? k.t : T, L = Math.log(1 + kt / tau) / ku;
    return {
      pre, T, knee: k || null,
      t: u => u <= 0 ? u / pre * pm : u <= ku ? tau * (Math.exp(u * L) - 1) : kt + (u - ku) / (1 - ku) * (T - kt),   // u<0: before the first door
      u: t => t <= 0 ? t / pm * pre : t <= kt ? Math.log(1 + t / tau) / L : ku + (t - kt) / (T - kt) * (1 - ku),
    };
  }

  // ---------------------------------------------------------------- mount
  function mount(el, cfg) {
    injectCSS();
    const D = cfg.data, ALL = D.items, Z0 = cfg.zones, ZI0 = {}; Z0.forEach((z, i) => ZI0[z.id] = i);
    // Clocks. The main clock is aligned: every item's own time starts at its first event, so all items share one clock.
    // An optional wall clock (cfg.wall) puts items back on real time: each item's own time is wall time minus its offset,
    // so daily peaks and valleys show. Everything per item takes the item's own time; desire lines use the shared time.
    const mkBeats = (bs, ck) => (bs || []).map(b => ({ ...b, u0: b.t0 != null ? ck.u(b.t0) : b.u0, u1: b.t1 != null ? ck.u(b.t1) : b.u1 }));
    const MODES = { aligned: { id: 'aligned', label: cfg.clock.label || 'From first contact', cc: cfg.clock, clock: Clock(cfg.clock), offset: null, loopSeconds: cfg.loopSeconds, holdEnd: cfg.holdEnd, finale: cfg.finale, finaleAt: cfg.finaleAt } };
    MODES.aligned.beats = mkBeats(cfg.beats, MODES.aligned.clock);
    if (cfg.wall) {
      const w = cfg.wall, pre = w.pre || 0.02, pm = w.preMinutes || 60, T = w.horizon;
      const ck = { pre, T, knee: null, t: u => u <= 0 ? u / pre * pm : u * T, u: t => t <= 0 ? t / pm * pre : t / T };
      MODES.wall = { id: 'wall', label: w.label || 'Calendar', cc: w, clock: ck, offset: w.offset, loopSeconds: w.loopSeconds, holdEnd: w.holdEnd, finale: w.finale, finaleAt: w.finaleAt, beats: mkBeats(w.beats, ck) };
    }
    let MODE = MODES.aligned, clock = MODE.clock, CC = MODE.cc, BEATS = MODE.beats;
    // Layouts: the base map, plus any the config adds (swim-lanes, say). A layout has its own zones, bands and size, and
    // zoneOf(item, zoneId) says which of its zones a base zone becomes for that item. A layout may carry a `narrow`
    // variant (a portrait map) that is used on its own when the stage is narrow. Data, census and returns stay on base zones.
    const BASE = { id: 'map', label: cfg.layoutLabel || 'Map', zones: Z0, groups: cfg.groups, width: cfg.width || 1000, height: cfg.height || 560, narrow: cfg.narrow, captionAt: cfg.captionAt };
    const LAYOUTS = [BASE].concat(cfg.layouts || []);
    const S = {
      u: -clock.pre, playing: !(root.matchMedia && root.matchMedia('(prefers-reduced-motion: reduce)').matches), speed: 1, color: cfg.defaults.color, size: cfg.defaults.size, focus: 'all', hidden: new Set(),
      hover: null, pin: null, hoverZone: null, last: performance.now(), scale: 1, layout: cfg.defaults.layout || 'map', narrow: null,
      query: '', qset: null, finOff: false, clockMode: 'aligned',
    };
    // per-item render state
    // Which items a clock shows: cfg.inMode(item, clockId) (say, background items only on a calendar). `items` is always the
    // shown set, and it is what the config sees as api.items; R keeps every item so dots can glide in and out.
    const inMode = cfg.inMode || (() => true);
    ALL.forEach(it => it._off = 0);
    let items = ALL.filter(it => inMode(it, 'aligned'));
    const R = ALL.map((it, i) => ({ it, i, off: 0, x: 0, y: 0, z: -1, from: null, fu: 0, r: 2.5, col: '#999', seen: false, k: 0, lz: null, out: !inMode(it, 'aligned') }));
    let RS = R.filter(r => !r.out);
    let L = null, Z = [], ZI = {}, W0 = 1000, H0 = 560, TR = [], morph = 0, drawn = false;
    function applyLayout(animate) {
      let base = LAYOUTS.find(l => l.id === S.layout) || BASE;
      if (S.narrow && base.wideOnly) { base = BASE; S.layout = BASE.id; }
      L = S.narrow && base.narrow ? { ...base.narrow, id: base.id, label: base.label, key: base.id + ':narrow' } : { ...base, key: base.id };
      const old = {}; Z.forEach(z => old[z.id] = z);
      Z = L.zones.map(z => ({ ...z, _extS: old[z.id] && old[z.id]._extS })); ZI = {}; Z.forEach((z, i) => ZI[z.id] = i);
      W0 = L.width || 1000; H0 = L.height || 560;
      const zoneOf = L.zoneOf || ((it, zid) => zid);
      R.forEach(r => { r.lz = r.it.path.map(p => ZI[zoneOf(r.it, p[0])]); r.z = -1; r.from = null; });
      // transitions (for desire lines), precomputed and sorted by time; a move inside one layout zone is not a trip
      TR = [];
      R.forEach((r, n) => r.out || r.it.path.forEach((p, k) => { if (k && r.lz[k - 1] !== r.lz[k]) TR.push({ n, k, t: p[1] + r.off, a: r.lz[k - 1], b: r.lz[k], ret: cfg.isReturn ? cfg.isReturn(r.it, k) : false, first: cfg.isReturn ? cfg.isReturn(r.it, k) && !cfg.isReturn(r.it, k - 1) : false }); }));
      TR.sort((a, b) => a.t - b.t);
      lastU = null; morph = animate ? 40 : 0;
      if (el.firstElementChild) el.firstElementChild.classList.toggle('dfv-thin', L.key.endsWith(':narrow'));
    }
    const isBack = (a, b) => L.flow === 'y' ? b.y < a.y - 1 : b.x < a.x - 1;

    // ---------------- DOM
    el.innerHTML = `<div class="dfv">
      <div class="dfv-main">
        <div class="dfv-head"><div><div class="dfv-title">${esc(cfg.title)} <span class="dfv-syn">SYNTHETIC</span></div><div class="dfv-sub">${esc(cfg.subtitle || '')}</div></div><div class="dfv-pick"><span class="dfv-lab">Clock</span><div class="dfv-lay dfv-clk" role="group" aria-label="Clock"></div><div class="dfv-lay" role="group" aria-label="Layout"></div></div></div>
        <div class="dfv-row"><div class="dfv-kpis"></div><div class="dfv-clock"><b></b><span></span></div></div>
        <div class="dfv-stage"><canvas class="dfv-map"></canvas><div class="dfv-fin" role="dialog" aria-label="End of the clock" hidden></div></div>
        <div class="dfv-time"><button class="dfv-play" title="Play or pause (space)">❚❚</button><canvas class="dfv-tl"></canvas></div>
      </div>
      <div class="dfv-side"></div></div>`;
    const tip = document.createElement('div'); tip.className = 'dfv-tip'; document.body.appendChild(tip);
    const $ = s => el.querySelector(s);
    const cv = $('.dfv-map'), cx = cv.getContext('2d'), tl = $('.dfv-tl'), tx = tl.getContext('2d');
    const stage = $('.dfv-stage');

    // ---------------- side panel: encodings as selectable controls, grouped by semantic layer
    const layerBar = ls => `<i>${(ls || []).map(l => `<em style="background:${cfg.layers[l].col}"></em>`).join('')}</i>`;
    function renderSide() {
      const opt = (kind, m) => `<button class="dfv-opt${S[kind] === m.id ? ' on' : ''}" aria-pressed="${S[kind] === m.id}" data-k="${kind}" data-v="${m.id}" title="${esc(m.why || '')}">${layerBar(m.layers)}${esc(m.label)}</button>`;
      const cm = cfg.colorModes.find(m => m.id === S.color), sm = cfg.sizeModes.find(m => m.id === S.size);
      let legend = '';
      if (cm.cats) {
        const counts = {}; R.forEach(r => { if (r.seen) counts[r.cv] = (counts[r.cv] || 0) + 1; });
        legend = `<div class="dfv-lg">${cm.cats.map(c => `<button class="dfv-lgi${S.hidden.has(c.v) ? ' off' : ''}" data-hide="${esc(c.v)}" aria-pressed="${!S.hidden.has(c.v)}"><s style="background:${c.hollow ? '#fff;border:2.5px solid ' + c.col : c.col}${c.ring ? ';box-shadow:0 0 0 2px ' + c.col + '55' : ''}"></s>${esc(c.label)}<u>${counts[c.v] || 0}</u></button>`).join('')}</div><div class="dfv-note">Click a value to hide or show it. Counts are dots on the map now.</div>`;
      } else if (cm.ramp) legend = `<div class="dfv-ramp" style="background:linear-gradient(90deg,${cm.ramp.join(',')})"></div><div class="dfv-rampl"><span>${esc(cm.rampLabels[0])}</span><span>${esc(cm.rampLabels[1])}</span></div>`;
      const sizeNote = sm.note ? `<div class="dfv-note">${esc(sm.note)}</div>` : '';
      const groups = {}; cfg.colorModes.forEach(m => (groups[m.group] = groups[m.group] || []).push(m));
      $('.dfv-side').innerHTML = `
        <div class="dfv-card"><h4>Colour by</h4>${Object.entries(groups).map(([g, ms]) => `<div style="font-size:11px;color:var(--dfv-muted);margin:6px 0 3px">${esc(g)}</div><div class="dfv-opts">${ms.map(m => opt('color', m)).join('')}</div>`).join('')}${legend}</div>
        <div class="dfv-card"><h4>Size by</h4><div class="dfv-opts">${cfg.sizeModes.map(m => opt('size', m)).join('')}</div>${sizeNote}</div>
        <div class="dfv-card"><h4>Show</h4><div class="dfv-opts">${cfg.focusModes.map(m => `<button class="dfv-opt${S.focus === m.id ? ' on' : ''}" data-k="focus" data-v="${m.id}" title="${esc(m.why || '')}">${esc(m.label)}</button>`).join('')}</div>
          <input class="dfv-q" type="search" placeholder="${esc(cfg.searchHint || 'Find')}" value="${esc(S.query)}" aria-label="${esc(cfg.searchHint || 'Find')}"><div class="dfv-qn" aria-live="polite">${qnText()}</div></div>
        ${cfg.sidePanel ? cfg.sidePanel(api) : ''}
        <div class="dfv-card dfv-small" style="font-size:11px;color:var(--dfv-muted)">${cfg.footnote || ''}<div style="margin-top:6px">${Object.values(cfg.layers).map(l => `<span style="display:inline-flex;align-items:center;gap:4px;margin-right:10px"><i style="width:4px;height:12px;border-radius:2px;background:${l.col};display:inline-block"></i>${esc(l.name)}</span>`).join('')}</div></div>`;
      $('.dfv-side').querySelectorAll('[data-k]').forEach(b => b.onclick = () => set({ [b.dataset.k]: b.dataset.v, touched: true }));
      const q = $('.dfv-q');
      q.oninput = () => { setQuery(q.value); $('.dfv-qn').innerHTML = qnText(); };
      q.onkeydown = e => {
        if (e.key === 'Enter' && S.qset && S.qset.size) { const i = [...S.qset].find(i => !R[i].dim); if (i != null) { S.pin = i; tip.classList.add('pin'); } }
        if (e.key === 'Escape') { q.value = ''; setQuery(''); S.pin = null; tip.classList.remove('pin'); $('.dfv-qn').innerHTML = qnText(); }
      };
      $('.dfv-side').querySelectorAll('[data-hide]').forEach(b => b.onclick = () => { const v = b.dataset.hide; S.hidden.has(v) ? S.hidden.delete(v) : S.hidden.add(v); renderSide(); });
      if (cfg.onSide) cfg.onSide(api, $('.dfv-side'));
    }
    function set(o) {
      if (o.color && o.color !== S.color) S.hidden.clear();
      const relayout = o.layout && o.layout !== S.layout, reclock = o.clock && o.clock !== S.clockMode && MODES[o.clock];
      if (reclock) setClock(o.clock);
      delete o.clock;
      if (o.query != null) setQuery(o.query);
      Object.assign(S, o);
      if (relayout || reclock) { applyLayout(true); resize(); renderLayouts(); }
      render(); renderSide(); renderKPIs();
    }
    // switch the shared clock; the clock position carries over, and the dots glide to where they are on the new clock
    // a short note in the caption slot (what just changed)
    function toast(text) { S.toast = { text, until: performance.now() + 2800 }; }
    function setClock(id) {
      MODE = MODES[id]; S.clockMode = id; clock = MODE.clock; CC = MODE.cc; BEATS = MODE.beats;
      ALL.forEach((it, i) => { const r = R[i], out = !inMode(it, id); it._off = MODE.offset ? MODE.offset(it) : 0; r.off = it._off; if (r.out && !out) r.placed = false; r.out = out; r.seen = false; });
      if (S.pin != null && R[S.pin].out) { S.pin = null; tip.classList.remove('pin'); }
      items = ALL.filter(it => inMode(it, id)); RS = R.filter(r => !r.out);
      const T = $('.dfv-title'); if (T) T.firstChild.textContent = (MODE.cc.title || cfg.title) + ' ';
      toast(MODE.cc.toast || MODE.label);
      S.u = clamp(S.u, 0, 1); S.finOff = false; buildCensus();
    }
    // find: light the items whose fields match, dim the rest (on top of the Show choice)
    function setQuery(q) {
      S.query = q = String(q || '').trim();
      if (!q) { S.qset = null; return; }
      const ql = q.toLowerCase(), m = cfg.search || ((it, ql) => String(it.id).toLowerCase().includes(ql));
      S.qset = new Set(); R.forEach(r => { if (!r.out && m(r.it, ql)) S.qset.add(r.i); });
    }
    function qnText() {
      if (!S.qset) return '';
      const n = S.qset.size;
      return n ? `${n} match${n === 1 ? '' : 'es'} lit. <span style="color:var(--dfv-ink2)">Enter</span> follows ${n === 1 ? 'it' : 'the first'}, Esc clears.` : 'No match.';
    }
    function renderLayouts() {
      const box = $('.dfv-lay:not(.dfv-clk)'), ck = $('.dfv-clk');
      if (MODES.wall) {
        ck.innerHTML = Object.values(MODES).map(m => `<button data-clk="${m.id}" class="${S.clockMode === m.id ? 'on' : ''}" aria-pressed="${S.clockMode === m.id}" title="${esc(m.cc.why || '')}">${esc(m.label)}</button>`).join('');
        ck.querySelectorAll('[data-clk]').forEach(b => b.onclick = () => set({ clock: b.dataset.clk, touched: true }));
      } else { ck.style.display = 'none'; $('.dfv-lab').style.display = 'none'; }
      const shown = LAYOUTS.filter(l => !(S.narrow && l.wideOnly));
      box.style.display = shown.length < 2 ? 'none' : ''; if (shown.length < 2) return;
      box.innerHTML = LAYOUTS.map(l => (S.narrow && l.wideOnly) ? '' : `<button data-lay="${esc(l.id)}" class="${S.layout === l.id ? 'on' : ''}" aria-pressed="${S.layout === l.id}" title="${esc(l.why || '')}">${esc(l.label)}</button>`).join('');
      box.querySelectorAll('[data-lay]').forEach(b => b.onclick = () => set({ layout: b.dataset.lay, touched: true }));
    }

    // ---------------- KPIs (config computes them; some are clickable focus shortcuts)
    function renderKPIs() {
      const t = clock.t(Math.min(S.u, 1)), ks = cfg.kpis(api, t);
      $('.dfv-kpis').innerHTML = ks.map(k => `<${k.focus ? 'button' : 'div'} class="dfv-kpi${k.focus ? ' click' : ''}${k.focus && S.focus === k.focus ? ' on' : ''}" ${k.focus ? `data-f="${k.focus}" title="Show only these"` : ''}><b style="${k.col ? 'color:' + k.col : ''}" ${k.title ? `title="${esc(k.title)}"` : ''}>${k.v}</b><span>${esc(k.label)}</span></${k.focus ? 'button' : 'div'}>`).join('');
      $('.dfv-kpis').querySelectorAll('[data-f]').forEach(b => b.onclick = () => set({ focus: S.focus === b.dataset.f ? 'all' : b.dataset.f, touched: true }));
    }

    // ---------------- sizing
    let CW = 0, CH = 0, DPR = 1;
    function resize() {
      // fit the map to the width, but keep map + clock strip inside the window when the window is short
      const w = stage.clientWidth; DPR = Math.min(2, window.devicePixelRatio || 1);
      const narrow = w > 0 && w < (cfg.narrowAt || 640);
      if (narrow !== S.narrow) { S.narrow = narrow; applyLayout(L != null && drawn); renderLayouts(); }
      const top = stage.getBoundingClientRect().top + (window.scrollY || 0), avail = window.innerHeight - Math.max(0, top - (window.scrollY || 0)) - 100;
      // (never below 75% of the width, so a tall layout in a short window still reads; the page scrolls a little instead)
      S.scale = (L.fitHeight ?? cfg.fitHeight) === false ? w / W0 : Math.min(w / W0, Math.max(300 / H0, avail / H0, (cfg.minFill || 0.75) * w / W0));
      CW = Math.round(W0 * S.scale); CH = Math.round(H0 * S.scale);
      cv.width = Math.round(CW * DPR); cv.height = Math.round(CH * DPR); cv.style.height = CH + 'px'; cv.style.width = CW + 'px'; cv.style.margin = '0 auto';
      const tw = $('.dfv-time').clientWidth - 56, th = CC.stripHeight || 64; tl.width = Math.round(tw * DPR); tl.height = th * DPR; tl.style.height = th + 'px';
    }

    // ---------------- census strip (precomputed): how many items in each zone group over the stretched clock
    let census = null;
    function buildCensus() {
      if (MODE.census) { census = MODE.census; return; }
      const N = MODE.id === 'wall' ? 336 : 240, groups = cfg.groups.map(g => g.id); census = MODE.census = { N, rows: [] };
      for (let i = 0; i <= N; i++) {
        const u = i / N, t = clock.t(u), c = {};
        groups.forEach(g => c[g] = 0);
        items.forEach(it => { const z = Z0[ZI0[it.path[segAt(it.path, t - it._off)][0]]]; c[z.group] = (c[z.group] || 0) + 1; });
        census.rows.push(c);
      }
    }
    function drawTimeline() {
      const w = tl.width / DPR, h = tl.height / DPR; tx.setTransform(DPR, 0, 0, DPR, 0, 0); tx.clearRect(0, 0, w, h);
      // a clock may leave some groups out of the strip (home, on a calendar) and scale the rest to their own peak
      const top = CC.censusLabel ? 17 : 4, bot = h - 16, ex = CC.censusExclude || [], gs = (CC.censusOrder ? CC.censusOrder.map(id => cfg.groups.find(g => g.id === id)) : cfg.groups).filter(g => g && g.census !== false && !ex.includes(g.id));
      const n = ex.length ? 1.08 * Math.max(1, ...census.rows.map(r => gs.reduce((a, g) => a + r[g.id], 0))) : items.length;
      // stacked areas, back to front
      let base = new Array(census.N + 1).fill(0);
      gs.forEach(g => {
        tx.beginPath();
        for (let i = 0; i <= census.N; i++) { const x = i / census.N * w, y = bot - (base[i] + census.rows[i][g.id]) / n * (bot - top); i ? tx.lineTo(x, y) : tx.moveTo(x, y); }
        for (let i = census.N; i >= 0; i--) { const x = i / census.N * w, y = bot - base[i] / n * (bot - top); tx.lineTo(x, y); }
        tx.closePath(); tx.fillStyle = g.fill; tx.fill();
        base = base.map((b, i) => b + census.rows[i][g.id]);
      });
      // shaded stretches of the shared clock (nights, on a calendar)
      if (CC.shade) { tx.fillStyle = 'rgba(40,44,90,.09)'; CC.shade.forEach(([a, b]) => { const x0 = clamp(clock.u(a), 0, 1) * w, x1 = clamp(clock.u(b), 0, 1) * w; if (x1 > x0) tx.fillRect(x0, top - 4, x1 - x0, bot - top + 4); }); tx.fillStyle = '#76767f'; }
      // one group drawn again as a line on its own scale, so its rhythm reads even when it is small next to the rest
      if (CC.censusLine) {
        const id = CC.censusLine.group, mx = Math.max(1, ...census.rows.map(r => r[id]));
        tx.beginPath(); census.rows.forEach((r, i) => { const x = i / census.N * w, y = bot - r[id] / mx * (bot - top) * 0.92; i ? tx.lineTo(x, y) : tx.moveTo(x, y); });
        tx.strokeStyle = CC.censusLine.col; tx.lineWidth = 1.8; tx.stroke();
        tx.font = '600 9.5px Inter,system-ui,sans-serif'; tx.textAlign = 'right'; tx.fillStyle = CC.censusLine.col;
        tx.fillText(String(mx), w - 2, bot - (bot - top) * 0.92 + 3);
      }
      if (CC.censusLabel) {   // the strip's legend sits in its own band above the plot, with a swatch for the line
        const lab = w < 420 && CC.censusLabelShort ? CC.censusLabelShort : CC.censusLabel;
        tx.font = '600 10px Inter,system-ui,sans-serif'; tx.textAlign = 'left';
        if (CC.censusLine) { tx.fillStyle = CC.censusLine.col; tx.fillRect(2, 6, 14, 2.4); }
        tx.fillStyle = '#45454d'; tx.fillText(lab, CC.censusLine ? 21 : 2, 11);
      }
      // ticks on the stretched clock
      tx.fillStyle = '#76767f'; tx.font = '10.5px Inter,system-ui,sans-serif'; tx.textAlign = 'center';
      let lastX = -99; CC.ticks.forEach(([t, lab]) => { const x = clock.u(t) * w; tx.fillRect(x, bot, 1, 4); const lx = clamp(x, 12, w - 14); if (lab && lx - lastX > 22) { tx.fillText(lab, lx, h - 3); lastX = lx; } });
      // the knee: after it the clock runs at an even pace
      if (clock.knee) {
        const kx = clock.knee.u * w; tx.strokeStyle = 'rgba(28,28,33,.35)'; tx.setLineDash([2, 2]); tx.beginPath(); tx.moveTo(kx, top - 2); tx.lineTo(kx, bot); tx.stroke(); tx.setLineDash([]);
        if (CC.kneeLabel && w > 420) { tx.font = '9.5px Inter,system-ui,sans-serif'; tx.textAlign = 'right'; tx.fillStyle = '#55555e'; tx.fillText(CC.kneeLabel, kx - 4, top + 9); }
      }
      // played part
      const px = clamp(S.u, 0, 1) * w;
      tx.fillStyle = 'rgba(246,245,242,.62)'; tx.fillRect(px, top - 4, w - px, bot - top + 4);
      tx.fillStyle = '#1c1c21'; tx.fillRect(px - 1, 0, 2, bot + 3);
      tx.beginPath(); tx.arc(px, bot + 2, 4, 0, TAU); tx.fill();
      // group labels at the right edge
    }
    function scrubFrom(e) { const r = tl.getBoundingClientRect(); S.u = clamp((e.clientX - r.left) / r.width, 0, 1); }
    tl.addEventListener('pointerdown', e => { S.touched = true; S.drag = true; S.wasPlaying = S.playing; S.playing = false; scrubFrom(e); tl.setPointerCapture(e.pointerId); });
    tl.addEventListener('pointermove', e => { if (S.drag) scrubFrom(e); });
    const endDrag = () => { if (S.drag) { S.drag = false; S.playing = S.wasPlaying; } };
    tl.addEventListener('pointerup', endDrag); tl.addEventListener('pointercancel', endDrag); tl.addEventListener('lostpointercapture', endDrag);
    $('.dfv-play').onclick = () => { S.playing = !S.playing; if (S.playing && S.u >= 1) { S.u = -clock.pre; S.finOff = false; } };

    // ---------------- geometry
    const X = x => x * S.scale, Y = y => y * S.scale;
    // Each dot keeps its seat in a crowd from the moment it arrives until it leaves, so a crowd never reshuffles.
    // Seats are points on a sunflower spiral; holes left by leavers are closed one seat per frame from the outside in.
    function seat(z, i) {
      const d = 2 * z._rm + (z.gap || 1.1) * S.scale, rho = Math.sqrt(i * 0.86 / Math.PI) * d, a = i * GOLD;
      return [X(z.x) + Math.cos(a) * rho * (z.ax || 1), Y(z.y) + Math.sin(a) * rho * (z.ay || 1), rho * Math.max(z.ax || 1, z.ay || 1)];
    }
    function zoneSlots(z, list) {
      // seat spacing follows the 85th-percentile dot, so a few big dots don't blow up a whole crowd
      const rs = list.map(r => r.r).sort((x, y) => x - y), rmax = Math.max(1.5 * S.scale, rs.length ? rs[Math.floor(rs.length * 0.85)] : 0);
      z._rm = z._rm ? z._rm + (rmax - z._rm) * 0.12 : rmax;
      const seats = z._seats || (z._seats = []);
      // close one hole per frame: the outermost dot moves into the innermost empty seat
      let hole = seats.indexOf(null), last = seats.length - 1;
      while (last >= 0 && seats[last] == null) { seats.pop(); last--; }
      if (hole >= 0 && hole < last) { const r = seats[last]; seats[hole] = r; seats[last] = null; r.seat = hole; seats.pop(); }
      let ext = 0;
      list.forEach(r => { const [x, y, rho] = seat(z, r.seat); r.tx = x; r.ty = y; ext = Math.max(ext, rho + r.r); });
      z._ext = Math.max((z.minR || 18) * S.scale, ext + 5 * S.scale);
      z._extS = z._extS ? z._extS + (z._ext - z._extS) * (morph ? 0.14 : 0.35) : z._ext;   // drawn size eases, so rings never snap
    }
    function takeSeat(zi, r) { const seats = Z[zi]._seats || (Z[zi]._seats = []); let i = seats.indexOf(null); if (i < 0) i = seats.length; seats[i] = r; r.seat = i; }
    function leaveSeat(zi, r) { const seats = Z[zi] && Z[zi]._seats; if (seats && seats[r.seat] === r) seats[r.seat] = null; }
    function linkCurve(a, b, back) {
      // forward trips arc over the top, trips back toward the left swing underneath: a round trip reads as a loop.
      // A layout that flows top to bottom (portrait) is worked out transposed, so forward bows left and back bows right.
      const fy = L.flow === 'y';
      let ax = X(a.x), ay = Y(a.y), bx = X(b.x), by = Y(b.y);
      if (fy) [ax, ay, bx, by] = [ay, ax, by, bx];
      const d = Math.hypot(bx - ax, by - ay) || 1;
      const bend = Math.min(0.3 * d, 110 * S.scale) * (L.bend ?? cfg.bend ?? 1);
      let cx = (ax + bx) / 2, cy = (ay + by) / 2;
      if (Math.abs(bx - ax) < 0.35 * Math.abs(by - ay)) cx += (by > ay ? 1 : -1) * bend * 0.7;   // mostly vertical: bow sideways
      else if (back) cy = Math.max(ay, by) + bend;
      else cy = Math.min(ay, by) - bend * 0.55;
      return fy ? { ax: ay, ay: ax, bx: by, by: bx, cx: cy, cy: cx } : { ax, ay, bx, by, cx, cy };
    }
    const hx = z => { const m = Math.max(z.ax || 1, z.ay || 1), e = z._extS || z._ext; return [e * Math.min(1, (z.ax || 1) / m + .25), e * Math.min(1, (z.ay || 1) / m + .25)]; };
    const qpt = (c, s) => { const m = 1 - s; return [m * m * c.ax + 2 * m * s * c.cx + s * s * c.bx, m * m * c.ay + 2 * m * s * c.cy + s * s * c.by]; };

    // ---------------- per-frame state
    const TRANSIT = cfg.transit || 0.014;      // in clock units (0..1)
    let lastU = null, effFocus = 'all';
    const RGB = {};
    function rgbOf(c) {
      if (RGB[c]) return RGB[c];
      let m = /^#([0-9a-f]{6})/i.exec(c), v;
      if (m) v = [0, 2, 4].map(i => parseInt(m[1].slice(i, i + 2), 16));
      else { m = /rgba?\(([^)]+)\)/.exec(c); v = m ? m[1].split(',').slice(0, 3).map(Number) : [150, 150, 150]; }
      return (RGB[c] = v);
    }
    const beatNow = () => BEATS.find(b => S.u >= b.u0 && S.u < b.u1);
    function frameState(T) {
      const jump = lastU == null || Math.abs(S.u - lastU) > TRANSIT; lastU = S.u;
      const cm = cfg.colorModes.find(m => m.id === S.color), sm = cfg.sizeModes.find(m => m.id === S.size);
      const byZone = Z.map(() => []), b = beatNow(); effFocus = S.focus !== 'all' ? S.focus : (b && b.focus && !S.touched ? b.focus : 'all');
      R.forEach(r => {
        if (r.out) { if (r.z >= 0) leaveSeat(r.z, r); r.z = -1; r.seen = false; return; }
        const it = r.it, t = T - r.off, k = segAt(it.path, t), zi = r.lz[k];
        r.k = k; r.seen = true;
        r.cv = cm.value(it, t, api); r.tcol = rgbOf(cm.color(r.cv, it, t, api));
        r.rgb = !r.rgb || jump ? r.tcol.slice() : r.rgb.map((c, j) => c + (r.tcol[j] - c) * 0.25);
        r.col = `rgb(${r.rgb.map(Math.round)})`;
        r.hollow = cm.hollow ? cm.hollow(r.cv, it, t) : false;
        r.mark = cfg.mark ? cfg.mark(it, t, api) : null;
        r.r = sm.radius(it, t, api) * S.scale * (Z[zi].shrink || 1);
        r.ring = cm.ring ? cm.ring(r.cv, it, t) : false;
        r.dim = !(cfg.focus(effFocus, it, t, api)) || S.hidden.has(String(r.cv)) || (S.qset != null && !S.qset.has(r.i));
        if (jump) { r.from = null; r.snap = !morph || !r.placed; r.z = zi; }
        else if (zi !== r.z) { if (r.z >= 0) leaveSeat(r.z, r); takeSeat(zi, r); }
        if (zi !== r.z) {
          // entering a new zone: fly from where the dot is now along the link curve
          if (r.z >= 0 && Math.abs(clock.u(it.path[k][1] + r.off) - S.u) < TRANSIT * 2.5) {
            r.from = { z: r.z, x: r.x, y: r.y }; r.fu = clock.u(it.path[k][1] + r.off);
            r.back = isBack(Z[r.z], Z[zi]);
            r.retTrip = TR.length ? (cfg.isReturn ? cfg.isReturn(it, k) : false) : false;
          } else { r.from = null; r.snap = true; }
          r.z = zi;
        }
        byZone[zi].push(r);
      });
      if (jump) Z.forEach((z, zi) => { z._seats = []; byZone[zi].sort((a, b) => a.it.id < b.it.id ? -1 : 1).forEach(r => takeSeat(zi, r)); });
      byZone.forEach((list, zi) => zoneSlots(Z[zi], list));
      RS.forEach(r => {
        r.placed = true;
        if (r.snap) { r.x = r.tx; r.y = r.ty; r.snap = false; return; }
        if (r.from && S.u - r.fu < TRANSIT && S.u >= r.fu) {
          const s = ease(clamp((S.u - r.fu) / TRANSIT, 0, 1)), a = Z[r.from.z], b = Z[r.z];
          const c = linkCurve(a, b, r.back); c.ax = r.from.x; c.ay = r.from.y; c.bx = r.tx; c.by = r.ty;
          [r.x, r.y] = qpt(c, s); r.flying = true;
        } else {
          r.flying = false; r.from = S.u - r.fu >= TRANSIT ? null : r.from;
          const k = morph ? 0.13 : S.playing ? 0.22 : 0.5; r.x += (r.tx - r.x) * k; r.y += (r.ty - r.y) * k;
        }
      });
      if (morph) morph--;   // a layout switch: dots glide to their new seats instead of jumping
      return byZone;
    }

    // ---------------- drawing
    function drawMap(byZone, t) {
      cx.setTransform(DPR, 0, 0, DPR, 0, 0); cx.clearRect(0, 0, CW, CH);
      // region bands
      (L.groups || []).forEach(g => {
        if (g.x0 == null) return;
        const x0 = X(g.x0), x1 = X(g.x1), y0 = Y(g.y0 ?? 14), y1 = Y(g.y1 ?? H0 - 14);
        cx.fillStyle = g.tint; roundRect(cx, x0, y0, x1 - x0, y1 - y0, 14 * S.scale); cx.fill();
        cx.fillStyle = g.ink || '#76767f'; cx.font = `700 ${Math.max(7.5, 10.5 * S.scale)}px Inter,system-ui,sans-serif`; cx.textAlign = 'left';
        // the band's name fits its band: the short name when the long one would run past the edge
        const room = x1 - x0 - 16 * S.scale, long = g.label.toUpperCase();
        cx.fillText(g.short && (S.scale < 0.62 || cx.measureText(long).width > room) ? g.short.toUpperCase() : long, x0 + 8 * S.scale, y0 + 17 * S.scale);
      });
      // night on a calendar clock: a faint veil over the whole map
      const nv = CC.night ? CC.night(t) : 0;
      if (nv > 0) { cx.fillStyle = `rgba(30,34,86,${(0.15 * nv).toFixed(3)})`; cx.fillRect(0, 0, CW, CH); }
      // swim-lanes: a rule between lanes and the lane's name, in its colour, at its top left
      if (L.lanes) L.lanes.forEach((ln, i) => {
        if (i) { cx.strokeStyle = 'rgba(60,60,80,.16)'; cx.lineWidth = 1; cx.setLineDash([3, 3]); cx.beginPath(); cx.moveTo(X(12), Y(ln.y0)); cx.lineTo(X(W0 - 12), Y(ln.y0)); cx.stroke(); cx.setLineDash([]); }
        const f = Math.max(8.5, 11 * S.scale); cx.font = `700 ${f}px Inter,system-ui,sans-serif`; cx.textAlign = 'left';
        cx.fillStyle = ln.col; cx.beginPath(); cx.arc(X(22), Y(ln.y0 + 13), 4 * S.scale, 0, TAU); cx.fill();
        cx.fillText(S.scale < 0.62 && ln.short ? ln.short : ln.label, X(30), Y(ln.y0 + 13) + f * 0.35);
        if (ln.sub) { cx.font = `${Math.max(7.5, 10 * S.scale)}px Inter,system-ui,sans-serif`; cx.fillStyle = '#76767f'; cx.fillText(ln.sub, X(30), Y(ln.y0 + 13) + f * 1.45); }
      });
      if (L.headers) {
        const f = Math.max(9, 10.5 * S.scale); cx.font = `600 ${f}px Inter,system-ui,sans-serif`; cx.textAlign = 'center'; cx.fillStyle = '#2b2b33';
        L.headers.forEach(h => cx.fillText(S.scale < 0.7 && h.short ? h.short : h.label, X(h.x), Y(L.headerY)));
      }
      // desire lines: thicken with every trip so far; returns in the return colour, dashed
      const counts = new Map(), retLabels = [];
      const firsts = new Map();
      for (const tr of TR) { if (tr.t > t) break; const key = tr.a + '>' + tr.b + (tr.ret ? '!' : ''); counts.set(key, (counts.get(key) || 0) + 1); if (tr.first) firsts.set(key, (firsts.get(key) || 0) + 1); }
      const thin = L.lineScale || 1;
      counts.forEach((n, key) => {
        const ret = key.endsWith('!'), [a, b] = key.replace('!', '').split('>'), za = Z[+a], zb = Z[+b];
        if (!za || !zb || za.hideLinks || zb.hideLinks && !ret) return;
        const back = isBack(za, zb), c = linkCurve(za, zb, back);
        cx.beginPath(); cx.moveTo(c.ax, c.ay); cx.quadraticCurveTo(c.cx, c.cy, c.bx, c.by);
        cx.lineWidth = Math.min(14, ret ? 1.6 + Math.sqrt(n) * 0.9 * thin : 0.6 + Math.sqrt(n) * 0.55 * thin) * S.scale;
        cx.strokeStyle = ret ? cfg.returnColor + 'cc' : 'rgba(60,60,80,.085)';
        cx.setLineDash(ret ? [5 * S.scale, 4 * S.scale] : []); cx.stroke(); cx.setLineDash([]);
        if (ret && firsts.get(key)) retLabels.push([c, firsts.get(key)]);
      });
      const drawRetLabels = () => retLabels.forEach(([c, n]) => {
        const [px, py] = qpt(c, 0.86), [qx, qy] = qpt(c, 0.94), ang = Math.atan2(qy - py, qx - px), h = 8 * S.scale;
        cx.fillStyle = cfg.returnColor; cx.beginPath(); cx.moveTo(qx, qy); cx.lineTo(qx - h * Math.cos(ang - .5), qy - h * Math.sin(ang - .5)); cx.lineTo(qx - h * Math.cos(ang + .5), qy - h * Math.sin(ang + .5)); cx.fill();
        const [mx, my] = qpt(c, 0.5), lab = n + ' back', f = Math.max(9, 11 * S.scale);
        cx.font = `700 ${f}px Inter,system-ui,sans-serif`; const w = cx.measureText(lab).width + 10 * S.scale;
        cx.fillStyle = '#fff'; roundRect(cx, mx - w / 2, my - f * 0.8, w, f * 1.6, f * 0.8); cx.fill(); cx.strokeStyle = cfg.returnColor; cx.lineWidth = 1; cx.stroke();
        cx.fillStyle = cfg.returnColor; cx.textAlign = 'center'; cx.fillText(lab, mx, my + f * 0.35);
      });
      // zone labels and halos
      byZone.forEach((list, zi) => {
        const z = Z[zi]; if (z.hidden || (z.countOnly && !list.length && S.hoverZone !== zi)) return;
        const hot = S.hoverZone === zi, [rx, ry] = hx(z);
        cx.fillStyle = hot ? 'rgba(75,63,209,.08)' : 'rgba(255,255,255,.75)';
        cx.beginPath(); cx.ellipse(X(z.x), Y(z.y), rx, ry, 0, 0, TAU); cx.fill();
        if (hot) { cx.strokeStyle = 'rgba(75,63,209,.45)'; cx.lineWidth = 1.2; cx.stroke(); }
        const zr = L.zoneRing === false ? null : cfg.zoneRing;
        if (zr && zr.field !== S.color && list.length) {
          const c = {}; let lit = 0; list.forEach(r => { if (!r.dim) { const v = zr.value(r.it); c[v] = (c[v] || 0) + 1; lit++; } });
          if (lit) {
            let a0 = -Math.PI / 2; const R0 = 2.5 * S.scale;
            cx.lineWidth = 3.2 * S.scale; cx.globalAlpha = 0.9;
            zr.cats.forEach(k => { if (!c[k.v]) return; const a1 = a0 + TAU * c[k.v] / lit; cx.strokeStyle = k.col; cx.beginPath(); cx.ellipse(X(z.x), Y(z.y), rx + R0, ry + R0, 0, a0, a1); cx.stroke(); a0 = a1; });
            cx.globalAlpha = 1;
          }
        }
      });
      drawRetLabels();
      // the hovered or pinned item's whole journey: solid where it has been, dashed where it is going
      const focusR = S.pin != null ? R[S.pin] : (S.hover != null ? R[S.hover] : null);
      if (focusR) drawJourney(focusR, t);
      // dots: dimmed first, then the rest; rings for danger
      const draw = (r) => {
        const found = S.qset != null && !r.dim;
        cx.globalAlpha = r.dim ? (S.qset ? 0.07 : 0.12) : (Z[r.z].fade && !r.mark && !r.ring && !found ? Z[r.z].fade : 0.92);
        cx.beginPath(); cx.arc(r.x, r.y, r.r, 0, TAU);
        if (r.hollow) { cx.fillStyle = '#fff'; cx.fill(); cx.strokeStyle = r.col; cx.lineWidth = Math.max(1.2, r.r * 0.55); cx.stroke(); }
        else { cx.fillStyle = r.col; cx.fill(); }
        if (r.dim) return;
        if (found) { cx.globalAlpha = 1; cx.strokeStyle = '#1c1c21'; cx.lineWidth = 1.2; cx.beginPath(); cx.arc(r.x, r.y, r.r + 1.6 * S.scale, 0, TAU); cx.stroke(); }
        if (r.ring) { cx.globalAlpha = 0.9; cx.strokeStyle = r.col; cx.lineWidth = 1.3 * S.scale; cx.beginPath(); cx.arc(r.x, r.y, r.r + 2.4 * S.scale, 0, TAU); cx.stroke(); }
        if (r.mark) { cx.globalAlpha = 0.95; cx.strokeStyle = r.mark; cx.lineWidth = 1.6 * S.scale; cx.setLineDash([2 * S.scale, 1.6 * S.scale]); cx.beginPath(); cx.arc(r.x, r.y, r.r + (r.ring ? 4.6 : 2.6) * S.scale, 0, TAU); cx.stroke(); cx.setLineDash([]); }
      };
      RS.forEach(r => { if (r.dim) draw(r); });
      RS.forEach(r => { if (!r.dim) draw(r); });
      // fresh returns: a pulse where they come back in, and the loop they just closed
      RS.forEach(r => {
        if (r.dim) return;
        const it = r.it, p = it.path[r.k]; if (!cfg.isReturn || !cfg.isReturn(it, r.k)) return;
        const age = S.u - clock.u(p[1] + r.off); if (age < 0 || age > 0.05) return;
        const s = age / 0.05; cx.globalAlpha = 1 - s; cx.strokeStyle = cfg.returnColor; cx.lineWidth = 2 * S.scale;
        cx.beginPath(); cx.arc(r.x, r.y, r.r + (4 + 16 * s) * S.scale, 0, TAU); cx.stroke();
        const za = Z[r.lz[r.k - 1]], zb = Z[r.z]; if (za === zb) return;
        const c = linkCurve(za, zb, isBack(za, zb));
        cx.lineWidth = 3 * S.scale; cx.beginPath(); cx.moveTo(c.ax, c.ay); cx.quadraticCurveTo(c.cx, c.cy, c.bx, c.by); cx.stroke();
      });
      cx.globalAlpha = 1;
      // zone names on top (short names when the map is small)
      const small = S.scale < 0.62, fs = Math.max(small ? 8 : 9.5, 11.5 * S.scale), fs2 = Math.max(small ? 7.5 : 9, 10.5 * S.scale);
      byZone.forEach((list, zi) => {
        const z = Z[zi]; if (z.hidden) return;
        const rr = hx(z)[1], name = small && z.short ? z.short : z.label;
        if (z.countOnly) {   // swim-lanes name their columns once, at the top; each crowd shows only its count
          if (!list.length) return;
          const lit = list.filter(r => !r.dim).length, sub = lit === list.length ? String(list.length) : `${lit} of ${list.length}`;
          cx.textAlign = 'center'; cx.font = `600 ${fs2}px Inter,system-ui,sans-serif`; cx.lineWidth = 3; cx.strokeStyle = 'rgba(255,255,255,.9)'; cx.fillStyle = '#55555e';
          const yy = Y(z.y) + rr + fs2 + 1; cx.strokeText(sub, X(z.x), yy); cx.fillText(sub, X(z.x), yy); return;
        }
        const ly = z.labelBelow ? Y(z.y) + rr + fs + 2 : Y(z.y) - rr - fs2 - 4;
        cx.textAlign = 'center'; cx.font = `600 ${fs}px Inter,system-ui,sans-serif`;
        cx.lineWidth = 3; cx.strokeStyle = 'rgba(255,255,255,.9)'; cx.strokeText(name, X(z.x), ly); cx.fillStyle = '#2b2b33'; cx.fillText(name, X(z.x), ly);
        cx.font = `${fs2}px Inter,system-ui,sans-serif`; cx.fillStyle = '#76767f';
        const lit = list.filter(r => !r.dim).length, sub = lit === list.length ? String(list.length) : `${lit} of ${list.length}`;
        cx.strokeText(sub, X(z.x), ly + fs2 + 2); cx.fillText(sub, X(z.x), ly + fs2 + 2);
      });
      if (focusR) { cx.strokeStyle = '#1c1c21'; cx.lineWidth = 2; cx.beginPath(); cx.arc(focusR.x, focusR.y, focusR.r + 3, 0, TAU); cx.stroke(); }
      const tst = S.toast && performance.now() < S.toast.until ? S.toast : null, b = tst ? { text: tst.text } : beatNow();
      if (b && S.captions !== false && !finOn) {
        const f = Math.max(10, 13.5 * S.scale), pad = 9 * S.scale, fade = tst ? Math.min(1, (tst.until - performance.now()) / 400) : Math.min(1, (S.u - b.u0) / 0.012, (b.u1 - S.u) / 0.012);
        const text = b[L.id] || b.text, at = L.captionAt || [24, H0 - 26];
        cx.font = `600 ${f}px Inter,system-ui,sans-serif`; const w = Math.min(CW - X(at[0]) - 6, cx.measureText(text).width + pad * 2), x = X(at[0]), y = Y(at[1]);
        cx.globalAlpha = 0.94 * fade; cx.fillStyle = '#1c1c21'; roundRect(cx, x, y - f - pad * 0.6, w, f + pad * 1.4, 8 * S.scale); cx.fill();
        cx.globalAlpha = fade; cx.fillStyle = '#fff'; cx.textAlign = 'left'; cx.fillText(text, x + pad, y, w - pad * 2); cx.globalAlpha = 1;
      }
    }
    function drawJourney(r, t) {
      const P = r.it.path;
      for (let k = 1; k < P.length; k++) {
        const za = Z[r.lz[k - 1]], zb = Z[r.lz[k]]; if (za === zb) continue;
        const c = linkCurve(za, zb, isBack(za, zb)), done = P[k][1] + r.off <= t;
        const ret = cfg.isReturn && cfg.isReturn(r.it, k);
        cx.beginPath(); cx.moveTo(c.ax, c.ay); cx.quadraticCurveTo(c.cx, c.cy, c.bx, c.by);
        cx.strokeStyle = ret ? cfg.returnColor : '#1c1c21'; cx.globalAlpha = done ? 0.85 : 0.35;
        cx.lineWidth = (done ? 2.2 : 1.4) * S.scale; cx.setLineDash(done ? [] : [4 * S.scale, 4 * S.scale]); cx.stroke();
        // arrowhead at the end of each leg
        const [px, py] = qpt(c, 0.92), [qx, qy] = qpt(c, 1), ang = Math.atan2(qy - py, qx - px), h = 6 * S.scale;
        cx.setLineDash([]); cx.fillStyle = cx.strokeStyle; cx.beginPath(); cx.moveTo(qx, qy); cx.lineTo(qx - h * Math.cos(ang - .45), qy - h * Math.sin(ang - .45)); cx.lineTo(qx - h * Math.cos(ang + .45), qy - h * Math.sin(ang + .45)); cx.fill();
      }
      cx.globalAlpha = 1; cx.setLineDash([]);
    }
    function roundRect(c, x, y, w, h, r) { c.beginPath(); c.moveTo(x + r, y); c.arcTo(x + w, y, x + w, y + h, r); c.arcTo(x + w, y + h, x, y + h, r); c.arcTo(x, y + h, x, y, r); c.arcTo(x, y, x + w, y, r); c.closePath(); }

    // ---------------- hover and pin
    let mouse = null;
    function nearest(mx, my) {
      let best = null, bd = 1e9;
      RS.forEach(r => { const i = r.i; if (r.dim) return; const d = Math.hypot(r.x - mx, r.y - my); if (d < bd && d < Math.max(9, r.r + 4)) { bd = d; best = i; } });
      return best;
    }
    function zoneAt(mx, my, byZone) {
      let best = null;
      byZone.forEach((list, zi) => { const z = Z[zi]; if (z.hidden) return; const rr = (z._ext || 20) + 3 * S.scale; if (Math.hypot(X(z.x) - mx, Y(z.y) - my) < rr) best = zi; });
      return best;
    }
    cv.addEventListener('pointermove', e => { const b = cv.getBoundingClientRect(); mouse = { x: e.clientX - b.left, y: e.clientY - b.top, cx: e.clientX, cy: e.clientY }; });
    cv.addEventListener('pointerleave', () => { mouse = null; S.hover = null; S.hoverZone = null; if (S.pin == null) tip.classList.remove('on'); });
    cv.addEventListener('click', e => {
      const b = cv.getBoundingClientRect(), i = nearest(e.clientX - b.left, e.clientY - b.top);
      if (i != null && S.pin !== i) { S.pin = i; tip.classList.add('pin'); }
      else { S.pin = null; tip.classList.remove('pin'); }
    });
    function placeTip(x, y) {
      const w = tip.offsetWidth, h = tip.offsetHeight; let L = x + 18, T = y + 14;
      if (L + w > innerWidth - 8) L = x - w - 18; if (L < 8) L = 8; if (T + h > innerHeight - 8) T = innerHeight - h - 8; if (T < 8) T = 8;
      tip.style.left = L + 'px'; tip.style.top = T + 'px';
    }
    function updateTip(byZone, t) {
      const i = S.pin != null ? S.pin : (mouse ? nearest(mouse.x, mouse.y) : null);
      S.hover = S.pin == null ? i : S.hover;
      if (i != null) {
        tip.innerHTML = cfg.itemCard(R[i].it, t - R[i].off, api); tip.classList.add('on');
        const r = R[i], b = cv.getBoundingClientRect();
        if (S.pin != null && b.width > 560) { tip.style.left = (b.left + 10) + 'px'; tip.style.top = Math.max(8, b.top + 10) + 'px'; }
        else placeTip(b.left + r.x, b.top + r.y);
        S.hoverZone = null; return;
      }
      const zi = mouse ? zoneAt(mouse.x, mouse.y, byZone) : null; S.hoverZone = zi;
      if (zi != null) { tip.innerHTML = zoneCard(Z[zi], byZone[zi], t); tip.classList.add('on'); placeTip(mouse.cx, mouse.cy); }
      else tip.classList.remove('on');
    }
    function zoneCard(z, list, t) {
      const cm = cfg.colorModes.find(m => m.id === S.color);
      let mix = '';
      if (cm.cats && list.length) {
        const c = {}; list.forEach(r => c[r.cv] = (c[r.cv] || 0) + 1);
        const parts = cm.cats.filter(k => c[k.v]);
        mix = `<div class="dfv-small" style="margin-top:6px">${esc(cm.label)}</div><div class="dfv-mix">${parts.map(k => `<i style="flex:${c[k.v]};background:${k.col}"></i>`).join('')}</div><div class="dfv-mixl">${parts.map(k => `<span><s style="background:${k.col}"></s>${esc(k.label)} ${c[k.v]}</span>`).join('')}</div>`;
      }
      return `<h5>${esc(z.label)} <span class="dfv-small" style="font-weight:400">${list.length} here now</span></h5><div class="dfv-small">${esc(z.note || '')}</div>${mix}${cfg.zoneExtra ? cfg.zoneExtra(z, list.map(r => r.it), t, api) : ''}`;
    }

    // ---------------- loop
    let byZoneLast = Z.map(() => []), kpiTick = 0, sideTick = 0, raf = 0, ro = null;
    function frame(now) {
      const dt = Math.min(0.05, (now - S.last) / 1000); S.last = now;
      if (!el.offsetParent) { raf = requestAnimationFrame(frame); return; }   // hidden (another tab): skip the work
      if (S.playing && !S.drag) {
        S.u += dt / (MODE.loopSeconds || cfg.loopSeconds || 48) * S.speed;
        if (S.u > 1 + (MODE.holdEnd ?? cfg.holdEnd ?? 0.05)) { S.u = -clock.pre; S.finOff = false; }
      }
      render();
      raf = requestAnimationFrame(frame);
    }
    // the finale: a card the config writes once (outcomes at the end of the clock), shown while the loop holds at the end
    const fin = $('.dfv-fin'); let finOn = false;
    function updateFinale() {
      const on = !!MODE.finale && S.u >= (MODE.finaleAt || 0.995) && !S.finOff && S.pin == null;
      if (on && fin.dataset.mode !== MODE.id) { fin.dataset.mode = MODE.id; fin.innerHTML = `<button class="dfv-x" title="Close" aria-label="Close">×</button>` + MODE.finale(api); fin.querySelector('.dfv-x').onclick = () => { S.finOff = true; updateFinale(); }; }
      if (on !== finOn) {
        finOn = on; fin.hidden = !on; fin.classList.toggle('off', !on);
        if (on) requestAnimationFrame(() => fin.classList.add('on')); else fin.classList.remove('on');
      }
    }
    function render() {
      const t = clock.t(Math.min(S.u, 1));
      byZoneLast = frameState(t);
      drawMap(byZoneLast, t); drawTimeline(); updateTip(byZoneLast, t); drawn = true;
      const [big, small] = CC.format(t, S.u); $('.dfv-clock b').textContent = big; $('.dfv-clock span').textContent = small;
      $('.dfv-play').textContent = S.playing ? '❚❚' : '▶';
      updateFinale();
      if (++kpiTick % 6 === 0) renderKPIs();
      if (++sideTick % 30 === 0 && cfg.colorModes.find(m => m.id === S.color).cats) refreshCounts();
    }
    function refreshCounts() {
      const c = {}; RS.forEach(r => c[r.cv] = (c[r.cv] || 0) + 1);
      el.querySelectorAll('[data-hide]').forEach(b => { const u = b.querySelector('u'); if (u) u.textContent = c[b.dataset.hide] || 0; });
    }
    // Space plays or pauses, but only when nothing else has focus (so it never steals Space from a button or a field)
    const onKey = e => { const a = document.activeElement; if (e.code === 'Space' && el.offsetParent && (!a || a === document.body || a === cv)) { e.preventDefault(); S.playing = !S.playing; } };
    document.addEventListener('keydown', onKey);

    const api = {
      state: S, get items() { return items; }, get zones() { return Z; }, get clock() { return clock; }, clockA: MODES.aligned.clock, tOf: (it, T) => T - it._off, cfg, data: D, R,
      play() { S.playing = true; }, pause() { S.playing = false; },
      seek(u) { S.u = u; }, set, render,
      // frame-by-frame recording: step the clock by a fixed amount and draw once
      step(du) { S.playing = false; S.u += du; render(); },
      hoverItem(id) { const i = R.findIndex(r => r.it.id === id && !r.out); S.pin = i < 0 ? null : i; tip.classList.toggle('pin', i >= 0); },
      itemPos(id) { const i = R.findIndex(r => r.it.id === id); const b = cv.getBoundingClientRect(); return i < 0 ? null : { x: b.left + R[i].x, y: b.top + R[i].y }; },
      layouts: () => LAYOUTS.map(l => l.id), layout: () => L.key,
      zonePos(zid) { const z = Z[ZI[zid]], b = cv.getBoundingClientRect(); return { x: b.left + X(z.x), y: b.top + Y(z.y) }; },
      stepAt, linAt, segAt, esc,
      destroy() { cancelAnimationFrame(raf); document.removeEventListener('keydown', onKey); window.removeEventListener('resize', resize); ro.disconnect(); tip.remove(); el.innerHTML = ''; },
    };
    el.firstElementChild.classList.toggle('dfv-narrow', el.clientWidth < 1080);
    buildCensus(); resize(); renderLayouts(); renderSide(); renderKPIs();
    ro = new ResizeObserver(() => { const d = el.firstElementChild; if (d) d.classList.toggle('dfv-narrow', el.clientWidth < 1080); resize(); }); ro.observe(el);
    window.addEventListener('resize', resize);
    raf = requestAnimationFrame(frame);
    return api;
  }
  root.DotFlow = { mount, stepAt, linAt, segAt, Clock };
})(typeof window !== 'undefined' ? window : globalThis);
