const {chromium}=require('playwright');
(async()=>{const [,,dir,api]=process.argv;const b=await chromium.launch();const p=await b.newPage();await p.goto('file://'+dir+'/out/app.html');
const r=await p.evaluate(()=>{const S=window.rowappState();const by={};for(const [id,e] of Object.entries(S.ents)){(by[e.kind]=by[e.kind]||[]).push(id+' '+(e.name||'')+' | '+(e.status||e.role||'')+' | '+(e.priority||e.criticality||'')+(e.role?'':'')+(e.team?' team='+e.team:''))}return by});
for(const k in r){console.log('##',k,r[k].length);console.log(r[k].slice(0,40).join('\n'))}
await b.close()})()
