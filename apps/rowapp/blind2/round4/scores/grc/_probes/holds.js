const L=require('./lib');
(async()=>{
 for(const [app,file,v] of [['W','out/app.html','exceptions'],['X','out/app.html','exceptions'],['Z','out/grc.html','holds']]){
  const p=await L.open(app,file);
  await p.evaluate(v=>{const b=document.querySelector(`nav button[data-v=${v}]`);if(b)b.click()},v);
  const t=await p.locator('main').innerText();
  const codes={};(t.match(/HOLD-[A-Z-]+/g)||[]).forEach(c=>codes[c]=(codes[c]||0)+1);
  L.say(app,codes); L.say('  nav',await p.evaluate(()=>[...document.querySelectorAll('nav button')].map(b=>b.dataset.v)));
  await p.b.close();}
})();
