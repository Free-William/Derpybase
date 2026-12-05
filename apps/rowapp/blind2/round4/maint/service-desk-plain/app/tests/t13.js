const assert=require('assert');const {run}=require('./h');
const HDR='asset_tag,name,ci_class,status,owner_email,location,serial_number,criticality\n';
const feed=(app02loc,app03owner,lap42loc)=>HDR+`A-10022,SRV-APP-02,Server,In Use,app-support@corp.example,${app02loc},SN-77A1-0092,High
A-10023,SRV-APP-03,Server,In Stock,${app03owner},London,SN-77A1-0093,Medium
A-10024,LAP-0142,Laptop,In Use,j.okafor@corp.example,${lap42loc},PF2K9QX1,Low`;
run('T13',async p=>{
 const load=async csv=>{await p.click('[data-nav=ci]');await p.click('#ciimport');await p.fill('#csv',csv);await p.click('#runimport');};
 const ci=n=>p.evaluate(n=>DB.ci.find(c=>c.name==n),n);
 await load(feed('London','','Manchester'));assert.equal(await p.textContent('#imp-created'),'3');
 // hand corrections
 const handSet=async(n,loc)=>{await p.click('[data-nav=ci]');await p.click(`#citable tr[data-ci="${n}"]`);await p.selectOption('#ci-location',loc);await p.click('#cisave');};
 await handSet('SRV-APP-02','Leeds');await handSet('LAP-0142','Leeds');
 // feed disagrees with hand-entered values; sets a feed-only field (owner email) differently
 await load(feed('London','infra@corp.example','Manchester'));
 assert.equal(await p.textContent('#imp-conflicts'),'2');assert.equal(await p.textContent('#imp-updated'),'1');
 assert.equal((await ci('SRV-APP-02')).location,'Leeds');assert.equal((await ci('SRV-APP-03')).ownerEmail,'infra@corp.example','feed-only field loads normally');
 await p.click('text=Back');
 const row=await p.textContent('#conflicts tr:has-text("SRV-APP-02")');
 assert.ok(row.includes('Leeds')&&row.includes('entered by hand by Ada Pemberton')&&row.includes('London')&&row.includes('Procurement asset feed line 2'),row);
 // same feed again: no duplicates, agreeing rows unchanged
 await load(feed('London','infra@corp.example','Manchester'));assert.equal(await p.evaluate(()=>DB.conflicts.filter(x=>!x.resolved).length),2);assert.equal(await p.textContent('#imp-updated'),'0');
 // resolve both ways as Greta
 await p.selectOption('#whoami','Greta Solheim');await p.click('[data-nav=ci]');
 const id02=await p.evaluate(()=>DB.conflicts.find(x=>x.ci=='SRV-APP-02').id),id42=await p.evaluate(()=>DB.conflicts.find(x=>x.ci=='LAP-0142').id);
 await p.click(`[data-keep="${id02}"]`);await p.click(`[data-accept="${id42}"]`);
 const c02=await p.evaluate(id=>DB.conflicts.find(x=>x.id==id).resolved,id02);assert.equal(c02.by,'Greta Solheim');assert.ok(c02.at>0);assert.equal(c02.value,'Leeds');
 assert.equal((await ci('SRV-APP-02')).location,'Leeds');assert.equal((await ci('LAP-0142')).location,'Manchester');
 await p.click('#citable tr[data-ci="LAP-0142"]');assert.ok((await p.textContent('[data-src=location]')).includes('chosen by Greta Solheim'));
 assert.ok((await p.textContent('#cihist')).includes('Feed value used – Greta Solheim'));
 // next nightly feed with the already-rejected value does not nag again; a new value does
 await load(feed('London','infra@corp.example','Manchester'));assert.equal(await p.textContent('#imp-conflicts'),'0');
 await load(feed('Dublin','infra@corp.example','Manchester'));assert.equal(await p.textContent('#imp-conflicts'),'1');assert.equal((await ci('SRV-APP-02')).location,'Leeds');
});
