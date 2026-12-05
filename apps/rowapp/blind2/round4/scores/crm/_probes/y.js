const { chromium } = require('playwright');
const URL = 'file:///home/user/score4/crm/Y/app/index.html';
(async () => {
  const b = await chromium.launch(); const page = await (await b.newContext()).newPage();
  page.on('pageerror', e => console.log('PAGEERR', e.message));
  page.on('dialog', d => d.accept());
  await page.goto(URL);
  const st = () => page.evaluate(() => JSON.parse(localStorage.getItem('tidewater-crm-v1')));
  const go = h => page.evaluate(h => { location.hash = h; }, h);
  const as = u => page.selectOption('#who', u);
  const fill = async (name, value) => { const el = page.locator(`#modal [name="${name}"]`); const tag = await el.evaluate(e => e.tagName); if (tag === 'SELECT') await el.selectOption(String(value)); else await el.fill(String(value)); };
  const submit = () => page.click('#modal button[type=submit]');
  const err = async () => (await page.locator('#modal .err').count()) ? page.textContent('#modal .err') : '(modal closed)';
  const flash = async () => (await page.locator('#main .flash').count()) ? page.locator('#main .flash').first().textContent() : '';
  const setDay = async d => { await as('u-ops'); await go('#/settings'); await page.fill('#demo-date', d); await page.click('#demo-save'); };
  await setDay('2027-04-10');
  // spoof: NA manager creates quote owned by NA rep on o1
  await as('u-mgr-na'); await go('#/opps/o1'); await page.click('#main button[data-act=new][data-obj=quotes]');
  await fill('name','Spoof'); await fill('listPrice', 50000); await fill('discount', 20); await fill('reason','x'); await fill('ownerId','u-rep-na'); await submit();
  console.log('spoof create err', await err());
  let q = (await st()).quotes.find(q => q.name === 'Spoof'); console.log('spoof status', q && q.status);
  await go('#/quotes/' + q.id); console.log('mgr decide btn', await page.locator('button[data-act=decide]').count());
  if (await page.locator('button[data-act=decide]').count()) { await page.click('button[data-act=decide]'); await page.fill('#dform [name=comment]','mine'); await page.click('#dapprove'); console.log('after', (await st()).quotes.find(x=>x.id===q.id).status); }
  // D6: rep edits closed won o4 amount
  await as('u-rep-na'); await go('#/opps/o4'); console.log('edit btn on closed', await page.locator('#main button[data-act=edit]').count());
  if (await page.locator('#main button[data-act=edit]').count()) { await page.click('#main button[data-act=edit]'); await fill('amount', 1); await submit(); console.log('closed edit err', await err(), 'amount', (await st()).opps.find(o=>o.id==='o4').amount); }
  // D6 delete account with opps
  await go('#/accounts'); const del = page.locator('#main button[data-act=del]'); console.log('delete buttons', await del.count());
  await page.evaluate(() => {}); 
  // duplicate account
  await go('#/accounts'); await page.click('#main button[data-act=new][data-obj=accounts]'); await fill('name','Bramblewood Foods'); await submit(); console.log('dup account err', await err(), 'count', (await st()).accounts.filter(a=>a.name==='Bramblewood Foods').length);
  // dup contact email
  await go('#/contacts'); await page.click('#main button[data-act=new][data-obj=contacts]'); await fill('firstName','D'); await fill('lastName','P'); await fill('email','mira.solano@bramblewood.example'); await submit(); console.log('dup contact err', await err(), 'count', (await st()).contacts.filter(a=>a.email==='mira.solano@bramblewood.example').length);
  // D1 convert l4 (Bramblewood) - links silently? convert lead with email of existing contact
  await as('u-ops'); await go('#/leads/l4'); const cbtn = page.locator('#main button[data-act=convert]'); console.log('convert btn', await cbtn.count());
  if (await cbtn.count()) { await cbtn.click(); console.log('convert modal', (await page.textContent('#cmatch'))); await submit(); const s = await st(); console.log('accounts Bramblewood', s.accounts.filter(a=>a.name==='Bramblewood Foods').length, 'contacts', s.contacts.length); }
  // G2 bad data on reload
  await page.evaluate(() => { const s = JSON.parse(localStorage.getItem('tidewater-crm-v1')); s.opps[1].stage = 'Verbal'; s.accounts[0].industry='Tech'; s.leads[0].source='EVT-NRF'; localStorage.setItem('tidewater-crm-v1', JSON.stringify(s)); });
  await page.reload(); const s2 = await st(); console.log('G2 after reload', s2.opps[1].stage, s2.accounts[0].industry, s2.leads[0].source);
  // T4 EMEA rep search / reports
  await as('u-rep-emea'); await go('#/accounts'); console.log('emea rep accounts rows', await page.locator('#main tbody tr[data-r]').count());
  await go('#/opps/o1'); console.log('direct link', (await page.textContent('#main')).slice(0,80));
  await b.close();
})();
