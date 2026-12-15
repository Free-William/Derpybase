// SPDX-License-Identifier: Apache-2.0
// DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
// A hosted view: the server sends the cells this person may see (rights applied, small cells suppressed); the chart
// engine draws them. No row behind a cell ever reaches the browser.
(function () {
  'use strict';
  const el = document.getElementById('chart'); if (!el) return;
  const view = el.dataset.view;
  fetch('/api/view/' + encodeURIComponent(view), {credentials: 'same-origin'}).then(r => r.json()).then(d => {
    if (d.refused) { el.textContent = d.refused; return; }
    const by = d.by, m = d.measure, name = s => s.split('.').pop().replace(/_/g, ' ');
    const cells = Object.entries(d.cells).map(([g, c]) => ({k: g, kv: {[by]: g}, v: {[m]: c ? c.sum : null}, st: {[m]: c ? 'ok' : 'suppressed'}, supK: d.min_cell}));
    const F = DViz.frame({fields: {[by]: {name: name(by), kind: 'dim'}, [m]: {name: name(m), kind: 'measure', additive: true}}, dims: [by], meas: [m], cells});
    F.suppression = {k: d.min_cell, unit: 'rows', complementary: d.suppressed.length > 1, primary: d.suppressed.length};
    const res = DViz.render(F, {mark: d.mark || 'bar', x: by, y: [m]}, {width: Math.min(900, el.clientWidth || 800), height: 320});
    if (res.refused) el.textContent = res.refused; else el.innerHTML = res.html;
    const sup = d.suppressed.length ? ` ${d.suppressed.length} cell(s) suppressed: fewer than ${d.min_cell} rows, or the one that would give a suppressed cell away.` : '';
    const tot = d.total ? `Total ${d.total.sum} over ${d.total.rows} rows you may see.` : `Total suppressed: fewer than ${d.min_cell} rows you may see.`;
    document.getElementById('receipt').textContent = `${tot}${sup} Receipt ${d.receipt}.`;
    const ul = document.getElementById('comments');
    d.comments.forEach(c => { const li = document.createElement('li'); li.textContent = `${c.by}: ${c.text}`; ul.appendChild(li); });
  }).catch(e => { el.textContent = 'Could not load the view: ' + e.message; });
})();
