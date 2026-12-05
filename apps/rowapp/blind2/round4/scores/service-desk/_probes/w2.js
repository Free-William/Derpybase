const {chromium}=require('playwright');
(async()=>{const b=await chromium.launch();const p=await b.newPage();await p.goto('file:///home/user/score4/service-desk/W/app/out/app.html');
const C=(rows,who)=>p.evaluate(([rows,who])=>{const S=window.servicedesk;const r=S.core.commit(rows,{source:'probe',me:who||'person:camille'});S.setTime&&S.setTime(null);return {held:r.held.map(h=>h.why),refused:r.refused}},[rows,who]);
const st=(id,a)=>p.evaluate(([id,a])=>(window.rowappState().ents[id]||{})[a],[id,a]);
const R=(id,o)=>Object.entries(o).map(([attr,value])=>({entity:id,attr,value}));
const req=(n,o)=>R('request:REQ00299'+n,Object.assign({kind:'request',name:'REQ00299'+n,item:'Application access',application:'Ledgerbook ERP (finance)',caller:'person:camille',category:'Hardware',cost:'0'},o));
console.log('dana in window',JSON.stringify(await C(req(1,{requested_for:'person:dana',opened_at:'2026-12-10T09:00',exception:'exception:EXC0001',status:'Fulfilling'}))),await st('request:REQ002991','status'),await st('request:REQ002991','exempted'));
console.log('dana after window w/ exc',JSON.stringify(await C(req(2,{requested_for:'person:dana',opened_at:'2027-02-01T09:00',exception:'exception:EXC0001',status:'Fulfilling'}))));
console.log('dana after window normal',JSON.stringify(await C(req(3,{requested_for:'person:dana',opened_at:'2027-02-01T09:00',status:'Awaiting manager approval'}))),await st('request:REQ002993','status'),await st('request:REQ002993','approver'),await st('request:REQ002993','line_manager'));
console.log('dana in window normal route',JSON.stringify(await C(req(4,{requested_for:'person:dana',opened_at:'2026-12-10T09:00',status:'Awaiting manager approval'}))),await st('request:REQ002994','status'),await st('request:REQ002994','approver'));
console.log('katrin w/ exc',JSON.stringify(await C(req(5,{requested_for:'person:katrin',opened_at:'2026-12-10T09:00',exception:'exception:EXC0001',status:'Fulfilling'}))));
console.log('katrin approver',await st('request:REQ002995','status'));
console.log('katrin normal',JSON.stringify(await C(req(6,{requested_for:'person:katrin',opened_at:'2026-12-10T09:00',status:'Awaiting manager approval'}))),await st('request:REQ002996','approver'),await st('request:REQ002996','line_manager'));
console.log('dana person', JSON.stringify(await p.evaluate(()=>window.rowappState().ents['person:dana'])).slice(0,400));
await b.close()})()
