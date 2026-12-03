// Records hybrid.html scenes to webm for to_gif.sh. Run: node rec_hybrid.js [transpose|hybrid]
// then ./to_gif.sh hybrid-transpose 760 8   and   ./to_gif.sh hybrid-layer 760 8
const { chromium } = require('playwright');
const fs = require('fs'), path = require('path');
const NAME = {transpose:'hybrid-transpose', hybrid:'hybrid-layer'};
(async () => {
  for (const s of process.argv[2] ? [process.argv[2]] : ['transpose', 'hybrid']){
    const b = await chromium.launch();
    const ctx = await b.newContext({viewport:{width:1280, height:720}, recordVideo:{dir:'vid/' + NAME[s], size:{width:1280, height:720}}});
    const p = await ctx.newPage(); const t0 = Date.now(), errs = [];
    p.on('pageerror', e => errs.push(e.message));
    await p.goto('file://' + path.resolve(__dirname, 'hybrid.html') + '?rec=1&scene=' + s);
    await p.waitForFunction(() => window.DONE === true, null, {timeout:120000});
    const end = (Date.now() - t0)/1000;
    const v = p.video(); await ctx.close(); const vp = await v.path(); await b.close();
    fs.writeFileSync(`vid/${NAME[s]}.json`, JSON.stringify({path:vp, start:0.35, end, errs}));
    console.log(NAME[s], end.toFixed(1), errs);
  }
})();
