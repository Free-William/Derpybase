const {chromium}=require('playwright');
(async()=>{const b=await chromium.launch();const p=await b.newPage();await p.goto('file:///home/user/score4/service-desk/Z/app/out/app.html');
const C=(rows,who,src)=>p.evaluate(([rows,who,src])=>{const S=window.deskline;const r=S.core.commit(rows,{source:src||'probe',me:who||'person:jonah'});S.setTime&&S.setTime(null);return {held:r.held.map(h=>h.why),refused:r.refused}},[rows,who,src]);
const st=(id,a)=>p.evaluate(([id,a])=>(window.rowappState().ents[id]||{})[a],[id,a]);
const R=(id,o)=>Object.entries(o).map(([attr,value])=>({entity:id,attr,value}));
console.log('before',await st('ci:erp-db','owner'),await st('ci:erp-db','location'), await st('incident:INC0010403','short_description'));
console.log('G1 monitoring changes ci location',JSON.stringify(await C(R('ci:erp-db',{location:'Narnia'}),'', 'Discovery scan')));
console.log('after',await st('ci:erp-db','location'));
console.log('G1 other src changes incident category', JSON.stringify(await C(R('incident:INC0010403',{impact:'3'}),'', 'Monitoring')), await st('incident:INC0010403','impact'));
console.log('G2 bad category', JSON.stringify(await C(R('incident:INC0010403',{category:'Toaster'}))));
console.log('G2 ci_type bad', JSON.stringify(await C(R('ci:erp-db',{ci_type:'Mainframe'}))));
console.log('meta', JSON.stringify(await p.evaluate(()=>{const e=window.rowappState().ents['ci:erp-db'];return e._meta&&e._meta.location})));
console.log('holds',await p.evaluate(()=>window.rowappHolds().filter(h=>h.code=='HOLD-CONFLICT').length));
await b.close()})()
