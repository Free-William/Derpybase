const assert=require('assert');const {run}=require('./h');
run('T11',async p=>{
 // live data (migrated in-page, as on load; avoids reload races with localStorage) as at schema 9 with old closeCode values
 await p.evaluate(()=>{const d=JSON.parse(JSON.stringify(DB));d.schema=9;const base=d.inc[8];
  [['INC0000801','Rebooted'],['INC0000802','Faulty patch'],['INC0000803','Fixed'],['INC0000804','hardware'],['INC0000805','reboot']].forEach(([id,cc])=>d.inc.push(Object.assign({},base,{id,short:'Old '+cc,closeCode:cc,history:[]})));
  DB=migrate(d);save();go('dash');});
 const g=id=>p.evaluate(id=>{const i=DB.inc.find(x=>x.id==id);return [i.resolutionMethod||'',i.rootCause||'',i.legacyCloseCode,i.closeCodeReview?.status||''];},id);
 assert.deepEqual(await g('INC0000801'),['Rebooted','','Rebooted','']);assert.deepEqual(await g('INC0000802'),['','Faulty patch','Faulty patch','']);
 assert.deepEqual(await g('INC0000805'),['Rebooted','','reboot','']);assert.equal((await g('INC0000803'))[3],'Needs review');assert.equal((await g('INC0000804'))[3],'Needs review');
 await p.evaluate(()=>go('inc','INC0000802'));assert.equal(await p.inputValue('#f-rootcause'),'Faulty patch');assert.ok((await p.textContent('#legacyclose')).includes('Faulty patch'));
 await p.evaluate(()=>go('inc','INC0000801'));assert.equal(await p.inputValue('#f-resmethod'),'Rebooted');assert.ok((await p.textContent('#legacyclose')).includes('Rebooted'));
 // closing a new incident requires resolution method; root cause required when linked to problem
 await p.click('[data-nav=inc]');await p.fill('#q','VPN');await p.click('#inctable tbody tr');
 await p.click('[data-to="Resolved"]');assert.ok((await p.textContent('#closeerr')).includes('Resolution method'));
 await p.selectOption('#f-resmethod','Configuration change');await p.fill('#f-problem','PRB0001234');await p.click('[data-to="Resolved"]');
 assert.ok((await p.textContent('#closeerr')).includes('Root cause'));
 await p.selectOption('#f-rootcause','Capacity');await p.click('[data-to="Resolved"]');assert.equal(await p.textContent('#state'),'Resolved');
 // review list: agent cannot assign, lead can
 await p.selectOption('#whoami','Rafael Ibarra');await p.click('[data-nav=rep]');await p.click('[data-rep=ccr]');assert.equal(await p.locator('[data-ccr-save]').count(),0);
 await p.selectOption('#whoami','Ada Pemberton');await p.click('[data-nav=rep]');await p.click('[data-rep=ccr]');assert.equal(await p.locator('#ccrtable tbody tr').count(),2);
 await p.selectOption('[data-ccr="INC0000804"]','rootCause|Hardware failure');await p.click('[data-ccr-save="INC0000804"]');
 assert.equal(await p.locator('#ccrtable tbody tr').count(),1);assert.deepEqual(await g('INC0000804'),['','Hardware failure','hardware','Assigned']);
 // reports only show own values
 await p.click('[data-rep=res]');const res=await p.textContent('#resrep');assert.ok(res.includes('Rebooted')&&res.includes('Configuration change')&&!res.includes('Faulty patch')&&!res.includes('Capacity'));
 await p.click('[data-rep=rc]');const rc=await p.textContent('#rcrep');assert.ok(rc.includes('Faulty patch')&&rc.includes('Hardware failure')&&!rc.includes('Rebooted'));
});
