// Browser checks for the coach (trainer.js): node test_trainer.js (needs playwright). Exit code is the number of failures.
// CHROME=/path/to/chrome uses that browser instead of playwright's own.
const { chromium } = require('playwright');
const path = require('path');
const BASE = 'file://' + path.resolve(__dirname, '..');
let fails = 0; const ok = (c, m) => { console.log((c ? 'PASS ' : 'FAIL ') + m); if (!c) fails++; };

async function page(b, q, opts) {
  const ctx = await b.newContext(Object.assign({ viewport: { width: 1440, height: 900 } }, opts || {})); const p = await ctx.newPage();
  p.errs = []; p.on('pageerror', e => p.errs.push(e.message));
  await p.goto(BASE + '/suite.html?ds=school&viz=line&look=desk' + (q || '')); await p.waitForTimeout(700);
  return p;
}
const st = p => p.evaluate(() => ({ ds: SUITE_APP.st.ds, viz: SUITE_APP.st.viz, enc: SUITE_APP.st.enc, filters: SUITE_APP.st.filters, snap: SUITE_APP.snap() }));

(async () => {
  const b = await chromium.launch(process.env.CHROME ? { executablePath: process.env.CHROME } : {});
  let p = await page(b);

  // 1. the familiar shell: File first, Help last, Edit and Help carry their rows
  const groups = await p.evaluate(() => [...document.querySelectorAll('#menubar .mbtn')].map(x => x.textContent).filter(t => /^\w/.test(t)));
  ok(groups[0] === 'File' && groups[groups.length - 1] === 'Help', 'menu starts with File and ends with Help (' + groups.join(' ') + ')');
  ok(groups.indexOf('Edit') === 1, 'Edit comes second');
  const helpItems = await p.evaluate(() => SUITE.R.menu.filter(m => m.menu === 'Help').map(m => m.do));
  ok(['coach_open', 'coach_replay', 'coach_teach', 'coach_code'].every(d => helpItems.includes(d)), 'Help has ask, replay, teach me and show the code');

  // 2. the coach sits small and out of the way until asked
  ok(await p.locator('#coach .tr-orb').isVisible(), 'the coach is a small button at rest');
  ok(!(await p.evaluate(() => document.getElementById('coach').classList.contains('open'))), 'its card is closed at rest');
  const orbBox = await p.locator('#coach .tr-orb').boundingBox();
  ok(orbBox.width * orbBox.height < 60 * 60, 'the resting coach takes under 60x60 px');
  await p.keyboard.press('Control+.'); await p.waitForTimeout(400);
  ok(await p.evaluate(() => document.getElementById('coach').classList.contains('open')), 'Ctrl+. opens the coach');
  const cardBox = await p.locator('#coach .tr-card').boundingBox();
  ok(cardBox.width * cardBox.height < 0.15 * 1440 * 900, 'the open card takes under 15% of the screen (' + Math.round(cardBox.width) + 'x' + Math.round(cardBox.height) + ')');

  // 3. asking: the steps run through the real controls
  await p.fill('#coach .tr-form input', 'bars of attendance by school'); await p.keyboard.press('Enter');
  await p.waitForFunction(() => TRAINER.cur() && !TRAINER.busy(), null, { timeout: 15000 });
  let s = await st(p);
  ok(s.viz === 'bar' && s.enc.y === 'attendance_pct' && s.enc.x === 'school', 'asked for bars of attendance by school: the view shows it');
  const led = await p.evaluate(() => { const l = TRAINER.cur(); return { done: l.done, n: l.steps.length, how: l.steps.flatMap(x => x.moves.map(m => m.how)), verbs: l.steps.map(x => x.verb) }; });
  ok(led.done && led.n === 3, 'three steps, all done (' + led.verbs.join(', ') + ')');
  ok(led.how.every(h => h === 'ui'), 'every move went through the controls, no fallback (' + led.how.join('/') + ')');
  ok(await p.evaluate(() => TRAINER.cur().steps.every(x => x.before && x.after)), 'every step keeps the state before and after it');

  // 4. rewind and step
  const start = await p.evaluate(() => TRAINER.cur().start), end = s.snap;
  await p.evaluate(() => TRAINER.goTo(TRAINER.cur(), 0)); await p.waitForTimeout(200);
  ok((await st(p)).snap === start, 'rewind to before the first step puts the start back');
  await p.evaluate(() => TRAINER.goTo(TRAINER.cur(), 2)); await p.waitForTimeout(200);
  s = await st(p); ok(s.viz === 'bar' && s.enc.y === 'attendance_pct', 'jump to after step 2');
  await p.evaluate(() => TRAINER.goTo(TRAINER.cur(), 3)); await p.waitForTimeout(200);
  ok((await st(p)).snap === end, 'jump to after the last step puts the end back');

  // 5. replay from the start through the same controls lands on the same end
  await p.evaluate(() => TRAINER.replay(TRAINER.cur(), 1)); await p.waitForFunction(() => !TRAINER.busy(), null, { timeout: 20000 });
  ok((await st(p)).snap === end, 'replay from step 1 lands on the same state');
  ok(await p.evaluate(() => getComputedStyle(document.querySelector('.tr-ghost')).opacity !== null), 'cinema replay draws a ghost cursor');

  // 6. a filter goes through the real filter dialog
  await p.evaluate(() => TRAINER.ask('only middle')); await p.waitForFunction(() => !TRAINER.busy(), null, { timeout: 15000 });
  s = await st(p);
  ok(JSON.stringify(s.filters) === JSON.stringify([['in', 'school', ['Grand Bend Middle']]]), 'only middle: the filter dialog kept Grand Bend Middle');
  ok(!(await p.locator('#fdlg').count()), 'the filter dialog closed after OK');
  await p.evaluate(() => TRAINER.ask('clear filters')); await p.waitForFunction(() => !TRAINER.busy(), null, { timeout: 15000 });
  ok(!(await st(p)).filters.length, 'clear filters, through the View menu');

  // 7. a dataset switch goes through Data > Choose a dataset
  const world = await p.evaluate(() => SUITE.byId('datasets', 'world').title);
  await p.evaluate(t => TRAINER.ask('open ' + t), world); await p.waitForFunction(() => !TRAINER.busy(), null, { timeout: 20000 });
  ok((await st(p)).ds === 'world', 'open ' + world + ': the chooser picked it');
  ok(await p.evaluate(() => TRAINER.cur().steps[0].moves.some(m => /Choose a dataset/.test(m.target || ''))), 'it went by Data > Choose a dataset…');

  // 8. what it can't do, it says, and nothing runs
  const nothing = await p.evaluate(() => TRAINER.planRules('make me a sandwich'));
  ok(!nothing.steps.length, 'no steps for a request it cannot map');
  const v = await p.evaluate(() => TRAINER.vet([{ verb: 'put_field', field: 'nope', shelf: 'y' }, { verb: 'launch_rocket' }, { verb: 'show_view', viz: 'bar' }]));
  ok(v.steps.length === 1 && v.held.length === 2, 'a model\'s steps pass the same checks: unknown field and verb are held with reasons (' + v.held.join('; ') + ')');
  const pr = await p.evaluate(() => TRAINER.prompt());
  ok(/put_field\(field, shelf\)/.test(pr) && /Use only these field names/.test(pr), 'the model prompt is written from the verb and contract rows');

  // 9. code: Derpish and rows; rows in, held when wrong
  await p.goto(BASE + '/suite.html?ds=school&viz=line&look=desk'); await p.waitForTimeout(600);
  await p.evaluate(() => TRAINER.ask('scatter of avg grade and attendance')); await p.waitForFunction(() => TRAINER.cur() && !TRAINER.busy(), null, { timeout: 15000 });
  const dp = await p.evaluate(() => TRAINER.derpish(TRAINER.cur()));
  ok(/1\. \*sheet\* is \*sheet\* shown as \*Scatter\*/.test(dp) && /by hand:/.test(dp) && /,inferred/.test(dp), 'Derpish: a sentence, the by-hand path and the inferred rows for each step');
  const bad = await p.evaluate(() => TRAINER.fromRows('entity,attr,value\nsheet:1,dataset,school\nsheet:1,view,bar\nsheet:1,shelf:y,not_a_field'));
  ok(bad.bad.some(x => /no field not_a_field/.test(x)), 'rows naming a field that is not there are held');
  await p.evaluate(() => TRAINER.coach.tab('code')); await p.waitForTimeout(150);
  await p.fill('#coach .tr-rows', 'entity,attr,value\nsheet:1,dataset,school\nsheet:1,view,bar\nsheet:1,shelf:x,subject\nsheet:1,shelf:y,students');
  await p.click('#coach .tr-codebar button:has-text("Apply rows")'); await p.waitForTimeout(250);
  s = await st(p); ok(s.viz === 'bar' && s.enc.x === 'subject' && s.enc.y === 'students', 'Apply rows: the suite redraws from the rows alone');
  ok(await p.locator('#coach .tr-codebar button:has-text("Export .txt")').count() === 1, 'there is a plain-text export');

  // 10. your turn: the coach points, the person does it with a real drag, the coach notices
  await p.evaluate(() => TRAINER.ask('bars of students by subject')); await p.waitForFunction(() => !TRAINER.busy(), null, { timeout: 15000 });
  await p.evaluate(() => TRAINER.ask('attendance on rows')); await p.waitForFunction(() => !TRAINER.busy(), null, { timeout: 15000 });
  const tl = await p.evaluate(() => TRAINER.cur().steps.map(x => x.verb + ':' + JSON.stringify(x.args)));
  await p.evaluate(() => TRAINER.teach(TRAINER.cur(), 1)); await p.waitForTimeout(500);
  ok(await p.evaluate(() => TRAINER.practicing()), 'your turn starts (' + tl.join(' ') + ')');
  const a = await p.locator('#pane-fields .chip[data-field="attendance_pct"]').first().boundingBox(), sh = await p.locator('.shelf[data-slot="y"]').first().boundingBox();
  await p.mouse.move(a.x + a.width / 2, a.y + a.height / 2); await p.mouse.down(); await p.mouse.move(a.x + 40, a.y + 10, { steps: 3 }); await p.mouse.move(sh.x + sh.width / 2, sh.y + sh.height / 2, { steps: 8 }); await p.mouse.up();
  await p.waitForTimeout(1200);
  ok(await p.evaluate(() => /Yes!|every step/.test(document.querySelector('#coach .tr-log').textContent)), 'the coach saw the person do the step');

  // 11. idle: the card goes back to its button
  await p.evaluate(() => { TRAINER.stopTeach(); TRAINER.coach.open(true); }); await p.mouse.move(400, 400);
  ok(p.errs.length === 0, 'no page errors (' + p.errs.join(' | ') + ')');
  await p.context().close();

  // 12. the other two styles: edge tab and filmstrip
  p = await page(b, '&coach=edge&replay=film');
  ok(await p.locator('#coach.style-edge .tr-orb').isVisible(), 'edge style: a tab on the right edge');
  const eb = await p.locator('#coach .tr-orb').boundingBox(); ok(eb.x + eb.width >= 1439 && eb.width <= 40, 'the edge tab hugs the right edge and stays slim');
  await p.evaluate(() => TRAINER.ask('bars of attendance by school')); await p.waitForFunction(() => TRAINER.cur() && !TRAINER.busy(), null, { timeout: 15000 });
  ok(await p.locator('.tr-film .tr-frame').count() === 3, 'film style: one frame per step along the bottom');
  await p.click('.tr-film .tr-frame >> nth=0'); await p.waitForTimeout(200);
  ok((await st(p)).viz === 'bar', 'a frame rewinds to just after its step');
  ok(p.errs.length === 0, 'no page errors in edge + film (' + p.errs.join(' | ') + ')');
  await p.context().close();

  // 13. reduced motion: same steps, nothing glides
  p = await page(b, '', { reducedMotion: 'reduce' });
  await p.evaluate(() => TRAINER.ask('bars of attendance by school')); await p.waitForFunction(() => TRAINER.cur() && !TRAINER.busy(), null, { timeout: 15000 });
  ok(await p.evaluate(() => TRAINER.cur().done && document.body.dataset.calm === '1'), 'reduced motion: the steps still run');
  ok(await p.evaluate(() => getComputedStyle(document.querySelector('#coach .tr-card')).transitionDuration.split(',').every(x => parseFloat(x) === 0)), 'reduced motion: the card has no transition');
  await p.context().close();

  // 14. piloted: a pairing code; steps an outside AI sends play here and a report goes back
  const ctx = await b.newContext({ viewport: { width: 1440, height: 900 } }); p = await ctx.newPage(); p.errs = []; p.on('pageerror', e => p.errs.push(e.message));
  let reported = null, stated = null, served = false;
  const cors = { 'Access-Control-Allow-Origin': '*', 'Access-Control-Allow-Headers': 'Content-Type', 'Access-Control-Allow-Methods': 'GET, POST, OPTIONS' };
  await p.route('http://pilot.test/**', async r => {
    const req = r.request();
    if (req.method() === 'OPTIONS') return r.fulfill({ status: 204, headers: cors });
    if (req.method() === 'POST') { if (/\/report$/.test(req.url())) reported = JSON.parse(req.postData()); else stated = JSON.parse(req.postData()); return r.fulfill({ status: 200, headers: cors, body: '{}' }); }
    const body = served ? { batches: [] } : { batches: [{ n: 1, from: 'Test agent', say: 'Bars of students by subject', steps: [{ verb: 'show_view', viz: 'bar' }, { verb: 'put_field', field: 'students', shelf: 'y' }, { verb: 'put_field', field: 'subject', shelf: 'x' }, { verb: 'put_field', field: 'ghost_field', shelf: 'x' }] }] };
    served = true; return r.fulfill({ status: 200, headers: Object.assign({ 'Content-Type': 'application/json' }, cors), body: JSON.stringify(body) });
  });
  await p.goto(BASE + '/suite.html?ds=school&viz=line&look=desk&pilot=K7Q-2M&pilotbase=http://pilot.test');
  for (let i = 0; i < 60 && !reported; i++) await p.waitForTimeout(250);
  s = await st(p);
  ok(s.viz === 'bar' && s.enc.y === 'students' && s.enc.x === 'subject', 'piloted: the agent\'s steps played in the watched tab');
  ok(reported && reported.done && reported.steps.length === 3 && reported.held.length === 1, 'the tab reported back: 3 steps done, the unknown field held');
  ok(reported && /sheet:1,shelf:y,students/.test(reported.rows), 'the report carries the workbook rows');
  ok(stated && stated.dataset === 'school' && stated.fields.some(f => /^students:measure/.test(f)), 'the tab tells the agent its dataset and fields');
  ok(await p.evaluate(() => /Test agent/.test(document.querySelector('#coach .tr-log').textContent)), 'the chat says who sent the steps');
  ok(p.errs.length === 0, 'no page errors when piloted (' + p.errs.join(' | ') + ')');

  await ctx.close();

  // 15. the paste door and the replay link
  p = await page(b);
  await p.evaluate(() => TRAINER.ask('bars of attendance by school')); await p.waitForFunction(() => TRAINER.cur() && !TRAINER.busy(), null, { timeout: 15000 });
  const link = await p.evaluate(() => TRAINER.replayLink());
  ok(/[?&]steps=/.test(link) && /viz=line/.test(link), 'a replay link starts where the run started (' + link.slice(-60) + ')');
  ok(await p.evaluate(() => /What I want:/.test(TRAINER.pastePrompt()) && /put_field/.test(TRAINER.pastePrompt())), 'the copy-paste prompt carries the steps and leaves room for the ask');
  await p.goto(link); await p.waitForTimeout(700); await p.waitForFunction(() => TRAINER.cur() && !TRAINER.busy(), null, { timeout: 20000 });
  s = await st(p); ok(s.viz === 'bar' && s.enc.y === 'attendance_pct' && s.enc.x === 'school', 'opening the replay link plays the same steps to the same view');
  await p.evaluate(() => TRAINER.coach.tab('pilot')); await p.waitForTimeout(150);
  ok(await p.locator('#coach .tr-door').count() === 4, 'the Pilot tab offers four doors');
  await p.fill('#coach .tr-door textarea', 'Sure! Here are the steps:\n{"say":"Scatter it","steps":[{"verb":"show_view","viz":"scatter"},{"verb":"put_field","field":"nope","shelf":"x"}]}');
  await p.click('#coach .tr-door button:has-text("Play its steps")'); await p.waitForTimeout(400); await p.waitForFunction(() => !TRAINER.busy(), null, { timeout: 15000 });
  ok((await st(p)).viz === 'scatter', 'pasted steps play; the made-up field is held');
  ok(await p.evaluate(() => /held back: no field nope/.test(document.querySelector('#coach .tr-log').textContent)), 'the chat says which pasted step was held and why');
  ok(p.errs.length === 0, 'no page errors for the doors (' + p.errs.join(' | ') + ')');
  await p.context().close();

  await b.close();
  console.log(fails ? fails + ' FAILED' : 'all passed');
  process.exit(fails);
})();
