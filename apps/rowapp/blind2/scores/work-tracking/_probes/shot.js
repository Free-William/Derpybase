const {chromium}=require('playwright');
(async()=>{const b=await chromium.launch();
for(const [n,u] of [['x','X/out/app.html'],['y','Y/index.html']]){const p=await b.newPage({viewport:{width:1400,height:850}});await p.goto('file:///home/user/score/work-tracking/'+u);await p.waitForTimeout(300);await p.screenshot({path:'/home/user/score/work-tracking/_probes/'+n+'.png'});}
await b.close()})();
