// Run on a leased GPU with a hardware-accelerated desktop Chromium.
const {chromium}=require('playwright')
const path=require('node:path')
const fs=require('node:fs')
;(async()=>{
 const output=process.argv[2]
 if(!output)throw Error('Pass a local capture directory')
 const browser=await chromium.launch({headless:false})
 try{
  const page=await browser.newPage({viewport:{width:1440,height:960}})
  await page.goto(require('node:url').pathToFileURL(path.join(__dirname,'index.html')).href)
  const renderer=await page.evaluate(()=>{
   const gl=document.querySelector('canvas').getContext('webgl2')
   const info=gl?.getExtension('WEBGL_debug_renderer_info')
   return info?gl.getParameter(info.UNMASKED_RENDERER_WEBGL):''
  })
  if(!renderer||/swiftshader|llvmpipe|software|basic render|warp|softpipe/i.test(renderer))
   throw Error('Hardware renderer not confirmed: '+renderer)
  fs.mkdirSync(output,{recursive:true})
  for(const look of ['observatory','gazette']){
   await page.waitForTimeout(800)
   await page.screenshot({path:path.join(output,look+'.png'),fullPage:true})
   await page.click('#look')
  }
  fs.writeFileSync(path.join(output,'renderer.json'),JSON.stringify({renderer,when:new Date().toISOString(),browser:browser.version()}))
  console.log(renderer)
 }finally{await browser.close()}
})()
