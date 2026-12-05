const L=require('./lib');
(async()=>{
 const p=await L.open('X','out/app.html'); const say=L.say;
 const R=p.R, A=p.A;
 // CISO via import path would be needed; add person via act (as tests do)
 say('add CISO via UI import path', await p.evaluate(()=>{ return null}));
 await A(R('person:ciso1',{kind:'person',name:'Test CISO',role:'CISO'}),'person:priya');
 say('policies',await p.evaluate(()=>Object.values(window.rowappState().ents).filter(e=>e.kind=='policy').map(e=>[e.id,e.author,e.classification,e.status])));
 // exception to p03: author?
 const pol=await p.evaluate(()=>Object.values(window.rowappState().ents).filter(e=>e.kind=='policy'&&e.classification!='Critical')[0]);
 say('pol',[pol.id,pol.author]);
 const d=(n)=>{const x=new Date();x.setUTCMonth(x.getUTCMonth()+n);return x.toISOString().slice(0,10)};
 const ex='exception:p1';
 say('create',await A(R(ex,{kind:'exception',name:'p1',status:'Drafting',requester:'person:priya',policy:pol.id,justification:'j',compensating_controls:'c',expiry:d(3)}),'person:priya'));
 say('submit',await A(R(ex,{status:'Requested'}),'person:priya'));
 say('owner approve by requester (not owner)',await A(R(ex,{status:'Policy owner approved',policy_approver:'person:priya'}),'person:priya'));
 say('owner approve by owner',await A(R(ex,{status:'Policy owner approved',policy_approver:pol.author}),pol.author));
 say('final',await A(R(ex,{status:'Approved',approver:'person:ciso1'}),'person:ciso1'));
 say('status',await p.S(ex,'status'));
 say('extend expiry to 2029 on Approved',await A(R(ex,{expiry:'2029-01-01'}),'person:priya'));
 say('expiry now',await p.S(ex,'expiry'));
 // requester == policy author approving own?
 const ex2='exception:p2';
 await A(R(ex2,{kind:'exception',name:'p2',status:'Drafting',requester:pol.author,policy:pol.id,justification:'j',compensating_controls:'c',expiry:d(3)}),pol.author);
 await A(R(ex2,{status:'Requested'}),pol.author);
 say('requester=policy owner approves own first step',await A(R(ex2,{status:'Policy owner approved',policy_approver:pol.author}),pol.author));
 // D1 risk
 await A(R('risk:p9',{kind:'risk',name:'p9',status:'Identified',owner:'person:jonah',likelihood:'4',impact:'4',category:'Cyber'}),'person:priya');
 say('assess',await A(R('risk:p9',{status:'Assessed'}),'person:priya'));
 say('accept no treatment/rationale',await A(R('risk:p9',{status:'Accepted',approver:'person:helena'}),'person:helena'));
 say('close risk no reason',await A(R('risk:p9',{status:'Closed'}),'person:priya'));
 say('risk status',await p.S('risk:p9','status'));
 // D2 test: no evidence
 say('ctl owner c02',await p.S('control:c02','owner'));
 say('test create',await A([...R('test:p1',{kind:'test',name:'p1',status:'Planned',tester:await p.S('control:c02','owner'),test_period:'2026-Q4'}),...p.E('test:p1','tests','control:c02')],'person:priya'));
 say('start (tester=owner)',await A(R('test:p1',{status:'Fieldwork'}),'person:priya'));
 say('retire control without reason',await A(R('control:c01',{status:'Retired'}),'person:priya'));
 say('retire control c02 (mapped to risks?)',await A(R('control:c02',{status:'Retired',retire_reason:'x'}),'person:priya'));
 say('c02 status',await p.S('control:c02','status'));
 say('errs',p.errs);
 await p.b.close();})();
