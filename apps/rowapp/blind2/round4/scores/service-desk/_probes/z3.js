const {chromium}=require('playwright');
(async()=>{const b=await chromium.launch();const p=await b.newPage();await p.goto('file:///home/user/score4/service-desk/Z/app/out/app.html');
const C=(rows,who,src)=>p.evaluate(([rows,who,src])=>{const S=window.deskline;const r=S.core.commit(rows,{source:src||'probe',me:who||'person:jonah'});S.setTime&&S.setTime(null);return {held:r.held.map(h=>h.why),refused:r.refused}},[rows,who,src]);
const st=(id,a)=>p.evaluate(([id,a])=>(window.rowappState().ents[id]||{})[a],[id,a]);
const R=(id,o)=>Object.entries(o).map(([attr,value])=>({entity:id,attr,value}));
console.log('owner before',await st('ci:erp-db','owner'));
console.log('G1 feed changes owner',JSON.stringify(await C(R('ci:erp-db',{owner:'person:felix'}),'', 'Discovery scan')),await st('ci:erp-db','owner'));
console.log('G1 person changes owner',JSON.stringify(await C(R('ci:erp-db',{owner:'person:bea'}),'person:jonah','page')),await st('ci:erp-db','owner'));
console.log('incident sd before',await st('incident:INC0010403','short_description'));
console.log('G1 other source rewrites incident desc',JSON.stringify(await C(R('incident:INC0010403',{short_description:'Totally different'}),'', 'Monitoring')),await st('incident:INC0010403','short_description'));
await b.close()})()
