const {chromium}=require('playwright');
(async()=>{const b=await chromium.launch();const p=await b.newPage();
await p.goto('file:///home/user/score/crm/Y/out/app.html');await p.waitForTimeout(500);
await p.click('nav >> text=/Deals|Opportunities/i');
const rows=await p.$$eval('[data-open]',e=>e.map(x=>x.dataset.open+'|'+x.textContent.replace(/\s+/g,' ').slice(0,90)));console.log(rows.join('\n'));
await b.close()})()
