const {chromium}=require('playwright');
const fs=require('fs');
const src=fs.readFileSync('/home/user/score4/service-desk/Y/app/test-tickets.js','utf8');
const CSV=(src.match(/const CSV\s*=\s*`([\s\S]*?)`/)||[])[1];
(async()=>{const b=await chromium.launch();const p=await b.newPage();await p.goto('file:///home/user/score4/service-desk/Y/app/index.html');
console.log('csv?',!!CSV, new Date().toISOString());
const r=await p.evaluate(csv=>{SD.loadCmdbCsv(csv,'Procurement asset spreadsheet');
 const id=Object.values(SD.state.records).filter(r=>r.ent==='ci').find(r=>SD.state.facts['ci|'+r.id+'|name']&&SD.state.facts['ci|'+r.id+'|name'].value==='SRV-APP-02').id;
 const f=()=>JSON.stringify(SD.state.facts['ci|'+id+'|location']);
 const before=f();const u=SD.update('ci',id,{location:'Leeds'},'Ilse Brannigan');return {before,u,after:f(),now:SD.now&&SD.now(), log:SD.state&&0}},CSV);
console.log(JSON.stringify(r,null,1).slice(0,1800));
await b.close()})()
