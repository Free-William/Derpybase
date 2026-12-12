// SPDX-License-Identifier: Apache-2.0
// DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
//
// Record the clip for the README and the site: a person doing the whole loop, Tableau then Power BI, at 1280x760.
// Each tool opens on its own layer as the team built it, then becomes ours on one press, before enriching and saving.
//   node record_clip.js OUT DEST_DIR      -> DEST_DIR/bi-your-layer.webm and bi-your-layer.marks.json (where each part starts)
const fs = require('fs'), path = require('path');
const {chromium} = require('playwright');
const OUT = path.resolve(process.argv[2] || 'out'), DEST = path.resolve(process.argv[3] || OUT);

(async () => {
  const browser = await chromium.launch();
  const ctx = await browser.newContext({viewport: {width: 1280, height: 760}, recordVideo: {dir: DEST, size: {width: 1280, height: 760}}, acceptDownloads: true});
  // a visible pointer, since the recording has none
  await ctx.addInitScript(() => {
    addEventListener('DOMContentLoaded', () => {
      const c = document.createElement('div');
      c.style.cssText = 'position:fixed;z-index:99999;width:18px;height:18px;margin:-3px 0 0 -3px;pointer-events:none;left:-40px;top:-40px;transition:left .05s,top .05s;' +
        "background:url(\"data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' width='18' height='18'%3E%3Cpath d='M2 1l13 9-6 1-3 6z' fill='white' stroke='black' stroke-width='1.2'/%3E%3C/svg%3E\")";
      document.body.appendChild(c);
      addEventListener('mousemove', e => { c.style.left = e.clientX + 'px'; c.style.top = e.clientY + 'px'; }, true);
      addEventListener('mousedown', () => { c.style.transform = 'scale(.8)'; }, true);
      addEventListener('mouseup', () => { c.style.transform = ''; }, true);
    });
  });
  const page = await ctx.newPage();
  await page.goto('file://' + path.join(OUT, 'your_layer.html'));
  const pause = ms => page.waitForTimeout(ms);
  async function glide(sel, opts) {
    const el = page.locator(sel).first(); await el.scrollIntoViewIfNeeded();
    const b = await el.boundingBox(); await page.mouse.move(b.x + b.width / 2, b.y + b.height / 2, {steps: 18}); await pause(opts && opts.wait || 250);
    return el;
  }
  async function click(sel, wait) { const el = await glide(sel); await el.click(); await pause(wait || 600); }
  async function to(id) { await page.evaluate(i => document.getElementById(i).scrollIntoView({behavior: 'smooth', block: 'start'}), id); await pause(900); }
  async function drag(from, to_) {
    // press-then-place: the page's own keyboard/pointer path, steadier on video than HTML5 drag
    await click(from, 300); await click(to_, 800);
    const filled = await page.locator(to_ + '.full').count();
    if (!filled) throw new Error('clip: ' + from + ' did not land in ' + to_);
  }
  const t0 = Date.now(), marks = {};
  const mark = k => { marks[k] = ((Date.now() - t0) / 1000).toFixed(1); };
  async function theirsThenOurs(tool, hold) {
    // their layer as their tool shows it, what a field carries there and in ours, then one press: ours
    await page.evaluate(() => document.getElementById('become').scrollIntoView({behavior: 'smooth', block: 'start'})); await pause(1100);
    mark(tool + '-theirs');
    await glide('#bc-pane .ff.bad >> nth=0', {wait: 700});
    await glide('#bc-pane .ff.bad >> nth=3', {wait: 700});
    await glide('#bc-right .bc-cmp tbody tr >> nth=0', {wait: 600});
    await glide('#bc-right .bc-cmp tbody tr >> nth=5', {wait: hold});
    mark(tool + '-ours');
    await click('#go-ours', 3000);
    await glide('#bc-fields .br >> nth=0', {wait: 700});
    await glide('#bc-right .bc-graph', {wait: 900});
    await page.evaluate(() => document.getElementById('bc-fields').scrollBy({top: 420, behavior: 'smooth'})); await pause(1500);
    await glide('#bc-fields .br >> nth=8', {wait: 900});
    mark(tool + '-ours-done');
  }
  await pause(1000);
  // Tableau
  await click('#go-import', 3800);   // the read log runs, then the page moves to step 2 by itself
  await theirsThenOurs('tableau', 1200);
  await to('s2'); await pause(1400);
  await to('s3');
  await click('#takes .take[data-o="rule"]', 700);
  await click('#takes .take[data-o="llm"]', 900);
  await to('s2'); await pause(900);
  const f = '#pane-after .ff[data-s="field:svc_month"]';
  await glide(f); await page.locator(f).click({button: 'right'}); await pause(700);
  await click('#ctx button:has-text("Rename")', 300);
  await page.keyboard.press('Control+A'); await page.keyboard.type('Month of service', {delay: 60}); await page.keyboard.press('Enter'); await pause(1100);
  await to('s4');
  await drag('#tiles .tile[data-t="t_payer"]', '#canvas .slot[data-i="0"]');
  await drag('#tiles .tile[data-t="t_month"]', '#canvas .slot[data-i="1"]');
  await drag('#tiles .tile[data-t="t_setting"]', '#canvas .slot[data-i="2"]');
  await pause(1200);
  await to('s5'); await pause(600);
  await click('#saves .fl button[data-k="twbx"]', 1600);
  mark('tableau-end');
  // Power BI
  await page.evaluate(() => scrollTo({top: 0, behavior: 'smooth'})); await pause(700);
  await click('#tool-powerbi', 700);
  await click('#go-import', 3400);
  await theirsThenOurs('powerbi', 500);
  await to('s3');
  await click('#takes .take[data-o="rule"]', 700);
  await to('s4');
  await drag('#tiles .tile[data-t="t_payer"]', '#canvas .slot[data-i="0"]');
  await drag('#tiles .tile[data-t="t_month"]', '#canvas .slot[data-i="1"]');
  await pause(1000);
  await to('s5');
  await click('#saves .fl button[data-k="pbi-demo"]', 2200);
  mark('end');
  // seconds from the page opening: where to cut the README GIF (Tableau) and its thumbnail (the press)
  fs.writeFileSync(path.join(DEST, 'bi-your-layer.marks.json'), JSON.stringify(marks, null, 1));
  const v = page.video();
  await ctx.close(); await browser.close();
  const p = await v.path();
  fs.renameSync(p, path.join(DEST, 'bi-your-layer.webm'));
  console.log(path.join(DEST, 'bi-your-layer.webm'));
})();
