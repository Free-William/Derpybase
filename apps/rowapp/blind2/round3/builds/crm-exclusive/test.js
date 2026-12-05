// Playwright checks for Anchorpoint Sales Cloud: views, the numbers, the gate (allowed and held changes),
// forms, lead conversion, persistence across a reload, and browser-vs-Python parity of the computed fields.
// Run: node test.js   (it rebuilds out/app.html first). Requires `require('playwright')` to resolve.
const { chromium } = require('playwright');
const path = require('path');
const { execFileSync } = require('child_process');
execFileSync('python3', [path.join(__dirname, 'build.py')], { stdio: 'inherit' });
const URL = 'file://' + path.join(__dirname, 'out', 'app.html');
let pass = 0, fail = 0;
const ok = (c, m) => { if (c) { pass++; console.log('  ok   ' + m) } else { fail++; console.log('  FAIL ' + m) } };

(async () => {
  const browser = await chromium.launch();
  const ctx = await browser.newContext({ viewport: { width: 1440, height: 950 } });
  const page = await ctx.newPage();
  page.setDefaultTimeout(8000);
  const errors = [];
  page.on('pageerror', e => errors.push(e.message));
  page.on('console', m => { if (m.type() === 'error') errors.push(m.text()) });
  await page.goto(URL, { waitUntil: 'commit' });
  await page.waitForSelector('nav button');

  const st = (id, a) => page.evaluate(([id, a]) => { const e = anchorpoint.state().ents[id]; return e ? e[a] : undefined }, [id, a]);
  const exists = id => page.evaluate(id => !!anchorpoint.state().ents[id], id);
  const go = async v => { await page.click(`nav button[data-v=${v}]`); };
  const openRec = async (v, id) => { await go(v); await page.click(`tr[data-o="${id}"]`); await page.waitForSelector('#ws.open'); };
  const toast = () => page.textContent('#toast');
  const setField = async (f, v) => { await page.fill(`#wsin input[data-f=${f}]`, v) };
  const pickField = async (f, v) => { await page.selectOption(`#wsin select[data-f=${f}]`, v) };
  const moveBtn = async to => { await page.click(`#wsin button[data-to="${to}"]`); };
  const text = async sel => (await page.textContent(sel)).replace(/\s+/g, ' ');

  console.log('Dashboard and navigation');
  ok((await page.title()) === 'Anchorpoint Sales Cloud', 'title comes from app.csv');
  const dash = await text('main');
  ok(dash.includes('$500,000') && dash.includes('5 open deals'), 'open pipeline is $500,000 across 5 open deals');
  ok(dash.includes('$313,100'), 'weighted forecast is $313,100 (stage probabilities from app.csv)');
  ok(dash.includes('$430,000') && dash.includes('2 won deals'), 'won is $430,000 across 2 deals');
  ok(dash.includes('Kestrel analytics seats'), 'an overdue deal shows under Needs attention');
  for (const v of ['accounts', 'leads', 'opps', 'cases', 'activities', 'holds', 'history', 'rules']) {
    await go(v);
    ok((await page.locator('main h1').count()) === 1, `view ${v} renders`);
  }
  await go('dashboard');

  const py = require('./out/computed.json');
  const diffs = await page.evaluate(py => { const S = anchorpoint.state(); const out = []; let n = 0;
    for (const [id, f] of Object.entries(py)) for (const [k, v] of Object.entries(f)) { n++; const b = S.ents[id] && S.ents[id][k];
      const same = (typeof v === 'number' || typeof b === 'number') ? Math.abs(Number(v) - Number(b)) < 1e-6 : String(v) === String(b);
      if (!same) out.push(id + '.' + k + ' py=' + v + ' js=' + b) } return { n, out } }, py);
  ok(diffs.out.length === 0 && diffs.n > 100, `browser and Python agree on all ${diffs.n} computed values` + (diffs.out.length ? ': ' + diffs.out.slice(0, 5).join('; ') : ''));

  console.log('Build-time holds (the planted bad changes)');
  await go('holds');
  ok((await text('#main')).includes('All codes (9)'), 'the build holds 9 planted changes at the gate');
  const holdRows = await text('table');
  ok(holdRows.includes('HOLD-UNKNOWN-CODE') && holdRows.includes('HOLD-CONFLICT') && holdRows.includes('HOLD-BLANK') && holdRows.includes('a won deal needs a signed contract'), 'each hold shows its code and reason');
  ok(await st('account:ferro', 'industry') === 'Manufacturing', 'a held industry (Aerospace) never reaches the record');
  ok(await st('opportunity:kestrel-seats', 'stage') === 'Negotiation', 'a held Closed Won never reaches the record');

  console.log('Opportunity stages: allowed, held and the discount approval');
  await openRec('opps', 'opportunity:saltmarsh-rollout');
  await moveBtn('Proposal');
  ok(await st('opportunity:saltmarsh-rollout', 'stage') === 'Proposal', 'Qualification to Proposal is allowed (amount and close date are set)');
  await moveBtn('Negotiation');
  ok(await st('opportunity:saltmarsh-rollout', 'stage') === 'Proposal' && (await toast()).includes('next step'), 'Proposal to Negotiation is held without a next step, with the guard message');
  await setField('next_step', 'Agree the rollout date');
  await moveBtn('Negotiation');
  ok(await st('opportunity:saltmarsh-rollout', 'stage') === 'Negotiation', 'the same move succeeds once the next step is in the same change');
  await setField('discount_pct', '20');
  await page.click('#wsin button[data-a=save]');
  ok(await st('opportunity:saltmarsh-rollout', 'discount_flag') === 'needs approval', 'a 20% discount with no approver is flagged as needing approval (computed)');
  await pickField('approved_by', 'user:noor');
  await page.click('#wsin button[data-a=save]');
  ok(await st('opportunity:saltmarsh-rollout', 'discount_flag') === '', 'a sales manager approving the discount clears the flag');

  console.log('Closing a deal as won needs a signed contract');
  await openRec('opps', 'opportunity:kestrel-seats');
  await moveBtn('Closed Won');
  ok(await st('opportunity:kestrel-seats', 'stage') === 'Negotiation' && (await toast()).includes('signed contract'), 'Closed Won is held while the contract is not signed');
  await pickField('contract_signed', 'Yes');
  await moveBtn('Closed Won');
  ok(await st('opportunity:kestrel-seats', 'stage') === 'Closed Won' && await st('opportunity:kestrel-seats', 'contract_signed') === 'Yes', 'Closed Won succeeds with the contract signed in the same change');
  ok(await st('account:kestrel', 'won_total') === 170000, 'the account total picks up the won deal ($170,000 with the 2025 pilot)');

  console.log('Closing as lost needs a reason');
  await openRec('opps', 'opportunity:oakline-pilot');
  await moveBtn('Qualification');
  ok(await st('opportunity:oakline-pilot', 'stage') === 'Qualification', 'Prospecting to Qualification is allowed');
  await moveBtn('Closed Lost');
  ok(await st('opportunity:oakline-pilot', 'stage') === 'Qualification' && (await toast()).includes('loss reason'), 'Closed Lost is held without a loss reason');
  await pickField('loss_reason', 'Timing');
  await moveBtn('Closed Lost');
  ok(await st('opportunity:oakline-pilot', 'stage') === 'Closed Lost', 'Closed Lost succeeds when the loss reason is in the same change');

  console.log('Creating records from forms');
  await go('opps');
  await page.click('details.newform summary');
  await page.fill('#o_name', 'Oakline branch rollout');
  await page.selectOption('#o_account', 'account:oakline');
  await page.fill('#o_amount', '15000');
  await page.fill('#o_close', '2027-02-15');
  await page.click('button[data-a=new-opp]');
  ok(await st('opportunity:oakline-branch-rollout', 'stage') === 'Prospecting', 'a new opportunity starts at Prospecting');
  ok(await st('opportunity:oakline-branch-rollout', 'account') === 'account:oakline', 'the new opportunity is linked to its account');

  await go('accounts');
  await page.click('details.newform summary');
  await page.fill('#a_name', 'Vance Ceramics');
  await page.selectOption('#a_ind', 'Manufacturing');
  await page.click('button[data-a=new-account]');
  ok(await st('account:vance-ceramics', 'lifecycle') === 'Prospect', 'a new account starts as Prospect');
  await page.click('tr[data-o="account:vance-ceramics"]');
  await page.click('#wsin details.newform summary');
  await page.fill('#k_name', 'Ruth Vance');
  await page.fill('#k_email', 'ruth.vance@vance-ceramics.example');
  await page.click('#wsin button[data-a=add-contact]');
  ok(await st('contact:ruth-vance', 'name') === 'Ruth Vance', 'a contact is added to the account');
  ok(await st('account:vance-ceramics', 'contacts') === 1, 'the account counts its contact');

  console.log('Lead qualification and conversion');
  await go('leads');
  await page.click('details.newform summary');
  await page.fill('#l_name', 'Iris Hale');
  await page.fill('#l_company', 'Hale Kitchens');
  await page.selectOption('#l_source', 'Web');
  await page.click('button[data-a=new-lead]');
  ok(await st('lead:iris-hale', 'status') === 'New', 'a new lead starts as New');
  await openRec('leads', 'lead:iris-hale');
  await moveBtn('Working');
  await moveBtn('Qualified');
  ok(await st('lead:iris-hale', 'status') === 'Working' && (await toast()).includes('email'), 'a lead without an email cannot be qualified');
  await setField('email', 'iris.hale@hale-kitchens.example');
  await moveBtn('Qualified');
  ok(await st('lead:iris-hale', 'status') === 'Qualified', 'qualifying succeeds once the email is in the same change');
  await page.click('#wsin button[data-a=convert]');
  ok(await st('lead:iris-hale', 'status') === 'Converted', 'converting marks the lead Converted');
  ok(await exists('account:hale-kitchens') && await exists('contact:iris-hale'), 'conversion creates the account and the contact');
  ok(await st('account:hale-kitchens', 'lifecycle') === 'Prospect', 'the converted account starts as Prospect');

  console.log('Cases and activities');
  await openRec('cases', 'case:ferro-line-stop');
  await page.click('#wsin button[data-to="Resolved"]');
  ok(await st('case:ferro-line-stop', 'status') === 'Waiting' && (await toast()).includes('resolution'), 'a case cannot be resolved without a resolution');
  await setField('resolution', 'Replaced the line 2 controller board');
  await page.click('#wsin button[data-to="Resolved"]');
  ok(await st('case:ferro-line-stop', 'status') === 'Resolved', 'resolving succeeds with the resolution in the same change');
  await openRec('activities', 'activity:mail-omar');
  await page.click('#wsin button[data-to="Done"]');
  ok(await st('activity:mail-omar', 'status') === 'Done', 'an activity can be marked done');

  console.log('Persistence, the acting user and the history');
  await page.selectOption('#me', 'user:dev');
  ok(await page.evaluate(() => anchorpoint.ME()) === 'user:dev', 'the acting user can be switched');
  await page.reload({ waitUntil: 'commit' });
  await page.waitForSelector('nav button');
  ok(await exists('account:vance-ceramics') && await exists('account:hale-kitchens'), 'page changes survive a reload (replayed through the gate from this browser)');
  ok(await st('opportunity:oakline-pilot', 'stage') === 'Closed Lost', 'a closed deal stays closed after the reload');
  await go('opps');
  await page.click('[data-lf=opps][data-val=opps_all]');
  await page.click('tr[data-o="opportunity:oakline-pilot"]');
  await page.waitForSelector('#ws.open');
  ok((await text('#wsin')).includes('Closed Lost') && (await text('#wsin')).includes('Timing'), 'the record keeps its history and loss reason');
  await go('history');
  ok((await text('#main')).includes('archived'), 'the history view shows superseded rows as archived');

  console.log('Errors');
  ok(errors.length === 0, 'no page errors or console errors during the run' + (errors.length ? ': ' + errors.slice(0, 3).join(' | ') : ''));

  await browser.close();
  console.log(`\n${pass} passed, ${fail} failed`);
  process.exit(fail ? 1 : 0);
})().catch(e => { console.error('ERROR', e); process.exit(1); });
