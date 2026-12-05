const L=require('./lib');
(async()=>{
 for(const [app,file,ctl,me,o1,o2] of [['W','out/app.html','control:C03','person:owen','person:grace','person:felix'],['X','out/app.html','control:c03','person:omar','person:mei','person:bruno'],['Z','out/grc.html','control:C-03','person:priya','person:maya','person:rafael']]){
  const p=await L.open(app,file);
  const r=await p.evaluate(([ctl,me,o1,o2])=>{const B=window.bastion||window.grc;const st=()=>(window.rowappState?window.rowappState():window.grc.state());
   B.setMe(me);const a=B.core.commit([{entity:ctl,attr:'owner',value:o1}],{source:me,origin:'supplied',me,label:'hand'});
   const b=B.core.commit([{entity:ctl,attr:'owner',value:o2}],{source:'import:HR feed',origin:'observed',me,label:'feed'});
   // second: same-batch disagreement from two sources
   B.setMe(me);return {afterHand:o1,afterFeed:st().ents[ctl].owner,feedHeld:b.held.map(h=>h.code+' '+h.why),feedAdmitted:b.admitted}},[ctl,me,o1,o2]);
  L.say(app,r); await p.b.close();}
})();
