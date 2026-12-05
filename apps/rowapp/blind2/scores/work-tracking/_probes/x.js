const {chromium}=require('playwright');
(async()=>{
 const b=await chromium.launch();const p=await b.newPage({viewport:{width:1440,height:950}});
 const errs=[];p.on('pageerror',e=>errs.push(e.message));
 await p.goto('file:///home/user/score/work-tracking/X/out/app.html');
 const C=(rows,opt)=>p.evaluate(([r,o])=>{const x=window.trackline.core.commit(r,o);return {held:x.held.map(h=>h.code+': '+h.reason),refused:x.refused.length}},[rows,opt]);
 const st=(id,a)=>p.evaluate(([id,a])=>(window.rowappState().ents[id]||{})[a],[id,a]);
 const out={};
 out.people=await p.evaluate(()=>[...document.querySelectorAll('#me option')].map(o=>o.value+':'+o.textContent));
 const issues=await p.evaluate(()=>Object.entries(window.rowappState().ents).filter(([k,e])=>k.startsWith('issue:')).map(([k,e])=>[k,e.status,e.issue_type,e.sprint,e.assignee]).slice(0,40));
 out.issues=issues;
 console.log(JSON.stringify(out));
 // D1: To Do -> Done direct
 const todo=issues.find(i=>i[1]==='To Do');
 console.log('todo',todo);
 console.log('D1 gate', JSON.stringify(await C([{entity:todo[0],attr:'status',value:'Done'}],{source:'Rosa (web)',me:'person:rosa'})), await st(todo[0],'status'));
 // UI buttons offered for that todo
 await p.click('nav button[data-v=backlog]');await p.click('[data-rv=all]');await p.click(`#itable tr[data-i="${todo[0]}"]`);await p.waitForSelector('#ws.open');
 console.log('buttons', await p.locator('[data-move]').evaluateAll(e=>e.map(x=>x.dataset.move)));
 console.log('fields', await p.locator('#ws input,#ws select,#ws textarea').evaluateAll(e=>e.map(x=>x.id)));
 // status via f_ field? 
 // D3: viewer role? every person
 // D6 blank name create
 await p.click('[data-a=close]');
 await p.click('nav button[data-v=backlog]');
 await p.fill('#n_name','');await p.click('#create');
 console.log('blank create', await p.evaluate(()=>document.body.innerText.match(/.{0,60}(required|blank|summary).{0,60}/i)?.[0]), await p.evaluate(()=>Object.keys(window.rowappState().ents).filter(k=>k.startsWith('issue:')).length));
 // closed sprint add
 const sprints=await p.evaluate(()=>Object.entries(window.rowappState().ents).filter(([k])=>k.startsWith('sprint:')).map(([k,e])=>[k,e.name,e.status]));
 console.log(sprints);
 const closed=sprints.find(s=>s[2]==='Closed');
 console.log('closed sprint opts', await p.locator('#n_sprint option').allTextContents());
 if(closed) console.log('add to closed', JSON.stringify(await C([{entity:todo[0],attr:'sprint',value:closed[0]}],{source:'Rosa (web)',me:'person:rosa'})), await st(todo[0],'sprint'));
 // Done->To Do, Done direct etc
 const inprog=issues.find(i=>i[1]==='In Progress');
 console.log('InProg->Done', JSON.stringify(await C([{entity:inprog[0],attr:'status',value:'Done'}],{source:'Rosa (web)',me:'person:rosa'})));
 // sprint start without name/dates
 console.log('new sprint no dates', JSON.stringify(await C([{entity:'sprint:zz',attr:'kind',value:'sprint'},{entity:'sprint:zz',attr:'status',value:'Planned'}],{source:'Rosa (web)',me:'person:rosa'})));
 console.log('start it', JSON.stringify(await C([{entity:'sprint:zz',attr:'status',value:'Active'}],{source:'Rosa (web)',me:'person:rosa'})));
 // epic with open children
 const epic=await p.evaluate(()=>Object.entries(window.rowappState().ents).filter(([k,e])=>e.issue_type==='Epic').map(([k,e])=>[k,e.status,e.children_open]));
 console.log('epics',epic);
 // permissions: engineer editing sprint start / rules
 console.log('priority by engineer', JSON.stringify(await C([{entity:todo[0],attr:'priority',value:'Low'}],{source:'Mei (web)',me:'person:mei'})));
 console.log('screens', await p.locator('nav button').allTextContents());
 console.log(errs);
 await b.close();
})();
