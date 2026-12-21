const assert=require('node:assert/strict'), {pathToFileURL}=require('node:url')
const S=require('../../../../semantic-layer/ux/dash/series.js')
const fixture={fields:['amount','when','item'],sockets:{group:'item',time:'when'},measure:{sum:'amount'},facts:[[5,'2021','Art']]}
assert.deepEqual(S.bind(fixture),[['Art','2021',undefined,5]])
assert.throws(()=>S.bind({...fixture,measure:{sum:'item'}}),/numeric values/)
assert.throws(()=>S.bind({...fixture,measure:{sum:'missing'}}),/Unknown value field/)
const rule=require('./W06/layer.json').rules
for(const [span,g] of [[0,'Days'],[27,'Days'],[28,'Weeks'],[89,'Weeks'],[90,'Months']]){
  const end=new Date(Date.UTC(2022,0,1+span)).toISOString().slice(0,10)
  assert.equal(S.calendar('2022-01-01',end,rule,'Default').grain,g)
}
assert.equal(S.duration(185),'3h 05')
assert.equal(S.calendar('2022-01-01','2022-01-02',rule,'Weeks').ticks[0],'2021-12-27')
assert.throws(()=>S.calendar('2022-02-01','2022-01-01',rule,'Days'))
assert.deepEqual(S.path(['Office Supplies','Art'],0,'Technology'),['Technology'])
assert.equal(S.pair(new Map(),['a','b'],'b',1),null)
assert.equal(S.taper(10,2,10,1,7),'10,9 2,3 2,17 10,11')
async function run(){
 const {chromium}=require('playwright-core')
 const browser=await chromium.launch({executablePath:process.env.CHROME,args:['--no-sandbox','--disable-dev-shm-usage']})
 try{
  const p=await browser.newPage({viewport:{width:1450,height:980},reducedMotion:'reduce'})
  const errors=[]
  p.on('pageerror',e=>errors.push(e.message))
  for(const id of ['W05','W06','W07','W08']){
   await p.goto(pathToFileURL(__dirname+'/'+id+'/index.html').href)
   const text=()=>p.innerText('#sub')
   console.log(id,await text(),errors)
   assert.deepEqual(errors,[])
   for(const look of ['Night','Paper']){
    await p.selectOption('#look',look)
    if(process.env.SHOTS)await p.screenshot({path:process.env.SHOTS+'/'+id+look+'.png',fullPage:true})
   }
   if(id==='W05'){
    assert.equal(await p.locator('.row').count(),17)
    assert.match(await p.locator('.row').first().innerText(),/41,896/)
    await p.selectOption('#year','2023')
    assert.match(await p.locator('.row').first().innerText(),/59,946/)
    await p.selectOption('#sound','On');await p.reload();assert.equal(await p.inputValue('#sound'),'On')
    await p.selectOption('#sound','Off');await p.reload();assert.equal(await p.inputValue('#sound'),'Off')
   }
   if(id==='W06'){
    const totals=await text()
    assert.match(totals,/606h 26 total/)
    assert.equal(await p.locator('tbody tr').count(),18)
    assert.match(await p.locator('tbody tr').first().innerText(),/Elizabeth Moffitt.*63h 30/)
    console.log(await p.locator('tbody tr').first().innerText())
    for(const g of ['Weeks','Months','Days']){
     await p.selectOption('#grain',g)
     assert.equal((await text()).split('\n').at(-1),totals.split('\n').at(-1))
    }
    await p.fill('#start','2022-07-26');await p.press('#start','Tab')
    assert.equal(await p.inputValue('#start'),'2022-07-11')
    await p.selectOption('#project','All');assert.notEqual(await text(),totals)
    await p.selectOption('#grain','Default')
    for(const [start,expected] of [['2022-06-26','Weeks'],['2022-04-25','Months']]){
     await p.fill('#start',start);await p.press('#start','Tab')
     assert((await text()).startsWith(expected))
    }
   }
   if(id==='W07'){
    for(const [key,amount] of [['Office Supplies','719,127'],['Art','27,137'],['Technology','836,221']]){
     await p.click('[data-key="'+key+'"]')
     assert((await text()).includes(amount))
    }
    assert.doesNotMatch(await text(),/Art/)
    const changed=await text()
    await p.click('#reset');await p.click('[data-key="Technology"]')
    assert.equal(await text(),changed)
    await p.click('#reset')
   }
   if(id==='W08'){
    const baseline=await p.locator('figure').allTextContents()
    assert.equal(baseline.length,17)
    for(let n=1;n<=17;n++){
     await p.selectOption('#cols',String(n))
     assert.deepEqual(await p.locator('figure').allTextContents(),baseline)
     assert.equal(await p.locator('.grid').evaluate(el=>getComputedStyle(el).gridTemplateColumns.split(' ').length),n)
    }
    await p.locator('figure').first().press('ArrowRight')
    assert.equal(await p.locator('output').filter({hasText:'2020-02'}).count(),17)
   }
   await p.setViewportSize({width:375,height:800})
   assert(await p.evaluate(()=>document.documentElement.scrollWidth<=innerWidth))
   await p.setViewportSize({width:1450,height:980})
   assert.deepEqual(errors,[])
  }
 }finally{await browser.close()}
}
run().catch(e=>{console.error(e);process.exitCode=1})
