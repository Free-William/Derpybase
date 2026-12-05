const {chromium}=require('playwright');
(async()=>{const b=await chromium.launch();const p=await b.newPage();await p.goto('file:///home/user/score4/service-desk/Y/app/index.html');
const ev=(f,a)=>p.evaluate(f,a);
console.log(await ev(()=>{const S=window.SD;const ids=Object.values(S.state.records).map(r=>r.ent+'|'+r.id+'|'+((S.state.facts[r.ent+'|'+r.id+'|status']||S.state.facts[r.ent+'|'+r.id+'|state']||{}).value));return ids.join('\n')}));
await b.close()})()
