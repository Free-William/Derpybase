const {chromium}=require('playwright');
(async()=>{const b=await chromium.launch();const p=await b.newPage();
await p.goto('file:///home/user/score/grc/X/index.html');await p.evaluate(()=>grc.reset());
await p.click('nav button[data-tab="risk"]').catch(async e=>console.log('tabs',await p.$$eval('nav button',x=>x.map(y=>y.dataset.tab))));
console.log(await p.$$eval('nav button',x=>x.map(y=>y.dataset.tab)));
await p.click('tr[data-open="RSK-003"]');
console.log((await p.innerText('#detail')).slice(0,800));
console.log(await p.$$eval('#detail button, #detail input, #detail select',x=>x.map(y=>y.outerHTML.slice(0,100))));
// import acceptance of risk with no owner / rationale
await p.click('nav button[data-tab="import"]').catch(()=>{});
console.log(await p.$$eval('nav button',x=>x.map(y=>y.dataset.tab)));
await b.close()})()
