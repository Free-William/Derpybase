/* SPDX-License-Identifier: Apache-2.0
   DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.

   The suite as the voice kit's host (../voice, hold LB on a controller or the talk button): what you say is matched
   against the suite's own objects, by their labels, which are rows: the menu items (and what each one does), the
   views that fit this dataset, the datasets, and this dataset's fields. The best match runs, and the reply says what
   ran, in words. Nothing matches: the reply says so and names a few things you could say; nothing is claimed done. */
(function () {
  'use strict';
  if (!window.VOICE) return;
  var STOP = { a: 1, an: 1, the: 1, me: 1, my: 1, to: 1, of: 1, on: 1, in: 1, it: 1, this: 1, that: 1, please: 1, can: 1, you: 1, show: 1, open: 1, go: 1, let: 1, i: 1, want: 1, see: 1, put: 1, use: 1, switch: 1, and: 1, for: 1, with: 1, now: 1, could: 1, would: 1, just: 1 };
  var words = function (s) { return String(s || '').toLowerCase().replace(/\{\w+\}/g, '').match(/[a-z0-9]+/g) || []; };
  var key = function (s) { return words(s).filter(function (w) { return !STOP[w]; }).map(function (w) { return w.replace(/(ies)$/, 'y').replace(/s$/, ''); }); };

  function things() {
    var S = window.SUITE, A = window.SUITE_APP, AC = window.SUITE_ACTIONS, O = window.SUITE_OBJ; if (!S || !A) return [];
    var st = A.st, out = [];
    if (O) { var items = O.of('menuitem').map(function (e) { return O.rec(e); }).filter(function (r) { return r.label && r.do; }), per = {};
      items.forEach(function (r) { per[r.in] = (per[r.in] || 0) + 1; });
      items.forEach(function (r) { var run = function () { A.act(r.do); }; out.push({ kind: 'menu', label: r.label.replace(/…$/, ''), run: run });
        if (per[r.in] === 1 && O.rec(r.in).label) out.push({ kind: 'menu', label: O.rec(r.in).label, said: r.label.replace(/…$/, ''), run: run }); }); }   /* a menu of one item answers to its own name: Reset */
    S.fits(st.ds).forEach(function (v) { out.push({ kind: 'view', label: v.title, run: function () { A.setViz(v.id, {}, true); } }); });
    S.R.datasets.forEach(function (d) { if (!d.hidden && d.id !== st.ds) out.push({ kind: 'dataset', label: d.title, run: function () { A.pickDataset(d.id); } }); });
    if (AC && AC.DO && AC.DO.puton) S.fieldsOf(st.ds).forEach(function (f) { var lab = window.SUITE_FIELDS ? SUITE_FIELDS.label(f) : f.field; out.push({ kind: 'field', label: lab, run: function () { AC.DO.puton({ field: f.field }); } }); });
    return out;
  }
  // the share of the thing's own words that you said, then how many; a field or a view by its full name beats a menu word
  function best(text) {
    var said = key(text), set = {}; said.forEach(function (w) { set[w] = 1; }); if (!said.length) return null;
    var top = null;
    things().forEach(function (t) { var k = key(t.label); if (!k.length) return; var hit = k.filter(function (w) { return set[w]; }).length; if (!hit) return;
      var score = hit / k.length + hit * 0.01 + (t.kind === 'field' || t.kind === 'view' ? 0.005 : 0); if (!top || score > top.score) top = { t: t, score: score, hit: hit, of: k.length }; });
    /* half of a label's words is enough only when that half is two words or more: "every" alone does not run "Every key" (AG2-11) */
    return top && top.score >= 0.5 && (top.hit * 2 > top.of || top.hit >= 2) ? top.t : null;
  }
  var SAY = { menu: 'Done: ', view: 'Showing ', dataset: 'Opened ', field: 'Put on the view: ' };
  function hear(text) {
    var t = best(text);
    if (!t) { var some = things().filter(function (x) { return x.kind === 'view'; }).slice(0, 2).map(function (x) { return x.label; }); return { ok: false, say: 'Nothing in the suite matches “' + text + '”. You could say a field, a view' + (some.length ? ' like ' + some.join(' or ') : '') + ', or a menu item like Undo.' }; }
    try { t.run(); } catch (e) { return { ok: false, say: t.label + ' did not run: ' + e.message }; }
    return { ok: true, kind: t.kind, label: t.said || t.label, say: SAY[t.kind] + (t.said || t.label) + '.' };
  }
  // folded at the start in the suite (the kit opens its drawer while in use, and folds it again when quiet)
  setTimeout(function () { try { if (VOICE.look() !== 'nova') VOICE.setLook('nova'); VOICE.openDrawer(false); if (window.SUITE_PAD || document.querySelector('script[src$="pad.js"]')) VOICE.padButton('host', false); /* pad.js owns the controller and hands LB/LT over */ } catch (e) { } }, 0);
  addEventListener('derpy-voice-say', function (e) { e.preventDefault(); var d = e.detail || {}; var r = hear(d.text); setTimeout(function () { VOICE.answer(r.say, d.to); }, 250); });
  window.SUITE_VOICE = { hear: hear, best: best, things: things };
})();
