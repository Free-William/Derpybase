const {chromium}=require('playwright');
(async()=>{const b=await chromium.launch();const B='/home/user/score3/service-desk/';
for(const [k,f] of [['V','V/app/out/app.html'],['W','W/app/out/app.html'],['X','X/app/index.html'],['Y','Y/app/out/app.html'],['Z','Z/app/out/app.html']]){
const p=await b.newPage({viewport:{width:1400,height:900}});await p.goto('file://'+B+f);await p.waitForTimeout(700);
await p.screenshot({path:k+'_dash.png'});
const nav=await p.$$eval('nav a, nav button, [data-view], .nav a, aside a',els=>els.map(e=>e.textContent.trim()).filter(Boolean).slice(0,25));console.log(k,JSON.stringify(nav));
await p.close()}
await b.close()})();
