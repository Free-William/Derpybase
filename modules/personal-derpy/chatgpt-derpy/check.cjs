const {chromium}=require('playwright'),assert=require('node:assert/strict')
;(async()=>{
 const browser=await chromium.launch({headless:!process.env.HARDWARE})
 try{
 const page=await browser.newPage(), errors=[]
 page.on('pageerror',e=>{errors.push(e);console.error(e)})
 page.setDefaultTimeout(30000)
 const click=s=>page.click(s),tab=i=>click('nav [data-tab="'+i+'"]')
 await page.goto(require('url').pathToFileURL(__dirname+'/index.html').href)
 const renderer=await page.evaluate(()=>{
  const gl=document.querySelector('canvas').getContext('webgl2')
  const ext=gl?.getExtension('WEBGL_debug_renderer_info')
  return ext?gl.getParameter(ext.UNMASKED_RENDERER_WEBGL):'unverified'
 })
 console.log(renderer,await page.textContent('#mode'))
 if(process.env.HARDWARE)assert(!/unverified|swiftshader|llvmpipe|software|warp|basic render/i.test(renderer),'Hardware GPU required')
 if(await page.locator('#motion').count()){
  await click('#motion');assert.match(await page.textContent('#mode'),/Still/)
  await click('#motion');assert.match(await page.textContent('#mode'),/Flowing/)
 }
 if(process.env.CAPTURE)await page.screenshot({path:'signal.png'})
 await page.fill('#chat input','One <two>')
 await click('#look')
 assert.equal(await page.inputValue('#chat input'),'One <two>')
 if(process.env.CAPTURE)await page.screenshot({path:'paper.png'})
 await page.selectOption('#to','1');await click('#chat button')
 assert.match(await page.textContent('.chat'),/One <two>/)
 await page.selectOption('#to','2');assert.doesNotMatch(await page.textContent('.chat'),/One <two>/)
 await tab(3);assert.equal(await page.locator('[data-pin]').count(),27)
 await click('[data-pin="2"]');await page.fill('#person input','Test');await click('#person button')
 await tab(1);await page.fill('#task input','Check totals');await page.selectOption('#task select','4');await click('#task button')
 await page.selectOption('[data-owner="0"]','1');await page.selectOption('[data-state="0"]','Done')
 await click('#audio');await page.reload();assert.equal(await page.textContent('#audio'),'Sound on');assert.equal(await page.textContent('nav a'),'Handover ↗')
 await tab(1);assert.equal(await page.inputValue('[data-state="0"]'),'Done')
 await tab(2);assert.match(await page.textContent('main'),/Test · Queued → ChatGPT/)
 const down=page.waitForEvent('download');await click('#csv');assert.equal((await down).suggestedFilename(),'relay.csv')
 await page.setViewportSize({width:360,height:740})
 for(const forcedColors of ['none','active']){
 await page.emulateMedia({forcedColors,reducedMotion:'reduce'})
 for(let i=0;i<4;i++){await tab(i);assert(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth),'overflow '+i)}}
 assert.deepEqual(errors,[]);console.log('passed')
 }finally{await browser.close()}
})()
