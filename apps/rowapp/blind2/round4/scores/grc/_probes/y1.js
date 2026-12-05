const { chromium } = require('playwright');
const URL='file:///home/user/score4/grc/Y/app/index.html';
const iso=(n)=>{const d=new Date();d.setDate(d.getDate()+n);return d.toISOString().slice(0,10)};
const mon=(n)=>{const d=new Date();d.setUTCMonth(d.getUTCMonth()+n);return d.toISOString().slice(0,10)};
(async()=>{
 const b=await chromium.launch();
 const fresh=async()=>{const c=await b.newContext({acceptDownloads:true});const p=await c.newPage();p.on('dialog',d=>d.accept());p.errs=[];p.on('pageerror',e=>p.errs.push(e.message));await p.goto(URL);return p;};
 const say=(k,v)=>console.log(k,'=>',v);
 let p=await fresh();
 const me=async n=>p.selectOption('#meSelect',n);
 const nav=async v=>{await p.keyboard.press('Escape');await p.click(`nav button[data-view="${v}"]`)};
 // D2: test own control as owner, no evidence
 await nav('controls');
 const owner=await p.evaluate(()=>db.controls.find(c=>c.id==='CTL-005').owner);
 await me(owner); say('ownerUser exists',owner);
 await p.click('[data-test="CTL-005"]'); await p.selectOption('[name=eff]','Effective'); await p.click('#saveTest');
 say('D2 owner tested own ctl w/o evidence; test count',await p.evaluate(()=>db.tests.filter(t=>t.controlId==='CTL-005').length));
 // D1: risk accept w/o rationale
 await nav('risks'); await p.click('#riskTable tr[data-id="RSK-001"]'); await p.click('#editRisk');
 await p.selectOption('[name=treatment]','Accept'); await p.selectOption('[name=status]','Accepted'); await p.click('#saveRisk');
 say('D1 accept w/o rationale/approval saved',await p.evaluate(()=>db.risks.find(r=>r.id==='RSK-001').status));
 // D4 issue close
 await nav('issues'); await p.selectOption('#issueStatus','all');
 const iid=await p.evaluate(()=>db.issues.find(i=>i.status!=='Closed').id);
 await p.click(`[data-close="${iid}"]`); await p.selectOption('[name=validation]','Passed'); await p.click('#saveClose');
 say('D4 close w/ validation Passed only (no plan/evidence/verifier)',await p.evaluate(i=>db.issues.find(x=>x.id===i).status,iid));
 // D5: requester approves own exception
 await nav('exceptions'); await p.click('#newExc');
 await p.selectOption('[name=policy]','POL-002'); await p.fill('[name=title]','self'); await p.fill('[name=justification]','j'); await p.fill('[name=compensating]','c'); await p.fill('[name=expiry]',mon(3)); await p.click('#saveExc');
 const po=await p.evaluate(()=>{const e=db.exceptions[db.exceptions.length-1];return [e.id,e.status,policyOwner(e)]});
 say('exc',po);
 await me(po[2]); // policy owner; make requester same
 await p.evaluate(id=>{db.exceptions.find(e=>e.id===id).requester=db.me;save();},po[0]);
 await nav('dashboard'); await nav('exceptions'); await p.selectOption('#excStatus','pending'); await p.click(`#excTable tr[data-id="${po[0]}"]`);
 say('D5 requester==policy owner approve button',await p.locator('#approveExc').count());
 // policies: any publish workflow?
 await nav('policies'); say('policies buttons',await p.locator('#main button').allInnerTexts());
 // D6 control retire / delete
 await nav('controls'); say('control row buttons',await p.locator('#controlTable button').evaluateAll(a=>[...new Set(a.map(x=>x.textContent))]));
 // T3 boundary & misc
 // T5 external: nav visible & exceptions
 await me('External Auditor'); say('ext nav',await p.locator('nav button:visible').allInnerTexts());
 say('ext evidence?', await p.evaluate(()=>/evidence/i.test(document.body.innerText)));
 // G3 provenance in control detail
 await me('Grace Whitlow'); await nav('controls'); await p.click('#controlTable tr[data-id="CTL-003"]'); 
 say('ctl detail text',(await p.locator('#dlg').innerText()).slice(0,600));
 say('errs',p.errs);
 await b.close();
})();
