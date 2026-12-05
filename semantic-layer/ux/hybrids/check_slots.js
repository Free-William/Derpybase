// node check_slots.js [gallery.html] [entry id]
// For every entry with slots:
//  1. one-step walk: change one slot at a time to each of its options and render it (900 and 380 px wide);
//  2. two-step walk: from every accepted one-step recipe, change one more slot (a seeded sample of up to 400 per entry);
//  3. every refusal must give a reason, and applying its fix ({path, value} or {set: [...]}) must give a recipe that fits;
//  4. every accepted recipe must not be empty where the form is about links (the entry's own empty(r, K), or a link count),
//     and what it draws must not say "0 links" or "0 chords";
//  5. a seeded sample of the two-step recipes is rendered too, to catch a throw or a blank drawing.
// Fails if a render throws, draws nothing, a one-step change draws exactly what the default drew (the piece did nothing),
// a refusal has no reason or its fix is refused too, or an accepted recipe is empty. Also checks the default recipe fits.
const {chromium} = require('playwright');
const path = require('path');
const [,, page = path.join(__dirname, 'gallery.html'), only] = process.argv;
const WALK_MAX = 400, WALK_RENDERS = 10;
(async () => {
  const t0 = Date.now();
  const b = await chromium.launch({executablePath: process.env.CHROME || '/usr/bin/google-chrome'});
  const p = await b.newPage({viewport: {width: 1360, height: 900}});
  const errs = []; p.on('pageerror', e => errs.push('page: ' + e.message));
  await p.goto('file://' + path.resolve(page)); await p.waitForTimeout(800);
  const res = await p.evaluate(async ({only, WALK_MAX, WALK_RENDERS}) => {
    const K = HK, out = [], frame = () => new Promise(r => requestAnimationFrame(() => requestAnimationFrame(r)));
    K.reduced = true; // no tweens: a render is final at once, so a short wait is enough
    const J = JSON.stringify, same = (a, b) => J(a) === J(b);
    const draw = async (h, r, w) => {
      const d = document.createElement('div'); d.style.cssText = `position:absolute;left:-5000px;top:0;width:${w}px;height:${+h.height || 420}px`;
      document.body.appendChild(d); let html = '', text = '', err = null;
      try { h.render(d, K, r); await frame(); await new Promise(z => setTimeout(z, 60)); html = d.innerHTML.replace(/\s+/g, ' '); text = d.textContent.replace(/\s+/g, ' '); } catch (e) { err = String(e && e.stack || e).slice(0, 300); }
      d.remove(); return {html, text, err};
    };
    const applyFix = (r, f) => f.set ? f.set.reduce((q, s) => K.set(q, s.path, s.value), r) : K.set(r, f.path, f.value);
    const rnd = K.seeded(12345);
    const stats = {};
    const emptyOf = (h, r) => {
      if (h.empty) return h.empty(r, K);
      if (r.links && r.links.via && !K.relate(K.R, {node: r.nodes.by, via: r.links.via, minW: r.links.min || 1}).links.length) return 'the network has no links';
      return null;
    };
    for (const h of HYBRIDS) {
      if (only && h.id !== only) continue;
      if (!h.slots) { out.push({id: h.id, msg: 'no slots (v1 entry)'}); continue; }
      const st = stats[h.id] = {one: 0, refused: 0, fixes: 0, walk: 0, walkRefused: 0, walkFixes: 0, renders: 0, empty: 0};
      const bad = m => out.push({id: h.id, msg: m});
      const def = h.fits && h.fits(h.recipe, K);
      if (def) bad('default recipe refused: ' + def.why);
      const base = await draw(h, h.recipe, 900);
      if (base.err) { bad('default throws: ' + base.err); continue; }
      const changes = r => h.slots.flatMap(s => s.options.filter(o => !same(o, K.get(r, s.path))).map(o => ({s, o, r2: K.set(r, s.path, o)})));
      // a refusal: reason present, fix present, fix applies a change and the result fits
      const refusal = (tag, r, ref, walk) => {
        if (!ref.why) bad(`${tag}: refused without a reason`);
        if (!ref.fix || !(ref.fix.set ? ref.fix.set.length && ref.fix.set.every(s => s.path) : ref.fix.path)) { bad(`${tag}: refused with no fix`); return; }
        const r3 = applyFix(r, ref.fix);
        if (same(r3, r)) bad(`${tag}: its fix changes nothing`);
        else { const f2 = h.fits(r3, K); if (f2) bad(`${tag}: its fix is refused too (${f2.why})`); }
        walk ? st.walkFixes++ : st.fixes++;
      };
      const accepted = [];
      // 1. one step from the default
      for (const {s, o, r2} of changes(h.recipe)) {
        const tag = `${s.path}=${J(o)}`, ref = h.fits && h.fits(r2, K); st.one++;
        if (ref) { st.refused++; refusal(tag, r2, ref, false); continue; }
        accepted.push({r: r2, tag});
        const em = emptyOf(h, r2); if (em) { bad(`${tag}: accepted but empty (${em})`); st.empty++; }
        for (const w of [900, 380]) {
          const d = await draw(h, r2, w); st.renders++;
          if (d.err) bad(`${tag} @${w}: throws ${d.err}`);
          else if (!/<(svg|canvas)/.test(d.html) || d.html.length < 200) bad(`${tag} @${w}: drew nothing`);
          else {
            if (w === 900 && d.html === base.html) bad(`${tag}: drew the same as the default`);
            const z = /(^|[^\d.,])0 (links|chords)\b/.exec(d.text); if (z) bad(`${tag} @${w}: the drawing says "${z[0].trim()}"`);
          }
        }
      }
      for (const s of h.slots) { const cur = K.get(h.recipe, s.path); if (!s.options.some(o => same(o, cur))) bad(`${s.path}: default ${J(cur)} is not among its options`); }
      // 2. two steps: every single change from each accepted recipe (seeded sample of up to WALK_MAX)
      const pairs = [];
      for (const a of accepted) for (const {s, o, r2} of changes(a.r)) pairs.push({tag: `${a.tag}, then ${s.path}=${J(o)}`, r: r2});
      for (let i = pairs.length - 1; i > 0; i--) { const j = Math.floor(rnd() * (i + 1)); [pairs[i], pairs[j]] = [pairs[j], pairs[i]]; }
      const ok2 = [];
      for (const pr of pairs.slice(0, WALK_MAX)) {
        st.walk++; const ref = h.fits(pr.r, K);
        if (ref) { st.walkRefused++; refusal(pr.tag, pr.r, ref, true); continue; }
        const em = emptyOf(h, pr.r); if (em) { bad(`${pr.tag}: accepted but empty (${em})`); st.empty++; continue; }
        ok2.push(pr);
      }
      // 5. render a sample of the accepted two-step recipes
      for (const pr of ok2.slice(0, WALK_RENDERS)) {
        for (const w of [900, 380]) {
          const d = await draw(h, pr.r, w); st.renders++;
          if (d.err) bad(`${pr.tag} @${w}: throws ${d.err}`);
          else if (!/<(svg|canvas)/.test(d.html) || d.html.length < 200) bad(`${pr.tag} @${w}: drew nothing`);
          else { const z = /(^|[^\d.,])0 (links|chords)\b/.exec(d.text); if (z) bad(`${pr.tag} @${w}: the drawing says "${z[0].trim()}"`); }
        }
      }
      out.push({id: h.id, ok: st});
    }
    return out;
  }, {only, WALK_MAX, WALK_RENDERS});
  let bad = 0; const T = {one: 0, refused: 0, fixes: 0, walk: 0, walkRefused: 0, walkFixes: 0, renders: 0};
  for (const r of res) {
    if (r.ok) { const s = r.ok; for (const k in T) T[k] += s[k];
      console.log(`${r.id}: ${s.one} one-step (${s.refused} refused), ${s.walk} two-step (${s.walkRefused} refused), ${s.fixes + s.walkFixes} fixes applied, ${s.renders} renders`); }
    else { console.log(`  ${r.id}: ${r.msg}`); if (!/v1 entry/.test(r.msg)) bad++; }
  }
  errs.forEach(e => { console.log('  ' + e); bad++; });
  console.log(`total: ${T.one} one-step changes (${T.refused} refused), ${T.walk} two-step changes (${T.walkRefused} refused), ${T.fixes + T.walkFixes} refusal fixes applied and accepted, ${T.renders} renders, ${((Date.now() - t0) / 1000).toFixed(0)}s`);
  console.log(bad ? `${bad} problems` : 'all piece changes draw');
  await b.close(); process.exit(bad ? 1 : 0);
})();
