// SPDX-License-Identifier: Apache-2.0
// DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
// Glue for the hybrids viz extension: the worksheet's claim-level summary data (what this viewer may see, after
// Tableau's filters and row-level security) goes to the hybrid cards. The card chosen is kept in the extension's
// settings, so the workbook reopens on it. No network calls.
(function () {
  'use strict';
  const el = () => document.getElementById('chart');
  let seq = 0, pick = null;
  async function table(ws) {
    const reader = await ws.getSummaryDataReaderAsync(undefined, {ignoreSelection: true});
    // an empty sheet has no pages, and Desktop throws on reading page 0 of 0 (BEAST-Claude 535): hand over no rows
    try { return reader.totalRowCount ? await reader.getAllPagesAsync() : {columns: reader.columns || [], data: []}; } finally { await reader.releaseAsync(); }
  }
  async function draw(n) {
    const ws = tableau.extensions.worksheetContent.worksheet;
    const [spec, t] = await Promise.all([ws.getVisualSpecificationAsync(), table(ws)]);
    if (n !== seq) return;
    const ms = spec.marksSpecifications[spec.activeMarksSpecificationIndex || 0] || {encodings: []};
    const cols = t.columns.map(c => c.fieldName), bare = s => String(s).replace(/^[A-Z]+\((.*)\)$/, '$1');
    const col = id => { const f = (ms.encodings || []).find(e => e.id === id && e.field); return f ? cols.find(c => c === f.field.name || bare(c) === f.field.name) : undefined; };
    const given = {}; [['member', 'member'], ['service_date', 'date'], ['paid', 'paid']].forEach(([r, id]) => { const c = col(id); if (c) given[r] = c; });
    const rows = t.data.map(r => { const o = {}; t.columns.forEach((c, i) => { const d = r[i]; o[c.fieldName] = d == null ? null : (d.nativeValue !== undefined ? d.nativeValue : d.value); }); return o; });
    const saved = tableau.extensions.settings && tableau.extensions.settings.get('hybrid');
    window.__derpy = DerpyHybridsView.draw(el(), rows, given, pick || saved, {source: 'Tableau summary data', onPick: id => {
      pick = id;
      try { tableau.extensions.settings.set('hybrid', id); tableau.extensions.settings.saveAsync().catch(() => {}); } catch (e) { /* viewers can't save settings; the pick still applies here */ }
      redraw();
    }, onSelect: p => select(ws, ms, p, rows)});
    document.body.dataset.drawn = String(Date.now());
  }
  // a pick in a flow (a node, a band, a dot) selects those members' marks, so the dashboard's other sheets follow it
  // (Other sheets follow only through a dashboard filter or highlight action from this sheet, as with any sheet.)
  function select(ws, ms, p, rows) {
    const f = (ms.encodings || []).find(e => e.id === 'member' && e.field);
    if (!f || !p) return;
    // the flow keys members as text; Tableau matches the field's own values, so hand back the native ones (a numeric
    // member id stays a number)
    const col = Object.keys(rows[0] || {}).find(c => c === f.field.name || c.replace(/^[A-Z]+\((.*)\)$/, '$1') === f.field.name);
    const native = new Map(rows.map(r => [String(r[col]), r[col]])), values = p.members.map(m => native.has(m) ? native.get(m) : m);
    const done = values.length
      ? ws.selectMarksByValueAsync([{fieldName: f.field.name, value: values}], tableau.SelectionUpdateType.Replace)
      : ws.clearSelectedMarksAsync();
    window.__derpySelected = {field: f.field.name, members: values};
    Promise.resolve(done).catch(e => { window.__derpySelectError = String(e && e.message || e); });
  }
  const redraw = () => { const n = ++seq; return draw(n).catch(e => { if (n === seq) fail(e); }); };
  function fail(e) {
    const d = document.createElement('div'); d.className = 'hy-refused'; d.textContent = 'Could not draw: ' + (e && e.message || e);
    el().replaceChildren(d); window.__derpyError = String(e && e.message || e);
  }
  window.addEventListener('load', () => {
    tableau.extensions.initializeAsync().then(() => {
      tableau.extensions.worksheetContent.worksheet.addEventListener(tableau.TableauEventType.SummaryDataChanged, () => redraw());
      return redraw();
    }).catch(fail);
  });
})();
