const {chromium}=require('playwright');
(async()=>{const b=await chromium.launch();const p=await b.newPage();
await p.goto('file:///home/user/score3/crm/V/app/out/app.html');await p.waitForTimeout(500);
await p.evaluate(()=>window.anchorpoint.view('history'));console.log((await p.innerText('#main')).slice(0,700));
await p.evaluate(()=>window.anchorpoint.view('holds'));console.log((await p.innerText('#main')).slice(0,1500));
const r=await p.evaluate(()=>window.anchorpoint.core.commit([{entity:'account:quill',attr:'industry',value:'Mining'}],{source:'probe',me:'user:dev',label:'x'}));console.log(JSON.stringify(r).slice(0,300));
await b.close()})();
