const assert=require('assert');const {run,H}=require('./h');
run('T6',async p=>{
 const EFF=Date.parse('2027-03-01T00:00:00Z');
 const mk=async(short,prio,t)=>{await p.at(t);await p.click('[data-nav=inc]');await p.click('#newinc');await p.fill('#f-short',short);await p.selectOption('#f-cat','Network');await p.selectOption('#f-subcat','VPN');await p.selectOption('#f-prio',String(prio));await p.click('#save');return p.evaluate(s=>DB.inc.find(i=>i.short==s).id,short);};
 const old=await mk('Feb P1',1,EFF-5*H);const nw=await mk('Mar P1',1,EFF+2*H);const up=await mk('Mar P3 upgraded',3,EFF+3*H);
 const febClosed=await mk('Feb P1 closed',1,Date.parse('2027-02-10T10:00:00Z'));
 const due=id=>p.evaluate(id=>slaDue(DB.inc.find(i=>i.id==id))-DB.inc.find(i=>i.id==id).opened,id);
 await p.at(EFF+4*H);
 assert.equal(await due(nw),4*H);assert.equal(await due(old),8*H,'open pre-effective P1 keeps 8h');
 await p.evaluate(id=>go('inc',id),up);assert.equal(await p.textContent('#sla-target'),'8h');
 await p.selectOption('#f-prio','1');await p.click('#save');assert.equal(await due(up),4*H);
 await p.evaluate(id=>go('inc',id),up);assert.equal(await p.textContent('#sla-target'),'4h');
 // P2-P4 unchanged, P1 response stays 15 min
 assert.deepEqual(await p.evaluate(()=>[SLA_POLICIES[1].res[2],SLA_POLICIES[1].res[3],SLA_POLICIES[1].res[4],SLA_POLICIES[1].resp[1]]),[4,8,24,0.25]);
 // report
 await p.click('[data-nav=rep]');await p.click('[data-rep=sla]');
 await p.fill('#slamonth','2027-03');await p.dispatchEvent('#slamonth','change');
 assert.equal(await p.textContent(`#slarows tr[data-id="${nw}"] .tgt`),'4h');assert.equal(await p.textContent('#slasum tr[data-prio="1"] td:nth-child(2)'),'4h');
 await p.fill('#slamonth','2027-02');await p.dispatchEvent('#slamonth','change');
 assert.equal(await p.textContent(`#slarows tr[data-id="${febClosed}"] .tgt`),'8h');assert.equal(await p.textContent('#slasum tr[data-prio="1"] td:nth-child(2)'),'8h');
});
