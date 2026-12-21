// SPDX-License-Identifier: Apache-2.0
// DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
//
// The plugin's core: rows from a Tableau worksheet or a Power BI visual in, a DERPYBase chart out, drawn by Studio's
// own engine (semantic-layer/ux/viz/viz.js, DViz). Nothing here talks to a network, stores anything, or reads data the
// host didn't hand over: the tool's own data and security layers decide which rows arrive (row-level security, user
// filters, the viewer's permissions), and the plugin only draws them.
//
// The result state of each value travels the way P1 and T1 already write it: a '<measure> state' field beside the
// measure (partial, no eligible result, confirmed zero, confirmed, unknown), and optionally '<measure> held' with the
// number of held candidates. Put them on Tooltip or Detail in Tableau, or in the "States" well in Power BI.
//
// Runs in the browser (window.DerpyPlugin) and in node (module.exports), so the mapping rules are tested without a host.
(function (root) {
  'use strict';
  const P = {version: '0.1.0'};

  // the words P1/T1's state measures use (kernel/bi_roundtrip.py result_state_dax), and Studio's own state ids
  P.STATE_WORDS = {
    'partial': 'partial', 'no eligible result': 'none', 'confirmed zero': 'zero', 'confirmed': 'ok', 'unknown': 'unknown',
    'ok': 'ok', 'zero': 'zero', 'none': 'none', 'immature': 'immature',
  };
  const AGG = /^(SUM|AVG|MIN|MAX|ATTR|AGG|COUNT|COUNTD|MEDIAN|CNT|CNTD|USR|NONE)\((.*)\)$/i;

  // Tableau names a summary column after its aggregation ("SUM(Paid)"); the encoding names the field ("Paid")
  // (only when the parentheses wrap the whole name: a calculation like "SUM(x)/SUM(y)" keeps its name)
  const balanced = t => { let d = 0; for (const ch of t) { if (ch === '(') d++; else if (ch === ')' && --d < 0) return false; } return d === 0; };
  P.bare = name => { const t = String(name || '').trim(), m = AGG.exec(t); return m && balanced(m[2]) ? m[2] : t; };

  const isNull = v => v === null || v === undefined || (typeof v === 'string' && (v.trim() === '' || v === '%null%')) || (typeof v === 'number' && isNaN(v));
  // a measure value: finite numbers only; a blank, a boolean or text is not a number (and never a zero)
  const num = v => { if (isNull(v) || typeof v === 'boolean') return null; const x = typeof v === 'number' ? v : +String(v).trim(); return Number.isFinite(x) ? x : null; };
  // dates arrive as Date objects from both hosts; key them as ISO text so they sort and read as time
  const pad = n => String(n).padStart(2, '0');
  // A date cell as a calendar day. Hosts hand dates over as Date objects: at UTC midnight, or (Power BI) at the viewer's
  // local midnight, which is the previous UTC day east of Greenwich. Read UTC midnight as UTC, anything else as local.
  const cal = d => (d.getUTCHours() || d.getUTCMinutes() || d.getUTCSeconds() || d.getUTCMilliseconds())
    ? [d.getFullYear(), d.getMonth() + 1, d.getDate()] : [d.getUTCFullYear(), d.getUTCMonth() + 1, d.getUTCDate()];
  const iso = d => { const [y, m, dd] = cal(d); return `${y}-${pad(m)}-${pad(dd)}`; };
  const key = v => isNull(v) ? '(null)' : v instanceof Date ? (isNaN(v) ? '(null)' : iso(v)) : String(v);
  // text that is a period on its face; a bare 4-digit value (a ZIP code, a product code) counts as a year only when
  // the host says the field is a date or a year
  const PERIOD = /^\d{4}-\d{2}(-\d{2})?$|^\d{4}-Q[1-4]$/, YEAR = /^\d{4}$/;

  // Power BI names a field in the well after its summarization ("Sum of Paid held", "First Paid state"); used only to
  // find companions, so a field that is really called "First visit" keeps its name everywhere else
  const PBI_AGG = /^(?:sum|count|count \(distinct\)|average|min|max|minimum|maximum|median|standard deviation|variance) of (.+)$|^(?:first|last|earliest|latest) (.+)$/i;
  const unsummarized = name => { const t = P.bare(name), m = PBI_AGG.exec(t); return m ? (m[1] || m[2]) : t; };

  // mapping: {x, color?, y: [measure names]} plus companions found by name: '<y> state' and '<y> held'
  P.companions = function (columns, y) {
    const by = {}, loose = {}, alike = {};
    columns.forEach(c => { by[P.bare(c).toLowerCase()] = c; });
    columns.forEach(c => { const k = unsummarized(c).toLowerCase(); if (k in by) return; if (!(k in loose)) loose[k] = c; (alike[k] = alike[k] || []).push(c); });
    // two well fields that are one field summarized two ways ("First Paid state" and "Last Paid state") could each be
    // the companion: the first is used, and the pair is said out loud, since on real data they may differ (BEAST-Claude 554)
    const ambiguous = [];
    const find = name => { const k = name.toLowerCase(); if (by[k]) return by[k]; if (loose[k] && alike[k].length > 1 && !ambiguous.some(a => a[0] === alike[k][0])) ambiguous.push(alike[k]); return loose[k]; };
    const state = {}, held = {};
    y.forEach(m => {
      const s = find(P.bare(m) + ' state') || find(unsummarized(m) + ' state'), h = find(P.bare(m) + ' held') || find(unsummarized(m) + ' held');
      if (s) state[m] = s;
      if (h) held[m] = h;
    });
    return {state, held, ambiguous};
  };

  // numbers as the host formats them: thousands separators, the currency symbol the host's own format shows, and short
  // axis labels (12K, 1.4M) so the axis stays readable
  P.formats = function (currency) {
    const sym = currency || '', full = new Intl.NumberFormat('en-US', {maximumFractionDigits: 2});
    const short = new Intl.NumberFormat('en-US', {notation: 'compact', maximumFractionDigits: 1});
    const sign = (v, f) => (v < 0 ? '\u2212' : '') + sym + f.format(Math.abs(v));
    return {fmt: v => sign(v, full), axisFmt: v => sign(v, short), unit: sym ? 'currency' : undefined};
  };
  const CURRENCY = /[$€£¥₹]/;
  P.currencyOf = text => { const c = CURRENCY.exec(String(text || '')); return c ? c[0] : ''; };

  // rows: [{column: value}] as the host gave them. Returns {frame, notes}. A blank value with no state is "no eligible
  // result", never zero; a state word we don't know is "unknown", never "confirmed".
  P.toFrame = function (DV, rows, m) {
    const notes = [];
    const y = m.y || [];
    if (!m.x || !y.length) return {frame: null, notes: ['Put a field on the axis and a measure on the values to draw.']};
    const comp = m.state && m.held ? {state: m.state, held: m.held} : P.companions(Object.keys(rows[0] || {}), y);
    const missing = y.filter(v => !comp.state[v]);
    if (missing.length) notes.push(`No state field for ${missing.map(P.bare).join(', ')}: blanks show as "no eligible result", and held values can't be marked partial. Add '${unsummarized(missing[0])} state' (P1 and T1 write it) to Tooltip or Detail in Tableau, or to the 'States and held counts' well in Power BI.`);
    (comp.ambiguous || []).forEach(a => notes.push(`${a.map(c => `'${P.bare(c)}'`).join(' and ')} could each be the same companion; used ${`'${P.bare(a[0])}'`}. Keep one of them in the well, since they can differ when a point has more than one row.`));
    if (m.color && y.length > 1) notes.push(`With a series on the legend, one measure is drawn: ${P.bare(y[0])}. ${y.slice(1).map(P.bare).join(', ')} left out; remove the series to compare measures.`);
    if (m.truncated) notes.push(`The host sent the first ${m.truncated} rows only; the chart may be missing data. Filter the view to fewer rows.`);
    const xs = [], seen = new Set();
    let monthly = true;
    rows.forEach(r => { const v = r[m.x]; if (v instanceof Date && !isNaN(v) && cal(v)[2] !== 1) monthly = false; });
    const xkey = v => { const k = key(v); return v instanceof Date && monthly && k !== '(null)' ? k.slice(0, 7) : k; };
    rows.forEach(r => { const k = xkey(r[m.x]); if (!seen.has(k)) { seen.add(k); xs.push(k); } });
    const real = xs.filter(v => v !== '(null)');
    const time = real.length > 1 && real.every(v => PERIOD.test(v) || (m.xTime && YEAR.test(v)));
    if (time) { xs.sort(); if (seen.has('(null)')) { xs.splice(xs.indexOf('(null)'), 1); xs.push('(null)'); } }
    const fields = {x: {name: P.bare(m.x), kind: 'dim', time: time ? 'valid' : null, order: xs}};
    if (m.color) fields.c = {name: P.bare(m.color), kind: 'dim'};
    const meas = y.map((v, i) => 'm' + i);
    y.forEach((v, i) => { const cur = (m.currency || {})[v];
      fields['m' + i] = Object.assign({name: P.bare(v), kind: 'measure', additive: !/rate|ratio|per |pmpm|average|avg|%/i.test(v)}, P.formats(cur)); });
    // normalize each row first (the guards below are stricter than a plain row read), then hand them to Studio's own
    // DViz.fromRows, so the plugin and Studio build frames the same way
    const out = new Map();
    let unknownWords = new Set(), dup = 0, mixed = false;
    rows.forEach(r => {
      const o = {x: xkey(r[m.x]), st: {}, held: {}};
      if (m.color) o.c = key(r[m.color]);
      const k = o.x + '\u0001' + (o.c || '');
      const prev = out.get(k);
      if (prev) dup++;
      y.forEach((col, i) => {
        const id = 'm' + i;
        let v = num(r[col]);
        const sc = comp.state[col];
        if (sc) {
          const word = String(r[sc] == null ? '' : r[sc]).trim().toLowerCase();
          let st = P.STATE_WORDS[word];
          if (!st) { st = 'unknown'; if (word === '*') mixed = true; else if (word) unknownWords.add(word); }
          if (st === 'none') v = null;                       // the state says no result: a 0 the tool filled in is not a value
          if (st === 'zero' && v == null) v = 0;
          if ((st === 'ok' || st === 'partial') && v == null) st = 'none';
          o.st[id] = st;
        }
        const hc = comp.held[col];
        if (hc && num(r[hc])) o.held[id] = num(r[hc]);
        o[id] = v;
        // the same axis and legend pair twice: the view has a finer level of detail than the chart. Which row is
        // right can't be known here, so a disagreement is drawn as unknown, never as one of the two values.
        if (prev && (prev[id] !== v || prev.st[id] !== o.st[id])) { o[id] = null; o.st[id] = 'unknown'; delete o.held[id]; }
      });
      out.set(k, o);
    });
    if (dup) notes.push(`${dup} row(s) repeated an axis and legend pair; where they disagree the value shows as unknown. Remove extra fields from the view's level of detail.`);
    if (mixed) notes.push('Some values mix several states (Tableau shows * for that); they show as unknown. Put the state field on Detail so each mark has one.');
    if (unknownWords.size) notes.push(`State word(s) not recognized, shown as unknown: ${[...unknownWords].join(', ')}.`);
    const dims = m.color ? ['x', 'c'] : ['x'];
    const F = DV.fromRows ? DV.fromRows([...out.values()], {dims, meas, fields, stateCol: 'st', heldCol: 'held'})
      : DV.frame({fields, dims, meas, cells: [...out.values()].map(o => ({k: JSON.stringify(dims.map(d => o[d])), kv: Object.fromEntries(dims.map(d => [d, o[d]])), v: Object.fromEntries(meas.map(id => [id, o[id]])), st: o.st, held: o.held}))});
    return {frame: F, notes};
  };

  // the view: a line over time, bars otherwise; the engine's own checks have the last word (a refusal is shown, with
  // its reason, never swapped for a different chart without saying so)
  P.spec = function (DV, F, prefer) {
    const time = F.fields.x.time === 'valid';
    const S = {mark: prefer || (time ? 'line' : 'bar'), x: 'x', y: F.meas.slice(0, F.fields.c ? 1 : 2)};
    if (F.fields.c) { S.color = 'c'; if (S.mark === 'bar') S.stack = false; }
    return S;
  };

  // put markup the engine built into el without innerHTML (Power BI's certification lint forbids string HTML): parse it
  // into an inert document, then move the nodes over. The engine escapes every label it writes.
  P.mount = function (el, html) {
    while (el.firstChild) el.removeChild(el.firstChild);
    const doc = new DOMParser().parseFromString('<!doctype html><body>' + html, 'text/html');
    Array.from(doc.body.childNodes).forEach(n => el.appendChild(el.ownerDocument.importNode(n, true)));
  };
  const box = (DV, cls, lines) => '<div class="' + cls + '">' + lines.map(n => '<div>' + DV.esc(n) + '</div>').join('') + '</div>';

  P.draw = function (DV, el, rows, m, opts = {}) {
    const {frame, notes} = P.toFrame(DV, rows, m);
    if (!frame) { P.mount(el, box(DV, 'dp-empty', notes)); return {frame: null, notes, res: null}; }
    const S = P.spec(DV, frame, opts.mark);
    const res = DV.render(frame, S, {width: opts.width || el.clientWidth || 640, height: opts.height || Math.max(200, (el.clientHeight || 320) - 40)});
    const note = notes.length ? box(DV, 'dp-notes', notes) : '';
    if (res.refused) { P.mount(el, note + box(DV, 'dp-refused', [res.refused])); return {frame, notes, res, spec: S}; }
    P.mount(el, note + res.html);
    DV.wire(el, res, opts.onDrill ? {onDrill: opts.onDrill} : {});
    P.engineChip(el);
    return {frame, notes, res, spec: S};
  };

  // The engine room (semantic-layer/ux/engines), the same one Studio uses: a small chip in the corner says which engine
  // draws and adds up here, and opens a panel on the right with what this host allows (Tableau's and Power BI's
  // embedded browsers differ: a host that refuses WebAssembly or a GPU falls back, and the panel says why).
  P.engineChip = function (el) {
    const root = typeof window !== 'undefined' ? window : null;
    if (!root || !root.DERPY_ENGINES || !root.DERPY_ENGINE_PANEL || !el || !el.ownerDocument) return;
    const host = el.parentElement || el;
    if (getComputedStyle(host).position === 'static') host.style.position = 'relative';
    let side = host.querySelector(':scope > .dp-eng');
    const open = () => {
      if (side) { side.remove(); side = null; return; }
      side = el.ownerDocument.createElement('aside'); side.className = 'dp-eng'; side.setAttribute('aria-label', 'Engines');
      const x = el.ownerDocument.createElement('button'); x.className = 'dp-eng-x'; x.type = 'button'; x.textContent = '✕'; x.setAttribute('aria-label', 'Close'); x.onclick = open;
      side.appendChild(x); const body = el.ownerDocument.createElement('div'); side.appendChild(body); host.appendChild(side);
      root.DERPY_ENGINE_PANEL.render(body, {look: 'desk'});
    };
    if (!host.querySelector(':scope > .eng-chip')) root.DERPY_ENGINE_PANEL.chip(host, open);
  };

  // what the plugin is for, per tool: everything Studio's native-support table (DViz.NATIVE) marks as drawn or
  // extension-only there. Studio's "Tableau native" and "Power BI native" targets refuse these; inside the tool, this
  // plugin is how they come back.
  P.targets = function (DV, tool) {
    const out = [];
    Object.keys(DV.NATIVE || {}).forEach(kind => Object.keys(DV.NATIVE[kind]).forEach(id => {
      const n = DV.native(kind, id, tool);
      if (n.level !== 'native') out.push({kind, id, level: n.level, note: n.note, needs: n.needs});
    }));
    return out;
  };

  // ------------------------------------------------------------------ Tableau: visual spec + summary data -> rows
  // visualSpec: worksheet.getVisualSpecificationAsync(); tables: the DataTable pages from getSummaryDataReaderAsync
  P.fromTableau = function (visualSpec, table) {
    const ms = visualSpec.marksSpecifications[visualSpec.activeMarksSpecificationIndex || 0] || {encodings: []};
    const enc = {};
    (ms.encodings || []).forEach(e => { if (e.field) (enc[e.id] = enc[e.id] || []).push(e.field.name); });
    const cols = table.columns.map(c => c.fieldName);
    const find = name => cols.find(c => c === name) || cols.find(c => P.bare(c) === P.bare(name));
    const rows = table.data.map(r => { const o = {}; table.columns.forEach((c, i) => { const d = r[i]; o[c.fieldName] = d == null ? null : (d.nativeValue !== undefined ? d.nativeValue : d.value); }); return o; });
    const m = {x: (enc.x || []).map(find)[0], color: (enc.color || []).map(find)[0], y: (enc.y || []).map(find).filter(Boolean), currency: {}};
    const xc = table.columns.find(c => c.fieldName === m.x);
    m.xTime = !!(xc && /date/i.test(xc.dataType || ''));
    m.y.forEach(col => { const i = table.columns.findIndex(c => c.fieldName === col);
      const d = table.data.map(r => r[i]).find(d => d && d.formattedValue); m.currency[col] = P.currencyOf(d && d.formattedValue); });
    return {rows, mapping: m};
  };

  // ------------------------------------------------------------------ Power BI: a table data view -> rows
  P.fromPowerBI = function (dataView) {
    const t = dataView && dataView.table;
    if (!t) return {rows: [], mapping: {y: []}};
    // key by display name (the state companions are found by name), made unique: the same field in two wells, or two
    // fields that share a caption, must not collapse into one column
    const names = [], used = {};
    t.columns.forEach(c => { let nm = c.displayName, j = 1; while (used[nm]) nm = `${c.displayName} (${++j})`; used[nm] = true; names.push(nm); });
    const ix = new Map(t.columns.map((c, i) => [c, i]));
    const name = c => names[ix.get(c)];
    const rows = t.rows.map(r => { const o = {}; t.columns.forEach((c, i) => { o[names[i]] = r[i]; }); return o; });
    const role = k => t.columns.filter(c => c.roles && c.roles[k]).map(name);
    const currency = {};
    t.columns.forEach(c => { if (c.roles && c.roles.y) currency[name(c)] = P.currencyOf(c.format); });
    const xc = t.columns.find(c => c.roles && c.roles.x);
    const xTime = !!(xc && xc.type && (xc.type.dateTime || (xc.type.temporal && xc.type.temporal.year)));
    const truncated = dataView.metadata && dataView.metadata.segment ? t.rows.length : 0;   // more rows waiting
    return {rows, mapping: {x: role('x')[0], color: role('color')[0], y: role('y'), currency, xTime, truncated}};
  };

  if (typeof module !== 'undefined' && module.exports) module.exports = P; else root.DerpyPlugin = P;
})(typeof window !== 'undefined' ? window : globalThis);
