const {chromium}=require('playwright');
(async()=>{const b=await chromium.launch();const p=await b.newPage();
const txt=async()=>(await p.$eval('#verdict',e=>e.textContent).catch(()=>''))+' | toast:'+(await p.$$eval('.toast,#toast',e=>e.map(x=>x.textContent).join(';')).catch(()=>''));
const open=async id=>{await p.evaluate(i=>{const e=document.querySelector('[data-open="'+i+'"]');},id);await p.click('nav >> text=/Deals|Opportunities/i');await p.click('[data-open="'+id+'"]')};
await p.goto('file:///home/user/score/crm/Y/out/app.html');await p.waitForTimeout(500);
const as=async v=>{await p.selectOption('#me',v)};
// 1 rep owner signs off $185k
await as('person:marcus');await open('opportunity:kestrel-fitout');
await p.click('[data-a=signoff]');await p.waitForTimeout(300);console.log('rep signoff:',await txt(), await p.$eval('h1',e=>e.textContent));
// move button to Closed Won by rep
await p.click('[data-a=stage][data-to="Closed Won"]');await p.waitForTimeout(300);console.log('rep move won:',await txt(),await p.$eval('h1',e=>e.textContent));
// manager
await as('person:dana');await open('opportunity:kestrel-fitout');await p.click('[data-a=signoff]');await p.waitForTimeout(300);console.log('mgr signoff:',await txt(),await p.$eval('h1',e=>e.textContent));
// closed lost no reason
await as('person:tomas');await open('opportunity:cobalt-racks');await p.click('[data-a=stage][data-to="Closed Lost"]');await p.waitForTimeout(300);console.log('lost no reason:',await txt(),await p.$eval('h1',e=>e.textContent));
// edit closed won amount as rep
await as('person:ines');await open('opportunity:brightwell-reorder');
const inp=await p.$$eval('#oppForm input,#oppForm select',e=>e.map(x=>x.id||x.name));console.log(inp);
await b.close()})()
