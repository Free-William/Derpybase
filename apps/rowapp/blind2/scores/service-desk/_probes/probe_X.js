const {chromium}=require('playwright');const path=require('path');
(async()=>{const b=await chromium.launch();const p=await b.newPage();
await p.goto('file://'+path.join(__dirname,'..','X','index.html'));await p.evaluate(()=>localStorage.clear());await p.reload();
const R=await p.evaluate(()=>{const o={};const P=n=>({kind:'person',name:n});const f=(e,i,k)=>SD.state.facts[e+'|'+i+'|'+k]?.value;
 // D1: requester moves own change Authorize -> Implement with no approval, and signs off own change
 o.d1_authorize_to_implement=SD.ingest('change','CHG0000101','state','Implement',P('Kofi Ansel-Reyes')).status+' -> '+f('change','CHG0000101','state');
 o.d1_self_signoff=JSON.stringify(SD.signoff('change','CHG0000101','Kofi Ansel-Reyes','CAB approval'));
 // D2/D4: new incident straight to Closed
 SD.ingest('incident','INC0010099','short_description','probe',P('Marisol Quenby'));SD.ingest('incident','INC0010099','status','New',P('Marisol Quenby'));
 o.d4_new_to_closed=SD.ingest('incident','INC0010099','status','Closed',P('Marisol Quenby')).status+' -> '+f('incident','INC0010099','status');
 o.d4_closed_to_inprogress=SD.ingest('incident','INC0010099','status','In Progress',P('Marisol Quenby')).status+' -> '+f('incident','INC0010099','status');
 o.d2_fields=Object.keys(SD.schema.incident.fields).join(',');o.d3_fields=Object.keys(SD.schema.change.fields).join(',');
 o.d5_set_priority=SD.ingest('incident','INC0010099','priority','P1',P('Marisol Quenby')).status+' -> '+f('incident','INC0010099','priority');
 o.d5_on_hold=SD.ingest('incident','INC0010099','status','On Hold',P('Marisol Quenby')).status;
 // G1: different person / import
 o.g1_other_person=JSON.stringify(SD.ingest('incident','INC0010099','priority','P4',P('Taddeo Orvik')))+' -> '+f('incident','INC0010099','priority');
 o.g1_import=SD.ingest('incident','INC0010099','priority','P2',{kind:'import',name:'feed'}).status;
 // G2
 o.g2_bad=JSON.stringify(SD.ingest('incident','INC0010099','category','Hardwre',{kind:'import',name:'feed'}));
 o.g3=JSON.stringify(SD.state.facts['incident|INC0010099|priority'].sources);
 return o});
console.log(JSON.stringify(R,null,1));
// UI path: D4 New -> Closed via edit form
await p.click('[data-view=incident]');await p.click('#newBtn');await p.fill('#new-short_description','ui probe');await p.selectOption('#new-status','New');await p.click('[data-act=create]');
await p.selectOption('#f-status','Closed');await p.click('#saveBtn');console.log('UI New->Closed:',await p.locator('#msg').innerText(),'| now',await p.locator('#f-status').inputValue());
await p.selectOption('#f-priority','P1');await p.click('#saveBtn');console.log('UI priority P1:',await p.locator('#msg').innerText());
await p.click('[data-view=change]');await p.screenshot({path:path.join(__dirname,'X.png')});
await b.close()})();
