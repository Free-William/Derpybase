// Tests for change tickets T1..T13. Run: node test-tickets.js
const {chromium}=require('playwright');const assert=require('assert');
const URL='file://'+__dirname+'/index.html';
let n=0;const ok=m=>console.log('ok '+(++n)+' '+m);
const T=s=>Date.parse(s);const H=3600000,D=86400000;
let browser,errs=[];
async function fresh(clock){const ctx=await browser.newContext();const p=await ctx.newPage();p.on('pageerror',e=>errs.push(e.message));await p.goto(URL);
 if(clock)await p.evaluate(c=>SD.setClock(c),T(clock));return p}
const clock=(p,s)=>p.evaluate(c=>SD.setClock(c),typeof s==='number'?s:T(s));
const upd=(p,ent,id,ch,user)=>p.evaluate(([e,i,c,u])=>{const r=SD.update(e,i,c,u);SD.render();return r},[ent,id,ch,user||'Marisol Quenby']);
const sla=(p,id)=>p.evaluate(i=>SD.slaOf(SD.state,i),id);
const nextId=(p,ent)=>p.evaluate(e=>SD.nextId(e),ent);
async function newInc(p,ch,user){const id=await nextId(p,'incident');const r=await upd(p,'incident',id,Object.assign({short_description:'test incident',status:'In Progress',priority:'P3',assignment_group:'Service Desk',category:'Hardware',subcategory:'Laptop'},ch),user);assert.deepEqual(r.errors,[],JSON.stringify(r.errors));return id}
const tests=[];const test=(name,fn)=>tests.push([name,fn]);

// ---------------- T1 ----------------
test('T1 awaiting-caller pause keeps remaining time',async()=>{
 const p=await fresh('2026-12-09T10:00:00Z');const id=await newInc(p,{priority:'P3'});
 await clock(p,'2026-12-09T12:00:00Z');const before=await sla(p,id);
 assert(Math.abs(before.remaining-28*H)<5000,before.remaining);
 await upd(p,'incident',id,{status:'On Hold',hold_reason:'Awaiting Caller'});
 await clock(p,'2026-12-11T15:00:00Z');const mid=await sla(p,id);assert.equal(mid.state,'Paused');
 await upd(p,'incident',id,{status:'In Progress'});const after=await sla(p,id);
 assert(Math.abs(after.remaining-before.remaining)<5000,[before.remaining,after.remaining]);
 assert.equal(after.pauses.length,1);assert(after.pauses[0].from&&after.pauses[0].to);
 await p.click('tr[data-id='+id+']');const txt=await p.locator('#slaPauses').innerText();
 assert(/\d{4}-\d\d-\d\d \d\d:\d\d:\d\d/.test(txt)&&!txt.includes('still paused'));ok('T1 remaining unchanged across Awaiting Caller hold; pause shown with start/end');
});
test('T1 other hold reasons keep running; closed incidents corrected',async()=>{
 const p=await fresh('2026-12-09T10:00:00Z');const id=await newInc(p,{priority:'P3'});
 await upd(p,'incident',id,{status:'On Hold',hold_reason:'Awaiting Vendor'});await clock(p,'2026-12-10T10:00:00Z');
 const s=await sla(p,id);assert.equal(s.state,'In progress');assert(s.remaining<21*H,s.remaining);ok('T1 Awaiting Vendor keeps timer running');
 const id2=await newInc(p,{priority:'P3'});await upd(p,'incident',id2,{status:'On Hold',hold_reason:'Awaiting Caller'});
 await clock(p,'2026-12-18T10:00:00Z');await upd(p,'incident',id2,{status:'In Progress'});await clock(p,'2026-12-18T12:00:00Z');await upd(p,'incident',id2,{status:'Closed',resolution_method:'Rebooted'});
 const s2=await sla(p,id2);assert.equal(s2.state,'Met');ok('T1 closed incident with caller wait shows Met, not Breached');
 const bad=await upd(p,'incident',await nextId(p,'incident'),{short_description:'x',status:'On Hold',priority:'P4',category:'Other',subcategory:'Other'});assert(bad.errors.length&&bad.errors[0].includes('on-hold reason'));ok('T1 On Hold requires a reason');
});

// ---------------- T2 ----------------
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
const ciByName=(p,n)=>p.evaluate(n=>{const f=Object.values(SD.state.facts).find(f=>f.ent==='ci'&&f.field==='name'&&f.value===n);return f?f.id:null},n);
const ciVal=(p,id,f)=>p.evaluate(([i,f])=>(SD.state.facts['ci|'+i+'|'+f]||{}).value,[id,f]);
const ciCount=p=>p.evaluate(()=>Object.values(SD.state.records).filter(r=>r.ent==='ci').length);
test('T2 CMDB spreadsheet load',async()=>{
 const p=await fresh();const db=await ciByName(p,'SRV-DB-01');assert(db);assert.equal(await ciVal(p,db,'location'),'London');
 const n0=await ciCount(p);
 await p.click('[data-act=nav][data-view=import]');await p.fill('#cmdbText',CSV);await p.click('#cmdbGo');
 const conf=await p.locator('#cmdbConflicts').innerText();assert(conf.includes('SRV-DB-01')&&conf.includes('London')&&conf.includes('Dublin'));
 assert.equal(await ciVal(p,db,'location'),'London');ok('T2 SRV-DB-01 keeps London, conflict listed London vs Dublin');
 const rej=await p.locator('#cmdbRejected').innerText();
 assert(/A-10026.*Name is blank/.test(rej)&&/A-10027.*Unknown class "NETAPPL"/.test(rej)&&/A-10028.*Unknown status "RETRD"/.test(rej));
 for(const nm of ['FW-EDGE-01','LAP-0144'])assert(!(await ciByName(p,nm)));ok('T2 blank name / unknown class / unknown status rejected with reasons');
 const n1=await ciCount(p);assert.equal(n1-n0,8);// 13 rows - 3 rejected - 1 dup - SRV-DB-01 existing
 assert((await p.locator('#cmdbDup').innerText()).includes('A-10024'));
 await p.fill('#cmdbText',CSV);await p.click('#cmdbGo');assert.equal(await ciCount(p),n1);
 assert(await p.evaluate(()=>Object.values(SD.state.holds).filter(h=>h.status==='open'&&h.ent==='ci'&&h.field==='location'&&h.value==='Dublin').length===1));
 ok('T2 duplicate row loads once; reload creates nothing new and no duplicate holds');
 const lap=await ciByName(p,'LAP-0145');assert.equal(await ciVal(p,lap,'location'),'London');assert.equal(await ciVal(p,lap,'criticality'),'Low');
 await p.click('[data-act=nav][data-view=ci]');await p.fill('#q','LAP-0145');await p.click('#qGo');
 assert.equal(await p.locator('#list tr.row').count(),1);
 const inc=await newInc(p,{});const r=await upd(p,'incident',inc,{ci:lap});assert.deepEqual(r.errors,[]);
 assert.equal(await p.evaluate(i=>SD.state.facts['incident|'+i+'|ci'].value,inc),lap);
 const bad=await upd(p,'incident',inc,{ci:'CI-9999'});assert(bad.results[0].status==='held-invalid');
 ok('T2 case variants normalised; LAP-0145 searchable and linkable to an incident');
});

// ---------------- T3 ----------------
const act=(p,id,a,u,c)=>p.evaluate(([i,a,u,c])=>{const r=SD.changeAction(i,a,u,c);SD.render();return r},[id,a,u,c]);
async function newChg(p,ch,user){const id=await nextId(p,'change');const r=await upd(p,'change',id,Object.assign({short_description:'test change',state:'Assess',type:'Normal',risk:'Moderate',requested_by:'Kofi Ansel-Reyes'},ch),user||'Kofi Ansel-Reyes');assert.deepEqual(r.errors,[]);return id}
test('T3 CAB approval for Normal changes on High-criticality CIs',async()=>{
 const p=await fresh();const db=await ciByName(p,'SRV-DB-01');const lap=await p.evaluate(()=>{SD.ingest('ci','CI-0200','name','LAP-9000',{kind:'person',name:'Ilse Brannigan'});SD.ingest('ci','CI-0200','criticality','Low',{kind:'person',name:'Ilse Brannigan'});return 'CI-0200'});
 const c1=await newChg(p,{ci:db});assert.equal((await act(p,c1,'submit','Kofi Ansel-Reyes')).status,'Awaiting team lead');
 assert((await act(p,c1,'tl-approve','Kofi Ansel-Reyes')).error);// own change
 assert.equal((await act(p,c1,'tl-approve','Taddeo Orvik')).status,'Awaiting CAB');
 let r=await upd(p,'change',c1,{state:'Scheduled'},'Kofi Ansel-Reyes');assert(r.errors.length&&r.errors[0].includes('CAB'));
 assert((await act(p,c1,'cab-approve','Taddeo Orvik')).error);// not CAB
 assert.equal((await act(p,c1,'cab-approve','Jonas Whitlock-Ade')).status,'Approved');
 r=await upd(p,'change',c1,{state:'Scheduled'},'Kofi Ansel-Reyes');assert.deepEqual(r.errors,[]);assert.equal(await p.evaluate(i=>SD.state.facts['change|'+i+'|state'].value,c1),'Scheduled');
 ok('T3 High-criticality Normal change needs CAB before Scheduled');
 const c2=await newChg(p,{ci:lap});await act(p,c2,'submit','Kofi Ansel-Reyes');assert.equal((await act(p,c2,'tl-approve','Taddeo Orvik')).status,'Approved');
 assert.deepEqual((await upd(p,'change',c2,{state:'Scheduled'},'Kofi Ansel-Reyes')).errors,[]);ok('T3 Low-criticality change schedulable after team lead only');
 const c3=await newChg(p,{ci:db});await act(p,c3,'submit','Kofi Ansel-Reyes');await act(p,c3,'tl-approve','Marisol Quenby');
 assert((await act(p,c3,'cab-question','Ilse Brannigan','')).error);
 assert.equal((await act(p,c3,'cab-question','Ilse Brannigan','What is the rollback plan?')).status,'Returned with question');
 await p.click('[data-act=nav][data-view=change]');await p.click('tr[data-id='+c3+']');
 assert((await p.locator('#cabQuestion').innerText()).includes('rollback plan'));
 assert((await act(p,c3,'resubmit','Taddeo Orvik')).error);
 await p.selectOption('#user','Kofi Ansel-Reyes');await p.click('#wf-resubmit');assert.equal(await p.locator('#apprStatus').innerText(),'Awaiting CAB');
 ok('T3 send back with question returns to requester; resubmit goes to CAB');
 const steps=await p.locator('#apprSteps').innerText();
 for(const x of ['Submitted for approval\tKofi Ansel-Reyes','Team lead approved\tMarisol Quenby','CAB sent back with question\tIlse Brannigan','Resubmitted to CAB\tKofi Ansel-Reyes'])assert(steps.includes(x),x);
 assert(/\d{4}-\d\d-\d\d \d\d:\d\d:\d\d/.test(steps));
 const c4=await newChg(p,{ci:db});await act(p,c4,'submit','Kofi Ansel-Reyes');await act(p,c4,'tl-approve','Marisol Quenby');
 await act(p,c4,'cab-reject','Jonas Whitlock-Ade','Too risky at month end');
 assert.equal(await p.evaluate(i=>SD.state.facts['change|'+i+'|state'].value,c4),'Cancelled');
 ok('T3 approval history shows who and when at each step; reject cancels');
});

// ---------------- T4 ----------------
test('T4 partner users see only Partner Desktop work',async()=>{
 const p=await fresh();const db=await ciByName(p,'SRV-DB-01');
 const pi=await newInc(p,{assignment_group:'Partner Desktop',short_description:'Partner laptop issue',ci:db});
 const hr=await newInc(p,{assignment_group:'Service Desk',short_description:'HR case - confidential'});
 await p.selectOption('#user','Rhys Calloway');
 const ids=await p.locator('#list tr.row').evaluateAll(r=>r.map(x=>x.dataset.id));assert.deepEqual(ids,[pi]);
 await p.fill('#q','HR case');await p.click('#qGo');assert.equal(await p.locator('#list tr.row').count(),0);
 await p.evaluate(i=>location.hash='incident/'+i,hr);await p.waitForSelector('#refused');
 await p.evaluate(()=>location.hash='incident/INC0010001');await p.waitForSelector('#refused');
 assert((await upd(p,'incident',hr,{priority:'P4'},'Rhys Calloway')).errors[0].includes('refused'));
 await p.evaluate(i=>location.hash='incident/'+i,pi);await p.waitForSelector('#saveBtn');
 ok('T4 partner sees only Partner Desktop incidents in list/search; other links refused');
 const nav=await p.locator('#nav').innerText();assert(!nav.includes('Changes'));assert.equal(await p.locator('#signBtn').count(),0);
 await p.evaluate(()=>location.hash='change/CHG0000101');await p.waitForSelector('#refused');
 assert((await p.evaluate(()=>SD.changeAction('CHG0000101','submit','Rhys Calloway'))).error);
 ok('T4 partner cannot see Changes or approve anything');
 await p.click('[data-act=nav][data-view=ci]');const cis=await p.locator('#list tr.row').evaluateAll(r=>r.map(x=>x.dataset.id));assert.deepEqual(cis,[db]);
 assert.equal(await p.locator('#newBtn').count(),0);await p.click('tr[data-id='+db+']');assert.equal(await p.locator('#saveBtn').count(),0);
 assert((await upd(p,'ci',db,{location:'Leeds'},'Rhys Calloway')).errors.length);assert((await upd(p,'ci','CI-0999',{name:'x'},'Rhys Calloway')).errors.length);
 ok('T4 partner can view linked CIs but not edit or create CIs');
 await p.selectOption('#user','Priya Lanterman');await p.click('[data-act=nav][data-view=incident]');
 const all=await p.locator('#list tr.row').evaluateAll(r=>r.map(x=>x.dataset.id));assert(all.includes(pi)&&all.includes(hr)&&all.length>=7);
 ok('T4 internal agent still sees all incidents including Partner Desktop');
});

// ---------------- T5 ----------------
// Simulate records written before this release (old single-level category values) by appending to the stored log and reloading.
async function legacy(p,recs){await p.evaluate(recs=>{const log=SD.log.slice();let seq=log.reduce((m,e)=>Math.max(m,e.seq),0),t=log[log.length-1].t;
 for(const r of recs)for(const f in r.fields)log.push({k:'set',ent:r.ent||'incident',id:r.id,field:f,value:r.fields[f],source:{kind:'import',name:'Legacy ticket export 2026-11'},t:++t,seq:++seq});
 localStorage.setItem('sd_log_v1',JSON.stringify(log))},recs);await p.reload()}
test('T5 category and subcategory',async()=>{
 const p=await fresh();
 await legacy(p,[{id:'INC0010050',fields:{short_description:'Forgot password',status:'Closed',priority:'P4',category:'Password Reset'}},
  {id:'INC0010051',fields:{short_description:'PC will not boot',status:'Closed',priority:'P3',category:'PC Hardware'}},
  {id:'INC0010052',fields:{short_description:'Desktop fan noisy',status:'In Progress',priority:'P4',category:'Desktop'}}]);
 await p.click('#newBtn');await p.selectOption('#new-category','Hardware');
 const subs=await p.locator('#new-subcategory option').evaluateAll(o=>o.map(x=>x.textContent).filter(Boolean));
 assert.deepEqual(subs,['Laptop','Desktop','Printer','Peripheral','Mobile Device','Server','General']);
 await p.fill('#new-short_description','No subcategory');await p.click('[data-act=create]');assert((await p.locator('#msg').innerText()).includes('both required'));
 await p.selectOption('#new-category','Hardware');await p.selectOption('#new-subcategory','Laptop');await p.selectOption('#new-priority','P3');await p.click('[data-act=create]');
 assert.equal(await p.locator('#f-subcategory').inputValue(),'Laptop');
 const r=await upd(p,'incident',await nextId(p,'incident'),{short_description:'x',category:'Hardware',subcategory:'Password'});assert(r.errors[0].includes('not a subcategory'));
 ok('T5 Hardware shows only Hardware subcategories; both required');
 await p.evaluate(()=>location.hash='incident/INC0010050');await p.waitForSelector('#f-category');
 assert.equal(await p.locator('#f-category').inputValue(),'Access');assert.equal(await p.locator('#f-subcategory').inputValue(),'Password');
 assert((await p.locator('tr[data-field-row=legacy_category]').innerText()).includes('Password Reset'));
 await p.evaluate(()=>location.hash='incident/INC0010051');await p.waitForFunction(()=>document.querySelector('#f-subcategory')&&document.querySelector('#f-subcategory').value==='Desktop');
 assert.equal(await p.locator('#f-category').inputValue(),'Hardware');assert((await p.locator('tr[data-field-row=legacy_category]').innerText()).includes('PC Hardware'));
 ok('T5 old values shown as Access/Password and Hardware/Desktop; closed incident keeps original category');
 await p.click('[data-act=nav][data-view=report]');const rep=await p.locator('#rptByCat').innerText();
 assert(!/blank|unknown|Unmapped/i.test(rep),rep);
 const hw=+(await p.locator('#rptByCat tr[data-cat=Hardware] .n').innerText());assert(hw>=3,rep);assert(rep.includes('Software'));assert(rep.includes('Access'));
 ok('T5 by-category report groups old and new incidents under new categories');
});

// ---------------- T6 ----------------
test('T6 P1 4-hour target from 1 March 2027',async()=>{
 const p=await fresh('2027-02-20T09:00:00Z');const old=await newInc(p,{priority:'P1'});
 const feb=await newInc(p,{priority:'P1'});await clock(p,'2027-02-20T10:00:00Z');await upd(p,'incident',feb,{status:'Resolved',resolution_method:'Rebooted'});
 await clock(p,'2027-03-02T09:00:00Z');const s0=await sla(p,old);assert.equal(s0.targetHours,8);assert(Math.abs(s0.breachAt-T('2027-02-20T17:00:00Z'))<5000);
 const nw=await newInc(p,{priority:'P1'});const s1=await sla(p,nw);assert.equal(s1.targetHours,4);assert(Math.abs(s1.due-T('2027-03-02T13:00:00Z'))<5000,new Date(s1.due));
 assert.equal(s1.response.target,15*60000);
 ok('T6 new P1 due 4h after opening; P1 opened before the date keeps 8h');
 const up=await newInc(p,{priority:'P3'});await clock(p,'2027-03-02T10:00:00Z');await upd(p,'incident',up,{priority:'P1'});
 const s2=await sla(p,up);assert.equal(s2.targetHours,4);assert(Math.abs(s2.due-T('2027-03-02T13:00:00Z'))<5000);
 const p3=await sla(p,await newInc(p,{priority:'P3'}));assert.equal(p3.targetHours,30);
 ok('T6 P3 upgraded to P1 after the date gets 4h; P3 unchanged');
 await clock(p,'2027-03-02T11:00:00Z');await upd(p,'incident',nw,{status:'Resolved',resolution_method:'Rebooted'});
 await p.click('[data-act=nav][data-view=report]');await p.click('#rpt-slamonth');
 assert((await p.locator('#rptSla tr[data-m="2027-03"][data-p=P1] .tgt').innerText()).startsWith('4h'));
 assert((await p.locator('#rptSla tr[data-m="2027-02"][data-p=P1] .tgt').innerText()).startsWith('8h'));
 await p.selectOption('#slaMonth','2027-03');assert.equal(await p.locator('#rptSla tr[data-m="2027-02"]').count(),0);
 ok('T6 compliance report: March P1s against 4h, February P1s against 8h');
});

// ---------------- T7 ----------------
async function newReq(p,ch,user){const id=await nextId(p,'request');const r=await upd(p,'request',id,Object.assign({short_description:'Access to ledger app',catalog_item:'Application Access',application:'Ledger (Finance)',assignment_group:'Access Management'},ch),user);assert.deepEqual(r.errors,[]);return id}
const rq=(p,id)=>p.evaluate(i=>SD.requestApproval(SD.state,i),id);
const ract=(p,id,a,u,c)=>p.evaluate(([i,a,u,c])=>{const r=SD.requestAction(i,a,u,c);SD.render();return r},[id,a,u,c]);
test('T7 application access needs line manager approval',async()=>{
 const p=await fresh('2026-12-07T10:00:00Z');const r1=await newReq(p,{},'Kofi Ansel-Reyes');
 assert.equal(await p.evaluate(i=>SD.state.facts['request|'+i+'|status'].value,r1),'Awaiting Manager Approval');assert.equal((await rq(p,r1)).approver,'Taddeo Orvik');
 const f=await upd(p,'request',r1,{status:'In Fulfilment'},'Ilse Brannigan');assert(f.errors[0].includes('Fulfilment cannot start'));
 ok('T7 Application Access request awaits manager approval; fulfilment blocked');
 assert((await ract(p,r1,'approve','Ilse Brannigan')).error);assert((await ract(p,r1,'reject','Taddeo Orvik','')).error);
 await p.selectOption('#user','Taddeo Orvik');await p.evaluate(i=>location.hash='request/'+i,r1);await p.waitForSelector('#reqReject');
 await p.fill('#reqReason','Not needed for your role');await p.click('#reqReject');
 assert.equal(await p.evaluate(i=>SD.state.facts['request|'+i+'|status'].value,r1),'Closed - Rejected');
 await p.selectOption('#user','Kofi Ansel-Reyes');assert((await p.locator('#rejectReason').innerText()).includes('Not needed for your role'));
 assert((await p.locator('#reqNotes').innerText()).includes('Kofi Ansel-Reyes'));
 const r2=await newReq(p,{},'Kofi Ansel-Reyes');assert.equal((await ract(p,r2,'approve','Taddeo Orvik','ok')).status,'Approved');
 assert.deepEqual((await upd(p,'request',r2,{status:'In Fulfilment'},'Ilse Brannigan')).errors,[]);
 ok('T7 manager approves or rejects with reason; rejection closes and requester sees reason');
 const r3=await newReq(p,{requested_for:'Priya Lanterman'},'Kofi Ansel-Reyes');assert.equal((await rq(p,r3)).approver,'Marisol Quenby');
 ok('T7 request on behalf of B goes to B\'s manager');
 await clock(p,'2026-12-09T10:00:00Z');await p.evaluate(()=>SD.runReminders());assert(!(await rq(p,r3)).reminded);
 await clock(p,'2026-12-10T10:30:00Z');await p.evaluate(()=>SD.runReminders());const a3=await rq(p,r3);assert(a3.reminded);
 assert(a3.notes.some(n=>n.kind==='reminder'&&n.to==='Marisol Quenby'));await p.evaluate(()=>SD.runReminders());assert.equal((await rq(p,r3)).notes.filter(n=>n.kind==='reminder').length,1);
 const hw=await newReq(p,{catalog_item:'Hardware Request'},'Kofi Ansel-Reyes');assert.equal((await rq(p,hw)).status,'Not required');
 ok('T7 reminder sent to manager after 3 business days (once); other catalogue items unaffected');
});

// ---------------- T8 ----------------
test('T8 incident as at a past time; priority downgrade report',async()=>{
 const p=await fresh('2026-12-07T08:30:00Z');const id=await newInc(p,{priority:'P2',assignment_group:'Service Desk'});
 await clock(p,'2026-12-07T10:00:00Z');await upd(p,'incident',id,{priority:'P3',assignment_group:'Field Support',status:'On Hold',hold_reason:'Awaiting Vendor'},'Marisol Quenby');
 await clock(p,'2026-12-07T11:00:00Z');
 await p.evaluate(i=>location.hash='incident/'+i,id);await p.waitForSelector('#incAsof');
 const local=await p.evaluate(()=>{const d=new Date(Date.parse('2026-12-07T09:00:00Z'));const q=n=>String(n).padStart(2,'0');return d.getFullYear()+'-'+q(d.getMonth()+1)+'-'+q(d.getDate())+'T'+q(d.getHours())+':'+q(d.getMinutes())});
 await p.fill('#incAsof',local);await p.click('#incAsofGo');
 assert.equal(await p.locator('#atPrio').innerText(),'P2');assert.equal(await p.locator('#atStatus').innerText(),'In Progress');assert.equal(await p.locator('#atGroup').innerText(),'Service Desk');
 const due=await p.locator('#atDue').innerText();const exp=await p.evaluate(()=>{const d=new Date(Date.parse('2026-12-08T08:30:00Z'));const q=n=>String(n).padStart(2,'0');return d.getFullYear()+'-'+q(d.getMonth()+1)+'-'+q(d.getDate())+' '+q(d.getHours())+':'+q(d.getMinutes())});
 assert(due.startsWith(exp),due+' vs '+exp);// P2 = 10 business hours from 08:30 Monday
 assert.equal(await p.locator('#saveBtn').count(),0);
 await p.click('[data-act=asof-clear]');assert.equal(await p.locator('#atPrio').innerText(),'P3');
 ok('T8 incident shown as it was at a chosen past time (priority, status, group, SLA due)');
 await p.click('[data-act=nav][data-view=report]');await p.click('#rpt-downgrades');
 const row=await p.locator('#rptDown tr[data-id='+id+']').innerText();
 assert(row.includes('Marisol Quenby')&&/P2\s+P3/.test(row)&&/2026-12-07 \d\d:00:00/.test(row),row);
 ok('T8 downgrade report lists user, timestamp, P2 -> P3');
 assert(!(await p.evaluate(()=>!!(SD.deleteHistory||SD.editHistory))));
 assert(await p.evaluate(()=>SD.verifyLog().ok));
 await p.evaluate(i=>{const l=JSON.parse(localStorage.getItem('sd_log_v1'));const e=l.find(e=>e.id===i&&e.field==='priority'&&e.value==='P3');e.value='P2';localStorage.setItem('sd_log_v1',JSON.stringify(l))},id);
 await p.reload();await p.click('[data-act=nav][data-view=report]');await p.click('#rpt-downgrades');
 assert((await p.locator('#integrity').innerText()).includes('FAILED'));
 ok('T8 history has no edit/delete path, and tampering with stored history is detected');
 const p2=await fresh('2026-12-07T08:00:00Z');const id2=await newInc(p2,{priority:'P2'});await clock(p2,'2026-12-08T09:00:00Z');await upd(p2,'incident',id2,{priority:'P4'});
 await p2.click('[data-act=nav][data-view=report]');await p2.click('#rpt-downgrades');
 await p2.fill('#dgFrom','2026-12-09');await p2.click('#dgGo');assert.equal(await p2.locator('#rptDown tr[data-id='+id2+']').count(),0);
 await p2.fill('#dgFrom','2026-12-08');await p2.fill('#dgTo','2026-12-08');await p2.click('#dgGo');assert.equal(await p2.locator('#rptDown tr[data-id='+id2+']').count(),1);
 const [dl]=await Promise.all([p2.waitForEvent('download'),p2.click('#dgExport')]);const fs=require('fs');const csv=fs.readFileSync(await dl.path(),'utf8');
 assert(csv.startsWith('incident,changed_at,changed_by')&&csv.includes(id2+',2026-12-08')&&csv.includes(',P2,P4'));
 ok('T8 report filters by date range and exports CSV');
});

// ---------------- T9 ----------------
test('T9 time-boxed approval exception for the interim CFO',async()=>{
 const p=await fresh('2026-12-04T15:00:00Z');
 await p.selectOption('#user','Marisol Quenby');assert(!(await p.locator('#nav').innerText()).includes('Exceptions'));
 assert((await p.evaluate(()=>SD.addException({person:'Dana Whitfield',authorisedBy:'Oskar Feldmann',startDate:'2026-12-07',days:30,reason:'x'},'Marisol Quenby'))).error);
 await p.selectOption('#user','Ilse Brannigan');await p.click('[data-act=nav][data-view=exceptions]');
 await p.selectOption('#excPerson','Dana Whitfield');await p.selectOption('#excBy','Oskar Feldmann');await p.fill('#excStart','2026-12-07');
 await p.fill('#excReason','Interim CFO reports to the board, no line manager; CIO written approval');await p.click('#excAdd');
 assert((await p.locator('#msg').innerText()).includes('EXC0001'));
 await clock(p,'2026-12-08T10:00:00Z');
 const d1=await newReq(p,{requested_for:'Dana Whitfield'},'Dana Whitfield');const a1=await rq(p,d1);
 assert.equal(a1.status,'Approved by exception');assert.equal(await p.evaluate(i=>SD.state.facts['request|'+i+'|status'].value,d1),'Approved');
 assert.deepEqual((await upd(p,'request',d1,{status:'In Fulfilment'},'Kofi Ansel-Reyes')).errors,[]);
 await p.evaluate(i=>location.hash='request/'+i,d1);await p.waitForSelector('#reqException');
 const ex=await p.locator('#reqException').innerText();assert(ex.includes('EXC0001')&&ex.includes('Oskar Feldmann')&&ex.includes('2027-01-06'));
 ok('T9 Dana\'s request in window goes straight to fulfilment, showing exception, approver and end date');
 const o=await newReq(p,{requested_for:'Priya Lanterman'},'Priya Lanterman');assert.equal((await rq(p,o)).status,'Awaiting Manager Approval');
 ok('T9 other users still wait for line manager approval');
 await clock(p,'2027-01-07T10:00:00Z');const d2=await newReq(p,{requested_for:'Dana Whitfield'},'Dana Whitfield');const a2=await rq(p,d2);
 assert.equal(a2.status,'Awaiting Manager Approval');assert.equal(a2.approver,'Morwenna Achterberg');
 assert.equal((await ract(p,d2,'approve','Morwenna Achterberg','ok')).status,'Approved');
 ok('T9 after the window Dana\'s request goes to her designated approver (CEO)');
 await p.evaluate(()=>SD.addException({person:'Kofi Ansel-Reyes',authorisedBy:'Oskar Feldmann',startDate:'2027-01-05',days:10,reason:'Cover'},'Ilse Brannigan'));
 await p.selectOption('#user','Ilse Brannigan');await p.click('[data-act=nav][data-view=exceptions]');
 const tb=await p.locator('#excTable').innerText();
 assert(/EXC0001\tDana Whitfield.*Interim CFO.*\tOskar Feldmann\tIlse Brannigan.*2026-12-07.*2027-01-06.*\tExpired/.test(tb),tb);assert(/EXC0002\tKofi Ansel-Reyes.*Active/.test(tb));
 ok('T9 administrator sees active and expired exceptions with person, reason, approver and dates');
});

// ---------------- T10 ----------------
test('T10 SLA follows caller country business hours and holidays',async()=>{
 const p=await fresh('2027-05-14T14:30:00Z');// Friday 16:30 in Berlin
 const de=await newInc(p,{priority:'P3',caller:'Priya Lanterman'});const s=await sla(p,de);
 assert.equal(s.calendar.id,'DE');assert(Math.abs(s.due-T('2027-05-20T14:30:00Z'))<5000,new Date(s.due).toISOString());// skips weekend and Whit Monday 17 May
 ok('T10 German caller: German hours, weekend and German holiday skipped');
 await clock(p,'2027-05-17T08:00:00Z');// Monday 09:00 London, German holiday, UK working day
 const uk=await newInc(p,{priority:'P3',caller:'Kofi Ansel-Reyes'});const su=await sla(p,uk);assert.equal(su.calendar.id,'UK');
 assert(Math.abs(su.due-T('2027-05-20T08:00:00Z'))<5000,new Date(su.due).toISOString());
 assert.equal(await p.evaluate(()=>SD.bizBetween(Date.parse('2027-05-17T00:00:00Z'),Date.parse('2027-05-18T00:00:00Z'),SD.CALENDARS.DE)),0);
 ok('T10 UK caller on a German holiday counts it as working time');
 const p1=await newInc(p,{priority:'P1',caller:'Jonas Whitlock-Ade'});const s1=await sla(p,p1);assert.equal(s1.calendar.id,'24x7');
 assert(Math.abs(s1.due-T('2027-05-17T08:00:00Z')-4*H)<5000);ok('T10 P1 runs 24x7 for any country');
 const before=su.due;await upd(p,'incident',uk,{caller:'Jonas Whitlock-Ade'});const s2=await sla(p,uk);assert.equal(s2.calendar.id,'SG');assert.notEqual(Math.round(s2.due/60000),Math.round(before/60000));
 await p.evaluate(i=>location.hash='incident/'+i,uk);await p.waitForSelector('#slaCal');assert((await p.locator('#slaCal').innerText()).includes('Singapore'));
 ok('T10 changing caller to another country recalculates the due time; calendar shown');
});

// ---------------- T11 ----------------
test('T11 Resolution Method and Root Cause replace Close Code',async()=>{
 const p=await fresh();const id=await newInc(p,{});
 let r=await upd(p,'incident',id,{status:'Resolved'});assert(r.errors[0].includes('Resolution Method'));
 r=await upd(p,'incident',id,{status:'Resolved',resolution_method:'Rebooted'});assert.deepEqual(r.errors,[]);
 const id2=await newInc(p,{problem:'PRB0001234'});r=await upd(p,'incident',id2,{status:'Closed',resolution_method:'Applied workaround'});assert(r.errors[0].includes('Root Cause is required'));
 r=await upd(p,'incident',id2,{status:'Closed',resolution_method:'Applied workaround',root_cause:'Faulty patch'});assert.deepEqual(r.errors,[]);
 ok('T11 closing needs Resolution Method; Root Cause optional unless linked to a problem');
 await legacy(p,[{id:'INC0010060',fields:{short_description:'PC frozen',status:'Closed',priority:'P4',close_code:'Rebooted'}},
  {id:'INC0010061',fields:{short_description:'App crash after update',status:'Closed',priority:'P3',close_code:'Faulty patch'}},
  {id:'INC0010062',fields:{short_description:'Slow file share',status:'Closed',priority:'P3',close_code:'Fixed'}}]);
 await p.evaluate(()=>location.hash='incident/INC0010060');await p.waitForSelector('#f-resolution_method');
 assert.equal(await p.locator('#f-resolution_method').inputValue(),'Rebooted');assert((await p.locator('tr[data-field-row=close_code]').innerText()).includes('Rebooted'));
 await p.evaluate(()=>location.hash='incident/INC0010061');await p.waitForFunction(()=>document.querySelector('#f-root_cause').value==='Faulty patch');
 assert.equal(await p.locator('#f-resolution_method').inputValue(),'');assert((await p.locator('tr[data-field-row=close_code]').innerText()).includes('Faulty patch'));
 ok('T11 old close codes shown in the right field, original kept for reference');
 await p.selectOption('#user','Priya Lanterman');await p.click('[data-act=nav][data-view=review]');
 assert.equal(await p.locator('#reviewTable tr[data-id]').count(),1);assert.equal(await p.locator('#reviewTable button').count(),0);
 await p.selectOption('#user','Marisol Quenby');await p.selectOption('#rv-rm-INC0010062','Configuration change');await p.click('[data-act=review][data-id=INC0010062]');
 assert.equal(await p.locator('#reviewTable tr[data-id]').count(),0);
 const c=await p.evaluate(()=>SD.closeOf(SD.state,'INC0010062'));assert.equal(c.rm,'Configuration change');assert.equal(c.orig,'Fixed');
 ok('T11 unclear old values listed in Needs review; team lead assigns them');
 await p.click('[data-act=nav][data-view=report]');await p.click('#rpt-resolution');const res=await p.locator('#rptRes').innerText();
 assert(res.includes('Rebooted')&&res.includes('Configuration change')&&!res.includes('Faulty patch'));
 await p.click('#rpt-rootcause');const rc=await p.locator('#rptRc').innerText();assert(rc.includes('Faulty patch')&&!rc.includes('Rebooted'));
 ok('T11 resolution and root cause reports each show only their own values');
});

// ---------------- T12 ----------------
test('T12 emergency changes skip CAB but need post-implementation review',async()=>{
 const p=await fresh('2026-12-07T10:00:00Z');const db=await ciByName(p,'SRV-DB-01');
 const c=await newChg(p,{ci:db,type:'Emergency',state:'Assess',short_description:'DB down - restore'});
 let r=await upd(p,'change',c,{state:'Implement'},'Kofi Ansel-Reyes');assert(r.errors[0].includes('emergency approver'));
 assert((await p.evaluate(i=>SD.changeAction(i,'emergency-authorise','Kofi Ansel-Reyes','',{approver:'Priya Lanterman',method:'Phone'}),c)).error);
 await p.selectOption('#user','Kofi Ansel-Reyes');await p.click('[data-act=nav][data-view=change]');await p.click('tr[data-id='+c+']');
 await p.selectOption('#emApprover','Taddeo Orvik');await p.selectOption('#emMethod','Phone');await p.click('#emRecord');
 assert((await p.locator('#emergencyUsed').innerText()).includes('Emergency path used'));assert((await p.locator('#emergencyBox').innerText()).includes('Taddeo Orvik (Phone)'));
 r=await upd(p,'change',c,{state:'Implement'},'Kofi Ansel-Reyes');assert.deepEqual(r.errors,[]);
 ok('T12 Emergency change on High CI moves to Implement once emergency approver recorded, no CAB; path shown');
 const pi=await p.evaluate(i=>SD.pirInfo(SD.state,i),c);assert.equal(pi.state,'Post-implementation review due');assert(Math.abs(pi.due-T('2026-12-09T10:00:00Z'))<5000);
 r=await upd(p,'change',c,{state:'Closed'},'Kofi Ansel-Reyes');assert(r.errors[0].includes('post-implementation review'));
 assert((await p.evaluate(i=>SD.changeAction(i,'pir','Jonas Whitlock-Ade','',{outcome:'Justified'}),c)).error);
 ok('T12 review due 2 business days after implementation; cannot close before review');
 await clock(p,'2026-12-10T09:00:00Z');await p.click('[data-act=nav][data-view=report]');await p.click('#rpt-emoverdue');
 assert.equal(await p.locator('#rptEmOverdue tr[data-id='+c+']').count(),1);ok('T12 overdue review appears in overdue list');
 await p.selectOption('#user','Jonas Whitlock-Ade');await p.click('[data-act=nav][data-view=change]');await p.click('tr[data-id='+c+']');await p.waitForSelector('#pirRecord');
 await p.selectOption('#pirOutcome','Justified');await p.fill('#pirComment','Production outage, correct call');await p.click('#pirRecord');
 assert((await p.locator('#pirStatus').innerText()).includes('Justified'));
 assert.deepEqual((await upd(p,'change',c,{state:'Closed'},'Kofi Ansel-Reyes')).errors,[]);
 await p.click('[data-act=nav][data-view=report]');await p.click('#rpt-emoverdue');assert.equal(await p.locator('#rptEmOverdue tr[data-id='+c+']').count(),0);
 await p.click('#rpt-emergency');await p.fill('#emFrom','2026-12-01');await p.fill('#emTo','2026-12-31');await p.click('#emGo');
 const row=await p.locator('#rptEm tr[data-id='+c+']').innerText();assert(row.includes('Taddeo Orvik')&&row.includes('2026-12-07')&&row.includes('2026-12-10')&&row.includes('Justified'),row);
 await p.fill('#emFrom','2027-01-01');await p.fill('#emTo','2027-01-31');await p.click('#emGo');assert.equal(await p.locator('#rptEm tr[data-id='+c+']').count(),0);
 ok('T12 CAB review recorded, change closable; emergency report by date range lists approver, dates and outcome');
});

// ---------------- T13 ----------------
test('T13 feed does not silently undo hand corrections',async()=>{
 const p=await fresh();const load=async csv=>{await p.click('[data-act=nav][data-view=import]');await p.fill('#cmdbText',csv);await p.click('#cmdbGo')};
 await load(CSV);const app=await ciByName(p,'SRV-APP-02');assert.equal(await ciVal(p,app,'location'),'London');
 await p.selectOption('#user','Ilse Brannigan');await p.click('[data-act=nav][data-view=ci]');await p.click('tr[data-id='+app+']');
 await p.selectOption('#f-location','Leeds');await p.click('#saveBtn');assert.equal(await ciVal(p,app,'location'),'Leeds');
 const hdr='asset_tag,name,ci_class,status,owner_email,location,serial_number,criticality\n';
 await load(hdr+'A-10022,SRV-APP-02,Server,In Use,app-support@corp.example,London,SN-77A1-0092,High\nA-10023,SRV-APP-03,Server,In Stock,,London,SN-77A1-0093-R,Medium\n');
 assert.equal(await ciVal(p,app,'location'),'Leeds');
 const conf=await p.locator('#cmdbConflicts').innerText();assert(/SRV-APP-02\tlocation\tLeeds\tIlse Brannigan \(person\)\tLondon\tProcurement asset spreadsheet \(import\)/.test(conf),conf);
 await p.click('[data-act=nav][data-view=held]');const hrow=p.locator('#heldTable tr',{hasText:app}).filter({hasText:'location'});
 assert.equal(await hrow.count(),1);const ht=await hrow.innerText();assert(ht.includes('Leeds')&&ht.includes('Ilse Brannigan')&&ht.includes('London')&&ht.includes('Procurement asset spreadsheet'));
 ok('T13 hand-entered value kept; disagreement listed with both values and their sources');
 await p.selectOption('#user','Marisol Quenby');await hrow.locator('[data-action=keep]').click();
 const res=await p.evaluate(i=>Object.values(SD.state.holds).find(h=>h.id===i&&h.field==='location').resolution,app);assert.equal(res.by,'Marisol Quenby');assert(res.at>0);
 assert.equal(await ciVal(p,app,'location'),'Leeds');
 await load(hdr+'A-10022,SRV-APP-02,Server,In Use,app-support@corp.example,London,SN-77A1-0092,High\n');
 assert.equal(await p.evaluate(i=>Object.values(SD.state.holds).filter(h=>h.id===i&&h.field==='location').length,app),1);
 assert((await p.locator('#cmdbWarn').innerText()).includes('rejected by Marisol Quenby'));
 // the accept path
 const lap=await ciByName(p,'LAP-0142');await upd(p,'ci',lap,{location:'Leeds'},'Ilse Brannigan');
 await load(hdr+'A-10024,LAP-0142,Laptop,In Use,j.okafor@corp.example,Manchester,PF2K9QX1,Low\n');assert.equal(await ciVal(p,lap,'location'),'Leeds');
 await p.click('[data-act=nav][data-view=held]');await p.locator('#heldTable tr',{hasText:lap}).filter({hasText:'location'}).locator('[data-action=accept]').click();
 const f=await p.evaluate(i=>SD.state.facts['ci|'+i+'|location'],lap);assert.equal(f.value,'Manchester');assert.equal(f.history.at(-1).resolvedBy,'Marisol Quenby');
 ok('T13 resolving either way records who and when; CI shows the chosen value; a kept decision is not re-raised');
 const app3=await ciByName(p,'SRV-APP-03');assert.equal(await ciVal(p,app3,'serial_number'),'SN-77A1-0093-R');
 assert(await p.evaluate(i=>!Object.values(SD.state.holds).some(h=>h.id===i),app3));
 ok('T13 agreeing rows and fields nobody hand-entered load normally');
});

(async()=>{browser=await chromium.launch();const only=process.argv[2];
 for(const[name,fn]of tests){if(only&&!name.startsWith(only+' '))continue;try{await fn()}catch(e){console.error('FAIL',name,e);process.exit(1)}}
 assert.deepEqual(errs,[]);await browser.close();console.log('ALL PASSED ('+n+')')})();
