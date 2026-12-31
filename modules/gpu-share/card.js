/* SPDX-License-Identifier: Apache-2.0
   DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
   Who gets the video card: the JavaScript reader of rows/rules.csv. gpushare.py has the Python reader of the same rows;
   test_gpushare.py runs both on rows/cases.csv and refuses any difference. The rules live only in the rows: this file
   knows the little language (name op value, joined by "and"; formulas with + and -), nothing about cards.
   Works in a page (window.DERPY_CARD) and in node (module.exports). */
(function (root) {
  'use strict';
  var OPS = { '=': function (a, b) { return a === b; }, '!=': function (a, b) { return a !== b; }, '>=': function (a, b) { return a >= b; },
    '<=': function (a, b) { return a <= b; }, '>': function (a, b) { return a > b; }, '<': function (a, b) { return a < b; } };
  function num(x) { var n = Number(x); return isNaN(n) ? 0 : n; }
  var NUM = /^-?(?:[0-9]+(?:\.[0-9]*)?|\.[0-9]+)$/;   /* gpushare.py has the same pattern */
  function value(tok, env) { if (NUM.test(tok)) return Number(tok); return Object.prototype.hasOwnProperty.call(env, tok) ? num(env[tok]) : 0; }
  function formula(f, env) {
    var t = String(f).trim().split(/\s+/);
    if (!t[0] || t.length % 2 === 0 || !t.every(function (x, i) { return i % 2 ? (x === '+' || x === '-') : /^[\w.-]+$/.test(x); })) throw new Error('bad formula ' + f);
    var v = value(t[0], env);
    for (var i = 1; i + 1 < t.length; i += 2) { if (t[i] === '+') v += value(t[i + 1], env); else if (t[i] === '-') v -= value(t[i + 1], env); else throw new Error('bad formula ' + f); }
    return v;
  }
  function term(s, env) {
    var m = /^(\w+)\s*(>=|<=|!=|=|>|<)\s*(\S+)$/.exec(s.trim());
    if (!m) throw new Error('bad term ' + s);
    return OPS[m[2]](value(m[1], env), value(m[3], env));
  }
  /* rows: {rules, derived, policy}; signals: {name: number}. Returns {mode, rule, why, env} */
  function decide(rows, signals) {
    var env = {}, k;
    (rows.policy || []).forEach(function (p) { if (NUM.test(p.value)) env[p.id] = Number(p.value); });
    for (k in signals) if (Object.prototype.hasOwnProperty.call(signals, k)) env[k] = num(signals[k]);
    (rows.derived || []).forEach(function (d) { env[d.id] = formula(d.formula, env); });
    var rules = (rows.rules || []).slice().sort(function (a, b) { return num(a.order) - num(b.order); });
    for (var i = 0; i < rules.length; i++) {
      var w = String(rules[i].when || '').trim();
      if (!w || w.split(/\s+and\s+/).every(function (t) { return term(t, env); })) return { mode: rules[i].mode, rule: rules[i].order, why: rules[i].why, env: env };
    }
    return { mode: null, rule: null, why: 'no rule matched', env: env };
  }
  var C = { decide: decide, formula: formula };
  root.DERPY_CARD = C;
  if (typeof module === 'object' && module.exports) module.exports = C;
})(typeof window !== 'undefined' ? window : globalThis);
