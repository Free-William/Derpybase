const {chromium}=require('playwright');
const fs=require('fs');
const src=fs.readFileSync('/home/user/score4/service-desk/Y/app/test-tickets.js','utf8');
const CSV=(src.match(/const CSV\s*=\s*`([\s\S]*?)`/)||[])[1];
(async()=>{const b=await chromium.launch();const p=await b.newPage();await p.goto('file:///home/user/score4/service-desk/Y/app/index.html');
await p.click('[data-act=nav][data-view=import]');await p.fill('#cmdbText',CSV);await p.click('#cmdbGo');
const id=await p.evaluate(()=>Object.values(SD.state.records).filter(r=>r.ent==='ci').find(r=>SD.state.facts['ci|'+r.id+'|name'].value==='SRV-APP-02').id);
await p.selectOption('#user','Ilse Brannigan');await p.click('[data-act=nav][data-view=ci]');await p.click('tr[data-id='+id+']');
await p.waitForTimeout(600);console.log('select value before',await p.inputValue('#f-location'));
await p.selectOption('#f-location','Leeds');
await p.click('#saveBtn');
console.log(await p.evaluate(id=>SD.state.facts['ci|'+id+'|location'].value,id));
console.log((await p.locator('#msg, .msg, .err, .banner').allInnerTexts()).join(' | '));
console.log((await p.locator('body').innerText()).slice(0,900));
await b.close()})()
