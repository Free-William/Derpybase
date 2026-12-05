const { chromium } = require('playwright');
(async()=>{
 const app=process.argv[2];
 const b=await chromium.launch(); const p=await (await b.newContext()).newPage();
 await p.goto('file:///home/user/score4/grc/'+app); 
 const r=await p.evaluate(()=>{const S=window.rowappState();const out={};for(const [id,e] of Object.entries(S.ents)){const k=e.kind;(out[k]=out[k]||[]).push(id)}
  const sample={};for(const k in out){const id=out[k][0];const e=S.ents[id];sample[k]={ids:out[k].slice(0,40).join(' '),n:out[k].length,attrs:Object.keys(e).filter(a=>a[0]!='_').join(',')}}return sample});
 console.log(JSON.stringify(r,null,1));
 await b.close();})();
