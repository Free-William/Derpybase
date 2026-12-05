const { chromium } = require('playwright');
(async()=>{
 const b=await chromium.launch(); const c=await b.newContext(); const p=await c.newPage(); p.on('dialog',d=>d.accept());
 await p.goto('file:///home/user/score4/grc/V/app/index.html');
 console.log(await p.evaluate(()=>{const r=cmdEdit('control','CTL-001','bu','US');const t=cmdCreate('test',{control:'CTL-001',result:'Effective',date:todayISO(),tester:'Priya Nandakumar (Risk Manager)'});const S=fold(LOG);return JSON.stringify([r,t,S.rec.test[t]&&Object.keys(S.rec.test[t].f),S.rec.control['CTL-001'].f.bu, S.quarantine.slice(-3).map(q=>q.reason)])}));
 await b.close();})();
