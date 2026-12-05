const assert=require('assert');const {run,H}=require('./h');
run('T7',async p=>{
 const MON=Date.parse('2026-12-07T09:00:00Z');await p.at(MON);
 const as=u=>p.selectOption('#whoami',u);
 const submit=async(forP,why)=>{await p.click('[data-nav=req]');await p.click('#new-access');await p.selectOption('#r-for',forP);await p.fill('#r-why',why);await p.click('#r-submit');return (await p.textContent('h2'));};
 await as('Maren Okafor');const r1=await submit('Maren Okafor','Month-end close');
 assert.equal(await p.textContent('#rstate'),'Awaiting Manager Approval');assert.ok((await p.textContent('#approver')).includes('Tomas Lindqvist'));
 // fulfilment cannot start
 await as('Rafael Ibarra');await p.evaluate(id=>go('req',id),r1);assert.equal(await p.locator('[data-act=start]').count(),0);
 await p.evaluate(id=>reqAct(id,'start'),r1);assert.equal(await p.textContent('#rstate'),'Awaiting Manager Approval');
 assert.equal(await p.locator('[data-act=approve]').count(),0,'agents cannot approve');
 // manager rejects with reason -> closed, requester sees reason
 await as('Tomas Lindqvist');await p.click('[data-nav=req]');await p.click(`#myapprovals tr[data-id="${r1}"]`);
 p._nextPrompt='Not in finance team';await p.click('[data-act=reject]');assert.equal(await p.textContent('#rstate'),'Closed – Rejected');
 await as('Maren Okafor');await p.click('[data-nav=req]');await p.click(`#reqtable tr[data-id="${r1}"]`);assert.ok((await p.textContent('#rejectreason')).includes('Not in finance team'));
 // on behalf: Maren raises for Devon -> Devon's manager Kenji
 const r2=await submit('Devon Whitlock','Covering payroll');assert.ok((await p.textContent('#approver')).includes('Kenji Aoyama'));
 await as('Tomas Lindqvist');await p.click('[data-nav=req]');assert.equal(await p.locator(`#myapprovals tr[data-id="${r2}"]`).count(),0);
 // approve -> fulfilment can start
 await as('Kenji Aoyama');await p.evaluate(id=>go('req',id),r2);p._nextPrompt='ok';await p.click('[data-act=approve]');assert.equal(await p.textContent('#rstate'),'Approved');
 await as('Rafael Ibarra');await p.evaluate(id=>go('req',id),r2);await p.click('[data-act=start]');assert.equal(await p.textContent('#rstate'),'Work in Progress');
 // reminder after 3 business days (Mon 09:00 -> Thu 09:00)
 await as('Maren Okafor');const r3=await submit('Maren Okafor','Audit prep');
 await p.at(MON+2*24*H);await p.evaluate(id=>go('req',id),r3);assert.equal(await p.locator('#reminders').count(),0);
 await p.at(MON+3*24*H);await p.evaluate(id=>go('req',id),r3);assert.ok((await p.textContent('#reminders')).includes('Reminder sent to Tomas Lindqvist'));
 await p.evaluate(id=>go('req',id),r3);assert.equal(await p.evaluate(id=>DB.req.find(r=>r.id==id).reminders.length,r3),1,'only one reminder');
 // end user only sees own requests
 await p.click('[data-nav=req]');assert.equal(await p.locator('#reqtable tbody tr').count(),4,'3 new + 1 seeded where Maren is caller');
});
