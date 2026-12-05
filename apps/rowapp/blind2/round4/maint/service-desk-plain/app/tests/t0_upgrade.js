// Upgrade path: data written by the Day-1 release (schema 0) must load in the current app with no errors and no data loss.
const assert=require('assert');const {chromium}=require('playwright');const path=require('path');
(async()=>{const b=await chromium.launch();const p=await (await b.newContext()).newPage();const errs=[];p.on('pageerror',e=>errs.push(e.message));p.setDefaultTimeout(5000);
 await p.goto('file://'+path.join(__dirname,'fixtures','day1.html'));
 // use the old app a little: put an incident on hold and back, add a request
 await p.click('[data-nav=inc]');await p.click('#inctable tbody tr');await p.click('[data-to="On Hold"]');await p.click('[data-to="In Progress"]');
 const old=await p.evaluate(()=>JSON.parse(localStorage.getItem('helpline_itsm_v1')));
 await p.goto('file://'+path.join(__dirname,'..','index.html'));
 const d=await p.evaluate(()=>DB);
 assert.equal(d.schema,await p.evaluate(()=>SCHEMA));assert.equal(d.inc.length,old.inc.length);assert.equal(d.req.length,old.req.length);assert.equal(d.chg.length,old.chg.length);assert.equal(d.ci.length,old.ci.length);
 const i=d.inc.find(x=>x.holds.length&&x.holds[0].end);assert.ok(i,'hold period rebuilt from notes');
 assert.ok(d.inc.every(x=>x.subcat&&x.group&&x.legacyCat));
 for(const v of ['dash','inc','req','chg','kb','ci','rep','adm']){await p.evaluate(v=>go(v),v);}
 for(const r of ['cat','sla','down','res','rc','ccr'])await p.evaluate(r=>go('rep',r),r);
 await p.evaluate(id=>go('inc',id),d.inc[0].id);await p.evaluate(id=>go('chg',id),d.chg[0].id);await p.evaluate(id=>go('req',id),d.req[0].id);await p.evaluate(n=>go('ci',n),d.ci[0].name);
 assert.deepEqual(errs,[]);await b.close();console.log('T0 upgrade PASSED');
})().catch(e=>{console.error('T0 upgrade FAIL',e);process.exit(1)});
