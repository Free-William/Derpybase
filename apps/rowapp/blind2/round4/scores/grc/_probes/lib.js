const { chromium } = require('playwright');
exports.open=async(app,file)=>{
 const b=await chromium.launch(); const p=await (await b.newContext()).newPage(); p.on('dialog',d=>d.accept());
 p.errs=[]; p.on('pageerror',e=>p.errs.push(e.message));
 await p.goto(`file:///home/user/score4/grc/${app}/app/${file}`);
 p.b=b;
 p.S=(id,a)=>p.evaluate(([id,a])=>{const G=window.bastion||window.grc;const st=window.rowappState?window.rowappState():window.grc.state();const e=st.ents[id];return e?(a?e[a]:e):undefined},[id,a]);
 p.A=(rows,me)=>p.evaluate(([rows,me])=>{const B=window.bastion||window.grc;B.setMe(me);const r=B.act(rows,'probe');return {ok:!r.refused.length&&!r.held.filter(h=>!h.why.startsWith('waits')).length,refused:r.refused,held:r.held.map(h=>h.code+': '+h.why)}},[rows,me]);
 p.R=(id,o)=>Object.entries(o).map(([a,v])=>({entity:id,attr:a,value:String(v)}));
 p.E=(from,kind,to)=>{const id='edge:'+from+'-'+kind+'-'+to;return [['from',from],['kind',kind],['to',to],['rule','probe']].map(([attr,value])=>({entity:id,attr,value}))};
 return p;};
exports.say=(k,v)=>console.log(k,'=>',typeof v==='string'?v:JSON.stringify(v));
