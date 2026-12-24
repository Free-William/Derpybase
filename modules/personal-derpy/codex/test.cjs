const {chromium}=require('playwright'),assert=require('node:assert/strict')
;(async()=>{
 const browser=await chromium.launch({args:['--enable-unsafe-swiftshader']})
 try{
 const p=await browser.newPage({reducedMotion:'reduce'}),errors=[]
 p.on('pageerror',e=>errors.push(String(e)))
 const go=name=>p.getByRole('button',{name,exact:true}).first().click({timeout:3000})
 await p.goto('file://'+__dirname+'/index.html')
 console.log(await p.locator('#mode').textContent(),errors)
 assert.match(await p.locator('#mode').textContent(),/WebGL2/)
 await go('Try Gazette');await go('Sound off');await go('Accept in demo')
 await go('Team');await p.fill('[name=name]','Local Two');await go('Add teammate')
 await p.selectOption('[name=Recipient]','5');await p.fill('[name=note]','<b>test</b>');await go('Save draft')
 assert.match(await p.locator('main').textContent(),/Local Two · <b>test/)
 await p.locator('details summary').click();await p.fill('#reply input','Received');await go('Record reply')
 await p.locator('details summary').click();await p.fill('[name=tokens]','15');await p.fill('[name=budget]','55');await go('Update usage')
 assert.match(await p.locator('main').textContent(),/15 \/ 55/)
 await go('Work');await p.fill('[name=title]','Test task');await p.selectOption('#task select','4');await go('Assign')
 await p.selectOption('#edit4 [name=Stage]','2');await p.locator('#edit4 button').first().click()
 await p.selectOption('#edit1 [name=Stage]','2');await p.locator('#edit1 button').first().click()
 await p.locator('#edit4 [data-do]').click();assert.equal(await p.locator('h1').innerText(),'Test task')
 await go('Request changes');await go('Journal');assert.match(await p.locator('main').textContent(),/Accepted in demo/)
 await go('Studio');assert.match(await p.locator('textarea').inputValue(),/Working · Local Two/)
 await go('+ Grow');assert.equal(await p.locator('article').count(),27)
 await p.fill('[type=search]','Terrain');await go('＋ Pin to home');await p.reload()
 await p.locator('nav a').waitFor({timeout:2000});assert.equal(await p.locator('#sound').textContent(),'Sound on')
 for(const mode of ['active','none']){
 await p.emulateMedia({forcedColors:mode})
 await p.setViewportSize({width:390,height:844})
 for(const t of ['Team','Work','Journal','Studio','Start','+ Grow','Today']){
  await go(t);assert(await p.evaluate(()=>document.documentElement.scrollWidth<=innerWidth),t)
 }
 await go(mode==='active'?'Try Observatory':'Try Gazette')
 }
 await p.addInitScript(()=>HTMLCanvasElement.prototype.getContext=()=>null);await p.reload()
 assert.match(await p.locator('#mode').textContent(),/Text routes/)
 assert.deepEqual(errors,[]);console.log('Home passed')
 }finally{await browser.close()}
})()
