const {chromium}=require('playwright');
(async()=>{const b=await chromium.launch();const p=await b.newPage();
await p.goto('file:///home/user/score/grc/Z/out/app.html');await p.evaluate(()=>localStorage.clear());await p.reload();
const imp=async(csv,kind='import')=>{await p.click('nav button[data-v="import"]');await p.selectOption('#imp_kind',kind);await p.fill('#imp_rows',csv);await p.click('#imp_run');return (await p.innerText('#imp_result')).slice(0,400)};
const st=(e)=>p.evaluate((e)=>{return JSON.stringify(window.bastion.core.state? 'x':'')},e);
const ents=await p.evaluate(()=>{const c=window.bastion.core;return Object.keys(c)});console.log(ents.join());
// list risks and statuses
console.log(await p.evaluate(()=>JSON.stringify(window.bastion.core.stateAt?Object.values(window.bastion.core.stateAt(Date.now()+1e9).ents).filter(e=>e.kind).slice(0,0):'')));
await b.close()})()
