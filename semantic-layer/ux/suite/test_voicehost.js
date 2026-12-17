// VOX-01..VOX-08: the suite as the voice kit's host (voicehost.js, ../voice). What is said runs the suite object whose
// label it names (a menu item, a fitting view, a dataset, a field), and the reply says what ran; nothing matching
// is said plainly and changes nothing. LB on a controller goes to the voice kit (pad.js hands it VOICE.padButton).
// Called from test_suite.js; also runs alone: node test_voicehost.js
const path = require('path');
module.exports = async function (p0, ok) {
  const p = await p0.context().browser().newContext().then(c => c.newPage()), errs = []; p.on('pageerror', e => errs.push(e.message));
  await p.goto('file://' + path.join(__dirname, 'suite.html') + '?ds=world'); await p.waitForTimeout(900);
  ok(await p.evaluate(() => !!(window.VOICE && window.SUITE_VOICE && document.querySelector('[class*="vx"], [id*="voice"], [class*="voice"]'))), 'VOX-01 the suite loads the voice kit and its host');
  const st = () => p.evaluate(() => ({ viz: SUITE_APP.st.viz, ds: SUITE_APP.st.ds, tab: (document.querySelector('.tab.on, [aria-selected="true"]') || {}).textContent }));
  const fits = await p.evaluate(() => SUITE.fits(SUITE_APP.st.ds).map(v => v.title));
  const view = fits.find(t => t.split(' ').length <= 2 && t !== 'Bar') || fits[1];
  const r1 = await p.evaluate(t => SUITE_VOICE.hear('show me the ' + t), view); await p.waitForTimeout(300);
  ok(r1.ok && r1.kind === 'view' && (await p.evaluate(t => SUITE.fits(SUITE_APP.st.ds).find(v => v.title === t).id === SUITE_APP.st.viz, view)), 'VOX-02 saying a view by name shows it: ' + view, r1);
  const r2 = await p.evaluate(() => SUITE_VOICE.hear('undo')); await p.waitForTimeout(200);
  ok(r2.ok && r2.label === 'Undo', 'VOX-03 saying a menu item runs it: Undo');
  const r3 = await p.evaluate(() => SUITE_VOICE.hear('reset')); ok(r3.ok && /Plain look/.test(r3.say), 'VOX-04 a menu of one item answers to its own name: Reset runs Plain look and layout', r3);
  const before = await st(); const r4 = await p.evaluate(() => SUITE_VOICE.hear('make it purple and spicy')); await p.waitForTimeout(200);
  ok(!r4.ok && /Nothing in the suite matches/.test(r4.say) && JSON.stringify(await st()) === JSON.stringify(before), 'VOX-05 nothing matching is said plainly and changes nothing', r4.say);
  const said = await p.evaluate(async () => { VOICE.say('every fitting view'); await new Promise(r => setTimeout(r, 1600)); return VOICE.log.slice(-1)[0]; });
  ok(said && /Every fitting view/.test(said.text || ''), 'VOX-06 a spoken ask goes through the voice kit, the host answers, and the stand-in stays quiet', said);
  const r5 = await p.evaluate(() => SUITE_VOICE.hear('open the tree of life')); await p.waitForTimeout(500);
  ok(r5.ok && r5.kind === 'dataset' && (await st()).ds !== 'world', 'VOX-07 saying a dataset opens it', r5);
  ok(errs.length === 0, 'VOX-08 no page errors with the voice kit in' + (errs.length ? ': ' + errs.slice(0, 3).join(' | ') : ''));
  await p.context().close();
};
if (require.main === module) (async () => {
  const { chromium } = require('playwright'); let fails = 0;
  const ok = (c, m, d) => { console.log((c ? 'PASS ' : 'FAIL ') + m + (c || d === undefined ? '' : ' ' + JSON.stringify(d).slice(0, 300))); if (!c) fails++; };
  const b = await chromium.launch(), p = await (await b.newContext()).newPage();
  await module.exports(p, ok); await b.close(); console.log(fails ? fails + ' FAILED' : 'ALL PASS'); process.exit(fails);
})();
