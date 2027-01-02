// SPDX-License-Identifier: Apache-2.0
// Audit 3 (2026-12-26, Antigravity P1-15c): four mutation harnesses counted a crash as a catch and never ran the
// unmutated suite. A crash is not a kill: only a FAIL line from a suite whose unmutated baseline passed is.
// Run: node test_audit3_mut_verdict.js
'use strict';
const fs = require('fs'), path = require('path');
const V = require('./mut_verdict.js');
let n = 0; const failed = [];
const check = (name, cond) => { n++; if (!cond) { failed.push(name); console.log('FAIL', name); } };

check('a FAIL line and a non-zero exit is caught', V.verdict({status: 1, stdout: 'FAIL x\n'}) === 'caught');
check('a TypeError with no FAIL line is a crash, not a catch', V.verdict({status: 1, stdout: '', stderr: 'TypeError: x is undefined\n'}) === 'crash');
check('an Error word in stdout is not a FAIL line', V.verdict({status: 1, stdout: 'ReferenceError: y\n'}) === 'crash');
check('baseline: exists', typeof V.baseline === 'function');
if (typeof V.baseline === 'function') {
  check('baseline: a clean pass is accepted', V.baseline({status: 0, stdout: '35 of 35 checks pass\n'}) === null);
  check('baseline: a failing check is refused', !!V.baseline({status: 1, stdout: 'FAIL x\n'}));
  check('baseline: a pass with a FAIL line is refused', !!V.baseline({status: 0, stdout: 'FAIL x\n'}));
  check('baseline: a crash is refused', !!V.baseline({status: 1, stdout: '', stderr: 'SyntaxError\n'}));
  check('baseline: a skipped suite is refused (a skip cannot catch anything)', !!V.baseline({status: 0, stdout: 'SKIP: Playwright is not installed\n'}));
  check('baseline: a timeout is refused', !!V.baseline({status: null, error: {code: 'ETIMEDOUT'}}));
}
const ROOT = path.join(__dirname, '..', '..');
for (const h of ['semantic-layer/ux/adapt/mutations_canvas.js', 'semantic-layer/ux/adapt/mutations_source.js',
                 'modules/bi-plugin/mutations.js', 'modules/bi-plugin/mutations_recipes.js', 'modules/bi-plugin/mutations_flows.js',
                 'modules/bi-plugin/mutations_groovy.js', 'modules/bi-your-layer/mutations.js']) {
  const s = fs.readFileSync(path.join(ROOT, h), 'utf8');
  check(`${h}: judges with mut_verdict.js`, /require\([^)]*mut_verdict\.js'\)/.test(s) && /\bverdict\b|\btally\(\)/.test(s));
  check(`${h}: no home-made crash-as-catch rule`, !/FAIL\|Error/.test(s) && !/status !== 0\)? ?\{? ?(caught|fail)/.test(s));
  check(`${h}: runs the unmutated baseline first`, /baseline\(/.test(s));
}
console.log(`${n - failed.length} of ${n} checks pass`);
process.exit(failed.length ? 1 : 0);
