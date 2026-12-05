const assert=require('assert');const {run,H}=require('./h');
run('T9',async p=>{
 const D=24*H,START=Date.parse('2026-12-07T00:00:00Z');
 const as=u=>p.selectOption('#whoami',u);
 const submit=async(forP)=>{await p.click('[data-nav=req]');await p.click('#new-access');await p.selectOption('#r-for',forP);await p.fill('#r-why','Finance systems');await p.click('#r-submit');return p.textContent('h2');};
 await p.at(START+2*D);await as('Sofia Brandt');
 await submit('Dana Whitfield');assert.equal(await p.textContent('#rstate'),'Approved');
 const ex=await p.textContent('#exemption');assert.ok(ex.includes('EX1')&&ex.includes('CIO')&&ex.includes('2027-01-06'));
 assert.ok((await p.textContent('#reqapprovals')).includes('Exempted'));
 await submit('Maren Okafor');assert.equal(await p.textContent('#rstate'),'Awaiting Manager Approval');
 // after window -> designated approver (CEO)
 await p.at(START+30*D+H);const late=await submit('Dana Whitfield');assert.equal(await p.textContent('#rstate'),'Awaiting Manager Approval');
 assert.ok((await p.textContent('#approver')).includes('Luca Ferrante (designated approver'));
 await as('Luca Ferrante');await p.evaluate(id=>go('req',id),late);assert.equal(await p.locator('[data-act=approve]').count(),1);
 // admin list
 await as('Rafael Ibarra');assert.equal(await p.locator('[data-nav=adm]').count(),0);
 await as('Greta Solheim');await p.click('[data-nav=adm]');const row=await p.textContent('#exctable tr[data-id=EX1]');
 assert.ok(row.includes('Dana Whitfield')&&row.includes('CIO')&&row.includes('Expired')&&row.includes('no line manager'));
 await p.fill('#ex-reason','Covering secondment');await p.fill('#ex-by','CIO');await p.fill('#ex-start','2027-01-06');await p.fill('#ex-days','10');await p.click('#ex-add');
 assert.ok((await p.textContent('#exctable tr[data-id=EX2] .st')).includes('Active'));
});
