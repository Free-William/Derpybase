// D1
let ch=fresh('change');
step('D1 create change',ch,{kind:'change',status:'Draft',short_description:'probe',requested_by:'person:bashir',change_type:'Normal',risk:'Medium',implementation_plan:'x',backout_plan:'y',window_start:'2026-12-01T10:00',window_end:'2026-12-10T10:00'});
step('D1 Draft->Implementing directly',ch,{status:'Implementing',implementer:'person:dmitri'});
step('D1 Draft->CAB approved directly',ch,{status:'CAB approved',approved_by:'person:ingrid'});
step('D1 Draft->Pending CAB',ch,{status:'Pending CAB'});
step('D1 approve by requester (change mgr bashir)',ch,{status:'CAB approved',approved_by:'person:bashir'});
step('D1 approve by service agent felix',ch,{status:'CAB approved',approved_by:'person:felix'});
step('D1 Pending CAB->Implementing (skip approval)',ch,{status:'Implementing',implementer:'person:dmitri'});
step('D1 approve by ingrid (change mgr)',ch,{status:'CAB approved',approved_by:'person:ingrid'});
step('D1 implement',ch,{status:'Implementing',implementer:'person:dmitri'});
let hr=fresh('change');
step('D1 high-risk create',hr,{kind:'change',status:'Draft',short_description:'probe',requested_by:'person:lena',change_type:'Normal',risk:'High',implementation_plan:'x',backout_plan:'y',window_start:'2026-12-01T10:00',window_end:'2026-12-10T10:00'});
step('D1 high submit',hr,{status:'Pending CAB'});
step('D1 high approve without 2nd',hr,{status:'CAB approved',approved_by:'person:ingrid'});
// D3
let w1=fresh('change');
step('D3 create no backout',w1,{kind:'change',status:'Draft',short_description:'probe',requested_by:'person:lena',change_type:'Normal',risk:'Low',implementation_plan:'x',window_start:'2026-12-20T10:00',window_end:'2026-12-21T10:00'});
step('D3 submit without backout',w1,{status:'Pending CAB'});
step('D3 add backout, submit',w1,{backout_plan:'y',status:'Pending CAB'});
step('D3 approve',w1,{status:'CAB approved',approved_by:'person:ingrid'});
step('D3 implement before window opens (12-20)',w1,{status:'Implementing',implementer:'person:dmitri'});
let w2=fresh('change');
step('D3 create past window',w2,{kind:'change',status:'Draft',short_description:'probe',requested_by:'person:lena',change_type:'Normal',risk:'Low',implementation_plan:'x',backout_plan:'y',window_start:'2026-11-01T10:00',window_end:'2026-11-02T10:00'});
step('D3 submit',w2,{status:'Pending CAB'});step('D3 approve',w2,{status:'CAB approved',approved_by:'person:ingrid'});
step('D3 implement AFTER window closed (11-02)',w2,{status:'Implementing',implementer:'person:dmitri'});
let w3=fresh('change');
step('D3 create no risk',w3,{kind:'change',status:'Draft',short_description:'probe',requested_by:'person:lena',change_type:'Normal',implementation_plan:'x',backout_plan:'y',window_start:'2026-12-01T10:00',window_end:'2026-12-10T10:00'});
step('D3 submit without risk',w3,{status:'Pending CAB'});
// D2 / D4 / D5
let inc=fresh('incident');
step('D2 create incident',inc,{kind:'incident',status:'New',short_description:'probe',caller:'person:elsa',impact:'Low',urgency:'Low',category:'Software',opened_at:'2026-12-03T10:00'});
step('D4 New->Closed',inc,{status:'Closed',closed_by:'person:camille'});
step('D5 set priority P1 directly',inc,{priority:'P1'});
step('D5 New->On hold',inc,{status:'On hold',hold_reason:'Awaiting caller'});
step('D2 start work',inc,{status:'In progress',assigned_to:'person:felix'});
step('D5 hold without reason',inc,{status:'On hold'});
step('D5 hold with nonsense reason',inc,{status:'On hold',hold_reason:'zzz'});
step('D5 resume',inc,{status:'In progress'});
step('D2 resolve without code/notes',inc,{status:'Resolved',resolved_by:'person:felix'});
step('D2 resolve with notes, no code',inc,{status:'Resolved',resolved_by:'person:felix',resolution_notes:'rebooted'});
step('D2 resolve with code+notes',inc,{status:'Resolved',resolved_by:'person:felix',resolution_notes:'rebooted',resolution_code:'Fixed'});
step('D4 reopen without reason',inc,{status:'In progress'});
step('D2 close by agent (not caller)',inc,{status:'Closed',closed_by:'person:felix'});
step('D2 close by lead (no caller confirm)',inc,{status:'Closed',closed_by:'person:camille'});
step('D4 Closed->In progress with reason',inc,{status:'In progress',reopen_reason:'still broken'});
let inc2=fresh('incident');
step('D4 create inc2',inc2,{kind:'incident',status:'New',short_description:'probe',caller:'person:elsa',impact:'Low',urgency:'Low',category:'Software',opened_at:'2026-12-03T10:00',assigned_to:'person:felix'});
step('D4 inc2 New->Resolved (skip In progress)',inc2,{status:'Resolved',resolved_by:'person:felix',resolution_notes:'x',resolution_code:'Fixed'});
step('D4 inc2 reopen with reason',inc2,{status:'In progress',reopen_reason:'came back'});
// D6
let rq=fresh('request');
step('D6 create request',rq,{kind:'request',status:'Requested',short_description:'probe',requested_for:'person:elsa',item:'Software install',cost:'500'});
step('D6 Requested->Fulfilling (skip approval)',rq,{status:'Fulfilling'});
step('D6 Requested->Fulfilled',rq,{status:'Fulfilled',fulfilled_by:'person:felix'});
step('D6 to Pending approval',rq,{status:'Pending approval'});
step('D6 approve by requested_for',rq,{status:'Fulfilling',approved_by:'person:elsa'});
step('D6 approve by agent',rq,{status:'Fulfilling',approved_by:'person:felix'});
step('D6 decline',rq,{status:'Declined'});
step('D6 Declined->Fulfilling',rq,{status:'Fulfilling'});
step('D6 Declined->Fulfilled',rq,{status:'Fulfilled',fulfilled_by:'person:felix'});
let rq2=fresh('request');
step('D6 big request',rq2,{kind:'request',status:'Requested',short_description:'probe',requested_for:'person:elsa',item:'New laptop',cost:'5000'});
step('D6 big submit',rq2,{status:'Pending approval'});
step('D6 big approve by lead (over limit)',rq2,{status:'Fulfilling',approved_by:'person:camille'});
step('D6 big approve by manager',rq2,{status:'Fulfilling',approved_by:'person:gloria'});
// G1
let g=fresh('incident');
step('G1 create',g,{kind:'incident',status:'New',short_description:'probe',caller:'person:elsa',impact:'Low',urgency:'Low',category:'Software',opened_at:'2026-12-03T10:00'});
step('G1 second source different impact',g,{impact:'High'},{source:'Monitoring feed'});
step('G1 second source different category',g,{category:'Network'},{source:'Email import',origin:'imported'});
log.push('G1 impact now: '+get(g).impact+', category now: '+get(g).category);
// G2
step('G2 category outside list',g,{category:'Bogus'});
step('G2 status outside list',g,{status:'Frozen'});
log.push('G2 seeded holds: '+JSON.stringify(DATA_holds()));
function DATA_holds(){const h=window.rowappHolds?window.rowappHolds():[];const o={};for(const x of h)if(!String(x.batch).startsWith('page'))o[x.code]=(o[x.code]||0)+1;return o}
// G3
const m=get(g)._meta.impact;log.push('G3 meta impact: source='+m.source+' origin='+m.origin+' learned_at='+m.learned_at);
// G4
step('G4 move window after approval',ch,{window_end:'2026-12-31T10:00'});
log.push('G4 amended flag on approved change: '+get(ch).amended);
const ts=c.times();log.push('G4 times count '+ts.length+'; earliest state ents: '+Object.keys(c.stateAt(ts[0]).ents).length+' vs now '+Object.keys(c.stateAt(null).ents).length);
