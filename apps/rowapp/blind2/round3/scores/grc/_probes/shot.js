const {open}=require('./lib');
(async()=>{const L=process.argv[2];const {b,p}=await open(L);
await p.setViewportSize({width:1440,height:900});await p.waitForTimeout(300);
await p.screenshot({path:'/home/user/score3/grc/_probes/out/dash_'+L+'.png'});await b.close()})();
