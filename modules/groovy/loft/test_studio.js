// Groovy inside DERPYBase Studio's real page: python3 build.py --studio, then node test_studio.js
// Studio opens as Studio; choosing the Groovy workspace lands the kit; each music panel arrives when an ask's answer adds its
// row, the developer's view marks what each answer made, and tools arrive by the kit's rules.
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
  check('the developer\'s view and the Prompts are there, and no music panel: nobody has asked for one', await p.evaluate(() => ADAPT.shown('objects') && ADAPT.shown('prompts') && ['browser', 'arrange', 'mixer', 'instrument', 'routing', 'insight', 'balls'].every(x => !ADAPT.shown(x)) && document.querySelectorAll('.lf-host #lf-prompts .pb-list li').length === 18));
  check('the developer\'s view lists the kit\'s tables with their row counts', await p.evaluate(() => { const t = [...document.querySelectorAll('.ob .ob-t')].map(e => e.textContent); return t.includes('sounds26') && t.some(x => /^rules\d+$/.test(x)) && !t.some(x => /^tracks/.test(x)) && !document.querySelector('.ob-guess b'); }));
  check('only Play is on the strip', await p.evaluate(() => ADAPT.onStrip().join() === 'g_play'));
  const upTo = async n => { await p.evaluate(n => { LOFT.build.run({to: n, keep: true, fast: true}); }, n); await p.waitForFunction(n => LOFT.build.at >= n + 1 && !LOFT.build.busy, n, {timeout: 60000}); await p.waitForTimeout(900); };
  await upTo(1);
  check('ask 1 brings the Arrangement once the ask is in, as a best guess', await p.evaluate(() => ADAPT.shown('arrange') && !ADAPT.shown('mixer') && /asked for it/.test(ADAPT.S.said) && /something else in mind/.test(ADAPT.S.said) && !!document.querySelector('.lf-host #lf-arrange .ar-sheet')));
  check('the developer\'s view says what the answer made and marks the new objects', await p.evaluate(() => { const g = document.querySelector('.ob-guess').textContent; return /^My best guess for “A workstation”: the Arrange panel \(drawn from tracks, clips, patterns\), .*\+9 tracks.*Let me know if you had something else in mind\.$/.test(g) && document.querySelectorAll('.ob-chip.ob-new').length === 19 && [...document.querySelectorAll('.ob-t.ob-on')].some(e => /^clips0in Arrange$/.test(e.textContent)); }));
  await upTo(2); check('ask 2 ("Where do I mix?") brings the Mixer', await p.evaluate(() => ADAPT.shown('mixer') && /Mixer/.test(ADAPT.S.said)));
  const f = p.locator('#lf-mixer .lf-fader[data-owner="strip:kick"]'); await p.click('[data-adkdock=mixer]'); await f.scrollIntoViewIfNeeded(); const r = await f.boundingBox();
  await p.mouse.move(r.x + r.width / 2, r.y + r.height * .3); await p.mouse.down(); await p.mouse.move(r.x + r.width / 2, r.y + r.height * .3 + 30, {steps: 8}); await p.mouse.up(); await p.waitForTimeout(900);
  check('a fader pulled by hand is a row edit, and Undo comes to the strip', await p.evaluate(() => /^Kick level/.test(LOFT.history.groups[LOFT.history.head - 1].label) && ADAPT.onStrip().includes('g_undo')));
  await upTo(4); check('once there are clips (ask 4) Loop and Tempo come to the strip, and Undo stays', await p.evaluate(() => ['g_loop', 'g_tempo', 'g_undo'].every(t => ADAPT.onStrip().includes(t))));
  await upTo(12); check('by ask 12 the Instrument, Routing and Song charts panels have each been asked for and shown', await p.evaluate(() => ['instrument', 'routing', 'insight'].every(x => ADAPT.shown(x)) && !ADAPT.shown('balls') && !ADAPT.shown('browser')));
  await upTo(13); check('ask 13 ("take that one away again") takes the Routing panel away and leaves the charts', await p.evaluate(() => !ADAPT.shown('routing') && ADAPT.shown('insight') && /Routing panel taken away/.test(document.querySelector('.ob-guess').textContent)));
  await upTo(17);
  check('the bubbles ask opens the Bubbles panel and marks the tables it is drawn from, looks and all', await p.evaluate(() => ADAPT.shown('balls') && ADAPT.shown('browser') && /asked/.test(ADAPT.S.said) && [...document.querySelectorAll('.ob-t.ob-on')].some(e => /^balls8in /.test(e.textContent)) && document.querySelectorAll('.ob-chip[data-ob=balls]').length === 8));
  check('the song is whole: every ask landed and the rules hold', await p.evaluate(() => LOFT.build.at === 18 && LOFT.R.clips.length >= 30 && LOFT.problems(LOFT.R).length === 0));
  check('everything is on one screen', await p.evaluate(() => document.documentElement.scrollHeight <= innerHeight + 2));
  await p.click('.ob [data-ob=tracks]'); await p.waitForTimeout(1500);
  check('pressing a table in the developer\'s view opens its rows, where they are edited', await p.evaluate(() => ADAPT.shown('rows') && !!document.querySelector('.lf-host #lf-rows') && !!document.querySelector('.lf-host #lf-rows').offsetParent));
  await p.evaluate(() => LOFT.undo()); await p.waitForTimeout(900);
  check('Undo takes the bubbles answer back, panel and all', await p.evaluate(() => !ADAPT.shown('balls') && !LOFT.find('panels', {panel: 'balls'}))); await p.evaluate(() => LOFT.redo()); await p.waitForTimeout(600);
  await p.click('#adtab').catch(() => {}); await p.evaluate(() => ADAPT.workspace('classic')); await p.waitForTimeout(700);
  check('going back to Everything out gives Studio its own view back', await p.evaluate(() => { const e = document.querySelector('.lf-host #lf-arrange'); return !e || !e.offsetParent; }));
  const q = await b.newPage({viewport: {width: 1440, height: 900}}); await q.goto('file://' + page + '?groovy'); await q.waitForFunction(() => window.LOFT && LOFT.build.at === 1, null, {timeout: 20000}).catch(() => {});
  check('a ?groovy link lands on Build with the Groovy workspace and the kit in', await q.evaluate(() => ADAPT.workspace() === 'groovy' && LOFT.R.sounds.length === 26 && !!document.querySelector('#lf-prompts [data-run=all]') && !!document.querySelector('.ob').offsetParent));
  await q.evaluate(() => { LOFT.build.run({keep: true, fast: true}); }); await q.waitForFunction(() => LOFT.build.at === 18 && !LOFT.build.busy, null, {timeout: 60000}); await q.waitForTimeout(900);
  check('Open a score is there inside Studio once the browser has been asked for, with Groovy\'s reader loaded', await q.evaluate(() => !!window.GROOVY_MXL && !!LOFT.score && !!document.querySelector('.lf-host .br-open')));
  check('no page errors', errs.length === 0); if (errs.length) console.log(errs.slice(0, 5));
  await b.close(); console.log(`\n${pass} passed, ${fail} failed`); process.exit(fail ? 1 : 0); })();
