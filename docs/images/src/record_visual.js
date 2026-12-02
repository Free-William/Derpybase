// SPDX-License-Identifier: Apache-2.0
// Records a seekable page (window.__T, window.__seek) frame by frame. Usage: node record_visual.js page.html outdir [fps]
const { chromium } = require('playwright'); const fs=require('fs'); const path=require('path');
const [,,page,out,fpsA]=process.argv; const fps=+(fpsA||10);
(async()=>{fs.rmSync(out,{recursive:true,force:true}); fs.mkdirSync(out,{recursive:true});
const b=await chromium.launch(); const p=await b.newPage({viewport:{width:1280,height:720}}); const errs=[]; p.on('pageerror',e=>errs.push(e.message));
await p.goto('file://'+path.resolve(page)+'?t=0'); await p.waitForTimeout(400);
const T=await p.evaluate(()=>__T); const n=Math.round(T*fps);
for(let i=0;i<n;i++){await p.evaluate(t=>__seek(t),i/fps); await p.screenshot({path:path.join(out,String(i).padStart(4,'0')+'.png')});}
await b.close(); console.log(n,'frames',errs.length?errs:'no page errors');})();
