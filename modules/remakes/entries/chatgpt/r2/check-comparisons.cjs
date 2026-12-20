const {chromium}=require('playwright-core')
const {pathToFileURL}=require('node:url')
const assert=require('node:assert/strict')
;(async()=>{
 const browser=await chromium.launch({executablePath:process.env.CHROME,args:['--use-gl=angle','--use-angle=swiftshader']})
 try{
  const p=await browser.newPage({offline:true,viewport:{width:1400,height:1000}})
  const errors=[]
  p.on('pageerror',e=>errors.push(e.message))
  for(const piece of ['V03','V06']){
   await p.goto(pathToFileURL(__dirname+'/'+piece+'/index.html').href)
   await p.locator('.mark').first().focus()
   await p.keyboard.press('Enter')
   assert(await p.evaluate(()=>pin===0&&!!light&&!!raf))
   await p.click('#look')
   await p.click('#toggle')
   await p.locator('#fields button').nth(1).dragTo(p.locator('#slots button').first())
   assert(await p.evaluate(()=>slots[0]===allowed(0)[1]))
   await p.emulateMedia({reducedMotion:'reduce'})
   await p.setViewportSize({width:390,height:850})
   assert.equal(await p.evaluate(()=>document.body.scrollWidth),390)
   console.log(piece,await p.evaluate(()=>{
    let checks=0
    function check([h,html,table],count){
     if(/NaN|Infinity|undefined/.test(html)||table.length!==count+1||marks.length!==count)throw Error('invalid plot')
     checks++
    }
    if(W)for(let y=1960;y<=2024;y++)for(const a of axes){
     marks=[];id('year').value=y;alt=true
     check(world(a,axes[1-axes.indexOf(a)]),R.filter(r=>r.series[y]).length)
    }
    else for(const a of D.dims)for(const b of D.measures)for(alt of [true,false]){
     marks=[];const result=coverage(a,b)
     check(result,new Set(R.map(r=>r[a])).size)
     for(const [i,y] of [2024,2025].entries()){
      const sum=k=>R.reduce((s,r)=>s+(r.year===y?r[k]:0),0)
      const counts=result[2].slice(1).map(row=>row[i+1].replaceAll(',','').split(' / ').map(Number))
      if([b,'months'].some((k,j)=>counts.reduce((s,r)=>s+r[j],0)!==sum(k)))throw Error('totals')
     }
    }
    return checks
   }))
   await p.emulateMedia({reducedMotion:'no-preference'})
   await p.setViewportSize({width:1400,height:1000})
   assert.deepEqual(errors,[])
  }
 }finally{await browser.close()}
})()
