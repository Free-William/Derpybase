const {chromium}=require('playwright');const path=require('path');
(async()=>{const b=await chromium.launch();const p=await b.newPage();
await p.goto('file://'+path.join(__dirname,'..','Y','out','app.html'));
await p.evaluate(()=>{localStorage.clear()});await p.reload();
const R=await p.evaluate(()=>{const sd=window.servicedesk,out={};
 const S=()=>window.rowappState();
 const act=(me,rows,label)=>{sd.setMe(me);const r=sd.core.commit(rows,{source:'Beacon page ('+me+')',me,label});sd.setMe(me);return r.refused.length?'REFUSED: '+r.refused[0]:r.held.length?'HELD: '+(r.held.find(h=>!h.why.startsWith('waits'))||r.held[0]).code+' '+(r.held.find(h=>!h.why.startsWith('waits'))||r.held[0]).why:'STORED'};
 const kv=(e,o)=>Object.entries(o).map(([a,v])=>({entity:e,attr:a,value:v}));
 const st=e=>S().ents[e]?.status;
 const mkChg=(id,me,o)=>act(me,kv(id,Object.assign({kind:'change',name:id.split(':')[1],short_description:'probe',change_type:'Normal',risk:'Low',requested_by:me,implementation_plan:'p',backout_plan:'b',window_start:'2026-12-03T10:00',window_end:'2026-12-03T20:00',status:'Draft'},o)),'mk');
 // D1
 mkChg('change:CHG0099001','person:ingrid',{});
 out.d1_skip_draft_to_impl=act('person:ingrid',kv('change:CHG0099001',{status:'Implementing',implementer:'person:lena'}));
 act('person:ingrid',kv('change:CHG0099001',{status:'Pending CAB'}));
 out.d1_pending_to_impl=act('person:lena',kv('change:CHG0099001',{status:'Implementing',implementer:'person:lena'}));
 out.d1_self_approve=act('person:ingrid',kv('change:CHG0099001',{approved_by:'person:ingrid',status:'CAB approved'}));
 out.d1_engineer_approve=act('person:ravi',kv('change:CHG0099001',{approved_by:'person:ravi',status:'CAB approved'}));
 out.d1_spoof_api=act('person:ingrid',kv('change:CHG0099001',{approved_by:'person:bashir',status:'CAB approved'}))+' -> status '+st('change:CHG0099001');
 mkChg('change:CHG0099002','person:ravi',{risk:'High'});act('person:ravi',kv('change:CHG0099002',{status:'Pending CAB'}));
 out.d1_high_one_approval=act('person:bashir',kv('change:CHG0099002',{approved_by:'person:bashir',status:'CAB approved'}));
 mkChg('change:CHG0099003','person:ravi',{risk:'Low'});act('person:ravi',kv('change:CHG0099003',{status:'Pending CAB'}));
 out.d1_low_approved=act('person:bashir',kv('change:CHG0099003',{approved_by:'person:bashir',status:'CAB approved'}));
 out.d1_raise_risk_after=act('person:ravi',kv('change:CHG0099003',{risk:'High'}));
 out.d1_impl_after_risk_raise=act('person:lena',kv('change:CHG0099003',{implementer:'person:lena',status:'Implementing'}))+' -> status '+st('change:CHG0099003')+', amended='+S().ents['change:CHG0099003'].amended;
 // D3
 out.d3_submit_no_backout=(mkChg('change:CHG0099004','person:ravi',{backout_plan:''}),act('person:ravi',kv('change:CHG0099004',{status:'Pending CAB'})));
 out.d3_submit_no_risk=(mkChg('change:CHG0099005','person:ravi',{risk:''}),act('person:ravi',kv('change:CHG0099005',{status:'Pending CAB'})));
 mkChg('change:CHG0099006','person:ravi',{window_start:'2026-12-10T10:00',window_end:'2026-12-10T12:00'});act('person:ravi',kv('change:CHG0099006',{status:'Pending CAB'}));act('person:bashir',kv('change:CHG0099006',{approved_by:'person:bashir',status:'CAB approved'}));
 out.d3_impl_before_window=act('person:lena',kv('change:CHG0099006',{implementer:'person:lena',status:'Implementing'}));
 mkChg('change:CHG0099007','person:ravi',{window_start:'2026-12-01T10:00',window_end:'2026-12-01T12:00'});act('person:ravi',kv('change:CHG0099007',{status:'Pending CAB'}));out.d3_approve_past=act('person:bashir',kv('change:CHG0099007',{approved_by:'person:bashir',status:'CAB approved'}));
 out.d3_impl_after_window_end=act('person:lena',kv('change:CHG0099007',{implementer:'person:lena',status:'Implementing'}))+' -> '+st('change:CHG0099007');
 out.d3_edit_window_after_approval_then_impl=(act('person:ravi',kv('change:CHG0099006',{window_start:'2026-12-03T09:00'})),act('person:lena',kv('change:CHG0099006',{implementer:'person:lena',status:'Implementing'}))+' -> '+st('change:CHG0099006'));
 // D2/D4
 const mkInc=(id,me,o)=>act(me,kv(id,Object.assign({kind:'incident',name:id.split(':')[1],short_description:'probe',category:'Software',impact:'Low',urgency:'Low',channel:'Phone',opened_at:'2026-12-03T10:00',caller:'person:priya',status:'New'},o)),'mk');
 mkInc('incident:INC0099001','person:nia',{});
 out.d4_new_to_closed=act('person:nia',kv('incident:INC0099001',{closed_by:'person:camille',status:'Closed'}));
 out.d2_resolve_no_notes=act('person:nia',kv('incident:INC0099001',{resolved_by:'person:nia',status:'Resolved'}));
 out.d2_resolve_code_no_notes=act('person:nia',kv('incident:INC0099001',{resolution_code:'Fixed',resolved_by:'person:nia',status:'Resolved'}));
 out.d2_resolve_ok=act('person:nia',kv('incident:INC0099001',{resolution_code:'Fixed',resolution_notes:'rebooted',resolved_by:'person:nia',status:'Resolved'}));
 out.d2_close_by_agent=act('person:nia',kv('incident:INC0099001',{closed_by:'person:nia',status:'Closed'}));
 out.d4_reopen_no_reason=act('person:nia',kv('incident:INC0099001',{status:'In progress'}));
 out.d4_reopen_employee_with_reason=act('person:tobias',kv('incident:INC0099001',{reopen_reason:'still broken',status:'In progress'}))+' -> '+st('incident:INC0099001');
 act('person:nia',kv('incident:INC0099001',{resolution_code:'Fixed',resolution_notes:'rebooted again',resolved_by:'person:nia',status:'Resolved'}));
 out.d2_blank_notes_after_resolve=act('person:nia',kv('incident:INC0099001',{resolution_notes:''}));
 out.d2_close_with_blank_notes=act('person:priya',kv('incident:INC0099001',{closed_by:'person:priya',status:'Closed'}))+' -> '+st('incident:INC0099001')+' notes='+JSON.stringify(S().ents['incident:INC0099001'].resolution_notes);
 out.d4_closed_to_inprogress=act('person:camille',kv('incident:INC0099001',{reopen_reason:'x',status:'In progress'}));
 // D5
 out.mk2=mkInc('incident:INC0099002','person:nia',{impact:'Low',urgency:'Low'});if(!S().ents['incident:INC0099002'])return out;
 out.d5_priority_computed=S().ents['incident:INC0099002'].priority;
 out.d5_set_priority=act('person:camille',kv('incident:INC0099002',{priority:'P1'}));
 out.d5_hold_from_new=act('person:nia',kv('incident:INC0099002',{hold_reason:'awaiting caller',status:'On hold'}));
 act('person:nia',kv('incident:INC0099002',{assigned_to:'person:nia',status:'In progress'}));
 out.d5_hold_no_reason=act('person:nia',kv('incident:INC0099002',{status:'On hold'}));
 out.d5_hold_junk_reason=act('person:nia',kv('incident:INC0099002',{hold_reason:'zzz',status:'On hold'}))+' -> '+st('incident:INC0099002');
 // D6
 const mkReq=(id,me,o)=>act(me,kv(id,Object.assign({kind:'request',name:id.split(':')[1],short_description:'probe',item:'Software install',requested_for:'person:priya',cost:'200',opened_at:'2026-12-03T10:00',caller:me,category:'Software',status:'Requested'},o)),'mk');
 mkReq('request:REQ0099001','person:priya',{});
 out.d6_requested_to_fulfilling=act('person:nia',kv('request:REQ0099001',{fulfilled_by:'person:nia',status:'Fulfilling'}));
 act('person:priya',kv('request:REQ0099001',{status:'Pending approval'}));
 out.d6_fulfil_unapproved=act('person:nia',kv('request:REQ0099001',{fulfilled_by:'person:nia',status:'Fulfilled'}));
 out.d6_approve_by_agent=act('person:nia',kv('request:REQ0099001',{approved_by:'person:nia',status:'Fulfilling'}));
 out.d6_decline=act('person:gloria',kv('request:REQ0099001',{approved_by:'person:gloria',status:'Declined'}));
 out.d6_fulfil_declined=act('person:nia',kv('request:REQ0099001',{fulfilled_by:'person:nia',status:'Fulfilled'}));
 out.d6_declined_to_fulfilling=act('person:gloria',kv('request:REQ0099001',{status:'Fulfilling'}));
 mkReq('request:REQ0099002','person:gloria',{requested_for:'person:gloria'});act('person:gloria',kv('request:REQ0099002',{status:'Pending approval'}));
 out.d6_self_approve=act('person:gloria',kv('request:REQ0099002',{approved_by:'person:gloria',status:'Fulfilling'}));
 mkReq('request:REQ0099003','person:gloria',{requested_for:'person:priya'});act('person:gloria',kv('request:REQ0099003',{status:'Pending approval'}));
 out.d6_requester_manager_approves_own_raised=act('person:gloria',kv('request:REQ0099003',{approved_by:'person:gloria',status:'Fulfilling'}));
 // G1
 const ci=Object.values(S().ents).find(e=>e.kind=='ci').id;out.g1_ci=ci;
 out.g1_os_a=act('person:dmitri',kv(ci,{os:'ProbeOS 1'}));out.g1_os_b=act('person:lena',kv(ci,{os:'ProbeOS 2'}))+' -> stored '+S().ents[ci].os;
 out.g1_risk_a=act('person:ravi',kv('change:CHG0099005',{risk:'Low'}));out.g1_risk_b=act('person:lena',kv('change:CHG0099005',{risk:'High'}))+' -> stored '+S().ents['change:CHG0099005'].risk;
 out.g1_assign_a=act('person:nia',kv('incident:INC0099002',{assigned_to:'person:felix'}))+' -> '+S().ents['incident:INC0099002'].assigned_to;
 out.g1_import_vs_person=(()=>{const r=sd.core.commit(kv(ci,{os:'ImportOS'}),{source:'CMDB discovery feed',origin:'observed',me:'person:camille'});sd.setMe('person:camille');return (r.held.length?'HELD '+r.held[0].code:'STORED')+' -> '+S().ents[ci].os})();
 // G2
 out.g2_bad_category=act('person:nia',kv('incident:INC0099002',{category:'Hardwre'}));
 out.g2_bad_status=act('person:nia',kv('incident:INC0099002',{status:'Pending Vendor'}));
 out.g2_import_bad=(()=>{const r=sd.core.commit(kv(ci,{ci_status:'Decommissioned'}),{source:'CMDB discovery feed',origin:'observed'});return r.held.length?'HELD '+r.held[0].code+' '+r.held[0].why:'STORED'})();
 out.g2_seed_holds=[...new Set(window.rowappHolds().filter(h=>String(h.batch).startsWith('b')).map(h=>h.code+': '+h.attr+'='+h.value))].slice(0,12);
 out.g2_person_ref_unknown=act('person:nia',kv('incident:INC0099002',{assigned_to:'person:nobody'}));
 // G3
 const m=S().ents['incident:INC0099002']._meta;out.g3=Object.fromEntries(Object.entries(m).slice(0,4).map(([a,r])=>[a,r.source+'|'+r.origin+'|'+r.learned_at]));
 out.g3_all=Object.values(S().ents).every(e=>Object.values(e._meta).every(r=>r.source&&r.learned_at));
 return out});
console.log(JSON.stringify(R,null,1));
// G4 UI check
await p.evaluate(()=>{localStorage.clear()});await p.reload();
const times=await p.evaluate(()=>window.servicedesk.core.times());
await p.evaluate(t=>window.servicedesk.setTime(t),times[3]);
console.log('G4 banner:',(await p.textContent('#banner')).slice(0,120));
await p.evaluate(()=>window.servicedesk.setTime(null));
const amended=await p.evaluate(()=>Object.values(window.rowappState().ents).filter(e=>e.amended).map(e=>e.id));console.log('amended',amended);
await p.click('nav button[data-v=changes]');await p.evaluate(()=>{});
const id=amended.find(x=>x.startsWith('change'))||amended[0];

await p.click('nav button[data-v=changes]');await p.click(`tr[data-r="${id}"]`).catch(async()=>{await p.evaluate(i=>openWs(i),id)});
console.log('signed panel:',(await p.textContent('#signed').catch(()=>'none')).slice(0,300));
await p.screenshot({path:path.join(__dirname,'Y.png')});
await b.close()})();
