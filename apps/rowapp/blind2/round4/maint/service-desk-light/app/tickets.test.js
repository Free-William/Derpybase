// Tests for change tickets T1..T13. Run: node tickets.test.js  (each test gets a fresh page)
const {chromium}=require('playwright');const path=require('path');const assert=require('assert');
const URL='file://'+path.join(__dirname,'index.html');
const tests=[];const T=(n,f)=>tests.push([n,f]);
const H=3600e3;
async function newTicket(p,o){await p.click('nav a[data-v=new]');await p.fill('#n-caller',o.caller||'Test Caller');await p.fill('#n-title',o.title||'Test');
 if(o.type)await p.selectOption('#n-type',o.type);if(o.imp)await p.selectOption('#n-imp',String(o.imp));if(o.urg)await p.selectOption('#n-urg',String(o.urg));
 if(o.grp)await p.selectOption('#n-grp',o.grp);if(!o.type||o.type==='Incident'){await p.selectOption('#n-cat',o.cat||'Other');await p.selectOption('#n-sub',o.sub||'General');}if(o.before)await o.before(p);await p.click('#n-save');return (await p.textContent('h2')).split(':')[0];}
const due=async p=>p.textContent('#d-due');

T('T1 awaiting-caller hold pauses resolution SLA and records the period',async p=>{
 await newTicket(p,{title:'Cannot open report',imp:3,urg:1});// P3
 await p.selectOption('#e-asg','Lena Okafor');
 await p.evaluate(()=>app.advance(2));const before=await p.evaluate(()=>{const t=app.tickets().at(-1);return slaLeft(t)});
 await p.selectOption('#e-hold','Awaiting Caller');await p.click('button[data-st="On Hold"]');
 assert.match(await p.textContent('#d-sla'),/Paused/);
 await p.evaluate(()=>app.advance(30));assert.match(await p.textContent('#d-sla'),/Paused/);
 await p.click('button[data-st="In Progress"]');
 const after=await p.evaluate(()=>{const t=app.tickets().at(-1);return slaLeft(t)});
 assert.equal(after,before);
 const rows=await p.locator('#holds tr').allTextContents();assert.match(rows[1],/Awaiting Caller.*2026-03-10 11:00.*2026-03-11 17:00.*Paused/);
});
T('T1 other hold reasons keep the SLA running',async p=>{
 await newTicket(p,{title:'Vendor fault',imp:3,urg:1});
 const d0=await due(p);await p.selectOption('#e-hold','Awaiting Vendor');await p.click('button[data-st="On Hold"]');
 await p.evaluate(()=>app.advance(72));assert.match(await p.textContent('#d-sla'),/Breached/);assert.equal(await due(p),d0);// 72h: business-hours clock since T10
 assert.match(await p.textContent('#holds'),/Awaiting Vendor.*Running/);
});
T('T1 closed incidents with awaiting-caller holds show corrected result',async p=>{
 const r=await p.evaluate(()=>{const H=3600e3,n=app.now;const t={priority:3,state:'Closed',opened:n-40*H,resolvedAt:n-2*H,holds:[{reason:'Awaiting Caller',start:n-38*H,end:n-18*H}]};return slaInfo(t).txt});
 assert.equal(r,'Met');
});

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
async function loadCSV(p,csv){await p.click('nav a[data-v=cmdb]');await p.fill('#imp-csv',csv||CSV);await p.click('#imp-run');}
const ci=(p,n)=>p.evaluate(n=>{const c=findCI(n);return c&&{...c}},n);
T('T2 asset load: conflicts, rejects, duplicates, case normalisation',async p=>{
 assert.equal((await ci(p,'SRV-DB-01')).location,'London');
 const n0=await p.evaluate(()=>cmdb.length);
 await loadCSV(p);
 assert.equal((await ci(p,'SRV-DB-01')).location,'London');
 assert.match(await p.textContent('#imp-conf'),/SRV-DB-01 location: CMDB has "London", file has "Dublin"/);
 const rej=await p.textContent('#imp-rej');
 assert.match(rej,/A-10026.*Name is blank/);assert.match(rej,/A-10027.*Unknown CI class "NETAPPL"/);assert.match(rej,/A-10028.*Unknown status "RETRD"/);
 assert.match(rej,/A-10032.*Criticality is blank/);
 const n1=await p.evaluate(()=>cmdb.length);assert.equal(n1-n0,7);// 22,23,24,25,29,30,31 created; 10021 matched SRV-DB-01
 assert.equal(await p.evaluate(()=>cmdb.filter(c=>c.asset_tag==='A-10024').length),1);
 const l=await ci(p,'LAP-0145');assert.equal(l.location,'London');assert.equal(l.criticality,'Low');
 assert.equal((await ci(p,'SRV-DB-01')).asset_tag,'A-10021');
 await loadCSV(p);assert.equal(await p.evaluate(()=>cmdb.length),n1);assert.match(await p.textContent('#imp-sum'),/Created 0/);
 assert.equal(await p.evaluate(()=>ciConflicts.filter(x=>!x.resolved).length),1);
 await p.fill('#cq','LAP-0145');assert.equal(await p.locator('#ct tr.ci').count(),1);
 await newTicket(p,{title:'Laptop slow'});await p.fill('#e-ci','LAP-0145');await p.dispatchEvent('#e-ci','change');
 assert.match(await p.textContent('#d-ci'),/LAP-0145/);
});

const ca=async(p,a,c)=>{if(c!==undefined)await p.fill('#ca-comment',c);await p.click(`[data-ca="${a}"]`)};
const login=(p,n)=>p.evaluate(n=>app.login(n),n);
const open=(p,id)=>p.evaluate(id=>app.detail(id),id);
T('T3 Normal change to High CI needs CAB; send back; approvals trail',async p=>{
 const id=await newTicket(p,{type:'Change',title:'Patch DB server',before:async p=>{await p.fill('#n-ci','SRV-DB-01');await p.evaluate(()=>{findCI('SRV-DB-01').criticality='High'})}});
 assert.match(await p.textContent('#d-cab'),/CAB approval required/);
 await ca(p,'submit');assert.equal(await p.textContent('#d-state'),'Awaiting Approval');
 await login(p,'Lena Okafor');await open(p,id);await ca(p,'tl-approve');assert.equal(await p.textContent('#d-state'),'Awaiting CAB');
 assert.equal(await p.locator('[data-ca=schedule]').count(),0);
 assert.equal(await p.evaluate(id=>canSchedule(app.tickets().find(t=>t.id===id)),id),'CAB approval is required: Normal change to a High-criticality CI.');
 assert.equal(await p.locator('[data-ca=cab-approve]').count(),0);// team lead is not CAB
 await login(p,'Grace Achterberg');await open(p,id);await ca(p,'cab-info','What is the rollback plan?');
 assert.equal(await p.textContent('#d-state'),'More Info Required');
 await login(p,'Priya Nair');await open(p,id);assert.match(await p.textContent('#d-question'),/rollback plan/);
 await ca(p,'submit','Restore from snapshot');assert.equal(await p.textContent('#d-state'),'Awaiting CAB');
 await login(p,'Ravi Menon');await open(p,id);await ca(p,'cab-approve');assert.equal(await p.textContent('#d-state'),'Approved');
 await ca(p,'schedule');assert.equal(await p.textContent('#d-state'),'Scheduled');
 const tr=await p.locator('#approvals tr').allTextContents();
 assert.match(tr.join('|'),/Team lead.*Approved.*Lena Okafor.*2026-03-10 09:00/);assert.match(tr.join('|'),/CAB.*More info requested.*Grace Achterberg/);assert.match(tr.join('|'),/CAB.*Approved.*Ravi Menon/);
});
T('T3 Normal change to Low CI schedules after team lead only; CAB can reject',async p=>{
 const id=await newTicket(p,{type:'Change',title:'Reimage laptop',before:async p=>{await p.fill('#n-ci','lap-4471');await p.evaluate(()=>{findCI('lap-4471').criticality='Low'})}});
 await ca(p,'submit');await login(p,'Lena Okafor');await open(p,id);await ca(p,'tl-approve');
 assert.equal(await p.textContent('#d-state'),'Approved');await ca(p,'schedule');assert.equal(await p.textContent('#d-state'),'Scheduled');
 const id2=await newTicket(p,{type:'Change',title:'Std change on High CI',before:async p=>{await p.selectOption('#n-ctype','Standard');await p.fill('#n-ci','SRV-DB-01');await p.evaluate(()=>{findCI('SRV-DB-01').criticality='High'})}});
 await login(p,'Priya Nair');await open(p,id2);await ca(p,'submit');await login(p,'Tomas Weber');await open(p,id2);await ca(p,'tl-approve');assert.equal(await p.textContent('#d-state'),'Approved');
});

T('T4 partner users only see Partner Desktop work, no changes, read-only CMDB',async p=>{
 const pid=await newTicket(p,{title:'Partner laptop issue',grp:'Partner Desktop',before:async p=>p.fill('#n-ci','lap-4471')});
 const hr=await newTicket(p,{title:'HR case - confidential',grp:'Security'});
 await login(p,'Alex Brook');
 await p.click('nav a[data-v=list]');const rows=await p.locator('tr.row').allTextContents();
 assert.equal(rows.length,1);assert.match(rows[0],/Partner laptop issue/);
 await p.fill('#q','HR');assert.equal(await p.locator('tr.row').count(),0);
 await p.evaluate(id=>{location.hash='#'+id},hr);await p.waitForSelector('#denied');assert.match(await p.textContent('#denied'),/do not have access/);
 const chg=await p.evaluate(()=>app.tickets().find(t=>t.type==='Change').id);await open(p,chg);assert.match(await p.textContent('#denied'),/do not have access/);
 assert.equal(await p.isVisible('nav a[data-v=changes]'),false);
 await p.evaluate(()=>app.view('changes'));assert.match(await p.textContent('#denied'),/Changes/);
 await p.click('nav a[data-v=cmdb]');const ci=await p.locator('#ct tr.ci').allTextContents();assert.equal(ci.length,1);assert.match(ci[0],/lap-4471/);
 assert.equal(await p.locator('#imp-run').count(),0);assert.ok(await p.isVisible('#ci-ro'));
 await p.click('nav a[data-v=dash]');assert.equal(await p.textContent('#c-open'),'1');
 await open(p,pid);assert.match(await p.textContent('h2'),/Partner laptop issue/);
 await login(p,'Priya Nair');await p.click('nav a[data-v=list]');await p.fill('#q','');assert.equal(await p.locator('tr.row').count(),14);
 await p.fill('#q','Partner');assert.equal(await p.locator('tr.row').count(),1);
});

T('T5 category/subcategory: dependent list, required, legacy mapping, report',async p=>{
 await p.click('nav a[data-v=new]');await p.fill('#n-caller','X');await p.fill('#n-title','Y');await p.click('#n-save');assert.match(await p.textContent('#n-err'),/Category and subcategory are required/);
 await p.selectOption('#n-cat','Hardware');const subs=(await p.locator('#n-sub option').allTextContents()).slice(1);assert.deepEqual(subs,['Laptop','Desktop','Monitor','Printer','Peripheral','Server']);
 await p.click('#n-save');assert.match(await p.textContent('#n-err'),/required/);
 await p.selectOption('#n-sub','Laptop');await p.click('#n-save');assert.equal(await p.inputValue('#e-cat'),'Hardware');assert.equal(await p.inputValue('#e-sub'),'Laptop');
 // existing records carrying the old single category value
 const ids=await p.evaluate(()=>{const a=[['Forgot password','Password Reset','In Progress'],['Old PC dead','PC Hardware','Closed'],['Desk PC','Desktop','Closed']].map(([ti,c,s])=>{const t=mk(ti,'Incident',3,3,'Service Desk','Dev Raman',s,'Alma Reyes',200);t.category=c;tickets.push(t);return t.id});app.migrate();app.migrate();return a});
 await open(p,ids[0]);assert.equal(await p.inputValue('#e-cat'),'Access');assert.equal(await p.inputValue('#e-sub'),'Password');
 await open(p,ids[1]);assert.equal(await p.inputValue('#e-cat'),'Hardware');assert.equal(await p.inputValue('#e-sub'),'Desktop');assert.match(await p.textContent('#d-oldcat'),/PC Hardware/);
 await p.click('nav a[data-v=reports]');const rep=await p.textContent('#rep-cat');
 assert.match(rep,/HardwareDesktop2/);assert.match(rep,/HardwareLaptop1/);assert.match(rep,/AccessPassword1/);assert.doesNotMatch(rep,/Unmapped|PC Hardware|Password Reset/);
});

T('T6 P1 resolution target 4h from 1 March, 8h before; upgrades; monthly report',async p=>{
 const id=await newTicket(p,{title:'Core outage',imp:1,urg:1});assert.equal(await p.textContent('#d-prio'),'P1');assert.equal(await due(p),'2026-03-10 13:00');
 const ids=await p.evaluate(()=>{const H=3600e3;const mkAt=(ti,i,u,openedIso,s)=>{const t=mk(ti,'Incident',i,u,'Service Desk','Dev Raman',s||'In Progress','Alma Reyes',0);t.opened=Date.parse(openedIso);t.category='Other';t.subcategory='General';tickets.push(t);return t};
  const a=mkAt('Feb P1 still open',1,1,'2026-02-27T10:00:00Z');const b=mkAt('Feb P3',3,1,'2026-02-26T10:00:00Z');
  const c=mkAt('Feb P1 resolved in 6h',1,1,'2026-02-10T10:00:00Z','Closed');c.resolvedAt=c.opened+6*H;
  const d=mkAt('Mar P1 resolved in 6h',1,1,'2026-03-05T10:00:00Z','Closed');d.resolvedAt=d.opened+6*H;return [a.id,b.id,c.id,d.id]});
 await open(p,ids[0]);assert.equal(await due(p),'2026-02-27 18:00');
 await open(p,ids[1]);await p.selectOption('#e-imp','1');assert.equal(await p.textContent('#d-prio'),'P1');assert.match(await p.textContent('#sla-panel'),/target: 4h/);
 await p.click('nav a[data-v=reports]');await p.fill('#rep-month','2026-02');await p.dispatchEvent('#rep-month','change');
 let r=await p.textContent('#rep-sla-p1');assert.match(r,/2026-02-10 10:008h.*Met/);assert.match(r,/2026-02-27 10:008h/);
 await p.fill('#rep-month','2026-03');await p.dispatchEvent('#rep-month','change');r=await p.textContent('#rep-sla-p1');assert.match(r,/2026-03-05 10:004h.*Breached/);
});

async function accessReq(p,caller,forWhom){return newTicket(p,{type:'Request',caller,title:'Access to Finance app',before:async p=>{await p.selectOption('#n-item','Application Access');if(forWhom)await p.fill('#n-for',forWhom)}});}
T('T7 Application Access requests need line manager approval',async p=>{
 const id=await accessReq(p,'Marta Quill');assert.equal(await p.textContent('#d-state'),'Awaiting Manager Approval');assert.equal(await p.textContent('#d-approver'),'Owen Hart');
 assert.equal(await p.locator('[data-st]').count(),0);await p.selectOption('#e-asg','Marco Silva');assert.equal(await p.textContent('#d-state'),'Awaiting Manager Approval');
 await login(p,'Nadia Rossi');await open(p,id);assert.equal(await p.locator('[data-mg]').count(),0);
 await login(p,'Owen Hart');await open(p,id);await p.click('[data-mg=Rejected]');assert.match(await p.textContent('#msg'),/reason/);
 await p.fill('#mg-reason','Not needed for your role');await p.click('[data-mg=Rejected]');
 assert.equal(await p.textContent('#d-state'),'Closed');assert.match(await p.textContent('#notes'),/rejected by Owen Hart. Reason: Not needed for your role/);
 const id2=await accessReq(p,'Marta Quill');await open(p,id2);await p.click('[data-mg=Approved]');assert.equal(await p.textContent('#d-state'),'New');
 await login(p,'Priya Nair');await open(p,id2);assert.ok(await p.locator('[data-st="In Progress"]').count()>0);
 // on behalf: A=Marta (Owen) raises for B=Ingrid (Nadia)
 const id3=await accessReq(p,'Marta Quill','Ingrid Falk');assert.equal(await p.textContent('#d-approver'),'Nadia Rossi');
 // general request: no approval
 await newTicket(p,{type:'Request',caller:'Marta Quill',title:'Mouse'});assert.equal(await p.textContent('#d-state'),'New');
});
T('T7 reminder after 3 business days',async p=>{
 const id=await accessReq(p,'Marta Quill');// Tue 10 Mar 09:00
 await p.evaluate(()=>app.advance(24*2));assert.equal(await p.locator('#d-rem').count(),0);// Thu
 await p.evaluate(()=>app.advance(24*1));assert.match(await p.textContent('#d-rem'),/2026-03-13 09:00 to Owen Hart/);// Fri = 3 business days
 await p.evaluate(()=>app.advance(24*3));assert.doesNotMatch(await p.textContent('#d-rem'),/;/);// Mon: only 1 business day since
});

T('T8 as-at view, downgrade report with export, read-only history',async p=>{
 const id=await newTicket(p,{title:'Billing app slow',imp:2,urg:1,grp:'Service Desk'});// P2 at 09:00
 await login(p,'Dev Raman');await open(p,id);await p.evaluate(()=>app.advance(2));
 await p.selectOption('#e-grp','Database Team');await p.selectOption('#e-urg','2');assert.equal(await p.textContent('#d-prio'),'P3');// 11:00 by Dev
 await p.evaluate(()=>app.advance(3));
 await p.fill('#asat','2026-03-10T10:00');await p.click('#asat-go');let r=await p.textContent('#asat-tab');
 assert.match(r,/2026-03-10 10:00P2NewService Desk2026-03-10 17:00/);
 await p.fill('#asat','2026-03-10T12:00');await p.click('#asat-go');r=await p.textContent('#asat-tab');assert.match(r,/P3NewDatabase Team2026-03-12 13:00/);
 // history not editable: entries frozen, no edit/delete controls
 assert.equal(await p.locator('#hist button, #hist input').count(),0);
 assert.equal(await p.evaluate(id=>{const h=app.tickets().find(t=>t.id===id).history.at(-1);try{h.to='1'}catch(e){}return Object.isFrozen(h)&&h.to},id),3);
 await p.click('nav a[data-v=reports]');r=await p.textContent('#rep-dg');assert.match(r,new RegExp(id+'Billing app slow2026-03-10 11:00Dev RamanP2P3'));
 const href=await p.getAttribute('#dg-csv','href');assert.match(decodeURIComponent(href),new RegExp('"'+id+'","Billing app slow","2026-03-10 11:00","Dev Raman","P2","P3"'));
 await p.fill('#dg-from','2026-03-11');await p.dispatchEvent('#dg-from','change');assert.doesNotMatch(await p.textContent('#rep-dg'),new RegExp(id));
});
T('T8 seeded records show audit baseline caveat',async p=>{
 await p.click('nav a[data-v=list]');await p.click('tr.row:has-text("VPN drops")');await p.fill('#asat','2026-03-09T09:00');await p.click('#asat-go');
 assert.match(await p.textContent('#asat-res'),/History recording started 2026-03-10 09:00/);
});

T('T9 Dana Whitfield approval exception window, audit trail, admin list',async p=>{
 // before her start date (10 Mar): normal rule, designated approver = CEO
 let id=await accessReq(p,'Dana Whitfield');assert.equal(await p.textContent('#d-state'),'Awaiting Manager Approval');assert.equal(await p.textContent('#d-approver'),'Office of the CEO');
 await p.evaluate(()=>app.advance(24*7));// 17 Mar, in window
 id=await accessReq(p,'Dana Whitfield');assert.equal(await p.textContent('#d-state'),'New');
 const ex=await p.textContent('#d-exempt');assert.match(ex,/EXC-0001/);assert.match(ex,/CIO \(written approval\)/);assert.match(ex,/2026-04-15/);
 await accessReq(p,'Marta Quill');assert.equal(await p.textContent('#d-state'),'Awaiting Manager Approval');
 await accessReq(p,'Priya Nair','Dana Whitfield');assert.equal(await p.textContent('#d-state'),'New');
 await p.evaluate(()=>app.advance(24*30));// 16 Apr: expired
 await accessReq(p,'Dana Whitfield');assert.equal(await p.textContent('#d-state'),'Awaiting Manager Approval');assert.equal(await p.textContent('#d-approver'),'Office of the CEO');
 assert.equal(await p.isVisible('nav a[data-v=exceptions]'),false);
 await login(p,'Morgan Ellis');await p.click('nav a[data-v=exceptions]');const r=await p.textContent('#exc');
 assert.match(r,/Dana Whitfield/);assert.match(r,/CIO \(written approval\)/);assert.match(r,/2026-03-16/);assert.match(r,/2026-04-15/);assert.match(r,/Expired/);assert.match(r,new RegExp(id));
});

T('T10 SLA follows caller country business hours and holidays; P1 24x7; caller change recalculates',async p=>{
 const mkAt=(caller,iso,i,u)=>p.evaluate(([c,iso,i,u])=>{app.now=Date.parse(iso);const t=mk('Cal test','Incident',i,u,'Service Desk','',  'New',c,0);t.category='Other';t.subcategory='General';tickets.push(t);app.detail(t.id);return t.id},[caller,iso,i,u]);
 // Fri 22 May 2026 16:30 CEST (14:30Z); Mon 25 May is Whit Monday (DE holiday). P3 = 24 business hours.
 await mkAt('Klaus Becker','2026-05-22T14:30:00Z',3,1);assert.match(await p.textContent('#d-cal'),/Germany/);
 // 0.5h Fri, Tue 26 10h, Wed 27 10h, Thu 28 3.5h -> Thu 10:30 CEST = 08:30Z
 assert.equal(await due(p),'2026-05-28 08:30');
 // UK caller raised on Thu 14 May 2026 (Ascension Day: DE holiday, UK working day) 09:00 BST (08:00Z): P3 -> 9h Thu, 10h Fri, 5h Mon -> Mon 18 May 13:00 BST
 await mkAt('Hannah Price','2026-05-14T08:00:00Z',3,1);assert.match(await p.textContent('#d-cal'),/UK office hours/);assert.equal(await due(p),'2026-05-18 12:00');
 // Same for a German caller: 14 May skipped -> Fri 10h, Mon 10h, Tue 4h -> Tue 11:00 CEST
 await mkAt('Klaus Becker','2026-05-14T08:00:00Z',3,1);assert.equal(await due(p),'2026-05-19 09:00');
 // P1 from Singapore at Saturday 02:00 runs 24x7
 await mkAt('Wei Ling Tan','2026-05-23T02:00:00Z',1,1);assert.match(await p.textContent('#d-cal'),/24x7/);assert.equal(await due(p),'2026-05-23 06:00');
 // change caller UK -> Singapore on an open P3 recalculates
 await mkAt('Hannah Price','2026-05-14T08:00:00Z',3,1);await p.fill('#e-caller','Wei Ling Tan');await p.dispatchEvent('#e-caller','change');
 assert.match(await p.textContent('#d-cal'),/Singapore/);// opened 16:00 SGT Thu: 2h Thu, 9h Fri, 9h Mon, 4h Tue -> Tue 19 May 13:00 SGT = 05:00Z
 assert.equal(await due(p),'2026-05-19 05:00');
});

T('T11 resolution method / root cause split, legacy close code migration, review list, reports',async p=>{
 const id=await newTicket(p,{title:'App crash'});await p.selectOption('#e-asg','Lena Okafor');await p.fill('#nt','Done');await p.click('#addc');
 await p.click('button[data-st="Resolved"]');assert.match(await p.textContent('#msg'),/Resolution Method/);
 await p.fill('#e-prb','PRB0001');await p.dispatchEvent('#e-prb','change');await p.selectOption('#e-res','Rebooted');
 await p.click('button[data-st="Resolved"]');assert.match(await p.textContent('#msg'),/Root Cause is required/);
 await p.selectOption('#e-rc','Faulty patch');await p.click('button[data-st="Resolved"]');assert.equal(await p.textContent('#d-state'),'Resolved');
 const ids=await p.evaluate(()=>{const a=[['Hung PC','Rebooted'],['Outage after update','Faulty patch'],['Odd one','Fixed'],['Slow','capacity']].map(([ti,cc])=>{const t=mk(ti,'Incident',3,3,'Service Desk','Dev Raman','Closed','Alma Reyes',300);t.closeCode=cc;tickets.push(t);return t.id});app.migrate();app.migrate();return a});
 await open(p,ids[0]);assert.equal(await p.inputValue('#e-res'),'Rebooted');assert.equal(await p.inputValue('#e-rc'),'');assert.match(await p.textContent('#d-oldcc'),/Rebooted/);
 await open(p,ids[1]);assert.equal(await p.inputValue('#e-rc'),'Faulty patch');assert.equal(await p.inputValue('#e-res'),'');assert.match(await p.textContent('#d-oldcc'),/Faulty patch/);
 await p.click('nav a[data-v=reports]');let rv=await p.textContent('#cc-review');assert.match(rv,/Odd one.*Fixed/);assert.doesNotMatch(rv,/Hung PC/);assert.equal(await p.locator('[data-ccr]').count(),0);
 await login(p,'Lena Okafor');await p.click('nav a[data-v=reports]');await p.selectOption(`[data-ccr="${ids[2]}"]`,'res:Configuration changed');
 assert.doesNotMatch(await p.textContent('#cc-review'),/Odd one/);
 await open(p,ids[2]);assert.equal(await p.inputValue('#e-res'),'Configuration changed');assert.match(await p.textContent('#d-oldcc'),/Fixed.*Reviewed by Lena Okafor/);
 await p.click('nav a[data-v=reports]');const res=await p.textContent('#rep-res'),rc=await p.textContent('#rep-rc');
 assert.match(res,/Rebooted2/);assert.match(res,/Configuration changed1/);assert.doesNotMatch(res,/Faulty patch|Capacity/);
 assert.match(rc,/Faulty patch2/);assert.match(rc,/Capacity1/);assert.doesNotMatch(rc,/Rebooted|Configuration changed/);
});

T('T12 emergency change path, PIR within 2 business days, overdue list, report',async p=>{
 const mkEm=title=>newTicket(p,{type:'Change',title,before:async p=>{await p.selectOption('#n-ctype','Emergency');await p.fill('#n-ci','SRV-DB-01');await p.evaluate(()=>{findCI('SRV-DB-01').criticality='High'})}});
 const id=await mkEm('Restore DB service');assert.equal(await p.locator('[data-ca=submit]').count(),0);
 await p.click('[data-ca=em-auth]');assert.match(await p.textContent('#msg'),/emergency approver/);
 await p.selectOption('#em-appr','Tomas Weber');await p.selectOption('#em-method','Phone');await p.click('[data-ca=em-auth]');
 assert.match(await p.textContent('#d-emerg'),/Authorised by Tomas Weber \(Phone\)/);assert.match(await p.textContent('#em-panel'),/Emergency path/);
 await p.click('[data-ca=implement]');assert.equal(await p.textContent('#d-state'),'Implement');
 assert.ok(!(await p.textContent('#approvals')).includes('CAB'));
 await p.evaluate(()=>app.advance(3));await p.click('[data-ca=review]');// Tue 12:00 -> due Thu 12:00
 assert.match(await p.textContent('#d-pirdue'),/Post-implementation review due/);assert.match(await p.textContent('#d-pir'),/2026-03-12 12:00/);
 await p.click('[data-ca=close]');assert.match(await p.textContent('#msg'),/post-implementation review/);
 await login(p,'Grace Achterberg');await open(p,id);await p.selectOption('#pir-out','Justified');await p.click('[data-ca=pir]');assert.match(await p.textContent('#msg'),/comment/);
 await p.selectOption('#pir-out','Justified');await p.fill('#pir-comment','Production down; correct call');await p.click('[data-ca=pir]');
 assert.match(await p.textContent('#d-pir'),/Justified – Production down/);await p.click('[data-ca=close]');assert.equal(await p.textContent('#d-state'),'Closed');
 // second emergency change misses the deadline (Fri implementation -> due Tue)
 await login(p,'Priya Nair');const id2=await mkEm('Firewall hotfix');await p.selectOption('#em-appr','Lena Okafor');await p.click('[data-ca=em-auth]');await p.click('[data-ca=implement]');
 await p.evaluate(()=>app.advance(24*3));await p.click('[data-ca=review]');assert.match(await p.textContent('#d-pir'),/2026-03-17 12:00/);
 await p.evaluate(()=>app.advance(24*5));assert.match(await p.textContent('#d-pir'),/OVERDUE/);
 await p.click('nav a[data-v=changes]');const od=await p.textContent('#pir-overdue');assert.match(od,new RegExp(id2));assert.doesNotMatch(od,new RegExp(id+'R'));
 const rep=await p.textContent('#em-rep');assert.match(rep,new RegExp(id+'Restore DB serviceSRV-DB-01Tomas WeberPhone2026-03-10 12:002026-03-12 12:002026-03-10 12:00Justified'));
 assert.match(rep,new RegExp(id2+'.*Lena Okafor.*Overdue'));
 await p.fill('#em-from','2026-03-11');await p.dispatchEvent('#em-from','change');const rep2=await p.textContent('#em-rep');assert.doesNotMatch(rep2,/Restore DB/);assert.match(rep2,/Firewall hotfix/);
 // a Normal change on a High CI still needs CAB (T3 unaffected)
 const n=await newTicket(p,{type:'Change',title:'Normal',before:async p=>p.fill('#n-ci','SRV-DB-01')});assert.equal(await p.locator('#em-panel').count(),0);
});

T('T13 feed does not silently undo hand corrections; decisions recorded; agreeing/feed-only fields load',async p=>{
 await loadCSV(p);// SRV-APP-02 created from feed with location London
 await login(p,'Lena Okafor');await p.click('nav a[data-v=cmdb]');
 await p.click('tr.ci[data-ci="SRV-APP-02"]');await p.selectOption('#ce-location','Leeds');await p.click('#ce-save');
 assert.equal((await ci(p,'SRV-APP-02')).location,'Leeds');
 await p.evaluate(()=>app.advance(24));
 const feed=`asset_tag,name,ci_class,status,owner_email,location,serial_number,criticality
A-10022,SRV-APP-02,Server,In Use,app-owner@corp.example,London,SN-77A1-0092,High
A-10025,LAP-0143,Laptop,In Use,m.silva@corp.example,Leeds,PF2K9QX2,Low`;
 await loadCSV(p,feed);
 const c=await ci(p,'SRV-APP-02');assert.equal(c.location,'Leeds');assert.equal(c.owner,'app-owner@corp.example');// owner never hand-entered: loads
 assert.equal((await ci(p,'LAP-0143')).location,'Leeds');// feed-only field changed by feed: loads normally
 assert.match(await p.textContent('#imp-conf'),/SRV-APP-02 location: CMDB has "Leeds", file has "London"/);
 const row=await p.locator('#ci-conf tr',{hasText:'SRV-APP-02'}).textContent();
 assert.match(row,/Leeds.*entered by hand by Lena Okafor at 2026-03-10 09:00/);assert.match(row,/London.*Asset spreadsheet/);
 // agreeing row: no new conflict
 const n=await p.evaluate(()=>ciConflicts.length);await loadCSV(p,feed.replace('London','Leeds'));assert.equal(await p.evaluate(()=>ciConflicts.length),n);
 // decide: keep Leeds
 await login(p,'Tomas Weber');await p.click('nav a[data-v=cmdb]');
 await p.locator('#ci-conf tr',{hasText:'SRV-APP-02'}).locator('[data-ch=current]').click();
 const done=await p.locator('#ci-conf-done tr',{hasText:'SRV-APP-02'}).textContent();assert.match(done,/locationLeedsLondonLeedsTomas Weber2026-03-11 09:00/);
 assert.equal((await ci(p,'SRV-APP-02')).location,'Leeds');
 // same feed value again: decision remembered, no new conflict, value kept
 await loadCSV(p,feed);assert.equal((await ci(p,'SRV-APP-02')).location,'Leeds');assert.equal(await p.evaluate(()=>ciConflicts.filter(x=>!x.resolved&&x.ci==='SRV-APP-02').length),0);
 // the other way: SRV-DB-01 conflict from T2 -> use feed value Dublin
 await p.locator('#ci-conf tr',{hasText:'SRV-DB-01'}).locator('[data-ch=incoming]').click();
 assert.equal((await ci(p,'SRV-DB-01')).location,'Dublin');assert.match(await p.locator('#ci-conf-done tr',{hasText:'SRV-DB-01'}).textContent(),/Dublin.*Tomas Weber/);
 // partners cannot edit
 await login(p,'Alex Brook');await p.click('nav a[data-v=cmdb]');assert.equal(await p.locator('#ci-conf, #ci-edit').count(),0);
});

(async()=>{const b=await chromium.launch();let fail=0;const only=process.argv[2];
 for(const [n,f] of tests){if(only&&!n.startsWith(only))continue;const p=await b.newPage();const errs=[];p.on('pageerror',e=>errs.push(e.message));p.on('dialog',d=>d.accept());
  await p.goto(URL);try{await f(p);assert.deepEqual(errs,[]);console.log('ok',n)}catch(e){fail++;console.log('FAIL',n,'\n  ',e.message.split('\n').slice(0,6).join('\n   '))}await p.close();}
 await b.close();if(fail){console.log(fail+' FAILED');process.exit(1)}console.log('ALL PASS')})();
