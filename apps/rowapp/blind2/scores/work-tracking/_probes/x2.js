const {chromium}=require('playwright');
(async()=>{
 const b=await chromium.launch();const p=await b.newPage();
 await p.goto('file:///home/user/score/work-tracking/X/out/app.html');
 const C=(rows,opt)=>p.evaluate(([r,o])=>{const x=window.trackline.core.commit(r,o);return JSON.stringify({held:x.held.map(h=>h.code+': '+(h.reason||h.message||JSON.stringify(h).slice(0,150))),refused:x.refused.length})},[rows,opt]);
 const st=(id,a)=>p.evaluate(([id,a])=>(window.rowappState().ents[id]||{})[a],[id,a]);
 const o={source:'Rosa (web)',me:'person:rosa'};
 console.log('To Do->Done 131', await C([{entity:'issue:TWR-132',attr:'status',value:'Done',base:'To Do'}],o), await st('issue:TWR-132','status'));
 console.log('In Prog->Done 117', await C([{entity:'issue:TWR-117',attr:'status',value:'Done',base:'In Progress'}],o));
 console.log('engineer Done->To Do approve', await C([{entity:'issue:TWR-130',attr:'status',value:'In Progress',base:'To Do'}],{source:'Lucas (web)',me:'person:lucas'}), await st('issue:TWR-130','status'));
 console.log('epic done 100', await C([{entity:'issue:TWR-100',attr:'status',value:'In Progress',base:'To Do'}],o));
 console.log('add to closed', await C([{entity:'issue:TWR-132',attr:'sprint',value:'sprint:s22',base:'sprint:s24'}],o), await st('issue:TWR-132','sprint'));
 console.log('sprint no dates start', await C([{entity:'sprint:zz',attr:'kind',value:'sprint'},{entity:'sprint:zz',attr:'status',value:'Planned'}],o), await C([{entity:'sprint:zz',attr:'status',value:'Active',base:'Planned'}],o), await st('sprint:zz','status'));
 console.log('s24 start', await C([{entity:'sprint:s24',attr:'status',value:'Active',base:'Planned'}],o), await st('sprint:s24','status'));
 console.log('no-name issue', await C([{entity:'issue:new1',attr:'kind',value:'issue'},{entity:'issue:new1',attr:'issue_type',value:'Bug'}],o), await st('issue:new1','name'));
 console.log('invalid type', await C([{entity:'issue:new2',attr:'kind',value:'issue'},{entity:'issue:new2',attr:'issue_type',value:'Spike'},{entity:'issue:new2',attr:'name',value:'x'}],o));
 await b.close();
})();
