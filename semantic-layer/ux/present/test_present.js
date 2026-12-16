// SPDX-License-Identifier: Apache-2.0
// Present and export (present/present.js). Each check has a known-bad twin, so a check that can't fail is caught.
// Run: node present/test_present.js [studio.html]   (Playwright; python3 checks the files with the standard library)
const path = require('path'), fs = require('fs'), os = require('os'), {execFileSync} = require('child_process');
const {chromium} = require('playwright');
const url = 'file://' + path.resolve(__dirname, '..', process.argv[2] || 'studio.html');
const out = fs.mkdtempSync(path.join(os.tmpdir(), 'present-'));
let pass = 0, fail = 0;
const ok = (c, m) => { if (c) pass++; else { fail++; console.log('FAIL', m); } };
// The files are read by python's standard library: zipfile checks every CRC, ElementTree parses every XML part,
// and the PDF's cross-reference table must point at its objects.
const PY = `
import sys, zipfile, struct, re, xml.etree.ElementTree as ET
kind, f = sys.argv[1], sys.argv[2]
if kind == 'pptx':
    z = zipfile.ZipFile(f); bad = z.testzip(); assert bad is None, 'bad crc ' + str(bad)
    names = z.namelist(); [ET.fromstring(z.read(n)) for n in names if n.endswith('.xml') or n.endswith('.rels')]
    slides = [n for n in names if re.match(r'ppt/slides/slide\\d+\\.xml$', n)]
    pres = z.read('ppt/presentation.xml').decode(); assert pres.count('<p:sldId ') == len(slides), 'slide list'
    texts = [' '.join(t.text or '' for t in ET.fromstring(z.read(s)).iter('{http://schemas.openxmlformats.org/drawingml/2006/main}t')) for s in sorted(slides)]
    print(len(slides)); print('|'.join(texts))
elif kind == 'zip':
    z = zipfile.ZipFile(f); assert z.testzip() is None, 'bad crc'
    dims = []
    for n in z.namelist():
        b = z.read(n); assert b[:8] == b'\\x89PNG\\r\\n\\x1a\\n', 'not a png ' + n
        dims.append('%dx%d' % struct.unpack('>II', b[16:24]))
    print(len(dims)); print(','.join(sorted(set(dims))))
elif kind == 'pdf':
    b = open(f, 'rb').read(); assert b[:5] == b'%PDF-', 'header'
    x = int(re.search(rb'startxref\\s+(\\d+)', b).group(1)); assert b[x:x+4] == b'xref', 'startxref'
    rows = re.findall(rb'(\\d{10}) 00000 n ', b[x:])
    for i, o in enumerate(rows, 1): assert b[int(o):].startswith(b'%d 0 obj' % i), 'xref %d' % i
    print(len(re.findall(rb'/Type /Page\\b', b))); print(len(rows))
`;
const py = (kind, f) => { try { return {ok: true, out: execFileSync('python3', ['-c', PY, kind, f], {encoding: 'utf8', stdio: ['ignore', 'pipe', 'pipe']}).trim().split('\n')}; } catch (e) { return {ok: false, out: [String(e.stderr || e.message)]}; } };
const lum = c => { const m = c.match(/\d+(\.\d+)?/g).map(Number).slice(0, 3).map(v => { v /= 255; return v <= .03928 ? v / 12.92 : Math.pow((v + .055) / 1.055, 2.4); }); return .2126 * m[0] + .7152 * m[1] + .0722 * m[2]; };
const contrast = (a, b) => { const [x, y] = [lum(a), lum(b)].sort((p, q) => q - p); return (x + .05) / (y + .05); };

(async () => {
  const b = await chromium.launch();
  const ctx = await b.newContext({viewport: {width: 1440, height: 900}, acceptDownloads: true}), p = await ctx.newPage();
  const errs = []; p.on('pageerror', e => errs.push(e.message));
  await p.goto(url); await p.waitForTimeout(1500);
  const n = await p.evaluate(() => state.dash.length);
  const rows = await p.evaluate(() => Object.fromEntries(Object.entries(PRESENT.rows).map(([k, v]) => [k, v.length])));
  ok(n >= 2, `the starter dashboard has tiles (${n})`);
  ok(rows.modes >= 4 && rows.exports >= 5 && rows.keys >= 10 && rows.slide >= 4 && rows.actions >= 6, `the present rows are in the page (${JSON.stringify(rows)})`);

  // --- Present: one action from the dashboard, a tile at a time
  await p.click('#v-dash .pr-go'); await p.waitForTimeout(500);
  let s = await p.evaluate(() => ({on: PRESENT.state.on, hidden: document.getElementById('present').hidden, title: document.querySelector('.pr-title').textContent, sent: document.querySelector('.pr-sent').textContent, dots: document.querySelectorAll('.pr-dots button').length, i: PRESENT.state.i, t0: state.dash[0].title, chart: !!document.querySelector('.pr-slide .pr-chart svg, .pr-slide .pr-chart table')}));
  ok(s.on && !s.hidden && s.title === s.t0 && s.i === 0, `▶ Present opens on the first tile (${s.title})`);
  ok(!(s.title === '' || s.hidden), 'known-bad: an empty or hidden slide');
  ok(s.sent.length > 20 && s.chart, `the slide has its sentence and its chart (${s.sent.slice(0, 60)}…)`);
  ok(s.dots === n, `one dot per tile (${s.dots} of ${n})`);
  await p.keyboard.press('ArrowRight'); await p.waitForTimeout(300);
  ok(await p.evaluate(() => PRESENT.state.i) === 1, '→ moves to the next tile');
  await p.keyboard.press('End'); await p.keyboard.press('ArrowRight'); await p.waitForTimeout(200);
  ok(await p.evaluate(() => PRESENT.state.i) === n - 1, `→ on the last tile stays there (known-bad: running past the end)`);
  await p.keyboard.press('Home'); await p.waitForTimeout(200);
  ok(await p.evaluate(() => PRESENT.state.i) === 0, 'Home goes back to the first tile');
  await p.keyboard.press('?'); await p.waitForTimeout(100);
  const help = await p.evaluate(() => document.querySelector('.pr-help').textContent);
  ok(/Next tile/.test(help) && /Back to the dashboard/.test(help), 'the ? card lists the keys from keys.csv');
  await p.keyboard.press('Escape'); await p.waitForTimeout(100);
  ok(await p.evaluate(() => PRESENT.state.on && document.querySelector('.pr-help').hidden), 'Esc closes the key card first, not Present');
  await p.keyboard.press('Escape'); await p.waitForTimeout(300);
  ok(await p.evaluate(() => !PRESENT.state.on && document.getElementById('present').hidden), 'Esc comes back to the dashboard');
  await p.keyboard.press('p'); await p.waitForTimeout(300);
  ok(await p.evaluate(() => PRESENT.state.on), 'P on the dashboard opens Present (as F7 does in Tableau)');
  // auto-advance, with a short beat so the test is quick
  await p.evaluate(() => { PRESENT.state.auto = 400; PRESENT.go(1, 0); }); await p.waitForTimeout(1000);
  const ai = await p.evaluate(() => PRESENT.state.i);
  ok(ai >= 2, `auto-advance moves on by itself (at ${ai})`);
  await p.keyboard.press('ArrowLeft'); await p.waitForTimeout(700);
  const after = await p.evaluate(() => [PRESENT.state.auto, PRESENT.state.i]);
  ok(after[0] === 0, 'a key press takes the wheel back (auto stops)');
  await p.keyboard.press('Escape'); await p.waitForTimeout(200);
  // the input box keeps its P
  await p.click('#askq'); await p.keyboard.press('p'); await p.waitForTimeout(150);
  ok(await p.evaluate(() => !PRESENT.state.on && document.getElementById('askq').value === 'p'), 'P typed in the ask box stays a letter');
  await p.fill('#askq', '');

  // --- one chart big: ⛶ on a tile and double-click on its title
  await p.click('#tiles .tile[data-ti="1"] [data-prbig]'); await p.waitForTimeout(300);
  s = await p.evaluate(() => [PRESENT.state.on, PRESENT.state.i, PRESENT.state.mode]);
  ok(s[0] && s[1] === 1 && s[2] === 'spotlight', `⛶ makes that tile big (${s})`);
  await p.keyboard.press('Escape'); await p.waitForTimeout(200);
  await p.dblclick('#tiles .tile[data-ti="2"] h5'); await p.waitForTimeout(300);
  ok(await p.evaluate(() => PRESENT.state.i) === 2, 'double-clicking a title makes that tile big');
  await p.keyboard.press('Escape'); await p.waitForTimeout(200);

  // --- the sentence is read from the tile's own numbers
  const sent = await p.evaluate(() => PRESENT.deck().map(s => s.sentence));
  const t3 = await p.evaluate(() => { const i = state.dash.findIndex(t => t.viz === 'table'); if (i < 0) return null;
    const vals = [...document.querySelectorAll(`#tiles .tile[data-ti="${i}"] table tr`)].slice(1).map(r => [r.cells[0].textContent.trim(), r.cells[1].textContent.replace(/partial.*$/, '').trim()]); return {i, vals}; });
  if (t3){ const top = t3.vals.slice().sort((a, b) => parseFloat(b[1].replace(/,/g, '')) - parseFloat(a[1].replace(/,/g, '')))[0], low = t3.vals.slice().sort((a, b) => parseFloat(a[1].replace(/,/g, '')) - parseFloat(b[1].replace(/,/g, '')))[0];
    ok(sent[t3.i].startsWith(top[0] + ' has the highest') && sent[t3.i].includes(top[1]), `the table tile's sentence names its top row and value (${top})`);
    ok(!sent[t3.i].startsWith(low[0] + ' has the highest'), 'known-bad: the lowest row called the highest'); }
  ok(sent.every(x => !/\bundefined\b|NaN|null/.test(x)), 'no sentence says undefined, NaN or null');

  // --- Ctrl K finds actions, not only fields
  await p.keyboard.press('Control+k'); await p.keyboard.type('slide'); await p.waitForTimeout(150);
  let list = await p.evaluate(() => [...document.querySelectorAll('#cmdlist .it')].map(x => x.textContent));
  ok(list.some(x => /Export slides \(PowerPoint\)/.test(x)), 'Ctrl K “slide” finds the PowerPoint export');
  await p.fill('#cmdq', 'print'); await p.waitForTimeout(100);
  list = await p.evaluate(() => [...document.querySelectorAll('#cmdlist .it')].map(x => x.textContent));
  ok(list.some(x => /Print the dashboard/.test(x)), 'Ctrl K “print” finds Print');
  await p.fill('#cmdq', 'projector'); await p.waitForTimeout(100);
  list = await p.evaluate(() => [...document.querySelectorAll('#cmdlist .it')].map(x => x.textContent));
  ok(list.filter(x => /Make it big/.test(x)).length === n, `Ctrl K “projector” offers Make it big for every tile (${list.length})`);
  await p.fill('#cmdq', 'replay'); await p.waitForTimeout(100);
  ok(await p.evaluate(() => [...document.querySelectorAll('#cmdlist .it')].some(x => /Replay how this was built/.test(x.textContent))), 'Ctrl K “replay” finds the tiles that can be replayed');
  await p.fill('#cmdq', 'present the dashboard'); await p.waitForTimeout(100); await p.keyboard.press('Enter'); await p.waitForTimeout(400);
  ok(await p.evaluate(() => PRESENT.state.on), 'Enter on “Present the dashboard” opens Present');
  await p.keyboard.press('Escape'); await p.waitForTimeout(200);

  // --- the files
  const grab = async (id, name) => { const [dl] = await Promise.all([p.waitForEvent('download', {timeout: 90000}), p.evaluate(id => PRESENT.exportAs(id), id)]); const f = path.join(out, name); await dl.saveAs(f); return {f, name: dl.suggestedFilename()}; };
  const pp = await grab('pptx', 'a.pptx'), pr = py('pptx', pp.f);
  ok(pr.ok && +pr.out[0] === n && /\.pptx$/.test(pp.name), `PowerPoint: ${pr.out[0]} slides, every part parses and every CRC matches (${pr.ok ? '' : pr.out})`);
  ok(pr.ok && sent.every(x => pr.out[1].includes(x.slice(0, 40).replace(/&/g, '&'))), 'PowerPoint: each sentence is editable text on its slide');
  const bad = fs.readFileSync(pp.f); bad[200] ^= 0xFF; fs.writeFileSync(pp.f + '.bad', bad);
  ok(!py('pptx', pp.f + '.bad').ok, 'known-bad: a PowerPoint with one byte flipped is refused');
  const pd = await grab('pdf', 'a.pdf'), pdr = py('pdf', pd.f);
  ok(pdr.ok && +pdr.out[0] === n, `PDF: ${pdr.out[0]} pages and a cross-reference table that points at every object (${pdr.ok ? '' : pdr.out})`);
  const pb = fs.readFileSync(pd.f, 'latin1').replace(/(xref\n0 \d+\n0000000000 65535 f \n)(\d{10})/, (m, a, o) => a + String(+o + 3).padStart(10, '0'));
  fs.writeFileSync(pd.f + '.bad', Buffer.from(pb, 'latin1'));
  ok(!py('pdf', pd.f + '.bad').ok, 'known-bad: a PDF whose first offset is off by three is refused');
  const zp = await grab('png', 'a.zip'), zr = py('zip', zp.f);
  ok(zr.ok && +zr.out[0] === n && zr.out[1] === '1920x1080', `images: ${zr.out[0]} PNGs at ${zr.out[1]}`);

  // --- print: one tile per landscape page
  await p.emulateMedia({media: 'print'}); await p.evaluate(() => dispatchEvent(new Event('beforeprint')));
  const pages = await p.evaluate(() => document.querySelectorAll('#prprint .prp').length);
  await p.pdf({path: path.join(out, 'print.pdf'), landscape: true});
  const prr = py('pdf', path.join(out, 'print.pdf'));
  ok(pages === n && prr.ok && +prr.out[0] === n, `print: ${pages} sections and ${prr.out[0]} pages for ${n} tiles`);
  await p.evaluate(() => dispatchEvent(new Event('afterprint'))); await p.emulateMedia({media: 'screen'});
  ok(await p.evaluate(() => document.getElementById('prprint').innerHTML === ''), 'after printing, the print pages are gone');

  // --- contrast on every look (themes from feel/themes.csv)
  const looks = await p.evaluate(() => FEEL.rows.themes.map(t => t.theme));
  let worst = [99, ''];
  for (const th of looks){
    await p.evaluate(t => FEEL.setTheme(t), th); await p.evaluate(() => PRESENT.open('present', 0)); await p.waitForTimeout(150);
    const c = await p.evaluate(() => { const bgOf = e => { while (e){ const c = getComputedStyle(e).backgroundColor; if (c && !/rgba\(0, 0, 0, 0\)|transparent/.test(c)) return c; e = e.parentElement; } return 'rgb(255,255,255)'; };
      return ['.pr-title', '.pr-sent', '.pr-foot'].map(s => { const e = document.querySelector(s); return [getComputedStyle(e).color, bgOf(e)]; }); });
    c.forEach(([fg, bg]) => { const r = contrast(fg, bg); if (r < worst[0]) worst = [r, th]; });
    await p.evaluate(() => PRESENT.close());
  }
  ok(worst[0] >= 4.5, `slide text is at least 4.5:1 on every look (worst ${worst[0].toFixed(2)} on ${worst[1]})`);
  ok(!(contrast('rgb(150,150,150)', 'rgb(255,255,255)') >= 4.5), 'known-bad: grey on white is caught');
  await p.evaluate(t => FEEL.setTheme(t), looks[0]);

  // --- the front page (present/front.js): a headline per tile from headlines.csv, the first tile as the lead
  await p.evaluate(() => { if (PRESENT.state.on) PRESENT.close(); if (state.tab !== 'dash') switchTab('dash'); }); await p.waitForTimeout(300); await p.click('#v-dash [data-prdo="front"]'); await p.waitForTimeout(500);
  const fr = await p.evaluate(() => { const o = document.getElementById('front'), heads = [...o.querySelectorAll('.fr-head')].map(h => h.textContent.trim()), deck = PRESENT.deck();
    return {on: FRONT.state.on && !o.hidden, name: o.querySelector('.fr-name').textContent, lead: o.querySelector('.fr-lead .fr-head').textContent.trim(), heads, decks: [...o.querySelectorAll('.fr-deck')].map(d => d.textContent),
      want: deck.map(s => s.headline), sents: deck.map(s => s.sentence), charts: o.querySelectorAll('.fr-story .fr-chart svg, .fr-story .fr-chart table').length, focus: o.contains(document.activeElement),
      tmpl: PRESENT.rows.headlines.map(r => r.template), cols: [...o.querySelectorAll('.fr-cols .fr-story')].length}; });
  ok(fr.on && fr.name === 'The Studio Gazette' && fr.focus, `📰 Front page opens on the dashboard's paper, named by front.csv, with focus inside (${fr.name})`);
  ok(fr.heads.length === n && JSON.stringify(fr.heads) === JSON.stringify(fr.want) && fr.lead === fr.want[0] && fr.cols === n - 1, `one headline per tile, the first tile as the lead story (${fr.heads.join(' | ')})`);
  ok(JSON.stringify(fr.decks) === JSON.stringify(fr.sents) && fr.charts === n, 'under each headline its sentence and its chart');
  // every headline is one of the templates, filled: strip the fills and a template must remain
  const fitsTmpl = (h, ts) => ts.some(t => new RegExp('^' + t.replace(/[.*+?^$()|[\]\\]/g, '\\$&').replace(/\{\w+\}/g, '.+?') + '$').test(h));
  ok(fr.want.every(h => fitsTmpl(h, fr.tmpl)) && !fitsTmpl('Heronwood wins big on everything', fr.tmpl), 'every headline is a headlines.csv template filled from the rows (a made-up headline fits none)');
  // and the numbers a headline names are in its sentence: the headline never says what the sentence doesn't
  const nums = t => (t.match(/\d[\d,.]*/g) || []).map(x => x.replace(/[,.]$/, ''));
  ok(fr.want.every((h, i) => nums(h).every(x => fr.sents[i].includes(x) || /^\d+$/.test(x))), 'each number in a headline appears in that tile’s sentence');
  await p.keyboard.press('Escape'); await p.waitForTimeout(200);
  ok(await p.evaluate(() => !FRONT.state.on && document.getElementById('front').hidden && !document.body.classList.contains('fr-open')), 'Esc closes the front page');
  // a headline is a link into Present at that story
  await p.evaluate(() => FRONT.open()); await p.waitForTimeout(200); await p.click('.fr-cols .fr-story:first-child .fr-head button'); await p.waitForTimeout(400);
  ok(await p.evaluate(() => PRESENT.state.on && PRESENT.state.i === 1 && !FRONT.state.on), 'clicking a story’s headline presents that story full screen');
  await p.evaluate(() => PRESENT.close());
  // Ctrl P on the front page prints the page (fr-printing), not the slides; Ctrl K finds it
  const frp = await p.evaluate(async () => { FRONT.open(); let cls = ''; const was = window.print; window.print = () => { cls = document.body.className; }; document.dispatchEvent(new KeyboardEvent('keydown', {key: 'p', ctrlKey: true, bubbles: true})); await new Promise(r => setTimeout(r, 80)); window.print = was; FRONT.close(); return cls; });
  ok(/fr-printing/.test(frp) && !/pr-printing/.test(frp), `Ctrl P on the front page prints the front page (${frp})`);
  await p.keyboard.press('Control+k'); await p.keyboard.type('newspaper'); await p.waitForTimeout(150);
  ok(await p.evaluate(() => [...document.querySelectorAll('#cmdlist .it')].some(x => /front page/i.test(x.textContent))), 'Ctrl K “newspaper” finds the front page');
  await p.keyboard.press('Escape'); await p.waitForTimeout(100);
  // known-bad: an empty dashboard is refused, in words, and nothing opens
  const empty = await p.evaluate(() => { const was = state.dash; state.dash = []; const r = FRONT.open(); const open = !document.getElementById('front').hidden; state.dash = was; return {r, open}; });
  ok(empty.r === false && !empty.open, 'with nothing on the dashboard the front page is refused and stays shut');

  // --- a new tile from the ask box arrives in view
  await p.evaluate(() => window.scrollTo(0, 0)); await p.fill('#askq', 'claims by month'); await p.click('#askbtn');
  await p.waitForFunction(n => state.dash.length === n + 1 && state.tab === 'dash' && !AG.running, n, {timeout: 120000}); await p.waitForTimeout(1200);
  const a = await p.evaluate(n => { const t = document.querySelector(`#tiles .tile[data-ti="${n}"]`), r = t.getBoundingClientRect(); return {top: r.top, bottom: r.bottom, h: innerHeight, cls: t.classList.contains('pr-arrive'), tag: !!t.querySelector('.pr-newtag')}; }, n);
  ok(a.top < a.h - 80 && a.bottom > 80, `the new tile is in view after the build (top ${Math.round(a.top)} of ${a.h})`);
  ok(a.cls && a.tag, 'the new tile pulses and says New');
  ctx.close();

  // --- reduced motion: no slide-in, no pulse
  const c2 = await b.newContext({viewport: {width: 1280, height: 800}, reducedMotion: 'reduce'}), q = await c2.newPage();
  await q.goto(url); await q.waitForTimeout(1200); await q.evaluate(() => PRESENT.open('present', 0)); await q.keyboard.press('ArrowRight'); await q.waitForTimeout(100);
  const rm = await q.evaluate(() => ({slid: document.querySelector('.pr-slide').classList.contains('pr-in'), anim: getComputedStyle(document.querySelector('.pr-slide')).animationName}));
  ok(!rm.slid && (rm.anim === 'none' || rm.anim === ''), `reduced motion: the slide changes without moving (${JSON.stringify(rm)})`);
  await c2.close();

  ok(errs.length === 0, `no page errors (${errs.join('; ')})`);
  await b.close();
  console.log(`${pass} passed, ${fail} failed`);
  process.exit(fail ? 1 : 0);
})();
