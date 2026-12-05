const {chromium}=require('playwright');
(async()=>{
 const b=await chromium.launch();const p=await b.newPage({viewport:{width:1400,height:900}});
 await p.goto('file:///home/user/score/work-tracking/Y/index.html#/browse/WEB-12');await p.waitForTimeout(300);
 console.log(await p.locator('.modal [data-field="sprint"] option').allTextContents());
 // blank summary via edit
 await p.click('[data-act="edit-summary"]');await p.keyboard.press('Control+a');await p.keyboard.press('Delete');await p.keyboard.press('Enter');
 console.log(await p.evaluate(()=>__app.S.issues.find(i=>i.key==='WEB-12').summary));
 await b.close();
})();
