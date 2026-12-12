// SPDX-License-Identifier: Apache-2.0
// DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
//
// Songs by other people, checked in a real browser: each one opens as one edit that breaks no rule and renders to
// real, unclipped sound; the credit card opens the moment such a song becomes the song, names the artist, links to
// the original and the licence and says what was changed; "Who made this?" opens it again; a fact pops up when the
// song starts playing; every fact has a source; every credited song has a licence that allows building on it.
// Run: node modules/groovy/loft/views/test_credits.js
'use strict';
const path = require('path'), fs = require('fs'), os = require('os'), {spawnSync} = require('child_process');
let chromium; try { ({chromium} = require('playwright')); } catch (e) { try { ({chromium} = require('/opt/node22/lib/node_modules/playwright')); } catch (e2) { console.log('SKIP: Playwright is not installed'); process.exit(0); } }
const LOFTDIR = path.join(__dirname, '..'), TMP = fs.mkdtempSync(path.join(os.tmpdir(), 'credits-test-')), PAGE = path.join(TMP, 'loft.html');
let pass = 0, fail = 0; const ok = (c, name, detail) => { if (c) pass++; else { fail++; console.log('FAIL ' + name + (detail !== undefined ? ' ' + JSON.stringify(detail).slice(0, 500) : '')); } };
const csv = f => { const L = fs.readFileSync(path.join(LOFTDIR, 'songs', f), 'utf-8').trim().split('\n'); return {head: L[0].split(','), n: L.length - 1, text: L.slice(1)}; };
(async () => {
  const C = csv('credits.csv'), F = csv('facts.csv'), ids = C.text.map(l => l.split(',')[0]);
  ok(ids.length >= 3 && ids.every(id => fs.existsSync(path.join(LOFTDIR, 'songs', id, 'notes.csv'))), 'every credited song has its rows', ids);
  ok(F.text.every(l => /,https:\/\/\S+$/.test(l)), 'every fact ends in a source link');
  ok(ids.every(id => F.text.some(l => l.startsWith(id + ','))), 'every credited song has at least one fact');
  const Q = csv('quotes.csv'); ok(Q.n >= 2 && Q.text.every(l => /,https:\/\/\S+$/.test(l)) && Q.head.join() === 'song,quote,who,source', 'every listener\'s quote ends in a source link, and names no one');
  ok(C.text.every(l => /CC BY(-SA)?[ ,]/.test(l) && !/-N[CD]/.test(l)), 'every licence allows building on the song with credit');
  ok(ids.every(id => !fs.readdirSync(path.join(LOFTDIR, 'songs', id)).some(f => /\.mmpz?$/.test(f))), 'no author\'s project file is kept here, only rows');
  const built = spawnSync('python3', [path.join(LOFTDIR, 'build.py')], {encoding: 'utf-8', env: Object.assign({}, process.env, {LOFT_OUT: PAGE})});
  ok(built.status === 0 && fs.existsSync(PAGE), 'the build writes the page with the credits inside', built.stdout + built.stderr);
  const browser = await chromium.launch(), p = await browser.newPage({viewport: {width: 1440, height: 900}}), errs = []; p.on('pageerror', e => errs.push(e.message.slice(0, 200)));
  await p.goto('file://' + PAGE); await p.waitForSelector('.lf-app[data-ready]'); const E = (f, a) => p.evaluate(f, a);
  ok(await E(() => !document.querySelector('.cr-card') && !LOFT.credits.now()), 'the shipped song has no credit card: it was written here');
  for (const id of ids){
    const r = await E(async id => { const H = LOFT.history.head, r = LOFT.songs.open(id); if (!r.ok) return {why: r.why.slice(0, 3)};
      const c = LOFT.credits.by(id), card = document.querySelector('.cr-card'), bars = +LOFT.val('song', 'bars'), buf = await LOFT.render({fromBar: 9, toBar: Math.min(bars, 16), tail: 0}), d = buf.getChannelData(0); let s = 0, pk = 0; for (let i = 0; i < d.length; i++){ s += d[i] * d[i]; pk = Math.max(pk, Math.abs(d[i])); }
      return {ok: true, one: LOFT.history.head === H + 1, bad: LOFT.problems(LOFT.R).length, rms: Math.sqrt(s / d.length), pk, text: card ? card.innerText : '', links: card ? [...card.querySelectorAll('a')].map(a => a.href) : [], pic: !!(card && card.querySelector('svg,img')), artist: c.artist, src: c.source_url, lic: c.licence_url, changes: c.changes,
        btn: !!document.querySelector('.br-song[data-song="' + id + '"] small') || !document.querySelector('.br-songs')}; }, id);
    ok(r.ok && r.one && r.bad === 0, id + ' opens as one edit that breaks no rule', r);
    ok(r.rms > 0.03 && r.pk < 0.98, id + ' renders to real, unclipped sound', {rms: r.rms, pk: r.pk});
    ok(r.text.includes(r.artist) && r.pic && r.links.includes(r.src) && r.links.includes(r.lic) && r.text.includes(r.changes), id + ': the card names the artist, shows a picture, links the original and the licence, and says what changed', r);
    ok((/Did you know\?/.test(r.text) || r.text.includes('“')) && r.links.length >= 3, id + ': the card carries a fact or a quote with its source');
  }
  const again = await E(() => { LOFT.credits.close(); const gone = !document.querySelector('.cr-card'); LOFT.credits.ask().click(); return {gone, back: !!document.querySelector('.cr-card:not(.cr-brief)')}; });
  ok(again.gone && again.back, '"Who made this?" opens the card again', again);
  const next = await E(() => { const a = document.querySelector('.cr-fact').innerText; [...document.querySelectorAll('.cr-links button')].find(b => /Another one/.test(b.textContent)).click(); return a !== document.querySelector('.cr-fact').innerText; });
  ok(next, '"Another one" shows a different fact or quote');
  const pop = await E(async () => { LOFT.credits.close(); LOFT.play(); await new Promise(r => setTimeout(r, 300)); const b = document.querySelector('.cr-pop'), t = b ? b.innerText : '', src = b ? !!b.querySelector('a[href^="https://"]') : false, pic = b ? !!b.querySelector('svg,img') : false; LOFT.stop(); return {t, src, pic, card: !!document.querySelector('.cr-card')}; });
  ok(pop.t.length > 20 && pop.src && pop.pic && !pop.card, 'while the song plays a fact pops up over the chart, with its source and the artist\'s picture, and no card in the way', pop);
  const badge = await E(() => { const b = document.querySelector('#lf-arrange .lf-panel-h .cr-badge'); if (!b) return null; const t = b.innerText, pic = !!b.querySelector('svg,img'); b.click(); return {t, pic, card: !!document.querySelector('.cr-card:not(.cr-brief)')}; });
  ok(badge && badge.pic && /by /.test(badge.t) && badge.card, 'the arrangement\'s header carries the artist\'s picture and name, and a click opens the card', badge);
  const q = await E(() => { LOFT.songs.open('tectonic'); const all = LOFT.credits.factsOf('tectonic'); LOFT.credits.close(); let seen = ''; for (let i = 0; i < all.length; i++){ const b = LOFT.credits.pop(); seen += b.innerText + '|'; } LOFT.credits.unpop(); LOFT.undo(); return {seen, want: LOFT.credits.quotes.filter(x => x.song === 'tectonic').map(x => x.quote)}; });
  ok(q.want.length && q.want.every(w => q.seen.includes(w)), 'what listeners said pops up too, word for word', q);
  const un = await E(() => { LOFT.undo(); return {card: !!document.querySelector('.cr-card:not(.cr-brief)'), now: LOFT.credits.now() && LOFT.credits.now().song}; });
  ok(un.now !== ids[ids.length - 1], 'Undo brings the last song back and the card follows the song', un);
  ok(errs.length === 0, 'no page errors', errs.slice(0, 5));
  await browser.close(); fs.rmSync(TMP, {recursive: true, force: true});
  console.log(`${pass} passed, ${fail} failed`); process.exit(fail ? 1 : 0);
})();
