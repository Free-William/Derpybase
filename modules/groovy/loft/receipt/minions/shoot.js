// SPDX-License-Identifier: Apache-2.0
// DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
//
// Screenshots of one minion run's finished Groovy. Builds the empty studio, replays the run's accepted steps through
// the page's own LOFT.propose (as the gate does), then shoots the whole studio and every panel the run's rows put
// on screen, each opened the way a person would (LOFT.openPanel, the call behind Alt+key).
//   node shoot.js <run folder relative to receipt/> <out folder>
'use strict';
const path = require('path'), fs = require('fs'), os = require('os'), {spawnSync} = require('child_process');
let chromium; try { ({chromium} = require('playwright')); } catch (e) { ({chromium} = require('/opt/node22/lib/node_modules/playwright')); }
const RECEIPT = path.dirname(__dirname), LOFT = path.dirname(RECEIPT), RUN = path.join(RECEIPT, process.argv[2]), OUT = process.argv[3];
(async () => {
  const tmp = fs.mkdtempSync(path.join(os.tmpdir(), 'loft-shoot-')), page = path.join(tmp, 'loft.html');
  const empty = fs.existsSync(path.join(RUN, 'empty')) ? path.join(RUN, 'empty') : path.join(RECEIPT, 'talk', 'empty');
  const b = spawnSync(process.env.PYTHON || 'python3', [path.join(LOFT, 'build.py')], {encoding: 'utf-8', env: Object.assign({}, process.env, {LOFT_ROWS: empty, LOFT_OUT: page, LOFT_NOBUILDLOG: '1'})});
  if (b.status !== 0){ console.log('build failed: ' + b.stdout + b.stderr); process.exit(2); }
  const browser = await chromium.launch(), p = await browser.newPage({viewport: {width: 1440, height: 900}, deviceScaleFactor: 1});
  await p.goto('file://' + page); await p.waitForFunction(() => document.querySelector('.lf-app[data-ready]'));
  const steps = path.join(RUN, 'steps'), files = fs.readdirSync(steps).filter(f => /^\d\d\.json$/.test(f)).sort();
  for (const f of files){ const s = JSON.parse(fs.readFileSync(path.join(steps, f), 'utf-8')); if (!s.ops) break;
    const r = await p.evaluate(a => window.LOFT.propose(a.ops, a.label), {ops: s.ops, label: s.title}); if (!r.ok){ console.log('step ' + f + ' no longer applies'); process.exit(2); } }
  await p.waitForTimeout(400); fs.mkdirSync(OUT, {recursive: true});
  const shots = ['studio.png']; await p.screenshot({path: path.join(OUT, 'studio.png')});
  const rows = await p.evaluate(() => { const csv = window.LOFT.toCSV('panels').trim().split('\n').slice(1); return csv.map(l => l.split(',')[0]); });
  for (const name of rows.filter(n => n !== 'rows' && n !== 'prompts')){
    await p.evaluate(n => window.LOFT.openPanel(n), name); await p.waitForTimeout(300);
    const f = 'panel-' + name + '.png'; await p.screenshot({path: path.join(OUT, f)}); shots.push(f); }
  await browser.close(); fs.rmSync(tmp, {recursive: true, force: true});
  console.log(shots.length + ' shots: ' + shots.join(' '));
})().catch(e => { console.error('CRASH', e); process.exit(2); });
