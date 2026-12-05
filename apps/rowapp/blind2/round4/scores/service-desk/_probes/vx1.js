const {chromium}=require('playwright');
const csv='asset_tag,name,ci_class,status,owner_email,location,serial_number,criticality\nA-90001,TEST-1,Server,In Use,a@b.example,Narnia,S1,Extreme\nA-90002,TEST-2,Server,In Use,a@b.example,London,S2,High\n';
(async()=>{const b=await chromium.launch();
{const p=await b.newPage();await p.goto('file:///home/user/score4/service-desk/V/app/index.html');
 console.log('V import',JSON.stringify(await p.evaluate(c=>{const r=importCSV(c,'probe');return {rej:r.rejected,created:r.created&&r.created.length,keys:Object.keys(r),ci:DB.ci.filter(x=>/TEST/.test(x.name)).map(x=>[x.name,x.location,x.criticality])}},csv)).slice(0,700));
 // conflict: second source differing value
 console.log('V G1',JSON.stringify(await p.evaluate(()=>{const csv2='asset_tag,name,ci_class,status,owner_email,location,serial_number,criticality\nA-90002,TEST-2,Server,In Use,a@b.example,Dublin,S2,High\n';const r=importCSV(csv2,'other feed');return {conf:r.conflicts,loc:DB.ci.find(x=>x.name=='TEST-2').location,src:DB.ci.find(x=>x.name=='TEST-2').src.location}})));}
{const p=await b.newPage();await p.goto('file:///home/user/score4/service-desk/X/app/index.html');
 console.log('X import',JSON.stringify(await p.evaluate(c=>{const r=importAssets(c,'probe');return {rej:r.rejected,created:r.created.length,ci:cmdb.filter(x=>/TEST/.test(x.name)).map(x=>[x.name,x.location,x.criticality])}},csv)).slice(0,700));
 console.log('X G1',JSON.stringify(await p.evaluate(()=>{const csv2='asset_tag,name,ci_class,status,owner_email,location,serial_number,criticality\nA-90002,TEST-2,Server,In Use,a@b.example,Dublin,S2,High\n';const r=importAssets(csv2,'other feed');return {conf:r.conflicts.length,loc:cmdb.find(x=>x.name=='TEST-2').location,src:cmdb.find(x=>x.name=='TEST-2').src}})));}
await b.close()})()
