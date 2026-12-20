const {chromium}=require('playwright'), assert=require('node:assert');
(async()=>{
const browser=await chromium.launch({executablePath:process.env.J+'/chromium',args:['--no-sandbox','--disable-gpu','--disable-dev-shm-usage']})
try{
const p=await browser.newPage({viewport:{width:1300,height:1180},offline:true,reducedMotion:'reduce'})
let errors=[];p.on('pageerror',e=>{errors.push(e.message);console.error(e)})
for(let k of ['V01','V03','V06','Best']){
 await p.goto('file://'+process.cwd()+'/'+k+'/index.html')
 await p.waitForSelector('svg',{timeout:2500})
 console.log(k,await p.innerText('#story'))
 for(let n=0;n<3;n++){
 await p.screenshot({path:'../../../../'+k+n+'.png'})
 if(n===0)await p.locator('select').first().selectOption({index:k==='V03'?5:k==='V01'?1:0})
 if(n===1){await p.click('#layout');await p.click('#theme')}
 }
 await p.click('details summary')
 for(let id of await p.locator('select').evaluateAll(a=>a.map(s=>s.id))){
 for(let i=0;i<await p.locator('#'+id+' option').count();i++){
 await p.selectOption('#'+id,{index:i})
 if(id==='country'&&i>4)break
 assert(await p.locator('tbody tr').count()>0)
 assert(!/NaN|Infinity|undefined/.test(await p.innerText('body')))
 if(k==='V01')assert.equal(await p.locator('tbody tr').evaluateAll(a=>a.reduce((s,r)=>s+Number(r.cells[2].textContent),0)),parseInt((await p.innerText('#story')).replaceAll(',','')))
 if(k==='Best')assert(Math.abs(await p.locator('tbody tr').evaluateAll(a=>a.reduce((s,r)=>s+Number(r.cells[5].textContent.replaceAll(',','')),0)))<0.6)
 }}
 for(let box of await p.locator('input').all())await box.click()
 await p.click('#audioBtn');await p.reload();assert.equal(await p.innerText('#audioBtn'),'Sound on');await p.click('#audioBtn')
 assert.deepEqual(errors,[])
}
}finally{await browser.close()}
})()
