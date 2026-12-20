const {chromium}=require('playwright'),assert=require('node:assert/strict'),fs=require('node:fs')
;(async()=>{
 const b=await chromium.launch({args:['--enable-unsafe-swiftshader']})
 try{
 const page=await b.newPage({reducedMotion:'reduce'}),errors=[]
 page.on('pageerror',e=>errors.push(String(e)))
 for(const id of ['V01','V03','V06','best']){
 await page.goto('file://'+__dirname+'/'+id+'/index.html')
 console.log(id,await page.evaluate(fs.readFileSync(__dirname+'/verify.js','utf8')))
 await page.click('#lens summary',{timeout:2500})
 await page.waitForFunction(()=>document.querySelector('#units').textContent.includes('262,144'),null,{timeout:3000})
 await page.click('#look')
 assert(await page.evaluate(()=>{
  compareShares()
  const gl=surface.getContext('webgl2'),pixels=new Uint8Array(1440*480*4)
  gl.readPixels(0,0,1440,480,gl.RGBA,gl.UNSIGNED_BYTE,pixels)
  return gl.getError()===0 && pixels.some(v=>v>0) && [1,2].every(i=>Math.abs([...document.querySelectorAll('#shares tbody tr')].reduce((n,r)=>n+parseFloat(r.cells[i].textContent),0)-100)<.1)
 }))
 }
 assert.deepEqual(errors,[])
 }finally{await b.close()}
})()
