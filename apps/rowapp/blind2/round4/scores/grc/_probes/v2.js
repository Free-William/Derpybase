const { chromium } = require('playwright');
(async()=>{
 const b=await chromium.launch(); const c=await b.newContext(); const p=await c.newPage(); p.on('dialog',d=>d.accept());
 await p.goto('file:///home/user/score4/grc/V/app/index.html');
 const say=(k,v)=>console.log(k,'=>',typeof v==='string'?v:JSON.stringify(v));
 const ev=(f,a)=>p.evaluate(f,a);
 // T10 via UI: set up a US SOX control
 await ev(()=>{cmdEdit('control','CTL-001','bu','US');});
 await p.selectOption('#user','Tomasz Weller (Control Owner)');
 const tid=await ev(()=>cmdCreate('test',{control:'CTL-001',result:'Effective',date:todayISO(),tester:'Priya Nandakumar (Risk Manager)'}));
 say('test',tid);
 // owner edits status via generic edit (the UI form path)
 await p.click('nav button[data-tab="test"]'); await p.click(`tr[data-open="${tid}"]`);
 await p.selectOption('form.edit[data-field="status"] select[name=v]','Final'); await p.click('form.edit[data-field="status"] button');
 say('T10 status after owner direct edit',await ev(i=>[fold(LOG).rec.test[i].f.status.value,(fold(LOG).rec.control['CTL-001'].f.effectiveness||{}).value],tid));
 say('latest result shown',await p.evaluate(()=>0));
 // D1 risk accept without owner/rationale
 await ev(()=>{const id=cmdCreate('risk',{title:'r',likelihood:'3',impact:'3',status:'Identified'}); window.__r=id;});
 await ev(()=>cmdEdit('risk',window.__r,'status','Accepted'));
 say('D1 risk accepted w/o owner or approval',await ev(()=>fold(LOG).rec.risk[window.__r].f.status.value));
 // D2 test with owner==tester, no evidence
 const t2=await ev(()=>cmdCreate('test',{control:'CTL-002',result:'Effective',date:todayISO(),tester:'Tomasz Weller (Control Owner)'}));
 say('D2 tester=owner test created',t2);
 // D3 test result edited Ineffective w/o issue
 await ev(i=>cmdEdit('test',i,'result','Ineffective'),t2);
 say('D3 issues for CTL-002 after editing result to Ineffective',await ev(()=>Object.values(fold(LOG).rec.issue).filter(i=>i.f.control&&i.f.control.value==='CTL-002').length));
 // D4 close issue: remediator = verifier? validation just a field
 // D6 retire control that is mapped? control->risk link? 
 say('control fields',await ev(()=>Object.keys(SCHEMA.control.fields)));
 await ev(()=>cmdEdit('control','CTL-001','status','Retired'));
 say('D6 retire ok',await ev(()=>fold(LOG).rec.control['CTL-001'].f.status.value));
 // T3 check via UI dashboard
 say('dashboard text',(await p.evaluate(()=>{showTab&&0;return document.getElementById('main').innerText})).slice(0,300));
 await b.close();})();
