const {chromium} = require('playwright');
const path = require('path');
const {pathToFileURL} = require('url');
(async () => {
  const browser = await chromium.launch();
  try {
    const page = await browser.newPage({viewport:{width:860,height:780},reducedMotion:'reduce'});
    for (const [name,id,rule] of [['gate','side','G-F3'],['walk','side','W-F5'],['words','metal','M-F4']]) {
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
      const checks = await page.evaluate(name => {
        const q = s => document.querySelector(s), results = {};
        if (name === 'walk') {
          const card = q('.obj');
          card.focus();
          results['W-F5 focus'] = document.activeElement===card && !!q('.node[stroke="#fff"]');
          card.blur();
          q('.node').dispatchEvent(new MouseEvent('click'));
          document.dispatchEvent(new KeyboardEvent('keydown',{key:'Escape',bubbles:true}));
          results['W-F5 Escape'] = !WALK.state.pin && !q('#tip.on');
          document.body.click(); WALK.seek(73);
          q('#play').click();
          results['W-F5 replay'] = q('#clock').textContent.startsWith('0 of');
        }
        if (name === 'gate') {
          q('.pin').focus();
          q('.pin').blur();
          results['G-F4 blur'] = !q('#tip.on');
          q('#tip').classList.remove('on');
          const row = GATE.D.held.find(r=>r.at===0);
          row.dot.focus();
          results['G-F4 focus'] = !!q('#tip.on');
          row.dot.dispatchEvent(new KeyboardEvent('keydown',{key:' ',bubbles:true}));
          results['G-F4 Space'] = GATE.state.pin===row;
          row.dot.dispatchEvent(new MouseEvent('click'));
          results['G-F4 jump'] = GATE.state.t===1 && Math.abs(+q('#scrub').value-1/60)<0.001;
          q('[data-o=timing]').focus();
          results['G-F4 timing'] = !!q('#clock').style.outline;
        }
        if (name === 'words') {
          results['M-F4 brace'] = ![...document.querySelectorAll('.ln')].some(e=>e.textContent.trim()==='}' && e.dataset.s);
          q('.obj').focus();
          results['M-F4 drawer'] = !!q('#progs').style.outline;
        }
        return results;
      }, name);
      for (const [check,pass] of Object.entries(checks)) {
        console.log(pass?'PASS':'FAIL',check);
        if (!pass) process.exitCode=1;
      }
    }
  } finally { await browser.close(); }
})().catch(e=>{console.error(e);process.exitCode=1;});
