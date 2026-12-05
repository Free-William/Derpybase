const { chromium } = require('playwright');
(async()=>{
 const b=await chromium.launch(); const c=await b.newContext(); const p=await c.newPage(); p.on('dialog',d=>d.accept());
 await p.goto('file:///home/user/score4/grc/V/app/index.html');
 const say=(k,v)=>console.log(k,'=>',typeof v==='string'?v:JSON.stringify(v));
 say('G1 import1',await p.evaluate(()=>cmdImport('risk','Src A','id,owner\nRSK-001,Alice\n')));
 say('G1 import2 differing',await p.evaluate(()=>cmdImport('risk','Src B','id,owner\nRSK-001,Bob\n')));
 say('owner now',await p.evaluate(()=>fold(LOG).rec.risk['RSK-001'].f.owner.value));
 say('conflicts',await p.evaluate(()=>fold(LOG).conflicts.filter(c=>c.status==='open').length));
 say('G2 bad status import',await p.evaluate(()=>cmdImport('risk','Src A','id,status\nRSK-001,Bogus\n')));
 say('G2 bad value from person',await p.evaluate(()=>cmdEdit('risk','RSK-001','status','Bogus')));
 say('G4 signoff then change',await p.evaluate(()=>{cmdSignoff('risk','RSK-002','ok');cmdEdit('risk','RSK-002','owner','Zed');return driftFields(fold(LOG),'risk','RSK-002')}));
 await p.click('nav button[data-tab="risk"]'); await p.click('tr[data-open="RSK-002"]');
 say('detail',(await p.locator('#main').innerText()).slice(0,500));
 await b.close();})();
