const assert=require('assert');const {run,H}=require('./h');const fs=require('fs');
run('T12',async p=>{
 const D=24*H,T0=Date.parse('2026-12-03T10:00:00Z'); // Thursday
 await p.at(T0);
 await p.evaluate(()=>{DB.ci.push({name:'SRV-DB-01',type:'Server',status:'In Use',criticality:'High',location:'London',assetTag:'',owner:'',ownerEmail:'',serial:''});save();});
 const as=u=>p.selectOption('#whoami',u);const openC=async id=>{await p.click('[data-nav=chg]');await p.click(`#chgtable tr[data-id="${id}"]`)};
 await as('Rafael Ibarra');await p.click('[data-nav=chg]');await p.click('#new-chg');await p.fill('#c-short','DB down - emergency failover');await p.selectOption('#c-type','Emergency');await p.selectOption('#c-ci','SRV-DB-01');await p.click('#c-create');
 const id=await p.textContent('h2');assert.equal(await p.locator('[data-act=submit]').count(),0);
 await p.selectOption('#e-approver','Noor Haddad');await p.selectOption('#e-method','Phone');await p.click('[data-act=eauth]');
 assert.equal(await p.textContent('#cstate'),'Implement');const ep=await p.textContent('#epath');assert.ok(ep.includes('Emergency path')&&ep.includes('Noor Haddad')&&ep.includes('Phone'));
 await p.at(T0+2*H);await openC(id);await p.click('[data-act=implemented]');assert.equal(await p.textContent('#cstate'),'Review');
 // Thu 12:00 + 2 business days = Mon 12:00
 assert.ok((await p.textContent('#pirdue')).includes('2026-12-07 12:00 UTC'));
 await p.click('[data-act=close]');assert.ok((await p.textContent('#cerr')).includes('review outcome'));assert.equal(await p.textContent('#cstate'),'Review');
 // overdue list
 await p.at(T0+5*D);await p.click('[data-nav=chg]');assert.equal(await p.locator(`#overdue tr[data-id="${id}"]`).count(),1);
 await p.click(`#overdue tr[data-id="${id}"]`);assert.ok((await p.textContent('#pirdue')).includes('OVERDUE'));
 // CAB review needs outcome + comment
 assert.equal(await p.locator('[data-act=review]').count(),0,'non-CAB cannot review');
 await as('Greta Solheim');await openC(id);await p.selectOption('#r-outcome','Justified');await p.click('[data-act=review]');assert.ok((await p.textContent('#cerr')).includes('comment'));
 await p.fill('#r-comment','Production outage, failover was the only option');await p.click('[data-act=review]');assert.ok((await p.textContent('#pir')).includes('after the deadline'));
 await p.click('[data-act=close]');assert.equal(await p.textContent('#cstate'),'Closed');
 await p.click('[data-nav=chg]');assert.equal(await p.locator('#overdue').count(),0);
 // report for a date range + export
 await p.click('#emerg-report');await p.fill('#em-from','2026-12-01');await p.dispatchEvent('#em-from','change');await p.fill('#em-to','2026-12-31');await p.dispatchEvent('#em-to','change');
 const row=await p.textContent(`#emtable tr[data-id="${id}"]`);assert.ok(row.includes('Noor Haddad')&&row.includes('2026-12-03 12:00')&&row.includes('2026-12-08 10:00')&&row.includes('Justified'));
 const [dl]=await Promise.all([p.waitForEvent('download'),p.click('#em-export')]);const csv=fs.readFileSync(await dl.path(),'utf8');assert.ok(csv.includes(id)&&csv.includes('"Justified"')&&csv.includes('"yes"'));
 await p.fill('#em-from','2027-01-01');await p.dispatchEvent('#em-from','change');await p.fill('#em-to','2027-01-31');await p.dispatchEvent('#em-to','change');assert.equal(await p.locator(`#emtable tr[data-id="${id}"]`).count(),0);
 // legacy seeded emergency change in Review can still be reviewed and closed
 await openC('CHG0003003');await p.fill('#r-comment','Retro review');await p.selectOption('#r-outcome','Not justified');await p.click('[data-act=review]');await p.click('[data-act=close]');assert.equal(await p.textContent('#cstate'),'Closed');
});
