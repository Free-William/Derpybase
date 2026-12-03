const {chromium}=require('playwright');
(async()=>{const b=await chromium.launch();const p=await b.newPage();p.on('dialog',d=>d.accept());
await p.goto('file:///home/user/score/crm/X/index.html#/leads');await p.waitForSelector('#list tbody tr');
const n0=await p.evaluate(()=>JSON.parse(localStorage.getItem('pelican-crm-v1')||'{}'));
console.log(Object.keys(n0));
await p.click('[data-action=convert] >> nth=0');await p.waitForTimeout(200);
await p.click('[data-action=convert] >> nth=0').catch(()=>{});
const s=await p.evaluate(()=>JSON.parse(localStorage.getItem('pelican-crm-v1')));
console.log(s.contacts.length,s.accounts.length,s.leads.map(l=>l.company+'|'+l.status).join(','));
// closed opp edit, stage inline
await p.goto('file:///home/user/score/crm/X/index.html#/opportunities');await p.waitForSelector('#list tbody tr');
await p.selectOption('#list tbody tr >> nth=0 >> select','Closed Won');await p.waitForTimeout(200);
const o=await p.evaluate(()=>JSON.parse(localStorage.getItem('pelican-crm-v1')).opportunities.map(o=>o.name+'|'+o.stage));console.log(o.join('; '));
await b.close()})()
