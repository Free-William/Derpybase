const {chromium}=require('playwright');
const IDX={};(async()=>{const b=await chromium.launch();const p=await b.newPage({viewport:{width:1500,height:1000}});
p.on('pageerror',e=>console.log('PAGEERR',e.message));
await p.goto('file:///home/user/score3/crm/X/app/out/app.html');await p.waitForTimeout(500);
const pick=async(sel,n)=>{const v=await p.$$eval(sel+' option',(o,n)=>{const x=o.find(e=>e.textContent.includes(n));return x&&x.value},n);await p.selectOption(sel,v)};
const T=async()=>(await p.innerText('#toast').catch(()=>'')).trim();
const nav=async(v)=>{await p.click(`nav [data-v=${v}]`);await p.waitForTimeout(150)};
const drawer=async(t)=>{await p.click(`#main tr:has-text("${t}") >> nth=0`);await p.waitForTimeout(150)};
await nav('opps');
console.log((await p.innerText('#main')).slice(0,900));
// create opp no amount
await p.fill('#no_name','Probe deal');await p.fill('#no_amt','');await p.click('[data-act=newopp]');await p.waitForTimeout(200);console.log('create no amount:',await T());
await drawer('Probe deal');
for(let i=0;i<4;i++){await p.click('#wsin [data-act=advance]');await p.waitForTimeout(120);console.log('adv',await T())}
await p.click('#wsin [data-act=won]');await p.waitForTimeout(150);console.log('D2 won no amount/close/contact/product:',await T());
await p.fill('#f_amt','60000');await p.click('[data-act=savedeal]');await p.waitForTimeout(150);
await p.click('#wsin [data-act=won]');await p.waitForTimeout(150);console.log('D2/D3 won 60000 no approver:',await T());
await pick('#f_appr','Leo Marsh');await p.click('[data-act=savedeal]');await p.waitForTimeout(150);await p.click('#wsin [data-act=won]');await p.waitForTimeout(150);console.log('won approver=rep:',await T());
await pick('#f_appr','Jun Park');await p.click('[data-act=savedeal]');await p.waitForTimeout(150);
await pick('#f_owner','Jun Park');await p.click('[data-act=savedeal]');await p.waitForTimeout(150);console.log('owner=approver save:',await T());
await p.click('#wsin [data-act=won]');await p.waitForTimeout(150);console.log('won approver=owner manager:',await T());
// edit closed amount
await p.fill('#f_amt','1');await p.click('[data-act=savedeal]');await p.waitForTimeout(150);console.log('D6 edit closed amount:',await T());
console.log((await p.innerText('#wsin')).slice(0,300));
await p.click('#wsin [data-act=close]');
// dup lead
await nav('leads');
const lead=await p.innerText('#main');console.log(lead.slice(0,500));
await p.fill('#nl_name','Dup Lead');await p.fill('#nl_mail','dup@x.example');await p.click('[data-act=newlead]');await p.waitForTimeout(150);
await p.fill('#nl_name','Dup Lead 2');await p.fill('#nl_mail','dup@x.example');await p.click('[data-act=newlead]');await p.waitForTimeout(150);console.log('D6 dup lead:',await T());
console.log('dup count',(await p.innerText('#main')).split('Dup Lead').length-1);
// D5 as rep, owner transfer
await pick('#me','Leo Marsh');await nav('opps');console.log('rep sees opp rows',await p.$$eval('#main tbody tr',x=>x.length));
await b.close()})();
