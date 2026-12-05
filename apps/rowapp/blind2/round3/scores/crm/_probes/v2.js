const {chromium}=require('playwright');
(async()=>{const b=await chromium.launch();const p=await b.newPage({viewport:{width:1400,height:1000}});
await p.goto('file:///home/user/score3/crm/V/app/out/app.html');await p.waitForTimeout(500);
const toast=async()=>(await p.innerText('#toast')).trim();
const click=(sel)=>p.evaluate(s=>document.querySelector(s).click(),sel);
const set=(f,v)=>p.evaluate(([f,v])=>{document.querySelector('#wsin [data-f='+f+']').value=v},[f,v]);
await p.evaluate(()=>window.anchorpoint.open('opportunity:kestrel-seats'));
await set('contract_signed','Yes');await set('discount_pct','20');
await click('[data-a=move][data-to="Closed Won"]');await p.waitForTimeout(150);console.log('disc20 no approver:',await toast());
await set('approved_by','user:dev');await click('[data-a=move][data-to="Closed Won"]');await p.waitForTimeout(150);console.log('disc20 approver=owner:',await toast());
await set('approved_by','user:noor');await click('[data-a=move][data-to="Closed Won"]');await p.waitForTimeout(150);console.log('disc20 approver=noor:',await toast());
// edit discount after Closed Won
await p.evaluate(()=>window.anchorpoint.open('opportunity:kestrel-seats'));await set('discount_pct','50');await click('#wsin [data-a=save]');await p.waitForTimeout(150);console.log('edit after win:',await toast());
await b.close()})();
