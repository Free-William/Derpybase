const assert=require('assert');const {run}=require('./h');
run('T5',async p=>{
 // existing live data with old single-level values (schema 4)
 await p.evaluate(()=>{const d=JSON.parse(JSON.stringify(DB));d.schema=4;const base=d.inc[0];
  const add=(id,cat,state)=>d.inc.push(Object.assign({},base,{id,short:'Old '+cat,cat,state,subcat:undefined,legacyCat:undefined}));
  d.inc.forEach(i=>{delete i.subcat;delete i.legacyCat;i.cat=i.cat=='Hardware'?'Hardware':i.cat});
  d.inc.forEach(i=>{i.cat={Network:'Network',Hardware:'Hardware',Software:'Software',Access:'Access',Email:'Email',Database:'Database'}[i.cat]||i.cat});
  add('INC0000901','Password Reset','Closed');add('INC0000902','PC Hardware','Closed');add('INC0000903','Desktop','In Progress');add('INC0000904','Laptop Broken','New');
  d.inc.forEach(i=>{if(i.subcat===undefined)delete i.subcat});
  DB=migrate(d);save();go('dash');});
 const v=await p.evaluate(()=>Object.fromEntries(DB.inc.map(i=>[i.id,[i.cat,i.subcat,i.legacyCat]])));
 assert.deepEqual(v.INC0000901,['Access','Password','Password Reset']);assert.deepEqual(v.INC0000902,['Hardware','Desktop','PC Hardware']);
 assert.deepEqual(v.INC0000903,['Hardware','Desktop','Desktop']);assert.deepEqual(v.INC0000904,['Hardware','Laptop','Laptop Broken']);
 assert.ok(Object.values(v).every(x=>x[1]&&x[1]!='Unmapped legacy value'),'all current values mapped');
 await p.evaluate(()=>go('inc','INC0000902'));assert.equal(await p.inputValue('#f-cat'),'Hardware');assert.equal(await p.inputValue('#f-subcat'),'Desktop');
 assert.ok((await p.textContent('#legacycat')).includes('PC Hardware'));
 // new incident: dependent list + both required
 await p.click('[data-nav=inc]');await p.click('#newinc');await p.fill('#f-short','New cat test');
 await p.selectOption('#f-cat','Hardware');const opts=await p.locator('#f-subcat option').allTextContents();
 assert.ok(opts.includes('Laptop')&&!opts.includes('Password'));
 await p.click('#save');assert.ok((await p.textContent('#err')).includes('required'));
 await p.selectOption('#f-subcat','Laptop');await p.click('#save');
 // report
 await p.click('[data-nav=rep]');const t=await p.textContent('#bycat');
 assert.ok(!/\(none\)|Unmapped|unknown/i.test(t));
 const hw=await p.textContent('#bycat tr[data-cat=Hardware] td:last-child');
 assert.equal(+hw,await p.evaluate(()=>DB.inc.filter(i=>i.cat=='Hardware').length));
 assert.ok(['Access','Hardware','Network','Software'].every(c=>t.includes(c)));
});
