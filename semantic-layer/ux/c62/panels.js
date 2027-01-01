const {chromium} = require('playwright');
const path = require('path');
const {pathToFileURL} = require('url');
(async () => {
  const browser = await chromium.launch();
  try {
    const page = await browser.newPage({viewport:{width:860,height:780},reducedMotion:'reduce'});
    for (const [name,id,rule] of [['gate','side','G-F3']]) {
      await page.goto(pathToFileURL(path.resolve(__dirname,'../../../_build',name,'index.html')).href);
      const ok = await page.evaluate(id => {
        const toggle = document.getElementById(id+'Toggle'), panel = document.getElementById(id);
        if (!toggle?.offsetWidth || panel.offsetWidth) return false;
        toggle.click();
        if (!panel.offsetWidth || toggle.getAttribute('aria-expanded')!=='true') return false;
        toggle.click();
        return !panel.offsetWidth;
      },id);
      console.log(ok?'PASS':'FAIL',rule,name,'panel');
      if (!ok) process.exitCode=1;
    }
  } finally { await browser.close(); }
})().catch(e=>{console.error(e);process.exitCode=1;});
