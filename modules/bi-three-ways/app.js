// SPDX-License-Identifier: Apache-2.0
// DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
//
// Bring your Tableau layer, leave three ways. Everything drawn here comes from data.json (three_ways.py): the team's
// data source as T1b read it, the profile the gathering pack returned, the proposals, the claim rows, and two rows
// files (vizzes.csv, sheets.csv). The pictures are drawn by Studio's own engines: DViz for charts, the hybrids
// gallery's entries, the Flows tab's FlowView, and the plugins' own entry points for the third lane.
(function () {
  'use strict';
  const D = JSON.parse(document.getElementById('twdata').textContent);
  const LOOKS = JSON.parse(document.getElementById('looks').textContent);
  const DV = window.DViz, P = window.DerpyPlugin, HV = window.DerpyHybridsView;
  const $ = s => document.querySelector(s), $$ = s => [...document.querySelectorAll(s)];
  const esc = s => String(s == null ? '' : s).replace(/[&<>"']/g, c => ({'&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;'}[c]));
  const NF = new Intl.NumberFormat('en-US');
  const money = v => v == null ? '' : '$' + NF.format(Math.round(v));
  const still = () => document.body.classList.contains('still') || matchMedia('(prefers-reduced-motion: reduce)').matches;
  const wait = ms => new Promise(r => setTimeout(r, still() ? 0 : ms));
  const S = {step: 0, tool: 'tableau', fam: 'all', viz: 'line', connected: false, gathered: false};
  window.TW = S;

  // ------------------------------------------------------------------ themes: Studio's look rows (feel/looks.csv)
  const looks = {};
  LOOKS.forEach(r => { (looks[r.look] = looks[r.look] || {})[r.var] = r.value; });
  const LOOK_NAMES = {night: 'Night shift', studio: 'Studio', boardroom: 'Boardroom', paper: 'Paper', blueprint: 'Blueprint', amber: 'Amber', arcade: 'Arcade',
    starship: 'Starship', greenhouse: 'Greenhouse', mycelium: 'Mycelium', fuzzy: 'Fuzzy', meat: 'Meat', contrast: 'High contrast'};
  const sel = $('#theme');
  Object.keys(LOOK_NAMES).filter(k => looks[k]).forEach(k => { const o = document.createElement('option'); o.value = k; o.textContent = LOOK_NAMES[k]; sel.appendChild(o); });
  function theme(k) {
    const L = looks[k] || {}, root = document.documentElement;
    Object.entries(L).forEach(([v, val]) => root.style.setProperty('--' + v, val));
    const light = parseInt((L['f-bg'] || '#000').slice(1, 3), 16) > 128;
    root.style.colorScheme = light ? 'light' : 'dark';
    try { localStorage.setItem('derpy-tw-theme', k); } catch (e) { /* private mode */ }
  }
  sel.value = (() => { try { return localStorage.getItem('derpy-tw-theme') || 'night'; } catch (e) { return 'night'; } })();
  if (!looks[sel.value]) sel.value = 'night';
  theme(sel.value);
  sel.onchange = () => theme(sel.value);
  $('#still').onchange = e => document.body.classList.toggle('still', e.target.checked);

  function toast(t) { const el = $('#toast'); el.textContent = t; el.classList.add('on'); clearTimeout(toast.h); toast.h = setTimeout(() => el.classList.remove('on'), 2200); }
  function xp(el, t) {
    if (still() || !el) return;
    const r = el.getBoundingClientRect(), x = document.createElement('div');
    x.className = 'xp'; x.textContent = t; x.style.left = (r.left + r.width / 2 - 20) + 'px'; x.style.top = (r.top - 4) + 'px';
    document.body.appendChild(x); setTimeout(() => x.remove(), 1200);
  }
  function rail(step, frac) {
    $$('.step').forEach((b, i) => { b.classList.toggle('done', i < step); b.classList.toggle('now', i === step); b.querySelector('.bar i').style.width = (i < step ? 100 : i === step ? (frac || 0) * 100 : 0) + '%'; });
    S.step = step;
  }
  $$('.step').forEach(b => b.onclick = () => document.getElementById(b.dataset.go).scrollIntoView({behavior: still() ? 'auto' : 'smooth', block: 'start'}));

  // ------------------------------------------------------------------ 1 · connect: the data pane as the team has it
  const F = D.source.fields;
  $('#srcname').textContent = D.source.file;
  function tableauPane() {
    const groups = new Map();
    const shown = F.filter(f => !f.hidden);
    shown.forEach(f => { const g = f.folder || (f.role === 'measure' ? 'Measures' : 'Dimensions'); if (!groups.has(g)) groups.set(g, []); groups.get(g).push(f); });
    const order = [...groups.keys()].sort((a, b) => a.localeCompare(b));     // Desktop lists folders A to Z
    let h = `<div class="tt">${esc(D.source.name)} <span>${shown.length} fields</span></div><div class="beam" id="beam"></div>`;
    order.forEach(g => { h += `<div class="tg">▾ ${esc(g)}</div>`;
      groups.get(g).sort((a, b) => (a.caption || a.name).localeCompare(b.caption || b.name)).forEach(f =>
        h += `<div class="tf ${f.kind === 'calc' ? 'c' : f.role === 'measure' ? 'm' : ''}" data-f="${esc(f.name)}" title="${esc(f.desc || 'no description')}">${esc(f.caption || f.name)}</div>`); });
    $('#tpane').innerHTML = h;
  }
  tableauPane();

  // a field card: the field as a picture of what's in it
  const prof = f => f.profile || {};
  const newCap = f => ((D.proposals[f.name] || {}).caption || {}).value;
  function spark(f) {
    const p = prof(f);
    if (p.bins) {
      const mx = Math.max(...p.bins), w = 100 / p.bins.length;
      return `<svg viewBox="0 0 100 34" preserveAspectRatio="none" aria-hidden="true">${p.bins.map((n, i) => { const h = n ? 3 + 29 * Math.sqrt(n / mx) : 0;
        return `<rect x="${i * w + .6}" y="${34 - h}" width="${w - 1.2}" height="${h}" rx="1" fill="var(--l1)"/>`; }).join('')}</svg>`;
    }
    if (p.top && p.top.length) {
      const tot = p.rows || p.top.reduce((a, t) => a + t[1], 0), mx = p.top[0][1];
      return `<svg viewBox="0 0 100 34" preserveAspectRatio="none" aria-hidden="true">${p.top.slice(0, 8).map((t, i) => { const w = 4 + 96 * t[1] / mx;
        return `<rect x="0" y="${i * 4.2}" width="${w}" height="3.2" rx="1" fill="var(--l3)" opacity="${1 - i * .08}"><title>${esc(t[0])}: ${t[1]} of ${tot}</title></rect>`; }).join('')}</svg>`;
    }
    return `<svg viewBox="0 0 100 34" aria-hidden="true"><text x="0" y="22" fill="var(--f-muted)" font-size="11">${f.kind === 'calc' ? 'a calculation: read, never rewritten' : 'no rows to profile'}</text></svg>`;
  }
  function statLine(f) {
    const p = prof(f);
    if (p.bins) return `<span>min <b>${NF.format(p.p0)}</b></span><span>mean <b>${NF.format(Math.round(p.mean))}</b></span><span>max <b>${NF.format(p.p1)}</b></span>`;
    if (p.rows != null) return `<span><b>${NF.format(p.distinct)}</b> distinct</span><span><b>${p.rows ? Math.round(100 * p.blank / p.rows) : 0}%</b> blank</span>${p.top ? `<span title="most common">top <b>${esc(String(p.top[0][0]).slice(0, 14))}</b></span>` : ''}`;
    return `<span class="muted">${esc(f.reads)}</span>`;
  }
  function card(f, gathered) {
    const nc = newCap(f), was = f.caption || f.name;
    const name = gathered && nc ? `${esc(nc)} <s>${esc(was)}</s>` : esc(was);
    const origin = gathered && nc ? ((D.proposals[f.name] || {}).caption || {}).origin : '';
    return `<div class="fc ${gathered ? 'got' : ''}" data-f="${esc(f.name)}">
      <div class="ty">${esc(f.kind === 'calc' ? 'calculation' : f.role)} · ${esc(f.datatype)} · ${esc(f.table || '')}</div>
      <div class="nm"><span>${name}</span></div>
      ${gathered ? spark(f) + `<div class="st">${statLine(f)}</div>` : `<div class="was">${esc(f.reads)}</div>`}
      ${origin ? `<span class="src" title="who proposed the caption">${esc({derpybase: 'our layer', inferred: 'plain rule', fill: 'LLM'}[origin] || origin)}</span>` : ''}
      ${f.issues.length && !gathered ? `<span class="iss" title="${esc(f.issues.join(', '))}">⚠ ${f.issues.length}</span>` : ''}</div>`;
  }
  function drawCards(gathered) { $('#cards').innerHTML = F.map(f => card(f, gathered)).join(''); }
  drawCards(false);
  $('#meta').innerHTML = Object.entries(D.source.issues).map(([k, n]) => `<span class="chip" title="what T1b found in the way">⚠ ${n} ${esc(k)}</span>`).join('');
  function pipe(active) {
    const dots = active ? [0, 1, 2, 3, 4].map(i => `<circle class="dot" r="4" cx="32" cy="0"><animate attributeName="cy" from="20" to="300" dur="1.4s" begin="${i * .28}s" repeatCount="indefinite"/></circle>`).join('') : '';
    $('#pipe').innerHTML = `<path d="M32 10 V310" stroke="var(--f-line)" stroke-width="6" stroke-linecap="round"/>${active ? '<path d="M32 10 V310" stroke="var(--f-accent)" stroke-width="2" stroke-dasharray="4 6"/>' : ''}${still() ? '' : dots}`;
  }
  pipe(false);
  function modelSVG() {
    const T = D.source.tables, W = 360, H = 120, cx = W / 2, cy = H / 2;
    const pos = {};
    const dims = T.filter(t => t !== 'fct_claim');
    pos.fct_claim = [cx, cy];
    dims.forEach((t, i) => { const a = Math.PI * (i / Math.max(1, dims.length - 1)) - Math.PI; pos[t] = [cx + 150 * Math.cos(a) * (i % 2 ? .95 : 1), cy + 52 * Math.sin(a) + 40 * (i % 2 ? .4 : -.1) + 18]; });
    const tabOf = n => { const m = /\((\w+)\)$/.exec(n); return m ? m[1] : 'fct_claim'; };
    const links = D.source.relationships.map(([a, b]) => [tabOf(a), tabOf(b)]).filter(([a, b]) => pos[a] && pos[b]);
    return `<svg viewBox="0 0 ${W} ${H}" role="img" aria-label="The data source's tables and relationships">${links.map(([a, b]) =>
      `<line x1="${pos[a][0]}" y1="${pos[a][1]}" x2="${pos[b][0]}" y2="${pos[b][1]}" stroke="var(--f-accent)" stroke-width="1.5" opacity=".7"/>`).join('')}
      ${T.map(t => `<g transform="translate(${pos[t][0]},${pos[t][1]})"><rect x="-44" y="-11" width="88" height="22" rx="6" fill="var(--f-panel2)" stroke="${t === 'fct_claim' ? 'var(--l2)' : 'var(--f-line)'}"/>
        <text text-anchor="middle" y="4" font-size="10.5" fill="var(--f-ink)">${esc(t)}</text></g>`).join('')}</svg>`;
  }

  $('#go-connect').onclick = async function () {
    if (S.connected) return;
    this.disabled = true; this.classList.remove('call'); pipe(true); rail(0, 0);
    const tfs = $$('#tpane .tf'), beam = $('#beam'), box = $('#tpane').getBoundingClientRect();
    const cards = $$('#cards .fc');
    for (let i = 0; i < tfs.length; i++) {
      const tf = tfs[i]; tf.classList.add('scan');
      if (beam) beam.style.top = (tf.getBoundingClientRect().top - box.top - 6) + 'px';
      const c = cards.find(x => x.dataset.f === tf.dataset.f); if (c) c.classList.add('in');
      rail(0, (i + 1) / tfs.length);
      await wait(45);
      tf.classList.remove('scan'); tf.classList.add('read');
    }
    cards.forEach(c => c.classList.add('in'));
    if (beam) beam.style.top = '-30px';
    $('#model').innerHTML = modelSVG() + `<div class="muted" style="font-size:12.5px;max-width:420px">${D.source.tables.length} tables and ${D.source.relationships.length} relationships, read from the data source itself. ${F.filter(f => f.kind === 'calc').length} calculations are kept verbatim, never rewritten.</div>`;
    S.connected = true; rail(1, 0); pipe(false);
    xp(this, `+${F.length} fields`); toast(`Connected: ${F.length} fields, every Tableau name kept`);
    $('#go-gather').disabled = false; $('#go-gather').classList.add('call');
    this.textContent = 'Connected ✓';
  };

  // ------------------------------------------------------------------ 2 · gather
  function gstats(n) {
    const props = Object.values(D.proposals), cnt = k => props.filter(p => p[k]).length;
    $('#gstats').innerHTML = `<div><span class="counter" id="cst">${n ? D.gather.statements : 0}</span> <span class="muted">read-only statements</span></div>
      <div><span class="counter" id="cpr">${n ? D.gather.profile_rows : 0}</span> <span class="muted">profile rows back</span></div>
      <div><span class="counter">${n ? cnt('caption') : 0}</span> <span class="muted">captions proposed</span></div>
      <div><span class="counter">${n ? cnt('description') : 0}</span> <span class="muted">descriptions proposed</span></div>
      <div><span class="counter">${n ? cnt('folder') : 0}</span> <span class="muted">folders proposed</span></div>
      <div class="muted" style="font-size:12px;flex:1;min-width:260px">${esc(D.gather.dialect)}. Proposals stay proposals until someone approves them; lane 1 below uses the data source with them approved (every field name kept).</div>`;
  }
  gstats(false);
  $('#go-gather').onclick = async function () {
    if (S.gathered || !S.connected) return;
    this.disabled = true; this.classList.remove('call');
    const cards = $$('#cards .fc');
    for (let i = 0; i < F.length; i++) {
      const el = cards[i], f = F[i];
      const tmp = document.createElement('div'); tmp.innerHTML = card(f, true); const nu = tmp.firstElementChild; nu.classList.add('in');
      el.replaceWith(nu);
      rail(1, (i + 1) / F.length);
      const cs = $('#cst'), cp = $('#cpr');
      if (cs) cs.textContent = Math.round(D.gather.statements * (i + 1) / F.length);
      if (cp) cp.textContent = Math.round(D.gather.profile_rows * (i + 1) / F.length);
      await wait(55);
    }
    gstats(true);
    S.gathered = true; rail(2, 0);
    xp(this, `+${D.gather.profile_rows} rows`); toast('Gathered: every card now draws what is in its field');
    this.textContent = 'Gathered ✓';
    pickViz(S.viz, true);
    await wait(500);
    document.getElementById('build').scrollIntoView({behavior: still() ? 'auto' : 'smooth', block: 'start'});
    $$('#tiers .vz').forEach((b, i) => setTimeout(() => b.classList.add('pulse'), still() ? 0 : i * 25));
  };

  // ------------------------------------------------------------------ the rows every picture draws
  const C = D.claims;
  // the files carry the settled rows; held chains ride along to mark their cells partial, so they're counted apart
  // (BEAST-Claude, Habitat 534: the caption said 789 where the workbook holds 785)
  const claimCount = () => { const h = C.filter(r => r.held).length; return `${NF.format(C.length - h)} settled claim rows${h ? ` (+${NF.format(h)} held)` : ''}`; };
  const DIM = {payer: r => r.payer_name || r.payer_code, month: r => r.svc_month, bill_kind: r => r.bill_kind, specialty: r => r.specialty, provider: r => r.provider_name, dx: r => r.dx_code};
  const DNAME = {payer: 'Payer', month: 'Service month', bill_kind: 'Care setting', specialty: 'Specialty', provider: 'Provider', dx: 'Diagnosis code'};
  const MNAME = {paid: 'Paid', claims: 'Claims', members: 'Members'};
  const months = [...new Set(C.map(r => r.svc_month))].sort();
  function agg(dims, fill) {
    const out = new Map();
    C.forEach(r => {
      const kv = dims.map(d => DIM[d](r)), k = JSON.stringify(kv);
      if (!out.has(k)) out.set(k, Object.assign(Object.fromEntries(dims.map((d, i) => [d, kv[i]])), {paid: 0, claims: 0, mem: new Set(), held: 0, vals: []}));
      const o = out.get(k); if (r.held) { o.held++; return; }
      o.paid += +r.paid_amt || 0; o.claims += +r.claim_count || 0; o.mem.add(r.member_id); o.vals.push(+r.paid_amt || 0);
    });
    let rows = [...out.values()].map(o => Object.assign(o, {members: o.mem.size, st: {paid: o.held ? 'partial' : 'confirmed', claims: o.held ? 'partial' : 'confirmed'}, hd: {paid: o.held, claims: o.held}}));
    if (fill && dims.includes('month') && dims.length === 2) {         // a payer with no claims in a month: no eligible result, never zero
      const other = dims.find(d => d !== 'month'), vals = [...new Set(rows.map(r => r[other]))];
      months.forEach(m => vals.forEach(v => { if (!rows.some(r => r.month === m && r[other] === v)) rows.push({month: m, [other]: v, paid: null, claims: null, members: null, st: {paid: 'no eligible result', claims: 'no eligible result'}, hd: {}, vals: []}); }));
    }
    return rows;
  }
  function frame(dims, meas, fill) {
    const rows = agg(dims, fill);
    const fields = {};
    dims.forEach(d => fields[d] = {name: DNAME[d]});
    if (dims.includes('month')) fields.month = {name: DNAME.month, time: 'valid', order: months};
    meas.forEach(m => fields[m] = {name: MNAME[m], additive: m !== 'members', fmt: m === 'paid' ? money : v => NF.format(v), axisFmt: m === 'paid' ? v => DV.compact(v, '$') : undefined});
    const Fr = DV.fromRows(rows, {dims, meas, fields, stateCol: 'st', heldCol: 'hd'});
    // a box plot asks for every claim's value behind one value of the first dimension (DViz: rowsOf(measure, value))
    Fr.rowsOf = (m, v) => C.filter(r => !r.held && (v == null || String(DIM[dims[0]](r)) === String(v))).map(r => +r[m === 'claims' ? 'claim_count' : 'paid_amt'] || 0);
    return Fr;
  }
  const CHART = {   // a chart viz or a native sheet: the frame it reads and the spec it draws
    bar: () => [frame(['payer'], ['paid']), {mark: 'bar', x: 'payer', y: ['paid']}],
    line: () => [frame(['month', 'payer'], ['paid'], true), {mark: 'line', x: 'month', color: 'payer', y: ['paid']}],
    area: () => [frame(['month', 'payer'], ['paid']), {mark: 'area', x: 'month', color: 'payer', y: ['paid']}],
    heat: () => [frame(['bill_kind', 'payer'], ['paid']), {mark: 'heat', x: 'bill_kind', color: 'payer', y: ['paid']}],
    treemap: () => [frame(['specialty'], ['paid']), {mark: 'treemap', x: 'specialty', y: ['paid']}],
    point: () => [frame(['provider'], ['claims', 'paid']), {mark: 'point', x: 'provider', y: ['claims', 'paid']}],
    box: () => [frame(['specialty'], ['paid']), {mark: 'box', x: 'specialty', y: ['paid']}],
    waterfall: () => [frame(['payer'], ['paid']), {mark: 'waterfall', x: 'payer', y: ['paid']}],
    s_bar: () => CHART.bar(), s_line: () => CHART.line(), s_area: () => CHART.area(), s_heat: () => CHART.heat(), s_tree: () => CHART.treemap(), s_point: () => CHART.point(),
    s_table: () => [frame(['bill_kind'], ['members']), {mark: 'crosstab', x: 'bill_kind', y: ['members']}],
    s_prov: () => [frame(['provider'], ['paid']), {mark: 'bar', x: 'provider', y: ['paid']}],
    s_dx: () => [frame(['dx'], ['paid']), {mark: 'bar', x: 'dx', y: ['paid']}],
    s_claims: () => [frame(['month'], ['claims']), {mark: 'line', x: 'month', y: ['claims']}],
    s_fall: () => CHART.waterfall(),
  };
  function drawChart(el, key, target) {
    const [Fr, Sp] = CHART[key]();
    el.classList.remove('tall');
    const w = Math.max(280, el.clientWidth || 560), h = Math.max(220, (el.clientHeight || 300) - 10);
    const res = DV.render(Fr, Sp, {width: w, height: h, target: target || 'advanced', anim: !still()});
    if (res.refused) { el.innerHTML = `<div class="vrefuse">${esc(res.refused)}</div>`; return res; }
    el.innerHTML = res.html; DV.wire(el, res, {});
    return res;
  }
  // the hybrid cards and the flows: the plugins' own entry point, on the claim rows named the way a view names them
  const hostRows = C.map(r => ({'Member key': r.member_id, 'Service date': r.svc_month, Paid: +r.paid_amt, Provider: r.provider_name, Specialty: r.specialty,
    Payer: r.payer_code, 'Dx': r.dx_code, 'Bill kind': r.bill_kind, Held: r.held, 'Claim id': r.chain_id, Status: r.claim_status}));
  const given = {member: 'Member key', service_date: 'Service date', paid: 'Paid'};
  function drawCard(el, id, o) {
    el.innerHTML = ''; el.classList.add('tall');                       // bands and threads need height to read
    const box = document.createElement('div'); box.className = 'hy-scope'; box.style.height = (el.clientHeight || 300) + 'px'; el.appendChild(box);
    return HV.draw(box, hostRows, given, id, Object.assign({picker: false, source: 'the demo warehouse'}, o || {}));
  }
  const V = Object.fromEntries(D.vizzes.map(v => [v.id, v]));
  const SH = Object.fromEntries(D.sheets.map(s => [s.id, s]));
  const level = (v, tool) => (DV.native('view', v.native, tool) || {}).level || 'drawn';
  const noteOf = (v, tool) => (DV.native('view', v.native, tool) || {}).note || '';
  function drawViz(el, v) { return v.family === 'chart' ? drawChart(el, v.engine, 'advanced') : drawCard(el, v.engine); }

  // ------------------------------------------------------------------ 3 · build
  const FAMS = [['all', 'Everything'], ['chart', 'Charts'], ['hybrid', 'Hybrids'], ['flow', 'Flows']];
  $('#fam').innerHTML = FAMS.map(([k, n]) => `<button data-fam="${k}" class="${k === S.fam ? 'on' : ''}">${n} <small>${k === 'all' ? D.vizzes.length : D.vizzes.filter(v => v.family === k).length}</small></button>`).join('');
  $$('#fam button').forEach(b => b.onclick = () => { S.fam = b.dataset.fam; $$('#fam button').forEach(x => x.classList.toggle('on', x === b)); tiers(); });
  const TIER = [['native2', 'Native in both'], ['native1', 'Native in one'], ['extension', 'Only as an extension'], ['drawn', 'Drawn by DERPYBase']];
  function tierOf(v) {
    const a = level(v, 'tableau'), b = level(v, 'powerbi');
    if (a === 'native' && b === 'native') return 'native2';
    if (a === 'native' || b === 'native') return 'native1';
    if (a === 'extension' || b === 'extension') return 'extension';
    return 'drawn';
  }
  const badge = (v, t) => `<i class="lv-${level(v, t)}" title="${esc(DV.TOOLS[t])}: ${esc(level(v, t))}. ${esc(noteOf(v, t))}">${t === 'tableau' ? 'T' : 'PBI'} ${({native: '✓', extension: '+', drawn: '✗'})[level(v, t)]}</i>`;
  function tiers() {
    const vs = D.vizzes.filter(v => S.fam === 'all' || v.family === S.fam);
    $('#tiers').innerHTML = TIER.map(([k, n]) => { const xs = vs.filter(v => tierOf(v) === k);
      return `<div class="tier ${xs.length ? '' : 'empty'}"><h4>${n}<span>${xs.length}</span></h4><div class="vs">${xs.map(v => `<button class="vz ${v.id === S.viz ? 'on' : ''}" data-v="${esc(v.id)}" aria-pressed="${v.id === S.viz}">
        <span class="t">${esc(v.title)}</span><span class="bd">${badge(v, 'tableau')}${badge(v, 'powerbi')}<i style="border-color:var(--f-line);color:var(--f-muted)">${esc(v.family)}</i></span></button>`).join('') || '<span class="muted" style="font-size:12px">none</span>'}</div></div>`; }).join('');
    // a column's width follows how many cards it holds, so a full tier gets room and an empty one stays narrow
    $('#tiers').style.gridTemplateColumns = TIER.map(([k]) => { const n = vs.filter(v => tierOf(v) === k).length; return n ? `minmax(0,${Math.max(.8, Math.ceil(n / 4) * .75)}fr)` : 'minmax(0,.45fr)'; }).join(' ');
    $$('#tiers .vz').forEach(b => b.onclick = () => { pickViz(b.dataset.v); xp(b, 'equipped'); });
  }
  tiers();
  function pickViz(id, quiet) {
    S.viz = id; const v = V[id];
    $$('#tiers .vz').forEach(b => { b.classList.toggle('on', b.dataset.v === id); b.setAttribute('aria-pressed', b.dataset.v === id); });
    $('#ptitle').textContent = v.title;
    drawViz($('#pstage'), v);
    const fate = t => { const l = level(v, t); return `<span class="chip lv-${l}" style="background:transparent">${esc(DV.TOOLS[t])}: ${l}</span><span>${esc(noteOf(v, t) || '')}</span>`; };
    $('#pwhy').innerHTML = `<h3>${esc(v.title)}</h3><div class="muted" style="font-size:12px;margin-bottom:8px">${esc({chart: "Studio's chart engine", hybrid: "the hybrids gallery's own code", flow: "the Flows tab's own drawing"}[v.family])}, from ${claimCount()}.</div>
      <div class="fate">${fate('tableau')}${fate('powerbi')}</div>
      <button class="btn go3" id="go3">See it leave three ways ▾</button>`;
    $('#go3').onclick = () => { document.getElementById('out').scrollIntoView({behavior: still() ? 'auto' : 'smooth', block: 'start'}); if (S.gathered) rail(3, 1); };
    if (S.gathered) rail(quiet ? 2 : 3, quiet ? .5 : .3);
    lanes(quiet);
  }

  // ------------------------------------------------------------------ 4 · leave three ways
  $$('.toolsw button').forEach(b => b.onclick = () => { S.tool = b.dataset.tool; $$('.toolsw button').forEach(x => x.classList.toggle('on', x.dataset.tool === S.tool)); tiers(); lanes(); });
  const DL = Object.fromEntries(D.downloads.map(d => [d.file, d]));
  const kb = n => n > 1e6 ? (n / 1e6).toFixed(1) + ' MB' : Math.max(1, Math.round(n / 1024)) + ' KB';
  const dl = (file, label) => DL[file] ? `<a class="dl" href="downloads/${encodeURIComponent(file)}" download>${esc(label)} <small>${kb(DL[file].bytes)}</small></a>` : '';
  const li = (cls, mark, text) => `<li class="${cls}"><span class="m">${mark}</span><span>${text}</span></li>`;
  function laneHTML(n, k, h, p) { return `<div class="lane l${n}"><div class="lh"><div class="k">${k}</div><h3>${h}</h3><p>${p}</p></div>`; }
  function lanes(quiet) {
    const v = V[S.viz], t = S.tool, T = DV.TOOLS[t], lv = level(v, t);
    $('#outfor').textContent = `${v.title}, to ${T}`;
    const sheet = SH[v['sheet_' + t]];
    // drawn as itself only when the file below really holds that chart as a native sheet
    const asItself = v.family === 'chart' && lv === 'native' && sheet.mark === v.engine;
    const nativeNotInFile = v.family === 'chart' && lv === 'native' && !asItself;
    const improved = D.improved.changed, file = t === 'tableau' ? 'DERPYBase native sheets - open me in Tableau.twbx' : 'DERPYBase native visuals - Power BI project.zip';
    // lane 1
    let h = laneHTML(1, '1 · Native on our layer', `Only ${T}'s own visuals`, `Every chart is one ${T} draws itself. What changes is underneath: the data source is our semantic layer.`);
    h += asItself ? `<div class="verdict same"><span class="ic">✓</span>Draws as itself: a native ${esc(noteOf(v, t))}</div>`
      : `<div class="verdict becomes"><span class="ic">↘</span>Becomes “${esc(sheet.title)}”, a native ${esc(sheet.mark === 'table' ? 'text table' : sheet.mark === 'heat' ? 'highlight table' : sheet.mark)}</div>`;
    h += `<div class="paper"><div class="stage" id="lane1"></div></div><div class="rc"><h4>What you get</h4><ul>
      ${li('k', '✓', `Our semantic layer under it: ${improved} fields re-captioned, described and filed, <b>every original field and calculation name kept</b>${D.improved.names_kept ? '' : ' (CHECK FAILED)'}, so the team's workbooks keep working`)}
      ${li('k', '✓', asItself ? `The chart, as ${T}'s own ${esc(noteOf(v, t))}` : `The sheet “${esc(sheet.title)}”, ready in the file below`)}
      ${asItself ? '' : li('x', '✗', `Lost: ${esc(v.loses || 'what makes it more than the plain chart')}`)}
      ${nativeNotInFile ? li('a', '≈', `${T} draws a ${esc(noteOf(v, t))} itself; this file doesn't write one yet, so the sheet holds the nearest chart and you change the mark there`) : ''}
      ${lv === 'extension' && !asItself ? li('a', '≈', `${T} draws the real thing only through an extension: ${esc(noteOf(v, t))}`) : ''}
      ${li('i', 'i', 'Nothing to install or host. Your admins approve nothing new. The file\'s rows are a snapshot; point it at your warehouse to refresh.')}</ul></div>
      <div class="dls">${dl('Claims (Heronwood) - our semantic layer.tds', 'Our layer (.tds)')}${dl(file, t === 'tableau' ? 'Workbook (.twbx)' : 'Power BI project')}</div></div>`;
    // lane 2
    h += laneHTML(2, '2 · Every visualization', 'All of ours, limits stated', `The full picture, and an honest receipt of what ${T} can carry of it.`);
    h += `<div class="verdict ${asItself ? 'same' : 'becomes'}"><span class="ic">${asItself ? '✓' : '!'}</span>${asItself ? `Travels whole: ${T} draws it natively` : `Travels as a frozen picture plus the nearest native sheet`}</div>`;
    h += `<div class="paper"><div class="stage" id="lane2"></div></div><div class="rc"><h4>The receipt for ${esc(T)}</h4><ul>
      ${li('k', '✓', `Kept: ${esc(v.keeps)}`)}
      ${asItself ? li('k', '✓', `Kept: a native chart, so ${T}'s own filters, tooltips and formatting work on it`) : li('a', '≈', `In the file: “${esc(sheet.title)}” as a native sheet you can filter and restyle`)}
      ${asItself ? '' : li('a', '≈', 'The full picture as an image (SVG) to place on a dashboard: it looks right, but it doesn\'t refresh, filter or answer clicks')}
      ${asItself || !v.loses ? '' : li('x', '✗', `Lost when live: ${esc(v.loses)}`)}
      ${li('i', 'i', `The file carries a snapshot of the demo rows; point it at your warehouse to refresh`)}
      ${lv === 'extension' ? li('a', '+', `Or install ${T}'s extension: ${esc(noteOf(v, t))}`) : ''}</ul></div>
      <div class="dls"><button class="dl" id="svgdl">Picture (.svg)</button>${dl(file, t === 'tableau' ? 'Workbook (.twbx)' : 'Power BI project')}</div></div>`;
    // lane 3
    const plug = `DERPYBase ${v.plugin === 'hybrids' ? 'hybrids' : 'states'} - ${t === 'tableau' ? 'Tableau viz extension.zip' : 'Power BI visual.pbiviz'}`;
    h += laneHTML(3, '3 · Our suite, inside the tool', 'The real thing, on their data', `Build in Studio; our plugin draws it inside ${T}, after ${T}'s own filters and row-level security.`);
    h += `<div class="verdict live"><span class="ic">◆</span>Runs live inside ${T}, drawn by the plugin</div>
      <div class="host ${t}"><div class="hb"><i></i>${t === 'tableau' ? 'Tableau · Sheet 1 · DERPYBase extension' : 'Power BI · Report · DERPYBase visual'}<span>${esc(D.source.name)}</span></div>
      <div class="hg"><div class="side">${(v.family === 'chart' ? [DNAME[CHART[v.engine]()[1].x] || 'Axis'].concat(CHART[v.engine]()[1].color ? [DNAME[CHART[v.engine]()[1].color]] : [], CHART[v.engine]()[1].y.flatMap(m => [MNAME[m], MNAME[m] + ' state', MNAME[m] + ' held'])) : ['Member key', 'Service date', 'Paid', 'Provider', 'Payer', 'Bill kind', 'Claim id']).map(x => `<div>${esc(x)}</div>`).join('')}</div>
      <div class="canvas" id="lane3"></div></div></div>
      <div class="rc"><h4>What it takes</h4><ul>
      ${li('k', '✓', `Drawn by the same code as Studio, from the rows ${T} hands it: its data model, its security, its viewers`)}
      ${v.family === 'flow' ? li('k', '✓', `A click on a node or band selects those members in ${T}, so the dashboard's other sheets can follow`) : ''}
      ${v.family === 'chart' && v.id !== 'box' ? li('k', '✓', `Result states drawn: partial badges where claims wait in the warehouse's held chains (${C.filter(r => r.held).length} here)${CHART[v.engine]()[1].mark === 'line' ? ', rings where a month has no eligible result' : ''}`) : ''}
      ${t === 'tableau' ? li('a', '≈', 'Your Tableau admin adds the page\'s HTTPS address to each site\'s safe list (localhost works for a trial)')
        : li('a', '≈', 'A tenant admin adds it as an organizational visual. Org visuals don\'t export to PowerPoint or email subscriptions, and Report Server is out')}
      ${v.id === 'box' ? li('x', '✗', 'The plugin reads summary rows; a box plot needs every claim\'s value, so the plugin says so instead of drawing it') : ''}</ul></div>
      <div class="dls">${dl(plug, t === 'tableau' ? 'Viz extension (.zip)' : 'Visual (.pbiviz)')}</div></div>`;
    $('#lanes').innerHTML = h;
    $('#lanes').classList.toggle('wide', v.family !== 'chart');
    // draw: lane 1 native, lane 2 full, lane 3 through the plugin's entry point
    if (asItself) drawChart($('#lane1'), v.engine, t); else drawChart($('#lane1'), sheet.id, t);
    drawViz($('#lane2'), v);
    lane3($('#lane3'), v, t);
    $('#svgdl').onclick = () => { const svg = $('#lane2 svg'); if (!svg) return; const s = new XMLSerializer().serializeToString(svg);
      const a = document.createElement('a'); a.href = URL.createObjectURL(new Blob([DV.svgFile ? DV.svgFile(s, `${v.title} · DERPYBase · frozen at export`) : s], {type: 'image/svg+xml'}));
      a.download = `${v.title.replace(/[^\w ]+/g, '')} - DERPYBase picture.svg`; a.click(); toast('Picture saved: place it as an image on your dashboard'); };
    const ls = $$('.lane'), items = $$('.rc li');
    requestAnimationFrame(() => { ls.forEach(l => l.classList.add('in')); });
    items.forEach((x, i) => setTimeout(() => x.classList.add('in'), still() ? 0 : 260 + i * 70));
  }
  function lane3(el, v, t) {
    if (v.family !== 'chart') return drawCard(el, v.engine);
    // the states plugin's own draw, on rows named the way the host names them
    const [, Sp] = CHART[v.engine]();
    const x = DNAME[Sp.x], col = Sp.color ? DNAME[Sp.color] : null, ys = Sp.y.map(m => (t === 'tableau' ? 'SUM(' : '') + MNAME[m] + (t === 'tableau' ? ')' : ''));
    const dims = [Sp.x].concat(Sp.color ? [Sp.color] : []);
    const rows = agg(dims, Sp.mark === 'line').map(r => { const o = {[x]: r[Sp.x]}; if (col) o[col] = r[Sp.color];
      Sp.y.forEach((m, i) => { const b = MNAME[m], tb = t === 'tableau';            // companions named the way each tool names them
        o[ys[i]] = r[m]; o[tb ? `ATTR(${b} state)` : `${b} state`] = r.st[m] || 'confirmed'; o[tb ? `SUM(${b} held)` : `${b} held`] = (r.hd || {})[m] || 0; }); return o; });
    rows.sort((a, b) => String(a[x]).localeCompare(String(b[x])));
    const m = {x, y: ys}; if (col) m.color = col;
    return P.draw(DV, el, rows, m, {mark: Sp.mark, width: Math.max(260, el.clientWidth - 10), height: 270});
  }

  // ------------------------------------------------------------------ what's checked
  $('#checked').innerHTML = [
    `The data source was read by T1b and gathered with the round trip's pack: ${D.gather.statements} read-only statements, ${D.gather.profile_rows} profile rows`,
    'Lane 1\'s data source is T1b\'s write-back: only captions, descriptions, folders and order change; every field name, calculation and relationship is kept (T1b refuses anything else)',
    'The Power BI project passes Microsoft\'s published PBIR schemas; the workbook\'s sheets add no new errors to the round trip\'s Tableau writer, whose files Desktop has opened',
    '“Draws as itself” is checked against both files: the mark or visual type, and every encoding or role the picture uses',
    'Lanes 2 and 3 draw with the same code: the gallery entries, FlowView and the plugin entry points, which match Studio markup for markup in mocked Tableau and Power BI hosts (bi-plugin tests)'].map(x => `<li>${esc(x)}</li>`).join('');
  $('#notyet').innerHTML = [
    'Opening these exact files in Tableau Desktop and Power BI Desktop: the sheets with marks and the Power BI visuals beyond bars, lines, tables and cards are new. That run is booked for Sunday on the Windows box',
    'Connecting to a live published data source: today Studio reads the downloaded file. Tableau\'s REST and Metadata APIs come with T6',
    'Placing the frozen picture on a dashboard for you: the workbook holds the native sheet; the image is a download you place'].map(x => `<li>${esc(x)}</li>`).join('');
  $('#foot').innerHTML = `${esc(D.by)} · ${claimCount()} (invented, SYNTHETIC) · built from rows: vizzes.csv, sheets.csv, looks.csv`;

  pickViz(S.viz, true);
})();
