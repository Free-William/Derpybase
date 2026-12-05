const { chromium } = require('playwright');
(async()=>{
 const b=await chromium.launch(); const c=await b.newContext(); const p=await c.newPage(); p.on('dialog',d=>d.accept());
 const errs=[];p.on('pageerror',e=>errs.push(e.message));
 await p.goto('file:///home/user/score4/grc/V/app/index.html');
 const say=(k,v)=>console.log(k,'=>',typeof v==='string'?v:JSON.stringify(v));
 say('users',await p.evaluate(()=>[...document.querySelectorAll('#user option')].map(o=>o.value)));
 say('tabs',await p.evaluate(()=>[...document.querySelectorAll('nav button')].map(o=>o.textContent)));
 const S=()=>p.evaluate(()=>window.grc.fold());
 // create exception as requester, then edit stage directly through detail form
 await p.selectOption('#user',{index:1});
 const r=await p.evaluate(()=>{const pid=cmdCreate('policy',{title:'P1',owner:'Tomasz Weller (Control Owner)',classification:'Standard'});return [pid, cmdCreate('exception',{title:'t',policy:pid,justification:'j',compensating:'c',expiry:addMonths(todayISO(),3)})]});
 say('create',r);
 const id=r[1];
 await p.click('nav button:has-text("exception")').catch(()=>{});
 const tabs=await p.evaluate(()=>[...document.querySelectorAll('nav button')].map(o=>o.dataset.tab||o.textContent));
 say('tabdata',tabs);
 await p.click('nav button[data-tab="exception"]');
 await p.click(`tr[data-open="${id}"]`);
 await p.selectOption('form.edit[data-field="stage"] select[name=v]','Approved');
 await p.click('form.edit[data-field="stage"] button');
 say('D5/T6 stage after direct field edit as requester',await p.evaluate(i=>fold(LOG).rec.exception[i].f.stage.value,id));
 // test status bypass
 const t=await p.evaluate(()=>{const ctl=Object.entries(fold(LOG).rec.control);return ctl.map(([i,c])=>[i,(c.f.code||{}).value,(c.f.bu||{}).value,(c.f.owner||{}).value]).slice(0,20)});
 say('controls',t);
 await b.close();})();
