// Studio checks for the library workspace: the source card, the tree surface, the strip rule, and undo.
// Run after semantic-layer/ux/studio_bridge.py: node modules/library/test_studio.js
const path = require('path');
let pw; try { pw = require('playwright'); } catch (e) { pw = require(path.join(require('child_process').execSync('npm root -g').toString().trim(), 'playwright')); }
const URL = 'file://' + path.join(__dirname, '..', '..', 'semantic-layer', 'ux', 'studio.html');
let pass = 0, fail = 0; const ok = (c, m) => { if (c) pass++; else { fail++; console.log('FAIL ' + m); } };
(async () => {
  const b = await pw.chromium.launch({executablePath: process.env.CHROME || '/usr/bin/google-chrome'});
  const p = await b.newPage({viewport: {width: 1440, height: 900}});
  const errs = []; p.on('pageerror', e => errs.push(e.message));
  await p.goto(URL + '#build'); await p.waitForFunction(() => window.ADAPT && ADAPT.source && window.LIBSTUDIO, null, {timeout: 60000});
  ok(await p.evaluate(() => ADAPT.source.list().some(s => s.source === 'lib:portal-species')), 'the Portal species is a source');
  ok(!(await p.evaluate(() => ADAPT.source.list().some(s => s.source === 'lib:frogid'))), 'a point-only dataset is not offered');
  await p.evaluate(() => ADAPT.source.open()); await p.waitForTimeout(300);
  ok(!!(await p.$('#adsrc [data-adsrc="lib:portal-species"]')), 'its card is in the picker');
  ok((await p.textContent('#adsrc [data-adsrc="lib:portal-species"]')).includes('taxon_name'), 'the card names its key kinds');
  await p.click('#adsrc [data-adsrc="lib:portal-species"]'); await p.waitForTimeout(1200);
  ok(await p.evaluate(() => ADAPT.workspace()) === 'library', 'picking it opens the library workspace');
  ok(await p.$$eval('#admain .lt-node.mine[data-id^="species:"]', x => x.length) === 21, 'the tree shows the 21 species');
  ok(!!(await p.$('#admain [data-adkp="links"] .libst-held')), 'the held link is on the left');
  await p.evaluate(() => { ADAPT.signals(); ADAPT.think && ADAPT.think(); }); await p.waitForTimeout(800);
  const sig = await p.evaluate(() => (ADAPT.S.signals.find(s => s.signal === 'taxon_name') || {}).value);
  ok(sig === 1, 'taxon_name is a signal (' + sig + ')');
  const strip = await p.evaluate(() => ADAPT.live().filter(r => r.place === 'strip').map(r => r.tool));
  ok(['lib-view', 'lib-scope', 'lib-size'].every(t => strip.includes(t)), 'rule R-TAXON put the tree controls on the strip: ' + strip.join(','));
  const why = await p.evaluate(() => ADAPT.S.ledger.filter(l => l.rule === 'R-TAXON').map(l => l.reason).join(''));
  ok(/scientific-name/.test(why), 'the strip change carries its reason');
  const sel = await p.$('[data-adtool="lib-view"] select'); ok(!!sel, 'the strip holds the view control');
  if (sel) await sel.selectOption('sunburst'); await p.waitForTimeout(900);
  ok(await p.$$eval('#admain .lt-cell', x => x.length) > 25, 'the strip control draws the sunburst');
  await p.click('#admain [data-libpick="Peromyscus sonoriensis"]'); await p.waitForTimeout(700);
  ok(await p.evaluate(() => LIBSTUDIO.you.length) === 1 && !!(await p.$('#admain .lt-cell[data-id="species:Peromyscus sonoriensis"]')), 'deciding the held link moves the leaf');
  ok(errs.length === 0, 'no page errors: ' + errs.join('; '));
  await p.screenshot({path: process.env.SHOT || '/tmp/library-in-studio.png'});
  await b.close(); console.log(`${pass} passed, ${fail} failed`); process.exit(fail ? 1 : 0);
})();
