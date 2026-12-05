const { chromium } = require('playwright');
(async()=>{
 const b=await chromium.launch();
 for(const [app,file,ctl,newOwner,me] of [['W','out/app.html','control:C02','person:grace','person:owen'],['X','out/app.html','control:c02','person:greta','person:omar'],['Z','out/grc.html','control:C-02','person:maya','person:priya']]){
  const p=await (await b.newContext()).newPage(); p.on('dialog',d=>d.accept());
  await p.goto(`file:///home/user/score4/grc/${app}/app/${file}`);
  const r=await p.evaluate(async([ctl,newOwner,me])=>{
    const S0=window.rowappState?window.rowappState():window.grc.state();
    const B=window.bastion||window.grc; B.setMe(me);
    const old=S0.ents[ctl].owner;
    const res=B.act([{entity:ctl,attr:'owner',value:newOwner}],'probe owner');
    const S1=(window.rowappState?window.rowappState():window.grc.state());
    const info={old,now:S1.ents[ctl].owner,refused:res.refused,held:res.held.map(h=>h.why),today:(typeof DATA!=='undefined')?DATA.today:null,real:new Date().toISOString()};
    return info},[ctl,newOwner,me]);
  console.log(app,JSON.stringify(r));
  // as-of via core
  const rows=await p.evaluate(()=>{const core=(window.bastion||window.grc).core;const out={};for(const d of ['2026-12-03','2026-12-04','2026-12-05','2026-12-06']){out[d]=null}return typeof asofRows==='function'?Object.fromEntries(Object.keys(out).map(d=>[d,asofRows(d).find(r=>/c.?02/i.test(r.id)).owner])):(window.bastion&&window.bastion.controlRows?Object.fromEntries(Object.keys(out).map(d=>[d,window.bastion.controlRows(d).find(r=>/c02/i.test(r.id)).owner])):'n/a')});
  console.log(app,'asof owner by date',JSON.stringify(rows));
 }
 await b.close();})();
