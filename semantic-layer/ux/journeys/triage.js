// SPDX-License-Identifier: Apache-2.0
// Patient journeys (DRAFT): the healthcare config for the DotFlow viz type. SYNTHETIC data from make_journeys.py.
// Zones, fields, colours and cards live here; dotflow.js knows nothing about healthcare.
// Field layers follow Studio: Finance indigo, Care coral; payer is a conformed dimension both layers share.
(function (root) {
  'use strict';
  const FIN = '#4b3fd1', CARE = '#e76f51', RET = '#e76f51';
  const LAYERS = { care: { name: 'Care layer', col: CARE }, fin: { name: 'Finance layer', col: FIN } };
  const ZONES = [
    { id: 'home', label: 'Home', x: 88, y: 300, group: 'community', ax: .6, ay: 1.45, gap: .2, fade: .5, shrink: .45, minR: 34, note: 'Back in the community. Dots here are drawn smaller and lighter so the crowd fits.' },
    { id: 'amb', label: 'Ambulance', x: 238, y: 108, group: 'ways', note: 'Arriving by ambulance, from home or from a nursing facility, so it counts more people than the 115 whose first way in was an ambulance from home.' },
    { id: 'walk', label: 'Walk-in', x: 238, y: 212, group: 'ways', note: 'Arriving at the ER on foot or by car, including people sent by urgent care or a clinic.' },
    { id: 'uc', short: 'Urgent care', label: 'Urgent care', x: 238, y: 345, group: 'ways', note: 'Most are treated here and go home. Some are sent on to the ER.' },
    { id: 'clinic', short: 'Clinic', label: 'Clinic appointment', x: 238, y: 470, group: 'ways', note: 'Same-day appointments with a primary care doctor. A few are admitted straight to a ward.' },
    { id: 'door', short: 'Triage', label: 'Door and triage', x: 362, y: 200, group: 'er', note: 'Through the ER door (ambulances arrive 12-28 minutes after the call). Registered and triaged: an acuity level (ESI 1 most urgent to 5) sets the target time to see a provider.' },
    { id: 'wait', short: 'Waiting', label: 'Waiting room', x: 420, y: 405, group: 'er', labelBelow: true, note: 'Waiting for a treatment bay. Timed from the door: amber past the acuity target, red at twice it. ESI 1 is red at once.' },
    { id: 'treat', short: 'Treatment', label: 'Treatment bays', x: 512, y: 222, group: 'er', note: 'Seen by the ER team (16 bays and 4 fast-track chairs in the simulation). On the first-contact clock a week of arrivals shares one clock here, so the map shows more dots than bays. On the calendar clock it is the crowd at that hour, which can still pass the bays: returns skip the queue.' },
    { id: 'tests', short: 'Tests', label: 'Imaging and labs', x: 592, y: 96, group: 'er', note: 'A side trip during treatment.' },
    { id: 'board', label: 'Boarding', x: 596, y: 410, group: 'er', labelBelow: true, note: 'Admitted but still in the ER, waiting for a bed. Amber after 2 hours, red after 6.' },
    { id: 'icu', label: 'ICU', x: 732, y: 124, group: 'hosp', note: 'Intensive care. Priced at twice the general inpatient day: a synthetic uplift.' },
    { id: 'ward', label: 'Ward', x: 732, y: 275, group: 'hosp', note: 'An inpatient bed. Its expected length of stay depends on the condition.' },
    { id: 'obs', short: 'Obs.', label: 'Observation', x: 732, y: 455, group: 'hosp', note: 'About a day of watching before deciding: home or admit.' },
    { id: 'xfer', short: 'Transfer', label: 'Another hospital', x: 905, y: 118, group: 'lower', note: 'Transferred out, for example for psychiatric care.' },
    { id: 'snf', short: 'Nursing', label: 'Nursing facility', x: 905, y: 330, group: 'lower', note: 'A lower level of care after a hospital stay, or where someone lives.' },
  ];
  const ZL = Object.fromEntries(ZONES.map(z => [z.id, z]));
  const GROUPS = [
    { id: 'community', short: 'Home', label: 'Community', x0: 12, x1: 166, tint: '#f4f3ef', fill: '#e2e0d8' },
    { id: 'ways', short: 'Ways in', label: 'Ways in', x0: 174, x1: 302, tint: '#f3f2fb', fill: '#cfcaf2' },
    { id: 'er', short: 'ER', label: 'Emergency department', x0: 310, x1: 646, tint: '#fdf3ef', fill: '#f2b8a6' },
    { id: 'hosp', short: 'Hospital', label: 'Hospital', x0: 654, x1: 812, tint: '#f2f1fb', fill: '#a9a2e8' },
    { id: 'lower', short: 'Lower care', label: 'Lower care and elsewhere', x0: 820, x1: 988, tint: '#f6f4ec', fill: '#d9cfae' },
  ];
  const GCOL = Object.fromEntries(GROUPS.map(g => [g.id, g.fill]));
  const CHCOL = { 'Walk-in': '#3a8fd6', Ambulance: '#d1495b', 'Urgent care': '#2a9d8f', 'Clinic appointment': '#8f6bd6', 'Nursing facility': '#d99a1e' };

  // ---------------------------------------------------------------- portrait: the same map turned so it flows top to bottom (phones)
  const PORTRAIT = {
    width: 560, height: 1000, flow: 'y', fitHeight: false, captionAt: [16, 988],
    zones: ZONES.map(z => ({ ...z, x: z.y, y: z.x, ax: z.ay, ay: z.ax, labelBelow: false, ...(z.id === 'home' ? { y: 96, ax: 1.75, ay: .48 } : {}) })),
    groups: GROUPS.map(g => ({ ...g, label: g.short, x0: 12, x1: 548, y0: g.x0, y1: g.x1 })),
  };

  // ---------------------------------------------------------------- swim-lanes: one row per way in, the same stages as columns
  // A lane is the way the patient FIRST came in, so a walk-in who later comes back by ambulance stays in the walk-in row.
  const LANE_W = [['Ambulance', 1], ['Walk-in', 1.5], ['Urgent care', 1.1], ['Clinic appointment', 1], ['Nursing facility', .72]];
  const COLS = [
    { id: 'home', x: 66, label: 'Home', of: ['home'], ax: 1.45, ay: .6, shrink: .36, gap: .2, fade: .5, minR: 12 },
    { id: 'in', x: 170, label: 'Way in', of: ['amb', 'walk', 'uc', 'clinic'] },
    { id: 'door', x: 252, label: 'Triage', of: ['door'] },
    { id: 'wait', x: 330, label: 'Waiting', of: ['wait'] },
    { id: 'treat', x: 430, label: 'Treatment', short: 'Treat', of: ['treat', 'tests'], ax: 1.15, ay: 1 },
    { id: 'board', x: 530, label: 'Boarding', short: 'Board', of: ['board'] },
    { id: 'obs', x: 612, label: 'Observation', short: 'Obs.', of: ['obs'] },
    { id: 'ward', x: 700, label: 'Ward or ICU', short: 'Ward', of: ['ward', 'icu'], ax: 1.2 },
    { id: 'snf', x: 815, label: 'Nursing facility', short: 'Nursing', of: ['snf'], ax: 1.2 },
    { id: 'xfer', x: 925, label: 'Other hospital', short: 'Transfer', of: ['xfer'] },
  ];
  const COL_OF = {}; COLS.forEach(c => c.of.forEach(z => COL_OF[z] = c));
  const LANES = (() => {
    const top = 66, bot = 640, sum = LANE_W.reduce((a, l) => a + l[1], 0); let y = top;
    return LANE_W.map(([ch, w]) => { const h = (bot - top) * w / sum, l = { ch, label: ch, short: ch === 'Clinic appointment' ? 'Clinic' : ch === 'Nursing facility' ? 'Nursing fac.' : ch, col: CHCOL[ch], y0: y, y1: y + h }; y += h; return l; });
  })();
  const LANE_ZONES = [];
  LANES.forEach(ln => COLS.forEach(c => {
    const z0 = ZL[c.of[0]];
    LANE_ZONES.push({
      id: c.id + '|' + ln.ch, base: c.id, lane: ln.ch, label: `${c.label} · ${ln.ch}`, x: c.x, y: (ln.y0 + ln.y1) / 2 + (c.id === 'home' ? 8 : 6),
      group: z0.group, ax: c.ax || .85, ay: c.ay || 1.1, gap: c.gap ?? .45, fade: c.fade, shrink: c.shrink || .66, minR: c.minR || 8, countOnly: true,
      note: c.of.map(id => ZL[id].note).join(' '),
    });
  }));
  const LANE_GROUPS = [
    { id: 'community', short: 'Home', label: 'Community', x0: 12, x1: 120 }, { id: 'ways', short: 'Ways in', label: 'Ways in', x0: 126, x1: 212 },
    { id: 'er', short: 'ER', label: 'Emergency department', x0: 218, x1: 574 }, { id: 'hosp', short: 'Hospital', label: 'Hospital', x0: 580, x1: 752 },
    { id: 'lower', short: 'Lower care', label: 'Lower care and elsewhere', x0: 758, x1: 988 },
  ].map(g => ({ ...g, tint: GROUPS.find(x => x.id === g.id).tint, y0: 14, y1: 644 }));
  const LANE_LAYOUT = {
    id: 'lanes', label: 'Lanes by way in', why: 'One row per way in, so the intakes can be compared stage by stage',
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
  const RETURN_ZONES = new Set(['amb', 'walk', 'door']);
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
  const STATUS = [
    { v: 'ok', label: 'On track', col: '#1f9d55' },
    { v: 'watch', label: 'Delayed: past a target, or left unseen', col: '#e3a008' },
    { v: 'early', label: 'Stepped down early (first week after)', col: '#d9822b', hollow: true },
    { v: 'danger', label: 'Danger: very sick, waiting far too long, or came back', col: '#d42a3c', ring: true },
  ];
  const ESI = [1, 2, 3, 4, 5].map((v, i) => ({ v: String(v), label: 'ESI ' + v + ['  most urgent', '', '', '', '  least urgent'][i], col: ['#8e0c25', '#d6452f', '#f19b4c', '#6aa5cf', '#2f6aa8'][i] }));
  const CH = [
    { v: 'Walk-in', col: '#3a8fd6' }, { v: 'Ambulance', col: '#d1495b' }, { v: 'Urgent care', col: '#2a9d8f' },
    { v: 'Clinic appointment', col: '#8f6bd6' }, { v: 'Nursing facility', col: '#d99a1e' }].map(c => ({ ...c, label: c.v }));
  const COND = ['Heart', 'Breathing', 'Injury', 'Infection', 'Chest pain', 'Chronic', 'Mental health', 'Pain', 'Minor illness']
    .map((v, i) => ({ v, label: v, col: ['#b8336a', '#3f88c5', '#e07a1f', '#7a9e3a', '#d64550', '#6d597a', '#2a9d8f', '#b58b00', '#9aa0a8'][i] }));
  const RETC = [
    { v: 'No return', label: 'No return in 30 days', col: '#c3c3cb' },
    { v: 'Returned within 72 h', label: 'Back within 72 h of an ER visit', col: '#f4a261' },
    { v: 'Back to the ER after a stay', label: 'Back to the ER after a stay', col: '#e76f51' },
    { v: 'Bounced back after early step-down', label: 'Stepped down early, then back', col: '#9b1d20', ring: true },
  ];
  const PAYER = [{ v: 'BB', label: 'BB · commercial', col: '#0072B2' }, { v: 'HW', label: 'HW · Medicare Advantage', col: '#009E73' },
    { v: 'EC', label: 'EC · Medicaid', col: '#D08C00' }, { v: 'NONE', label: 'Self-pay', col: '#9a9aa3' }];
  const AGE = ['0', '1-17', '18-44', '45-64', '65+'].map((v, i) => ({ v, label: v === '0' ? 'Under 1' : v, col: ['#c7e9b4', '#7fcdbb', '#41b6c4', '#2c7fb8', '#253494'][i] }));
  const catMode = (id, label, group, layers, cats, value, why) => {
    const idx = Object.fromEntries(cats.map((c, i) => [c.v, i]));
    return { id, label, group, layers, cats, value, why, order: v => idx[v] ?? 99, color: v => (cats[idx[v]] || { col: '#999' }).col, ring: v => !!(cats[idx[v]] || {}).ring, hollow: v => !!(cats[idx[v]] || {}).hollow };
  };
  function ramp(x) {   // 0..1 -> light lavender to Finance indigo to deep ink
    const st = [[236, 235, 255], [140, 128, 235], [75, 63, 209], [29, 22, 96]], p = Math.max(0, Math.min(1, x)) * 3, i = Math.min(2, Math.floor(p)), f = p - i;
    const c = st[i].map((a, j) => Math.round(a + (st[i + 1][j] - a) * f)); return `rgb(${c})`;
  }
  const costX = v => Math.log10(1 + v) / Math.log10(1 + 60000);
  const COLOR = [
    catMode('status', 'Status now', 'Care layer', ['care'], STATUS, (it, t) => DotFlow.stepAt(it.s.status, t), 'Changes as things happen: green on track, amber delayed, a hollow dot for the week after an early step-down, red danger. Red dots also get a ring, so colour is not the only cue.'),
    catMode('esi', 'Acuity (ESI)', 'Care layer', ['care'], ESI, it => String(it.a.esi), 'Emergency Severity Index from triage (urgent care and clinic patients get the same scale).'),
    catMode('channel', 'Way in', 'Care layer', ['care'], CH, it => it.a.channel, 'How each patient first came in.'),
    catMode('cond', 'Condition', 'Care layer', ['care'], COND, it => it.a.cond, 'Grouped from the diagnosis code.'),
    catMode('ret', 'Came back?', 'Care layer', ['care'], RETC, it => it.a.ret, 'Whole-journey outcome within 30 days.'),
    catMode('payer', 'Payer', 'Finance layer', ['fin', 'care'], PAYER, it => it.a.payer, 'A conformed dimension both layers share, as in Studio.'),
    { id: 'allowed', label: 'Allowed so far', group: 'Finance layer', layers: ['fin'], value: (it, t) => DotFlow.linAt(it.s.allowed, t), color: v => ramp(costX(v)), order: v => v, ramp: [ramp(0), ramp(.33), ramp(.66), ramp(1)], rampLabels: ['$0', '$60k+ (log scale)'], why: 'Allowed amount accrued so far at store reference rates. Changes over time.' },
    catMode('age', 'Age band', 'Finance layer', ['fin'], AGE, it => it.a.age_band, 'Same bands as Studio’s age_band.'),
  ];
  const SIZE = [
    { id: 'none', label: 'Same size', layers: [], radius: () => 3.1 },
    { id: 'cost', label: 'Allowed so far', layers: ['fin'], radius: (it, t) => Math.min(12, 2.2 + 0.042 * Math.sqrt(DotFlow.linAt(it.s.allowed, t))), note: 'Dots grow as cost accrues: an ER visit, then every inpatient, ICU or nursing day.' },
    { id: 'paid', label: 'Expected paid so far', layers: ['fin'], radius: (it, t) => Math.min(12, 2.2 + 0.042 * Math.sqrt(DotFlow.linAt(it.s.allowed, t) * it.a.ratio)), note: 'Allowed × the payer’s paid ratio from the store’s lines. Self-pay stays small: no payer pays.' },
    { id: 'age', label: 'Age', layers: ['fin'], radius: it => 1.8 + it.a.age / 22 },
  ];
  const FOCUS = [
    { id: 'all', label: 'Everyone' },
    { id: 'returns', label: 'Came back', why: 'Anyone who returns to an ER door within 30 days.' },
    { id: 'bounce', label: 'Stepped down early, then back', why: 'Discharged well before the expected stay, to a nursing facility or home, then back to the ER.' },
    { id: 'waited', label: 'Waited past target', why: 'Door to provider longer than the acuity target.' },
    { id: 'admitted', label: 'Admitted' },
    { id: 'skipped', label: 'Not sent to the ER', why: 'Treated at urgent care or a clinic, or admitted directly from a clinic.' },
  ];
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
    return [
      wall ? { v: er, label: 'in the ER now', title: 'On the calendar clock this is the ER as it was at that hour' } : { v: er, label: 'in the ER*', title: '*A week of arrivals shares one clock, so this stacks seven days' }, { v: hosp, label: 'in a hospital bed' },
      { v: back, label: wall ? 'came back this week' : 'came back', focus: 'returns', col: RET },
      { v: bounce, label: 'early step-down, back', focus: 'bounce', col: '#9b1d20' },
      { v: moneyBig(cost), label: wall ? 'allowed this week' : 'allowed so far', col: FIN, title: wall ? 'Allowed from Monday 00:00 for everyone in view, including people from the week before (Finance layer)' : `Allowed so far for all ${api.items.length} synthetic patients (Finance layer)` },
    ];
  }

  // ---------------------------------------------------------------- cards
  const row = (layer, k, v) => `<div class="dfv-r"><i style="background:${layer === 'both' ? `linear-gradient(${FIN} 50%,${CARE} 50%)` : LAYERS[layer].col}"></i><span>${k}</span><b>${v}</b></div>`;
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
    [[0, 'start'], [60, '1h'], [1440, '1d'], [10080, '7d'], [43200, '30d']].forEach(([tt, l]) => { const xx = x(clock.u(tt)); s += `<text x="${Math.min(W - 12, Math.max(8, xx))}" y="29" font-size="8.5" fill="#76767f" text-anchor="middle">${l}</text>`; });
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
      ${row('care', 'Now', t < 0 ? `Not here yet <span class="dfv-small">· first contact in ${dur(-t)}</span>` : `${esc(z.label)} <span class="dfv-small">for ${dur(Math.max(0, since))}</span>`)}
      ${row('care', 'Came in via', esc(a.channel) + (a.referred ? ` <span class="dfv-small">· ${esc(a.referred.toLowerCase())}</span>` : ''))}
      ${row('care', 'Acuity', `ESI ${esc(a.esi)}` + (a.seen_er ? ` <span class="dfv-small">· ER target ${esc(a.target)} min to a provider</span>` : ` <span class="dfv-small">· assessed at ${a.channel === 'Urgent care' ? 'urgent care' : 'the clinic'}</span>`))}
      ${row('care', 'Condition', `${esc(a.dx)} <span class="dfv-small">${esc(a.dx_desc)}</span>`)}
      ${row('care', 'Door to provider', d2p)}
      ${row('care', '30-day outcome', esc(a.outcome) + `<span class="dfv-small">${esc(early)}</span>`)}
      ${row('care', 'Came back by day 30?', `<span style="color:${a.returns ? '#b4372b' : 'inherit'}">${esc(a.ret)}</span>`)}
      ${row('care', 'Clinicians', esc([a.pcp, a.ed_doc, a.attending].filter(Boolean).filter((v, i, s) => s.indexOf(v) === i).join(', ') || (a.channel === 'Urgent care' ? 'Urgent care team' : '—')))}
      ${row('both', 'Payer', `${esc(a.payer === 'NONE' ? 'Self-pay' : a.payer)} <span class="dfv-small">· ${esc(a.plan)}</span>`)}
      ${row('fin', 'Allowed so far', `${money(al)} <span class="dfv-small">of ${money(a.allowed_total)} by day 30</span>`)}
      ${row('fin', 'Expected paid', `${money(al * a.ratio)} <span class="dfv-small">· paid ratio ${esc(a.ratio)}</span>`)}
      </div>${ribbon(it, t, api.clockA || api.clock)}
      <div class="dfv-small" style="margin-top:3px">${api.state.pin != null ? 'Pinned. Click anywhere on the map to let go.' : 'Click to pin this patient and follow the journey.'}</div>`;
  }
  function median(xs) { if (!xs.length) return null; const s = xs.slice().sort((a, b) => a - b); return s[Math.floor(s.length / 2)]; }
  function zoneExtra(z, list, t, api) {
    let h = '';
    if (list.length) {
      const tOf = api.tOf || ((it, t) => t);
      const st = list.map(it => { const ti = tOf(it, t); return ti - Math.max(0, it.path[DotFlow.segAt(it.path, ti)][1]); });
      const rate = list.reduce((s, it) => { const ti = tOf(it, t), a = DotFlow.linAt(it.s.allowed, ti), b = DotFlow.linAt(it.s.allowed, ti + 60); return s + (b - a) * 24; }, 0);
      h += `<div style="margin-top:6px">${row('care', 'Median time here', dur(median(st)))}${rate > 0 ? row('fin', 'Accruing', money(rate) + ' a day, all here now') : ''}</div>`;
    }
    const chMap = z.lane ? (z.base === 'in' ? [z.lane] : null) : { amb: ['Ambulance', 'Nursing facility'], walk: ['Walk-in'], uc: ['Urgent care'], clinic: ['Clinic appointment'] }[z.id];
    if (chMap) {
      const s = channelStats(api).filter(r => chMap.includes(r.ch));
      h += `<div class="dfv-small" style="margin-top:8px">Everyone who first came in this way, over 30 days</div>` + s.map(r =>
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
        ch: c.v, col: c.col, n: I.length,
        erPct: Math.round(100 * I.filter(it => it.a.seen_er).length / n),
        admPct: Math.round(100 * I.filter(it => it.path.some(p => p[0] === 'ward' || p[0] === 'icu')).length / n),
        backPct: Math.round(100 * I.filter(it => it.a.returns > 0).length / n),
        medAllowed: median(I.map(it => it.a.allowed_total)) || 0,
        lowAcuity: Math.round(100 * I.filter(it => it.a.esi >= 4).length / n),
      };
    });
    return api._chStats;
  }
  function clues(api) {
    const I = api.items.filter(it => !it.lead), pct = (a, b) => b ? Math.round(100 * a / b) : 0, out = [];
    const amb = I.filter(it => it.a.channel === 'Ambulance'), ambLow = amb.filter(it => it.a.esi >= 4);
    out.push(`<b>${pct(ambLow.length, amb.length)}%</b> of patients who first came by ambulance from home were acuity 4 or 5 (${ambLow.length} of ${amb.length}).`);
    const uc = I.filter(it => it.a.channel === 'Urgent care'), ucHome = uc.filter(it => !it.a.seen_er);
    out.push(`Urgent care finished <b>${pct(ucHome.length, uc.length)}%</b> of its patients without the ER.`);
    const boardTimes = []; I.forEach(it => it.path.forEach((p, k) => { if (p[0] === 'board' && it.path[k + 1] && (it.path[k + 1][0] === 'ward' || it.path[k + 1][0] === 'icu')) boardTimes.push(it.path[k + 1][1] - p[1]); }));
    const direct = I.filter(it => it.a.outcome.startsWith('Direct'));
    out.push(`<b>${direct.length}</b> clinic patients were admitted directly. ER admissions spent a median <b>${dur(median(boardTimes) || 0)}</b> boarding first.`);
    const early = I.filter(it => it.a.early), ontime = I.filter(it => it.a.actual_days != null && !it.a.early);
    const eb = early.filter(it => it.a.returns > 0), ob = ontime.filter(it => it.a.returns > 0);
    out.push(`Early step-downs came back <b>${pct(eb.length, early.length)}%</b> of the time (${eb.length} of ${early.length}), against <b>${pct(ob.length, ontime.length)}%</b> after on-time discharges.`);
    // first ER visit only, by ER arrival hour; anyone who left unseen counts as waiting until they left
    const wt = it => it.a.door_to_provider != null ? it.a.door_to_provider : it.a.waited_until_left;
    const w3 = I.filter(it => it.a.esi === 3 && it.a.er_hour != null && wt(it) != null);
    const peak = w3.filter(it => it.a.er_hour >= 11 && it.a.er_hour < 21).map(wt), off = w3.filter(it => it.a.er_hour < 11 || it.a.er_hour >= 21).map(wt);
    out.push(`ESI 3 patients reaching the ER 11:00–21:00 waited a median <b>${median(peak)} min</b> for a provider, against <b>${median(off)} min</b> at other hours (anyone who left unseen counts as waiting until they left).`);
    return out;
  }
  function sidePanel(api) {
    const S = channelStats(api), mx = k => Math.max(...S.map(r => r[k])) || 1;
    const cell = (v, m, col) => `<td style="padding:3px 2px;white-space:nowrap"><span style="display:inline-block;width:28px;text-align:right;font-variant-numeric:tabular-nums">${v}%</span> <i style="display:inline-block;vertical-align:middle;height:6px;border-radius:3px;background:${col};width:${Math.max(2, 18 * v / m)}px"></i></td>`;
    const short = { 'Clinic appointment': 'Clinic', 'Nursing facility': 'Nursing fac.' };
    return `<div class="dfv-card"><h4>Compare the ways in</h4>
      <table style="width:100%;border-collapse:collapse;font-size:11.5px">
      <tr style="color:var(--dfv-muted);font-size:10.5px;text-align:left"><th style="font-weight:600">First way in</th><th style="font-weight:600;text-align:right">n</th><th style="font-weight:600;padding-left:6px">to ER</th><th style="font-weight:600">admitted</th><th style="font-weight:600">back</th></tr>
      ${S.map(r => `<tr class="dfv-chrow" data-ch="${r.ch}" style="cursor:pointer;${api.state.focus === 'ch:' + r.ch ? 'background:#eeecff' : ''}" title="Show only ${r.ch}: ${r.n} patients, median ${money(r.medAllowed)} allowed by day 30">
        <td style="padding:3px 2px;white-space:nowrap"><span style="display:inline-block;width:8px;height:8px;border-radius:50%;background:${r.col};margin-right:4px"></span>${short[r.ch] || r.ch}</td><td style="text-align:right;color:var(--dfv-muted)">${r.n}</td>
        ${cell(r.erPct, 100, CARE)}${cell(r.admPct, mx('admPct'), CARE)}${cell(r.backPct, mx('backPct'), RET)}</tr>`).join('')}
      </table><div class="dfv-note">Click a row to show only that way in.</div>
      <div style="font-size:11px;color:var(--dfv-muted);margin:8px 0 3px">Clues in this synthetic data. The generator’s assumptions put these differences there: they show the kind of question this answers, not facts about care.</div>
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
    return `<div style="font-size:11px;letter-spacing:.5px;text-transform:uppercase;color:#76767f;font-weight:700">The week, hour by hour</div>
      <div style="font-size:12px;color:#45454d;margin:2px 0 2px">Darker is busier (from zero to each grid’s busiest hour). Each row is a day, each cell an hour; the bars above are an average day.</div>
      ${heat(g.arr, RET, 'Arrivals at the ER door, returns included', 'arrivals')}${heat(g.crowd, '#4b3fd1', 'People in the ER, on the half hour', 'in the ER')}
      <div style="font-size:11px;color:#45454d;margin-top:7px">First contacts by day: ${byDay.map((n, i) => `${DAYN[i]} <b>${n}</b>`).join(' · ')}</div>
      <div style="font-size:11px;color:#76767f;margin-top:5px">Synthetic. The rhythms are the generator’s own: hour-of-day profiles per way in, and weekday factors (Monday walk-ins ×1.15 and clinic appointments ×1.1, clinics closed at the weekend, urgent care ×1.3 then). A lead-in week runs before Monday, so the ER and beds are already in use. This shows what the calendar view can surface, not facts about care.</div>`;
  }
  // captions from the data: when arrivals peak, when the ER is fullest and emptiest on an average day
  function weekBeats(items) {
    const g = weekGrids(items), avg = G => G[0].map((_, h) => G.reduce((a, r) => a + r[h], 0) / 7);
    const A = avg(g.arr), C = avg(g.crowd), top = v => v.indexOf(Math.max(...v)), low = v => v.indexOf(Math.min(...v));
    const h2 = h => String(h).padStart(2, '0') + ':00', aPk = top(A), cPk = top(C), cLo = low(C);
    const part = h => h < 5 ? 'the small hours' : h < 12 ? 'the morning' : h < 17 ? 'the afternoon' : h < 21 ? 'the evening' : 'late evening';
    return [
      { t0: -60, t1: 330, text: 'Monday, small hours. Last week’s patients are still in the ER and the beds' },
      { t0: 330, t1: 1440 + 600, text: `On an average day arrivals peak around ${h2(aPk)}, and the ER is fullest in ${part(cPk)} (${h2(cPk)})` },
      { t0: 1440 + 600, t1: 4 * 1440, text: `The same tide every day: busiest around ${h2(cPk)}, quietest around ${h2(cLo)}` },
      { t0: 4 * 1440, t1: 5 * 1440, text: 'Each night the map darkens; the line under it is the ER’s own tide' },
      { t0: 5 * 1440, t1: WEEK - 30, text: 'The weekend: clinics close and urgent care gets busier' },
      { t0: WEEK - 30, t1: WEEK * 2, text: 'The week, hour by hour' },
    ];
  }
  const WALL = {
    label: 'Calendar week', title: 'One week, hour by hour', toast: 'Calendar week: everyone on real time, so the daily tide shows', stripHeight: 96,
    censusLabelShort: 'Areas: away from home · line: in the ER', why: 'Everyone on real time, so the daily peaks and valleys show', horizon: WEEK, pre: 0.02, preMinutes: 60,
    censusExclude: ['community'], censusOrder: ['lower', 'hosp', 'ways', 'er'], censusLine: { group: 'er', col: '#c8452f' }, censusLabel: 'People in the ER (line, its own scale, peak at right) · away from home by place (areas)',
    offset: it => it.start, format: weekFmt, night, loopSeconds: 66, holdEnd: 0.12, finale: weekFinale, finaleAt: 0.9995,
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
  const END = [
    { id: 'back', label: 'Came back to the ER', col: RET },
    { id: 'lower', label: 'Stepped down to a nursing facility, transferred, or still in', col: '#d9b860' },
    { id: 'adm', label: 'Admitted, then home', col: '#a9a2e8' },
    { id: 'erhome', label: 'ER or observation, then home', col: '#f2b8a6' },
    { id: 'lwbs', label: 'Left the ER unseen', col: '#c9c6bb' },
    { id: 'noer', label: 'Not sent to the ER', col: '#9fcfc6' },
  ];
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
    return `<div style="font-size:11px;letter-spacing:.5px;text-transform:uppercase;color:#76767f;font-weight:700">Day 30: how each way in went</div>
      <div style="font-size:12px;color:#45454d;margin:2px 0 8px">One outcome per patient, the most serious first. Numbers are patients.</div>
      <table style="width:100%;border-collapse:collapse;font-size:12px">
      <tr style="color:#76767f;font-size:10.5px;text-align:left"><th style="font-weight:600">First way in</th><th style="font-weight:600">30-day journeys</th><th style="font-weight:600;text-align:right">median</th><th style="font-weight:600;text-align:right">all</th></tr>
      ${rows.map(r => `<tr><td style="padding:3px 6px 3px 0;white-space:nowrap"><span style="display:inline-block;width:8px;height:8px;border-radius:50%;background:${r.col};margin-right:4px"></span>${r.ch === 'Clinic appointment' ? 'Clinic' : r.ch} <span style="color:#76767f">${r.n}</span></td>
        <td style="width:100%;padding:3px 0">${bar(r)}</td><td style="text-align:right;padding-left:6px;white-space:nowrap">${money(r.medAllowed)}</td><td style="text-align:right;padding-left:6px;white-space:nowrap;color:${FIN};font-weight:600">${moneyBig(r.sum)}</td></tr>`).join('')}
      </table>
      <div style="display:flex;flex-wrap:wrap;gap:2px 10px;font-size:11px;color:#45454d;margin-top:7px">${END.map(e => `<span><s style="display:inline-block;width:8px;height:8px;border-radius:2px;background:${e.col};margin-right:3px;text-decoration:none"></s>${e.label}</span>`).join('')}</div>
      <div style="font-size:11px;color:#76767f;margin-top:6px">“Home” is where the patient lives: residents of a nursing facility go back to it. A median of ${money(2060)} is one ER visit at the store’s reference rates. Allowed by day 30: ${moneyBig(total)} for ${api.items.filter(it => !it.lead).length} synthetic patients. The generator’s assumptions put these differences there.</div>`;
  }

  function onSide(api, side) {
    side.querySelectorAll('.dfv-chrow').forEach(tr => tr.onclick = () => api.set({ focus: api.state.focus === 'ch:' + tr.dataset.ch ? 'all' : 'ch:' + tr.dataset.ch }));
  }

  function config(data) {
    const n = {}; data.items.forEach(it => n[it.a.channel] = (n[it.a.channel] || 0) + 1);
    LANES.forEach(l => l.sub = (n[l.ch] || 0) + ' patients');
    return {
      data, title: data.title, subtitle: data.subtitle, zones: ZONES, groups: GROUPS, layers: LAYERS,
      width: 1000, height: 560, loopSeconds: 54, holdEnd: 0.13, transit: 0.013, returnColor: RET,
      narrow: PORTRAIT, layouts: [LANE_LAYOUT], wall: data.items.length && data.items[0].start != null ? { ...WALL, beats: weekBeats(data.items) } : null,
      // the lead-in week's patients are background on the calendar clock only
      inMode: (it, m) => m === 'wall' || !it.lead, search, searchHint: 'Find: patient, code, condition, payer, clinician',
      finale, finaleAt: 0.9997,
      clock: {
        // log time to day 10 (90% of the loop), then days 10 to 30 run straight through in the last tenth
        tau: 30, horizon: data.horizon, pre: 0.035, preMinutes: 60, label: 'From first contact', toast: 'From first contact: every patient’s clock starts at their own first contact', why: 'Every patient’s clock starts at their own first contact, so their journeys line up', format: clockFmt, knee: { t: 14400, u: 0.9 }, kneeLabel: 'even pace after day 10 →',
        ticks: [[0, 'start'], [60, '1h'], [240, '4h'], [720, '12h'], [1440, '1d'], [4320, '3d'], [10080, '7d'], [14400, '10d'], [43200, '30d']],
      },
      colorModes: COLOR, sizeModes: SIZE, focusModes: FOCUS, focus, isReturn, kpis, itemCard, zoneExtra, sidePanel, onSide,
      // anyone who has come back keeps a dashed coral ring for the rest of the month
      mark: (it, t) => returnedBy(it, t) ? RET : null,
      // a thin ring around every crowd shows its mix of ways in, so the intakes stay visible all month
      zoneRing: { field: 'channel', value: it => it.a.channel, cats: CH },
      captionAt: [24, 534],
      // beats in clock minutes (the clock decides where they fall); lanes: alternative wording for the swim-lane layout
      beats: [
        { t0: -60, t1: 4, text: 'Everyone starts at home, or in a nursing facility' },
        { t0: 4, t1: 50, text: 'Five ways in. The ring around each crowd shows its mix of ways in', lanes: 'Five ways in, one row each: compare them stage by stage' },
        { t0: 50, t1: 420, text: 'Triage sorts by acuity. Waits turn amber past target, red at twice it' },
        { t0: 420, t1: 2400, text: 'Admissions board, then go up. Dots grow as cost accrues' },
        { t0: 2400, t1: 4300, text: 'Early step-downs go to nursing facilities or home: hollow dots' },
        { t0: 4300, t1: 14400, text: 'Some come back: coral loops, and a dashed ring that stays', focus: 'returns' },
        { t0: 14400, t1: 43100, text: 'Days 10 to 30 run faster: the last returns, the last discharges' },
        { t0: 43100, t1: 99999, text: 'Day 30: how each way in went' },
      ],
      defaults: { color: 'status', size: 'cost' },
      footnote: `*In the ER, on the first-contact clock: a week of arrivals shares one clock, so ER counts stack seven days. The calendar clock shows the week as it happened. The thin ring around each crowd is its mix of ways in. A dashed coral ring marks anyone who has come back. Synthetic: ${data.items.length} invented patients. Payers, facilities, clinicians, diagnosis codes, charge rates and paid ratios come from the Pinwheel stage-A inputs so the fields match Studio. Waits come from a small ER simulation. “Early step-down” and “came back” are labels for this picture, not DERPYBase rules (episodes of care are stage C).`,
    };
  }
  root.TriageJourneys = { config, ZONES, GROUPS, endOf, weekGrids };
})(typeof window !== 'undefined' ? window : globalThis);
