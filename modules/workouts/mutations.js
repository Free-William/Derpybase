#!/usr/bin/env node
/* Mutation gate for the C75 row primitives in kit/layer.js.
 * Mutates one critical rule at a time in a temp copy of kit/layer.js, runs test_layer.js, and verifies every mutant dies.
 *   node modules/workouts/mutations.js
 */
'use strict';
var fs = require('fs'), path = require('path'), cp = require('child_process');
var HERE = __dirname, LAYER = path.join(HERE, 'kit', 'layer.js');
var orig = fs.readFileSync(LAYER, 'utf8');

var MUTANTS = [
  ['M01-pareto-sort-reversed', 'if (bv !== av) return bv - av;\n            return String(a[0]).localeCompare(String(b[0]));', 'if (bv !== av) return av - bv;\n            return String(a[0]).localeCompare(String(b[0]));'],
  ['M02-pareto-neg-refusal-off', 'if (NONNEG_RUNNING[mr.running] && lv != null && lv < 0) {', 'if (false && NONNEG_RUNNING[mr.running] && lv != null && lv < 0) {'],
  ['M03-pareto-inclusive-vs-strict', 'var inP = total > 0 && prevShare < tgt ? 1 : 0;', 'var inP = total > 0 && prevShare <= tgt ? 1 : 0;'],
  ['M04-pareto-tiebreak-broken', 'var av = a[1] == null ? -Infinity : a[1], bv = b[1] == null ? -Infinity : b[1];\n            if (bv !== av) return bv - av;\n            return String(a[0]).localeCompare(String(b[0]));', 'var av = a[1] == null ? -Infinity : a[1], bv = b[1] == null ? -Infinity : b[1];\n            if (bv !== av) return bv - av;\n            return String(b[0]).localeCompare(String(a[0]));'],
  ['M05-topn-tiebreak-broken', 'var av = a[1] == null ? -Infinity : a[1], bv = b[1] == null ? -Infinity : b[1];\n        if (bv !== av) return bv - av;\n        return String(a[0]).localeCompare(String(b[0]));', 'var av = a[1] == null ? -Infinity : a[1], bv = b[1] == null ? -Infinity : b[1];\n        if (bv !== av) return bv - av;\n        return String(b[0]).localeCompare(String(a[0]));'],
  ['M06-topn-pin-disabled', 'if (xo !== yo) return plan.pin === \'first\' ? (xo ? -1 : 1) : (xo ? 1 : -1);', 'if (false && xo !== yo) return plan.pin === \'first\' ? (xo ? -1 : 1) : (xo ? 1 : -1);'],
  ['M07-topn-ignores-filters', 'var scores = at(t, [fr.from], byM, filters), entries = [];', 'var scores = at(t, [fr.from], byM, []), entries = [];'],
  ['M08-topn-phantom-other', 'hasOther: rest.length > 0,', 'hasOther: true,'],
  ['M09-window-edge-guard-off', 'var res = vals.length < minP ? null : AGG[mr.window](vals);', 'var res = vals.length < 1 ? null : AGG[mr.window](vals);'],
  ['M10-window-span-off-by-one', 'for (var j = Math.max(0, i - span + 1); j <= i; j++) {', 'for (var j = Math.max(0, i - span); j <= i; j++) {'],
  ['M11-anchor-min-flipped-to-max', '? (aop === \'min\' ? v2 < cur : v2 > cur)', '? (aop === \'min\' ? v2 > cur : v2 < cur)'],
  ['M12-maturity-future-guard-off', 'if (lim != null) vs = vs.filter(function (v) { return +v <= lim; });', 'if (false && lim != null) vs = vs.filter(function (v) { return +v <= lim; });'],
  ['M13-then-at-shifts-to-first', 'var hitAt = list.filter(function (p) { return String(p[0]) === wantAt; })[0];', 'var hitAt = list[0];']
];

var base = cp.spawnSync(process.execPath, [path.join(HERE, 'test_layer.js')], { encoding: 'utf8' });
if (base.status !== 0) {
  console.error('BASELINE FAILED — refusing to score mutants:\n' + base.stdout + base.stderr);
  process.exit(1);
}

var killed = 0, survived = [];
try {
  MUTANTS.forEach(function (m) {
    var name = m[0], target = m[1], repl = m[2];
    var idx = orig.indexOf(target);
    if (idx < 0) throw new Error('Mutant target not found: ' + name);
    var mutated = orig.slice(0, idx) + repl + orig.slice(idx + target.length);
    fs.writeFileSync(LAYER, mutated, 'utf8');
    var r = cp.spawnSync(process.execPath, [path.join(HERE, 'test_layer.js')], { encoding: 'utf8' });
    if (r.status !== 0) {
      killed++;
      console.log('KILLED  ', name);
    } else {
      survived.push(name);
      console.log('SURVIVED', name);
    }
  });
} finally {
  fs.writeFileSync(LAYER, orig, 'utf8');
}

console.log(killed + '/' + MUTANTS.length + ' mutants killed');
if (survived.length) { console.log('SURVIVED:', survived.join(', ')); process.exit(1); }
