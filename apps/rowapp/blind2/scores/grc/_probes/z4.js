const {chromium}=require('playwright');
(async()=>{const b=await chromium.launch();const p=await b.newPage();
await p.goto('file:///home/user/score/grc/Z/out/app.html');await p.evaluate(()=>localStorage.clear());await p.reload();
const st=(id,a)=>p.evaluate(([id,a])=>(window.rowappState().ents[id]||{})[a],[id,a]);
const act=async(id,to)=>{await p.evaluate(id=>window.bastion.open(id),id);await p.waitForSelector('#ws.open');await p.click(`[data-a=go][data-to="${to}"]`);const v=await p.textContent('#verdict').catch(()=>'');await p.click('[data-a=close]');return v.slice(0,160)};
const set=(rows,me,src)=>p.evaluate(([rows,me,src])=>{const r=window.bastion.core.commit(rows,{source:src,origin:'supplied',me,label:'probe'});return JSON.stringify({a:r.admitted,h:r.held.map(h=>h.why)})},[rows,me,src]);
// D2 SoD: tester = owner of control (t10: owner bruno)
console.log(await set([{entity:'test:t10',attr:'tester',value:'person:bruno'}],'person:priya','person:priya'));
console.log('t10->Fieldwork',await act('test:t10','Fieldwork'));
// D1 owner approves own risk r08 (owner jonah)
console.log(await set([{entity:'risk:r08',attr:'treatment',value:'Accept'},{entity:'risk:r08',attr:'acceptance_rationale',value:'ok'},{entity:'risk:r08',attr:'approver',value:'person:jonah'}],'person:priya','person:priya'));
console.log('r08->Accepted',await act('risk:r08','Accepted'));
// failed test without issue t08 (Completed?) t11: set result Fail + evidence
console.log(await set([{entity:'test:t11',attr:'result',value:'Fail'},{entity:'test:t11',attr:'evidence',value:'x.pdf'}],'person:greta','person:greta'));
console.log('t11->Completed',await act('test:t11','Completed'));
// D4: validator = owner
console.log(await set([{entity:'issue:i02',attr:'closure_evidence',value:'e'}],'person:bruno','person:bruno'));console.log(await act('issue:i02','Ready for validation'));
console.log(await set([{entity:'issue:i02',attr:'validator',value:'person:bruno'}],'person:bruno','person:bruno'));console.log('->Closed',await act('issue:i02','Closed'));
// D5 policy author approves
console.log(await set([{entity:'policy:p04',attr:'approver',value:'person:p04author'}],'person:omar','person:omar'));
console.log(await p.evaluate(()=>{const e=window.rowappState().ents['policy:p04'];return JSON.stringify({a:e.author,ap:e.approver,nr:e.next_review})}));
await b.close()})()
