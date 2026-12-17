// SPDX-License-Identifier: Apache-2.0
// DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
//
// Groovy with a damaged browser store: every key the studio keeps in localStorage, set to broken JSON, the wrong
// shape or null, never stops the page (found in the 12-17 break-it round: null in a panel's store threw on load).
// Run: node modules/groovy/loft/views/test_stores.js
'use strict';
const path = require('path');
let chromium; try { ({chromium} = require('playwright')); } catch (e) { try { ({chromium} = require('/opt/node22/lib/node_modules/playwright')); } catch (e2) { console.log('SKIP: Playwright is not installed'); process.exit(0); } }
let pass = 0, fail = 0; const ok = (c, name, detail) => { if (c) pass++; else { fail++; console.log('FAIL ' + name + (detail !== undefined ? ' ' + JSON.stringify(detail).slice(0, 600) : '')); } };
(async () => { const b = await chromium.launch(), p = await b.newPage(); const errs = []; p.on('pageerror', e => errs.push(e.message));
  const U = 'file://' + path.join(__dirname, '..', 'loft.html'); await p.goto(U); await p.waitForFunction(() => document.querySelector('.lf-app[data-ready]'));
  const keys = ['groovy-loft-arrange', 'groovy-loft-balls', 'groovy-loft-browser'].concat(await p.evaluate(() => Object.keys(localStorage)));
  for (const k of [...new Set(keys)]) { const bad = [];
    for (const v of ['{not json', '[1,2]', '"str"', '12', 'null', '{"a":{"b":5}}']) { await p.evaluate(([k, v]) => { localStorage.clear(); localStorage.setItem(k, v); }, [k, v]); errs.length = 0; await p.goto(U); await p.waitForTimeout(250); if (errs.length) bad.push(v + ': ' + errs[0]); }
    ok(!bad.length, 'a damaged ' + k + ' never stops the page', bad); }
  await p.evaluate(() => localStorage.clear()); await b.close(); console.log(pass + ' passed, ' + fail + ' failed'); process.exit(fail ? 1 : 0); })();
