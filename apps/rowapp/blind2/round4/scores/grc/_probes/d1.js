const L=require('./lib');
(async()=>{
 let p=await L.open('X','out/app.html');
 const st=await p.evaluate(()=>Object.values(window.rowappState().ents).filter(e=>e.kind=='risk').map(e=>[e.id,e.status,e.treatment,e.acceptance_rationale?1:0]));
 L.say('X risks',st);
 const acc=st.find(r=>r[1]=='Accepted'||r[1]=='Monitored');
 L.say('X close '+acc,await p.A(p.R(acc[0],{status:'Closed'}),'person:priya')); L.say(' now',await p.S(acc[0],'status')); await p.b.close();
 p=await L.open('Z','out/grc.html');
 const st2=await p.evaluate(()=>Object.values(window.rowappState().ents).filter(e=>e.kind=='risk').map(e=>[e.id,e.status,e.open_issues]));
 L.say('Z risks',st2);
 const cand=st2.filter(r=>(r[1]=='Mitigated'||r[1]=='Accepted')&&!r[2])[0];
 if(cand){L.say('Z close '+cand[0],await p.A(p.R(cand[0],{status:'Closed'}),'person:priya')); L.say(' now',await p.S(cand[0],'status'));}
 // Z waiver self approval and critical
 L.say('Z waiver EX-04 approve by requester',await p.A(p.R('waiver:EX-04',{status:'Approved',approver:'person:theo'}),'person:theo'));
 L.say('Z waiver EX-04 approve by CRO',await p.A(p.R('waiver:EX-04',{status:'Approved',approver:'person:helena'}),'person:helena'));
 L.say('Z EX-04 status',await p.S('waiver:EX-04','status'));
 // Z test without evidence: any evidence attr?
 await p.b.close();})();
