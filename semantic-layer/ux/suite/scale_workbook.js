// Exercise two related sources at field 320. Count actual clicks, text entries and scroll gestures.
const {chromium}=require('playwright');
const {pathToFileURL}=require('url');
const assert=require('node:assert/strict');
(async()=>{
  const browser=await chromium.launch();
  try {
    const page=await browser.newPage({viewport:{width:1280,height:800}});
    await page.goto(pathToFileURL(__dirname+'/suite.html')+'?ds=school');
    await page.evaluate(()=>{
      for(let i=1;i<=320;i++){
        SUITE.R.fields.push({field:'m'+i,dataset:'school',kind:'measure',label:'Metric '+i,agg:'sum'});
        SUITE.D.school.forEach((r,j)=>r['m'+i]=i+j);
      }
      window.counts={clicks:0,entries:0,wheels:0};
      for(const [type,k] of [['click','clicks'],['input','entries'],['wheel','wheels']])
        document.addEventListener(type,()=>counts[k]++,true);
    });
    await page.locator('.openbook').click();
    const dialog=page.locator('#workbook');
    await dialog.locator('[data-key=school]').click();
    await dialog.locator('summary').click();
    await dialog.getByLabel('Action',{exact:true}).selectOption('join');
    await dialog.getByLabel('Other source').selectOption('campuses');
    await dialog.getByRole('button',{name:'Apply',exact:true}).click();
    await dialog.getByRole('button',{name:'Clear selection'}).click();
    const search=dialog.getByLabel('Find fields');
    await search.fill('School code');
    await dialog.locator('[data-key="campuses.short_name"]').click();
    await search.fill('Metric 320');
    await dialog.locator('[data-key=m320]').click();
    await dialog.getByRole('button',{name:'Run sheet'}).click();
    assert.equal(await dialog.locator('table td button').count(),3);
    assert.equal(await dialog.locator('h3').innerText(),'School code · Metric 320');
    console.log(await page.evaluate(()=>({...counts,fields:SUITE.fieldsOf('school').length,rail:document.querySelector('.rail').scrollTop,report:document.querySelector('.reports').scrollTop})));
  } finally {await browser.close();}
})();
