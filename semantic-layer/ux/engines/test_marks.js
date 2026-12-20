// SPDX-License-Identifier: Apache-2.0
// Run with Playwright. This explicitly permits software GL and makes no hardware claim.
'use strict';
const {chromium} = require('playwright'), assert = require('node:assert/strict');
const url = file => require('node:url').pathToFileURL(require('node:path').resolve(__dirname,'..',file)).href;
(async () => {
  const browser = await chromium.launch({args:['--enable-unsafe-swiftshader']});
  try {
    for (const kit of [false,true]) {
      const page = await browser.newPage({reducedMotion:'reduce'});
      const errors = [];
      page.on('pageerror',e => errors.push(e.message));
      await page.addInitScript(() => {
        const get = HTMLCanvasElement.prototype.getContext;
        HTMLCanvasElement.prototype.getContext = function(kind,...args) {
          const ctx = get.call(this,kind,...args);
          if (kind==='webgl2' && args[0]?.premultipliedAlpha===false) window.markGL = ctx;
          return ctx;
        };
      });
      await page.goto(kit ? url('studio.html')+'#flows' : url('suite/suite.html'));
      await page.waitForFunction(kit => kit ? window.FLOWS && window.DViz : window.SUITE?.D.school,kit);
      await page.evaluate(kit => {
        const host = document.createElement('div'); host.id = 'gpu-fixture';
        host.style.cssText = 'position:fixed;inset:0;background:white;z-index:999999;width:640px;height:360px';
        document.body.append(host);
        window.fixture = (mark,look,take) => {
          document.body.dataset.look = look; document.body.dataset.markTake = take;
          document.body.dataset.calm = '1';
          host.replaceChildren();
          if (!kit) {
            const svg = document.createElementNS('http://www.w3.org/2000/svg','svg');
            svg.setAttribute('width',640); svg.setAttribute('height',360); host.append(svg);
            SUITE.render(svg,'school',mark,null,{W:640,H:360,look});
          } else if (mark === 'sankey') {
            const board = {nodes:['n_setting'],links:['l_next'],weight:['w_members']};
            FlowView.draw(host,M.facts.claim_event['CUT-2025-H1'],FlowCore.preset('bill_kind'),board,{width:640,height:360,look});
          } else {
            const meas = ['xv','yv','size'];
            const fields = {day:{name:'Day',kind:'dim',time:'valid'}};
            meas.forEach(m => fields[m] = {name:m,kind:'measure',additive:true});
            const cells = [4,7,3,9].map((v,i) => ({k:String(i),kv:{day:'2024-0'+(i+1)},v:{xv:i+1,yv:v,size:v*v}}));
            const frame = DViz.frame({fields,dims:['day'],meas,cells});
            DViz.mount(host,frame,mark==='bubble' ? {mark:'point',y:meas} : {mark,x:'day',y:['yv']},{W:640,H:360,anim:false});
          }
          window.testHost = host;
        };
      },kit);
      for (const row of await page.evaluate(()=>DERPY_ENGINE_ROWS.effects)) {
        const sums = [];
        for (const mark of ['bar','line','area','bubble','sankey']) {
          await page.evaluate(args => fixture(...args),[mark,row.look,row.take]);
          await page.waitForFunction(() => testHost.querySelector('[data-mark-fx] canvas'),null,{timeout:5000});
          const result = await page.evaluate(() => {
            const layer = testHost.querySelector('[data-mark-fx]'), c = layer.firstChild;
            const bytes = c.getContext('2d').getImageData(0,0,c.width,c.height).data;
            let total = 0;
            for (let i=3;i<bytes.length;i+=4) total += bytes[i];
            return [layer.dataset.markFx,total,layer.getAttribute('aria-hidden'),getComputedStyle(c).pointerEvents,layer.getAnimations({subtree:true}).length];
          });
          assert.equal(result[0],row.effect); assert.ok(result[1]>0,mark);
          assert.deepEqual(result.slice(2),['true','none',0]); sums.push(result[1]);
          if (mark === 'bar') {
            const bar = page.locator('#gpu-fixture').locator(kit ? 'rect[data-dv]' : 'rect.mk').first();
            await page.evaluate(()=>window.didClick=false); await bar.evaluate(n => n.addEventListener('click',()=>window.didClick=true,{once:true}));
            await bar.click({timeout:2000});
            assert.ok(await page.evaluate(()=>window.didClick));
          }
        }
        console.log(kit?'kit':'suite',row.effect,sums);
      }
      await page.emulateMedia({reducedMotion:'no-preference'});
      await page.evaluate(() => {
        fixture('bar','arcade','chatgpt');
        document.body.dataset.calm = '0';
        document.body.classList.remove('feel-calm');
      });
      await page.waitForFunction(()=>testHost.querySelector('canvas + canvas')?.getAnimations().length,{},{timeout:5000});
      await page.emulateMedia({reducedMotion:'reduce'});
      await page.waitForFunction(()=>!testHost.querySelector('canvas + canvas'));
      assert.ok(await page.evaluate(()=>!!testHost.querySelector('[data-mark-fx] canvas')));
      await page.emulateMedia({reducedMotion:'no-preference'});
      for (const row of await page.evaluate(()=>DERPY_ENGINE_ROWS.effects)) {
        await page.evaluate(r=>fixture('bar',r.look,r.take),row);
        await page.waitForFunction(()=>testHost.querySelector('[data-mark-fx]'));
        for (const type of ['pointerover','focusin']) {
          const result = await page.evaluate(async ({kit,type}) => {
            const bar = testHost.querySelector(kit?'rect[data-dv]':'rect.mk');
            const layer = testHost.querySelector('[data-mark-fx]');
            const fire = () => bar.dispatchEvent(new MouseEvent(type,{bubbles:true,clientX:100,clientY:100}));
            const count = () => layer.childElementCount;
            document.body.setAttribute('data-calm','');
            fire();
            const still = count();
            document.body.dataset.calm = '0';
            document.body.classList.remove('feel-calm');
            fire(); fire();
            const active = count();
            const timing = layer.lastChild.getAnimations()[0]?.effect.getTiming().duration;
            document.body.dataset.calm = '1';
            await Promise.resolve();
            return [still,active,timing,count()];
          },{kit,type});
          assert.deepEqual(result,[1,2,+row.pulse_ms,1]);
        }
      }
      console.log('Four treatments passed pointer, focus, repeat and live calm checks');
      await page.emulateMedia({forcedColors:'active'});
      await page.waitForFunction(()=>!testHost.querySelector('[data-mark-fx]'));
      console.log('Trail started, stopped on reduced motion, forced colors returned to SVG');
      await page.emulateMedia({forcedColors:'none'});
      await page.evaluate(()=>fixture('bar','desk','codex'));
      await page.waitForFunction(()=>testHost.querySelector('[data-mark-fx]'));
      await page.evaluate(()=>markGL.getExtension('WEBGL_lose_context').loseContext());
      await page.waitForFunction(()=>!testHost.querySelector('[data-mark-fx]'));
      assert.ok(await page.evaluate(()=>!!testHost.querySelector('rect[aria-label]')));
      console.log('Lost WebGL context: decoration removed, labelled SVG retained');
      assert.deepEqual(errors,[]);
      await page.close();
    }
    const p = await browser.newPage();
    await p.addInitScript(() => {
      const get = HTMLCanvasElement.prototype.getContext;
      HTMLCanvasElement.prototype.getContext = function(k,...args){return k==='webgl2'?null:get.call(this,k,...args);};
    });
    await p.goto(url('suite/suite.html'));
    await p.waitForFunction(()=>window.SUITE?.D.school);
    await p.evaluate(()=>SUITE.render(document.querySelector('#view'),'school','bar',null,{look:'desk'}));
    await p.waitForTimeout(1500);
    assert.equal(await p.locator('#view [data-mark-fx]').count(),0);
    assert.ok(await p.locator('#view rect.mk[aria-label][tabindex="0"]').count());
    console.log('No GL: accessible SVG retained');
  } finally { await browser.close(); }
})().catch(e=>{console.error(e);process.exitCode=1;});
