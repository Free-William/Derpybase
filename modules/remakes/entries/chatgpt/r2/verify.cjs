// Set CHROME to a Chromium executable. Supply playwright-core through NODE_PATH.
const assert=require('node:assert/strict')
const {pathToFileURL}=require('node:url')
async function check(){
 const b=await require('playwright-core').chromium.launch({executablePath:process.env.CHROME,args:process.env.SOFTWARE?['--use-gl=angle','--use-angle=swiftshader']:[]})
 try{
 const p=await b.newPage({viewport:{width:1430,height:1040},offline:true})
 const errors=[]
 p.on('pageerror',e=>errors.push(e.message))
 p.setDefaultTimeout(6000)
 for(const piece of ['V01','best']){
  await p.goto(pathToFileURL(__dirname+'/'+piece+'/index.html').href)
  await p.waitForTimeout(800)
  console.log(piece,await p.evaluate(()=>id('engine').textContent))
  assert.deepEqual(await p.evaluate(()=>FEEL.audit()),[])
  await p.locator('.mark').first().focus()
  await p.keyboard.press('Enter')
  await p.waitForTimeout(160)
  assert.equal(await p.evaluate(()=>pin),0)
  assert.equal(await p.evaluate(()=>!light||cv.getContext('webgl2').getError()===0),true)
  if(piece==='V01'){
   const snapshot=()=>p.evaluate(()=>[pin,id('read').textContent,el('table').innerText,
    ...Array.from(svg.querySelectorAll('.mark path:first-child'),n=>n.getAttribute('d'))])
   const before=await snapshot()
   for(const name of ['Meat','Pasta','Origami','Original']){
    await p.selectOption('#material',{label:name})
    await p.waitForTimeout(750)
    assert.deepEqual(await snapshot(),before)
    assert.deepEqual(await p.evaluate(()=>FEEL.audit()),[])
    assert.equal(await p.evaluate(()=>svg.querySelectorAll('.grain').length===(material.selectedIndex?marks.length:0)),true)
    assert.equal(await p.evaluate(()=>!light||(!cv.hidden&&cv.getContext('webgl2').getError()===0)),true)
    console.log('Material OK',name)
   }
   await p.locator('.mark').first().focus()
  }
  await p.keyboard.press('Escape')
  await p.click('summary')
  await p.locator('table button').last().click()
  assert.equal(await p.evaluate(()=>pin===marks.length-1),true)
  await p.click('summary')
  await p.locator('[data-field=payer]').dragTo(p.locator('#slots button').first())
  await p.locator('#slots button').last().click()
  await p.locator('[data-field='+(piece==='V01'?'cond':'door_to_provider')+']').click()
  assert.deepEqual(await p.evaluate(()=>slots),['payer',piece==='V01'?'cond':'door_to_provider'])
  await p.locator('#cards button').last().click()
  assert.match(await p.innerText('#read'),/^19 patients/)
  await p.click('#look')
  assert.deepEqual(await p.evaluate(()=>FEEL.audit()),[])
  await p.click('#sound');await p.reload()
  assert.equal(await p.evaluate(()=>FEEL.sound),true)
  await p.click('#sound')
  await p.emulateMedia({reducedMotion:'reduce'})
  await p.click('#reset')
  assert.equal(await p.evaluate(()=>FEEL.calm()&&!svg.getAnimations({subtree:true}).length),true)
  console.log('pair checks',await p.evaluate(()=>{
   let count=0
   for(const k of ['focus:all',...modes]){
    const rows=DATA.filter(tests[k])
    for(const a of dims)for(const b of allowed(1)){
     if(a===b)continue
     marks=[]
     const [,html,table]=(BEST?paired:ribbons)(rows,a,b)
     if(/NaN|undefined|Infinity/.test(html))throw Error(a+b)
     const sum=i=>table.slice(1).reduce((n,r)=>n+r[i],0)
     if(sum(2)!==rows.filter(r=>!BEST||Number.isFinite(r[b])).length)throw Error(a+b+k)
     if(BEST&&sum(4)!==DATA.filter(r=>Number.isFinite(r[b])).length)throw Error('baseline')
     count++
    }
   }
   render();return count
  }))
  if(piece==='V01'){
   await p.click('#clock')
   await p.waitForFunction(()=>frame.contentDocument?.querySelector('[data-meta] small'))
   assert.equal(await p.evaluate(()=>frame.contentWindow.FLOW.state.playing),false)
   await p.click('#clock')
  }
  await p.setViewportSize({width:390,height:844})
  assert.equal(await p.evaluate(()=>document.documentElement.scrollWidth<=innerWidth),true)
  await p.setViewportSize({width:1430,height:1040})
  await p.emulateMedia({reducedMotion:'no-preference'})
 }
 assert.deepEqual(errors,[])
 }finally{await b.close()}
}
check().catch(e=>{console.error(e);process.exitCode=1})
