// Build walk, gate and words with their build.py scripts before running this file.
const {chromium} = require('playwright');
const path = require('path');
const {pathToFileURL} = require('url');
(async () => {
  const browser = await chromium.launch({args:['--enable-unsafe-swiftshader']});
  const page = await browser.newPage({reducedMotion:'reduce', viewport:{width:1200,height:800}});
  page.on('pageerror', e => { console.error(e); process.exitCode = 1; });
  async function test(name, probe) {
    await page.goto(pathToFileURL(path.resolve(__dirname,'../../../_build',name,'index.html')).href);
    for (const [id, ok] of Object.entries(await page.evaluate(probe))) {
      console.log(ok ? 'PASS' : 'FAIL', id);
      if (!ok) process.exitCode = 1;
    }
  }
  try {
    await test('walk', () => {
      const q = s => document.querySelector(s), results = {};
      WALK.seek(0);
      results['W-F3 start'] = q('#clock').textContent.includes('· 0 walked');
      const widths = () => [...document.querySelectorAll('#kinds i')].map(i=>parseFloat(i.style.width));
      let last = widths();
      results['R2 scale'] = last.length > 0 && Math.max(...last) < 100;
      for (let t=1;t<=73;t++) {
        WALK.seek(t);
        const next = widths();
        if (next.some((w,i)=>w<last[i])) results['R2 scale'] = false;
        last = next;
      }
      results['W-F3 roots'] = [...document.querySelectorAll('#kinds .n')].slice(0,-1).reduce((a,b)=>a+Number(b.textContent),0) === 114;
      q('[data-t="groovy"]').click();
      results['W-F2 voices'] = !q('#voices [aria-pressed=false]');
      results['W-F3 filter'] = !q('#clock').textContent.includes('of 73') && q('#now').textContent.includes('Groovy');
      q('[data-t="all"]').click();
      q('[data-v="tinkerer"]').click();
      results['R4 rings'] = WALK.D.nodes.every(n=>n.walk>=0 || n.dot.getAttribute('stroke')!=='#ff4d4d');
      results['W-F1 ancestors'] = q('#missed').textContent.startsWith('29 finds missed') &&
        WALK.D.nodes.find(n=>n.id==='g.2.1').edge.getAttribute('stroke-opacity')==='0.14';
      q('[data-v="tinkerer"]').click();
      const gem = WALK.D.nodes.find(n=>n.id==='s.11');
      gem.gem.scores = ['yes','no'].map(build=>({build,by:'review',risk:'test risk',test:'try'}));
      WALK.seek(73);
      results['W-F4 tie'] = !!gem.dot.getAttribute('stroke-dasharray');
      gem.dot.focus();
      results['W-F4 risk'] = q('#tip').textContent.includes('test risk');
      return results;
    });
    await test('gate', () => {
      const q = s => document.querySelector(s), results = {};
      GATE.seek(0);
      results['G-F1 dollars'] = q('[data-code="HOLD-UNITS"] .n').textContent.endsWith('$0');
      Object.assign(GATE.D.witness[0],{tolerance:0,pipeline:101.5,answer_key:100});
      GATE.seek(60);
      results['G-F1 tolerance'] = q('#ws .w').classList.contains('out');
      GATE.release('NOTE-MSP');
      results['G-F1 notes'] = !GATE.state.released['NOTE-MSP'];
      q('#dtab').click();
      results['G-F3 grid'] = new Set(GATE.D.held.map(r=>[r.hx,r.hy].join())).size===529;
      return results;
    });
    await test('words', () => {
      const q = s=>document.querySelector(s), results = {};
      const p = WORDS.D.programs.find(p=>p.shows==='month');
      results['M-F1 month'] = WORDS.runMetal(p,{paid:[Date.parse('-000001-12-01T00:00:00Z')/86400000,true]})[1]==='-0001-12';
      q('#cast [data-i="1"]').click();
      results['M-F3 missing'] = q('[data-n="paid"] button').disabled;
      q('#cast [data-i="10"]').click();
      results['M-F3 spaces'] = q('[data-c="note"]').textContent.includes('spaces');
      WORDS.D.cast[10].id = 'renamed';
      WORDS.nudge('raise',1);
      results['R3 renamed'] = q('[data-c="note"]').textContent.includes('spaces');
      results['M-F3 units'] = q('[data-n="raise"]').textContent.includes('500 cents');
      results['M-F3 backend'] = Object.values(WORDS.D.backends_by_lang||{}).reduce((a,b)=>a+b,0)===WORDS.D.backends;
      return results;
    });
  } finally { await browser.close(); }
})().catch(e=>{console.error(e);process.exitCode=1;});
