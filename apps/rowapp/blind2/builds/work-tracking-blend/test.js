// Playwright checks for Trackline: screens, workflow rules, the four guarantees, time travel, persistence.
// Run: node test.js   (rebuilds out/app.html first)
const { chromium } = require('playwright');
const path = require('path');
const { execFileSync } = require('child_process');
execFileSync('python3', [path.join(__dirname, 'pack', 'make_sample.py')], { stdio: 'inherit' });
execFileSync('python3', [path.join(__dirname, 'build.py')], { stdio: 'inherit' });
const URL = 'file://' + path.join(__dirname, 'out', 'app.html');
let pass = 0, fail = 0;
const ok = (c, m) => { if (c) { pass++; console.log('  ok   ' + m) } else { fail++; console.log('  FAIL ' + m) } };

(async () => {
  const browser = await chromium.launch();
  const ctx = await browser.newContext({ viewport: { width: 1440, height: 950 } });
  const page = await ctx.newPage();
  const errors = [];
  page.on('pageerror', e => errors.push(e.message));
  page.on('console', m => { if (m.type() === 'error') errors.push(m.text()) });
  await page.goto(URL);
  const st = (id, a) => page.evaluate(([id, a]) => (window.rowappState().ents[id] || {})[a], [id, a]);
  const meta = (id, a) => page.evaluate(([id, a]) => { const m = window.rowappState().ents[id]._meta[a]; return m && { source: m.source, origin: m.origin, approval: m.approval, learned_at: m.learned_at } }, [id, a]);
  const me = async p => { await page.selectOption('#me', p); };
  const go = v => page.click(`nav button[data-v=${v}]`);
  const open = async id => { await go('backlog'); await page.click('[data-rv=all]'); await page.click(`#itable tr[data-i="${id}"]`); await page.waitForSelector('#ws.open'); };
  const close = () => page.click('[data-a=close]');
  const verdict = () => page.textContent('#verdict');
  const holdCount = async () => Number(await page.textContent('nav button[data-v=holds] .cnt'));

  console.log('Screens');
  ok((await page.title()) === 'Trackline', 'title comes from app.csv');
  ok((await page.textContent('main h1')) === 'TWR Sprint 23', 'board shows the active sprint');
  ok(await page.locator('.board .col').count() === 4, 'board has four workflow columns');
  for (const v of ['backlog', 'sprints', 'holds', 'signoff', 'audit', 'rules', 'board']) {
    await go(v); ok((await page.locator('main h1').count()) === 1, `view ${v} renders`);
  }
  const py = require('./out/computed.json');
  const diffs = await page.evaluate(py => { const S = window.rowappState(); const out = []; let n = 0;
    for (const [id, f] of Object.entries(py)) for (const [k, v] of Object.entries(f)) { n++; const b = S.ents[id] && S.ents[id][k];
      const same = (typeof v === 'number' || typeof b === 'number') ? Math.abs(Number(v) - Number(b)) < 1e-6 : String(v) === String(b);
      if (!same) out.push(id + '.' + k + ' py=' + v + ' js=' + b) } return { n, out } }, py);
  ok(diffs.out.length === 0 && diffs.n > 200, `browser and Python agree on all ${diffs.n} computed values ` + diffs.out.slice(0, 4).join('; '));
  ok(await holdCount() === 8, 'eight build-time holds are listed');

  console.log('Saved views and search');
  await go('backlog');
  const all = await page.locator('#itable tbody tr').count();
  ok(all === 28, 'all 28 stored issues listed (three imported bugs are held, not stored): ' + all);
  await page.click('[data-rv=bugs]');
  ok(await page.locator('#itable tbody tr').count() === 4, 'saved view "Open bugs" (views.csv filter)');
  await page.click('[data-rv=all]');
  await page.fill('#q', 'invoice');
  ok(await page.locator('#itable tbody tr').count() >= 5, 'search narrows the list');
  await page.fill('#q', '');

  console.log('Workflow rules (rules.csv)');
  await me('person:mei');
  await open('issue:TWR-119');
  await page.click('[data-move="In Progress"]');
  ok((await verdict()).includes('estimate a story'), 'an unestimated story cannot start (guard message shown)');
  ok(await st('issue:TWR-119', 'status') === 'To Do', 'held change did not reach the store');
  await page.fill('#f_points', '5');
  await page.click('[data-a=save]');
  await page.click('[data-move="In Progress"]');
  ok(await st('issue:TWR-119', 'status') === 'In Progress' && await st('issue:TWR-119', 'assignee') === 'person:mei', 'after estimating, it starts and is assigned to the actor');
  await page.click('[data-move="In Review"]');
  ok((await verdict()).includes('reviewer who is not the assignee'), 'review needs a reviewer other than the assignee');
  await page.selectOption('#f_reviewer', 'person:priya');
  await page.click('[data-a=save]');
  await page.click('[data-move="In Review"]');
  ok(await st('issue:TWR-119', 'status') === 'In Review', 'moved to review');
  await page.click('[data-move="Done"]');
  ok(await st('issue:TWR-119', 'status') === 'Done', 'done after review');
  await page.click('[data-a=signoff]');
  ok((await verdict()).includes('only a product owner'), 'an engineer cannot sign off');
  await close();
  await open('issue:TWR-141');
  await page.fill('#f_points', '20');
  await page.click('[data-a=save]');
  ok((await verdict()).includes('maximum estimate'), 'estimate over app.csv max_points is held');
  await close();

  console.log('Create issue');
  await go('backlog');
  await page.fill('#n_name', 'Offline banner flickers on reconnect');
  await page.selectOption('#n_type', 'Bug');
  await page.selectOption('#n_pri', 'High');
  await page.selectOption('#n_comp', 'Mobile app');
  await page.fill('#n_pts', '2');
  await page.selectOption('#n_sprint', 'sprint:s23');
  await page.click('#create');
  await page.waitForSelector('#ws.open');
  ok(await st('issue:TWR-155', 'name') === 'Offline banner flickers on reconnect' && await st('issue:TWR-155', 'sprint') === 'sprint:s23', 'new issue TWR-155 created in sprint 23');
  const m1 = await meta('issue:TWR-155', 'priority');
  ok(m1.source === 'Mei Tanaka (web)' && m1.origin === 'supplied' && m1.approval === 'approved' && /Z$/.test(m1.learned_at), 'G3: value records person, origin, approval and when it was learned');
  await close();

  console.log('G1: conflicting sources are held for a person');
  await me('person:rosa');
  await open('issue:TWR-117');
  const before = await st('issue:TWR-117', 'priority');
  // an automation changes the priority after Rosa opened the issue (it saw the old value, so it is stored)
  await page.evaluate(() => window.trackline.core.commit([{ entity: 'issue:TWR-117', attr: 'priority', value: 'Low', base: 'Medium' }], { source: 'Git sync', origin: 'observed' }));
  await page.selectOption('#f_priority', 'High');
  await page.click('[data-a=save]');
  ok((await verdict()).includes('HOLD-CONFLICT') && (await verdict()).includes('Git sync'), 'Rosa saving over a value she never saw is held as a conflict, naming the other source');
  ok(await st('issue:TWR-117', 'priority') === 'Low' && before === 'Medium', 'neither silently wins: stored value is unchanged by the late save');
  await close();
  const r2 = await page.evaluate(() => window.trackline.core.commit([{ entity: 'issue:TWR-115', attr: 'status', value: 'Done' }], { source: 'Git sync', origin: 'observed' }));
  ok(r2.held.some(h => h.code === 'HOLD-CONFLICT'), 'an import contradicting a person (no base) is held too');
  await page.evaluate(() => window.trackline.refresh());
  await go('holds');
  await page.click('[data-hf=HOLD-CONFLICT]');
  const conflicts = await page.locator('#holdlist [data-hold=HOLD-CONFLICT]').count();
  ok(conflicts === 4, 'conflicts screen lists the 2 seeded and 2 new conflicts: ' + conflicts);
  const c116 = page.locator('#holdlist .card', { hasText: 'TWR-116' });
  await c116.locator('[data-res]').click();
  ok(await st('issue:TWR-116', 'priority') === 'Highest', 'a person accepts the helpdesk priority; it is stored');
  ok((await meta('issue:TWR-116', 'priority')).source === 'Rosa Lindqvist (web)', 'the resolved value records who resolved it');
  const c113 = page.locator('#holdlist .card', { hasText: 'TWR-113' });
  await c113.locator('[data-dis]').click();
  ok(await st('issue:TWR-113', 'status') === 'In Review', 'dismissing keeps the stored value');
  ok((await page.textContent('main')).includes('dismissed'), 'resolutions are listed with their outcome');

  console.log('G2: values outside a declared list are held with a reason');
  await page.click('[data-hf=""]');
  const p152 = page.locator('#holdlist .card', { hasText: "'P1'" });
  ok((await p152.textContent()).includes('outside the declared domain'), 'imported priority P1 is held with its reason');
  ok(await st('issue:TWR-152', 'name') === undefined, 'the whole imported bug waits; nothing of it is stored');
  await p152.locator('select').selectOption('Highest');
  await p152.locator('[data-res]').click();
  ok(await st('issue:TWR-152', 'priority') === 'Highest' && await st('issue:TWR-152', 'name') === 'Payment link expired too early', 'choosing a valid value admits the held import as one unit');
  ok((await meta('issue:TWR-152', 'name')).source === 'Rosa Lindqvist (web)', 'released rows carry who released them');
  const r3 = await page.evaluate(() => window.trackline.core.commit([{ entity: 'issue:TWR-114', attr: 'component', value: 'Payments' }], { source: 'Rosa Lindqvist (web)', me: 'person:rosa' }));
  ok(r3.held[0].code === 'HOLD-UNKNOWN-CODE', 'a page change with an unknown component is held too');
  const r4 = await page.evaluate(() => window.trackline.core.commit([{ entity: 'issue:TWR-114', attr: 'severity', value: 'S1' }], { source: 'x' }));
  ok(r4.refused.length === 1, 'an attribute missing from the dictionary is refused');

  console.log('G3: provenance on every value');
  const prov = await page.evaluate(() => window.trackline.core.stateAt(null).ents);
  const missing = Object.values(prov).flatMap(e => Object.values(e._meta)).filter(m => !m.source || !m.origin || !m.learned_at).length;
  ok(missing === 0, 'every current value has source, origin and learned time');
  const bot = await meta('issue:TWR-142', 'component');
  ok(bot.source === 'triage-bot' && bot.origin === 'inferred' && bot.approval === 'proposed', 'automation suggestions are stored as proposed');
  await open('issue:TWR-142');
  await page.click('[data-accept=component]');
  ok((await meta('issue:TWR-142', 'component')).approval === 'approved', 'a person accepting it re-states it as supplied and approved');
  ok((await page.textContent('.hist')).includes('triage-bot'), 'history keeps the bot suggestion with its source');
  await close();

  console.log('G4: sign-off and time travel');
  await go('signoff');
  ok((await page.textContent('#sotable')).includes('Changed'), 'sign-off screen flags TWR-111 as changed after sign-off');
  await open('issue:TWR-111');
  const sig = await page.textContent('#signedtbl');
  ok(sig.includes('points') && sig.includes('3') && sig.includes('5') && sig.includes('Jonah'), 'signed value (3) shown beside current (5) with who changed it');
  await page.click('[data-a=signoff]');
  ok(!(await page.locator('#signedtbl').count()), 'signing again clears the list');
  await close();
  await page.evaluate(() => window.trackline.setTime('2026-12-03T00:00Z'));
  ok(await st('issue:TWR-111', 'points') === '3', 'as of 3 Dec, TWR-111 still had 3 points');
  ok(await st('issue:TWR-113', 'status') === 'In Review' && await st('issue:TWR-152', 'name') === undefined, 'as of 3 Dec, later imports are not visible');
  ok((await page.textContent('#banner')).includes('2026-12-03'), 'banner says which moment is shown');
  await page.evaluate(() => window.trackline.setTime('2026-11-15T12:00Z'));
  await go('board');
  ok((await page.textContent('main h1')) === 'TWR Sprint 22', 'as of 15 Nov the board shows sprint 22');
  await go('holds');
  ok((await page.textContent('main')).includes('Nothing held'), 'no holds existed yet on 15 Nov');
  await page.click('#live');
  ok((await page.textContent('#asofLabel')) === 'Live', 'back to live');

  console.log('Sprints');
  await go('sprints');
  await page.click('[data-s="sprint:s24"][data-smove=Active]');
  ok((await page.textContent('#toast')).includes('only one sprint can be active'), 'a second active sprint is held');
  await page.click('[data-s="sprint:s23"][data-smove=Closed]');
  ok((await page.textContent('#toast')).includes('move or finish every open issue'), 'a sprint with open issues cannot close');

  console.log('Persistence: page changes replay through the gate on reload');
  await page.reload();
  ok(await st('issue:TWR-119', 'status') === 'Done' && await st('issue:TWR-152', 'priority') === 'Highest', 'changes and resolutions survive a reload');
  ok(await st('issue:TWR-113', 'status') === 'In Review' && await st('issue:TWR-117', 'priority') === 'Low', 'conflict outcomes survive a reload');
  await page.evaluate(() => window.trackline.refresh());
  ok(Number(await page.textContent('nav button[data-v=holds] .cnt')) === await page.evaluate(() => window.trackline.core.holdsAt(null).filter(h => !h.reason.startsWith('waits')).length), 'hold count is consistent after replay');

  ok(errors.length === 0, 'no page errors' + (errors.length ? ': ' + errors.join(' | ') : ''));
  await browser.close();
  console.log(`\n${pass} passed, ${fail} failed`);
  process.exit(fail ? 1 : 0);
})().catch(e => { console.error(e); process.exit(1) });
