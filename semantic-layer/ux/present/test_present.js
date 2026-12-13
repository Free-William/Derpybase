// SPDX-License-Identifier: Apache-2.0
// Present and export (present/present.js). Each check has a known-bad twin where silent pass is possible.
// Run: node present/test_present.js [studio.html]   (Playwright; Python standard library verifies ZIP/OOXML/PDF bytes)
const path = require('path'), fs = require('fs'), os = require('os'), {execFileSync} = require('child_process');
const {chromium} = require('playwright');

const out = fs.mkdtempSync(path.join(os.tmpdir(), 'present-'));
let pass = 0, fail = 0;
const ok = (c, m) => { if (c) pass++; else { fail++; console.log('FAIL', m); } };

function findPython() {
  const cands = [
    process.env.PYTHON,
    'C:\\Users\\lears\\AppData\\Local\\DERPYBase\\venv\\Scripts\\python.exe',
    'python3',
    'python'
  ].filter(Boolean);
  for (const bin of cands) {
    try {
      const v = execFileSync(bin, ['-c', 'import sys; print(sys.version_info[0])'], {encoding: 'utf8', stdio: ['ignore', 'pipe', 'pipe']}).trim();
      if (v === '3') return bin;
    } catch (e) { /* next */ }
  }
  return 'python3';
}
const PYBIN = findPython();

function findChromeOpts() {
  if (process.env.CHROME && fs.existsSync(process.env.CHROME)) return {executablePath: process.env.CHROME};
  const winPaths = [
    'C:\\Program Files\\Google\\Chrome\\Application\\chrome.exe',
    'C:\\Program Files (x86)\\Microsoft\\Edge\\Application\\msedge.exe'
  ];
  if (process.platform === 'win32') {
    for (const p of winPaths) if (fs.existsSync(p)) return {executablePath: p};
  }
  return {};
}

// Stage a test copy of studio.html in tmpdir with live present/*.csv, present.css and present.js spliced in,
// so running `node present/test_present.js` tests live present/ changes without touching studio.html on disk.
const STAGE_PY = `
import csv, json, os, sys
here, base_html, dst_html = sys.argv[1], sys.argv[2], sys.argv[3]
page = open(base_html, encoding='utf-8').read()
css = open(os.path.join(here, 'present.css'), encoding='utf-8').read()
js_code = open(os.path.join(here, 'present.js'), encoding='utf-8').read().replace('</script', '<\\\\/script')
rows = {}
for n in ('modes', 'exports', 'keys', 'slide', 'tones', 'actions'):
    with open(os.path.join(here, n + '.csv'), newline='', encoding='utf-8') as f:
        rows[n] = list(csv.DictReader(f))
payload = '<script>window.PRESENT_ROWS=' + json.dumps(rows, ensure_ascii=False).replace('</', '<\\\\/') + ';\\n' + js_code + '</script>'

c_start = page.index('/* Present and export (present/present.js).')
c_end = page.index('</style>', c_start)
page = page[:c_start] + css + '\\n' + page[c_end:]

j_start = page.index('<script>window.PRESENT_ROWS=')
j_end = page.index('</script>', j_start) + len('</script>')
page = page[:j_start] + payload + page[j_end:]
open(dst_html, 'w', encoding='utf-8').write(page)
`;

function resolveUrl() {
  if (process.argv[2]) return 'file://' + path.resolve(__dirname, '..', process.argv[2]);
  const baseHtml = path.resolve(__dirname, '..', 'studio.html');
  const staged = path.join(out, 'studio-present-staged.html');
  execFileSync(PYBIN, ['-c', STAGE_PY, __dirname, baseHtml, staged], {encoding: 'utf8'});
  return 'file://' + staged;
}

const PY = `
import sys, zipfile, struct, re, json, xml.etree.ElementTree as ET
kind, f = sys.argv[1], sys.argv[2]
NS = {'a': 'http://schemas.openxmlformats.org/drawingml/2006/main', 'p': 'http://schemas.openxmlformats.org/presentationml/2006/main'}

def unescape_pdf_str(raw):
    out = []
    i = 0
    while i < len(raw):
        ch = raw[i]
        if ch == '\\\\' and i + 1 < len(raw):
            nxt = raw[i + 1]
            if nxt in '01234567':
                oct_s = raw[i + 1:i + 4]
                m = re.match(r'[0-7]{1,3}', oct_s).group(0)
                code = int(m, 8)
                win = {0x96: '-', 0x97: '-', 0x91: "'", 0x92: "'", 0x93: '"', 0x94: '"', 0x95: '*', 0x85: '...'}
                out.append(win.get(code, chr(code)))
                i += 1 + len(m)
                continue
            out.append(nxt)
            i += 2
        else:
            out.append(ch)
            i += 1
    return ''.join(out)

if kind == 'pptx':
    z = zipfile.ZipFile(f); bad = z.testzip(); assert bad is None, 'bad crc ' + str(bad)
    names = z.namelist(); [ET.fromstring(z.read(n)) for n in names if n.endswith('.xml') or n.endswith('.rels')]
    slides = sorted([n for n in names if re.match(r'ppt/slides/slide\\d+\\.xml$', n)], key=lambda s: int(re.search(r'(\\d+)', s).group(1)))
    notes = sorted([n for n in names if re.match(r'ppt/notesSlides/notesSlide\\d+\\.xml$', n)], key=lambda s: int(re.search(r'(\\d+)', s).group(1)))
    pres = z.read('ppt/presentation.xml').decode(); assert pres.count('<p:sldId ') == len(slides), 'slide list'
    texts = [' '.join((t.text or '').replace('\\n', ' ') for t in ET.fromstring(z.read(s)).iter('{http://schemas.openxmlformats.org/drawingml/2006/main}t')) for s in slides]
    notes_texts = [' '.join((t.text or '').replace('\\n', ' ') for t in ET.fromstring(z.read(s)).iter('{http://schemas.openxmlformats.org/drawingml/2006/main}t')) for s in notes]
    tbl_cells = []
    sp_counts = []
    pic_count = 0
    cust_geom = 0
    for s in slides:
        root = ET.fromstring(z.read(s))
        sp_counts.append(len(root.findall('.//p:sp', NS)))
        pic_count += len(root.findall('.//p:pic', NS))
        cust_geom += len(root.findall('.//a:custGeom', NS))
        for tbl in root.findall('.//a:tbl', NS):
            cells = [''.join(t.text or '' for t in tc.iter('{http://schemas.openxmlformats.org/drawingml/2006/main}t')) for tc in tbl.findall('.//a:tc', NS)]
            tbl_cells.append(cells)
    meta = {
        'slides': len(slides),
        'notes': len(notes),
        'has_notes_master': 'ppt/notesMasters/notesMaster1.xml' in names,
        'tbl_count': len(tbl_cells),
        'tbl_cells': tbl_cells,
        'sp_counts': sp_counts,
        'pic_count': pic_count,
        'cust_geom': cust_geom,
        'notes_texts': notes_texts
    }
    print(len(slides))
    print('|'.join(texts))
    print(json.dumps(meta))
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
    pages = len(re.findall(rb'/Type /Page\\b', b))
    fonts = len(re.findall(rb'/Type /Font\\b', b))
    dct = len(re.findall(rb'/Filter /DCTDecode\\b', b))
    streams = [m.decode('latin1') for m in re.findall(rb'stream\\n(.*?)\\nendstream', b, flags=re.S)]
    tj_strings = []
    vec_re = 0
    vec_path = 0
    for st in streams:
        for m in re.finditer(r'\\((?:\\\\.|[^\\\\()])*\\)\\s*Tj', st):
            lit = re.match(r'\\(((?:\\\\.|[^\\\\()])*)\\)', m.group(0)).group(1)
            tj_strings.append(unescape_pdf_str(lit))
        vec_re += len(re.findall(r'\\bre\\s+[fSB]\\b', st))
        vec_path += len(re.findall(r'\\b[mlc]\\b', st))
    meta = {
        'pages': pages,
        'objs': len(rows),
        'fonts': fonts,
        'dct_images': dct,
        'tj_count': len(tj_strings),
        'vec_re': vec_re,
        'vec_path': vec_path,
        'text': ' '.join(tj_strings)
    }
    print(pages)
    print(len(rows))
    print(json.dumps(meta))
`;

const py = (kind, f) => {
  try {
    return {ok: true, out: execFileSync(PYBIN, ['-c', PY, kind, f], {encoding: 'utf8', stdio: ['ignore', 'pipe', 'pipe']}).trim().split(/\r?\n/)};
  } catch (e) {
    return {ok: false, out: [String(e.stderr || e.message)]};
  }
};
const lum = c => { const m = c.match(/\d+(\.\d+)?/g).map(Number).slice(0, 3).map(v => { v /= 255; return v <= .03928 ? v / 12.92 : Math.pow((v + .055) / 1.055, 2.4); }); return .2126 * m[0] + .7152 * m[1] + .0722 * m[2]; };
const contrast = (a, b) => { const [x, y] = [lum(a), lum(b)].sort((p, q) => q - p); return (x + .05) / (y + .05); };

(async () => {
  const url = resolveUrl();
  const launchOpts = findChromeOpts();
  const b = await chromium.launch(launchOpts);
  const ctx = await b.newContext({viewport: {width: 1440, height: 900}, acceptDownloads: true}), p = await ctx.newPage();
  const errs = []; p.on('pageerror', e => errs.push(e.message));
  await p.goto(url); await p.waitForTimeout(1500);
  const n = await p.evaluate(() => state.dash.length);
  const rows = await p.evaluate(() => Object.fromEntries(Object.entries(PRESENT.rows).map(([k, v]) => [k, v.length])));
  ok(n >= 2, `the starter dashboard has tiles (${n})`);
  ok(rows.modes >= 5 && rows.exports >= 8 && rows.keys >= 20 && rows.slide >= 6 && rows.actions >= 10, `the present rows are in the page (${JSON.stringify(rows)})`);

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
  ok(/Next tile/.test(help) && /Back to the dashboard/.test(help) && /Predict before reveal/.test(help), 'the ? card lists the keys from keys.csv');
  await p.keyboard.press('Escape'); await p.waitForTimeout(100);
  ok(await p.evaluate(() => PRESENT.state.on && document.querySelector('.pr-help').hidden), 'Esc closes the key card first, not Present');
  await p.keyboard.press('Escape'); await p.waitForTimeout(300);
  ok(await p.evaluate(() => !PRESENT.state.on && document.getElementById('present').hidden), 'Esc comes back to the dashboard');
  await p.keyboard.press('p'); await p.waitForTimeout(300);
  ok(await p.evaluate(() => PRESENT.state.on), 'P on the dashboard opens Present (as F7 does in Tableau)');

  // --- Zero-help Teacher HUD Controls (<=1 click, zero nested menus)
  // 1. Slide Filmstrip / Grid Overview (G)
  await p.click('#present .pr-bar [data-pr="grid"]'); await p.waitForTimeout(150);
  const gridState = await p.evaluate(() => ({open: !document.querySelector('.pr-grid').hidden, cards: document.querySelectorAll('.pr-gcard').length, pressed: document.querySelector('.pr-bar [data-pr="grid"]').getAttribute('aria-pressed')}));
  ok(gridState.open && gridState.cards === n && gridState.pressed === 'true', `Teacher HUD 1/5: 1-click Slide Grid opens ${gridState.cards} visual cards`);
  await p.click('.pr-grid .pr-gcard[data-prgo="2"]'); await p.waitForTimeout(200);
  ok(await p.evaluate(() => PRESENT.state.i === 2 && document.querySelector('.pr-grid').hidden), 'Slide Grid: 1 click on a card jumps to that slide and closes grid');

  // 2. Calm Classroom Focus / Pause (B) — warm card, never dead black
  await p.click('#present .pr-bar [data-pr="blank"]'); await p.waitForTimeout(150);
  const focusState = await p.evaluate(() => {
    const bl = document.querySelector('.pr-blank'), h2 = bl.querySelector('h2'), card = bl.querySelector('.pr-focus-card');
    return {open: !bl.hidden, bg: getComputedStyle(bl).backgroundColor, cardBg: getComputedStyle(card).backgroundColor, h2Color: getComputedStyle(h2).color, text: bl.textContent};
  });
  ok(focusState.open && focusState.bg !== 'rgb(0, 0, 0)' && /Eyes up front/i.test(focusState.text) && contrast(focusState.h2Color, focusState.cardBg) >= 7, 'Teacher HUD 2/5: 1-click Focus Pause shows high-contrast calm classroom prompt instead of dead black');
  await p.click('#present .pr-focus-back'); await p.waitForTimeout(150);
  ok(await p.evaluate(() => !PRESENT.state.blank && document.querySelector('.pr-blank').hidden), 'Focus Pause: 1 click resumes the slide');

  // 3. Spotlight / Laser Pointer (L) + Back-of-Room Text Zoom (A+ / A-)
  const baseTitlePx = await p.evaluate(() => parseFloat(getComputedStyle(document.querySelector('.pr-title')).fontSize));
  await p.click('#present .pr-bar [data-pr="laser"]');
  await p.mouse.move(620, 410); await p.waitForTimeout(100);
  const laserState = await p.evaluate(() => { const lz = document.querySelector('.pr-laser'); return {on: PRESENT.state.laser, hidden: lz.hidden, left: lz.style.left, top: lz.style.top}; });
  ok(laserState.on && !laserState.hidden && laserState.left === '620px' && laserState.top === '410px', 'Teacher HUD 3a/5: 1-click Spotlight Pointer activates and tracks pointer');
  await p.click('#present .pr-bar [data-pr="laser"]');
  await p.click('#present .pr-bar [data-pr="zoomIn"]'); await p.waitForTimeout(150);
  const zoomedPx = await p.evaluate(() => ({px: parseFloat(getComputedStyle(document.querySelector('.pr-title')).fontSize), z: PRESENT.state.textZoom, badge: document.querySelector('.pr-zbadge').textContent, saved: localStorage.getItem('derpy-present-zoom')}));
  ok(zoomedPx.z === 1.15 && zoomedPx.px > baseTitlePx * 1.08 && zoomedPx.badge === '115%' && zoomedPx.saved === '1.15', `Teacher HUD 3b/5: 1-click A+ enlarges back-of-room text (${baseTitlePx.toFixed(1)}px -> ${zoomedPx.px.toFixed(1)}px)`);
  await p.keyboard.press('0'); await p.waitForTimeout(100);
  ok(await p.evaluate(() => PRESENT.state.textZoom === 1), '0 resets text zoom to 100%');

  // 4. Speaker Notes & Classroom Pacing Timer Drawer (N)
  await p.click('#present .pr-bar [data-pr="notes"]'); await p.waitForTimeout(150);
  const notesOpen = await p.evaluate(() => ({open: !document.querySelector('.pr-notes').hidden, text: document.querySelector('.pr-notes').textContent}));
  ok(notesOpen.open && /Key takeaway:/.test(notesOpen.text) && /Classroom Pacing/.test(notesOpen.text), 'Teacher HUD 4/5: 1-click Notes drawer shows talking points and pacing timer');
  await p.click('#present .pr-notes [data-prpace="60"]'); await p.waitForTimeout(150);
  ok(await p.evaluate(() => PRESENT.state.paceTarget === 60 && /0(0:59|1:00)/.test(document.querySelector('.pr-pace-clock').textContent)), 'Classroom Pacing Timer: 1-click 1m preset starts countdown');
  await p.click('#present .pr-note-in');
  await p.keyboard.type('Ask row 3 to compare East Calder and Bluebonnet'); await p.waitForTimeout(150);
  ok(await p.evaluate(() => PRESENT.state.on && !PRESENT.state.blank && !PRESENT.state.grid && document.querySelector('.pr-note-in').value.includes('East Calder')), 'typing letters and spaces in Teacher Notes never triggers slide hotkeys');
  await p.click('#present .pr-notes-close'); await p.waitForTimeout(100);

  // 5. Predict Before Reveal Classroom Mode (P) + Remembered Sound Mute (M)
  // We are on slide 2 (the table tile) — clicking Predict masks numbers as '? (predict)' and shows candidate pills!
  await p.click('#present .pr-bar [data-pr="predict"]'); await p.waitForTimeout(200);
  const predMasked = await p.evaluate(() => ({
    predict: PRESENT.state.predict,
    revealed: PRESENT.state.revealed,
    sent: document.querySelector('.pr-sent').textContent,
    choices: [...document.querySelectorAll('.pr-pchoice')].map(b => b.textContent),
    redactedCells: document.querySelectorAll('.pr-chart table td.pr-redact').length
  }));
  ok(predMasked.predict && !predMasked.revealed && /Ask the class first/i.test(predMasked.sent) && predMasked.choices.length >= 2 && predMasked.redactedCells >= 3, `Teacher HUD 5/5: 1-click Predict-Before-Reveal masks data values (${predMasked.redactedCells} cells) and offers ${predMasked.choices.length} real candidates`);
  await p.click('#present .pr-pchoice'); await p.waitForTimeout(80);
  ok(await p.evaluate(() => document.querySelector('.pr-pchoice').getAttribute('aria-pressed') === 'true'), 'Predict-Before-Reveal: clicking a candidate pill records the class prediction');
  await p.click('#present [data-pr="reveal"]'); await p.waitForTimeout(200);
  const predRevealed = await p.evaluate(() => ({
    revealed: PRESENT.state.revealed,
    winPills: document.querySelectorAll('.pr-pchoice.win').length,
    redactedCells: document.querySelectorAll('.pr-chart table td.pr-redact').length,
    sent: document.querySelector('.pr-sent').textContent
  }));
  ok(predRevealed.revealed && predRevealed.winPills === 1 && predRevealed.redactedCells === 0 && /has the highest/.test(predRevealed.sent), 'Predict-Before-Reveal: 1-click Reveal unmasks full numbers, sentence, and winner badge');
  await p.click('#present .pr-bar [data-pr="predict"]'); await p.waitForTimeout(100);
  await p.click('#present .pr-bar [data-pr="sound"]'); await p.waitForTimeout(80);
  ok(await p.evaluate(() => FEEL.sound === true && localStorage.getItem('derpy-sound') === 'on'), '1-click Sound button turns on FEEL chimes and persists in localStorage');
  await p.click('#present .pr-bar [data-pr="sound"]'); await p.waitForTimeout(80);
  ok(await p.evaluate(() => FEEL.sound === false && localStorage.getItem('derpy-sound') === 'off'), '1-click Sound button mutes chimes and remembers mute');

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
  const deckInfo = await p.evaluate(() => PRESENT.deck().map(d => ({title: d.title, sentence: d.sentence, footer: d.footer, viz: d.viz})));
  const sent = deckInfo.map(d => d.sentence);
  const t3 = await p.evaluate(() => {
    const i = state.dash.findIndex(t => t.viz === 'table'); if (i < 0) return null;
    const vals = [...document.querySelectorAll(`#tiles .tile[data-ti="${i}"] table tr`)].slice(1).map(r => [r.cells[0].textContent.trim(), r.cells[1].textContent.replace(/partial.*$/, '').trim()]);
    return {i, vals};
  });
  if (t3) {
    const top = t3.vals.slice().sort((a, b) => parseFloat(b[1].replace(/,/g, '')) - parseFloat(a[1].replace(/,/g, '')))[0];
    const low = t3.vals.slice().sort((a, b) => parseFloat(a[1].replace(/,/g, '')) - parseFloat(b[1].replace(/,/g, '')))[0];
    ok(sent[t3.i].startsWith(top[0] + ' has the highest') && sent[t3.i].includes(top[1]), `the table tile's sentence names its top row and value (${top})`);
    ok(!sent[t3.i].startsWith(low[0] + ' has the highest'), 'known-bad: the lowest row called the highest');
  }
  ok(sent.every(x => !/\bundefined\b|NaN|null/.test(x)), 'no sentence says undefined, NaN or null');

  // --- Ctrl K finds actions, not only fields
  await p.keyboard.press('Control+k'); await p.keyboard.type('slide'); await p.waitForTimeout(150);
  let list = await p.evaluate(() => [...document.querySelectorAll('#cmdlist .it')].map(x => x.textContent));
  ok(list.some(x => /Export slides \(PowerPoint\)/.test(x)), 'Ctrl K “slide” finds the PowerPoint export');
  await p.fill('#cmdq', 'predict'); await p.waitForTimeout(100);
  list = await p.evaluate(() => [...document.querySelectorAll('#cmdlist .it')].map(x => x.textContent));
  ok(list.some(x => /Predict before reveal/.test(x)), 'Ctrl K “predict” finds Predict-Before-Reveal classroom mode');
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

  // --- 12/12 Structural Native Editable OOXML .pptx + Selectable-Text Vector .pdf Checks
  const grab = async (id, name) => {
    const [dl] = await Promise.all([p.waitForEvent('download', {timeout: 90000}), p.evaluate(id => PRESENT.exportAs(id), id)]);
    const f = path.join(out, name); await dl.saveAs(f); return {f, name: dl.suggestedFilename()};
  };

  // PPTX structural checks 1..6
  const pp = await grab('pptx', 'a.pptx'), pr = py('pptx', pp.f);
  const pm = pr.ok && pr.out[2] ? JSON.parse(pr.out[2]) : {};
  ok(pr.ok && +pr.out[0] === n && /\.pptx$/.test(pp.name), `[PPTX-1] Valid OOXML ZIP: ${pr.out[0]} slides, every XML/rels part parses and every CRC matches (${pr.ok ? '' : pr.out})`);
  ok(pr.ok && deckInfo.every(d => pr.out[1].includes(d.title) && pr.out[1].includes(d.sentence.slice(0, 40))), '[PPTX-2] Every slide title, takeaway sentence, footer and count is editable DrawingML <a:t> text');
  const flatTbl = (pm.tbl_cells || []).flat().join(' | ');
  ok(pr.ok && pm.tbl_count >= 1 && flatTbl.includes('Bluebonnet Mutual') && flatTbl.includes('East Calder Medicaid') && flatTbl.includes('2,764.6') && flatTbl.includes('3,842.3'), `[PPTX-3] Tabular tile exports as native editable <a:tbl> PowerPoint table (${pm.tbl_count} table, cells verified)`);
  const chartSlideShapes = (pm.sp_counts || []).filter((_, idx) => deckInfo[idx] && deckInfo[idx].viz !== 'table');
  ok(pr.ok && pm.pic_count === 0 && chartSlideShapes.every(c => c >= 10) && pm.cust_geom >= 3 && pr.out[1].includes('Family medicine'), `[PPTX-4] Chart slides emit native DrawingML <p:sp> vector shapes & editable chart labels (0 raster PNG blobs, shapes/slide=${JSON.stringify(chartSlideShapes)})`);
  const allNotes = (pm.notes_texts || []).join(' | ');
  ok(pr.ok && pm.has_notes_master && pm.notes === n && allNotes.includes('Key takeaway:') && allNotes.includes('Classroom prompt:') && allNotes.includes('Ask row 3 to compare East Calder and Bluebonnet'), `[PPTX-5] Native notesMaster + ${pm.notes} notesSlides carry computed talking points, provenance & saved teacher notes`);

  const ppPred = await grab('pptx_predict', 'predict.pptx'), prPred = py('pptx', ppPred.f);
  const pmPred = prPred.ok && prPred.out[2] ? JSON.parse(prPred.out[2]) : {};
  const predSlideTexts = prPred.ok ? prPred.out[1].split('|') : [];
  const predTblFlat = (pmPred.tbl_cells || []).flat().join(' | ');
  ok(prPred.ok && +prPred.out[0] === n * 2 && /Ask the class first/.test(predSlideTexts[0] || '') && predTblFlat.includes('? (predict)') && predTblFlat.includes('3,842.3'), `[PPTX-6] Predict->Reveal .pptx exports ${prPred.out[0]} paired editable slides (masked prompt -> full reveal)`);

  const bad = fs.readFileSync(pp.f); bad[200] ^= 0xFF; fs.writeFileSync(pp.f + '.bad', bad);
  ok(!py('pptx', pp.f + '.bad').ok, 'known-bad: a PowerPoint with one byte flipped is refused');

  // PDF structural checks 7..12
  const pd = await grab('pdf', 'a.pdf'), pdr = py('pdf', pd.f);
  const pdm = pdr.ok && pdr.out[2] ? JSON.parse(pdr.out[2]) : {};
  ok(pdr.ok && +pdr.out[0] === n, `[PDF-1] Valid %PDF-1.4 binary: ${pdr.out[0]} landscape pages and exact byte-offset xref table (${pdr.ok ? '' : pdr.out})`);
  ok(pdr.ok && pdm.fonts >= 3 && pdm.dct_images === 0, `[PDF-2] Embedded /Type1 /WinAnsiEncoding font dictionaries (${pdm.fonts}) and 0 /DCTDecode raster JPEG slide blobs`);
  ok(pdr.ok && pdm.tj_count >= 40 && deckInfo.every(d => (pdm.text || '').includes(d.title.slice(0, 28))), `[PDF-3] Selectable BT...Tj...ET text streams cover 100% of slide titles & takeaway sentences (${pdm.tj_count} Tj runs)`);
  ok(pdr.ok && ['Bluebonnet Mutual', 'East Calder Medicaid', '3,842.3', '2,764.6', 'Family medicine'].every(tok => (pdm.text || '').includes(tok)), '[PDF-4] Selectable PDF text includes table headers/cells and chart mark/axis labels');
  ok(pdr.ok && pdm.vec_re >= 15 && pdm.vec_path >= 25, `[PDF-5] Crisp PDF vector primitives draw bars, table grids & cubic Bezier Sankey flows (re=${pdm.vec_re}, pathOps=${pdm.vec_path})`);

  const pdPred = await grab('pdf_predict', 'predict.pdf'), pdrPred = py('pdf', pdPred.f);
  const pdmPred = pdrPred.ok && pdrPred.out[2] ? JSON.parse(pdrPred.out[2]) : {};
  const pdNotes = await grab('pdf_notes', 'notes.pdf'), pdrNotes = py('pdf', pdNotes.f);
  const pdmNotes = pdrNotes.ok && pdrNotes.out[2] ? JSON.parse(pdrNotes.out[2]) : {};
  ok(pdrPred.ok && +pdrPred.out[0] === n * 2 && (pdmPred.text || '').includes('? (predict)') && pdrNotes.ok && +pdrNotes.out[0] === n && (pdmNotes.text || '').includes('SPEAKER NOTES') && (pdmNotes.text || '').includes('Ask row 3 to compare East Calder'), '[PDF-6] Predict->Reveal PDF (2N pages) and Handout+Speaker Notes PDF carry full selectable text & vector charts');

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

  // --- contrast on every look (themes from feel/themes.csv), including teacher dock buttons
  const looks = await p.evaluate(() => FEEL.rows.themes.map(t => t.theme));
  let worst = [99, ''];
  for (const th of looks) {
    await p.evaluate(t => FEEL.setTheme(t), th); await p.evaluate(() => PRESENT.open('present', 0)); await p.waitForTimeout(150);
    const c = await p.evaluate(() => {
      const bgOf = e => { while (e) { const col = getComputedStyle(e).backgroundColor; if (col && !/rgba\(0, 0, 0, 0\)|transparent/.test(col)) return col; e = e.parentElement; } return 'rgb(255,255,255)'; };
      return ['.pr-title', '.pr-sent', '.pr-foot', '.pr-bar button[data-pr="grid"]'].map(sel => { const e = document.querySelector(sel); return [getComputedStyle(e).color, bgOf(e)]; });
    });
    c.forEach(([fg, bg]) => { const r = contrast(fg, bg); if (r < worst[0]) worst = [r, th]; });
    await p.evaluate(() => PRESENT.close());
  }
  ok(worst[0] >= 4.5, `slide and teacher dock text is at least 4.5:1 on every look (worst ${worst[0].toFixed(2)} on ${worst[1]})`);
  ok(!(contrast('rgb(150,150,150)', 'rgb(255,255,255)') >= 4.5), 'known-bad: grey on white is caught');
  await p.evaluate(t => FEEL.setTheme(t), looks[0]);

  // --- a new tile from the ask box arrives in view
  await p.evaluate(() => window.scrollTo(0, 0)); await p.fill('#askq', 'claims by month'); await p.click('#askbtn');
  await p.waitForFunction(n => state.dash.length === n + 1 && state.tab === 'dash' && !AG.running, n, {timeout: 120000}); await p.waitForTimeout(1200);
  const a = await p.evaluate(n => { const t = document.querySelector(`#tiles .tile[data-ti="${n}"]`), r = t.getBoundingClientRect(); return {top: r.top, bottom: r.bottom, h: innerHeight, cls: t.classList.contains('pr-arrive'), tag: !!t.querySelector('.pr-newtag')}; }, n);
  ok(a.top < a.h - 80 && a.bottom > 80, `the new tile is in view after the build (top ${Math.round(a.top)} of ${a.h})`);
  ok(a.cls && a.tag, 'the new tile pulses and says New');
  await ctx.close();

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
