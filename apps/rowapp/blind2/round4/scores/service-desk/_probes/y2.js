const {chromium}=require('playwright');
(async()=>{const b=await chromium.launch();const p=await b.newPage();await p.goto('file:///home/user/score4/service-desk/Y/app/index.html');
const U=async(ent,id,ch,user)=>JSON.stringify(await p.evaluate(([e,i,c,u])=>{const r=SD.update(e,i,c,u||'Marisol Quenby');return {errors:r.errors,res:(r.results||[]).map(x=>x.status)}},[ent,id,ch,user]));
const g=(k)=>p.evaluate(k=>SD.state.facts[k]&&SD.state.facts[k].value,k);
console.log('D4 New->Closed (with method)',await U('incident','INC0010002',{resolution_method:'Rebooted',status:'Closed'}),await g('incident|INC0010002|status'));
console.log('D4 New->Resolved',await U('incident','INC0010005',{resolution_method:'Rebooted',status:'Resolved'}),await g('incident|INC0010005|status'));
console.log('D4 Closed->In Progress',await U('incident','INC0010002',{status:'In Progress'}),await g('incident|INC0010002|status'));
console.log('D4 Resolved->In Progress',await U('incident','INC0010004',{status:'In Progress'}),await g('incident|INC0010004|status'));
console.log('D5 priority P1 free',await U('incident','INC0010001',{priority:'P1'}),await g('incident|INC0010001|priority'));
console.log('D5 hold no reason',await U('incident','INC0010001',{status:'On Hold'}));
console.log('D5 hold from New',await U('incident','INC0010003',{status:'Resolved',resolution_method:'Rebooted'}));
console.log('D1 CHG103 draft->Implement (Normal?)',await U('change','CHG0000103',{state:'Implement'}),await g('change|CHG0000103|state'), await g('change|CHG0000103|type'));
console.log('D1 CHG101 Authorize->Scheduled',await U('change','CHG0000101',{state:'Scheduled'}), await g('change|CHG0000101|type'));
console.log('D3 CHG103 submit no backout/ plans', await U('change','CHG0000103',{state:'Assess'}),await g('change|CHG0000103|state'));
console.log('D1 changeAction approve own', JSON.stringify(await p.evaluate(()=>{const S=SD;const rq=S.state.facts['change|CHG0000101|requested_by'];return [rq, S.changeApproval(S.state,'CHG0000101')]})).slice(0,600));
await b.close()})()
