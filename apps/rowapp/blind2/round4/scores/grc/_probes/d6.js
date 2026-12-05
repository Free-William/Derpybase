const L=require('./lib');
(async()=>{
 for(const [app,file,exc,me,newexp,ctl,risk] of [['W','out/app.html',null,'person:owen','2029-01-01'],['X','out/app.html',null,'person:omar','2029-01-01'],['Z','out/grc.html','waiver:EX-01','person:priya','2029-01-01','control:C-01']]){
  const p=await L.open(app,file);
  const exs=await p.evaluate(()=>Object.values((window.rowappState?window.rowappState():window.grc.state()).ents).filter(e=>e.kind=='exception'||e.kind=='waiver').map(e=>[e.id,e.status,e.expiry||e.expires]));
  L.say(app+' exceptions',exs);
  const ap=exs.find(x=>x[1]=='Approved');
  if(ap){const attr=ap[0].startsWith('waiver')?'expires':'expiry'; L.say(app+' extend approved '+ap[0],await p.A(p.R(ap[0],{[attr]:'2029-01-01'}),me));L.say(' now',await p.S(ap[0],attr));}
  await p.b.close();}
})();
