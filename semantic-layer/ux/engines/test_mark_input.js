/* SPDX-License-Identifier: Apache-2.0
   node test_mark_input.js [capture-prefix] */
'use strict';
const { chromium } = require('playwright');
const path = require('path');
(async () => {
  const browser = await chromium.launch({args: []});
  try {
    const page = await browser.newPage({viewport: {width: 320, height: 180}});
    await page.setContent('<style>body{margin:0}svg{display:block}</style><svg width="320" height="180">' +
      '<rect tabindex="0" class="mk grow" x="40" y="40" width="90" height="110" fill="#3976be"/>' +
      '<rect tabindex="0" class="mk grow" x="180" y="75" width="90" height="75" fill="#168879"/>' +
      '<text x="42" y="40">First</text></svg>');
    for (const file of ['engines_data.js','engines.js']) await page.addScriptTag({path: path.join(__dirname,file)});
    await page.evaluate(async () => { await DERPY_ENGINES.detect().ready; });
    for (const look of ['desk','arcade']) {
      const result = await page.evaluate(look => {
        const E = DERPY_ENGINES, svg = document.querySelector('svg'), [a,b] = svg.querySelectorAll('rect');
        const check = (x,msg) => { if (!x) throw Error(look + ' ' + msg); };
        document.body.style.background = look === 'desk' ? '#f6f5f1' : '#0d0f1e';
        svg.querySelector('text').style.fill = look === 'desk' ? '#182537' : '#eef0ff';
        const {state:s,reason} = E.marks(svg,{look,pin:true});
        check(s,reason);
        const pointer = (el,type,id=1) => el.dispatchEvent(new PointerEvent('pointer'+type,
          {bubbles:true,pointerId:id,clientX:205,clientY:95}));
        a.focus(); pointer(b,'over'); pointer(b,'out');
        check(s.focused === a && !s.hovered,'focus retained');
        pointer(b,'over'); pointer(b,'down');
        check(s.press.el === b && !s.ripples.length,'press');
        pointer(b,'up',2); check(s.press,'foreign release');
        pointer(b,'cancel'); check(!s.press && !s.ripples.length,'cancel');
        pointer(b,'over'); pointer(b,'down'); pointer(b,'up');
        check(!s.press && s.ripples.length === 1 && s.ripples[0].cx === 205,'release at pointer');
        document.body.dataset.calm = '1'; s.syncMode();
        pointer(b,'down'); pointer(b,'up');
        check(!s.press && !s.animating && !s.ripples.length && !s.vel,'calm');
        delete document.body.dataset.calm; s.syncMode();
        pointer(b,'out');
        for (const type of ['keydown','keyup']) a.dispatchEvent(new KeyboardEvent(type,{key:'Enter',bubbles:true}));
        check(!s.press && s.ripples.length === 1,'key release');
        pointer(b,'over');
        check(s.ctx.getImageData(44,34,18,5).data.every((v,i)=>i%4!==3||v===0),'text mask');
        return [E.gpuName,E.caps.software_gl];
      },look);
      console.log('PASS',look,result);
      if (process.argv[2]) {
        await page.waitForTimeout(650);
        await page.screenshot({path: process.argv[2]+'-'+look+'.png'});
      }
      await page.emulateMedia({reducedMotion:'reduce'});
      await page.evaluate(() => {
        const svg = document.querySelector('svg'), s = svg.__derpyGpuMarks;
        s.syncMode();
        if (s.animating || s.ripples.length || s.vel) throw Error('motion');
        svg.querySelector('rect').blur();
        DERPY_ENGINES.marks.detach(svg);
      });
      await page.emulateMedia({reducedMotion:'no-preference'});
    }
  } finally { await browser.close(); }
})().catch(e => { console.error(e); process.exitCode = 1; });
