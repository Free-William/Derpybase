// Shared test helpers. Each ticket test starts from a fresh page (empty localStorage => seed data).
const {chromium}=require('playwright');const path=require('path');
const URL='file://'+path.join(__dirname,'..','index.html');
exports.H=3600e3;
exports.run=(name,fn)=>(async()=>{
 const b=await chromium.launch();const ctx=await b.newContext();const p=await ctx.newPage();const errs=[];p.setDefaultTimeout(5000);p.on('pageerror',e=>errs.push(e.message));
 p.on('dialog',d=>d.accept(p._nextPrompt||''));
 await p.goto(URL);
 p.at=async ts=>{await p.evaluate(t=>{window.__T=t;render()},ts)}; // pin the app clock
 p.db=f=>p.evaluate(f);
 p.reloadAt=async ts=>{await p.addInitScript(t=>{window.__T=t},ts);await p.reload();};
 await fn(p);
 if(errs.length)throw new Error('page errors: '+errs.join('; '));
 await b.close();console.log(name+' PASSED');
})().catch(e=>{console.error(name+' FAIL',e);process.exit(1)});
