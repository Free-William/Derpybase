const L=require('./lib');
(async()=>{
 const p=await L.open('Z','out/grc.html');
 await p.A(p.R('control:C-03',{owner:'person:maya'}),'person:priya');
 await p.click('nav button[data-v=controls]');
 for(const d of ['2026-12-04','2026-12-05']){
  await p.fill('#rpt_date',d); await p.click('#rpt_run');
  const row=await p.locator('#rpt tr[data-c="control:C-03"]').innerText();
  L.say('as of '+d,row.replace(/\s+/g,' '));
  const banner=await p.locator('#banner, .banner').first().innerText().catch(()=>'');
 }
 // history on control
 await p.click('nav button[data-v=controls]');
 await p.evaluate(()=>window.bastion.setTime(null));
 const t=await p.evaluate(()=>document.body.innerText.includes('Back to live')||document.body.innerText.includes('read-only'));
 L.say('time-travel flag',t);
 await p.b.close();})();
