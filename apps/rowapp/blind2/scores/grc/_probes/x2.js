const {chromium}=require('playwright');
(async()=>{const b=await chromium.launch();const p=await b.newPage();
await p.goto('file:///home/user/score/grc/X/index.html');await p.evaluate(()=>grc.reset());
const tab=n=>p.click(`nav button[data-tab="${n}"]`);
await tab('risk');await p.click('tr[data-open="RSK-003"]');
const row=f=>p.locator(`#detail tr[data-field="${f}"]`);
await row('status').locator('select').selectOption('Accepted');await row('status').locator('button').click();
console.log('status after:',(await row('status').locator('.v').innerText()), '| flash', await p.locator('.flash,#flash').first().innerText().catch(()=>''));
await tab('control');await p.click('tr[data-open="CTL-005"]');
await row('status').locator('select').selectOption('Retired');await row('status').locator('button').click();
console.log('ctl status:',(await row('status').locator('.v').innerText()));
await tab('finding');await p.click('tr[data-open="FND-002"]');
await row('status').locator('select').selectOption('Closed');await row('status').locator('button').click();
console.log('fnd status:',(await row('status').locator('.v').innerText()));
await tab('import');await p.click('#imp-go');console.log(await p.innerText('body').then(t=>t.match(/Import result.*/)));
await b.close()})()
