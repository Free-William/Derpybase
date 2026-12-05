const {chromium}=require('playwright');const assert=require('assert');
const URL='file://'+__dirname+'/index.html';
let n=0;const ok=m=>console.log('ok '+(++n)+' '+m);
(async()=>{
const b=await chromium.launch();const p=await b.newPage();const errs=[];p.on('pageerror',e=>errs.push(e.message));
await p.goto(URL);
// seeded: lists render, invalid seed values held not stored
assert(await p.locator('#list tr.row').count()>=5);ok('incident list renders');
const st=await p.evaluate(()=>{const s=SD.state;return{
 badStatus:s.facts['incident|INC0010004|category'],badPrio:s.facts['incident|INC0010005|priority'],badRisk:s.facts['change|CHG0000103|risk'],
 badLoc:s.facts['ci|CI-0104|location'],badId:Object.keys(s.records).filter(k=>k.includes('INC00100|')),
 holds:Object.values(s.holds).map(h=>({kind:h.kind,field:h.field,value:h.value,reason:h.reason,src:h.source}))}});
assert(!st.badStatus&&!st.badPrio&&!st.badRisk&&!st.badLoc&&st.badId.length===0);
for(const v of ['Hardwre','P0','Severe','LDN1','Decommissioned','Pending Vendor'])assert(st.holds.some(h=>h.kind==='invalid'&&h.value===v&&h.reason&&h.src.name),v);
assert(st.holds.some(h=>h.kind==='invalid'&&h.reason.includes('declared code')));ok('invalid seeded values held with reasons, not stored');
// seeded conflict held, original stays
const c=await p.evaluate(()=>({v:SD.state.facts['incident|INC0010003|priority'].value,h:Object.values(SD.state.holds).filter(h=>h.kind==='conflict'&&h.id==='INC0010003')}));
assert.equal(c.v,'P3');assert(c.h.length===1&&c.h[0].value==='P2');ok('seeded conflict held; last arrival did not win');
// provenance shown in UI
await p.click('tr[data-id=INC0010001]');
const row=p.locator('tr[data-field-row=priority]');assert((await row.locator('.src').nth(0).innerText()).includes('Marisol Quenby'));
assert(/\d{4}-\d\d-\d\d \d\d:\d\d:\d\d/.test(await row.locator('.src').nth(1).innerText()));ok('source and learned time visible per value');
// UI edit by different person -> held
await p.selectOption('#user','Taddeo Orvik');await p.selectOption('#f-priority','P1');await p.click('#saveBtn');
assert((await p.locator('#msg').innerText()).includes('held-conflict'));
assert.equal(await p.locator('#f-priority').inputValue(),'P2');ok('edit by other person held, value unchanged');
// same person edit updates
await p.selectOption('#user','Marisol Quenby');await p.selectOption('#f-priority','P3');await p.click('#saveBtn');
assert.equal(await p.locator('#f-priority').inputValue(),'P3');ok('same-source update applies');
// held page + resolve
await p.click('[data-act=nav][data-view=held]');const cnt0=+(await p.locator('#heldCount').innerText());
assert(cnt0>=8);
const hrow=p.locator('#heldTable tr',{hasText:'INC0010003'}).filter({hasText:'conflict'}).first();
await hrow.locator('[data-action=accept]').click();
const v=await p.evaluate(()=>{const f=SD.state.facts['incident|INC0010003|priority'];return{v:f.value,by:f.history.at(-1).resolvedBy,src:f.history.at(-1).source.name}});
assert.equal(v.v,'P2');assert.equal(v.by,'Marisol Quenby');assert(v.src.includes('Legacy'));ok('conflict resolved by person, provenance kept');
// invalid hold manual: invalid fix rejected, valid accepted
const inv=p.locator('#heldTable tr',{hasText:'Hardwre'});const hid=await inv.getAttribute('data-hid');
await p.fill('#man-'+hid,'Gadgets');await p.click(`[data-act=resolve][data-hid=${hid}][data-action=manual]`);
assert(await p.evaluate(()=>!SD.state.facts['incident|INC0010004|category']));
await p.fill('#man-'+hid,'Hardware');await p.click(`[data-act=resolve][data-hid=${hid}][data-action=manual]`);
assert.equal(await p.evaluate(()=>SD.state.facts['incident|INC0010004|category'].value),'Hardware');ok('invalid correction validated before store');
// import via UI
await p.click('[data-act=nav][data-view=import]');await p.click('#impGo');
const m=await p.locator('#msg').innerText();assert(m.includes('held-invalid')&&m.includes('held-conflict')&&m.includes('stored'));
assert.equal(await p.evaluate(()=>SD.state.facts['incident|INC0010002|priority'].value),'P3');ok('import: conflict and bad value held, new values stored');
// sign-off: change after approval visible beside signed value
await p.click('[data-act=nav][data-view=change]');await p.click('tr[data-id=CHG0000102]');
const r=p.locator('.signoff tr[data-changed=risk]');
assert.equal((await r.locator('.signed').innerText()),'Low');assert.equal((await r.locator('.now').innerText()),'High');
assert((await r.innerText()).includes('Taddeo Orvik'));ok('post-signoff change shown beside signed value');
// as-of
const t1=await p.evaluate(()=>SD.log.find(e=>e.k==='signoff').t);
await p.evaluate(t=>{const d=new Date(t),q=n=>String(n).padStart(2,'0');document.getElementById('asof').value=d.getFullYear()+'-'+q(d.getMonth()+1)+'-'+q(d.getDate())+'T'+q(d.getHours())+':'+q(d.getMinutes())+':'+q(d.getSeconds())},t1);
await p.click('#asofGo');assert(await p.locator('#asofBanner').count()===1);
assert.equal(await p.locator('tr[data-field-row=risk] .val').innerText(),'Low');
assert.equal(await p.locator('#saveBtn').count(),0);ok('as-of view shows earlier value, read-only');
await p.click('[data-act=nav][data-view=held]');
const earlier=await p.locator('#heldTable tr[data-hid]').count();assert(earlier<cnt0+1);
await p.click('#asofNow');await p.click('[data-act=nav][data-view=change]');await p.click('tr[data-id=CHG0000102]');
assert.equal(await p.locator('tr[data-field-row=risk] select').inputValue(),'High');ok('back to now');
// provenance on every stored value
assert(await p.evaluate(()=>Object.values(SD.state.facts).every(f=>f.sources.length&&f.sources.every(s=>s.source.kind&&s.source.name&&s.at))));ok('every value has source and time');
// reload persistence
await p.reload();assert(await p.evaluate(()=>SD.log.length>50));ok('log persists across reload');
assert.deepEqual(errs,[]);await b.close();console.log('ALL PASSED ('+n+')');
})().catch(e=>{console.error('FAIL',e);process.exit(1)});
