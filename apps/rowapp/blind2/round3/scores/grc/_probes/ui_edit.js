const {open}=require('./lib');
(async()=>{const L=process.argv[2];const {b,p}=await open(L);
await p.setViewportSize({width:1440,height:950});
const bs=await p.$$('nav button');
for(const x of bs){if(/Issues/i.test((await x.textContent()).trim())){await x.click();break}}
await p.waitForTimeout(200);
const rows=await p.$$('tbody tr');
let found=null;
for(const r of rows){const t=await r.innerText();if(/Closed/.test(t)){found=r;break}}
if(!found){console.log(L,'no closed issue row; rows',rows.length);await b.close();return}
await found.click();await p.waitForTimeout(300);
const ids=await p.$$eval('input[id],textarea[id],select[id]',els=>els.filter(e=>e.offsetParent&&!e.disabled).map(e=>e.id+'='+(e.value||'').slice(0,20)));
console.log(L,ids.join(' | '));
await b.close()})();
