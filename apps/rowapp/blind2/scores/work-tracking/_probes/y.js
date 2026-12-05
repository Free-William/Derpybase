const {chromium}=require('playwright');
(async()=>{
 const b=await chromium.launch();const p=await b.newPage({viewport:{width:1400,height:900}});
 p.on('dialog',d=>d.accept());
 await p.goto('file:///home/user/score/work-tracking/Y/index.html');
 const r={};
 // D1: status jump To Do->Done via setField path (select in modal)
 await p.locator('.card').first().click();
 const key=await p.evaluate(()=>openKey);
 const st0=await p.evaluate(k=>__app.S.issues.find(i=>i.key===k).status,key);
 const opts=await p.locator('.modal [data-field="status"] option').allTextContents().catch(()=>null);
 r.d1={key,st0,opts};
 await p.selectOption('.modal [data-field="status"]','Done').catch(e=>r.d1err=e.message);
 r.d1.after=await p.evaluate(k=>__app.S.issues.find(i=>i.key===k).status,key);
 r.d1.res=await p.evaluate(k=>Object.keys(__app.S.issues.find(i=>i.key===k)),key);
 await p.keyboard.press('Escape');
 // D5: parent with open subtask -> Done
 const par=await p.evaluate(()=>{const S=__app.S;const c=S.issues.find(i=>i.parent&&i.status!=='Done');return c.parent});
 await p.evaluate(k=>{const i=__app.S.issues.find(i=>i.key===k);document.querySelector('body')},par);
 await p.goto('file:///home/user/score/work-tracking/Y/index.html#/browse/'+par);await p.waitForTimeout(200);
 await p.selectOption('.modal [data-field="status"]','Done');
 r.d5=await p.evaluate(k=>({st:__app.S.issues.find(i=>i.key===k).status,open:__app.S.issues.filter(i=>i.parent===k&&i.status!=='Done').length}),par);
 r.d5toast=await p.locator('.toast').allTextContents();
 // D3 permissions: switch user
 r.users=await p.evaluate(()=>__app.S.users.map(u=>u.name));
 r.perm=await p.evaluate(()=>/permission|role|admin/i.test(document.body.innerText));
 // D6 blank summary
 await p.keyboard.press('Escape');await p.keyboard.press('c');
 await p.click('[data-act="submit-create"]');
 r.d6blank=await p.evaluate(()=>({n:__app.S.issues.length,toast:[...document.querySelectorAll('.toast')].map(t=>t.textContent),modal:!!document.querySelector('.modal')}));
 // D4 second active sprint
 const sp=await p.evaluate(()=>__app.S.sprints.filter(s=>s.project==='WEB').map(s=>[s.id,s.name,s.state]));
 r.sp=sp;
 await p.goto('file:///home/user/score/work-tracking/Y/index.html#/WEB/backlog');await p.waitForTimeout(200);
 r.dis=await p.evaluate(()=>[...document.querySelectorAll('[data-act=start-sprint]')].map(x=>x.disabled));
 r.sidebar=await p.evaluate(()=>{const sp=__app.S.sprints.find(s=>s.state==='active');return sp&&sp.id});
 // closed sprint add
 r.closed=await p.evaluate(()=>{const S=__app.S;const c=S.sprints.find(s=>s.state==='closed');const i=S.issues.find(i=>i.type==='Task'&&!i.sprint);__app.S.issues;return [c&&c.name,i&&i.key]});
 console.log(JSON.stringify(r,null,1));
 await b.close();
})();
