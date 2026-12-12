// SPDX-License-Identifier: Apache-2.0
// DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
//
// Bring your own AI against a REAL model server: no stand-ins. Studio is served from 127.0.0.1 (as Derpy Home serves
// it), the picker is set the way a person sets it, and each ask goes to the model and through the gates.
// It reports, per ask, how many tiles the model proposed, how many passed and which gates held the rest. It fails only
// when the page breaks or nothing at all comes back; a model that plans badly is a finding, not a failure.
//   BYOM_PROVIDER=savant node byom/test_byom_live.js            (python modules/savant/fallback/serve.py running)
//   BYOM_PROVIDER=ollama BYOM_MODEL=llama3.2 node byom/test_byom_live.js
//   BYOM_PROVIDER=anthropic BYOM_KEY=sk-... node byom/test_byom_live.js
// Skips when BYOM_PROVIDER is not set.
'use strict';
const path = require('path'), http = require('http'), fs = require('fs');
if (!process.env.BYOM_PROVIDER) { console.log('SKIP: set BYOM_PROVIDER (and a running model) to run the live check'); process.exit(0); }
let chromium; try { ({chromium} = require('playwright')); } catch (e) { console.log('SKIP: Playwright is not installed'); process.exit(0); }
const PAGE = path.resolve(process.argv[2] || path.join(__dirname, '..', 'studio.html'));
const ASKS = (process.env.BYOM_ASKS || 'paid by payer|where does the money go for each insurer?|claims by status as a sankey|members by age band|pmpm by provider').split('|');

(async () => {
  const srv = http.createServer((q, r) => { r.writeHead(200, {'content-type': 'text/html; charset=utf-8'}); fs.createReadStream(PAGE).pipe(r); }).listen(0, '127.0.0.1');
  await new Promise(r => srv.on('listening', r));
  const b = await chromium.launch(), p = await b.newPage({viewport: {width: 1440, height: 1000}}), errs = [];
  p.on('pageerror', e => errs.push(e.message));
  await p.goto(`http://127.0.0.1:${srv.address().port}/#dash`); await p.waitForFunction(() => window.BYOM && window.DViz);
  await p.evaluate(() => { const w = document.getElementById('welcome'); w && w.remove(); AG.speed = 8; });
  await p.evaluate(e => { const r = BYOM.providers.find(x => x.id === e.p); BYOM.save({provider: e.p, base_url: e.u || r.base_url, model: e.m != null ? e.m : r.model, key: e.k || ''}); },
    {p: process.env.BYOM_PROVIDER, u: process.env.BYOM_URL, m: process.env.BYOM_MODEL, k: process.env.BYOM_KEY});
  const who = await p.textContent('#aiwho');
  console.log(`Live run with ${who.trim()} from ${await p.evaluate(() => location.origin)}`);
  let answered = 0;
  for (const a of ASKS){
    await p.evaluate(() => { state.dash = []; BYOM.last = null; });
    await p.fill('#askq', a); await p.click('#askbtn');
    await p.waitForFunction(() => !AG.running && !document.querySelector('#askbtn.byom-busy'), null, {timeout: 180000}); await p.waitForTimeout(200);
    const r = await p.evaluate(() => ({last: BYOM.last && {plan: !!BYOM.last.plan, held: (BYOM.last.held || []).map(h => h.gate), fallback: BYOM.last.fallback || '', ms: BYOM.last.ms, refusals: BYOM.last.plan ? BYOM.last.plan.refusals : []},
      tiles: state.dash.map(t => t.title)}));
    if (r.last && r.last.plan) answered++;
    console.log(`- “${a}”: ` + (!r.last ? 'no model call' : r.last.plan
      ? `${r.tiles.length} tile(s) built in ${(r.last.ms / 1000).toFixed(1)} s [${r.tiles.join('; ')}]` + (r.last.held.length ? `, held by: ${r.last.held.join(', ')}` : '') + (r.last.refusals.length ? ` | said: ${r.last.refusals.join(' / ').slice(0, 200)}` : '')
      : `fell back to the rules: ${r.last.fallback.slice(0, 200)}`));
  }
  await b.close(); srv.close();
  console.log(`${answered} of ${ASKS.length} asks planned by the model; page errors: ${errs.length}`);
  process.exit(errs.length || !answered ? 1 : 0);
})().catch(e => { console.error(e); process.exit(1); });
