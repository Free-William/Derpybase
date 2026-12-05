const { chromium } = require('playwright');
(async()=>{
 const b=await chromium.launch(); const p=await (await b.newContext()).newPage(); p.on('dialog',d=>d.accept());
 await p.goto('file:///home/user/score4/grc/Y/app/index.html');
 const mk=async(pol,title)=>{await p.click('nav button[data-view="exceptions"]');await p.click('#newExc');await p.selectOption('[name=policy]',pol);await p.fill('[name=title]',title);await p.fill('[name=justification]','j');await p.fill('[name=compensating]','c');await p.fill('[name=expiry]','2028-05-31');await p.check('[name=extended]');await p.fill('[name=system]','Legacy mainframe');await p.fill('[name=boardDate]','2026-11-20');await p.fill('[name=minutes]','m');await p.click('#saveExc');await p.waitForTimeout(200);return p.evaluate(()=>[document.querySelector('#formErr')&&document.querySelector('#formErr').textContent, db.exceptions.filter(e=>e.extended).length])};
 console.log('extended on POL-002 (not encryption):',await mk('POL-002','a'));
 await p.keyboard.press('Escape');
 console.log('second extended on POL-003:',await mk('POL-003','b'));
 console.log(await p.evaluate(()=>db.policies.map(x=>[x.id,x.name,x.classification])));
 await b.close();})();
