const assert=require('assert');const {run,H}=require('./h');
run('T10',async p=>{
 const mk=async(short,prio,caller,t)=>{await p.at(t);await p.click('[data-nav=inc]');await p.click('#newinc');await p.fill('#f-short',short);await p.selectOption('#f-caller',caller);
  await p.selectOption('#f-cat','Software');await p.selectOption('#f-subcat','Application');await p.selectOption('#f-prio',String(prio));await p.click('#save');return p.evaluate(s=>DB.inc.find(i=>i.short==s).id,s=short);};
 const due=id=>p.evaluate(id=>new Date(slaDue(DB.inc.find(i=>i.id==id))).toISOString().slice(0,16),id);
 // Germany caller (Imani Duarte), Friday 16:30 Berlin = 15:30 UTC (CET) -> Mon 14:30 Berlin = 13:30 UTC
 const de=await mk('DE friday',3,'Imani Duarte',Date.parse('2026-12-04T15:30:00Z'));assert.equal(await due(de),'2026-12-07T13:30');
 await p.evaluate(id=>go('inc',id),de);assert.ok((await p.textContent('#sla-cal')).includes('Germany'));
 // Friday before Whit Monday 2027 (German holiday): 16:30 CEST = 14:30 UTC -> Tue 18 May 14:30 CEST = 12:30 UTC
 const deh=await mk('DE whit',3,'Imani Duarte',Date.parse('2027-05-14T14:30:00Z'));assert.equal(await due(deh),'2027-05-18T12:30');
 // UK caller on German holiday (Ascension Day, Thu 14 May 2026) which is a UK working day: 09:00 BST -> 17:00 BST same day
 const uk=await mk('UK ascension',3,'Maren Okafor',Date.parse('2026-05-14T08:00:00Z'));assert.equal(await due(uk),'2026-05-14T16:00');
 // German caller same moment: holiday skipped -> Fri 15 May, 07:00 CEST + 8h -> but day is 10h so 15:00 CEST = 13:00 UTC
 const deA=await mk('DE ascension',3,'Imani Duarte',Date.parse('2026-05-14T08:00:00Z'));assert.equal(await due(deA),'2026-05-15T13:00');
 // P1 24x7 from any country (Saturday night Singapore)
 const p1=await mk('SG P1',1,'Priya Raghunathan',Date.parse('2026-12-05T20:00:00Z'));assert.equal(await due(p1),'2026-12-06T04:00');
 await p.evaluate(id=>go('inc',id),p1);assert.equal(await p.textContent('#sla-cal'),'24x7');
 // change caller of open incident to another country -> recalculated, calendar shown
 await p.at(Date.parse('2026-12-04T16:00:00Z'));await p.evaluate(id=>go('inc',id),de);await p.selectOption('#f-caller','Priya Raghunathan');await p.click('#save');
 // SG Fri 4 Dec 15:30 UTC = 23:30 SGT (after hours) -> Mon 7 Dec 09:00 + 8h = 17:00 SGT = 09:00 UTC
 assert.equal(await due(de),'2026-12-07T09:00');await p.evaluate(id=>go('inc',id),de);assert.ok((await p.textContent('#sla-cal')).includes('Singapore'));
});
