const {chromium}=require('playwright');
(async()=>{const b=await chromium.launch();const p=await b.newPage();
await p.goto('file:///home/user/score/crm/Z/index.html');await p.waitForTimeout(400);
const mk=async(type,vals)=>{await p.click('[data-act=nav][data-type="'+type+'"]');await p.click('[data-act=new][data-type="'+type+'"]');for(const k in vals){const el=p.locator('#new-form [name="'+k+'"]');await el.fill?.call(el,vals[k]).catch(async()=>{await el.selectOption(vals[k])})}await p.click('#new-form button[type=submit]');await p.waitForTimeout(200);return await p.$eval('main',e=>e.innerText.slice(0,400).replace(/\n/g,' / '))};
console.log(await p.$$eval('#new-form [name]',e=>e.length).catch(()=>'n/a'));

console.log('acc1',await mk('Account',{name:'Probe Co'}));
console.log('acc2',await mk('Account',{name:'Probe Co'}));
await p.click('[data-act=nav][data-view]:has-text("Accounts")').catch(e=>console.log('navfail'));
console.log('count Probe Co:',(await p.$eval('main',e=>e.innerText)).split('Probe Co').length-1);
console.log('opp',await mk('Opportunity',{name:'P1',account:await p.$eval('[name=account] option:nth-child(2)',e=>e.value).catch(()=>'')}).catch(e=>e.message.slice(0,100)));
await b.close()})()
