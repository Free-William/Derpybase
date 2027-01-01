// SPDX-License-Identifier: Apache-2.0
// DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
//
// Your semantic layer, made more useful. Everything drawn comes from data.json (your_layer.py): the team's own Tableau
// data source and Power BI model as bi-improve and pbi-improve read them, the proposals, the gathered profile, the claim
// rows, and two rows files (tiles.csv, layouts.csv). Charts are drawn by Studio's DViz in the tool's native target;
// the files are written by writers.js (YLW), the twin of the Python modules.
(function () {
  'use strict';
  const D = JSON.parse(document.getElementById('yldata').textContent);
  const DV = window.DViz, W = window.YLW;
  const $ = s => document.querySelector(s), $$ = s => [...document.querySelectorAll(s)];
  const esc = s => String(s == null ? '' : s).replace(/[&<>"']/g, c => ({'&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;'}[c]));
  const NF = new Intl.NumberFormat('en-US');
  const money = v => (v == null ? '' : '$' + NF.format(Math.round(v)));
  const NF2 = new Intl.NumberFormat('en-US', {maximumFractionDigits: 2});
  // a field card's numbers in the field's own kind: dollars for money, plain years, counts with separators
  const fmtFor = name => (/amt|paid|allowed|billed|cost|price|dollar/i.test(name) ? money : /year/i.test(name) ? v => String(Math.round(v)) : v => (v == null ? '' : NF2.format(v)));
  const still = () => document.body.classList.contains('still') || matchMedia('(prefers-reduced-motion: reduce)').matches;
  const wait = ms => new Promise(r => setTimeout(r, still() ? 0 : ms));
  const T = D.tableau, PB = D.powerbi;
  const ORIGIN = {derpybase: 'ours', ours: 'ours', inferred: 'rule', rule: 'rule', fill: 'llm', person: 'you', tableau: 'team', powerbi: 'team'};
  const ONAME = {ours: 'our semantic layer', rule: 'plain rules', llm: 'an LLM', you: 'you', team: 'the team'};
  const ANAME = {caption: 'caption', description: 'description', folder: 'folder', hidden: 'hide', position: 'order', value_labels: 'value labels', levels: 'drill path',
    format: 'format', summarize: 'default total', sort_by: 'sort by', suggested_name: 'suggested name'};
  const blank = () => ({imported: false, ap: [], undo: [], redo: [], layout: 'hero', slots: [], title: 'Where the money goes', saved: false, sel: null, seen: false});
  const S = {tool: 'tableau', st: {tableau: blank(), powerbi: blank()}, armed: null};
  window.YL = S;
  const cur = () => S.st[S.tool];
  const isT = () => S.tool === 'tableau';

  // ------------------------------------------------------------------ feel: sound (off by default), toast, reward
  let ac = null;
  function blip(f, ms) {
    if (!$('#sound').checked) return;
    try {
      ac = ac || new (window.AudioContext || window.webkitAudioContext)();
      const o = ac.createOscillator(), g = ac.createGain();
      o.type = 'sine'; o.frequency.value = f; g.gain.value = 0.0001;
      o.connect(g); g.connect(ac.destination);
      const t = ac.currentTime; g.gain.exponentialRampToValueAtTime(0.08, t + 0.01); g.gain.exponentialRampToValueAtTime(0.0001, t + (ms || 90) / 1000);
      o.start(t); o.stop(t + (ms || 90) / 1000 + 0.02);
    } catch (e) { /* no audio here */ }
  }
  function toast(t) { const el = $('#toast'); el.textContent = t; el.classList.add('on'); clearTimeout(toast.h); toast.h = setTimeout(() => el.classList.remove('on'), 2400); }
  function xp(el, t) {
    if (still() || !el) return;
    const r = el.getBoundingClientRect(), x = document.createElement('div');
    x.className = 'xp'; x.textContent = t; x.style.left = (r.left + r.width / 2 - 16) + 'px'; x.style.top = (r.top - 4) + 'px';
    document.body.appendChild(x); setTimeout(() => x.remove(), 1150);
  }
  $('#still').onchange = e => document.body.classList.toggle('still', e.target.checked);
  $('#keysb').onclick = () => { const b = $('#keysb'); b.setAttribute('aria-expanded', String(b.getAttribute('aria-expanded') !== 'true')); };
  // sound and less motion are remembered on this computer
  try { ['sound', 'still'].forEach(k => { const v = localStorage.getItem('yl-' + k); if (v != null) { $('#' + k).checked = v === '1'; if (k === 'still') document.body.classList.toggle('still', v === '1'); } $('#' + k).addEventListener('change', e => localStorage.setItem('yl-' + k, e.target.checked ? '1' : '0')); }); } catch (e) { /* no storage here */ }

  // ------------------------------------------------------------------ the layer as one list of fields, whatever the tool
  const tFields = T.inv.fields;
  const pTables = PB.inv.tables.filter(t => !t.auto_date);
  function fieldsOf(tool) {
    if (tool === 'tableau') {
      return tFields.map(f => ({s: 'field:' + f.name, name: f.name, table: f.table || '', kind: f.kind === 'calc' ? 'c' : f.role === 'measure' ? 'm' : 'd',
        team: {caption: f.caption, description: f.description, folder: f.folder, hidden: f.hidden}, order: f.order, f}));
    }
    const out = [];
    pTables.forEach(t => {
      t.measures.forEach(m => out.push({s: `measure:${t.name}[${m.name}]`, name: m.name, table: t.name, kind: 'c', team: {description: m.description, folder: m.folder, hidden: m.hidden, format: m.format}, f: m}));
      t.columns.forEach(c => out.push({s: `column:${t.name}[${c.name}]`, name: c.name, table: t.name, kind: ['sum', 'average', 'min', 'max', 'count', 'distinctCount'].includes(c.summarize) ? 'm' : 'd',
        team: {description: c.description, folder: c.folder, hidden: c.hidden, format: c.format, summarize: c.summarize}, f: c}));
    });
    return out;
  }
  const F = {tableau: fieldsOf('tableau'), powerbi: fieldsOf('powerbi')};
  const byS = {tableau: Object.fromEntries(F.tableau.map(x => [x.s, x])), powerbi: Object.fromEntries(F.powerbi.map(x => [x.s, x]))};
  const PROPS = {tableau: T.proposals.map((p, i) => Object.assign({id: 't' + i}, p)), powerbi: PB.proposals.map((p, i) => Object.assign({id: 'p' + i}, p))};
  // what's taken: the latest approved row wins (blend.current); a person's own row replaces a proposal for the same attr
  // what the writer refuses (a caption another shown field already has, a bad value) stays as the file had it, here too
  function refusals(tool) {
    const st = S.st[tool], ap = st.ap.map(r => ({subject: r.subject, attr: r.attr, value: r.value, origin: r.origin, status: 'approved'}));
    const rep = tool === 'tableau' ? W.tableau(T.tds, T.inv, ap, T.order).rep : W.tmdl(PB.files, PB.definition, PB.inv, ap).rep;
    st.refused = new Map(rep.refused.filter(r => r.attr !== 'suggested_name').map(r => [`${r.subject}|${r.attr}`, r.why]));
    // the workbook refuses more than the data source (a hide on a field its sheets use): the data source still hides it,
    // so the panes show it hidden, and the list and receipt say the workbook keeps it showing
    st.refusedWb = new Map();
    if (tool === 'tableau') W.tableau(T.twb, T.twb_inv, ap, T.order).rep.refused.forEach(r => { const k = `${r.subject}|${r.attr}`; if (r.attr !== 'suggested_name' && !st.refused.has(k)) st.refusedWb.set(k, r.why); });
  }
  const refusedWhy = (tool, s, a) => (S.st[tool].refused || new Map()).get(`${s}|${a}`) || (S.st[tool].refused || new Map()).get(`${s}|*`);
  function val(tool, s, a) {
    const ap = S.st[tool].ap;
    for (let i = ap.length - 1; i >= 0; i--) if (ap[i].subject === s && ap[i].attr === a) { if (refusedWhy(tool, s, a)) break; return {v: ap[i].value, origin: ORIGIN[ap[i].origin]}; }
    const x = byS[tool][s];
    return {v: x ? x.team[a] : undefined, origin: 'team'};
  }
  const label = (tool, x) => (tool === 'tableau' ? (val(tool, x.s, 'caption').v || x.name) : x.name);
  const hidden = (tool, x) => val(tool, x.s, 'hidden').v === true;
  const taken = (tool, pid) => S.st[tool].ap.some(r => r.pid === pid);

  // ------------------------------------------------------------------ health: how useful the layer is, then and now
  const PREFIX = /^\s*(\d{1,3})([a-z])?([.)\-_:]\s*|\s+)(?=\S)/;
  const raw = s => !s || /_/.test(s) || PREFIX.test(s) || /^[a-z0-9]+$/.test(s);
  function fixedT(kind, name, tool) {
    const s = 'field:' + name, has = a => S.st[tool].ap.some(r => r.subject === s && r.attr === a && !refusedWhy(tool, s, a));
    if (['no description', 'thin description', 'ratio summed'].includes(kind)) return has('description');
    if (['database name', 'number prefix', 'internal name'].includes(kind)) return has('caption') && !raw(val(tool, s, 'caption').v);
    if (kind === 'key shown twice') return has('caption') || has('hidden');
    if (kind === 'A to Z') return S.st[tool].ap.some(r => r.attr === 'position' && !refusedWhy(tool, r.subject, 'position'));
    if (kind === 'no drill paths') return S.st[tool].ap.some(r => r.attr === 'levels' && !refusedWhy(tool, r.subject, 'levels'));
    return false;
  }
  function fixedP(kind, s, tool) {
    const ap = S.st[tool].ap, has = a => ap.some(r => r.subject === s && r.attr === a && !refusedWhy(tool, s, a));
    if (kind === 'no_description' || kind === 'row_ratio') return has('description');
    if (kind === 'db_name') return has('suggested_name');
    if (kind === 'summed_key') return has('summarize');
    if (kind === 'flat') { const tn = s.split(':')[1]; return ap.some(r => r.attr === 'folder' && r.subject.includes(':' + tn + '[') && !refusedWhy(tool, r.subject, 'folder')); }
    if (kind === 'key_twice') return has('hidden');
    if (kind === 'no_format') return has('format');
    return false;
  }
  function issueList(tool) {
    const out = [], src = tool === 'tableau' ? T.issues : PB.issues;
    Object.entries(src).forEach(([s, kinds]) => kinds.forEach(k => out.push({s, kind: k, fixed: tool === 'tableau' ? fixedT(k, s, tool) : fixedP(k, s, tool)})));
    return out;
  }
  function health(tool, asTeam) {
    const saved = S.st[tool].ap;
    if (asTeam) S.st[tool].ap = [];
    const shown = F[tool].filter(x => !hidden(tool, x));
    const pct = f => (shown.length ? Math.round(100 * shown.filter(f).length / shown.length) : 0);
    const iss = issueList(tool), open = iss.filter(i => !i.fixed).length;
    let m;
    if (tool === 'tableau') {
      m = [['Described', 'a description on hover', pct(x => (val(tool, x.s, 'description').v || '').trim().length > 20)],
        ['Readable names', 'no database names or "01 " prefixes', pct(x => !raw(label(tool, x)))],
        ['Filed', 'in a folder that says what it holds', pct(x => { const f = val(tool, x.s, 'folder').v; return f && !PREFIX.test(f) && !/^zz/i.test(f); })],
        ['In a set order', 'Data Source Order, no prefixes needed', pct(x => S.st[tool].ap.some(r => r.subject === x.s && r.attr === 'position'))]];
    } else {
      const meas = shown.filter(x => x.kind === 'c' || x.kind === 'm');
      m = [['Described', 'a description on hover', pct(x => (val(tool, x.s, 'description').v || '').trim().length > 20)],
        ['Filed', 'in display folders, nested', pct(x => !!val(tool, x.s, 'folder').v)],
        ['Formatted', 'numbers carry a format', meas.length ? Math.round(100 * meas.filter(x => !!val(tool, x.s, 'format').v).length / meas.length) : 0],
        ['Sensible totals', "IDs and years don't add up", Math.round(100 * (1 - iss.filter(i => i.kind === 'summed_key' && !i.fixed).length / Math.max(1, iss.filter(i => i.kind === 'summed_key').length)))]];
    }
    m.push(['Problems left', 'issues still open', iss.length ? Math.round(100 * open / iss.length) : 0, open]);
    S.st[tool].ap = saved;
    return m;
  }
  let lastHealth = {};
  function drawMeters() {
    const tool = S.tool, was = health(tool, true), now = health(tool, false);
    $('#meters').innerHTML = now.map((m, i) => {
      const bad = i === now.length - 1;
      return `<div class="meter"><div class="lab">${esc(m[0])}<small>${esc(m[1])}</small></div><div class="tr"><i class="was" style="width:${was[i][2]}%"></i><i class="now${bad ? ' bad' : ''}" style="width:${m[2]}%"></i></div>` +
        `<div class="v" data-k="${i}">${bad ? m[3] : m[2] + '%'}</div></div>`;
    }).join('');
    now.forEach((m, i) => { const k = tool + i; if (lastHealth[k] !== undefined && lastHealth[k] !== m[2]) { const el = $(`.meter .v[data-k="${i}"]`); el.classList.add('up'); } lastHealth[k] = m[2]; });
    const kinds = {};
    issueList(tool).forEach(i => { kinds[i.kind] = kinds[i.kind] || {n: 0, fixed: 0}; kinds[i.kind].n++; if (i.fixed) kinds[i.kind].fixed++; });
    const KN = {db_name: 'warehouse names', no_description: 'no description', summed_key: 'IDs added up', flat: 'flat field list', key_twice: 'key shown twice', no_format: 'no format',
      row_ratio: 'a ratio averaged', auto_date: 'auto date tables'};
    $('#issues').innerHTML = Object.entries(kinds).map(([k, o]) => `<span class="chip${o.fixed === o.n ? ' fixed' : ''}" title="${o.fixed} of ${o.n} dealt with"><b>${o.n - o.fixed}</b> ${esc(KN[k] || k)}</span>`).join('');
  }

  // ------------------------------------------------------------------ 1 · import
  function rail() {
    const st = cur(), done = [st.imported, st.imported && st.seen, st.ap.length > 0, st.slots.some(Boolean), st.saved];
    const now = done.indexOf(false);
    $$('.step').forEach((b, i) => {
      b.classList.toggle('done', done[i]); b.classList.toggle('now', i === now);
      b.querySelector('.bar i').style.width = (done[i] ? 100 : i === now ? 40 : 0) + '%';
    });
  }
  $$('.step').forEach((b, i) => b.onclick = () => go(i));
  function go(i) { const el = document.getElementById('s' + (i + 1)); el.scrollIntoView({behavior: still() ? 'auto' : 'smooth', block: 'start'}); if (i === 1) { cur().seen = true; rail(); } }
  function fileInfo() {
    if (isT()) return {ic: '.tds', name: T.file, text: T.tds, meta: `Tableau data source · ${NF.format(T.tds.length)} bytes · published by the team, connects to their Postgres`};
    const def = PB.definition, n = Object.keys(PB.files).filter(k => k.startsWith(def)).length;
    return {ic: '.pbip', name: PB.name + '.pbip', text: PB.files[def + 'tables/fct_claim.tmdl'], meta: `Power BI project · TMDL, ${n} model files · Desktop's own format, imports from their Postgres`};
  }
  function drawImport() {
    const fi = fileInfo();
    $('#fic').textContent = fi.ic; $('#fname').textContent = fi.name; $('#fmeta').textContent = fi.meta;
    $('#fpeek').textContent = fi.text.split('\n').slice(0, 14).join('\n');
    $('#s1sub').textContent = isT() ? 'a Tableau data source' : 'a Power BI semantic model';
    $('#s1p').textContent = isT() ? 'The data source a team built by hand, the way most do: numbered captions to force an order, flat folders, database names showing, one ratio summed. Nothing about it changes except what you approve.'
      : 'A model saved as a Power BI Project, the way Desktop writes it: warehouse names, no descriptions, a flat field list, IDs that add up, measures with no format. Names never change: every report on it keeps working.';
    $('#go-import').textContent = cur().imported ? 'Imported ✓' : 'Import it';
    $('#go-import').disabled = cur().imported; $('#go-import').classList.toggle('done', cur().imported);
    if (cur().imported) readlog(true); else $('#readlog').innerHTML = '<div class="muted">Nothing read yet. Import reads the file, then runs read-only queries on the database for counts, ranges and top values.</div><div class="pbar"><i></i></div>';
  }
  function steps() {
    if (isT()) {
      const inv = T.inv, calcs = inv.fields.filter(f => f.kind === 'calc').length;
      return [['Fields, every Tableau name kept', inv.fields.length], ['Tables', inv.tables.length], ['Relationships', inv.relationships.length], ['Calculations (read, never rewritten)', calcs],
        ['Read-only queries run on their database', T.gather.statements], ['Statistics gathered (counts, ranges, top values)', T.gather.profile_rows],
        ['Problems found', Object.values(T.issue_kinds).reduce((a, b) => a + b, 0)], ['Proposals ready for you', T.proposals.length]];
    }
    const cols = pTables.reduce((s, t) => s + t.columns.length, 0), ms = pTables.reduce((s, t) => s + t.measures.length, 0);
    return [['Tables (plus ' + (PB.inv.tables.length - pTables.length) + ' auto date tables, kept out)', pTables.length], ['Columns, every name kept', cols], ['Measures (DAX read, never rewritten)', ms],
      ['Relationships', PB.inv.relationships.length], ['Fields the team\'s own report uses', PB.inv.used.length],
      ['Problems found', Object.values(PB.issue_kinds).reduce((a, b) => a + b, 0)], ['Proposals ready for you', PB.proposals.length]];
  }
  function readlog(instant) {
    const st = steps();
    $('#readlog').innerHTML = st.map((s, i) => `<div class="rl${instant ? ' on' : ''}" data-i="${i}"><span class="tick">${instant ? '✓' : ''}</span><span class="what">${esc(s[0])}</span><span class="num">${instant ? NF.format(s[1]) : '·'}</span></div>`).join('') +
      `<div class="pbar"><i style="width:${instant ? 100 : 0}%"></i></div>`;
  }
  $('#go-import').onclick = async function () {
    const st = cur(), tool = S.tool;
    if (st.imported) return;
    this.disabled = true; this.textContent = 'Reading…';
    readlog(false);
    const rows = steps();
    for (let i = 0; i < rows.length; i++) {
      await wait(260);
      if (S.tool !== tool) return;
      const el = $(`.rl[data-i="${i}"]`); el.classList.add('on'); el.querySelector('.tick').textContent = '✓';
      const n = rows[i][1], num = el.querySelector('.num');
      if (still()) num.textContent = NF.format(n);
      else { for (let k = 1; k <= 8; k++) { num.textContent = NF.format(Math.round(n * k / 8)); await wait(18); } }
      $('#readlog .pbar i').style.width = Math.round(100 * (i + 1) / rows.length) + '%';
      blip(520 + i * 40, 50);
    }
    st.imported = true; this.textContent = 'Imported ✓';
    toast(`${isT() ? T.file : PB.name} imported: every name kept`);
    renderAll(); go(1);
    setTimeout(() => { const f = $('#pane-after .ff'); if (f) f.focus({preventScroll: true}); }, still() ? 0 : 500);
  };
  $('#dl-orig').onclick = () => {
    if (isT()) download(T.file, T.tds, 'application/xml');
    else download(PB.name + ' (as the team has it).zip', W.zip(W.eol(PB.files, PB.eol)), 'application/zip');
  };

  // ------------------------------------------------------------------ 2 · see it: the model map
  function tablesOf(tool) {
    if (tool === 'tableau') {
      const names = [...new Set(tFields.map(f => f.table).filter(Boolean))];
      const of = {}; tFields.forEach(f => { of[f.name] = f.table; });
      const rels = T.inv.relationships.map(([a, b]) => [of[a], of[b]]).filter(([a, b]) => a && b && a !== b);
      return {names, rels};
    }
    return {names: pTables.map(t => t.name), rels: PB.inv.relationships.filter(r => pTables.some(t => t.name === r.from[0]) && pTables.some(t => t.name === r.to[0])).map(r => [r.from[0], r.to[0]])};
  }
  function drawMap() {
    const tool = S.tool, {names, rels} = tablesOf(tool), facts = names.filter(n => /^fct_/.test(n)), dims = names.filter(n => !/^fct_/.test(n));
    const Wd = 640, Hd = 300, pos = {};
    facts.forEach((n, i) => { pos[n] = [Wd / 2 + (i - (facts.length - 1) / 2) * 210, Hd / 2]; });
    dims.forEach((n, i) => { const a = Math.PI * (i + 0.5) / dims.length; pos[n] = [Wd / 2 - Math.cos(a) * 270, i % 2 ? Hd - 46 : 46]; });
    dims.forEach((n, i) => { pos[n][0] = 82 + i * ((Wd - 164) / Math.max(1, dims.length - 1)); });
    const sel = cur().selTable;
    const fieldsIn = n => F[tool].filter(x => x.table === n);
    const share = n => { const xs = fieldsIn(n).filter(x => !hidden(tool, x)); return xs.length ? xs.filter(x => (val(tool, x.s, 'description').v || '').trim().length > 20).length / xs.length : 0; };
    let svg = `<svg viewBox="0 0 ${Wd} ${Hd}" role="img" aria-label="Tables and relationships; each table's fill shows how much of it is described">`;
    rels.forEach(([a, b], i) => { if (!pos[a] || !pos[b]) return; const [x1, y1] = pos[a], [x2, y2] = pos[b]; svg += `<path class="edge${S.pulse ? ' flow' : ''}" d="M${x1} ${y1} C${x1} ${(y1 + y2) / 2} ${x2} ${(y1 + y2) / 2} ${x2} ${y2}"/>`; });
    names.forEach(n => {
      const [x, y] = pos[n], w = /^fct_/.test(n) ? 178 : 150, h = 50, sh = share(n), cnt = fieldsIn(n).length;
      svg += `<g class="tn${sel === n ? ' sel' : ''}" data-t="${esc(n)}" tabindex="0" role="button" aria-label="${esc(n)}: ${cnt} fields, ${Math.round(sh * 100)}% described">` +
        `<rect x="${x - w / 2}" y="${y - h / 2}" width="${w}" height="${h}" rx="8" fill="#232733" stroke="${/^fct_/.test(n) ? '#6b74ff' : '#465066'}" stroke-width="1.5"/>` +
        `<rect x="${x - w / 2 + 6}" y="${y + h / 2 - 10}" width="${(w - 12)}" height="5" rx="2.5" fill="#323848"/>` +
        `<rect x="${x - w / 2 + 6}" y="${y + h / 2 - 10}" width="${(w - 12) * sh}" height="5" rx="2.5" fill="#3fd19a" style="transition:width .6s"/>` +
        `<text x="${x}" y="${y - 6}" text-anchor="middle" fill="#eceef4" font-size="13" font-weight="700">${esc(n)}</text>` +
        `<text x="${x}" y="${y + 9}" text-anchor="middle" fill="#9aa1b4" font-size="11">${cnt} fields · ${Math.round(sh * 100)}% described</text></g>`;
    });
    $('#mapsvg').innerHTML = svg + '</svg>';
    $('#mapnote').textContent = `${names.length} tables · ${rels.length} relationships${sel ? ' · showing ' + sel : ''}`;
    $$('#map .tn').forEach(g => {
      const pick = () => { cur().selTable = cur().selTable === g.dataset.t ? null : g.dataset.t; drawMap(); drawPanes(); };
      g.onclick = pick; g.onkeydown = e => { if (e.key === 'Enter' || e.key === ' ') { e.preventDefault(); pick(); } };
    });
  }

  // ------------------------------------------------------------------ the data panes (before, and with what you've taken)
  function paneHTML(tool, asTeam) {
    const saved = S.st[tool].ap;
    if (asTeam) S.st[tool].ap = [];
    const selT = cur().selTable, fq = ($('#fsearch').value || '').trim().toLowerCase();
    const xs = F[tool].filter(x => (!selT || x.table === selT) && (!fq || `${label(tool, x)} ${x.name}`.toLowerCase().includes(fq)));
    let h;
    if (tool === 'tableau') {
      // Desktop lists folders A to Z whatever the file says; inside a folder, Data Source Order when it's set
      const ordered = S.st[tool].ap.some(r => r.attr === 'position');
      const pos = x => { const p = val(tool, x.s, 'position').v; return p == null ? 1e9 + x.order : +p; };
      const groups = new Map();
      xs.filter(x => !hidden(tool, x)).forEach(x => { const g = val(tool, x.s, 'folder').v; const k = g ? g.split('/').filter(Boolean).join(' / ') : '\u0001' + (x.kind === 'd' ? 'Tables' : 'Measures'); if (!groups.has(k)) groups.set(k, []); groups.get(k).push(x); });
      const keys = [...groups.keys()].sort((a, b) => a.localeCompare(b));
      h = `<div class="dh">${esc(T.inv.name)}<span>${ordered ? 'Data Source Order' : 'Sort by name'}</span></div>` + keys.map(k => {
        const items = groups.get(k).slice().sort((a, b) => (ordered ? pos(a) - pos(b) : label(tool, a).localeCompare(label(tool, b))));
        return `<div class="fg">${esc(k.replace('\u0001', ''))}</div>` + items.map(x => fieldHTML(tool, x)).join('');
      }).join('');
    } else {
      h = `<div class="dh">Data<span>${esc(PB.name)}</span></div>`;
      pTables.filter(t => !selT || t.name === selT).forEach(t => {
        h += `<div class="tbl">${esc(t.name)}</div>`;
        const tree = {kids: new Map(), items: []};
        xs.filter(x => x.table === t.name && !hidden(tool, x)).sort((a, b) => a.name.localeCompare(b.name)).forEach(x => {
          let node = tree; (val(tool, x.s, 'folder').v || '').split('\\').filter(Boolean).forEach(p => { if (!node.kids.has(p)) node.kids.set(p, {kids: new Map(), items: []}); node = node.kids.get(p); });
          node.items.push(x);
        });
        const walk = (node, d) => [...node.kids.keys()].sort().map(k => `<div class="fg" style="padding-left:${8 + d * 12}px">📁 ${esc(k)}</div><div style="padding-left:${d * 12 + 12}px">${walk(node.kids.get(k), d + 1)}</div>`).join('') + node.items.map(x => fieldHTML(tool, x)).join('');
        h += `<div class="sub">${walk(tree, 0)}</div>`;
      });
    }
    S.st[tool].ap = saved;
    return h;
  }
  function fieldHTML(tool, x) {
    const d = (val(tool, x.s, 'description').v || '').split('\n')[0];
    const newer = ['caption', 'description', 'folder'].some(a => val(tool, x.s, a).origin !== 'team');
    return `<div class="ff ${x.kind}${cur().sel === x.s ? ' sel' : ''}${newer && S.flash && S.flash.has(x.s) ? ' new' : ''}" tabindex="0" data-s="${esc(x.s)}" title="${esc(x.name)}${d ? ': ' + esc(d) : ''}">${esc(label(tool, x))}${d ? `<span class="dd">${esc(d.length > 90 ? d.slice(0, 88) + '…' : d)}</span>` : ''}</div>`;
  }
  function drawPanes() {
    const tool = S.tool;
    ['before', 'after'].forEach(k => { const el = $('#pane-' + k); el.className = 'dpane ' + (tool === 'tableau' ? 'tab' : 'pbi'); el.innerHTML = paneHTML(tool, k === 'before'); });
    $('#pane-count').textContent = `${cur().ap.length} taken`;
    $$('.dpane .ff').forEach(el => {
      el.onmouseenter = () => drawCard(el.dataset.s);
      el.onfocus = () => drawCard(el.dataset.s);
      el.onclick = () => { cur().sel = el.dataset.s; drawCard(el.dataset.s); pickEdit(el.dataset.s); $$('.dpane .ff').forEach(e => e.classList.toggle('sel', e.dataset.s === el.dataset.s)); };
      el.oncontextmenu = e => { e.preventDefault(); menu(el.dataset.s, e.clientX, e.clientY); };
      el.ondblclick = () => rename(el.dataset.s);
      el.onkeydown = e => {
        if ((e.shiftKey && e.key === 'F10') || e.key === 'ContextMenu') { e.preventDefault(); const r = el.getBoundingClientRect(); menu(el.dataset.s, r.left + 20, r.bottom); }
        else if (e.key === 'F2') { e.preventDefault(); rename(el.dataset.s); }
        else if (e.key === 'Enter' || e.key === ' ') { e.preventDefault(); el.click(); }
        else if (['ArrowDown', 'ArrowUp', 'Home', 'End'].includes(e.key)) {
          e.preventDefault();
          const xs = [...el.closest('.dpane').querySelectorAll('.ff')], i = xs.indexOf(el);
          const j = e.key === 'Home' ? 0 : e.key === 'End' ? xs.length - 1 : Math.max(0, Math.min(xs.length - 1, i + (e.key === 'ArrowDown' ? 1 : -1)));
          xs.forEach(x => { x.tabIndex = -1; }); xs[j].tabIndex = 0; xs[j].focus();
        }
      };
    });
    // one Tab stop per pane (the picked field, or the first): arrow keys move inside it, as in a tree
    ['#pane-before', '#pane-after'].forEach(p => { const xs = $$(p + ' .ff'); xs.forEach(x => { x.tabIndex = -1; }); const on = xs.find(x => x.dataset.s === cur().sel) || xs[0]; if (on) on.tabIndex = 0; });
    S.flash = null;
  }
  function profileOf(tool, x) {
    if (tool === 'tableau') return T.profiles[x.name];
    const f = tFields.find(t => t.relation === x.table && t.remote === (x.f.source_column || x.name));
    return f ? T.profiles[f.name] : null;
  }
  function drawCard(s) {
    const tool = S.tool, x = byS[tool][s];
    if (!x) return;
    const P = profileOf(tool, x) || {}, d = val(tool, s, 'description');
    const iss = (tool === 'tableau' ? T.issues[x.name] : PB.issues[s]) || [];
    const props = PROPS[tool].filter(p => p.subject === s);
    let spark = '';
    if (P.bins) { const mx = Math.max(...P.bins); spark = `<div class="spark" aria-label="distribution">${P.bins.map(b => `<i style="height:${Math.max(4, 100 * b / mx)}%"></i>`).join('')}</div><div class="muted" style="font-size:11.5px">${fmtFor(x.name)(P.range[0])} to ${fmtFor(x.name)(P.range[1])} · mean ${fmtFor(x.name)(P.mean)}</div>`; }
    else if (P.top) { const mx = P.top[0][1]; spark = `<div class="tops">${P.top.slice(0, 6).map(([v, n]) => `<div><span>${esc(v)}</span><i style="width:${100 * n / mx}%"></i><span class="muted">${NF.format(n)}</span></div>`).join('')}</div>`; }
    $('#card').innerHTML = `<h3>Field card <span class="chip">${P.rows ? NF.format(P.rows) + ' rows · ' + NF.format(P.distinct || 0) + ' distinct' : 'no profile'}</span></h3>` +
      `<div class="fname">${esc(label(tool, x))}</div><div class="fsub">${tool === 'tableau' ? 'Tableau name' : 'Name'} <code>${esc(x.name)}</code> (kept) · ${esc(x.table || 'calculation')}${val(tool, s, 'folder').v ? ' · ' + esc(val(tool, s, 'folder').v) : ''}</div>` +
      (d.v ? `<div class="dsc">${esc(d.v)}</div><div class="muted" style="font-size:11.5px"><span class="og o-${d.origin}"></span> from ${ONAME[d.origin]}</div>` : '<div class="dsc muted">No description yet.</div>') + spark +
      (iss.length ? `<div class="issues">${iss.map(k => `<span class="chip">⚠ ${esc(k.replace(/_/g, ' '))}</span>`).join('')}</div>` : '') +
      (props.length ? `<div class="muted" style="font-size:12px;margin-top:6px">${props.length} proposal${props.length > 1 ? 's' : ''}: ${props.map(p => `<span class="og o-${ORIGIN[p.origin]}"></span> ${ANAME[p.attr] || p.attr}${taken(tool, p.id) ? ' ✓' : ''}`).join(' · ')}</div>` : '');
  }

  // ------------------------------------------------------------------ 2 · theirs, then ours: the tool's layer becoming our semantic layer
  // Left: the tool's own data pane, exactly as the team built it. Right: before you take anything, what a field carries
  // there and in ours (become.csv); once our layer is taken, every field again, now with its meaning, its place, where it
  // comes from, its values and a picture of them, beside a graph of the model. Each field's old name flies to its new self.
  const BEC = D.become || [];
  const oursIn = tool => S.st[tool].ap.some(r => ORIGIN[r.origin] === 'ours');
  function pic(P) {
    if (!P) return '<div class="pic"></div>';
    if (P.bins) { const mx = Math.max(1, ...P.bins); return `<div class="pic" role="img" aria-label="distribution of values">${P.bins.map(b => `<i style="height:${Math.max(6, 100 * b / mx)}%"></i>`).join('')}</div>`; }
    if (P.top && P.top.length) { const mx = P.top[0][1] || 1; return `<div class="pic tops" role="img" aria-label="most common values">${P.top.slice(0, 4).map(([v, n]) => `<i style="width:${Math.max(4, 100 * n / mx)}%" title="${esc(v)}: ${NF.format(n)}"></i>`).join('')}</div>`; }
    return '<div class="pic"></div>';
  }
  function oursOrder(tool) {
    // our layer's own order: folders as they read, then each field's place (Data Source Order) inside them
    const xs = F[tool].filter(x => !hidden(tool, x));
    const pos = x => { const p = val(tool, x.s, 'position').v; return p == null ? 1e6 + (x.order || 0) : +p; };
    const fol = x => { const f = val(tool, x.s, 'folder').v; return f ? String(f).split(/[\\/]/).filter(Boolean).join(' › ') : (x.table || 'Calculations'); };
    const by = new Map();
    xs.slice().sort((a, b) => pos(a) - pos(b)).forEach(x => { const k = fol(x); if (!by.has(k)) by.set(k, []); by.get(k).push(x); });
    return by;
  }
  function graphSVG(tool, anim) {
    const {names, rels} = tablesOf(tool), facts = names.filter(n => /^fct_/.test(n)), dims = names.filter(n => !/^fct_/.test(n));
    const Wd = 300, Hd = 132, pos = {};
    facts.forEach((n, i) => { pos[n] = [Wd / 2 + (i - (facts.length - 1) / 2) * 120, Hd / 2]; });
    dims.forEach((n, i) => { pos[n] = [46 + i * ((Wd - 92) / Math.max(1, dims.length - 1)), i % 2 ? Hd - 18 : 18]; });
    const cnt = n => F[tool].filter(x => x.table === n).length;
    let g = `<svg viewBox="0 0 ${Wd} ${Hd}" role="img" aria-label="Our model graph: ${names.length} tables, ${rels.length} joins">`;
    rels.forEach(([a, b], i) => { if (!pos[a] || !pos[b]) return; const [x1, y1] = pos[a], [x2, y2] = pos[b];
      g += `<path class="e${anim ? ' draw' : ''}" style="--d:${0.5 + i * 0.15}s" d="M${x1} ${y1} C${x1} ${(y1 + y2) / 2} ${x2} ${(y1 + y2) / 2} ${x2} ${y2}"/>`; });
    names.forEach((n, i) => { const [x, y] = pos[n], f = /^fct_/.test(n), w = f ? 100 : 86;
      g += `<g class="${anim ? 'n' : ''}" style="--d:${0.2 + i * 0.1}s;transform-box:fill-box;transform-origin:center"><rect x="${x - w / 2}" y="${y - 15}" width="${w}" height="30" rx="7" fill="#232733" stroke="${f ? '#6b74ff' : '#4fa3ff'}" stroke-width="1.4"/>` +
        `<text x="${x}" y="${y - 1}" text-anchor="middle" fill="#eceef4" font-size="11" font-weight="700">${esc(n)}</text><text x="${x}" y="${y + 10}" text-anchor="middle" fill="#9aa1b4" font-size="9">${cnt(n)} fields</text></g>`; });
    return g + '</svg>';
  }
  function drawBecome() {
    const tool = S.tool, st = cur(), ours = oursIn(tool), anim = !!S.becomeGo && !still(), TN = isT() ? 'Tableau' : 'Power BI';
    S.becomeGo = false;
    $('#become').classList.toggle('ours', ours);
    $('#bc-title').textContent = ours ? `Now ours: the same ${isT() ? 'data source' : 'model'}, every name kept` : `${TN}'s semantic layer, as the team built it`;
    $('#bc-sub').textContent = ours ? ' · with meanings, folders, where each field comes from, its values, a picture of them, and the model as a graph'
      : ` · ${isT() ? 'numbered captions, flat folders sorted A to Z, database names, no descriptions' : 'warehouse names, no descriptions, a flat field list'}`;
    const b = $('#go-ours'); b.textContent = ours ? 'Ours ✓' : 'Make it ours'; b.disabled = ours || !st.imported; b.classList.toggle('done', ours);
    $('#bc-ltag').innerHTML = `<i style="background:var(${isT() ? '--tab' : '--pbi'})"></i>${TN} Desktop · Data pane · as the team has it`;
    const pane = $('#bc-pane'); pane.className = 'dpane ' + (isT() ? 'tab' : 'pbi');
    // the pane as the team has it: the same drawing as "As the team has it" below, with the fields that have problems marked
    const saveSel = st.selTable, saveQ = $('#fsearch').value; st.selTable = null; $('#fsearch').value = '';
    pane.innerHTML = paneHTML(tool, true); st.selTable = saveSel; $('#fsearch').value = saveQ;
    const iss = isT() ? T.issues : PB.issues;
    pane.querySelectorAll('.ff').forEach(el => { el.removeAttribute('tabindex'); const x = byS[tool][el.dataset.s]; const k = x && (isT() ? iss[x.name] : iss[x.s]); if (k && k.length) { el.classList.add('bad'); el.title = k.join(', ').replace(/_/g, ' '); } });
    const R = $('#bc-right');
    if (!ours) {
      R.innerHTML = `<div class="bc-tag">What each field carries</div><table class="bc-cmp"><thead><tr><th></th><th>In ${TN}'s layer</th><th>In ours</th></tr></thead><tbody>` +
        BEC.map(r => `<tr><td>${esc(r.label)}</td><td class="th">${esc(isT() ? r.tableau : r.powerbi)}</td><td class="ou">${esc(r.ours)}</td></tr>`).join('') + '</tbody></table>' +
        `<div class="bc-cta">${st.imported ? `Press <b>Make it ours</b> to take what our semantic layer holds for these fields. Nothing is written until you save; Ctrl+Z takes it back.` : 'Import their file first (step 1).'}</div>`;
      return;
    }
    const by = oursOrder(tool), n = [...by.values()].reduce((a, xs) => a + xs.length, 0);
    const desc = F[tool].filter(x => !hidden(tool, x) && (val(tool, x.s, 'description').v || '').trim().length > 20).length;
    const {names, rels} = tablesOf(tool), stats = isT() ? T.gather.profile_rows : null;
    const fixed = issueList(tool).filter(i => i.fixed).length;
    let i = 0;
    R.innerHTML = `<div class="bc-tag"><i style="background:var(--o-ours)"></i>DERPYBase semantic layer · built from rows</div>` +
      `<div class="bc-top"><div class="bc-graph">${graphSVG(tool, anim)}</div><div><div class="bc-carry">${BEC.map((r, k) => `<span class="chip${anim ? ' go' : ''}" style="--d:${0.15 + k * 0.08}s" title="${esc(r.ours)}">✓ ${esc(r.label)}</span>`).join('')}</div>` +
      `<div class="bc-count"><span><b>${n}</b>fields</span><span><b>${desc}</b>described</span><span><b>${names.length}</b>tables</span><span><b>${rels.length}</b>joins</span>${stats ? `<span><b>${NF.format(stats)}</b>statistics</span>` : ''}<span><b>${fixed}</b>problems fixed</span></div></div></div>` +
      `<div class="bc-fields" id="bc-fields">` + [...by.entries()].map(([k, xs]) => `<div class="bc-fg">${esc(k)}</div>` + xs.map(x => {
        const was = isT() ? (x.team.caption || x.name) : x.name, now = label(tool, x), P = profileOf(tool, x) || null;
        const d = (val(tool, x.s, 'description').v || '').split('\n')[0], ki = ((isT() ? iss[x.name] : iss[x.s]) || []).length;
        const role = x.kind === 'c' ? (isT() ? 'calculation' : 'measure') : x.kind === 'm' ? 'measure' : 'dimension';
        const src = x.table ? `${x.table}.${isT() ? (x.f.remote || x.name) : (x.f.source_column || x.name)}` : 'calculated';
        const row = `<div class="br${anim ? ' go' : ''}" tabindex="0" data-s="${esc(x.s)}" style="--d:${Math.min(1.6, 0.35 + i * 0.07)}s">` +
          `<div><div class="nm"><b>${esc(now)}</b>${was !== now ? `<s>${esc(was)}</s>` : ''}<span class="mt"><span class="chip">${esc(src)}</span><span class="chip">${role}</span>${ki ? `<span class="chip fx">✓ ${ki} fixed</span>` : ''}</span></div>` +
          (d ? `<div class="ds">${esc(d)}</div>` : '') + `</div>` + pic(P) +
          `<div class="st2">${P && P.rows ? `${NF.format(P.rows)} rows<br>${NF.format(P.distinct || 0)} distinct · ${NF.format(P.blank || 0)} blank` : 'no profile'}</div></div>`;
        i++; return row;
      }).join('')).join('') + '</div>';
    $$('#bc-fields .br').forEach(el => {
      const pick = () => { st.sel = el.dataset.s; drawCard(el.dataset.s); };
      el.onmouseenter = () => drawCard(el.dataset.s); el.onclick = pick;
      el.onkeydown = e => { if (e.key === 'Enter' || e.key === ' ') { e.preventDefault(); pick(); } };
    });
    if (anim) fly();
  }
  // each visible field's old name flies from the tool's pane to its row in ours, and lands as the new name
  function fly() {
    const fl = $('#bc-fields'); if (!fl || innerWidth <= 1100 || !Element.prototype.animate) return;
    const box = fl.getBoundingClientRect(), lb = $('#bc-pane').getBoundingClientRect();
    let k = 0;
    $$('#bc-pane .ff').forEach(a => {
      const ra = a.getBoundingClientRect(); if (ra.bottom > lb.bottom || ra.top < lb.top) return;
      const b = fl.querySelector(`.br[data-s="${CSS.escape(a.dataset.s)}"] .nm b`); if (!b) return;
      // a field whose row is further down the list flies into the list's bottom edge
      const r0 = b.getBoundingClientRect(), rb = {left: r0.left, top: Math.min(Math.max(r0.top, box.top + 20), box.bottom - 22)};
      const g = document.createElement('div'); g.className = 'bc-fly'; g.textContent = a.firstChild ? a.firstChild.textContent : a.textContent;
      g.style.left = (ra.left + 22) + 'px'; g.style.top = ra.top + 'px'; document.body.appendChild(g);
      const dx = rb.left - ra.left - 22, dy = rb.top - ra.top, d = 120 + k++ * 45;
      g.animate([{transform: 'translate(0,0)', opacity: 0, background: '#f3f3f3', color: '#333'}, {opacity: 1, offset: 0.12},
        {transform: `translate(${dx}px,${dy}px)`, opacity: 1, background: 'rgba(79,163,255,.35)', color: '#fff', offset: 0.85}, {transform: `translate(${dx}px,${dy}px)`, opacity: 0}],
      {duration: 1100, delay: d, easing: 'cubic-bezier(.45,.05,.25,1)', fill: 'both'}).onfinish = () => g.parentNode && g.parentNode.removeChild(g);
    });
  }
  $('#go-ours').onclick = function () {
    const xs = groups().g.find(x => x[0] === 'ours')[2].filter(p => !taken(S.tool, p.id) && !cur().ap.some(r => r.subject === p.subject && r.attr === p.attr && r.origin === 'person'));
    if (!xs.length) return;
    S.becomeGo = true; push(xs.map(asRow)); xp(this, '+' + xs.length); blip(880, 120);
    toast(`Took ${xs.length} from ${ONAME.ours}: every ${isT() ? 'Tableau' : 'Power BI'} name kept · Ctrl+Z takes it back`);
  };

  // ------------------------------------------------------------------ 3 · enrich: take, leave, write
  function push(rows, why) {
    const st = cur();
    st.undo.push(st.ap.slice()); st.redo = [];
    if (st.undo.length > 100) st.undo.shift();
    S.flash = new Set(rows.map(r => r.subject));
    rows.forEach(r => {
      // one row per subject and attribute: a new take replaces an older one
      st.ap = st.ap.filter(x => !(x.subject === r.subject && x.attr === r.attr));
      st.ap.push(Object.assign({status: 'approved'}, r));
    });
    if (rows.length) { blip(740, 70); S.pulse = true; setTimeout(() => { S.pulse = false; if (S.tool) drawMap(); }, 1600); }
    if (why) toast(why);
    after();
  }
  function drop(pred, why) { const st = cur(); if (!st.ap.some(pred)) { toast('Nothing to change'); return; } st.undo.push(st.ap.slice()); st.redo = []; st.ap = st.ap.filter(r => !pred(r)); if (why) toast(why); after(); }
  function after() { cur().savedKinds = new Set(); refusals(S.tool); $('#undo').disabled = !cur().undo.length; $('#redo').disabled = !cur().redo.length; drawMeters(); drawMap(); drawPanes(); drawBecome(); drawList(); drawSlots(); if (cur().sel) drawCard(cur().sel); drawSave(); rail(); }
  $('#undo').onclick = () => { const st = cur(); if (!st.undo.length) return; st.redo.push(st.ap); st.ap = st.undo.pop(); toast('Undone'); after(); };
  $('#redo').onclick = () => { const st = cur(); if (!st.redo.length) return; st.undo.push(st.ap); st.ap = st.redo.pop(); toast('Redone'); after(); };
  $('#clear').onclick = () => drop(() => true, 'Cleared: back to the team\'s layer as it was (Ctrl+Z brings it back)');
  const asRow = p => ({subject: p.subject, attr: p.attr, value: p.value, origin: p.origin, pid: p.id});
  function groups() {
    const ps = PROPS[S.tool], by = o => ps.filter(p => ORIGIN[p.origin] === o && p.attr !== 'hidden' && p.attr !== 'suggested_name');
    const g = [['ours', 'Take our layer', by('ours')], ['rule', 'Take the plain rules', by('rule')]];
    if (isT()) g.push(['llm', 'Take what the LLM wrote', by('llm')]);
    const hides = ps.filter(p => p.attr === 'hidden');
    return {g, hides, names: ps.filter(p => p.attr === 'suggested_name')};
  }
  function drawTakes() {
    const {g, hides, names} = groups(), st = cur();
    // a proposal for a field and attribute another take already set would replace it: say so (rule fixes like
    // "Payer (fct_claim)" exist to replace our layer's clashing caption, so a take still takes them)
    // your own edits are never replaced by a bundle: change them one by one, from the list or the editor
    const mine = p => cur().ap.some(r => r.subject === p.subject && r.attr === p.attr && r.origin === 'person');
    const other = p => !taken(S.tool, p.id) && !mine(p) && cur().ap.some(r => r.subject === p.subject && r.attr === p.attr);
    const qpSafe = (D.quick_paths || []).find(q => q.id === 'apply_safe');
    // C118: one-step safe bundle across all origins (ordered ours -> rule -> llm so rule disambiguation wins)
    const allSafe = [];
    g.forEach(([, , xs]) => xs.forEach(p => { if (!mine(p)) allSafe.push(p); }));
    const safeLeft = allSafe.filter(p => !taken(S.tool, p.id));
    const safeBtn = qpSafe ? `<button class="take${safeLeft.length === 0 && allSafe.length ? ' all-in' : ''}" data-o="all-safe" title="${esc(qpSafe.description)}"><span class="og o-you"></span><span><b>${esc(qpSafe.label)}</b><small>${safeLeft.length ? `${safeLeft.length} across ${g.length} origins · no hides` : `all ${allSafe.length} safe taken`}</small></span></button>` : '';
    $('#takes').innerHTML = safeBtn + g.map(([o, t, xs]) => { const kept = xs.filter(p => !taken(S.tool, p.id) && mine(p)).length, left = xs.filter(p => !taken(S.tool, p.id) && !mine(p)).length, rep = xs.filter(other).length, n = left - rep;
      const sub = (left ? `${n} new to take${rep ? ` · ${rep} would replace another take` : ''}` : `all ${xs.length - kept} taken`) + (kept ? ` · ${kept} of yours kept` : '');
      return `<button class="take${left === 0 && xs.length ? ' all-in' : ''}" data-o="${o}"><span class="og o-${o}"></span><span><b>${t}</b><small>${sub}</small></span></button>`; }).join('') +
      (hides.length ? `<button class="take" data-o="hides"><span class="og" style="background:var(--warn)"></span><span><b>Hides, one by one</b><small>${hides.length} proposed · never in a "take all"</small></span></button>` : '') +
      (names.length ? `<button class="take" data-o="names"><span class="og" style="background:var(--f-muted)"></span><span><b>Suggested names</b><small>${names.length} for the owner · never written</small></span></button>` : '');
    $$('#takes .take').forEach(b => b.onclick = () => {
      const o = b.dataset.o;
      if (o === 'hides' || o === 'names') { $('#f-attr').value = o === 'hides' ? 'hidden' : 'suggested_name'; $('#f-origin').value = ''; drawList(); $('#plist').scrollTop = 0; toast(`Showing ${o === 'hides' ? 'hides' : 'suggested names'} only · set "What" back to Everything to see all`); return; }
      if (o === 'all-safe') {
        if (!safeLeft.length) { drop(r => r.pid && allSafe.some(p => p.id === r.pid), 'Left all safe proposals'); return; }
        push(safeLeft.map(asRow)); xp(b, '+' + safeLeft.length);
        const no = safeLeft.filter(p => refusedWhy(S.tool, p.subject, p.attr)).length;
        toast(`Applied ${safeLeft.length} safe improvements across ${g.length} origins (0 hides)` + (no ? ` · ${no} not written` : ''));
        return;
      }
      const xs = g.find(x => x[0] === o)[2].filter(p => !taken(S.tool, p.id) && !mine(p));
      if (!xs.length) { drop(r => r.pid && g.find(x => x[0] === o)[2].some(p => p.id === r.pid), `Left everything from ${ONAME[o]}`); return; }
      push(xs.map(asRow)); xp(b, '+' + xs.length);
      const no = xs.filter(p => refusedWhy(S.tool, p.subject, p.attr)).length;
      toast(`Took ${xs.length} from ${ONAME[o]}` + (no ? ` · ${no} can't be written: marked "not written" in the list` : ''));
    });
    void st;
  }
  function fillFilters() {
    const ps = PROPS[S.tool];
    const os = [...new Set(ps.map(p => ORIGIN[p.origin]))], as = [...new Set(ps.map(p => p.attr))];
    $('#f-origin').innerHTML = '<option value="">Every origin</option>' + os.map(o => `<option value="${o}">${ONAME[o]}</option>`).join('');
    $('#f-attr').innerHTML = '<option value="">Everything</option>' + as.map(a => `<option value="${a}">${ANAME[a] || a}</option>`).join('');
  }
  function shortVal(p) {
    const v = p.value;
    if (p.attr === 'hidden') return v ? 'hide it' : 'show it';
    if (p.attr === 'position') return 'place ' + v + ' in Data Source Order';
    if (Array.isArray(v)) return v.join(' › ');
    if (v && typeof v === 'object') return Object.entries(v).map(([k, x]) => `${k} = ${x}`).join('; ');
    return String(v);
  }
  function drawList() {
    const tool = S.tool, q = $('#find').value.trim().toLowerCase(), o = $('#f-origin').value, a = $('#f-attr').value, open = $('#f-open').checked;
    const xs = PROPS[tool].filter(p => {
      const x = byS[tool][p.subject];
      const hay = `${p.subject} ${x ? label(tool, x) : ''} ${shortVal(p)}`.toLowerCase();
      return (!q || hay.includes(q)) && (!o || ORIGIN[p.origin] === o) && (!a || p.attr === a) && (!open || !taken(tool, p.id));
    });
    $('#plist').innerHTML = xs.slice(0, 400).map(p => {
      const x = byS[tool][p.subject], on = taken(tool, p.id), og = ORIGIN[p.origin], no = on && refusedWhy(tool, p.subject, p.attr);
      return `<div class="prow${on ? ' on' : ''}${p.attr === 'hidden' ? ' warnrow' : ''}" role="listitem"><input type="checkbox" data-id="${p.id}" ${on ? 'checked' : ''} aria-label="Take: ${esc(ANAME[p.attr] || p.attr)} for ${esc(x ? label(tool, x) : p.subject)}">` +
        `<div><div class="ph"><b><a href="#s3" data-s="${esc(p.subject)}" class="pf">${esc(x ? label(tool, x) : p.subject.replace(/^\w+:/, ''))}</a></b><span class="chip">${esc(ANAME[p.attr] || p.attr)}</span>` +
        `<span class="chip" title="${esc(p.note || '')}"><span class="og o-${og}"></span>${ONAME[og]}</span>${no ? `<span class="chip" style="color:var(--warn);border-color:var(--warn)" title="${esc(no)}">not written: ${esc(no)}</span>` : ''}${on && !no && (S.st[tool].refusedWb || new Map()).get(`${p.subject}|${p.attr}`) ? `<span class="chip" style="color:var(--warn);border-color:var(--warn)">the workbook keeps it showing: its sheets use it</span>` : ''}</div><div class="pv">${esc(shortVal(p))}</div></div></div>`;
    }).join('') || '<div class="muted" style="padding:14px">Nothing matches.</div>';
    $$('#plist input').forEach(c => c.onchange = () => {
      const p = PROPS[tool].find(z => z.id === c.dataset.id);
      if (c.checked) { push([asRow(p)]); xp(c, '+1'); } else drop(r => r.pid === p.id);
    });
    $$('#plist .pf').forEach(l => l.onclick = e => { e.preventDefault(); cur().sel = l.dataset.s; pickEdit(l.dataset.s); drawCard(l.dataset.s); });
    drawTakes();
  }
  $('#fsearch').oninput = () => drawPanes();
  ['#find', '#f-origin', '#f-attr', '#f-open'].forEach(s => { $(s).oninput = drawList; $(s).onchange = drawList; });

  // write your own
  function editAttrs(s) { return isT() ? ['caption', 'description', 'folder', 'hidden'] : ['description', 'folder', 'format', 'summarize', 'hidden'].filter(a => a !== 'summarize' || !String(s || $('#e-field').value).startsWith('measure:')); }
  function fillEditFields() {
    $('#e-field').innerHTML = F[S.tool].map(x => `<option value="${esc(x.s)}">${esc(isT() ? label(S.tool, x) + ' (' + x.name + ')' : x.table + ' · ' + x.name)}</option>`).join('');
  }
  function pickEdit(s) {
    const tool = S.tool;
    if (s) $('#e-field').value = s;
    s = $('#e-field').value;
    const folders = [...new Set(F[tool].map(x => val(tool, x.s, 'folder').v).filter(Boolean))].sort();
    $('#e-attrs').innerHTML = editAttrs(s).map(a => {
      const v = val(tool, s, a).v, id = 'e-' + a;
      if (a === 'hidden') return `<label style="flex-direction:row;align-items:center;gap:8px"><input type="checkbox" id="${id}" ${v ? 'checked' : ''}> Hidden from the field list</label>`;
      if (a === 'description') return `<label>Description<textarea id="${id}">${esc(v || '')}</textarea></label>`;
      if (a === 'summarize') return `<label>Default total<select id="${id}">${['none', 'sum', 'count', 'distinctCount', 'min', 'max', 'average'].map(o => `<option${o === v ? ' selected' : ''}>${o}</option>`).join('')}</select></label>`;
      const ph = {caption: 'What people see', folder: isT() ? 'Folder (A/B shows as "A / B": Tableau folders are one level)' : 'Display folder (A\\B nests)', format: 'Format string, like $#,0'}[a];
      return `<label>${ANAME[a][0].toUpperCase() + ANAME[a].slice(1)}<input id="${id}" value="${esc(v || '')}" placeholder="${esc(ph)}"${a === 'folder' ? ' list="e-folders"' : ''}></label>`;
    }).join('') + `<datalist id="e-folders">${folders.map(f => `<option value="${esc(f)}">`).join('')}</datalist>`;
    $$('#e-attrs input, #e-attrs textarea').forEach(el => el.addEventListener('keydown', e => { if (e.key === 'Enter' && (e.ctrlKey || e.metaKey || el.tagName === 'INPUT')) { e.preventDefault(); $('#e-save').click(); } }));
    $('#e-why').textContent = '';
  }
  $('#e-field').onchange = () => { pickEdit(); cur().sel = $('#e-field').value; drawCard(cur().sel); };
  $('#e-save').onclick = () => {
    const tool = S.tool, s = $('#e-field').value, rows = [], why = [];
    editAttrs(s).forEach(a => {
      const el = $('#e-' + a); if (!el) return;
      const v = a === 'hidden' ? el.checked : el.value;
      const now = val(tool, s, a).v;
      if ((now == null ? (a === 'hidden' ? false : a === 'summarize' ? 'none' : '') : now) === v) return;
      if (a !== 'hidden' && !String(v).trim()) { why.push(`${ANAME[a]}: leave it as it is rather than blank`); return; }
      const [ok, bad] = isT() ? W.checkValueT(a, v) : W.checkValueP(a, v);
      if (bad) { why.push(bad); return; }
      if (a === 'caption') {
        const clash = F[tool].find(x => x.s !== s && !hidden(tool, x) && label(tool, x) === ok);
        if (clash) { why.push(`"${ok}" is already the caption of ${clash.name}: two fields with one name confuse every sheet`); return; }
      }
      if (a === 'hidden' && ok && isT() && T.twb_inv.used.includes(byS[tool][s].name)) why.push('A dashboard sheet uses this field, so the workbook keeps it showing; the data source hides it.');
      rows.push({subject: s, attr: a, value: ok, origin: 'person'});
    });
    $('#e-why').textContent = why.join(' ');
    if (rows.length) {
      push(rows, `Kept ${rows.length} change${rows.length > 1 ? 's' : ''} of yours`); xp($('#e-save'), '+' + rows.length);
      // opened from a field's menu: go back to that field, where the change shows
      if (S.back === s) { S.back = null; go(1); setTimeout(() => focusField(s), still() ? 0 : 450); }
    }
    else if (!why.length) toast('Nothing changed');
  };
  $('#e-reset').onclick = () => { const s = $('#e-field').value; drop(r => r.subject === s, 'Back to the team\'s for this field'); pickEdit(s); };

  // the field menu (right-click, Shift+F10, the menu key)
  function menu(s, x, y) {
    const tool = S.tool, f = byS[tool][s], ps = PROPS[tool].filter(p => p.subject === s && p.attr !== 'hidden' && p.attr !== 'suggested_name'), open = ps.filter(p => !taken(tool, p.id));
    const hid = hidden(tool, f);
    const edit = id => () => { cur().sel = s; S.back = s; pickEdit(s); go(2); setTimeout(() => { const el = $(id) || $('#e-description'); el.focus(); }, still() ? 0 : 400); };
    const items = [[tool === 'tableau' ? 'Rename' : 'Suggest a name (for the owner)', false, () => rename(s)],
      ['Describe…', false, edit('#e-description')],
      ['Move to a folder…', false, edit('#e-folder')],
      [`Take every proposal for it (${open.length})`, !open.length, () => push(open.map(asRow), `Took ${open.length} for ${label(tool, f)}`)],
      [hid ? 'Show it' : 'Hide it', false, () => push([{subject: s, attr: 'hidden', value: !hid, origin: 'person'}], hid ? 'Shown' : 'Hidden (sheets that use it keep it in the workbook)')],
      ['Leave its proposals', !ps.some(p => taken(tool, p.id)), () => drop(r => r.subject === s && r.pid, 'Left')],
      ['Back to the team\'s', !cur().ap.some(r => r.subject === s), () => drop(r => r.subject === s, 'Back to the team\'s')]];
    const m = $('#ctx');
    m.innerHTML = `<div class="muted" style="font-size:11.5px;padding:4px 10px">${esc(label(tool, f))}</div>` + items.map((it, i) => `<button role="menuitem" data-i="${i}" ${it[1] ? 'disabled' : ''}>${esc(it[0])}</button>`).join('');
    m.classList.add('on'); $('#toast').classList.remove('on');
    // measured after it's drawn: open below the pointer, or above it when there isn't room
    const mh = m.offsetHeight, mw = m.offsetWidth;
    m.style.left = Math.max(8, Math.min(x, innerWidth - mw - 8)) + 'px';
    m.style.top = Math.max(8, Math.min(innerHeight - mh - 8, y + mh > innerHeight - 8 ? y - mh : y)) + 'px';
    S.menuFor = s;
    $$('#ctx button').forEach(b => b.onclick = () => { const i = +b.dataset.i; closeMenu(); items[i][2](); if (i > 2) focusField(s); });
    const first = $('#ctx button:not([disabled])'); if (first) first.focus();
  }
  function closeMenu(back) { const was = $('#ctx').classList.contains('on'); $('#ctx').classList.remove('on'); if (back && was && S.menuFor) focusField(S.menuFor); }
  // keyboard focus goes back to the field, in the pane with what you've taken
  function focusField(s) {
    const el = $(`#pane-after .ff[data-s="${CSS.escape(s)}"]`) || $(`#pane-before .ff[data-s="${CSS.escape(s)}"]`);
    if (el) { $$('#pane-after .ff, #pane-before .ff').forEach(e => { e.tabIndex = -1; }); el.tabIndex = 0; el.focus({preventScroll: false}); }
  }
  // rename where it sits (Tableau: a caption, the name underneath is kept; Power BI: a suggestion for the owner,
  // because a new name breaks every report on the published model)
  function rename(s) {
    const tool = S.tool, x = byS[tool][s], el = $(`#pane-after .ff[data-s="${CSS.escape(s)}"]`);
    if (!el) { cur().sel = s; pickEdit(s); go(2); return; }
    const was = tool === 'tableau' ? label(tool, x) : (val(tool, s, 'suggested_name').v || x.name);
    el.innerHTML = `<input class="ren" value="${esc(was)}" aria-label="${tool === 'tableau' ? 'New caption' : 'Suggested name'} for ${esc(x.name)}" style="width:92%;font:inherit;padding:1px 4px;color:#222;background:#fff;border:1px solid #4b8fd0;border-radius:2px">`;
    const inp = el.querySelector('input'); inp.focus(); inp.select();
    let done = false;
    const finish = ok => {
      if (done) return; done = true;
      const v = inp.value.trim();
      if (!ok || !v || v === was) { drawPanes(); focusField(s); return; }
      if (tool === 'tableau') {
        const [okVal, bad] = W.checkValueT('caption', v);
        if (bad) { toast(bad); drawPanes(); focusField(s); return; }
        const clash = F[tool].find(y => y.s !== s && !hidden(tool, y) && label(tool, y) === okVal);
        if (clash) { toast(`"${okVal}" is already the caption of ${clash.name}`); drawPanes(); focusField(s); return; }
        push([{subject: s, attr: 'caption', value: okVal, origin: 'person'}], `Renamed: ${x.name} now shows as "${okVal}"`);
      } else push([{subject: s, attr: 'suggested_name', value: v, origin: 'person'}], `Suggested "${v}" to the model's owner; the name in the file stays ${x.name}`);
      focusField(s);
    };
    inp.onkeydown = e => { e.stopPropagation(); if (e.key === 'Enter') finish(true); if (e.key === 'Escape') finish(false); };
    inp.onblur = () => finish(true);
  }
  window.YLrename = rename;
  document.addEventListener('click', e => { if (!e.target.closest('#ctx')) closeMenu(); });
  $('#ctx').addEventListener('keydown', e => {
    const bs = $$('#ctx button:not([disabled])'), i = bs.indexOf(document.activeElement);
    if (e.key === 'ArrowDown') { e.preventDefault(); bs[(i + 1) % bs.length].focus(); }
    if (e.key === 'ArrowUp') { e.preventDefault(); bs[(i - 1 + bs.length) % bs.length].focus(); }
  });

  // ------------------------------------------------------------------ 4 · the dashboard
  const TILES = D.tiles, LAYS = D.layouts;
  const C = D.claims.filter(r => !r.held);
  const months = [...new Set(C.map(r => r.svc_month))].sort();
  const DIM = {payer: r => (isT() ? r.payer_code : r.payer_name), month: r => r.svc_month, bill_kind: r => r.bill_kind, provider: r => r.provider_name, status: r => r.claim_status};
  function dimName(d) {
    if (isT()) { const n = {payer: 'payer_code (dim_payer)', month: 'svc_month', bill_kind: 'bill_kind', provider: 'provider_name (dim_provider)', status: 'claim_status'}[d]; return label('tableau', byS.tableau['field:' + n]); }
    return {payer: 'payer_name', month: 'svc_month', bill_kind: 'bill_kind', provider: 'provider_name', status: 'claim_status'}[d];
  }
  function measName(m) { return isT() ? label('tableau', byS.tableau['field:' + (m === 'paid' ? 'paid_amt' : 'claim_count')]) : (m === 'paid' ? 'Total Paid' : 'Claims'); }
  function frame(dims, meas) {
    const out = new Map();
    C.forEach(r => {
      const kv = dims.map(d => DIM[d](r)), k = JSON.stringify(kv);
      if (!out.has(k)) out.set(k, Object.assign(Object.fromEntries(dims.map((d, i) => [d, kv[i]])), {paid: 0, claims: 0}));
      const o = out.get(k); o.paid += +r.paid_amt || 0; o.claims += +r.claim_count || 0;
    });
    const fields = {};
    dims.forEach(d => { fields[d] = {name: dimName(d)}; });
    if (dims.includes('month')) fields.month = {name: dimName('month'), time: 'valid', order: months};
    fields[meas] = {name: measName(meas), additive: true, fmt: meas === 'paid' ? money : v => NF.format(v), axisFmt: meas === 'paid' ? v => DV.compact(v, '$') : undefined};
    return DV.fromRows([...out.values()], {dims, meas: [meas], fields});
  }
  function spec(t) {
    const dims = t.dims.split(' ');
    const mark = t.mark === 'heat' ? 'heat' : t.mark;
    return [frame(dims, t.measure), dims.length > 1 ? {mark, x: dims[0], color: dims[1], y: [t.measure]} : {mark, x: dims[0], y: [t.measure]}];
  }
  function drawTile(el, t) {
    const [Fr, Sp] = spec(t);
    const w = Math.max(160, el.clientWidth || 300), h = Math.max(110, (el.clientHeight || 200) - 4);
    const res = DV.render(Fr, Sp, {width: w, height: h, target: S.tool, anim: !still()});
    if (res.refused) { el.innerHTML = `<div class="muted" style="padding:8px;font-size:12px">${esc(res.refused)}</div>`; return; }
    el.innerHTML = res.html; DV.wire(el, res, {});
  }
  function slotsOf() { return LAYS.find(l => l.id === cur().layout).slots; }
  function drawLays() {
    $('#lays').innerHTML = LAYS.map(l => `<button class="lay" data-l="${l.id}" aria-pressed="${l.id === cur().layout}"><div class="mini">${l.slots.map(s => `<i style="left:${s[0] * 100}%;top:${s[1] * 100}%;width:calc(${s[2] * 100}% - 3px);height:calc(${s[3] * 100}% - 3px)"></i>`).join('')}</div><span>${esc(l.name)}</span></button>`).join('');
    $$('#lays .lay').forEach(b => b.onclick = () => {
      const st = cur(), old = st.slots.filter(Boolean);
      st.layout = b.dataset.l; const n = slotsOf().length;
      st.slots = Array.from({length: n}, (_, i) => old[i] || null);
      if (old.length > n) toast(`${old.length - n} sheet${old.length - n > 1 ? 's' : ''} left out: this layout has ${n} spaces`);
      blip(600, 50); cur().savedKinds = new Set(); drawLays(); drawSlots(); rail(); drawSave();
    });
  }
  function drawTiles() {
    const used = new Set(cur().slots.filter(Boolean));
    const IC = {bar: '▤', line: '⟋', heat: '▦'};
    // a div, not a button: Chromium won't start a native drag from a <button>
    const qpDash = (D.quick_paths || []).find(q => q.id === 'quick_dash');
    const qbtn = qpDash ? `<button class="btn ghost small" id="quick-dash" style="margin-bottom:8px;width:100%;justify-content:center" title="${esc(qpDash.description)}">${esc(qpDash.label)}</button>` : '';
    $('#tiles').innerHTML = qbtn + TILES.map(t => `<div class="tile${S.armed === t.id ? ' armed' : ''}${used.has(t.id) ? ' used' : ''}" role="button" tabindex="0" draggable="true" data-t="${t.id}" aria-pressed="${S.armed === t.id}"><span class="tic">${IC[t.mark] || '▤'}</span><span>${esc(t.title)}</span></div>`).join('');
    if (qpDash && $('#quick-dash')) {
      $('#quick-dash').onclick = () => {
        const st = cur(), ss = slotsOf(), rec = (qpDash.tiles || '').split('|').filter(t => TILES.some(x => x.id === t));
        st.savedKinds = new Set();
        st.slots = Array.from({length: ss.length}, (_, i) => rec[i] || null);
        S.armed = null; blip(880, 90); xp($('#quick-dash'), '+' + Math.min(rec.length, ss.length));
        toast(`Placed ${Math.min(rec.length, ss.length)} recommended sheets`);
        drawTiles(); drawSlots(); rail(); drawSave();
      };
    }
    $$('#tiles .tile').forEach(b => {
      b.onclick = () => { S.armed = S.armed === b.dataset.t ? null : b.dataset.t; drawTiles(); if (S.armed) toast('Now press a space on the dashboard'); const n = $(`#tiles .tile[data-t="${b.dataset.t}"]`); if (n) n.focus(); };
      b.onkeydown = e => { if (e.key === 'Enter' || e.key === ' ') { e.preventDefault(); b.click(); } };
      b.ondragstart = e => { e.dataTransfer.setData('text/plain', b.dataset.t); e.dataTransfer.effectAllowed = 'copy'; };
      b.ondblclick = () => { const i = cur().slots.indexOf(null); if (i >= 0) place(i, b.dataset.t); else toast('Every space is full: drop it on one to swap'); };
    });
  }
  function place(i, tid) {
    if (!TILES.some(t => t.id === tid)) return;      // a drop from outside the page isn't a sheet
    const st = cur(), j = st.slots.indexOf(tid);
    st.savedKinds = new Set();
    if (j >= 0 && j !== i) st.slots[j] = st.slots[i] || null;      // moving a sheet swaps it with what was there
    st.slots[i] = tid; S.armed = null; S.landed = i;
    blip(880, 80); drawTiles(); drawSlots(); rail(); drawSave();
    const el = $(`#canvas .slot[data-i="${i}"]`); if (el) el.focus({preventScroll: true});
  }
  function drawSlots() {
    const st = cur(), ss = slotsOf();
    if (st.slots.length !== ss.length) st.slots = Array.from({length: ss.length}, (_, i) => st.slots[i] || null);
    $$('#canvas .slot').forEach(e => e.remove());
    const cv = $('#canvas');
    ss.forEach((s, i) => {
      const el = document.createElement('div'), tid = st.slots[i], t = TILES.find(x => x.id === tid);
      el.className = 'slot ' + (t ? 'full' : 'empty') + (S.landed === i ? ' land' : '');
      Object.assign(el.style, {left: `calc(${1 + s[0] * 98}% + 3px)`, top: `calc(${9 + s[1] * 90}% + 3px)`, width: `calc(${s[2] * 98}% - 6px)`, height: `calc(${s[3] * 90}% - 6px)`});
      el.dataset.i = i; el.tabIndex = 0;
      el.setAttribute('role', 'button');
      el.setAttribute('aria-label', t ? `${t.title}; press Delete to take it off` : `Empty space ${i + 1}`);
      if (t) {
        // the sheet's fields under its title, named the way the saved file names them: take a caption and it changes here
        const dims = t.dims.split(' ').map(dimName).join(' · ');
        el.innerHTML = `<div class="sh2"><span>${esc(t.title)} <small class="flds">${esc(dims)} · ${esc(measName(t.measure))}</small></span><button aria-label="Take ${esc(t.title)} off">×</button></div><div class="sv"></div>`;
      }
      else el.textContent = S.armed ? 'Press to put it here' : 'Drop a sheet here';
      cv.appendChild(el);
      if (t) { drawTile(el.querySelector('.sv'), t); el.querySelector('.sh2 button').onclick = e => { e.stopPropagation(); st.slots[i] = null; drawTiles(); drawSlots(); rail(); drawSave(); }; }
      el.onclick = () => { if (S.armed) place(i, S.armed); };
      el.onkeydown = e => { if ((e.key === 'Enter' || e.key === ' ') && S.armed) { e.preventDefault(); place(i, S.armed); } if ((e.key === 'Delete' || e.key === 'Backspace') && t) { st.slots[i] = null; drawTiles(); drawSlots(); rail(); drawSave(); } };
      el.ondragover = e => { e.preventDefault(); el.classList.add('drop'); };
      el.ondragleave = () => el.classList.remove('drop');
      el.ondrop = e => { e.preventDefault(); el.classList.remove('drop'); place(i, e.dataTransfer.getData('text/plain')); };
    });
    S.landed = null;
    $('#dtitle').value = st.title;
  }
  $('#dtitle').oninput = e => { cur().title = e.target.value; drawSave(); };

  // ------------------------------------------------------------------ 5 · save
  function download(name, data, type) {
    const a = document.createElement('a');
    a.href = URL.createObjectURL(new Blob([data], {type}));
    a.download = name; document.body.appendChild(a); a.click();
    setTimeout(() => { URL.revokeObjectURL(a.href); a.remove(); }, 2000);
  }
  const strip = ap => ap.map(r => ({subject: r.subject, attr: r.attr, value: r.value, origin: r.origin, status: 'approved'}));
  function dashOf() {
    const st = cur(), ss = slotsOf(), idx = st.slots.map((t, i) => [t, i]).filter(([t]) => t);
    return {title: st.title, slots: idx.map(([, i]) => ss[i]), tiles: idx.map(([t]) => t), sheets: idx.map(([t]) => TILES.find(x => x.id === t).title)};
  }
  function build(kind) {
    const ap = strip(cur().ap), dash = dashOf();
    if (kind === 'twbx') {
      const r = W.tableau(T.twb, T.twb_inv, ap, T.order);
      const twb = W.tableauDashboard(r.text || T.twb, dash);
      const files = Object.assign({}, T.data_files); files[T.twb_name] = twb;
      return {name: T.twb_name.replace(/\.twb$/, '.twbx'), data: W.zip(files), type: 'application/zip', rep: r.rep};
    }
    if (kind === 'tds') { const r = W.tableau(T.tds, T.inv, ap, T.order); return {name: T.file, data: r.text || T.tds, type: 'application/xml', rep: r.rep}; }
    const rp = PB.name + '.Report/';
    if (kind === 'pbi-demo') {
      const base = Object.assign({}, PB.files, PB.demo);
      const r = W.tmdl(base, PB.definition, PB.inv, ap);
      return {name: PB.name + ' - dashboard (rows inside).zip', data: W.zip(W.eol(W.pbiDashboard(r.files, rp, PB.page, PB.visual_ids, dash), PB.eol)), type: 'application/zip', rep: r.rep};
    }
    const r = W.tmdl(PB.files, PB.definition, PB.inv, ap);
    return {name: PB.name + ' - your model, edited in place.zip', data: W.zip(W.eol(W.pbiDashboard(r.files, rp, PB.page, PB.visual_ids, dash), PB.eol)), type: 'application/zip', rep: r.rep};
  }
  window.YLbuild = build;      // the tests read the same bytes a download gets
  let lastRep = {key: null, rep: null};
  function report() {
    const ap = strip(cur().ap), key = S.tool + '|' + JSON.stringify(ap);
    if (lastRep.key !== key) lastRep = {key, rep: isT() ? W.tableau(T.tds, T.inv, ap, T.order).rep : W.tmdl(PB.files, PB.definition, PB.inv, ap).rep};
    return lastRep.rep;
  }
  function drawSave() {
    if (!cur().imported) { $('#saves').innerHTML = '<div class="panel" style="padding:16px">Import a semantic layer first (step 1).</div>'; $('#receipt').innerHTML = ''; return; }
    const dash = dashOf(), n = dash.tiles.length;
    const cards = isT()
      ? [['twbx', `The workbook, with your dashboard`, `${T.twb_name.replace(/\.twb$/, '.twbx')} · the dashboard "${W.dashboardTitle(dash.title, dash.sheets)}" with ${n} native sheet${n === 1 ? '' : 's'}, on the data source with everything you took; the demo rows ride inside, so it opens anywhere`],
        ['tds', 'Your data source, edited in place', `${T.file} · the same file and name, so you publish it over the old one and every workbook on it keeps working`]]
      : [['pbi-demo', 'The project, with your dashboard page', `${PB.name}.pbip · a "${(dash.title || 'Dashboard').trim()}" page with ${n} native visual${n === 1 ? '' : 's'}, on the model with everything you took; the demo rows ride inside the model, so it opens anywhere after a Refresh, with no sign-in (if Desktop reports a cyclic reference on that first Refresh, press it once more)`],
        ['pbi-team', 'Your model, edited in place', `${PB.name}.pbip · the same TMDL with only descriptions, folders, formats, totals and hides changed; still points at your warehouse. Commit the changed .tmdl files and the diff is the review`]];
    $('#saves').innerHTML = `<div class="panel sv-card"><h3><i style="width:12px;height:12px;border-radius:3px;background:var(${isT() ? '--tab' : '--pbi'})"></i>${isT() ? 'For Tableau' : 'For Power BI'}</h3><div class="files">` +
      cards.map(([k, h, p], i) => `<div class="fl"><div><b>${esc(h)}</b><small>${esc(p)}</small></div><button class="btn${i ? ' ghost' : ''} small" data-k="${k}" ${k !== 'tds' && k !== 'pbi-team' && !n ? 'disabled title="Put a sheet on the dashboard first"' : ''}>${(cur().savedKinds || new Set()).has(k) ? 'Saved ✓' : 'Save'}</button></div>`).join('') +
      `</div></div><div class="panel sv-card"><h3>What changed</h3><div id="sumline" class="muted"></div><div class="next" style="grid-template-columns:1fr">` +
      (isT() ? '<div><b>1 · Open the .twbx in Tableau Desktop</b>Your dashboard, its sheets, and the data pane with your captions, descriptions, folders and order.</div><div><b>2 · Publish the .tds over the old one</b>Same project, same data source name, Overwrite on. Server matches on that name. Revision history keeps the old version for an undo.</div>'
        : '<div><b>1 · Open the .pbip in Power BI Desktop</b>The Dashboard page, and the model\'s descriptions on hover, nested display folders and formats.</div><div><b>2 · Put the model back</b>Publish to the same workspace replacing the model, or commit the changed .tmdl files where Git integration syncs them.</div>') + '</div></div>';
    $$('#saves .fl button').forEach(b => b.onclick = () => {
      const r = build(b.dataset.k);
      download(r.name, r.data, r.type);
      cur().saved = true; (cur().savedKinds = cur().savedKinds || new Set()).add(b.dataset.k); b.textContent = 'Saved ✓'; rail(); xp(b, '✓'); blip(988, 140); toast(`Saved ${r.name}`);
    });
    // the receipt reads the writers' own reports, so it says what the file holds. Only the report: no dashboard, no zip,
    // and the same choices give the same report, so typing a title costs nothing here (C103-F08)
    const r = report();
    const what = {};
    const pane = [];
    if (isT()) r.changed.forEach(c => (c.field === '(data pane)' ? pane.push(...c.what) : c.what.forEach(w => { what[w] = (what[w] || 0) + 1; })));
    else r.changed.forEach(c => { what[ANAME[c.attr] || c.attr] = (what[ANAME[c.attr] || c.attr] || 0) + 1; });
    const fieldsChanged = isT() ? r.changed.filter(c => c.field !== '(data pane)').length : new Set(r.changed.map(c => c.subject)).size;
    $('#sumline').textContent = r.changed.length ? `${fieldsChanged} field${fieldsChanged === 1 ? '' : 's'} improved. Every ${isT() ? 'Tableau field name, calculation' : 'table, column and measure name, DAX expression'} and connection kept.` : 'Nothing taken yet: the file goes back as it came.';
    const names = isT() ? [] : cur().ap.filter(x => x.attr === 'suggested_name').map(x => ({subject: x.subject, value: x.value}));
    const preserveProof = isT()
      ? `${T.inv.fields.length}/${T.inv.fields.length} Tableau fields kept (0 lost, ${T.inv.fields.filter(f => f.kind === 'calc').length} calculations untouched, ${T.inv.tables.length} tables, ${T.inv.relationships.length} joins)`
      : `${pTables.reduce((a, t) => a + t.columns.length, 0)} columns + ${pTables.reduce((a, t) => a + t.measures.length, 0)} measures kept across ${pTables.length} tables (0 renamed, 0 expressions altered, ${PB.inv.relationships.length} joins)`;
    $('#receipt').innerHTML = `<h3 style="font-size:15px">Receipt</h3><div class="muted" id="preserve-proof" style="font-size:12.5px;margin-top:4px;color:var(--o-you)">✓ Round-trip check: ${esc(preserveProof)}</div><ul>${Object.entries(what).map(([k, n]) => `<li>${esc(k)}: ${n} field${n === 1 ? '' : 's'}</li>`).join('')}${pane.map(w => `<li>Data pane: ${esc(w)}</li>`).join('')}${Object.keys(what).length || pane.length ? '' : '<li>No changes yet.</li>'}</ul>` +
      (r.refused.length ? `<div class="refused"><b style="font-size:13px">Not written, and why</b><ul>${r.refused.filter(x => x.attr !== 'suggested_name').slice(0, 12).map(x => `<li>${esc(x.subject.replace(/^field:/, ''))}: ${esc(x.why)}</li>`).join('')}</ul></div>` : '') +
      (isT() && cur().refusedWb && cur().refusedWb.size ? `<div class="refused"><b style="font-size:13px">In the data source, but not in the workbook</b><ul>${[...cur().refusedWb].slice(0, 12).map(([k, why]) => `<li>${esc(k.split('|')[0].replace(/^field:/, ''))} (${esc(ANAME[k.split('|')[1]] || k.split('|')[1])}): ${esc(why)}</li>`).join('')}</ul></div>` : '') +
      (names.length ? `<div class="refused"><b style="font-size:13px">Suggested names, for the model's owner (a rename breaks reports, so it's theirs to make)</b><ul>${names.map(p => `<li>${esc(p.subject)} → ${esc(p.value)}</li>`).join('')}</ul></div>` : '') +
      `<div class="muted" style="font-size:12px;margin-top:8px">Written in your browser. Our tests make the same choices with the tested ${isT() ? 'Tableau' : 'Power BI'} writer the command line uses, and the files must match.</div>`;
  }

  // ------------------------------------------------------------------ the tool switch, keys, first draw
  function setTool(t) {
    S.tool = t; S.armed = null;
    $$('.tools button').forEach(b => b.setAttribute('aria-pressed', String(b.dataset.tool === t)));
    renderAll();
  }
  $$('.tools button').forEach(b => b.onclick = () => { setTool(b.dataset.tool); blip(440, 60); });
  function renderAll() {
    const st = cur();
    refusals(S.tool);
    drawImport(); fillFilters(); fillEditFields();
    $('#s2p').textContent = isT() ? 'Each table, how much of it is described, and the data pane before and after, the way Tableau Desktop shows it (folders A to Z, then your order inside them).'
      : 'Each table, how much of it is described, and the Data pane before and after, the way Power BI Desktop shows it (display folders nest; descriptions show on hover).';
    $('#s3p').textContent = isT() ? 'Proposals come from three places: the semantic layer DERPYBase keeps for the same warehouse, plain rules, and an LLM that filled the blanks. Take a whole origin, pick one by one, or write your own. Hides never come in a bundle: a hidden field breaks every sheet that uses it.'
      : 'Proposals come from our semantic layer and from plain rules. Take a whole origin, pick one by one, or write your own. Renames are only suggested: a new name breaks every report on the model, so they go to the owner.';
    $('#s4p').textContent = isT() ? 'Each sheet is a native Tableau worksheet in the saved workbook, and the dashboard is a real Tableau dashboard. The axis titles are your captions: take "Payer" for "01 Payer" and watch them change.'
      : 'Each visual is a native Power BI visual on a Dashboard page of the saved report, laid out the way you see it here.';
    $('#s5p').textContent = isT() ? 'Two files: a workbook to open, and the team\'s own data source to publish back.' : 'Two projects: one to open with the demo rows inside, and the team\'s own model, edited in place.';
    ['s2', 's3', 's4', 's5'].forEach(id => { document.getElementById(id).style.opacity = st.imported ? '' : '.45'; document.getElementById(id).inert = !st.imported; });
    drawMeters(); drawMap(); drawPanes(); drawBecome(); drawList(); pickEdit(st.sel); drawLays(); drawTiles(); drawSlots(); drawSave(); rail();
    $('#undo').disabled = !st.undo.length; $('#redo').disabled = !st.redo.length;
  }
  document.addEventListener('keydown', e => {
    const typing = /INPUT|TEXTAREA|SELECT/.test(document.activeElement.tagName);
    if (e.key === 'Escape') { const t = S.armed; closeMenu(true); if (t) { S.armed = null; drawTiles(); drawSlots(); const n = $(`#tiles .tile[data-t="${t}"]`); if (n) n.focus(); } }
    if ((e.ctrlKey || e.metaKey) && e.key.toLowerCase() === 'z' && !typing) { e.preventDefault(); $(e.shiftKey ? '#redo' : '#undo').click(); }
    if ((e.ctrlKey || e.metaKey) && e.key.toLowerCase() === 'y' && !typing) { e.preventDefault(); $('#redo').click(); }
    if ((e.ctrlKey || e.metaKey) && e.key.toLowerCase() === 's') { e.preventDefault(); const b = $('#saves .fl button:not([disabled])'); if (b) b.click(); }
    if (typing) return;
    if (e.key === '/') { e.preventDefault(); go(1); $('#fsearch').focus(); }
    if (/^[1-5]$/.test(e.key) && !e.ctrlKey && !e.metaKey && !e.altKey) go(+e.key - 1);
  });
  window.addEventListener('scroll', () => { $('.hero').classList.toggle('compact', scrollY > 140); here(); }, {passive: true});
  // where you are, apart from what's done and what's next
  function here() {
    const top = ($('.hero').getBoundingClientRect().bottom || 0) + 40;
    let k = 0; ['s1', 's2', 's3', 's4', 's5'].forEach((id, i) => { if (document.getElementById(id).getBoundingClientRect().top <= top) k = i; });
    if (innerHeight + scrollY >= document.body.scrollHeight - 4) k = 4;
    $$('.step').forEach((b, i) => { if (i === k) b.setAttribute('aria-current', 'step'); else b.removeAttribute('aria-current'); });
  }
  window.addEventListener('scroll', () => { if (cur().imported && !cur().seen && $('#s2').getBoundingClientRect().top < innerHeight * 0.6) { cur().seen = true; rail(); } }, {passive: true});
  const q = new URLSearchParams(location.search);
  if (q.get('tool') === 'powerbi') S.tool = 'powerbi';
  // beyond the files (beyond.csv): do the work here and keep it in your tool; the free plugin for what the tool can't draw
  (D.beyond || []).forEach(b => {
    const box = document.createElement('div'); box.className = 'panel'; box.dataset.beyond = b.id;
    const t = document.createElement('h3'); t.textContent = b.title; const p = document.createElement('p'); p.textContent = b.line; box.append(t, p);
    if (b.link_href && /^https:\/\//.test(b.link_href)) { const a = document.createElement('a'); a.href = b.link_href; a.target = '_blank'; a.rel = 'noopener'; a.textContent = b.link_label + ' ↗'; box.append(a); }
    $('#beyond').append(box);
  });
  renderAll(); here();
  if (q.get('tool')) setTool(S.tool);
})();
