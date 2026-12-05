const { chromium } = require('playwright');
const path = require('path');
const APPS = { V:['app.html','bastion'], W:['grc.html','grc'], X:['app.html','grc'], Y:['app.html','grc'], Z:['grc.html','bastion'] };
async function open(L){
  const b = await chromium.launch(); const p = await b.newPage();
  const [f,g] = APPS[L];
  await p.goto('file://'+path.join('/home/user/score3/grc',L,'app/out',f));
  await p.evaluate(g=>{window.__core=window[g].core;window.__S=()=>window.rowappState?window.rowappState():window[g].state();},g);
  return {b,p};
}
module.exports={open,APPS};
