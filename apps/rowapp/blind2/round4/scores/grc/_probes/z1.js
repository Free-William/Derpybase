const { chromium } = require('playwright');
(async()=>{
 const b=await chromium.launch(); const p=await (await b.newContext()).newPage(); p.on('dialog',d=>d.accept());
 const errs=[];p.on('pageerror',e=>errs.push(e.message));
 await p.goto('file:///home/user/score4/grc/Z/app/out/grc.html');
 const say=(k,v)=>console.log(k,'=>',typeof v==='string'?v:JSON.stringify(v));
 const A=(rows,me)=>p.evaluate(([rows,me])=>{const B=window.bastion;B.setMe(me);const r=B.act(rows,'probe');return {refused:r.refused,held:r.held.map(h=>h.why)}},[rows,me]);
 const E=(id,a)=>p.evaluate(([id,a])=>{const e=window.rowappState().ents[id];return e?e[a]:undefined},[id,a]);
 const R=(id,o)=>Object.entries(o).map(([a,v])=>({entity:id,attr:a,value:v}));
 say('waivers',await p.evaluate(()=>Object.values(window.rowappState().ents).filter(e=>e.kind=='waiver'||e.kind=='policy').map(e=>[e.id,e.status,e.expires,e.criticality,e.exception_type,e.owner,e.policy,e.requested_by,e.shown_status,e.extended_flag])));
 // T3
 say('T3 issue due yesterday',await A(R('issue:P1',{kind:'issue',name:'late',status:'Open',owner:'person:priya',due:'2026-12-03',severity:'Low'}),'person:priya'));
 say('T3 today',await A(R('issue:P2',{kind:'issue',name:'today',status:'Open',owner:'person:priya',due:'2026-12-04',severity:'Low'}),'person:priya'));
 say('overdue flags',[await E('issue:P1','overdue'),await E('issue:P2','overdue')]);
 await p.evaluate(()=>{window.bastion.setMe('person:priya')});
 await p.click('nav button[data-v=dashboard]');
 say('dashboard mine',(await p.locator('main').innerText()).match(/My overdue[\s\S]{0,300}/)[0]);
 // T4 new risk
 say('T4 risk L4 I5',await A(R('risk:RX',{kind:'risk',name:'x',likelihood:'4',impact:'5',status:'Identified',owner:'person:priya'}),'person:priya'));
 say('score',[await E('risk:RX','inherent'),await E('risk:RX','inherent_rating')]);
 say('T4 risk R-001',[await E('risk:R-001','inherent'),await E('risk:R-001','inherent_rating'),await E('risk:R-001','likelihood')]);
 say('T4 missing impact',await A(R('risk:RY',{kind:'risk',name:'y',likelihood:'4',status:'Identified'}),'person:priya'));
 say('RY exists',await E('risk:RY','likelihood'));
 say('errs',errs);
 await b.close();})();
