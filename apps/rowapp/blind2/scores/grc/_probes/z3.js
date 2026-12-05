const {chromium}=require('playwright');
(async()=>{const b=await chromium.launch();const p=await b.newPage();
await p.goto('file:///home/user/score/grc/Z/out/app.html');await p.evaluate(()=>localStorage.clear());await p.reload();
const st=(id,a)=>p.evaluate(([id,a])=>(window.rowappState().ents[id]||{})[a],[id,a]);
const imp=async(csv,kind='import')=>{await p.click('nav button[data-v="import"]');await p.selectOption('#imp_kind',kind);await p.fill('#imp_rows',csv);await p.click('#imp_run');return (await p.innerText('#imp_result')).replace(/\n/g,' ').slice(0,300)};
const act=async(id,to)=>{await p.evaluate(id=>window.bastion.open(id),id);await p.waitForSelector('#ws.open');await p.click(`[data-a=go][data-to="${to}"]`);const v=await p.textContent('#verdict').catch(()=>'');await p.click('[data-a=close]');return v.slice(0,200)};
const me=x=>p.selectOption('#me',x);
// UI path attempts
console.log('r08 ->Accepted (no rationale, treatment?):',await act('risk:r08','Accepted'), '=>',await st('risk:r08','status'));
console.log('r09 ->Accepted:',await act('risk:r09','Accepted'), '=>',await st('risk:r09','status'));
console.log('t09 ->Fieldwork:',await act('test:t09','Fieldwork'),'=>',await st('test:t09','status'));
console.log('t11 ->Completed:',await act('test:t11','Completed'),'=>',await st('test:t11','status'));
console.log('c01 ->Retired:',await act('control:c01','Retired'),'=>',await st('control:c01','status'));
console.log('i03 ->Remediating:',await act('issue:i03','Remediating'),'=>',await st('issue:i03','status'));
console.log('i02 ->Ready:',await act('issue:i02','Ready for validation'),'=>',await st('issue:i02','status'));
console.log('p04 ->Published:',await act('policy:p04','Published'),'=>',await st('policy:p04','status'));
// import bypass
for(const [e,v] of [['risk:r09','Accepted'],['control:c01','Retired'],['issue:i02','Closed'],['policy:p05','Published'],['test:t11','Completed'],['test:t09','Reviewed']]){
 const r=await imp(`entity,attr,value\n${e},status,${v}`);console.log('import',e,v,'|',r,'=>',await st(e,'status'));}
// exceptions/expiry
console.log('has expiry/exception attrs:',await p.evaluate(()=>Object.keys(window.bastion.core.DIC||{}).filter(k=>/expir|exception|waiver/i.test(k))));
await b.close()})()
