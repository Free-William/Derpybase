const {chromium}=require('playwright');
(async()=>{const b=await chromium.launch();const p=await b.newPage();await p.goto('file:///home/user/score4/service-desk/V/app/index.html');
console.log(await p.evaluate(()=>JSON.stringify({inc:DB.inc.map(i=>[i.cat,i.subcat,i.legacyCat].join('/')),map:Object.keys(LEGACY_CAT_MAP).length,ci:DB.ci.map(c=>c.name+':'+JSON.stringify(c.src||null)).slice(0,2), cio:DB.chg.map(c=>c.id+c.state)})));
await b.close()})()
