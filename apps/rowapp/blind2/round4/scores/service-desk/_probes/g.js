const {chromium}=require('playwright');
(async()=>{const b=await chromium.launch();
{const p=await b.newPage();await p.goto('file:///home/user/score4/service-desk/W/app/out/app.html');
const C=(rows,src)=>p.evaluate(([rows,src])=>{const S=window.servicedesk;const r=S.core.commit(rows,{source:src,me:'person:camille'});return {held:r.held.map(h=>h.why).slice(0,1),refused:r.refused}},[rows,src]);
const st=(id,a)=>p.evaluate(([id,a])=>(window.rowappState().ents[id]||{})[a],[id,a]);
console.log('W before',await st('ci:srv-db-02','location'));
console.log('W G1',JSON.stringify(await C([{entity:'ci:srv-db-02',attr:'location',value:'Mars'}],'Feed B')),await st('ci:srv-db-02','location'));
console.log('W G2',JSON.stringify(await C([{entity:'ci:srv-db-02',attr:'ci_class',value:'Toaster'}],'Feed B')));}
{const p=await b.newPage();await p.goto('file:///home/user/score4/service-desk/Y/app/index.html');
console.log('Y G1',await p.evaluate(()=>{const S=SD;const a=S.ingest('incident','INC0010002','priority','P1',{kind:'automation',name:'Monitor'});const f=S.state.facts['incident|INC0010002|priority'];return JSON.stringify([a,f.value])}));
console.log('Y G2',await p.evaluate(()=>JSON.stringify(SD.ingest('incident','INC0010002','status','Escalated',{kind:'import',name:'x'}))));
console.log('Y G4 asOf keys',await p.evaluate(()=>typeof SD.replay));}
await b.close()})()
