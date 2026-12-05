const {chromium}=require('playwright');
(async()=>{const b=await chromium.launch();const p=await b.newPage();
await p.goto('file:///home/user/score/grc/Z/out/app.html');await p.evaluate(()=>localStorage.clear());await p.reload();
await p.click('nav button[data-v="import"]');await p.fill('#imp_rows','entity,attr,value\ncontrol:c02,frequency,Hourly-ish');await p.click('#imp_run');
console.log((await p.innerText('#imp_result')).slice(0,250));
await p.click('nav button[data-v="audit"]');console.log((await p.innerText('#atable')).split('\n').slice(0,4).join(' | ').slice(0,300));
await p.evaluate(()=>window.bastion.open('risk:r05'));await p.waitForSelector('#ws.open');
console.log((await p.innerText('#ws')).match(/As signed[\s\S]{0,200}/)?.[0]);
console.log(await p.evaluate(()=>window.bastion.core.times().length));
await b.close()})()
