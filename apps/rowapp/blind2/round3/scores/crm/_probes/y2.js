const {chromium}=require('playwright');
(async()=>{const b=await chromium.launch();const p=await b.newPage({viewport:{width:1500,height:1000}});
p.on('pageerror',e=>console.log('PAGEERR',e.message));
await p.goto('file:///home/user/score3/crm/Y/app/out/app.html');await p.waitForTimeout(500);
const T=async()=>(await p.innerText('#toast').catch(()=>'')).trim();
const go=async(v)=>{await p.click(`nav [data-go=${v}], nav [data-v=${v}]`);await p.waitForTimeout(150)};
const pick=async(sel,n)=>{const v=await p.$$eval(sel+' option',(o,n)=>{const x=o.find(e=>e.textContent.includes(n));return x&&x.value},n);await p.selectOption(sel,v)};
const stage=async(s)=>{await p.click(`[data-a=stage][data-to="${s}"]`);await p.waitForTimeout(150);console.log(' ->',s,await T())};
const setf=async(f,v)=>{await p.fill(`#oppForm [data-field=${f}]`,v)};
const save=async()=>{await p.click('[data-a=savefields]');await p.waitForTimeout(150);console.log(' save',await T())};
await go('opps');
await p.fill('#n-name','Probe deal');await p.click('[data-a=newopp]');await p.waitForTimeout(250);
await stage('Qualification');
await setf('amount','80000');await setf('close_date','2027-01-01');await save();
await stage('Proposal');await stage('Negotiation');
await p.click('[data-a=signoff]');await p.waitForTimeout(150);console.log('D2 signoff by owner (rep) 80000:',await T());
await p.evaluate(()=>{});
const sel=async(n)=>{const v=await p.$$eval('#me option',(o,n)=>o.find(e=>e.textContent.includes(n)).value,n);await p.selectOption('#me',v);await p.waitForTimeout(200)};
await sel('Dana');await p.click('[data-a=signoff]').catch(e=>console.log('no signoff btn',e.message.slice(0,50)));await p.waitForTimeout(200);console.log('D2 signoff by manager Dana (not owner), no contact/product:',await T());
console.log('stage now',(await p.innerText('h1')).slice(0,80));
// edit amount after signoff
await setf('amount','90000');await save();
console.log((await p.innerText('main')).match(/Signed off[\s\S]{0,300}/)?.[0]);
// as Dana edit amount on seeded deal from other source
await go('opps');await p.click('#main tr.click:has-text("Saltmarsh") >> nth=0');await p.waitForTimeout(200);
console.log('fields',await p.$$eval('#oppForm [data-field]',x=>x.map(i=>i.dataset.field+'='+i.value)));
await setf('amount','12345');await save();
console.log('conflict text:',(await p.innerText('main')).match(/(Held|Conflict)[\s\S]{0,300}/)?.[0]);
// closed lost no reason on a fresh open deal
await go('opps');await p.click('#main tr.click:has-text("Pinecrest") >> nth=0');await p.waitForTimeout(200);console.log((await p.innerText('h1')).slice(0,60));
await stage('Closed Lost');
// owner transfer
await p.selectOption('#oppForm [data-field=owner]',''); await save(); await sel('Marcus');
// as rep, view counts
await sel('Marcus');await go('opps');console.log('rep sees',await p.$$eval('#main tbody tr',x=>x.length));
await b.close()})();
