const L=require('./lib');
(async()=>{
 const p=await L.open('W','out/app.html'); const say=L.say,R=p.R,A=p.A;
 await A(R('person:ciso1',{kind:'person',name:'Test CISO',role:'Chief information security officer'}),'person:owen');
 const d=(n)=>{const x=new Date();x.setUTCMonth(x.getUTCMonth()+n);return x.toISOString().slice(0,10)};
 const ex='exception:E-900';
 say('create',await A([...R(ex,{kind:'exception',name:'e',requester:'person:jun',expiry:d(3),status:'Draft',justification:'j',compensating:'c'}),...p.E(ex,'against','policy:POL-03')],'person:jun'));
 say('submit',await A(R(ex,{status:'Submitted'}),'person:jun'));
 say('POL-03 author/class',[await p.S('policy:POL-03','author'),await p.S('policy:POL-03','classification')]);
 say('owner approve',await A(R(ex,{status:'Owner approved',owner_approver:'person:priya'}),'person:priya'));
 say('ciso approve',await A(R(ex,{status:'Approved',ciso_approver:'person:ciso1'}),'person:ciso1'));
 say('status',await p.S(ex,'status'));
 say('extend expiry on Approved to 2029',await A(R(ex,{expiry:'2029-01-01'}),'person:jun'));
 say('expiry now',await p.S(ex,'expiry'));
 // requester == policy author approving own
 const e2='exception:E-901';
 await A([...R(e2,{kind:'exception',name:'e2',requester:'person:priya',expiry:d(3),status:'Draft',justification:'j',compensating:'c'}),...p.E(e2,'against','policy:POL-03')],'person:priya');
 await A(R(e2,{status:'Submitted'}),'person:priya');
 say('requester(author) approves own first step',await A(R(e2,{status:'Owner approved',owner_approver:'person:priya'}),'person:priya'));
 // D1
 await A(R('risk:R90',{kind:'risk',name:'p9',status:'Identified',owner:'person:felix',inh_likelihood:'2',inh_impact:'2',category:'Technology'}),'person:priya');
 say('R90 w/o L/I created ok'); 
 await A(R('risk:R91',{kind:'risk',name:'no li',status:'Identified'}),'person:priya'); say('risk w/o L/I created',await p.S('risk:R91','status'));
 say('assess',await A(R('risk:R90',{status:'Assessed'}),'person:priya'));
 say('accept no rationale',await A(R('risk:R90',{status:'Accepted',accepted_by:'person:priya'}),'person:priya'));
 say('retire control mapped',await A(R('control:C01',{status:'Retired'}),'person:priya'));
 say('c01 status',await p.S('control:C01','status'));
 say('errs',p.errs);
 await p.b.close();})();
