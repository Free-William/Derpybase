// SPDX-License-Identifier: Apache-2.0
// DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
//
// The whole loop, done the way a person does it, in a real browser, for both tools: import the team's layer, see it,
// take proposals and write your own (right-click menus, rename in place, the editor, undo and redo), lay out a
// dashboard (drag, press-then-place, keyboard), and save. Then check_saved.py reads the four downloads as a second
// reader. Along the way it counts the actions each task took against parity.csv (never more than Tableau or Power BI
// need), and checks the page at three widths. Run:
//   python3 your_layer.py build OUT && python3 make_page.py OUT && node test_your_layer.js OUT
const fs = require('fs'), path = require('path'), os = require('os'), {execFileSync} = require('child_process');
const {chromium} = require('playwright');
const OUT = path.resolve(process.argv[2] || 'out'), HERE = __dirname;
const PAGE = 'file://' + path.join(OUT, process.env.YL_PAGE || 'your_layer.html');
let fails = 0, passes = 0;
function ok(name, cond, why) { if (cond) passes++; else fails++; console.log(`${cond ? 'ok  ' : 'FAIL'} ${name}${cond ? '' : '  (' + (why || '') + ')'}`); return cond; }
const parity = fs.readFileSync(path.join(HERE, 'parity.csv'), 'utf8').trim().split('\n').slice(1).map(l => {
  const c = l.match(/("([^"]|"")*"|[^,]*)(,|$)/g).map(x => x.replace(/,$/, '').replace(/^"|"$/g, ''));
  return {id: c[0], task: c[1], tab: c[3], pbi: c[4], ours: +c[6]};
});
const measured = {};
function depth(id, n) { measured[id] = Math.max(measured[id] || 0, n); }

(async () => {
  const data = JSON.parse(fs.readFileSync(path.join(OUT, 'data.json'), 'utf8'));
  const saved = fs.mkdtempSync(path.join(os.tmpdir(), 'yl-saved-'));
  const browser = await chromium.launch();
  const ctx = await browser.newContext({viewport: {width: 1440, height: 900}, acceptDownloads: true, reducedMotion: 'reduce'});
  const page = await ctx.newPage();
  const errors = [];
  page.on('pageerror', e => errors.push(e.message));
  page.on('console', m => { if (m.type() === 'error') errors.push(m.text()); });
  await page.goto(PAGE);
  // C103-F08: the two panels beyond the files can be read and followed before any import (step 5 is inert until then)
  ok('the beyond-the-files panels are outside the inert save step, so their links work before an import',
    await page.evaluate(() => { const b = document.getElementById('beyond'); return !!b && !b.closest('[inert]') && !document.getElementById('s5').contains(b); }));
  ok('a caption or folder with an XML 1.0 control character or a line break is refused (Tableau twin of improve.check_value)',
    await page.evaluate(() => [['caption', 'Paid\u0007'], ['folder', 'a\nb'], ['caption', 'x\ry'], ['description', 'bell\u0007']].every(([k, v]) => window.YLW.checkValueT(k, v)[0] === null)
      && window.YLW.checkValueT('description', 'two\nlines')[0] === 'two\nlines'));
  ok('an empty layout leaves the model\'s own first page active (no blank page opens first)', await page.evaluate(() => {
    const R = 'M.Report/', f = {[R + 'definition/pages/pages.json']: JSON.stringify({pageOrder: ['overview', 'dashboard'], activePageName: 'overview'}), [R + 'definition/pages/dashboard/page.json']: '{}'};
    const empty = JSON.parse(window.YLW.pbiDashboard(f, R, 'dashboard', {}, {title: 'T', tiles: [], slots: [], sheets: []})[R + 'definition/pages/pages.json']);
    return empty.activePageName === 'overview';
  }));
  // C118 round-trip fidelity & twin guards in browser writers.js
  ok('C118: value_labels/levels control chars, empty levels, hex/bool/Infinity position, and dashboard title control chars are guarded', await page.evaluate(() => {
    const W = window.YLW;
    const bad = [
      W.checkValueT('value_labels', {A: 'Bad\u0007'})[0],
      W.checkValueT('levels', ['a\u0007'])[0],
      W.checkValueT('levels', [])[0],
      W.checkValueT('position', '0x10')[0],
      W.checkValueT('position', 'Infinity')[0],
      W.checkValueT('position', true)[0],
    ];
    return bad.every(x => x === null) && !W.dashboardTitle('Sales\u0007Dash', []).includes('\u0007');
  }));
  ok('C118: multi-line DAX on "=" line, partially-refused new hierarchy, bracketed table subjects, and trailing-space isHidden hold in writers.js', await page.evaluate(() => {
    const W = window.YLW, D = JSON.parse(document.getElementById('yldata').textContent);
    const ml = "table fct\n\tmeasure 'Net' = DIVIDE(\n\t\tSUM(fct[a]),\n\t\tCOUNTROWS(fct)\n\t)\n\t\tlineageTag: x";
    const rMl = W.tmdl({'d/t.tmdl': ml}, 'd/', {tables: [{name: 'fct', file: 't.tmdl', auto_date: false, columns: [], measures: [{name: 'Net', description: null, folder: null, hidden: false, format: null}], hierarchies: []}]}, [{subject: 'measure:fct[Net]', attr: 'folder', value: 'Fin', origin: 'person', status: 'approved'}]);
    const lines = rMl.files['d/t.tmdl'].split('\n');
    const mlOk = lines.indexOf('\t)') < lines.indexOf('\t\tdisplayFolder: Fin');
    const rH = W.tmdl(D.powerbi.files, D.powerbi.definition, D.powerbi.inv, [
      {subject: 'hierarchy:dim_member[BadHier]', attr: 'levels', value: ['no_col'], origin: 'person', status: 'approved'},
      {subject: 'hierarchy:dim_member[BadHier]', attr: 'folder', value: 'People', origin: 'person', status: 'approved'},
    ]);
    const hOk = rH.rep.refused.length === 2;
    const br = "table 'Sales [2026]'\n\tcolumn Rev\n\t\tdataType: double\n\t\tisHidden   \n";
    const rBr = W.tmdl({'d/s.tmdl': br}, 'd/', {tables: [{name: 'Sales [2026]', file: 's.tmdl', auto_date: false, columns: [{name: 'Rev', description: null, folder: null, hidden: true, format: null, summarize: null}], measures: [], hierarchies: []}]}, [
      {subject: 'table:Sales [2026]', attr: 'description', value: 'Sales 2026', origin: 'person', status: 'approved'},
      {subject: 'column:Sales [2026][Rev]', attr: 'hidden', value: false, origin: 'person', status: 'approved'},
    ]);
    const brOk = rBr.rep.refused.length === 0 && !rBr.files['d/s.tmdl'].includes('isHidden') && rBr.files['d/s.tmdl'].includes('/// Sales 2026');
    const invS = n => ({tables: [{name: 'Sales', file: 't.tmdl', auto_date: false, columns: [], measures: [{name: n, description: null, folder: null, hidden: false, format: null}], hierarchies: []}]});
    const tRet = "table Sales\n\tmeasure Margin = VAR Total = SUM(Sales[Amount])\n\t\tRETURN\n\t\tTotal\n\t\tlineageTag: 11111111-1111-1111-1111-111111111111\n";
    const rRet = W.tmdl({'d/t.tmdl': tRet}, 'd/', invS('Margin'), [{subject: 'measure:Sales[Margin]', attr: 'folder', value: 'Finance', origin: 'person', status: 'approved'}]);
    const retOk = rRet.rep.refused.length === 0 && rRet.files['d/t.tmdl'].includes("measure Margin = VAR Total = SUM(Sales[Amount])\n\t\tRETURN\n\t\tTotal\n\t\tdisplayFolder: Finance\n\t\tlineageTag: 11111111-1111-1111-1111-111111111111");
    const tBlk = "table Sales\n\tmeasure Margin = DIVIDE(\n\n\t\tSUM(Sales[Amount]),\n\t\tCOUNTROWS(Sales)\n\t)\n\t\tlineageTag: 11111111-1111-1111-1111-111111111111\n";
    const rBlk = W.tmdl({'d/t.tmdl': tBlk}, 'd/', invS('Margin'), [{subject: 'measure:Sales[Margin]', attr: 'folder', value: 'Finance', origin: 'person', status: 'approved'}]);
    const blkOk = rBlk.rep.refused.length === 0 && rBlk.files['d/t.tmdl'].includes("measure Margin = DIVIDE(\n\n\t\tSUM(Sales[Amount]),\n\t\tCOUNTROWS(Sales)\n\t)\n\t\tdisplayFolder: Finance\n\t\tlineageTag: 11111111-1111-1111-1111-111111111111");
    const tHid = "table Sales\n\tmeasure Margin = VAR Total = SUM(Sales[Amount])\n\t\tRETURN\n\t\tTotal\n\t\tisHidden\n\t\tlineageTag: 11111111-1111-1111-1111-111111111111\n";
    const rHid = W.tmdl({'d/t.tmdl': tHid}, 'd/', invS('Margin'), [{subject: 'measure:Sales[Margin]', attr: 'folder', value: 'Finance', origin: 'person', status: 'approved'}]);
    const hidOk = rHid.rep.refused.length === 0 && rHid.files['d/t.tmdl'].includes("\t\tTotal\n\t\tdisplayFolder: Finance\n\t\tisHidden\n\t\tlineageTag:");
    const tAmb = "table Sales\n\tmeasure Flag = VAR isHidden = 1\n\t\tRETURN\n\t\tisHidden\n\t\tlineageTag: 11111111-1111-1111-1111-111111111111\n";
    const rAmb = W.tmdl({'d/t.tmdl': tAmb}, 'd/', invS('Flag'), [{subject: 'measure:Sales[Flag]', attr: 'folder', value: 'Finance', origin: 'person', status: 'approved'}]);
    const ambOk = rAmb.rep.changed.length === 0 && rAmb.rep.refused.length === 1 && /ambiguous/.test(rAmb.rep.refused[0].why) && rAmb.files['d/t.tmdl'] === tAmb;
    return mlOk && hOk && brOk && retOk && blkOk && hidOk && ambOk;
  }));
  const $t = s => page.locator(s);
  const text = async s => (await $t(s).first().textContent()).trim();
  async function saveVia(key) {
    const [dl] = await Promise.all([page.waitForEvent('download'), page.click(`#saves .fl button[data-k="${key}"]`)]);
    const p = path.join(saved, dl.suggestedFilename()); await dl.saveAs(p); return p;
  }
  const meter = async i => +(await text(`.meter .v[data-k="${i}"]`)).replace('%', '');
  const run = {};

  for (const tool of ['tableau', 'powerbi']) {
    console.log(`\n# ${tool}`);
    if (tool === 'powerbi') await page.click('#tool-powerbi');
    ok(`${tool}: steps 2 to 5 wait for the import`, await page.evaluate(() => ['s2', 's3', 's4', 's5'].every(id => document.getElementById(id).inert)));
    // 1 · import
    await page.click('#go-import');
    await page.waitForFunction(() => window.YL.st[window.YL.tool].imported);
    const nums = (await $t('#readlog .num').allTextContents()).map(s => +s.replace(/,/g, ''));
    const T = data.tableau, PB = data.powerbi;
    const want = tool === 'tableau' ? [T.inv.fields.length, T.inv.tables.length, T.inv.relationships.length, T.inv.fields.filter(f => f.kind === 'calc').length, T.gather.statements, T.gather.profile_rows]
      : [PB.inv.tables.filter(t => !t.auto_date).length];
    ok(`${tool}: the import log reads the file's own counts`, want.every((n, i) => nums[i] === n), `${nums} vs ${want}`);
    ok(`${tool}: steps open after the import`, await page.evaluate(() => !document.getElementById('s3').inert));
    ok(`${tool}: the model map draws every table`, (await $t('#map .tn').count()) === (tool === 'tableau' ? new Set(T.inv.fields.map(f => f.table).filter(Boolean)).size : PB.inv.tables.filter(t => !t.auto_date).length));
    // 2 · their layer, then ours: the tool's own pane and what a field carries (become.csv), then our layer on one press
    ok(`${tool}: "theirs" shows the tool's own pane and every become.csv row`, (await $t('#bc-pane .ff').count()) > 0 && (await $t('#bc-right .bc-cmp tbody tr').count()) === data.become.length);
    ok(`${tool}: the tool's pane marks fields with problems`, (await $t('#bc-pane .ff.bad').count()) > 0);
    await page.click('#go-ours');
    const nOurs0 = (tool === 'tableau' ? T : PB).proposals.filter(p => ['derpybase', 'ours'].includes(p.origin) && p.attr !== 'hidden' && p.attr !== 'suggested_name').length;
    ok(`${tool}: "Make it ours" takes our layer, and only our layer`, await page.evaluate(n => { const ap = window.YL.st[window.YL.tool].ap; return ap.length === n && ap.every(r => ['derpybase', 'ours'].includes(r.origin)); }, nOurs0));
    const shownN = await page.evaluate(() => document.querySelectorAll('#pane-after .ff').length);
    ok(`${tool}: ours lists every shown field, each with where it comes from`, (await $t('#bc-fields .br').count()) === shownN && (await $t('#bc-fields .br .mt .chip:first-child').count()) === shownN, `${await $t('#bc-fields .br').count()} vs ${shownN}`);
    ok(`${tool}: ours draws the model graph and a picture of the values`, (await $t('#bc-right .bc-graph rect').count()) === (await $t('#map .tn').count()) && (await $t('#bc-fields .br .pic i').count()) > shownN);
    ok(`${tool}: the tool's pane still shows the layer as the team has it`, await page.evaluate(() => [...document.querySelectorAll('#bc-pane .ff')].map(e => e.dataset.s).join() === [...document.querySelectorAll('#pane-before .ff')].map(e => e.dataset.s).join()));
    await page.locator('body').click({position: {x: 5, y: 600}}); await page.keyboard.press('Control+Z');
    ok(`${tool}: Ctrl+Z goes back to theirs`, (await page.evaluate(() => window.YL.st[window.YL.tool].ap.length)) === 0 && (await $t('#bc-right .bc-cmp').count()) === 1);
    // 2 · see it: a field card on hover, a table filter from the map
    await $t('#pane-after .ff').first().hover();
    ok(`${tool}: hovering a field shows its card`, /kept/.test(await text('#card .fsub')));
    await $t('#map .tn').first().click();
    const filtered = await $t('#pane-after .ff').count();
    await $t('#map .tn').first().click();
    ok(`${tool}: a table on the map filters the panes, and a second press clears it`, filtered < (await $t('#pane-after .ff').count()));
    // search the field list: press /, type (Y05: 1 action)
    await page.locator('body').click({position: {x: 5, y: 600}});
    await page.keyboard.press('/'); depth('Y05', 1);
    ok(`${tool}: / goes to the field search`, await page.evaluate(() => document.activeElement.id === 'fsearch'));
    await page.keyboard.type(tool === 'tableau' ? 'paid' : 'payer');
    const hits = await $t('#pane-after .ff').count();
    ok(`${tool}: the panes narrow as you type`, hits > 0 && hits < 10, String(hits));
    await page.fill('#fsearch', '');
    await page.dispatchEvent('#fsearch', 'input');
    // 3 · enrich
    const d0 = await meter(0), p0 = +(await text(`.meter .v[data-k="4"]`));
    await page.click('#takes .take[data-o="ours"]'); depth('Y09', 1);
    const d1 = await meter(0);
    ok(`${tool}: taking our layer raises "Described"`, d1 > d0, `${d0} -> ${d1}`);
    const nOurs = (tool === 'tableau' ? T : PB).proposals.filter(p => ['derpybase', 'ours'].includes(p.origin) && p.attr !== 'hidden' && p.attr !== 'suggested_name').length;
    ok(`${tool}: every proposal from our layer is taken (hides and names left alone)`, (await page.evaluate(() => window.YL.st[window.YL.tool].ap.filter(r => ['derpybase', 'ours'].includes(r.origin)).length)) === nOurs);
    await page.click('#takes .take[data-o="rule"]');
    const p1 = +(await text(`.meter .v[data-k="4"]`));
    ok(`${tool}: problems left go down`, p1 < p0, `${p0} -> ${p1}`);
    ok(`${tool}: no hide came in a bundle`, await page.evaluate(() => !window.YL.st[window.YL.tool].ap.some(r => r.attr === 'hidden')));
    if (tool === 'tableau') {
      await page.click('#takes .take[data-o="llm"]');
      ok('tableau: with our layer and the plain rules both taken, no caption is refused', await page.evaluate(() => [...(window.YL.st.tableau.refused || new Map()).keys()].every(k => !k.endsWith('|caption'))),
        await page.evaluate(() => [...(window.YL.st.tableau.refused || new Map()).entries()].join('; ')));
    }
    const low = await page.evaluate(() => { const el = document.querySelector('#pane-after .ff'); el.dispatchEvent(new MouseEvent('contextmenu', {bubbles: true, cancelable: true, clientX: 300, clientY: innerHeight - 12})); const r = document.getElementById('ctx').getBoundingClientRect(); return [r.top, r.bottom, innerHeight]; });
    const fits = ok(`${tool}: a menu opened near the bottom fits on screen`, low[0] >= 0 && low[1] <= low[2], low.join(' '));
    await page.keyboard.press('Escape');
    if (!fits) {
      // Off-screen menu commands would time out before the browser could report the failed check.
      await browser.close();
      process.exit(1);
    }
    // rename in place (Y01): right-click the field, Rename, type, Enter
    const target = tool === 'tableau' ? 'field:svc_month' : 'column:fct_claim[svc_month]';
    const sel = `#pane-after .ff[data-s="${target}"]`;
    await $t(sel).scrollIntoViewIfNeeded();
    await $t(sel).click({button: 'right'});
    await page.click('#ctx button:has-text("' + (tool === 'tableau' ? 'Rename' : 'Suggest a name') + '")'); depth('Y01', 2);
    await page.keyboard.press('Control+A'); await page.keyboard.type('Month of service'); await page.keyboard.press('Enter');
    if (tool === 'tableau') ok('tableau: rename shows the new caption where it sits', (await text(sel)).startsWith('Month of service'));
    else ok('powerbi: a suggested name is kept for the owner, the name stays', (await text(sel)).startsWith('svc_month') && await page.evaluate(() => window.YL.st.powerbi.ap.some(r => r.attr === 'suggested_name' && r.value === 'Month of service')));
    if (tool === 'tableau') {      // the same caption twice is refused, in words
      const other = '#pane-after .ff[data-s="field:paid_month"]';
      await $t(other).click({button: 'right'}); await page.click('#ctx button:has-text("Rename")');
      await page.keyboard.press('Control+A'); await page.keyboard.type('Month of service'); await page.keyboard.press('Enter');
      ok('tableau: a caption another field has is refused, in words', /already the caption/.test(await text('#toast')) && !(await text(other)).startsWith('Month of service'));
    }
    // describe (Y03) and folder (Y04) through the menu, then the editor
    const t2 = tool === 'tableau' ? 'field:load_batch' : 'column:fct_claim[load_batch]';
    await $t(`#pane-after .ff[data-s="${t2}"]`).scrollIntoViewIfNeeded();
    await $t(`#pane-after .ff[data-s="${t2}"]`).click({button: 'right'});
    await page.click('#ctx button:has-text("Describe")'); depth('Y03', 2);
    await page.waitForFunction(() => document.activeElement && document.activeElement.id === 'e-description');
    await page.keyboard.type('The batch that loaded the row. For lineage only; never a filter on a report.');
    await page.fill('#e-folder', tool === 'tableau' ? 'Lineage' : 'Lineage\\Loads'); depth('Y04', 2);
    await page.click('#e-save');
    ok(`${tool}: the description and folder are yours`, await page.evaluate(([s]) => ['description', 'folder'].every(a => window.YL.st[window.YL.tool].ap.some(r => r.subject === s && r.attr === a && r.origin === 'person')), [t2]));
    // hide (Y02) from the menu, then undo and redo it (Y06)
    const t3 = tool === 'tableau' ? 'field:loaded_at' : 'column:fct_claim[paid_date]';
    await $t(`#pane-after .ff[data-s="${t3}"]`).scrollIntoViewIfNeeded();
    await $t(`#pane-after .ff[data-s="${t3}"]`).click({button: 'right'});
    await page.click('#ctx button:has-text("Hide it")'); depth('Y02', 2);
    ok(`${tool}: a hidden field leaves the list`, (await $t(`#pane-after .ff[data-s="${t3}"]`).count()) === 0);
    await page.locator('body').click({position: {x: 5, y: 600}});
    await page.keyboard.press('Control+Z'); depth('Y06', 1);
    ok(`${tool}: Ctrl+Z brings it back`, (await $t(`#pane-after .ff[data-s="${t3}"]`).count()) === 1);
    await page.keyboard.press('Control+Y');
    ok(`${tool}: Ctrl+Y hides it again`, (await $t(`#pane-after .ff[data-s="${t3}"]`).count()) === 0);
    // the field menu by keyboard: Shift+F10 on a focused field, arrows, Escape
    await $t('#pane-after .ff').first().focus(); await page.keyboard.press('Shift+F10');
    ok(`${tool}: Shift+F10 opens the field menu`, await page.evaluate(() => document.getElementById('ctx').classList.contains('on') && document.activeElement.closest('#ctx') !== null));
    await page.keyboard.press('Escape');
    ok(`${tool}: Escape closes it`, await page.evaluate(() => !document.getElementById('ctx').classList.contains('on')));
    // review fixes: focus, the menu near the bottom, F2, arrows, your own edits, the workbook's refusals, the card's numbers
    ok(`${tool}: Escape gives focus back to the field`, await page.evaluate(() => !!document.activeElement.closest('#pane-after')));
    await page.keyboard.press('ArrowDown');
    ok(`${tool}: the down arrow moves to the next field`, await page.evaluate(() => { const xs = [...document.querySelectorAll('#pane-after .ff')]; return xs.indexOf(document.activeElement) === 1 && xs.filter(x => x.tabIndex === 0).length === 1; }));
    await page.keyboard.press('F2');
    ok(`${tool}: F2 renames in place`, (await $t('#pane-after .ren').count()) === 1);
    await page.keyboard.press('Escape');
    ok(`${tool}: Escape leaves the name as it was, focus on the field`, (await $t('#pane-after .ren').count()) === 0 && await page.evaluate(() => !!document.activeElement.closest('#pane-after')));
    await page.click('#takes .take[data-o="ours"]');
    if (tool === 'tableau') ok('tableau: taking a bundle again keeps your own rename', (await text(sel)).startsWith('Month of service'));
    else ok('powerbi: taking a bundle again keeps your own description', await page.evaluate(([s]) => window.YL.st.powerbi.ap.some(r => r.subject === s && r.attr === 'description' && r.origin === 'person'), [t2]));
    await page.locator('body').click({position: {x: 5, y: 600}}); await page.keyboard.press('Control+Z');
    if (tool === 'tableau') {
      const used = data.tableau.twb_inv.used.find(n => data.tableau.inv.fields.some(f => f.name === n && f.role !== 'measure'));
      await page.evaluate(n => { const el = document.querySelector(`#pane-after .ff[data-s="field:${n}"]`); el.scrollIntoView({block: 'center'}); const r = el.getBoundingClientRect(); el.dispatchEvent(new MouseEvent('contextmenu', {bubbles: true, cancelable: true, clientX: r.left + 10, clientY: r.top + 5})); }, used);
      await page.click('#ctx button:has-text("Hide it")');
      ok('tableau: a hide on a field the sheets use is named as kept in the workbook', await page.evaluate(n => window.YL.st.tableau.refusedWb.has(`field:${n}|hidden`), used) && /not in the workbook/.test(await text('#receipt')), used);
      await page.locator('body').click({position: {x: 5, y: 600}}); await page.keyboard.press('Control+Z');
      await $t('#pane-after .ff[data-s="field:claim_count"]').hover();
      const card = await text('#card');
      ok('tableau: a count on the field card is not shown as dollars', /rows/.test(card) && !/\$/.test(card.replace(/Paid|paid/g, '')), card.slice(0, 160));
    } else {
      const m = await page.evaluate(() => [...document.querySelectorAll('#e-field option')].find(o => o.value.startsWith('measure:')).value);
      await page.selectOption('#e-field', m); await page.dispatchEvent('#e-field', 'change');
      ok('powerbi: a measure has no default-total box (only columns do)', (await $t('#e-summarize').count()) === 0);
      const n0 = await page.evaluate(() => window.YL.st.powerbi.ap.length);
      await page.fill('#e-description', 'A measure, described by a person.'); await page.click('#e-save');
      ok('powerbi: describing a measure keeps one row, nothing else', await page.evaluate(([n0, m]) => { const ap = window.YL.st.powerbi.ap; void n0; return ap.filter(r => r.subject === m && r.origin === 'person').map(r => r.attr).join() === 'description' && !ap.some(r => r.subject === m && r.attr === 'summarize'); }, [n0, m]));
      await page.locator('body').click({position: {x: 5, y: 600}}); await page.keyboard.press('Control+Z');
    }
    // 4 · the dashboard: layout, drag, press-then-place, keyboard, title
    const layout = tool === 'tableau' ? 'grid' : 'hero';
    await page.click(`#lays .lay[data-l="${layout}"]`);
    await $t('#tiles .tile[data-t="t_payer"]').dragTo($t('#canvas .slot[data-i="0"]')); depth('Y08', 1);
    ok(`${tool}: a dragged sheet lands in its space`, await page.evaluate(() => window.YL.st[window.YL.tool].slots[0] === 't_payer'));
    await page.click('#tiles .tile[data-t="t_month"]'); await page.click('#canvas .slot[data-i="1"]');
    await $t('#tiles .tile[data-t="t_setting"]').focus(); await page.keyboard.press('Enter');
    await $t('#canvas .slot[data-i="2"]').focus(); await page.keyboard.press('Enter');
    await page.evaluate(() => { const dt = new DataTransfer(); dt.setData('text/plain', 'hello'); document.querySelector('#canvas .slot[data-i="0"]').dispatchEvent(new DragEvent('drop', {bubbles: true, cancelable: true, dataTransfer: dt})); });
    ok(`${tool}: a drop from outside the page is not a sheet`, await page.evaluate(() => window.YL.st[window.YL.tool].slots[0] === 't_payer'));
    ok(`${tool}: press-then-place and the keyboard both place sheets`, await page.evaluate(() => { const s = window.YL.st[window.YL.tool].slots; return s[1] === 't_month' && s[2] === 't_setting'; }));
    const labels = await text('#canvas .slot[data-i="0"] .flds');
    if (tool === 'tableau') ok('tableau: the sheet shows its fields by their new captions', /^Payer · /.test(labels), labels);
    else ok('powerbi: the visual shows its fields by their names', /payer_name · Total Paid/.test(labels), labels);
    ok(`${tool}: every placed sheet draws`, (await $t('#canvas .slot.full svg, #canvas .slot.full table, #canvas .slot.full .dv-heat, #canvas .slot.full .dv').count()) >= 3);
    const title = tool === 'tableau' ? 'Where the money goes, by payer' : 'Paid, by plan and month';
    await page.fill('#dtitle', title);
    await page.dispatchEvent('#dtitle', 'input');
    // 5 · save
    const files = tool === 'tableau' ? ['twbx', 'tds'] : ['pbi-demo', 'pbi-team'];
    for (const k of files) await saveVia(k);
    await page.locator('body').click({position: {x: 5, y: 600}});
    const [dl] = await Promise.all([page.waitForEvent('download'), page.keyboard.press('Control+S')]); depth('Y07', 1);
    ok(`${tool}: Ctrl+S saves the main file`, dl.suggestedFilename() === (tool === 'tableau' ? data.tableau.twb_name.replace('.twb', '.twbx') : data.powerbi.name + ' - dashboard (rows inside).zip'), dl.suggestedFilename());
    ok(`${tool}: every step shows done`, (await $t('.step.done').count()) === 5);
    ok(`${tool}: the receipt counts what the file holds`, /field/.test(await text('#receipt ul')));
    ok(`${tool}: the receipt shows the round-trip preservation proof`, /Round-trip check:/.test(await text('#preserve-proof')));
    ok(`${tool}: quick paths (apply all safe + quick dashboard) are present from quick_paths.csv`, (await $t('#takes .take[data-o="all-safe"]').count()) === 1 && (await $t('#quick-dash').count()) === 1);
    { // C103-F08: typing a dashboard title builds no zip and no dashboard: the receipt reads a cached report
      const n = await page.evaluate(() => { window.__zips = 0; const z = window.YLW.zip; window.YLW.__z = z; window.YLW.zip = (...a) => { window.__zips++; return z(...a); }; return 0; });
      await page.click('#dtitle'); await page.keyboard.type(' and where it stops for good, forty more', {delay: 0});
      const z = await page.evaluate(() => { const k = window.__zips; window.YLW.zip = window.YLW.__z; return k; });
      ok(`${tool}: typing the dashboard title writes no file per keystroke (${z} zips for 40 keys)`, n === 0 && z === 0, String(z));
    }
    const bey = await page.evaluate(() => [...document.querySelectorAll('#beyond [data-beyond]')].map(b => [b.dataset.beyond, b.querySelector('a') ? b.querySelector('a').href : '']));
    ok(`${tool}: the save step says the work stays in your tool, and points at the free plugin (beyond.csv)`, bey.length === 2 && bey[0][0] === 'work-here' && bey[1][0] === 'plugin' && /modules\/bi-plugin/.test(bey[1][1]), JSON.stringify(bey));
    run[tool] = await page.evaluate(([tool, layout, title]) => {
      const st = window.YL.st[tool], L = window.YLW, D = JSON.parse(document.getElementById('yldata').textContent);
      const idx = st.slots.map((t, i) => [t, i]).filter(([t]) => t);
      const sheets = idx.map(([t]) => D.tiles.find(x => x.id === t).title);
      return {approved: st.ap.map(r => ({subject: r.subject, attr: r.attr, value: r.value, origin: r.origin})),
        dash: {title, sheets, title_written: L.dashboardTitle(title, sheets), all_sheets: D.tiles.map(t => t.title),
          visuals: idx.map(([t]) => D.powerbi.visual_ids[t]), layout, slots: idx.map(([, i]) => i)}};
    }, [tool, layout, title]);
  }
  // the page at three widths: nothing wider than the window, the rail readable
  for (const w of [1280, 1440, 1920]) {
    await page.setViewportSize({width: w, height: 900});
    ok(`no sideways scroll at ${w}px`, await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth + 1));
  }
  ok('no errors in the console', !errors.length, errors.join(' | '));
  await browser.close();
  // parity: never deeper than Tableau or Power BI
  console.log('\n# parity (actions from rest until the command runs or its editor opens)');
  parity.forEach(r => {
    const m = measured[r.id], lim = [r.tab, r.pbi].filter(x => x !== 'missing').map(Number);
    ok(`${r.id} ${r.task}: ${m} action${m === 1 ? '' : 's'} (Tableau ${r.tab}, Power BI ${r.pbi})`, m !== undefined && m === r.ours && (!lim.length || m <= Math.min(...lim)), `measured ${m}, parity.csv says ${r.ours}`);
  });
  fs.writeFileSync(path.join(saved, 'run.json'), JSON.stringify(run));
  console.log(`\n# the saved files, read by check_saved.py (${saved})`);
  let out = '';
  try { out = execFileSync('python3', [path.join(HERE, 'check_saved.py'), saved, path.join(OUT, 'base')], {encoding: 'utf8'}); }
  catch (e) { out = (e.stdout || '') + (e.stderr || ''); fails++; }
  process.stdout.write(out);
  console.log(`\nbrowser checks: ${passes} pass, ${fails} fail`);
  process.exit(fails ? 1 : 0);
})();
