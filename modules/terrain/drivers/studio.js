// SPDX-License-Identifier: Apache-2.0
// DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
// Terrain's Studio driver: a person's hands on Studio, as rows. A walk's actions are a JSON list (steps/NN.json); the
// driver opens a fresh Studio (first visit), replays every earlier step's actions in order, then the new one, and
// writes what a person would see now: look.json (tab, tiles, chips, strip, menus, the live line, every visible control)
// and look.png. An action that finds nothing is reported, never skipped silently.
//   node modules/terrain/drivers/studio.js <rundir> [NN]      replay steps 01..NN (default: all) and look
// Actions: {"do": "click"|"dblclick"|"rightclick"|"hover"|"type"|"key"|"wait", "at": "<css>" or "text=<visible text>",
//           "text": "<for type>", "key": "<for key, e.g. Enter, Escape, Control+z>", "ms": <for wait>}
'use strict';
const path = require('path'), fs = require('fs');
let chromium; try { ({chromium} = require('playwright')); } catch (e) { ({chromium} = require('/opt/node22/lib/node_modules/playwright')); }
const run = path.resolve(process.argv[2]), upto = process.argv[3] ? +process.argv[3] : 99;
const STUDIO = path.resolve(__dirname, '..', '..', '..', 'semantic-layer', 'ux', 'studio.html');
(async () => {
  const b = await chromium.launch(), ctx = await b.newContext({viewport: {width: 1440, height: 900}}), p = await ctx.newPage();
  const errs = []; p.on('pageerror', e => errs.push(e.message));
  await p.goto('file://' + STUDIO); await p.waitForTimeout(1500);
  const steps = fs.readdirSync(path.join(run, 'steps')).filter(f => /^\d\d\.json$/.test(f)).sort().filter(f => +f.slice(0, 2) <= upto);
  const misses = [];
  for (const f of steps) {
    for (const [i, a] of JSON.parse(fs.readFileSync(path.join(run, 'steps', f), 'utf-8')).entries()) {
      const loc = a.at ? p.locator(a.at).filter({visible: true}).first() : null;
      try {
        if (a.do === 'wait') await p.waitForTimeout(a.ms || 500);
        else if (a.do === 'key') await p.keyboard.press(a.key);
        else if (a.do === 'type') { if (loc) await loc.fill(a.text, {timeout: 3000}); else await p.keyboard.type(a.text); }
        else if (a.do === 'click') await loc.click({timeout: 3000});
        else if (a.do === 'dblclick') await loc.dblclick({timeout: 3000});
        else if (a.do === 'rightclick') await loc.click({button: 'right', timeout: 3000});
        else if (a.do === 'hover') await loc.hover({timeout: 3000});
        else misses.push(`${f} #${i + 1}: unknown action ${a.do}`);
        await p.waitForTimeout(350);
      } catch (e) { misses.push(`${f} #${i + 1} (${a.do} ${a.at || ''}): ${e.message.split('\n')[0]}`); }
    }
  }
  const look = await p.evaluate(() => {
    const vis = el => { const r = el.getBoundingClientRect(), s = getComputedStyle(el); return r.width > 2 && r.height > 2 && s.visibility !== 'hidden' && s.display !== 'none' && r.bottom > 0 && r.top < innerHeight; };
    const txt = el => (el.getAttribute('aria-label') || el.textContent || el.value || el.placeholder || el.title || '').replace(/\s+/g, ' ').trim().slice(0, 70);
    const on = document.querySelector('#tabs button.on');
    const controls = [...document.querySelectorAll('button, [role=button], input, select, textarea, [role=menuitem], [role=option], [role=tab], [role=checkbox], a[href], [data-cfk], [contenteditable=true]')].filter(vis)
      .map(el => ({tag: el.tagName.toLowerCase(), id: el.id || undefined, text: txt(el)})).filter(c => c.text || c.id).slice(0, 160);
    const tiles = [...document.querySelectorAll('#tiles > *')].filter(vis).map(t => (t.querySelector('h3, h4, .title, header') || t).textContent.replace(/\s+/g, ' ').trim().slice(0, 90));
    const live = [...document.querySelectorAll('[aria-live]')].map(e => e.textContent.replace(/\s+/g, ' ').trim()).filter(Boolean).map(s => s.slice(0, 200));
    const menus = [...document.querySelectorAll('[role=menu], [role=dialog], .menu, .radial')].filter(vis).map(m => txt(m)).slice(0, 5);
    return {tab: on && on.dataset.tab, tiles, live, menus, controls, title: document.title};
  });
  look.misses = misses; look.errors = errs; look.steps = steps;
  fs.writeFileSync(path.join(run, 'look.json'), JSON.stringify(look, null, 1));
  await p.screenshot({path: path.join(run, 'look.png')});
  console.log(`Replayed ${steps.length} step(s). Tab: ${look.tab}. ${look.tiles.length} tiles. ${misses.length} action(s) found nothing${misses.length ? ':\n  ' + misses.join('\n  ') : ''}. ${errs.length} page error(s)${errs.length ? ': ' + errs.join('; ') : ''}. Wrote look.json and look.png.`);
  await b.close();
})();
