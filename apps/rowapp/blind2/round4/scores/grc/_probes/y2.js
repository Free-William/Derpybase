const { chromium } = require('playwright');
(async()=>{
 const b=await chromium.launch(); const c=await b.newContext(); const p=await c.newPage(); p.on('dialog',d=>d.accept());
 await p.goto('file:///home/user/score4/grc/Y/app/index.html');
 console.log(await p.evaluate(()=>{const c=db.controls.find(x=>x.id==='AC-01');return JSON.stringify({o:c.owner,src:c.ownerSource})}));
 await p.click('nav button[data-view="controls"]');
 console.log((await p.locator('#main').innerText()).slice(0,1500));
 console.log(await p.evaluate(()=>{const r=importHrFeed('control_id,owner_email\nAC-01,someone.else@corp.example\nCTL-001,new@x.example');return JSON.stringify(r)+JSON.stringify(db.controls.find(x=>x.id==='AC-01').owner)}));
 await b.close();})();
