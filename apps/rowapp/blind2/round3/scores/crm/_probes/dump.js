const {chromium}=require('playwright');
(async()=>{const [,, file, ...hashes]=process.argv;const b=await chromium.launch();const p=await b.newPage({viewport:{width:1300,height:900}});
p.on('pageerror',e=>console.log('PAGEERR',e.message));
await p.goto('file://'+file);await p.waitForTimeout(500);
const navs=await p.$$eval('nav a, nav button, .nav a, .nav button, aside a, aside button',els=>els.map(e=>e.textContent.trim()+'|'+(e.getAttribute('href')||e.dataset.v||e.dataset.a||'')));
console.log('NAV',JSON.stringify(navs));
console.log((await p.innerText('body')).slice(0,1500));
await p.screenshot({path:'/home/user/score3/crm/_probes/'+file.split('/')[4]+'.png'});
await b.close()})();
