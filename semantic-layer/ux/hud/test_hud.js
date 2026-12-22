// HUD kit in the Studio suite: node semantic-layer/ux/hud/test_hud.js (needs playwright). Exit code = failures.
// Prints "FAIL <what>" for each failed check, so tools/mutate counts a caught mutant.
const { chromium } = require('playwright');
const path = require('path');
const SUITE = 'file://' + path.resolve(__dirname, '../suite/suite.html');
let fails = 0, n = 0;
const ok = (c, what) => { n++; if (c) console.log('ok   ' + what); else { fails++; console.log('FAIL ' + what); } };

(async () => {
  const b = await chromium.launch();
  const ctx = await b.newContext({ viewport: { width: 1440, height: 900 } });
  const p = await ctx.newPage(); const errs = [];
  p.on('pageerror', e => errs.push(e.message));
  const go = async (q) => { await p.goto(SUITE + (q || '?ds=world&viz=bar')); await p.waitForFunction(() => window.SUITE_APP && document.querySelector('#view .mk')); await p.waitForTimeout(250); };
  await go(); await p.evaluate(() => localStorage.clear()); await go();

  // 1 plain start: every layer follows the look, nothing set on <html> by the kit
  const s0 = await p.evaluate(() => ({ st: HUD.state(), attrs: document.body.dataset.hudColor, bg: document.documentElement.style.getPropertyValue('--hud-zoom') }));
  ok(s0.st.preset === 'desk' && Object.values(s0.st.pick).every(v => v === 'look') && s0.attrs === 'look' && !s0.bg, 'a first visit is the Desk loadout with every layer following the look');

  // 2 a loadout sets every layer, the base look and the variables
  await p.evaluate(() => HUD.loadout('bridge')); await p.waitForTimeout(300);
  const s1 = await p.evaluate(() => ({ st: HUD.state(), look: SUITE_APP.st.look, bg: getComputedStyle(document.documentElement).getPropertyValue('--bg').trim(), shape: document.body.dataset.hudShape, menu: document.body.dataset.look }));
  ok(s1.st.pick.color === 'sonar' && s1.st.pick.shape === 'bracket' && s1.shape === 'bracket', 'Bridge picks sonar colours and bracket shapes');
  ok(s1.look === 'arcade', 'Bridge sets its base look (Arcade: ring menus)');
  ok(s1.bg === '#06121a', 'the colour layer writes the page background from option_vars.csv');

  // 3 the chart takes the colour option's palette
  const fill = await p.evaluate(() => document.querySelector('#view rect.mk').getAttribute('fill'));
  ok(String(fill).toLowerCase() === '#35d0ff', 'bars are drawn in the colour option\'s first chart colour (got ' + fill + ')');

  // 4 a shape brings its first suggested colour when the person has not chosen one
  await p.evaluate(() => HUD.loadout('desk', true)); await p.evaluate(() => HUD.choose('shape', 'chamfer'));
  ok(await p.evaluate(() => HUD.state().pick.color === 'tactical'), 'choosing Chamfer brings Tactical amber (its rank-1 colour)');
  ok(await p.evaluate(() => HUD.state().preset === 'custom'), 'changing one layer turns the loadout into Custom');

  // 5 ... but a colour the person chose stays theirs
  await p.evaluate(() => { HUD.loadout('desk', true); HUD.choose('color', 'highland'); HUD.choose('shape', 'pixel'); });
  ok(await p.evaluate(() => HUD.state().pick.color === 'highland' && HUD.state().pinned.color === 1), 'a colour the person chose is pinned: Pixel does not replace it');

  // 6 the bench: H opens it, one dropdown per layer plus the loadout, Esc closes and gives focus back
  await p.evaluate(() => HUD.loadout('desk', true)); await p.mouse.click(700, 60);
  await p.keyboard.press('h'); await p.waitForTimeout(300);
  const bench = await p.evaluate(() => ({ open: !document.querySelector('#hud-bench').hidden, sels: document.querySelectorAll('#hud-layers select').length, layers: HUD.layers().length, pre: !!document.querySelector('#hud-preset'), focus: document.activeElement && document.activeElement.id }));
  ok(bench.open && bench.pre && bench.sels === bench.layers && bench.layers === 9, 'H opens the bench with the loadout and one dropdown for each of the 9 layers');
  ok(bench.focus === 'hud-preset', 'focus lands on the loadout dropdown');
  const r = await p.evaluate(() => { const b = document.querySelector('#hud-bench').getBoundingClientRect(); return { left: b.left, w: innerWidth }; });
  ok(r.left > r.w * 0.7, 'the bench sits on the right (the view keeps its middle)');
  await p.selectOption('#hud-sel-viz', 'segment'); await p.waitForTimeout(200);
  ok(await p.evaluate(() => document.body.dataset.hudViz === 'segment' && HUD.state().pick.viz === 'segment'), 'a layer dropdown changes just that layer');
  ok(await p.evaluate(() => [...document.querySelectorAll('#hud-sel-frame optgroup')].some(g => /Goes with your visualization/.test(g.label))), 'suggestions show as their own group (Segmented suggests a frame)');
  await p.selectOption('#hud-preset', 'pitlane'); await p.waitForTimeout(300);
  ok(await p.evaluate(() => HUD.state().preset === 'pitlane' && document.body.dataset.hudShape === 'slant'), 'the loadout dropdown applies a whole loadout');
  await p.keyboard.press('Escape'); await p.waitForTimeout(150);
  ok(await p.evaluate(() => document.querySelector('#hud-bench').hidden), 'Esc closes the bench');

  // 7 the frame overlay never takes a click from the data
  await p.evaluate(() => HUD.loadout('tactical', true)); await p.waitForTimeout(300);
  const hit = await p.evaluate(() => { const m = document.querySelector('#view rect.mk').getBoundingClientRect(), f = document.querySelector('#hud-frame'); const pts = [[m.left + 2, m.top + m.height / 2], [m.left + m.width / 2, m.top + m.height / 2], [m.left + m.width / 2, m.bottom - 3]].map(q => document.elementFromPoint(q[0], q[1])); return { onMark: pts.every(e => e && !f.contains(e)), pe: getComputedStyle(f).pointerEvents, shown: getComputedStyle(f).display }; });
  ok(hit.shown === 'block' && hit.pe === 'none' && hit.onMark, 'the frame shows (Corner brackets) and the view under it, not the frame, gets the pointer');

  // 8 reduced motion wins over a springy motion option
  await p.emulateMedia({ reducedMotion: 'reduce' }); await p.evaluate(() => HUD.choose('motion', 'springy'));
  ok(await p.evaluate(() => document.documentElement.style.getPropertyValue('--ms').trim() === '0ms'), 'reduced motion turns Springy into 0 ms');
  await p.emulateMedia({ reducedMotion: 'no-preference' });

  // 9 Reset (Ctrl+0) is still the anchor: back to Desk
  await p.mouse.click(700, 400); await p.keyboard.press('Control+0'); await p.waitForTimeout(300);
  ok(await p.evaluate(() => HUD.state().preset === 'desk' && SUITE_APP.st.look === 'desk' && !document.documentElement.style.getPropertyValue('--hud-cut')), 'Ctrl+0 resets the loadout to Desk and clears the kit\'s variables');

  // 10 the loadout is remembered, a ?hud= link is not saved
  await p.evaluate(() => HUD.loadout('party', true)); await go();
  ok(await p.evaluate(() => HUD.state().preset === 'party'), 'the chosen loadout survives a reload');
  await go('?ds=world&viz=bar&hud=terminal');
  ok(await p.evaluate(() => HUD.state().preset === 'terminal' && JSON.parse(localStorage.getItem('derpy-hud')).preset === 'party'), '?hud=terminal opens in Terminal without overwriting what you saved');
  await p.evaluate(() => HUD.choose('density', 'roomy')); await go();
  ok(await p.evaluate(() => HUD.state().pick.color === 'phosphor' && HUD.state().pick.density === 'roomy'), 'a change made while on a ?hud= link is kept: Terminal plus Roomy comes back on reload');

  // 11 every loadout: no errors, title text keeps 4.5:1 against the page
  const ids = await p.evaluate(() => HUD.rows.presets.map(x => x.id));
  const low = [];
  for (const id of ids) {
    await go('?ds=world&viz=bar&hud=' + id);
    const q = await p.evaluate(() => { const px = c => { const m = c.match(/[\d.]+/g).map(Number); return m.slice(0, 3).map(v => v / 255).map(v => v <= 0.03928 ? v / 12.92 : ((v + 0.055) / 1.055) ** 2.4); }; const L = c => { const v = px(c); return 0.2126 * v[0] + 0.7152 * v[1] + 0.0722 * v[2]; }; const a = L(getComputedStyle(document.querySelector('#ttl')).color), bb = L(getComputedStyle(document.body).backgroundColor); return (Math.max(a, bb) + 0.05) / (Math.min(a, bb) + 0.05); });
    if (q < 4.5) low.push(id + ' ' + q.toFixed(2));
  }
  ok(low.length === 0, 'all ' + ids.length + ' loadouts keep the title at 4.5:1 or better' + (low.length ? ' (low: ' + low.join(', ') + ')' : ''));

  // 12 past 1,500 marks the per-mark filters step aside
  await go('?ds=world&viz=scatter&hud=bridge');
  const many = await p.evaluate(() => ({ n: document.querySelectorAll('#view .mk').length, flag: document.body.hasAttribute('data-hud-many') }));
  ok(many.n > 1500 ? many.flag : !many.flag, 'the many-marks switch matches the mark count (' + many.n + ')');

  ok(errs.length === 0, 'no page errors' + (errs.length ? ': ' + errs.slice(0, 3).join(' | ') : ''));
  await b.close();
  console.log((n - fails) + '/' + n + ' passed');
  process.exit(fails);
})().catch(e => { console.log('FAIL crashed: ' + e.message); process.exit(1); });
