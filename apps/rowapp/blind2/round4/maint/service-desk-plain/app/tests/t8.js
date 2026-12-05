const assert=require('assert');const {run,H}=require('./h');const fs=require('fs');
run('T8',async p=>{
 const t0=Date.parse('2026-12-01T08:00:00Z');await p.at(t0);
 await p.click('[data-nav=inc]');await p.click('#newinc');await p.fill('#f-short','Downgrade test');await p.selectOption('#f-cat','Software');await p.selectOption('#f-subcat','Application');
 await p.selectOption('#f-prio','2');await p.selectOption('#f-group','Network');await p.click('#save');
 const id=await p.evaluate(()=>DB.inc.find(i=>i.short=='Downgrade test').id);
 await p.at(t0+3*H);await p.evaluate(id=>go('inc',id),id);await p.selectOption('#f-prio','3');await p.selectOption('#f-group','Service Desk');await p.click('#save');
 await p.at(t0+5*H);
 // as at 09:00 (before the change)
 await p.evaluate(id=>go('inc',id),id);await p.fill('#asof-t','2026-12-01T09:00');await p.click('#asof-go');
 assert.equal(await p.textContent('#asof-prio'),'P2 High');assert.equal(await p.textContent('#asof-group'),'Network');assert.equal(await p.textContent('#asof-state'),'New');
 assert.equal(await p.textContent('#asof-due'),'2026-12-01 12:00 UTC');
 await p.fill('#asof-t','2026-12-01T12:00');await p.click('#asof-go');assert.equal(await p.textContent('#asof-prio'),'P3 Moderate');assert.equal(await p.textContent('#asof-due'),'2026-12-01 16:00 UTC');
 // no edit/delete controls on history; tampering is detected
 assert.equal(await p.locator('#history button, #history input, #history select').count(),0);
 assert.ok((await p.textContent('#hist-integrity')).includes('passed'));
 // report
 await p.click('[data-nav=rep]');await p.click('[data-rep=down]');
 const row=await p.textContent(`#downtable tr[data-id="${id}"]`);assert.ok(row.includes('Ada Pemberton')&&row.includes('2026-12-01 11:00 UTC')&&row.includes('P2')&&row.includes('P3'));
 await p.fill('#down-from','2026-12-02');await p.dispatchEvent('#down-from','change');assert.equal(await p.locator(`#downtable tr[data-id="${id}"]`).count(),0);
 await p.fill('#down-from','2026-11-01');await p.dispatchEvent('#down-from','change');
 const [dl]=await Promise.all([p.waitForEvent('download'),p.click('#down-export')]);const csv=fs.readFileSync(await dl.path(),'utf8');
 assert.ok(csv.includes(id)&&csv.includes('"P2","P3"')&&csv.includes('2026-12-01T11:00:00.000Z'));
 await p.evaluate(id=>{const i=DB.inc.find(x=>x.id==id);i.history[0]={...i.history[0],by:'Someone else'};save();},id);
 await p.evaluate(id=>go('inc',id),id);assert.ok((await p.textContent('#hist-integrity')).includes('FAILED'));
});
