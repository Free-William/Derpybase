// Playwright checks for Larkspur Sales: the four guarantees, the sales flows, time travel and persistence.
// Run from this folder:  node test.js   (it rebuilds out/app.html first; needs no network and no install of Playwright).
const { chromium } = require('playwright');
const path = require('path');
const { execFileSync } = require('child_process');

const HERE = __dirname;
execFileSync('python3', [path.join(HERE, 'pack', 'make_sample.py')], { stdio: 'inherit' });
execFileSync('python3', [path.join(HERE, 'build.py')], { stdio: 'inherit' });
const URL = 'file://' + path.join(HERE, 'out', 'app.html');

let pass = 0, fail = 0;
const ok = (c, m) => { if (c) { pass++; console.log('  ok   ' + m); } else { fail++; console.log('  FAIL ' + m); } };
const sleep = ms => new Promise(r => setTimeout(r, ms));

(async () => {
  const browser = await chromium.launch();
  const ctx = await browser.newContext({ viewport: { width: 1440, height: 950 } });
  const page = await ctx.newPage();
  const errors = [];
  page.on('pageerror', e => errors.push(e.message));
  page.on('console', m => { if (m.type() === 'error') errors.push(m.text()); });
  await page.goto(URL);

  const nav = v => page.click(`nav button[data-v=${v}]`);
  const text = () => page.textContent('main');
  const navCount = v => page.textContent(`nav button[data-v=${v}] .cnt`).then(t => Number(t)).catch(() => -1);
  const openRecord = async (id) => {
    const kind = id.startsWith('account:') ? 'accounts' : 'opps';
    await nav(kind);
    await page.click(`tr[data-open="${id}"]`);
    await page.waitForSelector('main h1');
  };
  const field = (id) => page.evaluate(([id, f]) => {
    const e = window.crm.state().ents[id]; return e ? e[f] ?? '' : undefined;
  }, [id, field.name]);
  const get = (id, f) => page.evaluate(([id, f]) => { const e = window.crm.state().ents[id]; return e ? (e[f] ?? '') : undefined; }, [id, f]);
  const current = (id, f) => page.evaluate(([id, f]) => window.crm.data.store.filter(r => r.entity === id && r.attr === f && !r.superseded_at).map(r => r.value)[0], [id, f]);
  const setMe = p => page.selectOption('#me', p);
  const timeIndexOf = t => page.evaluate(t => window.crm.times().indexOf(t), t);
  const moveClock = async (t) => {
    const idx = await timeIndexOf(t);
    await page.evaluate(i => { const el = document.getElementById('asof'); el.value = i; el.dispatchEvent(new Event('input')); }, idx);
  };
  const liveClock = () => page.click('#live');

  console.log('Start-up and navigation');
  ok((await page.title()) === 'Larkspur Sales', 'page title comes from app.csv');
  ok((await text()).includes('Open pipeline') && (await text()).includes('Restated after sign-off'), 'home KPIs render');
  for (const v of ['accounts', 'opps', 'tasks', 'exceptions', 'audit', 'rules', 'home']) {
    await nav(v);
    ok((await page.locator('main h1').count()) === 1, `view ${v} renders`);
  }

  console.log('Python and browser agree on computed fields');
  const py = require(path.join(HERE, 'out', 'computed.json'));
  const diffs = await page.evaluate(py => {
    const S = window.crm.state(); const out = []; let n = 0;
    for (const [id, f] of Object.entries(py)) for (const [k, v] of Object.entries(f)) {
      n++; const b = S.ents[id] && S.ents[id][k];
      const same = (typeof v === 'number' || typeof b === 'number') ? Math.abs(Number(v) - Number(b)) < 1e-6 : String(v) === String(b);
      if (!same) out.push(id + '.' + k + ' py=' + v + ' js=' + b);
    }
    return { n, out };
  }, py);
  ok(diffs.out.length === 0 && diffs.n > 100, `browser and Python agree on all ${diffs.n} computed values` + (diffs.out.length ? ': ' + diffs.out.slice(0, 5).join('; ') : ''));

  console.log('Guarantee 2: values outside a declared list are held, with a reason, including seeded data');
  const codes = await page.evaluate(() => window.crm.data.holds.map(h => h.code));
  ok(codes.includes('HOLD-UNKNOWN-CODE'), 'seeded out-of-list codes are held (HOLD-UNKNOWN-CODE)');
  ok(await current('account:cobalt', 'region') === 'North America', 'region "Antarctica" was not stored');
  ok(await current('opportunity:saltmarsh-dock', 'stage') === 'Negotiation', 'stage "Verbal commit" was not stored');
  ok(codes.includes('HOLD-BLANK'), 'a blank name with no declared meaning is held (HOLD-BLANK)');
  const allowedOk = await page.evaluate(() => {
    const D = Object.fromEntries(window.crm.data.dictionary.map(d => [d.attr, d]));
    return window.crm.data.store.filter(r => !r.superseded_at && !r.entity.startsWith('edge:') && r.value && D[r.attr] && D[r.attr].type === 'code' && D[r.attr].allowed)
      .every(r => D[r.attr].allowed.split('|').includes(r.value));
  });
  ok(allowedOk, 'every stored code value is inside its declared list');
  ok(codes.includes('HOLD-TRANSITION'), 'a stage change that breaks rules.csv is held (HOLD-TRANSITION)');

  console.log('Guarantee 3: every stored value says where it came from and when it was learned');
  const prov = await page.evaluate(() => window.crm.data.store.filter(r => !r.entity.startsWith('term:')).map(r => [r.source, r.origin, r.learned_at]));
  ok(prov.length > 300 && prov.every(([s, o, t]) => s && o && t), `all ${prov.length} stored rows carry source, origin and learned_at`);
  ok(prov.some(([s]) => s.startsWith('Page: ')) && prov.some(([s]) => s === 'CRM export'), 'page edits and imports are both attributed');

  console.log('Guarantee 1: two sources that disagree are held for a person, and the last one to arrive does not win');
  ok(await current('account:kestrel', 'annual_revenue') === '12000000.00', 'Kestrel revenue stays the CRM value; the bot value waits');
  await setMe('person:aiko');   // T4: holds on records outside a user's territory are hidden from them; Sales Ops sees all
  const conflicts0 = await navCount('exceptions');
  await nav('exceptions');
  const exText = await text();
  ok(exText.includes('Waiting for a person') && exText.includes('14500000.00') && exText.includes('12000000.00'), 'the Kestrel conflict shows both values and both sources');
  ok(exText.includes('Use held value') && exText.includes('Keep current value'), 'a person can resolve it either way');
  ok(conflicts0 === 14, 'the nav shows all 14 holds at build time: ' + conflicts0);

  console.log('Resolving a conflict');
  await setMe('person:dana');
  await page.locator('button[data-a=resolve][data-how=held]').first().click();
  ok(await current('account:kestrel', 'annual_revenue') === '14500000.00', 'choosing the held value stores it');
  const resolvedSrc = await page.evaluate(() => window.crm.data.store.filter(r => r.entity === 'account:kestrel' && r.attr === 'annual_revenue' && !r.superseded_at)[0].source);
  ok(resolvedSrc === 'Resolved by Dana Whitlock', 'the resolution names the person who chose: ' + resolvedSrc);
  await setMe('person:aiko');
  ok(await navCount('exceptions') === 13, 'the resolved conflict leaves the open count (13 left)');

  console.log('A page edit to an imported fact is held, then resolved by keeping the current value');
  await setMe('person:marcus');
  await openRecord('opportunity:brightwell-kiosks');
  await page.fill('[data-field=amount]', '15000');
  await page.click('button[data-a=savefields]');
  ok(await current('opportunity:brightwell-kiosks', 'amount') === '12000.00', 'the page edit of 15000 is not stored over the CRM value of 12000');
  ok((await text()).includes('HOLD-CONFLICT'), 'the page shows the held conflict on the deal');
  await page.locator('button[data-a=resolve][data-how=current]').first().click();
  ok(await current('opportunity:brightwell-kiosks', 'amount') === '12000.00', 'keeping the current value leaves it at 12000');
  ok(await page.evaluate(() => window.crm.data.store.filter(r => r.entity === 'opportunity:brightwell-kiosks' && r.attr === 'amount' && !r.superseded_at)[0].source) === 'Resolved by Marcus Bell', 'the resolution is recorded with its source, so the audit trail shows who chose');

  console.log('Guarantee 4: a value changed after sign-off stays visible beside what was signed');
  await openRecord('opportunity:fernhill-fleet');
  let body = await text();
  ok(body.includes('Restated') && body.includes('Signed off') && body.includes('$130,000') && body.includes('$146,000'),
     'Fernhill shows the signed $130,000 beside the current $146,000');
  await moveClock('2026-11-26T09:00Z');
  await openRecord('opportunity:fernhill-fleet');
  body = await text();
  ok(!body.includes('Restated') && body.includes('$130,000') && !body.includes('$146,000'), 'earlier moment: Fernhill was $130,000, not yet restated');
  ok((await page.textContent('#banner')).includes('as it was known at'), 'earlier moment shows a banner');
  ok(await page.locator('button[data-a=savefields]').first().isDisabled(), 'and editing is disabled while looking back');
  await liveClock();

  console.log('Sign-off and approval rules');
  await setMe('person:marcus');
  await openRecord('opportunity:kestrel-fitout');
  await page.click('button[data-a=signoff]');
  ok(await current('opportunity:kestrel-fitout', 'stage') === 'Negotiation', 'Marcus cannot sign off his own deal');
  ok((await text()).includes('someone other than its owner'), 'the reason is shown on the deal');
  // T6: closing as won now also needs a PO number and an accepted quote, so the rep records both first
  await page.fill('[data-field=po_number]', 'PO-KESTREL-7731'); await page.click('button[data-a=savefields]');
  await page.fill('#q-name', 'Kestrel fit-out quote'); await page.fill('#q-amt', '185000'); await page.fill('#q-disc', '0');
  await page.click('button[data-a=newquote]'); await page.waitForSelector('#decisions');
  await page.click('button[data-a=qstatus][data-to=Sent]'); await page.click('button[data-a=qstatus][data-to=Accepted]');
  await setMe('person:dana');
  await openRecord('opportunity:kestrel-fitout');
  await page.click('button[data-a=signoff]');
  ok(await current('opportunity:kestrel-fitout', 'stage') === 'Closed Won', 'a sales manager can sign off a deal over the approval limit');
  ok(await current('opportunity:kestrel-fitout', 'signed_by') === 'person:dana', 'the signature is recorded on the deal');
  await openRecord('opportunity:brightwell-kiosks');
  await page.click('button[data-a=stage][data-to="Closed Lost"]');
  ok(await current('opportunity:brightwell-kiosks', 'stage') === 'Prospecting' && (await text()).includes('record why the deal was lost'), 'closing a deal as lost without a reason is held, with the reason shown');

  console.log('Creating records, tasks and persistence');
  await nav('opps');
  await page.fill('#n-name', 'Harrow Vale summer order');
  await page.selectOption('#n-acc', 'account:kestrel');
  await page.fill('#n-amt', '18000');
  await page.click('button[data-a=newopp]');
  ok((await text()).includes('Harrow Vale summer order') && (await text()).includes('Prospecting'), 'a new deal is created as Prospecting');
  const newId = await page.evaluate(() => Object.keys(window.crm.state().ents).find(k => k.includes('harrow-vale')));
  ok(!!newId && await get(newId, 'stage') === 'Prospecting', 'the new deal is in the store');
  await nav('tasks');
  await page.locator('tr', { hasText: 'Call Helen' }).locator('button[data-a=task]').click();
  ok(await current('task:call-helen', 'task_status') === 'Done', 'completing a task moves it to Done');
  await page.reload();
  await page.waitForSelector('main h1');
  ok(!!newId && await get(newId, 'stage') === 'Prospecting', 'after a reload the new deal is still there (replayed from local store)');
  ok(await current('opportunity:kestrel-fitout', 'stage') === 'Closed Won', 'and so is the sign-off');

  console.log('Search, saved views');
  await nav('opps');
  await page.click('[data-rv=restated]');
  ok((await page.locator('tbody tr[data-open]').count()) === 1, 'saved view "Restated after sign-off" lists Fernhill only');
  await page.click('[data-rv=all]');
  await page.fill('#q', 'kestrel');
  ok((await page.locator('tbody tr[data-open]').count()) === 2, 'search narrows the deal list to the two Kestrel deals');

  console.log('Errors');
  ok(errors.length === 0, 'no page errors or console errors' + (errors.length ? ': ' + errors.slice(0, 3).join(' | ') : ''));

  await browser.close();
  console.log(`\n${pass} passed, ${fail} failed`);
  const m = require('child_process').spawnSync('node', [path.join(HERE, 'test_maint.js')], { stdio: 'inherit' });
  process.exit(fail || m.status ? 1 : 0);
})().catch(e => { console.error(e); process.exit(1); });
