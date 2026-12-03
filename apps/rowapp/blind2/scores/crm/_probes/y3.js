const {chromium}=require('playwright');
(async()=>{const b=await chromium.launch();const p=await b.newPage();
await p.goto('file:///home/user/score/crm/Y/out/app.html');await p.waitForTimeout(500);
await p.selectOption('#me','person:ines');
await p.click('nav >> text=/Deals|Opportunities/i');await p.click('[data-open="opportunity:brightwell-reorder"]');
const ins=p.locator('#oppForm input');console.log(await ins.count());
await ins.nth(1).fill('99999');await p.click('[data-a=savefields]');await p.waitForTimeout(300);
console.log(await p.$$eval('.toast',e=>e.map(x=>x.textContent)), await p.$eval('h1',e=>e.textContent), await p.locator('#oppForm input').nth(1).inputValue());
// source from other source conflict: edit close date as person where source != current
console.log((await p.$$eval('.hist',e=>e.map(x=>x.textContent.slice(0,300)))).join());
await b.close()})()
