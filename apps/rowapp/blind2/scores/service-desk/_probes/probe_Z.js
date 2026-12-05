const {chromium}=require('playwright');const path=require('path');
(async()=>{const b=await chromium.launch();const p=await b.newPage();const U='file://'+path.join(__dirname,'..','Z','index.html');
await p.goto(U);await p.evaluate(()=>localStorage.clear());await p.reload();
await p.click('[data-nav=inc]');await p.click('#newinc');await p.fill('#f-short','probe');await p.click('#save');
await p.fill('#q','probe');await p.click('#inctable tbody tr');
console.log('buttons from New:',await p.locator('[data-to]').allTextContents());
await p.click('[data-to="On Hold"]');console.log('On Hold with no reason ->',await p.textContent('#state'));
await p.click('[data-to="Resolved"]');console.log('Resolved with no notes/code ->',await p.textContent('#state'));
await p.click('[data-to="In Progress"]');console.log('Reopen Resolved->In Progress with no reason ->',await p.textContent('#state'));await p.click('[data-to="Resolved"]');console.log('buttons from Resolved:',await p.locator('[data-to]').allTextContents());
await p.selectOption('#f-prio','1');await p.click('[data-to="Closed"]');console.log('Closed immediately (no confirmation) ->',await p.textContent('#state'),'buttons:',await p.locator('[data-to]').count());
await p.click('#save');
const pr=await p.evaluate(()=>DB.inc.find(i=>i.short=='probe').prio);console.log('priority set freely on closed ticket ->',pr);
// D4 bypass via API? trans() callable
await p.fill('#q','probe');await p.click('#inctable tbody tr');await p.evaluate(()=>{const i=DB.inc.find(i=>i.short=='probe');trans(i.id,'In Progress')});console.log('trans() Closed->In Progress ->',await p.evaluate(()=>DB.inc.find(i=>i.short=='probe').state));
// changes/requests
await p.click('[data-nav=chg]');console.log('change row clickable/edit?',await p.locator('#chgtable tbody tr').first().getAttribute('onclick'));
// G2: tampered stored data
await p.evaluate(()=>{const d=JSON.parse(localStorage.getItem('helpline_itsm_v1'));d.inc[0].state='Pending Vendor';d.inc[0].cat='Hardwre';localStorage.setItem('helpline_itsm_v1',JSON.stringify(d))});
await p.reload();await p.click('[data-nav=inc]');console.log('tampered row:',await p.locator('#inctable tbody tr',{hasText:'Pending Vendor'}).count());
await p.screenshot({path:path.join(__dirname,'Z.png')});await b.close()})();
