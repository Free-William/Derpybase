// SPDX-License-Identifier: Apache-2.0
// DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
// Glue for the Rowdy viz extension: the worksheet's summary data (what this viewer may see, after Tableau's filters and
// row-level security) is the song's notes. Channel and Step are required encodings; Pattern, Pitch and Velocity are
// optional. Everything else (sounds, channels, mixer, effects) is Rowdy's own shipped rows. No network calls.
(function () {
  'use strict';
  const el = () => document.getElementById('toy');
  let seq = 0;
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
    const roles = {}; ['channel', 'step', 'pattern', 'pitch', 'velocity'].forEach(id => { const c = col(id); if (c) roles[id] = c; });
    // Extras holds up to four fields; each is a step dial, read by its name
    roles.extras = (ms.encodings || []).filter(e => e.id === 'extras' && e.field).map(e => cols.find(c => c === e.field.name || bare(c) === e.field.name)).filter(Boolean);
    const rows = t.data.map(r => { const o = {}; t.columns.forEach((c, i) => { const d = r[i]; o[c.fieldName] = d == null ? null : (d.nativeValue !== undefined ? d.nativeValue : d.value); }); return o; });
    RowdyHost.render(el(), rows, roles, {source: 'Tableau summary data', shipped: ToyView.SHIPPED});
    document.body.dataset.drawn = String(Date.now());
  }
  const redraw = () => { const n = ++seq; return draw(n).catch(e => { if (n === seq) fail(e); }); };
  function fail(e) {
    const d = document.createElement('div'); d.className = 'rh-refused'; d.textContent = 'Could not draw: ' + (e && e.message || e);
    el().replaceChildren(d); window.__derpyError = String(e && e.message || e);
  }
  window.addEventListener('load', () => {
    tableau.extensions.initializeAsync().then(() => {
      tableau.extensions.worksheetContent.worksheet.addEventListener(tableau.TableauEventType.SummaryDataChanged, () => redraw());
      return redraw();
    }).catch(fail);
  });
})();
