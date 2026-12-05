// SPDX-License-Identifier: Apache-2.0
// DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
//
// The three-ways page, checked in a real browser against its own files. Run:
//   python3 three_ways.py build OUT && python3 make_page.py OUT && node test_three_ways.js OUT
// mutations.js runs the same checks on broken copies and expects each one to be caught.
const fs = require('fs'), path = require('path'), {execFileSync} = require('child_process');
const {chromium} = require('playwright');

// what the downloaded files really hold: the workbook's worksheet names and the Power BI page's visuals
function fileFacts(out) {
  const py = `
import json, sys, zipfile, glob, os, re
d = sys.argv[1] + '/downloads/'
z = zipfile.ZipFile(d + 'DERPYBase native sheets - open me in Tableau.twbx')
twb = [n for n in z.namelist() if n.endswith('.twb')][0]
x = z.read(twb).decode()
ws = re.findall(r"<worksheet name='([^']+)'", x) + re.findall(r'<worksheet name="([^"]+)"', x)
marks = re.findall(r"<mark class='([^']+)'", x) + re.findall(r'<mark class="([^"]+)"', x)
p = zipfile.ZipFile(d + 'DERPYBase native visuals - Power BI project.zip')
vis = []
for n in p.namelist():
    if n.endswith('/visual.json'):
        j = json.loads(p.read(n)); v = j.get('visual', {})
        t = [o for o in v.get('visualContainerObjects', {}).get('title', [])]
        title = None
        for o in t:
            try: title = o['properties']['text']['expr']['Literal']['Value'].strip("'")
            except Exception: pass
        vis.append({'type': v.get('visualType'), 'title': title})
print(json.dumps({'worksheets': ws, 'marks': marks, 'visuals': vis}))`;
  return JSON.parse(execFileSync('python3', ['-c', py, out]).toString());
}

async function run(out, html, opts = {}) {
  const fails = [], ok = [];
  const check = (c, name, why) => (c ? ok : fails).push(c ? name : `${name}: ${why || ''}`);
  const D = JSON.parse(fs.readFileSync(path.join(out, 'data.json')));
  const facts = fileFacts(out);
  const b = await chromium.launch();
  const p = await b.newPage({viewport: {width: 1600, height: 1000}});
  const errs = [];
  p.on('pageerror', e => errs.push(e.message));
  p.on('console', m => { if (m.type() === 'error') errs.push(m.text()); });
  await p.goto('file://' + path.resolve(html || path.join(out, 'three_ways.html')));
  await p.click('#still');

  // 1 · connect: every field of the data source has a card, and the pane lists every shown field
  const nCards = await p.$$eval('#cards .fc', xs => xs.length);
  check(nCards === D.source.fields.length, 'a card per field', `${nCards} cards for ${D.source.fields.length} fields`);
  check(await p.isDisabled('#go-gather'), 'gather waits for connect');
  await p.click('#go-connect');
  await p.waitForFunction(() => /Connected/.test(document.querySelector('#go-connect').textContent));
  check(await p.$eval('#model', e => !!e.querySelector('svg')), 'the model diagram appears on connect');
  // 2 · gather: the counters land on the pack's own totals, and cards draw a sparkline from the profile
  await p.click('#go-gather');
  await p.waitForFunction(() => /Gathered/.test(document.querySelector('#go-gather').textContent));
  const g = await p.$$eval('#gstats .counter', xs => xs.map(x => +x.textContent));
  check(g[0] === D.gather.statements && g[1] === D.gather.profile_rows, 'gather counters match the pack', JSON.stringify(g));
  const withBins = D.source.fields.filter(f => f.profile && f.profile.bins).map(f => f.name);
  const drawn = await p.$$eval('#cards .fc.got', xs => xs.filter(x => x.querySelector('svg rect')).map(x => x.dataset.f));
  check(withBins.every(n => drawn.includes(n)), 'every numeric field draws its histogram', withBins.filter(n => !drawn.includes(n)).join(','));
  const renamed = Object.entries(D.proposals).filter(([, v]) => v.caption).map(([k]) => k);
  const struck = await p.$$eval('#cards .fc.got .nm s', xs => xs.length);
  check(struck === renamed.length, 'each proposed caption shows the old name struck through', `${struck} of ${renamed.length}`);

  // 3 + 4 · every visualization, both tools, all three lanes
  const ids = await p.$$eval('.vz', xs => xs.map(x => x.dataset.v));
  check(ids.length === D.vizzes.length, 'a card for every viz row', `${ids.length} of ${D.vizzes.length}`);
  const V = Object.fromEntries(D.vizzes.map(v => [v.id, v])), SH = Object.fromEntries(D.sheets.map(s => [s.id, s]));
  for (const tool of ['tableau', 'powerbi']) {
    await p.click(`.toolsw button[data-tool="${tool}"]`);
    for (const id of ids) {
      await p.click(`.vz[data-v="${id}"]`);
      const v = V[id];
      const L = await p.evaluate(() => {
        const lane = i => document.querySelector(`#lane${i}`);
        const has = e => !!(e && (e.querySelector('svg') || e.querySelector('table') || e.querySelector('.vrefuse,.hy-refused,.plg-refused') || e.textContent.trim()));
        return {v1: document.querySelectorAll('.verdict')[0].textContent, s1: has(lane(1)), s2: has(lane(2)), s3: has(lane(3)),
          svg2: !!(lane(2) && lane(2).querySelector('svg')), t3: lane(3) ? lane(3).textContent : '', t2: lane(2) ? lane(2).textContent : '',
          dls: [...document.querySelectorAll('#lanes a.dl')].map(a => decodeURIComponent(a.getAttribute('href')))};
      });
      const tag = `${tool}/${id}`;
      check(L.s1 && L.s2 && L.s3, `${tag}: all three lanes draw`);
      // lane 1 may say "draws as itself" only if the file below really holds that chart natively
      const sheet = SH[v['sheet_' + tool]];
      const inFile = tool === 'tableau' ? facts.worksheets.includes(sheet.title) : facts.visuals.some(x => x.title === sheet.title);
      check(inFile, `${tag}: lane 1's sheet "${sheet.title}" is in the ${tool} file`);
      if (/Draws as itself/.test(L.v1)) check(v.family === 'chart' && sheet.mark === v.engine, `${tag}: "draws as itself" is true of the file`, `sheet mark ${sheet.mark}`);
      check(L.dls.every(h => fs.existsSync(path.join(out, h))), `${tag}: every download link points at a real file`, L.dls.filter(h => !fs.existsSync(path.join(out, h))).join(','));
      if (v.family === 'chart' && id !== 'box') check(!/No state field/.test(L.t3), `${tag}: the plugin finds its state fields`, L.t3.slice(0, 120));
      if (id === 'box') check(/needs row-level values/.test(L.t3), `${tag}: the plugin refuses a box plot in words`);
      if (id === 'box') check(L.svg2 && !/No rows to distribute/.test(L.t2), `${tag}: lane 2 draws the box plot from claim rows`);
      if (v.family === 'flow') check(!/no service day/.test(L.t2) && /service month, not a day/.test(L.t2), `${tag}: a flow reads month-only dates and says so`, L.t2.slice(0, 160));
      if (v.family !== 'chart') check(await p.$eval('#lanes', e => e.classList.contains('wide')), `${tag}: bands and threads get a full-width lane`);
    }
  }
  // the Power BI file holds a real waterfall for the waterfall viz
  check(facts.visuals.some(x => x.type === 'waterfallChart'), 'the Power BI project holds a native waterfall');
  check(!facts.marks.includes('Pie'), 'no pie sheet the page cannot draw');
  // theme rows: switching a look changes the page's colours
  const bg0 = await p.evaluate(() => getComputedStyle(document.documentElement).getPropertyValue('--f-bg').trim());
  await p.selectOption('#theme', 'paper');
  const bg1 = await p.evaluate(() => getComputedStyle(document.documentElement).getPropertyValue('--f-bg').trim());
  check(bg0 && bg1 && bg0 !== bg1, 'a theme row changes the page colours', `${bg0} -> ${bg1}`);
  check(!errs.length, 'no errors in the console', errs.slice(0, 3).join(' | '));
  if (opts.shots) await p.screenshot({path: path.join(opts.shots, 'three_ways.png'), fullPage: true});
  await b.close();
  return {ok, fails};
}

module.exports = {run};
if (require.main === module) {
  const out = process.argv[2] || path.join(__dirname, 'out');
  run(out).then(({ok, fails}) => {
    fails.forEach(f => console.log('FAIL ' + f));
    console.log(`${ok.length}/${ok.length + fails.length} three-ways checks passed`);
    process.exit(fails.length ? 1 : 0);
  });
}
