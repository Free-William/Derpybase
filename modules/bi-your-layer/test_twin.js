// SPDX-License-Identifier: Apache-2.0
// DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
//
// writers.js against its Python twin, on many random choices. In a real browser (the writers use DOMParser), each case
// approves a random mix of proposals, adds a person's own captions, descriptions, folders and hides (some of them bad
// on purpose: a duplicate caption, a hide on a field a sheet uses, a blank, a rename), writes the files, and twin.py
// applies the same rows with T1b and P1b. Every case must match. Run:
//   python3 your_layer.py build OUT && node test_twin.js OUT [CASES]
const fs = require('fs'), path = require('path'), os = require('os'), {execFileSync} = require('child_process');
const {chromium} = require('playwright');
const OUT = path.resolve(process.argv[2] || 'out'), N = +(process.argv[3] || 40);
const HERE = __dirname;

(async () => {
  const data = JSON.parse(fs.readFileSync(path.join(OUT, 'data.json'), 'utf8'));
  const browser = await chromium.launch();
  const page = await browser.newPage();
  await page.setContent('<!doctype html><title>twin</title>');
  await page.addScriptTag({content: fs.readFileSync(path.join(HERE, 'writers.js'), 'utf8')});
  const cases = await page.evaluate(({data, N}) => {
    let seed = 1;
    const rnd = () => { seed = (seed * 1103515245 + 12345) % 2147483648; return seed / 2147483648; };
    const pick = xs => xs[Math.floor(rnd() * xs.length)];
    const T = data.tableau, PB = data.powerbi, out = [];
    for (let c = 0; c < N; c++) {
      seed = 7919 * (c + 1);
      const p = c === 0 ? 1 : c === 1 ? 0 : rnd();
      const approved = [];
      // whole origins at once, like the page's "take all from ..." buttons, or one by one
      T.proposals.forEach(r => { if (rnd() < p && (r.attr !== 'hidden' || rnd() < 0.5)) approved.push(Object.assign({tool: 'tableau', status: 'approved'}, r)); });
      const fields = T.inv.fields;
      for (let k = 0; k < Math.floor(rnd() * 6); k++) {          // a person's own words
        const f = pick(fields), kind = pick(['caption', 'caption', 'description', 'folder', 'hidden', 'position', 'dup', 'blank']);
        const s = 'field:' + f.name;
        if (kind === 'caption') approved.push({tool: 'tableau', subject: s, attr: 'caption', value: f.name.replace(/_/g, ' ') + ' (mine)', origin: 'person', status: 'approved'});
        if (kind === 'dup') approved.push({tool: 'tableau', subject: s, attr: 'caption', value: 'Paid per Claim', origin: 'person', status: 'approved'});
        if (kind === 'blank') approved.push({tool: 'tableau', subject: s, attr: 'description', value: '   ', origin: 'person', status: 'approved'});
        if (kind === 'description') approved.push({tool: 'tableau', subject: s, attr: 'description', value: 'Written by a person.\nCaveat: invented for the test.', origin: 'person', status: 'approved'});
        if (kind === 'folder') approved.push({tool: 'tableau', subject: s, attr: 'folder', value: pick(['Money', 'Money/Paid', 'People']), origin: 'person', status: 'approved'});
        if (kind === 'hidden') approved.push({tool: 'tableau', subject: s, attr: 'hidden', value: rnd() < 0.7, origin: 'person', status: 'approved'});
        if (kind === 'position') approved.push({tool: 'tableau', subject: s, attr: 'position', value: Math.floor(rnd() * 400), origin: 'person', status: 'approved'});
      }
      if (c % 3 === 2) T.twb_inv.used.forEach(n => approved.push({tool: 'tableau', subject: 'field:' + n, attr: 'hidden', value: true, origin: 'person', status: 'approved'}));   // a hide on a field a sheet uses
      PB.proposals.forEach(r => { if (rnd() < p) approved.push(Object.assign({tool: 'powerbi', status: 'approved'}, r)); });
      const cols = [];
      PB.inv.tables.filter(t => !t.auto_date).forEach(t => { t.columns.forEach(x => cols.push(['column', t.name, x.name])); t.measures.forEach(x => cols.push(['measure', t.name, x.name])); });
      for (let k = 0; k < Math.floor(rnd() * 6); k++) {
        const [kind, tn, n] = pick(cols), s = `${kind}:${tn}[${n}]`, a = pick(['description', 'folder', 'hidden', 'format', 'summarize', 'rename', 'bad']);
        if (a === 'description') approved.push({tool: 'powerbi', subject: s, attr: 'description', value: 'Written by a person.\nTwo lines.', origin: 'person', status: 'approved'});
        if (a === 'folder') approved.push({tool: 'powerbi', subject: s, attr: 'folder', value: pick(['Money', 'Money\\Paid', 'People']), origin: 'person', status: 'approved'});
        if (a === 'hidden') approved.push({tool: 'powerbi', subject: s, attr: 'hidden', value: rnd() < 0.7, origin: 'person', status: 'approved'});
        if (a === 'format') approved.push({tool: 'powerbi', subject: s, attr: 'format', value: '#,0', origin: 'person', status: 'approved'});
        if (a === 'summarize') approved.push({tool: 'powerbi', subject: s, attr: 'summarize', value: pick(['none', 'sum', 'average']), origin: 'person', status: 'approved'});
        if (a === 'rename') approved.push({tool: 'powerbi', subject: s, attr: 'suggested_name', value: 'Nicer', origin: 'person', status: 'approved'});
        if (a === 'bad') approved.push({tool: 'powerbi', subject: s, attr: 'summarize', value: 'often', origin: 'person', status: 'approved'});
      }
      const ta = approved.filter(r => r.tool === 'tableau'), pa = approved.filter(r => r.tool === 'powerbi');
      const tds = YLW.tableau(T.tds, T.inv, ta, T.order), twb = YLW.tableau(T.twb, T.twb_inv, ta, T.order);
      const pb = YLW.tmdl(PB.files, PB.definition, PB.inv, pa);
      const changed = {};
      Object.keys(pb.files).forEach(k => { if (pb.files[k] !== PB.files[k]) changed[k] = pb.files[k]; });
      // the same edits on a copy saved with a byte-order mark and Windows line ends, as Desktop and Git often leave TMDL
      const crlf = {}; Object.keys(changed).filter(k => k.endsWith('.tmdl')).forEach(k => { crlf[k] = [true, '\r\n']; });
      const pbicrlf = YLW.eol(changed, crlf);
      out.push({approved, tds: tds.text || T.tds, twb: twb.text || T.twb, pbi: changed, pbicrlf,
        reps: {tds: tds.rep.refused.length, twb: twb.rep.refused.length, pbi: pb.rep.refused.length}});
    }
    return out;
  }, {data, N});
  await browser.close();
  const dir = fs.mkdtempSync(path.join(os.tmpdir(), 'yl-twin-'));
  cases.forEach((c, i) => {
    const d = path.join(dir, String(i).padStart(3, '0'));
    fs.mkdirSync(d);
    fs.writeFileSync(path.join(d, 'approved.json'), JSON.stringify(c.approved));
    fs.writeFileSync(path.join(d, 'tds.xml'), c.tds);
    fs.writeFileSync(path.join(d, 'twb.xml'), c.twb);
    Object.entries(c.pbi).forEach(([k, v]) => { const p = path.join(d, 'pbi', k); fs.mkdirSync(path.dirname(p), {recursive: true}); fs.writeFileSync(p, v); });
    Object.entries(c.pbicrlf).filter(([k]) => k.endsWith('.tmdl')).forEach(([k, v]) => { const p = path.join(d, 'pbicrlf', k); fs.mkdirSync(path.dirname(p), {recursive: true}); fs.writeFileSync(p, v); });
  });
  const refused = cases.reduce((s, c) => s + c.reps.tds + c.reps.twb + c.reps.pbi, 0);
  console.log(`${cases.length} cases written to ${dir}; the writers refused ${refused} rows in all (bad on purpose, among others)`);
  try {
    process.stdout.write(execFileSync('python3', [path.join(HERE, 'twin.py'), 'check', dir, path.join(OUT, 'base')], {encoding: 'utf8'}));
    console.log(`twin: all ${cases.length} cases match`);
  } catch (e) {
    process.stdout.write(e.stdout || ''); process.stderr.write(e.stderr || '');
    console.log('twin: FAILED'); process.exit(1);
  }
})();
