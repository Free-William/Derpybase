const assert=require('assert');const {run}=require('./h');
run('T3',async p=>{
 await p.evaluate(()=>{DB.ci.push({name:'SRV-DB-01',type:'Server',status:'In Use',criticality:'High',location:'London',assetTag:'',owner:'',ownerEmail:'',serial:''},{name:'LAP-0142',type:'Laptop',status:'In Use',criticality:'Low',location:'Leeds',assetTag:'',owner:'',ownerEmail:'',serial:''});save();});
 const as=async u=>{await p.selectOption('#whoami',u)};
 const mk=async(short,ci)=>{await p.click('[data-nav=chg]');await p.click('#new-chg');await p.fill('#c-short',short);await p.selectOption('#c-type','Normal');await p.selectOption('#c-ci',ci);await p.click('#c-create');await p.click('[data-act=submit]');return (await p.textContent('h2'));};
 const openC=async id=>{await p.click('[data-nav=chg]');await p.click(`#chgtable tr[data-id="${id}"]`)};
 await as('Rafael Ibarra');
 const hi=await mk('Patch DB server','SRV-DB-01');const lo=await mk('Reimage laptop','LAP-0142');
 // Normal submit without CI is refused
 await p.click('[data-nav=chg]');await p.click('#new-chg');await p.fill('#c-short','No CI');await p.click('#c-create');await p.click('[data-act=submit]');assert.ok((await p.textContent('#cerr')).includes('configuration item'));
 await as('Ada Pemberton');await openC(hi);await p.click('[data-act=lead-approve]');
 assert.equal(await p.textContent('#cstate'),'Awaiting CAB');assert.equal(await p.locator('[data-act=schedule]').count(),0);
 assert.equal(await p.locator('[data-act^=cab]').count(),0,'lead is not CAB');
 await openC(lo);await p.click('[data-act=lead-approve]');assert.equal(await p.textContent('#cstate'),'Approved');
 await p.click('[data-act=schedule]');assert.equal(await p.textContent('#cstate'),'Scheduled');
 // CAB sends back with question
 await as('Noor Haddad');await openC(hi);p._nextPrompt='What is the rollback plan?';await p.click('[data-act=cab-return]');
 assert.equal(await p.textContent('#cstate'),'Returned');
 await as('Rafael Ibarra');await openC(hi);assert.ok((await p.textContent('#questions')).includes('What is the rollback plan?'));
 await p.click('[data-act=submit]');assert.equal(await p.textContent('#cstate'),'Awaiting CAB');
 // schedule guard at data level
 await p.evaluate(id=>{chgAct(id,'schedule')},hi);assert.equal(await p.textContent('#cstate'),'Awaiting CAB');
 await as('Noor Haddad');await openC(hi);await p.click('[data-act=cab-approve]');await p.click('[data-act=schedule]');
 assert.equal(await p.textContent('#cstate'),'Scheduled');
 const h=await p.textContent('#approvals');
 for(const x of ['Team leadApprovedAda Pemberton','CABSent back with questionNoor Haddad','CABApprovedNoor Haddad'])assert.ok(h.includes(x),x);
 assert.ok(/\d{4}-\d\d-\d\d \d\d:\d\d UTC/.test(h));
});
