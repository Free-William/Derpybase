const {chromium}=require('playwright');
const assert=require('node:assert/strict');
const {execFileSync}=require('node:child_process');
const {pathToFileURL}=require('node:url');
const path=require('node:path');
(async()=>{
 const b=await chromium.launch();
 try{
  for(const mode of ['baseline','candidate']){
   const p=await b.newPage({viewport:{width:1280,height:800},reducedMotion:'reduce'});
   const errors=[];
   p.on('pageerror',e=>{errors.push(e);console.error(e)});
   p.setDefaultTimeout(3000);
   const url=pathToFileURL(path.join(__dirname,'fixture.html')).href;
   await p.route(url,r=>r.fulfill({contentType:'text/html',body:execFileSync('python3',[path.join(__dirname,'build.py')])}));
   await p.goto(url+'#'+mode);
   await p.evaluate(()=>{window.scrollCount=0;window.addEventListener("scroll",()=>window.scrollCount++)});
   const order=()=>p.evaluate(()=>state.dash.map(t=>t.id));
   const before=await order();
   assert.equal(await p.evaluate(()=>fields.length),320);
   const at=i=>p.locator('.tile').nth(i);
   const press=async el=>{await el.focus();await p.keyboard.press('Enter')};
   if(mode==='baseline'){
    const a=await at(0).locator('h5').boundingBox(),z=await at(1).boundingBox();
    await p.mouse.move(a.x+18,a.y+10);await p.mouse.down();
    await p.mouse.move(z.x+30,z.y+30);
    assert.equal(await at(1).getAttribute('data-ti'),'0');
    assert.deepEqual(await order(),before);
    await p.keyboard.press('Escape');await p.mouse.up();
    await press(at(0).locator(".dmv-grip"));
    await p.keyboard.press("ArrowRight");
    assert.deepEqual(await order(),[12,159,172,319]);
    await p.keyboard.press("Escape");
    assert.equal(await at(0).getAttribute('data-ti'),'0');
   }else{
    await press(at(0).locator('.hop'));
    assert.equal(await p.evaluate(()=>document.activeElement.closest('article').dataset.ti),'3');
    await p.keyboard.press('Enter');
    assert.equal(await p.evaluate(()=>document.activeElement.closest('article').dataset.ti),'0');
    await at(3).locator('.fm-lockbtn').click();
    const locks=()=>p.evaluate(()=>FORMS.hold.keys());
    const prior=await locks();assert.equal(prior.length,1);
    await p.click('#filter');assert.equal(await p.locator('article:visible').count(),3);
    assert.equal(await at(3).isVisible(),false);
    await at(0).locator('.hop').click();assert.equal(await p.innerText('#notice'),'No visible counterpart');
    await p.click('#filter');assert.equal(await p.locator('article:visible').count(),4);
    assert.deepEqual(await locks(),prior);
    assert(await at(2).locator('.try').isDisabled());
    await press(at(0).locator('.try'));
    const x=await p.locator('#plan .moving').boundingBox(),y=await p.locator('#plan div').first().boundingBox();
    assert(x.x>y.x && x.y===y.y);
    assert.deepEqual(await order(),before);
    await p.keyboard.press('Escape');
    assert(await p.locator('dialog').isHidden());
    assert(await at(0).locator('.try').evaluate(e=>e===document.activeElement));
   }
   assert.deepEqual(await order(),before);
   assert.equal(await p.evaluate(()=>window.scrollY),0);
   assert.equal(await p.evaluate(()=>window.scrollCount),0);
   if(mode==='candidate'){
    await p.keyboard.press('Enter');await p.click('#apply');
    assert.deepEqual(await order(),[12,159,172,319]);
   }
   assert.deepEqual(errors,[]);
   console.log(mode,'passed');await p.close();
  }
 }finally{await b.close()}
})().catch(e=>{console.error(e);process.exitCode=1});
