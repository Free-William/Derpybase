const {chromium}=require('playwright');
(async()=>{const b=await chromium.launch();const p=await b.newPage();
await p.goto('file:///home/user/score/grc/Z/out/app.html');await p.evaluate(()=>localStorage.clear());await p.reload();
const S=()=>p.evaluate(()=>window.rowappState().ents);
const ents=await S();
const by=k=>Object.entries(ents).filter(([i,e])=>e.kind==k).map(([i,e])=>i+':'+e.status+':'+(e.owner||'')+(e.approver?':ap='+e.approver:'')+(e.validator?':val='+e.validator:'')+(e.tester?':t='+e.tester:'')+(e.control_owner?':co='+e.control_owner:''));
for(const k of ['risk','control','test','issue','policy'])console.log(k,by(k).join(' | '));
console.log(Object.entries(ents).filter(([i,e])=>e.kind=='person').map(([i,e])=>i+':'+e.role).join());
await b.close()})()
