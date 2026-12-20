// SPDX-License-Identifier: Apache-2.0
// Run with Playwright or playwright-core and CHROME. Software GL is opt-in.
const {chromium} = require(process.env.CHROME ? 'playwright-core' : 'playwright');
const assert = require('node:assert/strict');
const url = f => require('node:url').pathToFileURL(require('node:path').resolve(__dirname,f)).href;
(async () => {
  const browser = await chromium.launch({executablePath:process.env.CHROME,
    args:process.argv.includes('--software') ? ['--enable-unsafe-swiftshader','--use-angle=swiftshader'] : []});
  try {
    const p = await browser.newPage({reducedMotion:'reduce'});
    const errors = [];
    p.on('pageerror', e => errors.push(e.message));
    await p.addInitScript(()=>{
      const orig = HTMLCanvasElement.prototype.getContext;
      HTMLCanvasElement.prototype.getContext = function(k,...args) {
        const ctx = orig.call(this,k,...args);
        if (k==='webgl2' && args[0]?.premultipliedAlpha===false) window.lightGL = ctx;
        return ctx;
      };
    });
    await p.goto(url('../suite/mark-lights.html'));
    const ready = n => p.waitForFunction(n=>document.querySelectorAll('.mark-light canvas').length===n,n,{timeout:6000});
    await ready(4);
    console.log(await p.evaluate(()=>DERPY_ENGINES.gpuName));
    if (process.env.SHOT) await p.screenshot({path:process.env.SHOT,fullPage:true});
    for (const kind of ['bubble','bar','line','area','sankey']) {
      await p.selectOption('#kind',kind);
      await ready(4);
      const samples = await p.evaluate(()=>[...document.querySelectorAll('.mark-light')].map(layer=>{
        const canvas = layer.firstChild, ctx = canvas.getContext('2d');
        const rgba = ctx.getImageData(0,0,canvas.width,canvas.height).data;
        let sum = 0;
        for(let i=3;i<rgba.length;i+=4) sum+=rgba[i];
        return [sum,layer.dataset.take,layer.getAttribute('aria-hidden'),getComputedStyle(canvas).pointerEvents,canvas.getAnimations().length];
      }));
      console.log(kind,samples.map(s=>s[0]));
      assert.equal(new Set(samples.map(s=>s[0])).size,4);
      assert(samples.every(([sum,,hidden,events,motion])=>sum>0 && hidden==='true' && events==='none' && !motion));
    }
    await p.selectOption('#kind','bar');
    await ready(4);
    // Put a value on a known lit pixel and verify the shader leaves it clear.
    const point = await p.evaluate(()=>{
      const svg = document.querySelector('article svg');
      const canvas = svg.querySelector('.mark-light canvas');
      const {width:w,height:h} = canvas;
      const pixels = canvas.getContext('2d').getImageData(0,0,w,h).data;
      const i = pixels.findIndex((v,i)=>i%4===3 && v>0);
      if (i<0) throw Error('No light under test');
      const x = Math.floor(i/4)%w, y = Math.floor(i/4/w);
      const label = document.createElementNS(svg.namespaceURI,'text');
      label.setAttribute('x',x); label.setAttribute('y',y);
      label.textContent='42';
      svg.append(label);
      DERPY_ENGINES.lightMarks(svg,'desk','porcelain');
      return [x,y];
    });
    await ready(4);
    assert.equal(await p.evaluate(([x,y])=>document.querySelector('.mark-light canvas')
      .getContext('2d').getImageData(x,y,1,1).data[3],point),0);
    const target = p.locator('rect.mk').first();
    await target.evaluate(n=>n.addEventListener('click',()=>n.dataset.clicked='yes'));
    await target.click();
    assert.equal(await target.getAttribute('data-clicked'),'yes');
    await p.check('#plain');
    await ready(0);
    await p.emulateMedia({reducedMotion:'no-preference'});
    await p.uncheck('#plain');
    await ready(4);
    assert(await p.evaluate(()=>document.querySelector('[data-look="arcade"] canvas').getAnimations().length>0));
    const rebounds = await p.evaluate(async () => {
      const charts = [...document.querySelectorAll('article svg')];
      const counts = () => charts.map(svg=>svg.querySelector('.mark-light canvas').getAnimations().length);
      const fire = type => charts.forEach(svg=>svg.querySelector('.mk').dispatchEvent(new Event(type,{bubbles:true})));
      fire('pointerout');
      const hover = counts();
      fire('focusout');
      const focus = counts();
      document.querySelector('#calm').click();
      await Promise.resolve();
      const cancelled = counts();
      fire('pointerout');
      return [hover,focus,cancelled,counts()];
    });
    assert.deepEqual(rebounds,[[1,1,1,1],[1,1,1,1],[0,0,0,0],[0,0,0,0]]);
    await p.uncheck('#calm');
    await p.emulateMedia({forcedColors:'active'});
    await ready(0);
    await p.emulateMedia({forcedColors:'none',reducedMotion:'reduce'});
    await p.addScriptTag({url:url('../viz/viz.js')});
    await p.addScriptTag({url:url('../../../modules/bi-plugin/core/plugin_core.js')});
    await p.evaluate(()=>{
      const host = document.querySelector('#charts');
      host.replaceChildren();
      DerpyPlugin.draw(DViz,host,[{Group:'a',Value:5},{Group:'b',Value:9}],{x:'Group',y:['Value']},{mark:'bar',width:560,height:360});
    });
    await ready(1);
    assert(await p.locator('.dv-bar[aria-label]').count()>0);
    await p.evaluate(()=>window.lightGL.getExtension('WEBGL_lose_context').loseContext());
    await ready(0);
    assert(await p.locator('.dv-bar[aria-label]').count()>0);
    await p.goto(url('../suite/suite.html'));
    await p.evaluate(async ()=>{
      await SUITE.load('world');
      const sample = document.createElementNS('http://www.w3.org/2000/svg','svg'); sample.id='sample'; document.body.append(sample);
      SUITE.render(sample,'world','bar',null,{look:'desk'});
    });
    await p.waitForSelector('#sample .mark-light',{state:'attached',timeout:6000});
    const exported = await p.evaluate(()=>SUITE_VIEWS.styled(document.querySelector('#sample')).outerHTML);
    assert(!exported.includes('foreignObject') && exported.includes('aria-label="Europe'));
    await p.addInitScript(()=>{
      const orig=HTMLCanvasElement.prototype.getContext;
      HTMLCanvasElement.prototype.getContext=function(k,...args){return k==='webgl2'?null:orig.call(this,k,...args);};
    });
    await p.goto(url('../suite/mark-lights.html'));
    await p.selectOption('#kind','bar');
    await p.waitForSelector('rect.mk');
    await p.waitForTimeout(500);
    await ready(0);
    const mark = p.locator('rect.mk').first();
    await mark.evaluate(n=>n.addEventListener('click',()=>n.dataset.hit='yes'));
    await mark.click();
    assert.equal(await mark.getAttribute('data-hit'),'yes');
    assert.deepEqual(errors,[]);
    console.log('PASS four treatments, five charts, motion, contrast, plugin and SVG fallback');
  } finally {await browser.close();}
})().catch(e=>{console.error(e);process.exitCode=1;});
