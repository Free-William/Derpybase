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
      const table = await reader.getAllPagesAsync();
      return table;
    } finally {
      await reader.releaseAsync();
    }
  }
  async function draw() {
    const ws = tableau.extensions.worksheetContent.worksheet;
    const [spec, table] = await Promise.all([ws.getVisualSpecificationAsync(), rowsOf(ws)]);
    const {rows, mapping} = DerpyPlugin.fromTableau(spec, table);
    const mark = (tableau.extensions.settings && tableau.extensions.settings.get('mark')) || undefined;
    const out = DerpyPlugin.draw(DViz, el(), rows, mapping, {mark});
    window.__derpy = out;            // for the tests: what was drawn
    document.body.dataset.drawn = String(Date.now());
  }
  window.addEventListener('load', () => {
    tableau.extensions.initializeAsync().then(() => {
      const ws = tableau.extensions.worksheetContent.worksheet;
      ws.addEventListener(tableau.TableauEventType.SummaryDataChanged, () => draw().catch(fail));
      window.addEventListener('resize', () => draw().catch(fail));
      return draw();
    }).catch(fail);
  });
  function fail(e) {
    const d = document.createElement('div'); d.className = 'dp-refused'; d.textContent = 'Could not draw: ' + (e && e.message || e);
    el().replaceChildren(d); window.__derpyError = String(e && e.message || e);
  }
})();
