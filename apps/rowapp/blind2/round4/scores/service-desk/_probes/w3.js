const {chromium}=require('playwright');
(async()=>{const b=await chromium.launch();const p=await b.newPage();await p.goto('file:///home/user/score4/service-desk/W/app/out/app.html');
const C=(rows,who)=>p.evaluate(([rows,who])=>{const S=window.servicedesk;const r=S.core.commit(rows,{source:'probe',me:who||'person:camille'});S.setTime&&S.setTime(null);return {held:r.held.map(h=>h.why).slice(0,2),refused:r.refused}},[rows,who]);
const st=(id,a)=>p.evaluate(([id,a])=>(window.rowappState().ents[id]||{})[a],[id,a]);
const R=(id,o)=>Object.entries(o).map(([attr,value])=>({entity:id,attr,value}));
const inc=(n,o)=>R('incident:INC00298'+n,Object.assign({kind:'incident',name:'INC00298'+n,short_description:'t',category:'Hardware',subcategory:'Peripheral',impact:'Low',urgency:'Medium',channel:'Walk-up',status:'New'},o));
// 2026-12-04 is Friday. P3 = impact Medium urgency Medium?
for(const [n,who] of [[1,'person:katrin'],[2,'person:priya'],[3,'person:arjun']]){
 console.log(n,JSON.stringify(await C(inc(n,{caller:who,impact:'Medium',urgency:'Medium',opened_at:'2026-12-04T16:30'}))));
 for(const a of ['priority','sla_cal','sla_due']) console.log('  ',a,await st('incident:INC00298'+n,a));}
console.log('P1 german',JSON.stringify(await C(inc(4,{caller:'person:katrin',impact:'High',urgency:'High',opened_at:'2026-12-04T16:30'}))),await st('incident:INC002984','sla_cal'),await st('incident:INC002984','sla_due'));
// change caller
console.log('chg caller',JSON.stringify(await C(R('incident:INC002981',{caller:'person:priya'}))),await st('incident:INC002981','sla_cal'),await st('incident:INC002981','sla_due'));
// holiday: 2026-10-03 German unity (Saturday), use 2026-05-14 Ascension (Thursday) - DE holiday, UK working
console.log('holiday', JSON.stringify(await C(inc(5,{caller:'person:katrin',impact:'Medium',urgency:'Medium',opened_at:'2026-12-23T16:30'}))),await st('incident:INC002985','sla_due'));
console.log('holiday UK same', JSON.stringify(await C(inc(6,{caller:'person:priya',impact:'Medium',urgency:'Medium',opened_at:'2026-12-23T16:30'}))),await st('incident:INC002986','sla_due'));
await b.close()})()
