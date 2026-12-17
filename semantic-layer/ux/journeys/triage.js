// SPDX-License-Identifier: Apache-2.0
// Patient journeys: the healthcare config for the DotFlow viz type. SYNTHETIC data from make_journeys.py.
// The config is objects: rows/objects.csv (entity, attr, value, origin), admitted through the suite's gate and the
// kernel by build_journeys.py and read here through the suite's objects.js (window.SUITE_OBJ). Zones, bands, stages,
// ways in, fields and their layers, colour values, Show, KPIs, clues, day-30 outcomes, clocks, captions and the words
// on the page are drawn from those objects by their spin-offs; what stays here is how things are computed and drawn.
// dotflow.js knows nothing about healthcare. Layers follow Studio (layer objects); payer is in both: a conformed dimension.
(function (root) {
  'use strict';
  const O = root.SUITE_OBJ;
  if (!O || !O.SP || !O.SP.zones) throw new Error('triage.js reads its config from the journeys objects: load window.SUITE_OBJECTS and the suite’s objects.js first (build_journeys.py does)');
  const T = n => O.SP[n].project(O.X);                 // a table drawn from the objects by its spin-off
  const num = v => (v === '' || v == null ? undefined : +v);
  const clean = o => Object.fromEntries(Object.entries(o).filter(([, v]) => v !== undefined && v !== ''));
  const list = v => String(v || '').split('|').filter(Boolean);
  const SET = Object.fromEntries(T('settings').map(r => [r.key, r.value]));
  const WORDS = Object.fromEntries(T('texts').map(r => [r.key, r.text]));
  const fill = (s, v) => String(s || '').replace(/\{(\w+)\}/g, (_, n) => (v && v[n] != null ? v[n] : ''));
  const say = (k, v) => fill(WORDS[k], v);
  const LAYERS = Object.fromEntries(T('layers').map(l => [l.layer, { name: l.label, col: l.color }]));
  const FIN = LAYERS.fin.col, CARE = LAYERS.care.col, RET = SET.return_color;
  const layerCol = spec => { const ls = list(spec).map(l => LAYERS[l].col); return ls.length > 1 ? `linear-gradient(${ls[0]} 50%,${ls[1]} 50%)` : ls[0]; };
  const FIELD = Object.fromEntries(T('fields').map(f => [f.field, f]));
  const CATS = T('cats');
  const catsOf = m => CATS.filter(c => c.mode === m).map(c => clean({ v: c.value, label: c.label, col: c.color, ring: c.ring === '1' || undefined, hollow: c.hollow === '1' || undefined }));
  const CH = catsOf('channel');                         // the ways in are the values of the Way in colour mode
  const CH_META = Object.fromEntries(CATS.filter(c => c.mode === 'channel').map(c => [c.value, c]));
  const CHCOL = Object.fromEntries(CH.map(c => [c.v, c.col]));
  const ENTERS = {}; CATS.filter(c => c.mode === 'channel' && c.enters_at).forEach(c => (ENTERS[c.enters_at] = ENTERS[c.enters_at] || []).push(c.value));
  const ZROWS = T('zones');
  const ZONES = ZROWS.map(z => clean({ id: z.zone, short: z.short, label: z.label, x: z.x, y: z.y, group: z.band, ax: num(z.ax), ay: num(z.ay), gap: num(z.gap), fade: num(z.fade),
    shrink: num(z.shrink), minR: num(z.min_r), labelBelow: z.label_below === '1' || undefined, note: z.note }));
  const ZL = Object.fromEntries(ZONES.map(z => [z.id, z]));
  const BANDS = T('bands'), GROUPS = BANDS.map(b => ({ id: b.band, short: b.short, label: b.label, x0: b.x0, x1: b.x1, tint: b.tint, fill: b.fill }));
  const GCOL = Object.fromEntries(GROUPS.map(g => [g.id, g.fill]));

  // ---------------------------------------------------------------- portrait: the same map turned so it flows top to bottom (phones)
  const PORTRAIT = {
    width: 560, height: 1000, flow: 'y', fitHeight: false, captionAt: [16, 988],
    zones: ZONES.map((z, i) => { const r = ZROWS[i]; return { ...z, x: z.y, y: z.x, ax: z.ay, ay: z.ax, labelBelow: false, ...clean({ y: num(r.p_y), ax: num(r.p_ax), ay: num(r.p_ay) }) }; }),
    groups: GROUPS.map(g => ({ ...g, label: g.short, x0: 12, x1: 548, y0: g.x0, y1: g.x1 })),
  };

  // ---------------------------------------------------------------- swim-lanes: one row per way in, the same stages as columns
  // A lane is the way the patient FIRST came in, so a walk-in who later comes back by ambulance stays in the walk-in row.
  const COLS = T('stages').map(s => clean({ id: s.stage, x: s.x, label: s.label, short: s.short, ax: s.ax, ay: s.ay, gap: s.gap, fade: num(s.fade), shrink: s.shrink, minR: s.min_r,
    of: ZROWS.filter(z => z.stage === s.stage).sort((a, b) => (a.stage_order ?? 99) - (b.stage_order ?? 99)).map(z => z.zone) }));
  const COL_OF = {}; COLS.forEach(c => c.of.forEach(z => COL_OF[z] = c));
  const LANE_W = CATS.filter(c => c.mode === 'channel').sort((a, b) => a.lane_order - b.lane_order).map(c => [c.value, c.lane_weight, c.short || c.value]);
  const LANES = (() => {
    const top = +SET.lane_top, bot = +SET.lane_bottom, sum = LANE_W.reduce((a, l) => a + l[1], 0); let y = top;
    return LANE_W.map(([ch, w, short]) => { const h = (bot - top) * w / sum, l = { ch, label: ch, short, col: CHCOL[ch], y0: y, y1: y + h }; y += h; return l; });
  })();
  const LANE_ZONES = [];
  LANES.forEach(ln => COLS.forEach(c => {
    const z0 = ZL[c.of[0]];
    LANE_ZONES.push({
      id: c.id + '|' + ln.ch, base: c.id, lane: ln.ch, label: `${c.label} · ${ln.ch}`, x: c.x, y: (ln.y0 + ln.y1) / 2 + (c.id === 'home' ? 8 : 6),
      group: z0.group, ax: c.ax, ay: c.ay, gap: c.gap, fade: c.fade, shrink: c.shrink, minR: c.minR, countOnly: true,
      note: c.of.map(id => ZL[id].note).join(' '),
    });
  }));
  const LANE_GROUPS = BANDS.map(b => ({ id: b.band, short: b.short, label: b.label, x0: b.lane_x0, x1: b.lane_x1, tint: b.tint, y0: 14, y1: 644 }));
  const LANE_LAYOUT = {
    id: 'lanes', label: WORDS.lanes_label, why: WORDS.lanes_why,
    width: 1000, height: 680, zones: LANE_ZONES, groups: LANE_GROUPS, lanes: LANES, headerY: 50,
    headers: COLS.map(c => ({ x: c.x, label: c.label, short: c.short })),
    zoneOf: (it, zid) => COL_OF[zid].id + '|' + it.a.channel,
    zoneRing: false, wideOnly: true, bend: .32, lineScale: .7, captionAt: [128, 671],
  };

  // ---------------------------------------------------------------- formatting
  const money = v => v >= 9950 ? '$' + (v / 1000).toFixed(v >= 99500 ? 0 : 1) + 'k' : '$' + Math.round(v).toLocaleString('en-US');
  const moneyBig = v => v >= 1e6 ? '$' + (v / 1e6).toFixed(2) + 'M' : money(v);
  function dur(m) {
    if (m < 60) return Math.max(0, Math.round(m)) + ' min';
    if (m < 1440) { const h = Math.floor(m / 60), mm = Math.round(m % 60); return h + ' h' + (mm ? ' ' + mm + ' min' : ''); }
    const d = Math.floor(m / 1440), h = Math.round(m % 1440 / 60); return d + ' d' + (h ? ' ' + h + ' h' : '');
  }
  function clockFmt(t, u) {
    if (u < 0) return ['Before', 'everyone is at home or in a nursing facility'];
    if (t >= 43199) return ['Day 30', 'since each patient’s first contact · even pace after day 10'];
    if (t < 1440) return [t < 60 ? Math.round(t) + ' min' : Math.floor(t / 60) + ' h ' + String(Math.round(t % 60)).padStart(2, '0'), 'since each patient’s first contact · stretched clock'];
    return ['Day ' + (Math.floor(t / 1440) + 1) + ' · ' + Math.floor(t % 1440 / 60) + ' h', 'since each patient’s first contact · ' + (t >= 14400 ? 'even pace after day 10' : 'stretched clock')];
  }

  // ---------------------------------------------------------------- per-item helpers (memoised)
  const RETURN_ZONES = new Set(ZROWS.filter(z => z.return_door === '1').map(z => z.zone));
  function retKs(it) {
    if (it._rk) return it._rk;
    const s = new Set(); let left = false;
    it.path.forEach((p, k) => {
      if (p[1] >= 0 && (p[0] === 'home' || p[0] === 'snf') && k > 0) left = true;
      else if (left && RETURN_ZONES.has(p[0])) s.add(k);
      else if (left && !RETURN_ZONES.has(p[0])) { /* inside the return visit */ }
    });
    return (it._rk = s);
  }
  const isReturn = (it, k) => retKs(it).has(k);
  const returnedBy = (it, t) => { for (const k of retKs(it)) if (it.path[k][1] <= t) return true; return false; };
  const returnedIn = (it, a, b) => { for (const k of retKs(it)) if (it.path[k][1] > a && it.path[k][1] <= b) return true; return false; };
  const waitedPast = it => (it.a.door_to_provider != null && it.a.door_to_provider > it.a.target) || it.a.waited_until_left > it.a.target;
  const inZones = (it, t, zs) => zs.includes(it.path[DotFlow.segAt(it.path, t)][0]);

  // ---------------------------------------------------------------- colour modes, grouped by layer like Studio's field tree
  // A mode reads its field (colors_by): a step series as it stands at t, a linear series interpolated, else the patient's attribute.
  const valueOf = f => FIELD[f].series === 'step' ? (it, t) => DotFlow.stepAt(it.s[f], t) : FIELD[f].series === 'linear' ? (it, t) => DotFlow.linAt(it.s[f], t) : it => String(it.a[f]);
  const STATUS = catsOf('status');
  const catMode = (id, label, group, layers, cats, value, why) => {
    const idx = Object.fromEntries(cats.map((c, i) => [c.v, i]));
    return { id, label, group, layers, cats, value, why, order: v => idx[v] ?? 99, color: v => (cats[idx[v]] || { col: '#999' }).col, ring: v => !!(cats[idx[v]] || {}).ring, hollow: v => !!(cats[idx[v]] || {}).hollow };
  };
  const COLOR = T('colormodes').map(m => {
    const layers = list(m.layer), group = LAYERS[layers[0]].name;
    if (!m.ramp) return catMode(m.mode, m.label, group, layers, catsOf(m.mode), valueOf(m.field), m.why);
    // a continuous mode: its ramp's stops (r,g,b, low to high) and the value its top stands for (log scale) are rows too
    const st = list(m.ramp).map(s => s.split(',').map(Number)), top = m.ramp_max, n = st.length - 1;
    const ramp = x => { const p = Math.max(0, Math.min(1, x)) * n, i = Math.min(n - 1, Math.floor(p)), f = p - i; return `rgb(${st[i].map((a, j) => Math.round(a + (st[i + 1][j] - a) * f))})`; };
    const X = v => Math.log10(1 + v) / Math.log10(1 + top);
    return { id: m.mode, label: m.label, group, layers, value: valueOf(m.field), color: v => ramp(X(v)), order: v => v, ramp: st.map((_, i) => ramp(i / n)), rampLabels: list(m.ramp_labels), why: m.why };
  });
  // how each size mode turns its field into a radius (the rows say which modes there are, their words and layers)
  const RADIUS = {
    none: () => () => 3.1,
    cost: () => (it, t) => Math.min(12, 2.2 + 0.042 * Math.sqrt(DotFlow.linAt(it.s.allowed, t))),
    paid: () => (it, t) => Math.min(12, 2.2 + 0.042 * Math.sqrt(DotFlow.linAt(it.s.allowed, t) * it.a.ratio)),
    age: () => it => 1.8 + it.a.age / 22,
  };
  const SIZE = T('sizemodes').map(m => clean({ id: m.mode, label: m.label, layers: list(m.layer), radius: (RADIUS[m.mode] || RADIUS.none)(), note: m.note }));
  const FOCUS = T('focuses').map(f => clean({ id: f.focus, label: f.label, why: f.why }));
  function focus(f, it, t) {
    if (f === 'all') return true;
    if (f.startsWith('ch:')) return it.a.channel === f.slice(3);
    if (f === 'returns') return it.a.returns > 0;
    if (f === 'bounce') return it.a.ret === 'Bounced back after early step-down';
    if (f === 'waited') return waitedPast(it);
    if (f === 'admitted') return it.path.some(p => p[0] === 'ward' || p[0] === 'icu');
    if (f === 'skipped') return !it.a.seen_er;
    return true;
  }

  // ---------------------------------------------------------------- KPIs
  const KPIS = T('kpis');
  function kpis(api, t) {
    let er = 0, hosp = 0, back = 0, bounce = 0, cost = 0;
    // t is the shared clock; each patient's own time is api.tOf(it, t) (the same on the aligned clock, wall time minus their start on the calendar)
    // on the calendar: returns and money counted from Monday 00:00 (the lead-in week's people are in the ER and beds, but
    // what they did before Monday is not counted)
    const tOf = api.tOf || ((it, t) => t), wall = api.state.clockMode === 'wall';
    api.items.forEach(it => {
      const ti = tOf(it, t), t0 = wall ? tOf(it, 0) : -Infinity, z = it.path[DotFlow.segAt(it.path, ti)][0];
      if (ZL[z].group === 'er') er++; else if (ZL[z].group === 'hosp') hosp++;
      if (returnedIn(it, t0, ti)) { back++; if (it.a.ret === 'Bounced back after early step-down') bounce++; }
      cost += DotFlow.linAt(it.s.allowed, ti) - (wall ? DotFlow.linAt(it.s.allowed, t0) : 0);
    });
    // the tiles, their words, colours and Show links are kpi objects; the numbers are computed here, by the tile's id
    const V = { er, hosp, back, bounce, cost: moneyBig(cost) }, n = api.items.length;
    return KPIS.filter(k => k.kpi in V).map(k => clean({ v: V[k.kpi], label: wall && k.label_wall ? k.label_wall : k.label, title: fill(wall && k.title_wall ? k.title_wall : k.title, { n }) || undefined,
      focus: k.focus, col: k.color }));
  }

  // ---------------------------------------------------------------- cards
  // a card row's words and layer colour come from its cardrow object (payer is in both layers: half and half)
  const CARD = Object.fromEntries(T('cardrows').map(r => [r.row, r]));
  const row = (key, v) => `<div class="dfv-r"><i style="background:${layerCol(CARD[key].layer)}"></i><span>${CARD[key].label}</span><b>${v}</b></div>`;
  const TICKS = T('ticks'), RIBBON = TICKS.filter(k => k.on_ribbon === '1').map(k => [k.t, k.label]);
  function ribbon(it, t, clock) {
    const W = 304, H = 30, P = it.path, x = u => 2 + Math.max(0, u) * (W - 4);
    let s = '';
    for (let k = 0; k < P.length; k++) {
      const a = Math.max(0, P[k][1]), b = k + 1 < P.length ? P[k + 1][1] : 43200; if (b <= 0) continue;
      const z = ZL[P[k][0]], x0 = x(clock.u(a)), x1 = x(clock.u(b));
      s += `<rect x="${x0.toFixed(1)}" y="8" width="${Math.max(1, x1 - x0).toFixed(1)}" height="10" fill="${GCOL[z.group]}" stroke="#fff" stroke-width=".6"><title>${z.label}</title></rect>`;
      if (isReturn(it, k) && !isReturn(it, k - 1)) s += `<path d="M${x0.toFixed(1)} 2 l4 5 l-8 0 z" fill="${RET}"/>`;
    }
    const nx = x(clock.u(Math.max(0, t)));
    s += `<line x1="${nx}" x2="${nx}" y1="4" y2="22" stroke="#1c1c21" stroke-width="1.5"/>`;
    RIBBON.forEach(([tt, l]) => { const xx = x(clock.u(tt)); s += `<text x="${Math.min(W - 12, Math.max(8, xx))}" y="29" font-size="8.5" fill="#76767f" text-anchor="middle">${l}</text>`; });
    return `<svg width="${W}" height="${H}" style="display:block;margin-top:6px">${s}</svg>`;
  }
  function itemCard(it, t, api) {
    const a = it.a, esc = api.esc, k = DotFlow.segAt(it.path, t), z = ZL[it.path[k][0]], st = DotFlow.stepAt(it.s.status, t);
    const sc = STATUS.find(s => s.v === st) || STATUS[0], al = DotFlow.linAt(it.s.allowed, t);
    const since = t - Math.max(0, it.path[k][1]);
    const d2p = a.door_to_provider == null ? (a.seen_er ? (a.waited_until_left != null ? `left unseen after ${esc(a.waited_until_left)} min` : 'not recorded') : 'not seen in the ER')
      : `${esc(a.door_to_provider)} min <span style="color:${waitedPast(it) ? '#b4372b' : '#1d7a4f'};font-weight:500">${waitedPast(it) ? '· past the ' + esc(a.target) + ' min target' : '· within target'}</span>`;
    const early = a.early ? ` · first ward stay ${esc(a.actual_days)} of an expected ${esc(a.exp_days)} days` : '';
    return `<h5>${esc(it.id)} <span class="dfv-chip" style="background:${sc.col}">${esc(sc.label.split(':')[0].split(',')[0])}</span></h5>
      <div class="dfv-small">${a.age === 0 ? 'Under 1' : esc(a.age)} · ${a.sex === 'F' ? 'female' : 'male'} · synthetic patient</div>
      <div style="margin-top:6px">
      ${row('now', t < 0 ? `Not here yet <span class="dfv-small">· first contact in ${dur(-t)}</span>` : `${esc(z.label)} <span class="dfv-small">for ${dur(Math.max(0, since))}</span>`)}
      ${row('via', esc(a.channel) + (a.referred ? ` <span class="dfv-small">· ${esc(a.referred.toLowerCase())}</span>` : ''))}
      ${row('acuity', `ESI ${esc(a.esi)}` + (a.seen_er ? ` <span class="dfv-small">· ER target ${esc(a.target)} min to a provider</span>` : ` <span class="dfv-small">· assessed at ${a.channel === 'Urgent care' ? 'urgent care' : 'the clinic'}</span>`))}
      ${row('condition', `${esc(a.dx)} <span class="dfv-small">${esc(a.dx_desc)}</span>`)}
      ${row('d2p', d2p)}
      ${row('outcome', esc(a.outcome) + `<span class="dfv-small">${esc(early)}</span>`)}
      ${row('back', `<span style="color:${a.returns ? '#b4372b' : 'inherit'}">${esc(a.ret)}</span>`)}
      ${row('clinicians', esc([a.pcp, a.ed_doc, a.attending].filter(Boolean).filter((v, i, s) => s.indexOf(v) === i).join(', ') || (a.channel === 'Urgent care' ? 'Urgent care team' : '—')))}
      ${row('payer', `${esc(a.payer === 'NONE' ? 'Self-pay' : a.payer)} <span class="dfv-small">· ${esc(a.plan)}</span>`)}
      ${row('allowed', `${money(al)} <span class="dfv-small">of ${money(a.allowed_total)} by day 30</span>`)}
      ${row('paid', `${money(al * a.ratio)} <span class="dfv-small">· paid ratio ${esc(a.ratio)}</span>`)}
      </div>${ribbon(it, t, api.clockA || api.clock)}
      <div class="dfv-small" style="margin-top:3px">${api.state.pin != null ? 'Pinned. Click anywhere on the map to let go.' : 'Click to pin this patient and follow the journey.'}</div>`;
  }
  function median(xs) { if (!xs.length) return null; const s = xs.slice().sort((a, b) => a - b), m = s.length >> 1; return s.length % 2 ? s[m] : (s[m - 1] + s[m]) / 2; }   /* both middle values when n is even, as pandas and Python do (AG2-08) */
  function zoneExtra(z, list, t, api) {
    let h = '';
    if (list.length) {
      const tOf = api.tOf || ((it, t) => t);
      const st = list.map(it => { const ti = tOf(it, t); return ti - Math.max(0, it.path[DotFlow.segAt(it.path, ti)][1]); });
      const rate = list.reduce((s, it) => { const ti = tOf(it, t), a = DotFlow.linAt(it.s.allowed, ti), b = DotFlow.linAt(it.s.allowed, ti + 60); return s + (b - a) * 24; }, 0);
      h += `<div style="margin-top:6px">${row('zone_median', dur(median(st)))}${rate > 0 ? row('zone_accruing', money(rate) + ' a day, all here now') : ''}</div>`;
    }
    const chMap = z.lane ? (z.base === 'in' ? [z.lane] : null) : ENTERS[z.id];
    if (chMap) {
      const s = channelStats(api).filter(r => chMap.includes(r.ch));
      h += `<div class="dfv-small" style="margin-top:8px">${WORDS.zone_wayin}</div>` + s.map(r =>
        `<div style="margin-top:3px"><b>${r.ch}</b> · ${r.n} patients · ${r.erPct}% to the ER · ${r.admPct}% admitted · ${r.backPct}% came back · median ${money(r.medAllowed)}</div>`).join('');
    }
    return h;
  }

  // ---------------------------------------------------------------- compare the ways in, and clues
  function channelStats(api) {
    if (api._chStats) return api._chStats;
    api._chStats = CH.map(c => {
      const I = api.items.filter(it => !it.lead && it.a.channel === c.v), n = I.length || 1;
      return {
        ch: c.v, short: (CH_META[c.v] && CH_META[c.v].short) || c.v, finaleLabel: (CH_META[c.v] && CH_META[c.v].finale_label) || c.v, col: c.col, n: I.length,
        erPct: Math.round(100 * I.filter(it => it.a.seen_er).length / n),
        admPct: Math.round(100 * I.filter(it => it.path.some(p => p[0] === 'ward' || p[0] === 'icu')).length / n),
        backPct: Math.round(100 * I.filter(it => it.a.returns > 0).length / n),
        medAllowed: median(I.map(it => it.a.allowed_total)) || 0,
        lowAcuity: Math.round(100 * I.filter(it => it.a.esi >= 4).length / n),
      };
    });
    return api._chStats;
  }
  // each clue's sentence is a clue object; the numbers that fill its {blanks} are computed here, by the clue's id
  const CLUES = T('clues');
  function clues(api) {
    const I = api.items.filter(it => !it.lead), pct = (a, b) => b ? Math.round(100 * a / b) : 0, V = {};
    const amb = I.filter(it => it.a.channel === 'Ambulance'), ambLow = amb.filter(it => it.a.esi >= 4);
    V.amb_low = { pct: pct(ambLow.length, amb.length), n: ambLow.length, of: amb.length };
    const uc = I.filter(it => it.a.channel === 'Urgent care'), ucHome = uc.filter(it => !it.a.seen_er);
    V.uc_home = { pct: pct(ucHome.length, uc.length), n: ucHome.length, of: uc.length };
    const boardTimes = []; I.forEach(it => it.path.forEach((p, k) => { if (p[0] === 'board' && it.path[k + 1] && (it.path[k + 1][0] === 'ward' || it.path[k + 1][0] === 'icu')) boardTimes.push(it.path[k + 1][1] - p[1]); }));
    const direct = I.filter(it => it.a.outcome.startsWith('Direct'));
    V.direct = { n: direct.length, board: dur(median(boardTimes) || 0) };
    const early = I.filter(it => it.a.early), ontime = I.filter(it => it.a.actual_days != null && !it.a.early);
    const eb = early.filter(it => it.a.returns > 0), ob = ontime.filter(it => it.a.returns > 0);
    V.early_back = { pct: pct(eb.length, early.length), n: eb.length, of: early.length, pct2: pct(ob.length, ontime.length) };
    // first ER visit only, by ER arrival hour; anyone who left unseen counts as waiting until they left
    const wt = it => it.a.door_to_provider != null ? it.a.door_to_provider : it.a.waited_until_left;
    const w3 = I.filter(it => it.a.esi === 3 && it.a.er_hour != null && wt(it) != null);
    const peak = w3.filter(it => it.a.er_hour >= 11 && it.a.er_hour < 21).map(wt), off = w3.filter(it => it.a.er_hour < 11 || it.a.er_hour >= 21).map(wt);
    V.esi3_peak = { peak: median(peak), off: median(off) };
    return CLUES.filter(c => V[c.clue]).map(c => fill(c.say, V[c.clue]));
  }
  function sidePanel(api) {
    const S = channelStats(api), mx = k => Math.max(...S.map(r => r[k])) || 1;
    const cell = (v, m, col) => `<td style="padding:3px 2px;white-space:nowrap"><span style="display:inline-block;width:28px;text-align:right;font-variant-numeric:tabular-nums">${v}%</span> <i style="display:inline-block;vertical-align:middle;height:6px;border-radius:3px;background:${col};width:${Math.max(2, 18 * v / m)}px"></i></td>`;
    const short = Object.fromEntries(CH.map(c => [c.v, (CH_META[c.v] && CH_META[c.v].short) || c.v]));
    return `<div class="dfv-card"><h4>${WORDS.side_title}</h4>
      <table style="width:100%;border-collapse:collapse;font-size:11.5px">
      <tr style="color:var(--dfv-muted);font-size:10.5px;text-align:left"><th style="font-weight:600">First way in</th><th style="font-weight:600;text-align:right">n</th><th style="font-weight:600;padding-left:6px">to ER</th><th style="font-weight:600">admitted</th><th style="font-weight:600">back</th></tr>
      ${S.map(r => `<tr class="dfv-chrow" data-ch="${r.ch}" style="cursor:pointer;${api.state.focus === 'ch:' + r.ch ? 'background:#eeecff' : ''}" title="Show only ${r.ch}: ${r.n} patients, median ${money(r.medAllowed)} allowed by day 30">
        <td style="padding:3px 2px;white-space:nowrap"><span style="display:inline-block;width:8px;height:8px;border-radius:50%;background:${r.col};margin-right:4px"></span>${short[r.ch] || r.ch}</td><td style="text-align:right;color:var(--dfv-muted)">${r.n}</td>
        ${cell(r.erPct, 100, CARE)}${cell(r.admPct, mx('admPct'), CARE)}${cell(r.backPct, mx('backPct'), RET)}</tr>`).join('')}
      </table><div class="dfv-note">${WORDS.side_click}</div>
      <div style="font-size:11px;color:var(--dfv-muted);margin:8px 0 3px">${WORDS.side_caveat}</div>
      <ul style="margin:0;padding-left:16px;font-size:11.5px;display:flex;flex-direction:column;gap:3px">${clues(api).map(c => `<li>${c}</li>`).join('')}</ul></div>`;
  }
  // ---------------------------------------------------------------- the calendar week: everyone on wall time, Monday 00:00 to Sunday 24:00
  const DAYN = ['Mon', 'Tue', 'Wed', 'Thu', 'Fri', 'Sat', 'Sun'], DAYL = ['Monday', 'Tuesday', 'Wednesday', 'Thursday', 'Friday', 'Saturday', 'Sunday'];
  const WEEK = 7 * 1440;
  const hhmm = m => String(Math.floor(m / 60)).padStart(2, '0') + ':' + String(Math.floor(m % 60)).padStart(2, '0');
  function weekFmt(t, u) {
    if (u < 0) return ['Sunday night', 'the week before is still in the ER and beds'];
    const T = Math.min(t, WEEK - 1), d = Math.floor(T / 1440);
    return [DAYN[d] + ' ' + hhmm(T % 1440), DAYL[d] + ' · real time'];
  }
  // night: fully dark 23:00-05:00, fading in from 20:00 and out by 07:00
  // night: dark 22:00-05:00, fading in from 20:00 and out by 07:00; the strip shades 21:00-06:00, the middle of both fades
  function night(t) { const h = ((t % 1440) + 1440) % 1440 / 60; return h >= 22 || h < 5 ? 1 : h >= 20 ? (h - 20) / 2 : h < 7 ? (7 - h) / 2 : 0; }
  // where an item was at wall time T, and its door arrivals in wall time
  const zoneAtWall = (it, T) => it.path[DotFlow.segAt(it.path, T - it.start)][0];
  function weekGrids(items) {
    const arr = Array.from({ length: 7 }, () => new Array(24).fill(0)), crowd = Array.from({ length: 7 }, () => new Array(24).fill(0));
    items.forEach(it => {
      it.path.forEach(p => { if (p[0] === 'door') { const T = p[1] + it.start; if (T >= 0 && T < WEEK) arr[Math.floor(T / 1440)][Math.floor(T % 1440 / 60)]++; } });
      for (let d = 0; d < 7; d++) for (let h = 0; h < 24; h++) { const T = d * 1440 + h * 60 + 30; if (T >= it.start && ZL[zoneAtWall(it, T)].group === 'er') crowd[d][h]++; }
    });
    return { arr, crowd };
  }
  function heat(grid, col, label, unit) {
    const mx = Math.max(...grid.flat()) || 1, mn = 0; let best = [0, 0];
    const avg = grid[0].map((_, h) => grid.reduce((a, r) => a + r[h], 0) / grid.length), am = Math.max(...avg) || 1;
    grid.forEach((r, d) => r.forEach((v, h) => { if (v > grid[best[0]][best[1]]) best = [d, h]; }));
    const cells = grid.map((r, d) => `<div style="display:flex;align-items:center;gap:4px"><span style="width:26px;font-size:10.5px;color:#76767f">${DAYN[d]}</span><div style="display:grid;grid-template-columns:repeat(24,1fr);gap:1px;flex:1">${r.map((v, h) =>
      `<i title="${DAYN[d]} ${String(h).padStart(2, '0')}:00, ${v} ${unit}" style="height:11px;border-radius:2px;background:${col};opacity:${(0.08 + 0.92 * (v - mn) / Math.max(1, mx - mn)).toFixed(2)}"></i>`).join('')}</div></div>`).join('');
    const avgRow = `<div style="display:flex;align-items:flex-end;gap:4px;margin-bottom:2px"><span style="width:26px;font-size:10px;color:#76767f">avg</span><div style="display:grid;grid-template-columns:repeat(24,1fr);gap:1px;flex:1;align-items:end;height:18px">${avg.map((v, h) =>
      `<i title="${String(h).padStart(2, '0')}:00, ${v.toFixed(1)} ${unit} on an average day" style="height:${Math.max(1, 18 * v / am).toFixed(1)}px;background:${col};border-radius:1px"></i>`).join('')}</div></div>`;
    return `<div style="font-size:11.5px;font-weight:600;margin:8px 0 3px">${label} <span style="font-weight:400;color:#76767f">· busiest ${DAYN[best[0]]} ${String(best[1]).padStart(2, '0')}:00 (${grid[best[0]][best[1]]})</span></div>
      ${avgRow}<div style="display:flex;flex-direction:column;gap:1px">${cells}</div>
      <div style="display:flex;justify-content:space-between;margin-left:30px;font-size:9.5px;color:#76767f"><span>00</span><span>06</span><span>12</span><span>18</span><span>24</span></div>`;
  }
  function weekFinale(api) {
    const g = api._week || (api._week = weekGrids(api.items));
    const byDay = DAYN.map((d, i) => api.items.filter(it => !it.lead && Math.floor(it.start / 1440) === i).length);
    return `<div style="font-size:11px;letter-spacing:.5px;text-transform:uppercase;color:#76767f;font-weight:700">${WORDS.week_title}</div>
      <div style="font-size:12px;color:#45454d;margin:2px 0 2px">${WORDS.week_sub}</div>
      ${heat(g.arr, RET, WORDS.week_arrivals, 'arrivals')}${heat(g.crowd, FIN, WORDS.week_crowd, 'in the ER')}
      <div style="font-size:11px;color:#45454d;margin-top:7px">First contacts by day: ${byDay.map((n, i) => `${DAYN[i]} <b>${n}</b>`).join(' · ')}</div>
      <div style="font-size:11px;color:#76767f;margin-top:5px">${WORDS.week_note}</div>`;
  }
  // captions are beat objects on their clock; the calendar week's {blanks} are filled from the data
  const BEATS = T('beats'), beat = (b, v) => clean({ t0: b.t0, t1: b.t1, text: fill(b.text, v), lanes: b.lanes, focus: b.focus });
  // captions from the data: when arrivals peak, when the ER is fullest and emptiest on an average day
  function weekBeats(items) {
    const g = weekGrids(items), avg = G => G[0].map((_, h) => G.reduce((a, r) => a + r[h], 0) / 7);
    const A = avg(g.arr), C = avg(g.crowd), top = v => v.indexOf(Math.max(...v)), low = v => v.indexOf(Math.min(...v));
    const h2 = h => String(h).padStart(2, '0') + ':00', aPk = top(A), cPk = top(C), cLo = low(C);
    const part = h => h < 5 ? 'the small hours' : h < 12 ? 'the morning' : h < 17 ? 'the afternoon' : h < 21 ? 'the evening' : 'late evening';
    const V = { arr_peak: h2(aPk), crowd_part: part(cPk), crowd_peak: h2(cPk), crowd_low: h2(cLo) };
    return BEATS.filter(b => b.clock === 'wall').map(b => beat(b, V));
  }
  const CLOCK = Object.fromEntries(T('clocks').map(c => [c.clock, c])), CW = CLOCK.wall, CA = CLOCK.aligned;
  const WALL = {
    label: CW.label, title: CW.title, toast: CW.toast, stripHeight: CW.strip_height,
    censusLabelShort: CW.census_label_short, why: CW.why, horizon: WEEK, pre: CW.pre, preMinutes: CW.pre_minutes,
    censusExclude: ['community'], censusOrder: ['lower', 'hosp', 'ways', 'er'], censusLine: { group: 'er', col: '#c8452f' }, censusLabel: CW.census_label,
    offset: it => it.start, format: weekFmt, night, loopSeconds: CW.loop_seconds, holdEnd: CW.hold_end, finale: weekFinale, finaleAt: CW.finale_at,
    ticks: [].concat(...DAYN.map((d, i) => [[i * 1440, ''], [i * 1440 + 720, d]]), [[WEEK, '']]),
    shade: Array.from({ length: 8 }, (_, d) => [d * 1440 - 180, d * 1440 + 360]),
    beats: null,   // written from the data in config(): see weekBeats
  };

  // ---------------------------------------------------------------- find: id, diagnosis, condition, payer, plan, clinician, way in
  function search(it, q) {
    const a = it.a;
    if (!it._q) it._q = [it.id, a.dx, a.dx_desc, a.cond, a.payer === 'NONE' ? 'self-pay' : a.payer, a.plan, a.pcp, a.ed_doc, a.attending, a.channel, a.snf_name, a.xfer_name, a.facility]
      .filter(Boolean).join(' · ').toLowerCase();
    const m = /^(?:syn-?)?0*(\d{1,4})$/.exec(q.replace(/\s+/g, ''));
    if (m) return /^SYN-\d+$/.test(it.id) && +it.id.slice(4) === +m[1];   // week patients' ids; lead-in ids are SYN-L...
    return it._q.includes(q);
  }

  // ---------------------------------------------------------------- the finale: how each way in's month went
  // One outcome per patient, the most serious first, so each row's bar adds up to everyone who came in that way.
  const END = T('outcomes').map(o => ({ id: o.outcome, label: o.label, col: o.color }));
  // "Home" is where the patient lives: a nursing facility's residents go back to it, and that counts as home.
  function endOf(it) {
    if (it.a.returns > 0) return 'back';
    const P = it.path, origin = P[0][0], last = P[P.length - 1][0], after = P.slice(1).map(p => p[0]);
    if (last !== origin || after.includes('xfer') || (origin !== 'snf' && after.includes('snf'))) return 'lower';
    if (after.includes('ward') || after.includes('icu')) return 'adm';
    if (it.a.outcome.startsWith('Left')) return 'lwbs';
    return it.a.seen_er ? 'erhome' : 'noer';
  }
  function finale(api) {
    const rows = channelStats(api).map(r => {
      const I = api.items.filter(it => !it.lead && it.a.channel === r.ch), c = {};
      I.forEach(it => { const e = endOf(it); c[e] = (c[e] || 0) + 1; });
      return { ...r, c, sum: I.reduce((s, it) => s + it.a.allowed_total, 0) };
    });
    const total = rows.reduce((s, r) => s + r.sum, 0);
    // counts are written in the segments wide enough to hold them (and in each segment's title), so touch screens get them too
    const bar = r => `<div style="display:flex;height:15px;border-radius:5px;overflow:hidden;background:#eee;min-width:90px">${END.filter(e => r.c[e.id]).map(e => `<i title="${e.label}: ${r.c[e.id]} of ${r.n}" style="flex:${r.c[e.id]};background:${e.col};font:600 9.5px/15px Inter,system-ui,sans-serif;font-style:normal;color:#1c1c21cc;text-align:center;overflow:hidden">${r.c[e.id] / r.n >= 0.09 ? r.c[e.id] : ''}</i>`).join('')}</div>`;
    return `<div style="font-size:11px;letter-spacing:.5px;text-transform:uppercase;color:#76767f;font-weight:700">${WORDS.finale_title}</div>
      <div style="font-size:12px;color:#45454d;margin:2px 0 8px">${WORDS.finale_sub}</div>
      <table style="width:100%;border-collapse:collapse;font-size:12px">
      <tr style="color:#76767f;font-size:10.5px;text-align:left"><th style="font-weight:600">First way in</th><th style="font-weight:600">30-day journeys</th><th style="font-weight:600;text-align:right">median</th><th style="font-weight:600;text-align:right">all</th></tr>
      ${rows.map(r => `<tr><td style="padding:3px 6px 3px 0;white-space:nowrap"><span style="display:inline-block;width:8px;height:8px;border-radius:50%;background:${r.col};margin-right:4px"></span>${r.finaleLabel} <span style="color:#76767f">${r.n}</span></td>
        <td style="width:100%;padding:3px 0">${bar(r)}</td><td style="text-align:right;padding-left:6px;white-space:nowrap">${money(r.medAllowed)}</td><td style="text-align:right;padding-left:6px;white-space:nowrap;color:${FIN};font-weight:600">${moneyBig(r.sum)}</td></tr>`).join('')}
      </table>
      <div style="display:flex;flex-wrap:wrap;gap:2px 10px;font-size:11px;color:#45454d;margin-top:7px">${END.map(e => `<span><s style="display:inline-block;width:8px;height:8px;border-radius:2px;background:${e.col};margin-right:3px;text-decoration:none"></s>${e.label}</span>`).join('')}</div>
      <div style="font-size:11px;color:#76767f;margin-top:6px">${say('finale_note', { visit: money(+SET.visit_allowed), total: moneyBig(total), n: api.items.filter(it => !it.lead).length })}</div>`;
  }

  function onSide(api, side) {
    side.querySelectorAll('.dfv-chrow').forEach(tr => tr.onclick = () => api.set({ focus: api.state.focus === 'ch:' + tr.dataset.ch ? 'all' : 'ch:' + tr.dataset.ch }));
  }

  function config(data) {
    const n = {}; data.items.forEach(it => n[it.a.channel] = (n[it.a.channel] || 0) + 1);
    LANES.forEach(l => l.sub = (n[l.ch] || 0) + ' patients');
    return {
      data, title: data.title, subtitle: data.subtitle, zones: ZONES, groups: GROUPS, layers: LAYERS,
      width: +SET.width, height: +SET.height, loopSeconds: CA.loop_seconds, holdEnd: CA.hold_end, transit: +SET.transit, returnColor: RET,
      narrow: PORTRAIT, layouts: [LANE_LAYOUT], wall: data.items.length && data.items[0].start != null ? { ...WALL, beats: weekBeats(data.items) } : null,
      // the lead-in week's patients are background on the calendar clock only
      inMode: (it, m) => m === 'wall' || !it.lead, search, searchHint: WORDS.search_hint,
      finale, finaleAt: CA.finale_at,
      clock: {
        // log time to day 10 (90% of the loop), then days 10 to 30 run straight through in the last tenth (clock:aligned's rows)
        tau: CA.tau, horizon: data.horizon, pre: CA.pre, preMinutes: CA.pre_minutes, label: CA.label, toast: CA.toast, why: CA.why, format: clockFmt,
        knee: { t: CA.knee_t, u: CA.knee_u }, kneeLabel: CA.knee_label,
        ticks: TICKS.filter(k => k.clock === 'aligned').map(k => [k.t, k.label]),
      },
      colorModes: COLOR, sizeModes: SIZE, focusModes: FOCUS, focus, isReturn, kpis, itemCard, zoneExtra, sidePanel, onSide,
      // anyone who has come back keeps a dashed coral ring for the rest of the month
      mark: (it, t) => returnedBy(it, t) ? RET : null,
      // a thin ring around every crowd shows the mix of one colour mode's values (setting:zone_ring: the ways in), so the intakes stay visible all month
      zoneRing: (() => { const m = SET.zone_ring, f = (T('colormodes').find(c => c.mode === m) || {}).field; return { field: f, value: it => it.a[f], cats: catsOf(m) }; })(),
      captionAt: [24, 534],
      // beats in clock minutes (the clock decides where they fall); lanes: alternative wording for the swim-lane layout
      beats: BEATS.filter(b => b.clock === 'aligned').map(b => beat(b)),
      defaults: { color: SET.default_color, size: SET.default_size },
      footnote: say('footnote', { n: data.items.length }),
    };
  }
  root.TriageJourneys = { config, ZONES, GROUPS, endOf, weekGrids };
})(typeof window !== 'undefined' ? window : globalThis);
