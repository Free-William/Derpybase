const {chromium}=require('playwright');
(async()=>{const b=await chromium.launch();const p=await b.newPage();
await p.goto('file:///home/user/score/crm/Z/index.html');await p.waitForTimeout(400);
await p.click('[data-act=nav][data-view=import]');
await p.fill('#import-form [name=csv]','name,industry\nImpA,Retail\nImpA,Software\nImpB,Bogus');
await p.click('#import-form button');await p.waitForTimeout(200);
console.log((await p.$eval('.notice',e=>e.textContent)));
await p.click('[data-act=nav][data-view=review]');
console.log((await p.$eval('main',e=>e.innerText.slice(0,700).replace(/\n/g,' / '))));
await b.close()})()
