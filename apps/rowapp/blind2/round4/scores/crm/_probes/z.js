const { chromium } = require('playwright');
const URL = 'file:///home/user/score4/crm/Z/app/out/app.html';
(async () => {
  const b = await chromium.launch(); const page = await (await b.newContext({ viewport: { width: 1440, height: 950 } })).newPage();
  page.on('pageerror', e => console.log('PAGEERR', e.message));
  await page.goto(URL); await page.addStyleTag({ content: '#toast{pointer-events:none}' });
  const as = p => page.selectOption('#me', p);
  const go = v => page.click(`nav button[data-v=${v}]`);
  const toast = () => page.textContent('#toast');
  const st = (id, a) => page.evaluate(([id, a]) => (window.crmState().ents[id] || {})[a], [id, a]);
  const ents = f => page.evaluate(f => Object.values(window.crmState().ents).filter(new Function('e', 'return ' + f)), f);
  const commit = (rows, me, source) => page.evaluate(([rows, me, source]) => { const r = window.crmCore.commit(rows, { source: source || ('Derpy CRM page (x)'), origin: 'supplied', me, label: 'probe' }); window.crmRefresh(); return { held: r.held.map(x => x.code + ': ' + x.why), refused: r.refused } }, [rows, me, source]);
  // quote 20% approved, sent, then repriced
  await as('person:mina');
  const newQuote = async (disc) => { await go('opps'); await page.locator('tr[data-open]', { hasText: 'Brightwater scheduling pilot' }).first().click();
    await page.fill('#q_disc', String(disc)); await page.fill('#q_reason', 'x'); await page.click('[data-act=newquote]'); await page.click('#wsin [data-act=close]');
    const qs = await ents(`e.kind=='quote'&&e.quote_discount=='${disc}'`); return qs[qs.length - 1].id; };
  const openQ = async id => { await go('quotes'); await page.locator('tr[data-open="' + id + '"]').click(); await page.waitForSelector('#ws.open'); };
  const q = await newQuote(20); await openQ(q); await page.click('#wsin [data-act=qsubmit]'); await page.click('#wsin [data-act=close]');
  await as('person:jun'); await openQ(q); await page.fill('#q_comment', 'ok'); await page.click('#wsin [data-act=qapprove]'); await page.click('#wsin [data-act=close]');
  await as('person:mina'); await openQ(q); await page.click('#wsin [data-act=qsend]'); console.log('status after send', await st(q, 'status'));
  console.log('disc input shown when Sent', await page.locator('#q_disc').count());
  console.log('gate reprice Sent quote:', JSON.stringify(await commit([{ entity: q, attr: 'quote_discount', value: '35' }], 'person:mina')), await st(q, 'status'), 'approval_ok', await st(q, 'approval_ok'));
  await page.click('#wsin [data-act=close]'); await openQ(q);
  const acc = await page.locator('#wsin [data-act=qaccept]').count(); console.log('accept button', acc);
  if (acc) { await page.click('#wsin [data-act=qaccept]'); console.log('after accept', await st(q, 'status'), await toast()); }
  await page.click('#wsin [data-act=close]');
  // closed won opp: rep edit
  const cw = await ents("e.kind=='opp'&&e.status=='Closed won'"); console.log('closed won', cw.map(o => [o.id, o.owner, o.amount, o.sales_territory]));
  const o = cw[0]; const terrRep = { EMEA: 'person:mina', 'North America': 'person:leo', APAC: 'person:priya' }[o.sales_territory];
  console.log('D6 rep edit closed won amount:', JSON.stringify(await commit([{ entity: o.id, attr: 'amount', value: '1' }], terrRep)));
  const op = (await ents("e.kind=='opp'&&e.open=='yes'&&e.owner=='person:mina'"))[0];
  if (op) console.log('D5 rep transfer opp owner:', JSON.stringify(await commit([{ entity: op.id, attr: 'owner', value: 'person:leo' }], 'person:mina')), await st(op.id, 'owner'));
  console.log('G2 bad stage:', JSON.stringify(await commit([{ entity: op.id, attr: 'status', value: 'Verbal' }], 'person:sam')));
  console.log('G1 other source amount:', JSON.stringify(await commit([{ entity: op.id, attr: 'amount', value: '777' }], 'person:sam', 'Partner portal')), await st(op.id, 'amount'));
  // convert lead into dup account
  const acct = (await ents("e.kind=='account'"))[0]; const con = (await ents("e.kind=='contact'&&e.email"))[0];
  const lid = 'lead:probe'; console.log('lead', JSON.stringify(await commit([{ entity: lid, attr: 'kind', value: 'lead' }, { entity: lid, attr: 'name', value: con.name }, { entity: lid, attr: 'status', value: 'New' }, { entity: lid, attr: 'owner', value: 'person:sam' }, { entity: lid, attr: 'company', value: acct.name }, { entity: lid, attr: 'email', value: con.email }], 'person:sam')));
  console.log(JSON.stringify(await commit([{ entity: lid, attr: 'status', value: 'Working' }], 'person:sam')), JSON.stringify(await commit([{ entity: lid, attr: 'status', value: 'Qualified' }], 'person:sam')));
  await as('person:sam'); await page.evaluate(id => window.location.hash = '#rec/' + id, lid); await page.waitForSelector('#ws.open');
  console.log('convert select default', await page.locator('#cv_acct').evaluate(e => e.value).catch(() => 'none'));
  await page.click('#wsin [data-act=convert]'); console.log(await toast());
  console.log('accounts named', acct.name, (await ents(`e.kind=='account'&&e.name==${JSON.stringify(acct.name)}`)).length, 'contacts with email', (await ents(`e.kind=='contact'&&e.email==${JSON.stringify(con.email)}`)).length);
  await b.close();
})();
