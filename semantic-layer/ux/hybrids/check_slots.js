// node check_slots.js [gallery.html]
// For every entry with slots: change one slot at a time to each of its options and render it.
// Fails if a render throws, draws nothing, draws exactly what the default drew (the piece did nothing),
// or a refusal has no reason. Also checks the default recipe is accepted by fits().
const {chromium} = require('playwright');
const path = require('path');
const [,, page = path.join(__dirname, 'gallery.html'), only] = process.argv;
(async () => {
  const b = await chromium.launch({executablePath: process.env.CHROME || '/usr/bin/google-chrome'});
  const p = await b.newPage({viewport: {width: 1360, height: 900}});
  const errs = []; p.on('pageerror', e => errs.push('page: ' + e.message));
  await p.goto('file://' + path.resolve(page)); await p.waitForTimeout(800);
  const res = await p.evaluate(async (only) => {
    const K = HK, out = [], frame = () => new Promise(r => requestAnimationFrame(() => requestAnimationFrame(r)));
    const draw = async (h, r, w) => {
      const d = document.createElement('div'); d.style.cssText = `position:absolute;left:-5000px;top:0;width:${w}px;height:${+h.height || 420}px`;
      document.body.appendChild(d); let html = '', err = null;
      try { h.render(d, K, r); await frame(); await new Promise(z => setTimeout(z, 700)); html = d.innerHTML.replace(/\s+/g, ' '); } catch (e) { err = String(e && e.stack || e).slice(0, 300); }
      d.remove(); return {html, err};
    };
    for (const h of HYBRIDS) {
      if (only && h.id !== only) continue;
      if (!h.slots) { out.push({id: h.id, msg: 'no slots (v1 entry)'}); continue; }
      const def = h.fits && h.fits(h.recipe, K);
      if (def) out.push({id: h.id, msg: 'default recipe refused: ' + def.why});
      const base = await draw(h, h.recipe, 900);
      if (base.err) { out.push({id: h.id, msg: 'default throws: ' + base.err}); continue; }
      let n = 0;
      for (const s of h.slots) {
        const cur = K.get(h.recipe, s.path);
        if (!s.options.some(o => JSON.stringify(o) === JSON.stringify(cur))) out.push({id: h.id, msg: `${s.path}: default ${JSON.stringify(cur)} is not among its options`});
        for (const o of s.options) {
          if (JSON.stringify(o) === JSON.stringify(cur)) continue;
          const r = K.set(h.recipe, s.path, o), ref = h.fits && h.fits(r, K); n++;
          if (ref) { if (!ref.why) out.push({id: h.id, msg: `${s.path}=${o}: refused without a reason`}); if (ref.fix && h.fits(K.set(r, ref.fix.path, ref.fix.value), K)) out.push({id: h.id, msg: `${s.path}=${o}: its fix is refused too`}); continue; }
          for (const w of [900, 380]) {
            const d = await draw(h, r, w);
            if (d.err) out.push({id: h.id, msg: `${s.path}=${o} @${w}: throws ${d.err}`});
            else if (!/<(svg|canvas)/.test(d.html) || d.html.length < 200) out.push({id: h.id, msg: `${s.path}=${o} @${w}: drew nothing`});
            else if (w === 900 && d.html === base.html) out.push({id: h.id, msg: `${s.path}=${o}: drew the same as the default`});
          }
        }
      }
      out.push({id: h.id, ok: n});
    }
    return out;
  }, only);
  let bad = 0;
  for (const r of res) { if (r.ok != null) console.log(`${r.id}: ${r.ok} piece changes tried`); else { console.log(`  ${r.id}: ${r.msg}`); if (!/v1 entry/.test(r.msg)) bad++; } }
  errs.forEach(e => { console.log('  ' + e); bad++; });
  console.log(bad ? `${bad} problems` : 'all piece changes draw');
  await b.close(); process.exit(bad ? 1 : 0);
})();
