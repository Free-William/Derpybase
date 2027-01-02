// Playwright checks for the change tickets T1..T13 (maintenance phase). Each block uses a fresh browser context (clean local store).
// Run: node test_maint.js   (test.js runs it too, after rebuilding out/app.html)
const { chromium } = require('playwright');
const path = require('path');
const fs = require('fs');
const URL = 'file://' + path.join(__dirname, 'out', 'app.html');
let pass = 0, fail = 0;
const ok = (c, m) => { if (c) { pass++; console.log('  ok   ' + m); } else { fail++; console.log('  FAIL ' + m); } };
const blocks = [];
const block = (name, fn) => blocks.push([name, fn]);

/* a fresh page with small helpers; `me` switches user, `date` sets the app date, `commit` goes through the page's store door */
async function fresh(browser) {
  const ctx = await browser.newContext({ viewport: { width: 1440, height: 950 } });
  const page = await ctx.newPage();
  const errors = [];
  page.on('pageerror', e => errors.push(e.message));
  // The browser's clock is the pack's "today" (pack/app.csv): commits are stamped with the real clock, so "as of
  // today" read the fixture's date while the edits landed on the real one (audit 3 round 2, Codex BEAST: 14/15 after 12-04)
  const today = fs.readFileSync(path.join(__dirname, 'pack', 'app.csv'), 'utf8').match(/^today,(\d{4}-\d{2}-\d{2})/m)[1];
  await page.clock.setFixedTime(new Date(today + 'T12:00:00Z'));
  await page.goto(URL);
  const h = {
    page, errors, ctx,
    me: async id => { await page.selectOption('#me', id); },
    nav: v => page.click(`nav button[data-v=${v}]`),
    text: () => page.textContent('main'),
    toast: () => page.textContent('#toast'),
    ent: id => page.evaluate(id => { const e = window.crm.state().ents[id]; return e ? JSON.parse(JSON.stringify(e, (k, v) => k === '_meta' ? undefined : v)) : null; }, id),
    ents: kind => page.evaluate(k => Object.values(window.crm.state().ents).filter(e => e.kind === k).map(e => JSON.parse(JSON.stringify(e, (kk, v) => kk === '_meta' ? undefined : v))), kind),
    links: id => page.evaluate(id => (window.crm.state().outgoing[id] || []).map(l => [l.kind, l.to]), id),
    holds: () => page.evaluate(() => window.crm.data.holds.filter(x => x.batch.startsWith('page-')).map(x => x.code + ': ' + x.reason)),
    setDate: async d => { await page.evaluate(d => window.crm.setToday(d), d); },
    /* commit rows through the real gate as the current user */
    commit: (rows, label, opt = {}) => page.evaluate(([rows, label, opt]) => { const r = window.crm.act(rows, label, opt); return r ? { held: r.held.map(x => x.code + ': ' + x.why), refused: r.refused } : null; }, [rows, label, opt]),
    open: async (id) => { await page.evaluate(id => window.crm.go(id.startsWith('account:') ? 'account' : id.startsWith('contact:') ? 'contact' : id.startsWith('lead:') ? 'lead' : id.startsWith('quote:') ? 'quote' : 'opp', id), id); await page.waitForSelector('main h1'); },
  };
  return h;
}


/* shared helpers for the quote blocks */
async function newQuote(h, oppId, { name = 'Quote', amount = '10000', discount = '0', reason = 'Quarter-end push' } = {}) {
  await h.open(oppId);
  await h.page.fill('#q-name', name); await h.page.fill('#q-amt', amount); await h.page.fill('#q-disc', discount); await h.page.fill('#q-reason', reason);
  await h.page.click('button[data-a=newquote]'); await h.page.waitForSelector('#decisions');
  return (await h.ents('quote')).find(q => q.name === name);
}
async function decide(h, quoteId, who, decision, comment = '') {
  await h.me(who); await h.open(quoteId);
  if (comment) await h.page.fill('#ap-comment', comment);
  await h.page.click(`button[data-a=decide][data-decision=${decision}]`);
}
async function trySend(h, quoteId) { await h.open(quoteId); await h.page.click('button[data-a=qstatus][data-to=Sent]'); return (await h.ent(quoteId)).quote_status; }
async function tryDoc(h, quoteId) { await h.open(quoteId); await h.page.click('button[data-a=gendoc]'); return !!(await h.ent(quoteId)).document_at; }

/* ============================ T1 ============================ */
block('T1: lead conversion keeps everything', async (b) => {
  const h = await fresh(b); const page = h.page;
  await h.me('person:marcus'); await h.nav('leads');
  const fill = async (k, v) => page.fill('#l-' + k, v);
  await fill('name', 'Zoe Carter'); await fill('company', 'Pioneer Outfitters'); await fill('email', 'zoe@pioneer.example');
  await fill('phone', '+1 555 0100'); await fill('mobile', '+1 555 0111'); await fill('title', 'Head of Buying'); await fill('country', 'United States'); await fill('notes', 'Met at trade show');
  await page.selectOption('#l-source', 'Referral');
  await page.click('button[data-a=newlead]');
  await page.waitForSelector('main h1');
  const lead = (await h.ents('lead')).find(l => l.email === 'zoe@pioneer.example');
  ok(!!lead && lead.mobile === '+1 555 0111', 'lead created with phone, mobile, email, title, company');
  await page.click('button[data-a=convert]');
  await page.waitForSelector('main h1');
  const con = (await h.ents('contact')).find(c => c.name === 'Zoe Carter');
  ok(con && con.phone === '+1 555 0100' && con.mobile === '+1 555 0111' && con.email === 'zoe@pioneer.example' && con.title === 'Head of Buying', 'new contact has the same phone, mobile, email and title');
  const body = await h.text();
  ok(body.includes('Met at trade show') && body.includes('Referral') && body.includes('United States'), 'fields with no contact field (notes, source, country) are viewable from the contact');
  const lnk = await h.links(con.id);
  const acc = lnk.find(l => l[0] === 'works_at')[1];
  ok((await h.ent(acc)).name === 'Pioneer Outfitters', 'a new account was created for the company');
  const opp = (await h.ents('opportunity')).find(o => o.name.includes('Pioneer Outfitters'));
  ok(!!opp && (await h.links(opp.id)).some(l => l[0] === 'converted_from'), 'an opportunity was created and linked back to the lead');
  await h.open(opp.id);
  ok((await h.text()).includes('Met at trade show'), 'lead fields are viewable from the opportunity');
  ok((await h.ent(lead.id)).lead_status === 'Converted', 'the lead is marked Converted');
  // into an existing account
  await h.nav('leads');
  await fill('name', 'Yan Wu'); await fill('company', 'Kestrel Summit Outfitters'); await fill('email', 'yan@kestrel.example'); await fill('phone', '+1 555 0122'); await fill('mobile', '+1 555 0133'); await fill('title', 'Buyer');
  await page.click('button[data-a=newlead]'); await page.waitForSelector('main h1');
  await page.selectOption('#cv-acc', 'account:kestrel');
  await page.click('button[data-a=convert]'); await page.waitForSelector('main h1');
  const con2 = (await h.ents('contact')).find(c => c.name === 'Yan Wu');
  ok(con2 && (await h.links(con2.id)).some(l => l[0] === 'works_at' && l[1] === 'account:kestrel') && con2.phone === '+1 555 0122' && con2.mobile === '+1 555 0133' && con2.title === 'Buyer', 'conversion into an existing account adds the contact there with all details');
  ok((await h.ents('account')).filter(a => a.name === 'Kestrel Summit Outfitters').length === 1, 'no duplicate account was made');
  await page.reload(); await page.waitForSelector('main h1');
  ok((await h.ents('contact')).some(c => c.name === 'Yan Wu' && c.mobile === '+1 555 0133'), 'converted records survive a reload');
  ok(h.errors.length === 0, 'no page errors' + h.errors.join('|'));
  await h.ctx.close();
});


/* ============================ T2 ============================ */
block('T2: Retail Expo import', async (b) => {
  const h = await fresh(b); const page = h.page;
  await h.me('person:aiko');
  const g = await h.ent('contact:grace-lee');
  ok(g && g.email === 'grace.lee@acme.example' && (await h.links('contact:grace-lee')).some(l => l[1] === 'account:globex') && (await h.ent('account:globex')).name === 'Globex Ltd', 'setup: Globex Ltd with contact Grace Lee exists');
  await h.nav('import');
  await page.click('button[data-a=sample]');
  await page.click('button[data-a=import]');
  const body = await h.text();
  const leads = await h.ents('lead');
  ok(leads.length === 7, '7 leads loaded from 12 rows: ' + leads.length);
  ok(!leads.some(l => l.name.startsWith('Peter')) && !leads.some(l => l.name.startsWith('Aisha')) && !leads.some(l => l.name.startsWith('Daniel')), 'blank last name, blank company and unknown source rows are not loaded');
  const rej = await page.textContent('#imp-rejected + .tbl');
  ok(rej.includes('Peter') && rej.includes('Last name is blank') && rej.includes('Company is blank') && rej.includes('Unknown lead source "EVT-NRF"'), 'rejected-rows list shows each row with its reason');
  ok(leads.filter(l => l.email === 'hannah.brooks@northwind.example').length === 1, 'Hannah Brooks appears once despite email letter case');
  ok((await page.textContent('#imp-dups + .tbl')).includes('Hannah'), 'the second Hannah row is reported as already held');
  const review = await page.textContent('#imp-review + .tbl');
  ok(review.includes('Grace Lee') && review.includes('Globex Ltd') && review.includes('Acme Corporation'), 'Grace Lee row is reported for review as matching an existing contact at another company');
  ok(!leads.some(l => l.name === 'Grace Lee'), 'Grace Lee is not loaded as a lead');
  const g2 = await h.ent('contact:grace-lee');
  ok(g2.title === 'Operations Manager' && g2.phone === '+44 20 5550 0166' && (await h.links('contact:grace-lee')).some(l => l[1] === 'account:globex'), 'the existing Grace Lee is unchanged and still at Globex Ltd');
  ok(leads.every(l => l.lead_source === 'Retail Expo'), 'all loaded leads have lead source Retail Expo');
  const by = n => leads.find(l => l.name === n);
  ok(by('Omar Haddad').country === 'United Kingdom' && by('Carlos Ruiz').country === 'Spain', '"UK" and "España" show as United Kingdom and Spain');
  ok(Number(by('Lucia Ferrari').annual_revenue) === 4200000 && (await h.text()).length > 0, 'Lucia Ferrari annual revenue is 4,200,000');
  ok(by('Omar Haddad').phone === '+44 20 7946 0012' && by('Ben Taylor').phone === undefined || by('Ben Taylor').phone === '', 'UK local phone normalised; "n/a" phone dropped');
  ok(by('Mei Chen').territory === 'APAC' && by('Tom O\'Neill').territory === 'EMEA' && by('Hannah Brooks').territory === 'EMEA', 'leads are assigned to their territory team');
  await h.nav('leads');
  ok((await h.text()).includes('4,200,000'), 'the leads list shows 4,200,000');
  await h.nav('import'); await page.click('button[data-a=sample]'); await page.click('button[data-a=import]');
  ok((await h.ents('lead')).length === 7, 're-running the import creates no new leads');
  ok((await page.textContent('#imp-dups + .tbl')).includes('Already in the CRM as a lead'), 'the re-run reports rows as already held');
  ok(h.errors.length === 0, 'no page errors' + h.errors.join('|'));
  await h.ctx.close();
});

/* ============================ T3 ============================ */
block('T3: discounts over 15% need manager approval', async (b) => {
  const h = await fresh(b);
  await h.me('person:marcus');
  const q = await newQuote(h, 'opportunity:brightwell-kiosks', { name: 'Kiosk 20', discount: '20', reason: 'Close before quarter end' });
  ok((await h.text()).includes('Awaiting Sales manager approval'), 'a 20% quote is awaiting manager approval');
  ok(await trySend(h, q.id) === 'Draft' && (await h.toast()).includes('cannot be marked Sent'), 'it cannot be marked Sent before approval');
  ok(!(await tryDoc(h, q.id)), 'it cannot be generated as a customer document before approval');
  await h.me('person:marcus'); await h.open(q.id);
  ok(await h.page.locator('button[data-a=decide]').count() === 0, 'the rep cannot approve it');
  await h.me('person:dana'); await h.nav('approvals');
  const queue = await h.text();
  ok(queue.includes('Kiosk 20') && queue.includes('20%') && queue.includes('$10,000') && queue.includes('Close before quarter end'), 'the manager sees discount, deal size and reason in the approvals queue');
  await decide(h, q.id, 'person:dana', 'Approved', 'OK for quarter end');
  const body = await h.text();
  ok(body.includes('Dana Whitlock') && body.includes('Approved') && body.includes('OK for quarter end') && body.includes(await h.page.evaluate(() => window.crm.data.today)), 'the quote shows approver, decision, comment and date');
  ok(await trySend(h, q.id) === 'Sent', 'after approval the quote can be sent');
  ok(await tryDoc(h, q.id), 'and the customer document can be generated');
  // at exactly 15%: no approval
  await h.me('person:marcus');
  const q15 = await newQuote(h, 'opportunity:brightwell-kiosks', { name: 'Kiosk 15', discount: '15' });
  ok((await h.text()).includes('No approval needed') && await trySend(h, q15.id) === 'Sent', 'a quote at exactly 15% can be sent without approval');
  // edit 20 -> 22 after approval
  await h.open(q.id);
  await h.page.fill('[data-field=discount]', '22'); await h.page.click('button[data-a=savefields]');
  ok((await h.text()).includes('Awaiting Sales manager approval') && (await h.ent(q.id)).quote_status === 'Draft', 'changing 20% to 22% sends it back to awaiting approval');
  ok(await trySend(h, q.id) === 'Draft', 'and it cannot be sent again until re-approved');
  // rejection
  const q2 = await newQuote(h, 'opportunity:brightwell-kiosks', { name: 'Kiosk 30', discount: '30' });
  await decide(h, q2.id, 'person:dana', 'Rejected', 'Too deep');
  ok((await h.text()).includes('Rejected') && await trySend(h, q2.id) === 'Draft', 'a rejected quote cannot be sent');
  // the store door itself refuses an approval from someone outside the rep's management line
  await h.me('person:lucas');
  const refused = await h.page.evaluate(id => { const S = window.crm.state(); const q = S.ents[id]; const r = window.crm.act(decisionRows(q, 'person:lucas', 'Sales manager', 'Approved', 'sneaky', S), 'x'); return r.held.map(x => x.why).join(' '); }, q2.id);
  ok(refused.includes('management line'), 'a manager outside the rep\'s line cannot approve (refused at the store door)');
  ok(h.errors.length === 0, 'no page errors' + h.errors.join('|'));
  await h.ctx.close();
});

/* ============================ T4 ============================ */
block('T4: territory access', async (b) => {
  const h = await fresh(b); const page = h.page;
  // EMEA rep (Ines): only EMEA accounts
  await h.me('person:ines'); await h.nav('accounts');
  let body = await h.text();
  ok(body.includes('Saltmarsh Marine Supply') && body.includes('Pinecrest Freight') && !body.includes('Brightwell') && !body.includes('Northgate Textiles') && !body.includes('Kestrel'), 'EMEA rep sees only EMEA accounts in the list');
  await page.fill('#q', 'northgate'); ok(!(await h.text()).includes('Northgate Textiles'), 'search does not find accounts in other territories');
  await page.fill('#q', '');
  await h.nav('opps'); body = await h.text();
  ok(body.includes('Saltmarsh dock kits') && !body.includes('Brightwell pallet') && !body.includes('Northgate loom'), 'opportunities are filtered the same way');
  await h.nav('home'); body = await h.text();
  ok(!body.includes('Brightwell') && !body.includes('Kestrel'), 'home screen figures and feeds hide other territories');
  await h.open('account:northgate');
  ok((await h.text()).includes('Access denied') && !(await h.text()).includes('Northgate Textiles'), 'a direct link to an APAC account is refused');
  await h.open('opportunity:northgate-looms');
  ok((await h.text()).includes('Access denied'), 'a direct link to an APAC opportunity is refused');
  const refused = await h.commit([{ entity: 'account:northgate', attr: 'tier', value: 'SMB' }], 'poach');
  ok(refused.held.length > 0 && (await h.ent('account:northgate')).tier === 'Strategic', 'editing an account outside the territory is refused by the store');
  // manager sees all in territory
  await h.me('person:dana'); await h.nav('accounts'); body = await h.text();
  ok(body.includes('Brightwell') && body.includes('Northgate Textiles') && !body.includes('Pinecrest Freight'), 'a sales manager sees everything in their territories (North America, APAC) and not EMEA');
  // sales ops sees and edits everything
  await h.me('person:aiko'); await h.nav('accounts'); body = await h.text();
  ok(body.includes('Pinecrest Freight') && body.includes('Northgate Textiles') && body.includes('Lantern Hill'), 'Sales Operations sees every territory');
  await h.open('account:northgate');
  await page.selectOption('[data-field=tier]', 'Enterprise'); await page.click('button[data-a=savefields]');
  ok((await h.ent('account:northgate')).tier === 'Enterprise', 'Sales Operations can edit an account in any territory');
  // finance: closed won only, read-only
  await h.me('person:fiona'); await h.nav('opps'); body = await h.text();
  ok(body.includes('Fernhill fleet outfitting') && body.includes('Brightwell pallet') && !body.includes('Pinecrest freight lanes') && !body.includes('Saltmarsh dock'), 'Finance sees Closed Won opportunities in all territories and no open ones');
  await h.nav('accounts'); ok((await h.text()).includes('No accounts match') && !(await h.text()).includes('Brightwell Packaging'), 'Finance sees no accounts');
  await h.open('opportunity:fernhill-fleet');
  ok((await h.text()).includes('Read-only') && await page.locator('button[data-a=savefields]').first().isDisabled(), 'Finance can open a Closed Won opportunity but not edit it');
  const fin = await h.commit([{ entity: 'opportunity:fernhill-fleet', attr: 'close_date', value: '2027-01-31' }], 'finance edit');
  ok(fin.held.length > 0 && (await h.ent('opportunity:fernhill-fleet')).close_date !== '2027-01-31', 'and the store refuses a Finance edit');
  await h.open('opportunity:pinecrest-lanes'); ok((await h.text()).includes('Access denied'), 'an open opportunity is not visible to Finance');
  // moving an account from EMEA to APAC
  await h.me('person:marcus'); await h.open('account:saltmarsh'); ok((await h.text()).includes('Access denied'), 'NA rep cannot see Saltmarsh (EMEA)');
  await h.me('person:ines'); await h.open('account:saltmarsh');
  ok(!(await h.text()).includes('Move account to this territory'), 'an EMEA rep cannot move accounts');
  ok((await h.commit([{ entity: 'account:saltmarsh', attr: 'region', value: 'APAC' }], 'rep moves')).held.length > 0, 'the store refuses a territory move by a rep');
  await h.me('person:aiko'); await h.open('account:saltmarsh');
  await page.selectOption('#mv-terr', 'APAC'); await page.click('button[data-a=moveterr]');
  ok((await h.ent('account:saltmarsh')).region === 'APAC', 'Sales Operations moved Saltmarsh to APAC');
  await h.me('person:ines'); await h.nav('accounts'); ok(!(await h.text()).includes('Saltmarsh Marine'), 'it left the EMEA rep\'s view');
  await h.me('person:tomas'); await h.nav('accounts'); ok((await h.text()).includes('Saltmarsh Marine'), 'and is in the APAC rep\'s view');
  ok(h.errors.length === 0, 'no page errors' + h.errors.join('|'));
  await h.ctx.close();
});

/* ============================ T5 ============================ */
block('T5: seven opportunity stages', async (b) => {
  const h = await fresh(b); const page = h.page;
  const SEVEN = ['Prospecting', 'Discovery', 'Solution Design', 'Proposal', 'Negotiation', 'Closed Won', 'Closed Lost'];
  await h.me('person:marcus'); await h.nav('opps');
  await page.fill('#n-name', 'Seven stage test'); await page.selectOption('#n-acc', 'account:kestrel'); await page.fill('#n-amt', '20000'); await page.fill('#n-cd', '2027-01-31');
  await page.click('button[data-a=newopp]'); await page.waitForSelector('.steps');
  const steps = await page.$$eval('.steps > div', d => d.map(x => x.textContent.trim()));
  ok(JSON.stringify(steps) === JSON.stringify(SEVEN), 'a new opportunity offers the seven stages, in order: ' + steps.join(', '));
  const moves = await page.$$eval('button[data-a=stage]', d => d.map(x => x.dataset.to));
  ok(!moves.includes('Qualification') && moves.length === 6, 'the move buttons offer only the new stages');
  const refused = await h.commit([{ entity: (await h.ents('opportunity')).find(o => o.name === 'Seven stage test').id, attr: 'stage', value: 'Qualification' }], 'old');
  ok(refused.held.length > 0, 'the store refuses the retired stage name');
  const id = (await h.ents('opportunity')).find(o => o.name === 'Seven stage test').id;
  ok(/win probability 10%/.test(await h.text()), 'Prospecting defaults to 10%');
  for (const st of ['Discovery', 'Solution Design']) { await h.open(id); await page.click(`button[data-a=stage][data-to="${st}"]`); }
  ok((await h.ent(id)).stage === 'Solution Design' && /win probability 40%/.test(await h.text()), 'Solution Design shows 40%');
  await page.fill('[data-field=probability_override]', '35'); await page.click('button[data-a=savefields]');
  await page.click('button[data-a=stage][data-to="Proposal"]');
  ok((await h.ent(id)).stage === 'Proposal' && /win probability 35% \(set by hand\)/.test(await h.text()), 'a hand-set probability override survives a stage change');
  const probs = {};
  for (const st of ['Negotiation']) { await page.click(`button[data-a=stage][data-to="${st}"]`); }
  await page.fill('[data-field=probability_override]', ''); await page.click('button[data-a=savefields]');
  ok(/win probability 80%/.test(await h.text()), 'clearing the override returns to the stage default (Negotiation 80%)');
  // migrated existing opportunities
  const cobalt = await h.ent('opportunity:cobalt-racks');
  ok(cobalt.stage === 'Discovery', 'an existing opportunity that was at the old Qualification stage is now Discovery');
  await h.open('opportunity:cobalt-racks');
  ok(/win probability 20%/.test(await h.text()), 'and shows the Discovery default probability, 20%');
  const body = await h.text();
  ok(body.includes('Qualification (retired stage; now Discovery)') && body.includes('Stage migration T5'), 'its history keeps the original stage changes, labelled as retired, plus the migration step');
  const fern = await h.ent('opportunity:fernhill-fleet'), brit = await h.ent('opportunity:brightwell-reorder');
  ok(fern.stage === 'Closed Won' && fern.close_date === '2026-12-20' && brit.stage === 'Closed Won' && brit.close_date === '2026-12-18', 'Closed Won deals keep their status and close dates');
  const lost = await h.ent('opportunity:lantern-contract');
  ok(lost.stage === 'Closed Lost' && lost.close_date === '2026-11-28', 'Closed Lost deals keep their status and close dates');
  ok((await h.ents('opportunity')).every(o => SEVEN.includes(o.stage)), 'no opportunity is left on a retired stage');
  await h.nav('home');
  const acct = await h.ent('account:cobalt');
  ok(Number(acct.open_pipeline) === 22000, 'account open pipeline still counts the new open stages (Cobalt: 22,000)');
  // earlier pipeline reports still make sense: look back before the migration
  const times = await page.evaluate(() => window.crm.times());
  const before = times.filter(t => t < '2026-12-04T08:00Z').pop();
  await page.evaluate(t => { const el = document.getElementById('asof'); el.value = window.crm.times().indexOf(t); el.dispatchEvent(new Event('input')); }, before);
  ok((await h.text()).includes('retired stage, now Discovery'), 'looking back before the migration, the pipeline table still shows the old stage, labelled');
  ok(h.errors.length === 0, 'no page errors' + h.errors.join('|'));
  await h.ctx.close();
});

/* ============================ T6 ============================ */
block('T6: closing rules and reopening', async (b) => {
  const h = await fresh(b); const page = h.page;
  const OPP = 'opportunity:kestrel-fitout';           // at Negotiation, owned by Marcus; Dana can sign off
  await h.me('person:dana'); await h.open(OPP);
  await page.click('button[data-a=signoff]');
  let t = await h.toast();
  ok((await h.ent(OPP)).stage === 'Negotiation' && t.includes('PO number') && t.includes('accepted quote'), 'Closed Won with no PO and no accepted quote is refused, saying both are missing: ' + t);
  await h.me('person:marcus'); await h.open(OPP);
  await page.fill('[data-field=po_number]', 'PO-1'); await page.click('button[data-a=savefields]');
  await h.me('person:dana'); await h.open(OPP); await page.click('button[data-a=signoff]');
  t = await h.toast();
  ok((await h.ent(OPP)).stage === 'Negotiation' && t.includes('accepted quote') && !t.includes('PO number'), 'with a PO but no accepted quote it is still refused and names the quote: ' + t);
  // a quote that is only sent does not count
  await h.me('person:marcus');
  const q = await newQuote(h, OPP, { name: 'Fit-out', amount: '185000', discount: '0' });
  await page.click('button[data-a=qstatus][data-to=Sent]');
  await h.me('person:dana'); await h.open(OPP); await page.click('button[data-a=signoff]');
  ok((await h.ent(OPP)).stage === 'Negotiation', 'a quote that is only Sent does not satisfy the rule');
  await h.me('person:marcus'); await h.open(q.id); await page.click('button[data-a=qstatus][data-to=Accepted]');
  await h.me('person:dana'); await h.open(OPP); await page.click('button[data-a=signoff]');
  ok((await h.ent(OPP)).stage === 'Closed Won', 'with a PO number and an accepted quote it can be Closed Won');
  // closed lost
  const LOST = 'opportunity:cobalt-racks';
  await h.me('person:marcus'); await h.open(LOST);
  await page.click('button[data-a=stage][data-to="Closed Lost"]');
  ok((await h.ent(LOST)).stage !== 'Closed Lost' && (await h.toast()).includes('why the deal was lost'), 'Closed Lost with no reason is refused');
  await page.selectOption('[data-field=loss_reason]', 'Competitor');
  await page.click('button[data-a=stage][data-to="Closed Lost"]');
  ok((await h.ent(LOST)).stage !== 'Closed Lost' && (await h.toast()).includes('competitor'), 'reason Competitor with no competitor named is refused');
  await page.selectOption('[data-field=loss_reason]', 'Competitor'); await page.fill('[data-field=competitor]', 'Ridgeline Supply');
  await page.click('button[data-a=stage][data-to="Closed Lost"]');
  const lost = await h.ent(LOST);
  ok(lost.stage === 'Closed Lost' && lost.loss_reason === 'Competitor' && lost.competitor === 'Ridgeline Supply', 'with a listed reason and the competitor named it closes');
  await h.commit([{ entity: 'opportunity:brightwell-kiosks', attr: 'loss_reason', value: 'Because' }, { entity: 'opportunity:brightwell-kiosks', attr: 'stage', value: 'Closed Lost' }], 'free text');
  const free = await h.ent('opportunity:brightwell-kiosks');
  ok(free.stage !== 'Closed Lost', 'a reason outside the list is refused');
  // reopening
  await h.open(LOST);
  ok(await page.locator('button[data-a=reopen]').count() === 0, 'a rep sees no reopen button on a closed deal');
  const rep = await h.commit([{ entity: LOST, attr: 'stage', value: 'Prospecting' }, { entity: LOST, attr: 'reopened_by', value: 'person:marcus' }], 'rep reopen');
  ok(rep.held.length > 0 && (await h.ent(LOST)).stage === 'Closed Lost', 'a rep cannot reopen a closed opportunity (refused at the store door)');
  await h.me('person:aiko'); await h.open(LOST);
  await page.click('button[data-a=reopen]');
  const re = await h.ent(LOST);
  ok(re.stage === 'Prospecting' && re.reopened_by === 'person:aiko' && /^\d{4}-\d{2}-\d{2} \d{2}:\d{2}$/.test(re.reopened_at), 'Sales Operations can reopen it, recorded with who and when');
  ok((await h.text()).includes('Reopened by Aiko Brandt'), 'the deal page shows who reopened it');
  await h.open(OPP); await page.click('button[data-a=reopen]');
  ok((await h.ent(OPP)).stage === 'Negotiation', 'a Closed Won deal can be reopened by Sales Operations too');
  // existing closed deals still open and view
  for (const id of ['opportunity:fernhill-fleet', 'opportunity:brightwell-reorder', 'opportunity:lantern-contract']) {
    await h.open(id); ok((await h.text()).includes('Closed') && !(await h.text()).includes('Not in the store'), 'already-closed deal opens: ' + id);
  }
  ok(h.errors.length === 0, 'no page errors' + h.errors.join('|'));
  await h.ctx.close();
});

/* ============================ T7 ============================ */
block('T7: 10% threshold, VP above 25%, no self-approval', async (b) => {
  const h = await fresh(b); const page = h.page;
  const OPP = 'opportunity:brightwell-kiosks';
  await h.me('person:marcus');
  // before the effective date (1 April 2027) the old 15% rule holds
  await h.setDate('2027-03-15');
  const old12 = await newQuote(h, OPP, { name: 'Old 12', discount: '12' });
  ok((await h.text()).includes('No approval needed'), 'before 1 April a 12% quote needs no approval');
  const old30 = await newQuote(h, OPP, { name: 'Old 30', discount: '30' });
  ok((await h.text()).includes('Awaiting Sales manager approval') && !(await h.text()).includes('Regional VP approval'), 'before 1 April a 30% quote needs the manager only');
  await decide(h, old30.id, 'person:dana', 'Approved', 'old policy');
  // a manager voluntarily approves the 12% quote under the old rule
  await decide(h, old12.id, 'person:dana', 'Approved', 'fine');
  ok((await h.text()).includes('Approved'), 'a 12% quote can carry a manager approval from before the effective date');
  // after the effective date
  await h.setDate('2027-04-02'); await h.me('person:marcus');
  const new12 = await newQuote(h, OPP, { name: 'New 12', discount: '12' });
  ok((await h.text()).includes('Awaiting Sales manager approval') && await trySend(h, new12.id) === 'Draft', 'a 12% quote created after the effective date requires manager approval');
  await h.me('person:marcus');
  const new30 = await newQuote(h, OPP, { name: 'New 30', discount: '30' });
  ok((await h.text()).includes('Awaiting Sales manager approval'), 'a 30% quote starts with the manager step');
  // order: the VP cannot approve first, and cannot stand in for the manager
  await h.me('person:vera'); await h.open(new30.id);
  ok(await page.locator('button[data-a=decide]').count() === 0 && (await h.text()).includes('needs a Sales manager specifically'), 'the Regional VP cannot approve before (or in place of) the manager');
  await decide(h, new30.id, 'person:dana', 'Approved', 'manager ok');
  ok((await h.text()).includes('Awaiting Regional VP approval') && await trySend(h, new30.id) === 'Draft', 'after the manager it awaits the Regional VP and cannot be sent');
  await h.me('person:dana'); await h.open(new30.id);
  ok(await page.locator('button[data-a=decide]').count() === 0, 'the manager cannot also give the VP approval');
  await decide(h, new30.id, 'person:vera', 'Approved', 'VP ok');
  ok((await h.text()).includes('Approved') && await trySend(h, new30.id) === 'Sent', 'manager then Regional VP approval lets it be sent');
  // approved before the effective date stays approved
  ok(await trySend(h, old12.id) === 'Sent', 'a 12% quote approved before the effective date stays approved and can be sent');
  ok(await trySend(h, old30.id) === 'Sent', 'a 30% quote approved by the manager before the effective date needs no VP');
  await h.open(old12.id); await page.fill('[data-field=discount]', '13'); await page.click('button[data-a=savefields]');
  ok((await h.text()).includes('Awaiting Sales manager approval') && await trySend(h, old12.id) === 'Draft', 'editing the discount makes it need approval under the new rule');
  // manager-owned quote
  await h.me('person:dana');
  const own = await newQuote(h, 'opportunity:fernhill-fleet', { name: 'Dana 20', discount: '20' });
  await h.open(own.id);
  ok(await page.locator('button[data-a=decide]').count() === 0 && (await h.text()).includes('You cannot approve your own quote'), 'a manager cannot approve their own quote');
  const self = await h.page.evaluate(id => { const S = window.crm.state(); const r = window.crm.act(decisionRows(S.ents[id], 'person:dana', 'Sales manager', 'Approved', '', S), 'x'); return r.held.map(x => x.why).join(' '); }, own.id);
  ok(self.includes('own quote'), 'and the store refuses it');
  await h.me('person:lucas'); await h.nav('approvals'); ok(!(await h.text()).includes('Dana 20'), 'another manager outside the line does not get it');
  await h.me('person:vera'); await h.nav('approvals'); ok((await h.text()).includes('Dana 20'), 'it goes to the manager\'s own manager (Regional VP)');
  await decide(h, own.id, 'person:vera', 'Approved', 'escalated');
  ok((await h.ent(own.id)) && (await trySend(h, own.id)) === 'Sent', 'approved by the owner\'s manager, it can be sent');
  ok(h.errors.length === 0, 'no page errors' + h.errors.join('|'));
  await h.ctx.close();
});

/* ============================ T8 ============================ */
block('T8: pipeline as of a date', async (b) => {
  const h = await fresh(b); const page = h.page;
  await h.me('person:aiko');
  const today = await page.evaluate(() => window.crm.data.today);
  const yest = new Date(Date.parse(today) - 864e5).toISOString().slice(0, 10);
  const COBALT = 'opportunity:cobalt-racks';
  const before = await h.ent(COBALT);
  // change amount, close date and stage today (amount and dates are held facts, so Sales Ops resolves the conflict)
  await h.commit([{ entity: COBALT, attr: 'amount', value: '18000' }, { entity: COBALT, attr: 'close_date', value: '2027-02-15' }], 'reprice', { source: 'Resolved by Aiko Brandt', resolve: true });
  await h.commit([{ entity: COBALT, attr: 'stage', value: 'Solution Design' }], 'advance');
  ok((await h.ent(COBALT)).stage === 'Solution Design' && (await h.ent(COBALT)).amount === '18000', 'setup: amount and stage changed today');
  await h.commit([{ entity: 'opportunity:brand-new', attr: 'kind', value: 'opportunity' }, { entity: 'opportunity:brand-new', attr: 'name', value: 'Brand new today' }, { entity: 'opportunity:brand-new', attr: 'stage', value: 'Prospecting' }, { entity: 'opportunity:brand-new', attr: 'amount', value: '7000' }, { entity: 'edge:opportunity:brand-new:for_account', attr: 'from', value: 'opportunity:brand-new' }, { entity: 'edge:opportunity:brand-new:for_account', attr: 'kind', value: 'for_account' }, { entity: 'edge:opportunity:brand-new:for_account', attr: 'to', value: 'account:cobalt' }, { entity: 'edge:opportunity:brand-new:for_account', attr: 'rule', value: 'test' }], 'new');
  await h.nav('pipeline');
  const setDate = async (id, v) => { await page.fill('#' + id, v); await page.dispatchEvent('#' + id, 'change'); };
  await setDate('pa-a', yest);
  let rows = await page.$$eval('#pipe-opps tbody tr', r => r.map(x => [...x.children].map(c => c.textContent)));
  const old = rows.find(r => r[0] === 'Cobalt Lake display racks');
  ok(old && old[4] === '$22,000' && /Discovery|Qualification/.test(old[3]), 'as of yesterday Cobalt shows the old amount and stage: ' + JSON.stringify(old));
  ok(!rows.some(r => r[0] === 'Brand new today'), 'an opportunity created after the chosen date does not appear');
  await setDate('pa-a', today);
  rows = await page.$$eval('#pipe-opps tbody tr', r => r.map(x => [...x.children].map(c => c.textContent)));
  const nowRow = rows.find(r => r[0] === 'Cobalt Lake display racks');
  ok(nowRow && nowRow[4] === '$18,000' && nowRow[3] === 'Solution Design' && rows.some(r => r[0] === 'Brand new today'), 'as of today it shows the new values and the new opportunity');
  // totals equal the sum of the listed opportunities, for several dates
  for (const d of [yest, today, '2026-11-20', '2026-10-10', '2026-12-02']) {
    await setDate('pa-a', d);
    const res = await page.evaluate(() => {
      const g = [...document.querySelectorAll('#pipe-groups tbody tr')].filter(r => r.children.length === 4).map(r => [r.children[2].textContent, r.children[3].textContent]);
      const total = document.querySelector('#pipe-total-amount').textContent, count = document.querySelector('#pipe-total-count').textContent;
      const o = [...document.querySelectorAll('#pipe-opps tbody tr')].map(r => Number(r.children[4].textContent.replace(/[$,]/g, '') || 0));
      const sum = o.reduce((a, c) => a + c, 0);
      const gsum = g.reduce((a, c) => a + Number(c[1].replace(/[$,]/g, '') || 0), 0) - Number(total.replace(/[$,]/g, ''));
      return { total: Number(total.replace(/[$,]/g, '')), sum, n: o.length, count: Number(count), gsum };
    });
    ok(res.total === res.sum && res.count === res.n && res.gsum === 0, `totals match the listed opportunities as of ${d} (${res.n} opportunities, $${res.total})`);
  }
  await setDate('pa-a', '2026-10-10');
  ok(!(await page.textContent('#pipe-opps tbody')).includes('Brightwell pallet reorder') && (await page.$$('#pipe-opps tbody tr')).length === 0, 'a date before any data shows an empty pipeline');
  await setDate('pa-a', yest);
  const g = await page.textContent('#pipe-groups');
  ok(g.includes('North America') && g.includes('EMEA') && g.includes('APAC') && g.includes('Prospecting'), 'the report groups by territory and stage');
  // comparison
  const cmp = await page.textContent('#pipe-compare');
  ok(cmp.includes('Cobalt Lake display racks') && cmp.includes('close date moved out of the quarter') && cmp.includes('amount dropped') && cmp.includes('$22,000') && cmp.includes('$18,000'), 'the comparison lists the deal whose close date left the quarter and whose amount dropped');
  ok(!cmp.includes('Brand new today') && !cmp.includes('Pinecrest freight lanes'), 'and does not list opportunities that did not slip');
  // territory access applies to the report
  await h.me('person:ines'); await h.nav('pipeline');
  const emea = await page.textContent('#pipe-opps');
  ok(emea.includes('Pinecrest') && !emea.includes('Cobalt'), 'the report respects territory access');
  ok(h.errors.length === 0, 'no page errors' + h.errors.join('|'));
  await h.ctx.close();
});

/* ============================ T9 ============================ */
block('T9: Northwind pilot pricing exception', async (b) => {
  const h = await fresh(b); const page = h.page;
  const NW = 'opportunity:northwind-pilot';
  await h.setDate('2027-05-10');                       // after the 1 April policy, before 30 June
  await h.me('person:ines');
  const q38 = await newQuote(h, NW, { name: 'NW 38', discount: '38', amount: '90000', reason: 'Pilot per CRO' });
  let body = await h.text();
  ok(body.includes('Awaiting Sales manager approval') && !body.includes('Regional VP approval') && body.includes('Pricing exception') && body.includes('Carl Ames') && body.includes('2027-06-30'), 'a Northwind 38% quote needs only the manager and shows the exception, who authorised it and when it expires');
  await decide(h, q38.id, 'person:lucas', 'Approved', 'pilot');
  ok((await h.text()).includes('Approved') && await trySend(h, q38.id) === 'Sent', 'manager approval alone lets it be sent');
  await h.me('person:ines');
  const q45 = await newQuote(h, NW, { name: 'NW 45', discount: '45', amount: '90000' });
  await decide(h, q45.id, 'person:lucas', 'Approved', 'manager');
  body = await h.text();
  ok(body.includes('Awaiting Regional VP approval') && !body.includes('Pricing exception:') && await trySend(h, q45.id) === 'Draft', 'a Northwind 45% quote (above the 40% limit) follows manager then VP');
  await h.me('person:marcus');
  const k38 = await newQuote(h, 'opportunity:kestrel-fitout', { name: 'Kestrel 38', discount: '38' });
  await decide(h, k38.id, 'person:dana', 'Approved', 'mgr');
  ok((await h.text()).includes('Awaiting Regional VP approval') && !(await h.text()).includes('Pricing exception:'), 'a 38% quote for another account still needs the VP');
  await h.setDate('2027-07-01'); await h.me('person:ines');
  const late = await newQuote(h, NW, { name: 'NW late', discount: '38', amount: '90000' });
  await decide(h, late.id, 'person:lucas', 'Approved', 'mgr');
  ok((await h.text()).includes('Awaiting Regional VP approval') && !(await h.text()).includes('Pricing exception:'), 'a Northwind quote created after 30 June follows the normal chain');
  await h.open(q38.id);
  ok((await h.ent(q38.id)).quote_status === 'Sent' && (await h.text()).includes('Approved') && (await h.text()).includes('Pricing exception:'), 'the quote made under the exception stays approved, with the exception noted, after it expires');
  // the exceptions list
  await h.setDate('2027-05-12'); await h.me('person:fiona'); await h.nav('exceptions_p');
  body = await page.textContent('#exc-list');
  ok(body.includes('Northwind Grocers') && body.includes('40%') && body.includes('Carl Ames') && body.includes('2026-12-01 to 2027-06-30') && body.includes('Active'), 'Finance sees the active exception: account, limit, authoriser, dates');
  ok(body.includes('NW 38') && !body.includes('NW 45') && !body.includes('NW late') && !body.includes('Kestrel 38'), 'and only the quotes that used it');
  await h.setDate('2027-07-05'); await h.nav('exceptions_p');
  ok((await page.textContent('#exc-list')).includes('Expired'), 'after 30 June it shows as expired');
  // authorisation
  await h.me('person:marcus');
  const rep = await h.commit([{ entity: 'exception:x', attr: 'kind', value: 'exception' }, { entity: 'exception:x', attr: 'authorised_by', value: 'person:marcus' }, { entity: 'exception:x', attr: 'limit_pct', value: '60' }], 'rep exception');
  ok(rep.held.length > 0 && !(await h.ent('exception:x')), 'a rep cannot create an exception');
  await h.me('person:carl'); await h.nav('exceptions_p');
  await page.fill('#x-name', 'Cobalt trial'); await page.selectOption('#x-acc', 'account:cobalt'); await page.fill('#x-limit', '35'); await page.fill('#x-from', '2027-07-01'); await page.fill('#x-to', '2027-09-30'); await page.fill('#x-why', 'Trial');
  await page.click('button[data-a=newexc]');
  ok((await page.textContent('#exc-list')).includes('Cobalt trial'), 'the CRO can authorise a new exception');
  ok(h.errors.length === 0, 'no page errors' + h.errors.join('|'));
  await h.ctx.close();
});

/* ============================ T10 ============================ */
block('T10: Public Sector closing process', async (b) => {
  const h = await fresh(b); const page = h.page;
  const setBU = async (id, bu) => { await h.open(id); await page.selectOption('[data-field=business_unit]', bu); await page.click('button[data-a=savefields]'); };
  // commercial: moving to Proposal needs no legal review
  await h.me('person:marcus');
  await h.open('opportunity:cobalt-racks');
  for (const st of ['Solution Design', 'Proposal']) await page.click(`button[data-a=stage][data-to="${st}"]`);
  ok((await h.ent('opportunity:cobalt-racks')).stage === 'Proposal', 'a commercial opportunity can move to Proposal without legal review');
  // public sector: blocked until legal approves
  await setBU('opportunity:brightwell-kiosks', 'Public Sector');
  ok((await h.ent('opportunity:brightwell-kiosks')).business_unit === 'Public Sector', 'business unit set to Public Sector');
  for (const st of ['Discovery', 'Solution Design']) { await h.open('opportunity:brightwell-kiosks'); await page.click(`button[data-a=stage][data-to="${st}"]`); }
  await h.open('opportunity:brightwell-kiosks'); await page.click('button[data-a=stage][data-to=Proposal]');
  ok((await h.ent('opportunity:brightwell-kiosks')).stage === 'Solution Design' && (await h.toast()).includes('legal reviewer'), 'a Public Sector opportunity cannot move to Proposal without legal approval');
  ok(await page.locator('button[data-a=legal]').count() === 0, 'a rep cannot record the legal review');
  const rep = await h.commit([{ entity: 'opportunity:brightwell-kiosks', attr: 'legal_review', value: 'Approved' }, { entity: 'opportunity:brightwell-kiosks', attr: 'legal_reviewer', value: 'person:marcus' }], 'rep legal');
  ok(rep.held.length > 0 && !(await h.ent('opportunity:brightwell-kiosks')).legal_review, 'the store refuses a legal review from a non-legal user');
  await h.me('person:lena'); await h.open('opportunity:brightwell-kiosks');
  await page.fill('#lg-comment', 'Tender terms reviewed'); await page.click('button[data-a=legal][data-d=Approved]');
  const k = await h.ent('opportunity:brightwell-kiosks');
  ok(k.legal_review === 'Approved' && k.legal_reviewer === 'person:lena', 'a legal reviewer records approval');
  await h.me('person:marcus'); await h.open('opportunity:brightwell-kiosks'); await page.click('button[data-a=stage][data-to=Proposal]');
  ok((await h.ent('opportunity:brightwell-kiosks')).stage === 'Proposal', 'after approval it can move to Proposal');
  ok((await h.text()).includes('Lena Ortiz') && (await h.text()).includes('Tender terms reviewed'), 'the deal shows who approved and their comment');
  // closing: PS needs award reference not PO; commercial still needs PO
  const WON = 'opportunity:kestrel-fitout';
  await setBU(WON, 'Public Sector');
  await newQuote(h, WON, { name: 'Kestrel PS', amount: '185000', discount: '0' });
  const qid = (await h.ents('quote')).find(q => q.name === 'Kestrel PS').id;
  await page.click('button[data-a=qstatus][data-to=Sent]'); await page.click('button[data-a=qstatus][data-to=Accepted]');
  await h.me('person:dana'); await h.open(WON); await page.click('button[data-a=signoff]');
  ok((await h.ent(WON)).stage === 'Negotiation' && (await h.toast()).includes('contract award reference') && !(await h.toast()).includes('PO number'), 'Public Sector Closed Won is refused without an award reference, and does not ask for a PO');
  await h.me('person:marcus'); await h.open(WON); await page.fill('[data-field=award_reference]', 'AWD-2027-114'); await page.click('button[data-a=savefields]');
  await h.me('person:dana'); await h.open(WON); await page.click('button[data-a=signoff]');
  ok((await h.ent(WON)).stage === 'Closed Won' && !(await h.ent(WON)).po_number, 'a Public Sector opportunity can be Closed Won with an award reference and no PO');
  const COM = 'opportunity:saltmarsh-dock';
  await h.me('person:ines'); await newQuote(h, COM, { name: 'Salt', amount: '38000', discount: '0' });
  await page.click('button[data-a=qstatus][data-to=Sent]'); await page.click('button[data-a=qstatus][data-to=Accepted]');
  await h.me('person:lucas'); await h.open(COM); await page.click('button[data-a=signoff]');
  ok((await h.ent(COM)).stage === 'Negotiation' && (await h.toast()).includes('PO number'), 'a commercial opportunity still requires a PO number');
  // switching business unit mid-life
  await h.me('person:ines');
  const PL = 'opportunity:pinecrest-lanes';
  const hist0 = (await page.evaluate(id => window.crm.data.store.filter(r => r.entity === id).length, PL));
  await setBU(PL, 'Public Sector');
  ok((await h.ent(PL)).stage === 'Proposal' && (await h.text()).includes('Public Sector') && (await h.text()).includes('Where each value came from'), 'switching Commercial to Public Sector does not block viewing the deal or its history');
  ok(await page.evaluate(([id, n]) => window.crm.data.store.filter(r => r.entity === id).length > n, [PL, hist0]), 'earlier history is kept (the change is added)');
  await page.click('button[data-a=stage][data-to="Solution Design"]');
  await page.click('button[data-a=stage][data-to=Proposal]');
  ok((await h.ent(PL)).stage === 'Solution Design', 'from then on the Public Sector legal-review rule applies');
  await h.open(PL); await page.selectOption('[data-field=business_unit]', 'Commercial'); await page.click('button[data-a=savefields]');
  await page.click('button[data-a=stage][data-to=Proposal]');
  ok((await h.ent(PL)).stage === 'Proposal', 'and switching back to Commercial removes it');
  ok(h.errors.length === 0, 'no page errors' + h.errors.join('|'));
  await h.ctx.close();
});

/* ============================ T11 ============================ */
block('T11: Sales Territory and Booking Entity', async (b) => {
  const h = await fresh(b); const page = h.page;
  // the shipped data has no opportunity Region values, so build the legacy picture the ticket describes through the store
  await h.me('person:aiko');
  const legacy = async (id, value, source) => h.commit([{ entity: id, attr: 'region', value }], 'legacy region', { source });
  await legacy('opportunity:fernhill-fleet', 'EMEA', 'Page: Fiona Grant');
  await legacy('opportunity:brightwell-reorder', 'North America', 'Page: Aiko Brandt');
  await legacy('opportunity:saltmarsh-dock', 'APAC', 'Page: Aiko Brandt');
  await legacy('opportunity:pinecrest-lanes', 'EMEA', 'CRM export');
  ok((await h.ent('opportunity:fernhill-fleet')).region === 'EMEA', 'setup: legacy Region values exist');
  await h.open('opportunity:fernhill-fleet');
  ok((await page.textContent('#sales-territory')).includes('North America'), 'Sales Territory follows the account (North America)');
  ok((await page.textContent('#booking-entity')).includes('EMEA') && (await page.textContent('#orig-region')).includes('EMEA'), 'a Region last set by Finance shows as Booking Entity, and the original value is kept');
  await h.open('opportunity:brightwell-reorder');
  ok((await page.textContent('#sales-territory')).includes('North America') && (await page.textContent('#booking-entity')).includes('not set') && (await page.textContent('#orig-region')).includes('North America'), 'a Region last set by Sales Ops shows as Sales Territory');
  ok((await h.text()).includes('Region'), 'the original Region value and its change history stay on the record');
  const histHas = await page.evaluate(() => window.crm.data.store.filter(r => r.entity === 'opportunity:fernhill-fleet' && r.attr === 'region').map(r => r.source));
  ok(histHas.includes('Page: Fiona Grant'), 'the Region change history is in the store (source Fiona Grant)');
  // review list
  await h.nav('regions');
  const rev = await page.textContent('#region-review');
  ok(rev.includes('Saltmarsh dock kits') && rev.includes('Pinecrest freight lanes') && !rev.includes('Fernhill') && !rev.includes('Brightwell pallet'), 'values that cannot be assigned with confidence are in the review list');
  // editing rights
  await h.me('person:marcus'); await h.open('opportunity:brightwell-reorder');
  ok(await page.locator('#bk-input').count() === 0, 'a rep gets no Booking Entity input');
  const rep = await h.commit([{ entity: 'opportunity:brightwell-reorder', attr: 'booking_entity', value: 'Canada' }], 'rep booking');
  ok(rep.held.length > 0 && !(await h.ent('opportunity:brightwell-reorder')).booking_entity, 'the store refuses a rep editing Booking Entity');
  const ops = await h.commit([{ entity: 'opportunity:brightwell-reorder', attr: 'booking_entity', value: 'Canada' }], 'ops booking');
  ok(ops.held.length > 0, 'Sales Ops cannot set it either (Finance only)');
  await h.me('person:fiona'); await h.open('opportunity:brightwell-reorder');
  await page.fill('#bk-input', 'United States'); await page.click('button[data-a=savebook]');
  ok((await h.ent('opportunity:brightwell-reorder')).booking_entity === 'United States', 'Finance can edit Booking Entity on a Closed Won deal');
  ok((await h.ent('opportunity:fernhill-fleet')).booking_entity === undefined, 'and nothing else about the deal changed');
  // reports
  await h.nav('reports');
  const com = await page.textContent('#rep-commission'), rev2 = await page.textContent('#rep-revenue');
  ok(com.includes('North America') && com.includes('Fernhill fleet outfitting') && com.includes('Brightwell pallet reorder'), 'the commission report groups by Sales Territory');
  ok(rev2.includes('EMEA') && rev2.includes('United States') && rev2.includes('Fernhill fleet outfitting'), 'the revenue report groups by Booking Entity');
  const rowFor = (t, name) => page.$$eval(`#${t} tbody tr`, (r, name) => r.filter(x => x.textContent.includes(name)).map(x => x.children[0].textContent), name);
  const c = await rowFor('rep-commission', 'Fernhill fleet'), r2 = await rowFor('rep-revenue', 'Fernhill fleet');
  ok(c[0] === 'North America' && r2[0] === 'EMEA', 'one opportunity appears under different values: North America for commission, EMEA for revenue');
  ok(h.errors.length === 0, 'no page errors' + h.errors.join('|'));
  await h.ctx.close();
});

/* ============================ T12 ============================ */
block('T12: quarter-end CRO fast-track', async (b) => {
  const h = await fresh(b); const page = h.page; let body;
  const OPP = 'opportunity:brightwell-kiosks';
  // the window and due-date arithmetic
  const w = await page.evaluate(() => [lastTwoBusinessDays('2026-12-04'), lastTwoBusinessDays('2027-06-10'), lastTwoBusinessDays('2027-09-01'), inFastWindow('2027-06-29'), inFastWindow('2027-06-28'), reviewDue('2027-06-29')]);
  ok(JSON.stringify(w[0]) === '["2026-12-30","2026-12-31"]' && JSON.stringify(w[1]) === '["2027-06-29","2027-06-30"]' && JSON.stringify(w[2]) === '["2027-09-29","2027-09-30"]', 'last two business days: Dec 2026 (30, 31), Jun 2027 (29, 30), Sep 2027 (29, 30)');
  ok(w[3] === true && w[4] === false && w[5] === '2027-07-14', 'the 29th of June is in the window, the 28th is not; review is due 2027-07-14, 10 business days after quarter-end');
  const w2 = await page.evaluate(() => [lastTwoBusinessDays('2027-12-15'), lastTwoBusinessDays('2026-03-20')]);
  ok(JSON.stringify(w2[0]) === '["2027-12-30","2027-12-31"]' && JSON.stringify(w2[1]) === '["2026-03-30","2026-03-31"]', 'weekend quarter-ends: 2027-12-31 is a Friday; 2026-03-31 a Tuesday');
  const w3 = await page.evaluate(() => lastTwoBusinessDays('2028-09-10'));
  ok(JSON.stringify(w3) === '["2028-09-28","2028-09-29"]', 'when quarter-end is a Saturday (2028-09-30) the last two business days are Thu 28 and Fri 29');
  // another day: the CRO cannot skip the chain
  await h.setDate('2027-06-15'); await h.me('person:marcus');
  const q1 = await newQuote(h, OPP, { name: 'Normal day 30', discount: '30', amount: '50000' });
  await h.me('person:carl'); await h.open(q1.id);
  ok(await page.locator('button[data-a=fasttrack]').count() === 0 && (await h.text()).includes('only available on the last two business days'), 'on an ordinary day the CRO gets no fast-track');
  ok(await page.locator('button[data-a=decide]').count() === 0, 'and cannot approve in the normal chain either');
  const sneak = await page.evaluate(id => { const S = window.crm.state(); const r = window.crm.act(fastTrackRows(S.ents[id], 'person:carl', S, 'skip', window.crm.data.today), 'x'); return r.held.map(x => x.why).join(' '); }, q1.id);
  ok(sneak.includes('last two business days') && (await h.text()).includes('Awaiting Sales manager approval'), 'the store refuses a fast-track on that day; the quote still awaits the manager');
  // on the last-but-one business day
  await h.setDate('2027-06-29'); await h.me('person:marcus');
  const q2 = await newQuote(h, OPP, { name: 'Quarter end 30', discount: '30', amount: '50000', reason: 'Customer travelling' });
  ok((await h.text()).includes('Awaiting Sales manager approval'), 'a 30% quote needs manager then VP');
  await h.me('person:carl'); await h.open(q2.id);
  await page.fill('#ft-comment', 'Deal slipping'); await page.click('button[data-a=fasttrack]');
  body = await h.text();
  ok(body.includes('Quarter-end fast-track') && body.includes('Carl Ames') && /\d{4}-\d{2}-\d{2} \d{2}:\d{2}/.test(await page.textContent('#ft-banner')), 'the CRO approves in one step; the quote says Quarter-end fast-track with the CRO\'s name and the time');
  ok((await h.text()).includes('Approved') && await trySend(h, q2.id) === 'Sent', 'both steps are covered and the quote can be sent');
  // a second one, different day in the window
  await h.setDate('2027-06-30'); await h.me('person:marcus');
  const q3 = await newQuote(h, OPP, { name: 'Last day 18', discount: '18', amount: '20000' });
  await h.me('person:carl'); await h.open(q3.id); await page.click('button[data-a=fasttrack]');
  ok((await h.text()).includes('Quarter-end fast-track'), 'it also works on the last business day, for a quote that needed only the manager');
  // Finance review list
  await h.setDate('2027-07-02'); await h.me('person:fiona'); await h.nav('fasttrack');
  const pend = await page.textContent('#ft-pending');
  ok(pend.includes('Quarter end 30') && pend.includes('Last day 18') && pend.includes('2027-07-14') && !pend.includes('Normal day 30'), 'each fast-tracked quote is in the Finance review list with due date 2027-07-14');
  await page.fill('input[id^="rv-fasttrack"] >> nth=0', 'Discount justified');
  await page.click('button[data-a=review][data-d=Accepted] >> nth=0');
  await page.fill('input[id^="rv-fasttrack"] >> nth=0', 'Why so deep?');
  await page.click('button[data-a=review][data-d=Queried] >> nth=0');
  const rep = await page.textContent('table.ft-report[data-quarter="2027-Q2"]');
  ok(rep.includes('Quarter end 30') && rep.includes('30%') && rep.includes('$50,000') && rep.includes('2027-06-29') && rep.includes('Last day 18') && rep.includes('2027-06-30'), 'the report shows each quote with discount, amount and CRO approval date');
  ok(rep.includes('Accepted') && rep.includes('Queried') && rep.includes('Discount justified') && rep.includes('Fiona Grant'), 'and the Finance outcome with comment and reviewer');
  ok((await page.textContent('#ft-pending')).includes('Nothing waiting'), 'reviewed items leave the waiting list');
  await h.setDate('2027-08-01'); await h.me('person:marcus');
  const lateQ = await newQuote(h, OPP, { name: 'Ordinary', discount: '30', amount: '1000' });
  const repReview = await page.evaluate(() => { const f = Object.values(window.crm.state().ents).find(e => e.kind === 'fasttrack'); const r = window.crm.act([{ entity: f.id, attr: 'review_status', value: f.review_status === 'Accepted' ? 'Queried' : 'Accepted' }, { entity: f.id, attr: 'review_by', value: 'person:marcus' }], 'x'); return r.held.length; });
  ok(repReview > 0, 'a rep cannot record a Finance review');
  ok(h.errors.length === 0, 'no page errors' + h.errors.join('|'));
  await h.ctx.close();
});

/* ============================ T13 ============================ */
block('T13: enrichment feed does not override reps', async (b) => {
  const h = await fresh(b); const page = h.page;
  const GRACE = 'contact:grace-lee', PRIYA = 'contact:priya-nair';
  const load = async (csv) => { await h.nav('enrich'); await page.fill('#enr-text', csv); await page.click('button[data-a=enrich]'); return page.textContent('#enr-result'); };
  // a rep corrects Grace Lee's title by hand
  await h.me('person:ines'); await h.open(GRACE);
  await page.fill('[data-field=title]', 'VP Operations'); await page.click('button[data-a=savefields]');
  let g = await h.ent(GRACE);
  ok(g.title === 'VP Operations' && g._meta === undefined, 'the rep sets the title by hand');
  const src = await page.evaluate(() => window.crm.data.store.find(r => r.entity === 'contact:grace-lee' && r.attr === 'title' && !r.superseded_at).source);
  ok(src === 'Page: Ines Carvalho', 'the stored title comes from the rep (' + src + ')');
  // Marcus corrects Priya Nair (NA) too
  await h.me('person:marcus'); await h.open(PRIYA);
  await page.fill('[data-field=title]', 'Senior Buyer'); await page.click('button[data-a=savefields]');
  ok((await h.ent(PRIYA)).title === 'Senior Buyer', 'a second rep correction (Priya Nair)');
  // the feed arrives
  await h.me('person:aiko');
  const res = await load('email,name,title,phone,mobile\ngrace.lee@acme.example,Grace Lee,Operations Manager,+44 20 5550 0166,\nhelen.ruiz@brightwell-pack.example,Helen Ruiz,Procurement Lead,+1 555 0142,+1 555 0300\npriya.nair@fernhill-trail.example,Priya Nair,Head of Buying,,\nunknown.person@nowhere.example,Unknown Person,Director,,\n');
  g = await h.ent(GRACE);
  ok(g.title === 'VP Operations' && (await h.ent(PRIYA)).title === 'Senior Buyer', 'the rep\'s values stay after the feed is loaded');
  ok(res.includes('Held for a person to decide'), 'the disagreement is reported as held');
  ok(res.includes('Agrees with the stored value') && res.includes('Filled an empty field') && (await h.ent('contact:helen-ruiz')).mobile === '+1 555 0300', 'a row that agrees, or fills an empty field, loads normally (Helen Ruiz mobile filled)');
  ok(res.includes('No matching contact'), 'an unmatched row is reported, not lost');
  // listed for a person with both values and sources
  await h.nav('exceptions');
  let ex = await h.text();
  ok(ex.includes('Grace Lee') && ex.includes('VP Operations') && ex.includes('Page: Ines Carvalho') && ex.includes('Operations Manager') && ex.includes('Enrichment feed'), 'the disagreement is listed with both values and where each came from');
  const before = await page.locator('button[data-a=resolve]').count();
  await load('email,name,title\ngrace.lee@acme.example,Grace Lee,Operations Manager\n');
  await h.nav('exceptions');
  ok((await page.locator('button[data-a=resolve]').count()) === before, 'loading the same row again does not duplicate the pending decision');
  // resolve one way: use the feed's value
  await h.me('person:lucas'); await h.nav('exceptions');
  await page.locator('div.card', { hasText: 'Grace Lee' }).locator('button[data-a=resolve][data-how=held]').click();
  g = await h.ent(GRACE);
  ok(g.title === 'Operations Manager', 'choosing the feed value makes the contact show it');
  // resolve the other way: keep the rep's value
  await h.me('person:dana'); await h.nav('exceptions');
  await page.locator('div.card', { hasText: 'Priya Nair' }).locator('button[data-a=resolve][data-how=current]').click();
  ok((await h.ent(PRIYA)).title === 'Senior Buyer', 'keeping the rep value leaves the contact showing it');
  await h.me('person:aiko'); await h.nav('exceptions');
  const done = await page.textContent('#resolved-list');
  ok(done.includes('Grace Lee') && done.includes('Lucas Meyer') && done.includes('Used the held value') && done.includes('Priya Nair') && done.includes('Dana Whitlock') && done.includes('Kept the current value'), 'each resolution records who decided and when');
  ok(/\d{4}-\d{2}-\d{2} \d{2}:\d{2}/.test(done), 'with a timestamp');
  await h.open(GRACE);
  ok((await h.text()).includes('Resolved by Lucas Meyer'), 'the contact history shows who decided');
  // a rep can correct a value the feed set, and the feed does not undo it silently
  await h.me('person:aiko');
  await load('email,name,title\ngrace.lee@acme.example,Grace Lee,Operations Manager\n');
  await h.me('person:ines'); await h.open(GRACE);
  await page.fill('[data-field=title]', 'Chief Operating Officer'); await page.click('button[data-a=savefields]');
  await h.me('person:aiko');
  await load('email,name,title\ngrace.lee@acme.example,Grace Lee,Head of Operations\n');
  ok((await h.ent(GRACE)).title === 'Chief Operating Officer', 'a later feed row with another title does not undo the rep again');
  ok(h.errors.length === 0, 'no page errors' + h.errors.join('|'));
  await h.ctx.close();
});

/* ============================ runner ============================ */
(async () => {
  const browser = await chromium.launch();
  const only = process.argv[2];
  for (const [name, fn] of blocks) {
    if (only && !name.startsWith(only)) continue;
    console.log(name);
    try { await fn(browser); } catch (e) { fail++; console.log('  FAIL block threw: ' + e.message.split('\n')[0]); }
  }
  await browser.close();
  console.log(`\n${pass} passed, ${fail} failed (maintenance checks)`);
  process.exit(fail ? 1 : 0);
})();
