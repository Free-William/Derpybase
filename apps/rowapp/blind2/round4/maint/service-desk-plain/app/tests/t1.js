const assert=require('assert');const {run,H}=require('./h');
run('T1',async p=>{
 const t0=Date.parse('2026-03-02T09:00:00Z');await p.at(t0);
 await p.click('[data-nav=inc]');await p.click('#newinc');await p.fill('#f-short','T1 hold test');await p.selectOption('#f-cat','Software');await p.selectOption('#f-subcat','Application');await p.selectOption('#f-prio','3');
 await p.selectOption('#f-assignee','Ada Pemberton');await p.click('#save');
 await p.fill('#q','T1 hold');await p.click('#inctable tbody tr');
 await p.at(t0+2*H);await p.click('text=Back');await p.click('#inctable tbody tr');
 const before=await p.textContent('#sla-left');assert.equal(before,'6h 0m');
 await p.selectOption('#f-hold','Awaiting Caller');await p.click('[data-to="On Hold"]');
 assert.ok((await p.textContent('#holdreason')).includes('Awaiting Caller'));
 await p.at(t0+20*H);await p.click('text=Back');await p.click('#inctable tbody tr');
 assert.equal(await p.textContent('#sla-left'),before);assert.ok(await p.isVisible('#sla-paused'));
 await p.click('text=Back');assert.ok((await p.textContent('#inctable tbody tr')).includes('(paused)'),'not breached while waiting');await p.click('#inctable tbody tr');
 await p.click('[data-to="In Progress"]');
 assert.equal(await p.textContent('#sla-left'),before,'remaining same as when it went on hold');
 const holds=await p.textContent('#holds');assert.ok(holds.includes('2026-03-02 11:00 UTC')&&holds.includes('2026-03-03 05:00 UTC')&&holds.includes('Paused'));
 // other hold reasons keep running
 await p.selectOption('#f-hold','Awaiting Vendor');await p.click('[data-to="On Hold"]');
 await p.at(t0+30*H);await p.click('text=Back');await p.click('#inctable tbody tr');
 assert.equal(await p.textContent('#sla-result'),'Breached');assert.ok((await p.textContent('#holds')).includes('Running'));
 // legacy closed incident: on-hold period recorded before T1 without reason -> lead classifies it -> corrected result
 await p.evaluate(t0=>{const H=3600e3;const i={id:'INC0000999',short:'Legacy closed',desc:'',cat:'Access',prio:3,state:'Closed',assignee:'Ada Pemberton',caller:'Maren Okafor',opened:t0-100*H,
  work:[{by:'System',at:t0-99*H,text:'State changed to On Hold'},{by:'System',at:t0-80*H,text:'State changed to In Progress'},{by:'System',at:t0-75*H,text:'State changed to Resolved'},{by:'System',at:t0-70*H,text:'State changed to Closed'}]};
  const d=JSON.parse(localStorage.getItem('helpline_itsm_v1'));d.inc.push(i);d.schema=0;DB=migrate(d);save();go('dash');},t0);
await p.at(t0);await p.click('[data-nav=inc]');await p.fill('#q','Legacy closed');await p.locator('#inctable tbody tr',{hasText:'Legacy closed'}).click();await p.waitForSelector('#sla-result');
 assert.equal(await p.textContent('#sla-result'),'Breached');
 await p.selectOption('[data-hold="0"]','Awaiting Caller');
 assert.equal(await p.textContent('#sla-result'),'Met');
 assert.ok((await p.textContent('#notes')).includes('classified as Awaiting Caller'));
});
