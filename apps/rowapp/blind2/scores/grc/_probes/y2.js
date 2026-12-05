const {chromium}=require('playwright');
(async()=>{const b=await chromium.launch();const p=await b.newPage();
await p.goto('file:///home/user/score/grc/Y/index.html');
await p.click('[data-view="risks"]');await p.click('#newRisk');
await p.fill('input[name=title]','T');await p.fill('input[name=owner]','Same');await p.selectOption('select[name=status]','Accepted');await p.click('#saveRisk');
console.log(await p.locator('#main').innerText().then(t=>t.includes('Same')));
await b.close()})()
