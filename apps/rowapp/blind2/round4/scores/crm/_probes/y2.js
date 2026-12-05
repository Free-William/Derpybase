const { chromium } = require('playwright');
const URL = 'file:///home/user/score4/crm/Y/app/index.html';
(async () => {
  const b = await chromium.launch(); const page = await (await b.newContext()).newPage();
  page.on('dialog', d => d.accept());
  await page.goto(URL);
  const st = () => page.evaluate(() => JSON.parse(localStorage.getItem('tidewater-crm-v1')));
  const go = h => page.evaluate(h => { location.hash = h; }, h);
  const as = u => page.selectOption('#who', u);
  const submit = () => page.click('#modal button[type=submit]');
  await as('u-ops'); await go('#/leads'); await page.click('#main button[data-act=convert][data-id=l4]');
  console.log('convert modal', await page.textContent('#cmatch')); await submit(); let s = await st(); console.log('accounts Bramblewood', s.accounts.filter(a=>a.name==='Bramblewood Foods').length);
  // lead with email equal to existing contact
  await page.evaluate(() => { const s = window.tidewater.state(); s.leads.push({id:'lx', firstName:'Mira', lastName:'Solano', company:'Bramblewood Foods', email:'mira.solano@bramblewood.example', status:'New'}); window.tidewater.save(); });
  await go('#/home'); await go('#/leads'); await page.click('#main button[data-act=convert][data-id=lx]'); await submit(); s = await st();
  console.log('Mira contacts after convert', s.contacts.filter(c=>c.email==='mira.solano@bramblewood.example').length);
  await as('u-rep-na'); await go('#/opps'); const before = (await st()).opps.length;
  await page.click('#main button[data-act=del][data-id=o4]'); console.log('rep delete closed-won opp: before', before, 'after', (await st()).opps.length, (await page.locator('#main .flash').count()) ? await page.locator('#main .flash').first().textContent() : '');
  await b.close();
})();
