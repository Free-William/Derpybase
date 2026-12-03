const {chromium}=require('playwright');
(async()=>{
  const b=await chromium.launch();const p=await b.newPage({viewport:{width:1400,height:900}});
  const errs=[];p.on('console',m=>{if(m.type()==='error'||m.type()==='warning')errs.push(m.type()+': '+m.text())});p.on('pageerror',e=>errs.push('pageerror: '+e.message));
  p.on('dialog',d=>d.accept('My saved filter'));
  const url='file://'+__dirname+'/index.html';
  await p.goto(url);
  const ok=(c,m)=>{console.log((c?'PASS ':'FAIL ')+m);if(!c)process.exitCode=1};
  // board
  ok(await p.locator('.card').count()>5,'board has cards: '+await p.locator('.card').count());
  await p.screenshot({path:'shot-board.png'});
  // drag card from To Do to Done
  const todoCard=p.locator('.col-b[data-status="To Do"] .card').first();const k=await todoCard.getAttribute('data-key');
  await todoCard.dragTo(p.locator('.col-b[data-status="Done"]'));
  ok(await p.evaluate(k=>__app.S.issues.find(i=>i.key===k).status,k)==='Done','drag '+k+' to Done');
  await p.keyboard.press('Control+z');
  ok(await p.evaluate(k=>__app.S.issues.find(i=>i.key===k).status,k)==='To Do','undo restores');
  // open issue modal
  await p.locator('.card').first().click();
  ok(await p.locator('.modal .sumedit').isVisible(),'issue modal opens');
  await p.fill('#cmtInput','Test comment from playwright WEB-3');await p.click('[data-act="add-comment"]');
  ok(await p.locator('.cmt-body:has-text("Test comment from playwright")').count()===1,'comment added');
  await p.selectOption('.modal [data-field="priority"]','Highest');
  await p.locator('#labelInput').fill('urgent');await p.locator('#labelInput').press('Enter');
  ok(await p.locator('.modal .chip:has-text("urgent")').count()>=1,'label added');
  await p.click('[data-act="edit-summary"]');await p.keyboard.press('Control+a');await p.keyboard.type('Renamed summary');await p.keyboard.press('Enter');
  ok(await p.locator('.sumedit:has-text("Renamed summary")').count()===1,'summary edited');
  await p.click('[data-act="add-subtask"]');await p.fill('#subInput','A subtask');await p.press('#subInput','Enter');
  ok(await p.locator('.subrow:has-text("A subtask")').count()===1,'subtask created');
  await p.click('[data-act="add-link"]');await p.fill('#linkKey','WEB-10');await p.click('[data-act="save-link"]');
  ok(await p.locator('.subrow:has-text("WEB-10")').count()>=1,'link added');
  await p.click('[data-act="tab"][data-id="history"]');ok(await p.locator('.hist').count()>3,'history shown');
  await p.screenshot({path:'shot-issue.png'});
  await p.keyboard.press('Escape');ok(await p.locator('.modal').count()===0,'esc closes');
  // create issue
  await p.keyboard.press('c');await p.fill('#createForm [name=summary]','Brand new bug');await p.selectOption('#createForm [name=type]','Bug');
  await p.click('[data-act="submit-create"]');
  ok(await p.evaluate(()=>__app.S.issues.some(i=>i.summary==='Brand new bug')),'issue created');
  // backlog
  await p.goto(url+'#/WEB/backlog');await p.waitForTimeout(100);
  ok(await p.locator('.sprint').count()>=3,'backlog sections: '+await p.locator('.sprint').count());
  const blRow=p.locator('.sprint-list[data-sprint=""] .bl-row').first();const bk=await blRow.getAttribute('data-key');
  const futureId=await p.evaluate(()=>__app.S.sprints.find(s=>s.project==='WEB'&&s.state==='future').id);
  await blRow.dragTo(p.locator(`.sprint-list[data-sprint="${futureId}"]`));
  ok(await p.evaluate(([k,s])=>__app.S.issues.find(i=>i.key===k).sprint===s,[bk,futureId]),'drag backlog->sprint');
  // inline create
  await p.locator('[data-act="inline-create"]').last().click();await p.keyboard.type('bug: inline created');await p.keyboard.press('Enter');
  ok(await p.evaluate(()=>__app.S.issues.some(i=>i.summary==='inline created'&&i.type==='Bug')),'inline create');
  await p.screenshot({path:'shot-backlog.png',fullPage:true});
  // complete sprint
  await p.locator('[data-act="complete-sprint"]').first().click();await p.click('[data-act="confirm-complete"]');
  ok(await p.evaluate(()=>__app.S.sprints.filter(s=>s.project==='WEB'&&s.state==='closed').length)===4,'sprint completed');
  await p.goto(url+'#/WEB/backlog');
  await p.locator('[data-act="start-sprint"]').first().click();await p.click('[data-act="confirm-start"]');
  ok(await p.evaluate(()=>__app.S.sprints.some(s=>s.project==='WEB'&&s.state==='active')),'sprint started');
  // JQL
  const tests=[['project = WEB AND type = Bug AND status != Done',x=>x>0],['assignee = currentUser() ORDER BY priority DESC',x=>x>0],['labels in (a11y, security)',x=>x>0],['sprint in openSprints() AND assignee IS EMPTY',x=>x>=0],['created >= -7d',x=>x>=1],['priority >= High AND NOT status = Done',x=>x>0],['(type = Story OR type = Task) AND points > 3',x=>x>0],['text ~ "checkout"',x=>x>0],['assignee = "Maya Chen"',x=>x>0]];
  for(const [q,f] of tests){const n=await p.evaluate(q=>__app.runJQL(q).length,q);ok(f(n),'JQL "'+q+'" -> '+n)}
  const err=await p.evaluate(()=>{try{__app.parseJQL('status = ');return null}catch(e){return e.message}});ok(!!err,'JQL error: '+err);
  await p.goto(url+'#/issues?jql='+encodeURIComponent('project = WEB AND status != Done'));
  ok(await p.locator('table.grid tbody tr').count()>5,'issues table rows '+await p.locator('table.grid tbody tr').count());
  await p.locator('[data-sel]').nth(0).check();await p.locator('[data-sel]').nth(1).check();
  await p.selectOption('[data-bulk="assignee"]','u2');
  ok(await p.evaluate(()=>__app.S.issues.filter(i=>i.assignee==='u2').length)>2,'bulk assign');
  await p.fill('#jqlInput','status = = foo');await p.click('#jqlForm button.primary');await p.waitForSelector('.jql-err',{timeout:2000}).catch(()=>{});
  ok(await p.locator('.jql-err').count()===1,'jql error shown');
  await p.fill('#jqlInput','type = Bug');await p.click('#jqlForm button.primary');
  await p.click('[data-act="save-filter"]');ok(await p.evaluate(()=>__app.S.filters.some(f=>f.name==='My saved filter')),'filter saved');
  await p.screenshot({path:'shot-issues.png'});
  // quick search key
  await p.fill('#qsearch','MOB-5');await p.press('#qsearch','Enter');ok(await p.locator('.modal').count()===1,'quick search opens key');
  await p.keyboard.press('Escape');
  // reports, roadmap, home, settings
  for(const h of ['#/WEB/reports','#/MOB/reports','#/WEB/roadmap','#/home','#/WEB/settings','#/MOB/board','#/MOB/backlog']){await p.goto(url+h);await p.waitForTimeout(80);ok((await p.locator('#main').innerText()).length>50,'view '+h);await p.screenshot({path:'shot-'+h.replace(/[#\/]/g,'_')+'.png',fullPage:true})}
  // roadmap drag
  await p.goto(url+'#/WEB/roadmap');const bar=p.locator('.rm-bar').first();const ek=await bar.getAttribute('data-epic');const before=await p.evaluate(k=>__app.S.issues.find(i=>i.key===k).due,ek);
  const bb=await bar.boundingBox();await p.mouse.move(bb.x+bb.width/2,bb.y+10);await p.mouse.down();await p.mouse.move(bb.x+bb.width/2+70,bb.y+10,{steps:5});await p.mouse.up();
  const after=await p.evaluate(k=>__app.S.issues.find(i=>i.key===k).due,ek);ok(Math.round((after-before)/864e5)===10,'roadmap drag shifts 10 days: '+Math.round((after-before)/864e5));
  // board swimlanes
  await p.goto(url+'#/WEB/board');await p.selectOption('[data-act="swimlane"]','assignee');ok(await p.locator('.lane-h').count()>1,'swimlanes by assignee');
  await p.click('[data-act="bf-mine"]');
  // persistence
  await p.reload();ok(await p.evaluate(()=>__app.S.issues.some(i=>i.summary==='Brand new bug')),'persisted after reload');
  // deep link
  await p.goto(url+'#/browse/WEB-7');await p.waitForTimeout(100);ok(await p.locator('.modal').count()===1,'deep link opens issue');
  await p.keyboard.press('Escape');await p.keyboard.press('?');ok(await p.locator('.helpgrid').count()===1,'help modal');
  console.log('ERRORS:',errs.length?errs.join('\n'):'none');
  await b.close();
})();
