// Groovy inside DERPYBase Studio's real page: python3 build.py --studio, then node test_studio.js
// Studio opens as Studio; choosing the Groovy workspace lands the kit; panels and tools arrive by the kit's rules as asks land.
let chromium; try { ({chromium} = require('playwright')); } catch (e) { ({chromium} = require('/opt/node22/lib/node_modules/playwright')); }
const path = require('path'), fs = require('fs'); const page = path.join(__dirname, 'groovy-in-studio.html');
if (!fs.existsSync(page)){ console.log('skipped: build it first with python3 build.py --studio'); process.exit(0); }
let pass = 0, fail = 0; const check = (name, ok) => { ok ? pass++ : fail++; console.log((ok ? 'ok   ' : 'FAIL ') + name); };
(async () => { const b = await chromium.launch(), p = await b.newPage({viewport: {width: 1440, height: 900}}); const errs = []; p.on('pageerror', e => errs.push(e.message));
  await p.goto('file://' + page); await p.waitForFunction(() => window.ADAPT && window.LOFT && LOFT.build);
  check('Studio opens with no music in it', await p.evaluate(() => LOFT.R.sounds.length === 0 && LOFT.build.at === 0));
  await p.getByText('Build', {exact: true}).first().click(); await p.waitForTimeout(500);
  check('the Build tab is Studio\'s own view until Groovy is chosen', await p.evaluate(() => !document.querySelector('.lf-host #lf-arrange') && ADAPT.workspace() !== 'groovy'));
  await p.click('#adtab'); await p.click('[data-adws=groovy]'); await p.waitForTimeout(1200);
  check('choosing the Groovy workspace lands the kit in one edit', await p.evaluate(() => LOFT.build.at === 1 && LOFT.R.sounds.length === 26));
  check('Browser, Arrangement and Prompts are drawn inside Studio', await p.evaluate(() => ['browser', 'arrange', 'prompts'].every(id => { const e = document.querySelector('#lf-' + id); return e && e.closest('.lf-host') && e.querySelector('.lf-panel-b').children.length; })));
  check('only Play is on the strip and the mixer is not shown yet', await p.evaluate(() => ADAPT.onStrip().join() === 'g_play' && !ADAPT.shown('mixer')));
  await p.evaluate(() => { LOFT.build.run({step: true, keep: true, fast: true}); });
  const land = async n => { await p.waitForFunction(n => LOFT.build.at >= n + 1 && (LOFT.build.hands || !LOFT.build.busy), n, {timeout: 60000}); await p.waitForTimeout(900); };
  const more = () => p.evaluate(() => document.querySelector('.pb-more').click());
  await land(1); check('prompt 1 brings the Mixer, with the reason said', await p.evaluate(() => ADAPT.shown('mixer') && /mixer/i.test(ADAPT.S.said)));
  const f = p.locator('#lf-mixer .lf-fader[data-owner="strip:kick"]'); await p.click('[data-adkdock=mixer]'); await f.scrollIntoViewIfNeeded(); const r = await f.boundingBox();
  await p.mouse.move(r.x + r.width / 2, r.y + r.height * .3); await p.mouse.down(); await p.mouse.move(r.x + r.width / 2, r.y + r.height * .3 + 30, {steps: 8}); await p.mouse.up(); await p.waitForTimeout(900);
  check('a fader pulled by hand is a row edit, and Undo comes to the strip', await p.evaluate(() => /^Kick level/.test(LOFT.history.groups[LOFT.history.head - 1].label) && ADAPT.onStrip().includes('g_undo')));
  await more(); await land(2); check('prompt 2 brings Loop and Tempo, and Undo stays', await p.evaluate(() => ['g_loop', 'g_tempo', 'g_undo'].every(t => ADAPT.onStrip().includes(t))));
  for (let n = 3; n <= 8; n++){ await more(); await land(n); }
  check('by prompt 8 the Instrument, Routing and Song charts panels have arrived', await p.evaluate(() => ['instrument', 'routing', 'insight'].every(x => ADAPT.shown(x)) && !ADAPT.shown('balls')));
  await more(); await p.waitForFunction(() => LOFT.build.at >= 10 && !LOFT.build.busy, null, {timeout: 60000}); await p.waitForTimeout(900);
  check('the bubbles ask opens the Bubbles panel, as an ask', await p.evaluate(() => ADAPT.shown('balls') && /asked/.test(ADAPT.S.said)));
  check('the song is whole: every prompt landed and the rules hold', await p.evaluate(() => LOFT.R.clips.length >= 40 && LOFT.problems(LOFT.R).length === 0));
  await p.click('#adtab').catch(() => {}); await p.evaluate(() => ADAPT.workspace('classic')); await p.waitForTimeout(700);
  check('going back to Everything out gives Studio its own view back', await p.evaluate(() => { const e = document.querySelector('.lf-host #lf-arrange'); return !e || !e.offsetParent; }));
  const q = await b.newPage({viewport: {width: 1440, height: 900}}); await q.goto('file://' + page + '?groovy'); await q.waitForFunction(() => window.LOFT && LOFT.build.at === 1, null, {timeout: 20000}).catch(() => {});
  check('a ?groovy link lands on Build with the Groovy workspace and the kit in', await q.evaluate(() => ADAPT.workspace() === 'groovy' && LOFT.R.sounds.length === 26 && !!document.querySelector('#lf-prompts [data-run=step]') && !!document.querySelector('#lf-arrange').offsetParent));
  check('Open a score is there inside Studio too, with Groovy\'s reader loaded', await q.evaluate(() => !!window.GROOVY_MXL && !!LOFT.score && !!document.querySelector('.lf-host .br-open')));
  check('no page errors', errs.length === 0); if (errs.length) console.log(errs.slice(0, 5));
  await b.close(); console.log(`\n${pass} passed, ${fail} failed`); process.exit(fail ? 1 : 0); })();
