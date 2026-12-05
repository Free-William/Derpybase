const assert=require('assert');const {run}=require('./h');
run('T4',async p=>{
 await p.evaluate(()=>{DB.inc[1].group='Partner Desktop';DB.inc[1].ci='LT-4471';DB.inc[4].group='HR';DB.req[0].group='Partner Desktop';save();});
 const ids=await p.evaluate(()=>[DB.inc[1].id,DB.inc[0].id]);
 await p.selectOption('#whoami','Pat Kowalski');
 assert.equal(await p.locator('[data-nav=chg]').count(),0,'no Changes menu');
 assert.equal(await p.textContent('#t-open'),'1');
 await p.click('[data-nav=inc]');assert.equal(await p.locator('#inctable tbody tr').count(),1);
 await p.fill('#q','VPN');assert.equal(await p.textContent('#inctable tbody'),'No records');await p.fill('#q','');
 await p.click('#inctable tbody tr');await p.click('[data-to="In Progress"]');assert.equal(await p.textContent('#state'),'In Progress');
 await p.evaluate(id=>{location.hash='#inc/'+id},ids[1]);await p.waitForSelector('#denied');assert.ok((await p.textContent('#denied')).includes('do not have access'));
 await p.evaluate(()=>{location.hash='#chg'});await p.waitForSelector('#denied');
 assert.equal(await p.evaluate(()=>{chgAct(DB.chg[2].id,'lead-approve');return DB.chg[2].approvals.length}),0);
 await p.click('[data-nav=req]');assert.equal(await p.locator('#reqtable tbody tr').count(),1);
 await p.click('[data-nav=ci]');assert.equal(await p.locator('#citable tbody tr').count(),1);assert.equal(await p.locator('#newci').count(),0);
 await p.click('#citable tbody tr');assert.ok(await p.isDisabled('#ci-location'));assert.ok(!(await p.isVisible('#cisave')));
 assert.equal(await p.evaluate(()=>{const n=DB.ci.length;saveCi('new');return DB.ci.length-n}),0);
 await p.evaluate(()=>{location.hash='#ci/new'});await p.waitForSelector('#denied');
 // internal agent unchanged
 await p.selectOption('#whoami','Rafael Ibarra');await p.click('[data-nav=inc]');assert.equal(await p.locator('#inctable tbody tr').count(),10);
 assert.equal(await p.locator('[data-nav=chg]').count(),1);
});
