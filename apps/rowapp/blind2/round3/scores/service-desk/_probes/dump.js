const {chromium}=require('playwright');
(async()=>{const [app,glob,kind,n]=process.argv.slice(2);const b=await chromium.launch();const p=await b.newPage();
await p.goto('file://'+app);await p.waitForTimeout(800);
const r=await p.evaluate(([g,k,n])=>{const c=window[g].core;const s=c.stateAt(null);return Object.values(s.ents).filter(e=>e.kind==k).slice(0,+n).map(e=>{const o={...e};delete o._meta;return o})},[glob,kind,n]);
console.log(JSON.stringify(r));await b.close()})();
