// SPDX-License-Identifier: Apache-2.0
// DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
// Glue for the Tableau viz extension: read the worksheet's encodings and summary data, hand rows to the plugin core.
// Summary data only (what the viewer's worksheet shows, after Tableau's filters and row-level security); the manifest
// asks for no "full data" permission and the page makes no network calls.
(function () {
  'use strict';
  const el = () => document.getElementById('chart');
  async function rowsOf(ws) {
    const reader = await ws.getSummaryDataReaderAsync(undefined, {ignoreSelection: true});
    try {
      // an empty sheet has no pages, and Desktop throws on reading page 0 of 0 (BEAST-Claude 535): hand over no rows
      if (!reader.totalRowCount) return {columns: reader.columns || [], data: []};
      const table = await reader.getAllPagesAsync();
      return table;
    } finally {
      await reader.releaseAsync();
    }
  }
  // each draw takes a number; a slower, older read that finishes late is dropped instead of covering a newer one
  let seq = 0;
  const redraw = () => { const n = ++seq; return draw(n).catch(e => { if (n === seq) fail(e); }); };
  async function draw(n) {
    const ws = tableau.extensions.worksheetContent.worksheet;
    const [spec, table] = await Promise.all([ws.getVisualSpecificationAsync(), rowsOf(ws)]);
    if (n !== seq) return;
    const {rows, mapping} = DerpyPlugin.fromTableau(spec, table);
    const mark = (tableau.extensions.settings && tableau.extensions.settings.get('mark')) || undefined;
    const out = DerpyPlugin.draw(DViz, el(), rows, mapping, {mark});
    window.__derpy = out;            // for the tests: what was drawn
    document.body.dataset.drawn = String(Date.now());
  }
  window.addEventListener('load', () => {
    tableau.extensions.initializeAsync().then(() => {
      const ws = tableau.extensions.worksheetContent.worksheet;
      ws.addEventListener(tableau.TableauEventType.SummaryDataChanged, () => redraw());
      let t = null;                                   // resizing fires many events: draw once it settles
      window.addEventListener('resize', () => { clearTimeout(t); t = setTimeout(redraw, 150); });
      return redraw();
    }).catch(fail);
  });
  function fail(e) {
    const d = document.createElement('div'); d.className = 'dp-refused'; d.textContent = 'Could not draw: ' + (e && e.message || e);
    el().replaceChildren(d); window.__derpyError = String(e && e.message || e);
  }
})();
