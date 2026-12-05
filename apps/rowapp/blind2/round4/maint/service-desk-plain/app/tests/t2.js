const assert=require('assert');const {run}=require('./h');
const CSV=`asset_tag,name,ci_class,status,owner_email,location,serial_number,criticality
A-10021,SRV-DB-01,Server,In Use,dba-team@corp.example,Dublin,SN-77A1-0091,High
A-10022,SRV-APP-02,Server,In Use,app-support@corp.example,London,SN-77A1-0092,High
A-10023,SRV-APP-03,Server,In Stock,,London,SN-77A1-0093,Medium
A-10024,LAP-0142,Laptop,In Use,j.okafor@corp.example,Manchester,PF2K9QX1,Low
A-10025,LAP-0143,Laptop,In Use,m.silva@corp.example,Manchester,PF2K9QX2,Low
A-10026,,Laptop,In Use,r.patel@corp.example,Leeds,PF2K9QX3,Low
A-10027,FW-EDGE-01,NETAPPL,In Use,network@corp.example,London,FG100F-55120,High
A-10028,LAP-0144,Laptop,RETRD,s.cohen@corp.example,Leeds,PF2K9QX4,Low
A-10029,LAP-0145,Laptop,In Use,t.nguyen@corp.example,london,PF2K9QX5,low
A-10024,LAP-0142,Laptop,In Use,j.okafor@corp.example,Manchester,PF2K9QX1,Low
A-10030,SRV-WEB-01,Server,In Use,web-ops@corp.example,Frankfurt,SN-88B2-0001,Medium
A-10031,LAP-0146,Laptop,In Use,former.employee@corp.example,Leeds,PF2K9QX6,Low
A-10032,SRV-BKP-01,Server,In Use,infra@corp.example,Dublin,SN-88B2-0002,`;
module.exports.CSV=CSV;
if(require.main===module)run('T2',async p=>{
 await p.click('[data-nav=ci]');const n0=await p.locator('#citable tbody tr').count();
 // setup: SRV-DB-01 entered by hand with London
 await p.click('#newci');await p.fill('#ci-name','SRV-DB-01');await p.selectOption('#ci-type','Server');await p.selectOption('#ci-status','In Use');await p.selectOption('#ci-location','London');await p.selectOption('#ci-criticality','High');await p.click('#cisave');
 await p.click('#ciimport');await p.fill('#csv',CSV);await p.click('#runimport');
 assert.equal(await p.textContent('#imp-created'),'7');
 const rej=await p.textContent('#rejected');
 assert.ok(/A-10026.*Name is blank/.test(rej));assert.ok(/A-10027.*Unknown class "NETAPPL"/.test(rej));assert.ok(/A-10028.*Unknown status "RETRD"/.test(rej));
 assert.ok(/A-10032.*Criticality is blank/.test(rej));
 assert.ok(/SRV-DB-01 Location: CMDB has London, file has Dublin/.test(await p.textContent('#impconflicts')));
 const ci=await p.evaluate(()=>({db:DB.ci.find(c=>c.name=='SRV-DB-01'),lap:DB.ci.find(c=>c.name=='LAP-0145'),n142:DB.ci.filter(c=>c.assetTag=='A-10024').length,total:DB.ci.length}));
 assert.equal(ci.db.location,'London');assert.equal(ci.db.assetTag,'A-10021','blank asset tag filled');
 assert.equal(ci.lap.location,'London');assert.equal(ci.lap.criticality,'Low');assert.equal(ci.n142,1);
 // second load: nothing new
 await p.click('#runimport');assert.equal(await p.textContent('#imp-created'),'0');assert.equal(await p.textContent('#imp-conflicts'),'1');
 assert.equal(await p.evaluate(()=>DB.ci.length),ci.total);assert.equal(await p.evaluate(()=>DB.conflicts.length),1);
 // conflict listed in CMDB; search and link LAP-0145 to an incident
 await p.click('text=Back');assert.ok(await p.isVisible('[data-conflict=CF1]'));
 await p.fill('#ciq','LAP-0145');assert.equal(await p.locator('#citable tbody tr').count(),1);
 await p.click('[data-nav=inc]');await p.click('#inctable tbody tr');await p.fill('#f-ci','lap-0145');await p.click('#save');
 assert.equal(await p.evaluate(()=>DB.inc.filter(i=>i.ci=='LAP-0145').length),1);
 await p.click('[data-nav=ci]');await p.fill('#ciq','LAP-0145');assert.equal(await p.textContent('#citable tbody tr td:last-child'),'1');
 // unknown CI is refused
 await p.click('[data-nav=inc]');await p.click('#inctable tbody tr');await p.fill('#f-ci','NOPE-1');await p.click('#save');assert.ok((await p.textContent('#err')).includes('not found'));
 // decide the conflict
 await p.click('[data-nav=ci]');await p.click('[data-keep=CF1]');assert.ok(await p.evaluate(()=>DB.conflicts[0].resolved.by=='Ada Pemberton'));
 assert.equal(n0,5);
});
