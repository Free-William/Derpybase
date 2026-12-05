// usage: node harness.js <app.html> <globalName> <scenario.js>
const {chromium}=require('playwright');const fs=require('fs');
(async()=>{const [app,glob,scen]=process.argv.slice(2);const b=await chromium.launch();const p=await b.newPage();
const errs=[];p.on('pageerror',e=>errs.push(e.message));
await p.goto('file://'+app);await p.evaluate(()=>localStorage.clear());await p.reload();await p.waitForTimeout(800);
const code=fs.readFileSync(scen,'utf8');
const out=await p.evaluate(([g,code])=>{const c=window[g].core;const log=[];let N=0;
 const fresh=(k)=>k+':probe'+(++N);
 function step(label,ent,attrs,o={}){const rows=Object.entries(attrs).map(([a,v])=>({entity:ent,attr:a,value:v}));
  const r=c.commit(rows,{source:o.source||'probe',origin:o.origin||'supplied',me:o.me,label});
  const s=r.refused.length?'REFUSED '+r.refused.join('; '):r.held.length?'HELD '+r.held.map(h=>h.code+': '+h.why).join(' | '):'OK';
  log.push(label+' => '+s);return s}
 function edge(id,from,kind,to){return c.commit([['from',from],['kind',kind],['to',to],['rule','probe']].map(([a,v])=>({entity:id,attr:a,value:v})),{source:'probe',origin:'supplied'})}
 const get=(id)=>c.stateAt(null).ents[id]||{};
 eval(code);return log},[glob,code]);
console.log(out.join('\n'));if(errs.length)console.log('PAGE ERRORS',errs);await b.close()})();
