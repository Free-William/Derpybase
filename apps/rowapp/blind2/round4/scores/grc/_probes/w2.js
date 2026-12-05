const L=require('./lib');
(async()=>{
 const p=await L.open('W','out/app.html');
 L.say('W T1 state',await p.evaluate(()=>{const S=window.grc.state();const c=id=>S.ents['control:'+id]||{};return {ac01:c('AC-01').frequency,ac02n:Object.keys(S.ents).filter(k=>/^control:AC-02/.test(k)).length,bc01:c('BC-01').last_tested,vm02:c('VM-02').frequency,fn02:c('FN-02').status,ac03:!!S.ents['control:AC-03'],bc02:!!S.ents['control:BC-02'],vm01:!!S.ents['control:VM-01'],owner02:c('AC-02').owner}}));
 await p.evaluate(()=>window.grc.open('control:FN-02')); await p.waitForTimeout(200);
 L.say('FN-02 plan test button',await p.locator('[data-a=plantest]').count());
 await p.evaluate(()=>window.grc.open('control:BC-01')); await p.waitForTimeout(200);
 L.say('BC-01 plan test button',await p.locator('[data-a=plantest]').count());
 // T3 boundary with real calendar: issue due 2026-12-04 (real yesterday) as priya
 L.say('create issue due real-yesterday',await p.A(p.R('issue:I-950',{kind:'issue',name:'late',owner:'person:priya',due:'2026-12-04',status:'Open',severity:'Low',opened:'2026-11-01'}),'person:priya'));
 L.say('late flag (due 12-04, app today 12-04)',await p.S('issue:I-950','late'));
 await p.b.close();
 const q=await L.open('X','out/app.html');
 L.say('X today',await q.evaluate(()=>document.querySelector('main').innerText.match(/today 2026-\d\d-\d\d/)[0]));
 L.say('X issue due real-yesterday 12-04',await q.A(q.R('issue:p950',{kind:'issue',name:'late',owner:'person:priya',due:'2026-12-04',status:'Open',severity:'Low',raised_on:'2026-11-01'}),'person:priya'));
 L.say('X overdue flag',await q.S('issue:p950','overdue'));
 await q.b.close();})();
