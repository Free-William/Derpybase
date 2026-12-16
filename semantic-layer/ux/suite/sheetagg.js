/* Aggregation per view (BEAST round 3). "Add up by" on a measure changes only the view or sheet you are on, and is kept with that sheet
   (st.ext.agg, and each dashboard sheet's `agg`); the model's default aggregation (Edit: Default aggregation of ..., semantic.js)
   stays the fallback for every view with no choice of its own. The drawing reads it through opts.agg (suite.js); this file holds only the card. */
(function () {
  'use strict';
  var S = window.SUITE, A = window.SUITE_APP, AC = window.SUITE_ACTIONS, F = window.SUITE_FIELDS, R = S.R, st = A.st, h = A.h, DO = AC.DO, WHEN = AC.WHEN;
  var measuresOnView = function () { var e = A.last().enc || st.enc, out = []; Object.keys(e).forEach(function (k) { String(e[k]).split(',').forEach(function (f) { var d = S.fieldOf(st.ds, f); if (d && d.kind === 'measure' && out.indexOf(f) < 0) out.push(f); }); }); return out; };
  WHEN.viewmeasure = function () { return measuresOnView().length > 0; };
  function set(f, id) {
    A.push(); st.ext = st.ext || {}; var a = Object.assign({}, st.ext.agg || {}), model = S.fieldOf(st.ds, f).agg;
    if (!id || id === model) delete a[f]; else a[f] = id;   /* choosing the model's own default is the same as no choice of its own */
    if (Object.keys(a).length) st.ext.agg = a; else delete st.ext.agg;
    var lab = (R.aggregations.filter(function (x) { return x.id === (id || model); })[0] || {}).label || id;
    A.paint(F.label(S.fieldOf(st.ds, f)) + ' adds up by ' + String(lab).toLowerCase() + ' in this view only' + (id && id !== model ? '' : ' (the model default)'));
  }
  DO.vagg = function (c) {
    var fs = c.field ? [c.field] : measuresOnView(); if (!fs.length) return A.toast('This view has no measure to add up');
    var cc = AC.card('Add up by… (this view only)', 'Only the view or sheet you are on changes; the model’s default (Edit › Default aggregation) stays for every other view.');
    fs.forEach(function (f) {
      var d = S.fieldOf(st.ds, f), now = S.aggOf(st.ds, f); h('b', null, F.label(d) + ' · now ' + now + (now !== d.agg ? ' (model: ' + d.agg + ')' : ''), cc);
      var g = h('div', 'dviews', null, cc);
      (R.aggregations || []).forEach(function (a) { var b = h('button', 'dview' + (now === a.id ? ' on' : ''), null, g); b.dataset.agg = a.id; b.dataset.field = f; h('b', null, a.label, b); h('small', null, a.about, b); b.onclick = function () { set(f, a.id); }; });
      if (now !== d.agg) { var rs = h('button', 'dchip', 'Back to the model default (' + d.agg + ')', cc); rs.onclick = function () { set(f, null); }; }
    });
  };
  window.SUITE_SHEETAGG = { set: set, measures: measuresOnView };
})();
