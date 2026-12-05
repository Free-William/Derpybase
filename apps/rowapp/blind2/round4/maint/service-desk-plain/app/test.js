const {chromium}=require('playwright');const path=require('path');const assert=require('assert');
(async()=>{
 const b=await chromium.launch();const p=await b.newPage();const errs=[];p.on('pageerror',e=>errs.push(e.message));
 await p.goto('file://'+path.join(__dirname,'index.html'));
 const rows=()=>p.locator('#inctable tbody tr').count();
 // dashboard
 assert.equal(await p.textContent('#t-open'),'8');
 assert.equal(await p.textContent('#t-p1'),'1');
 // list
 await p.click('[data-nav=inc]');assert.equal(await rows(),10);
 await p.selectOption('#fstate','New');assert.equal(await rows(),4);
 await p.selectOption('#fstate','');await p.selectOption('#fprio','1');assert.equal(await rows(),1);
 await p.selectOption('#fprio','');
 await p.fill('#q','vpn');assert.equal(await rows(),1);await p.fill('#q','');
 await p.click('th[data-sort=prio]');assert.ok((await p.locator('#inctable tbody tr').first().textContent()).includes('P1'));
 // create validation
 await p.click('#newinc');await p.click('#save');assert.ok((await p.textContent('#err')).includes('required'));
 await p.fill('#f-short','Badge reader offline at lobby');await p.click('#save');assert.ok((await p.textContent('#err')).includes('Category'));await p.selectOption('#f-cat','Hardware');await p.selectOption('#f-subcat','Peripheral');await p.selectOption('#f-prio','1');await p.click('#save');
 assert.equal(await rows(),11);
 // workflow
 await p.fill('#q','Badge');await p.click('#inctable tbody tr');
 assert.equal(await p.textContent('#state'),'New');
 await p.click('[data-to="In Progress"]');assert.equal(await p.textContent('#state'),'In Progress');
 await p.fill('#f-note','Dispatched technician');await p.click('#addnote');
 assert.ok((await p.textContent('#notes')).includes('Dispatched technician'));
 await p.click('[data-to="Resolved"]');assert.ok((await p.textContent('#closeerr')).includes('Resolution method'));await p.selectOption('#f-resmethod','Rebooted');await p.click('[data-to="Resolved"]');await p.click('[data-to="Closed"]');
 assert.equal(await p.locator('[data-to]').count(),0);
 await p.click('text=Back');
 // persistence
 await p.reload();await p.click('[data-nav=inc]');assert.equal(await rows(),11);
 await p.click('[data-nav=dash]');assert.equal(await p.textContent('#t-open'),'8');
 // other modules
 await p.click('[data-nav=kb]');await p.fill('#kbq','vpn');assert.equal(await p.locator('.card').count(),1);
 await p.click('[data-nav=req]');assert.equal(await p.locator('#reqtable tbody tr').count(),4);
 p.once('dialog',d=>d.accept('Replacement keyboard'));await p.click('#new-req');assert.equal(await p.locator('#reqtable tbody tr').count(),5);
 await p.click('[data-nav=chg]');assert.equal(await p.locator('#chgtable tbody tr').count(),3);
 await p.click('[data-nav=ci]');assert.equal(await p.locator('#citable tbody tr').count(),5);
 assert.deepEqual(errs,[]);
 await b.close();console.log('ALL TESTS PASSED');
})().catch(e=>{console.error('FAIL',e);process.exit(1)});
