const {open}=require('./lib');
(async()=>{const L=process.argv[2];const {b,p}=await open(L);
await p.setViewportSize({width:1440,height:950});
const bs=await p.$$('nav button');
for(const x of bs){if(/^Risk/i.test((await x.textContent()).trim())){await x.click();break}}
await p.waitForTimeout(200);
const row=await p.$('main tbody tr, #view tbody tr, tbody tr');
await row.click();await p.waitForTimeout(300);
const txt=await p.evaluate(()=>document.body.innerText);
console.log(txt);
await p.screenshot({path:'/home/user/score3/grc/_probes/drawer_'+L+'.png'});
await b.close()})();
