// SPDX-License-Identifier: Apache-2.0
// DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
// Glue for the Groovy viz extension: the worksheet's summary data (what this viewer may see, after Tableau's filters and
// row-level security) is the song's notes. Channel and Step are required encodings; Velocity and Details are optional.
// Details holds pattern, pitch and the step dials, each read by its name: Tableau Desktop 2026.3 refuses a manifest
// with more than four encodings (BEAST-Claude 557), so they share one. Everything else (sounds, channels, mixer, effects) is Groovy's own shipped rows. No network calls.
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
    const roles = {}; ['channel', 'step', 'velocity'].forEach(id => { const c = col(id); if (c) roles[id] = c; });
    // Details holds up to six fields: one named pattern is the pattern, one named pitch the pitch, the rest are step
    // dials (groovy_rows.js reads those by name and says which it couldn't use)
    roles.extras = [];
    (ms.encodings || []).filter(e => e.id === 'details' && e.field).forEach(e => {
      const c = cols.find(x => x === e.field.name || bare(x) === e.field.name); if (!c) return;
      const k = bare(c).trim().toLowerCase();
      if ((k === 'pattern' || k === 'pitch') && !roles[k]) roles[k] = c; else roles.extras.push(c);
    });
    const rows = t.data.map(r => { const o = {}; t.columns.forEach((c, i) => { const d = r[i]; o[c.fieldName] = d == null ? null : (d.nativeValue !== undefined ? d.nativeValue : d.value); }); return o; });
    GroovyHost.render(el(), rows, roles, {source: 'Tableau summary data', shipped: ToyView.SHIPPED,
      optional: 'Velocity and Details are optional; Details takes pattern, pitch, semi, gate, chance and ratchet'});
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
