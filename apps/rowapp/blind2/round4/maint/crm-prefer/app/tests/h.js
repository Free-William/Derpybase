// shared helpers for per-ticket Playwright tests: fresh browser context, state readers, tiny assert counter
const { chromium } = require('playwright');
const path = require('path');
const { execFileSync } = require('child_process');
module.exports = async function start(name) {
  execFileSync('python3', [path.join(__dirname, '..', 'build.py')], { stdio: 'ignore' });
  const browser = await chromium.launch();
  const ctx = await browser.newContext({ viewport: { width: 1440, height: 950 } });
  const page = await ctx.newPage();
  const errors = [];
  page.on('pageerror', e => errors.push(e.message));
  await page.goto('file://' + path.join(__dirname, '..', 'out', 'app.html'));
  await page.addStyleTag({ content: '#toast{pointer-events:none}' });
  let pass = 0, fail = 0;
  console.log(name);
  const h = {
    page, browser, errors,
    ok: (c, m) => { if (c) { pass++; console.log('  ok   ' + m) } else { fail++; console.log('  FAIL ' + m) } },
    st: (id, a) => page.evaluate(([id, a]) => (window.crmState().ents[id] || {})[a], [id, a]),
    ents: (f) => page.evaluate(f => Object.values(window.crmState().ents).filter(new Function('e', 'return ' + f)), f),
    idOf: n => page.evaluate(n => { const e = Object.values(window.crmState().ents).find(x => x.name === n || x.subject === n); return e ? e.id : null }, n),
    // commit rows as a person through the real gate; returns {held:[why], refused:[why]}
    commit: (rows, me) => page.evaluate(([rows, me]) => { const r = window.crmCore.commit(rows, { source: 'test', origin: 'supplied', me, label: 'test' }); window.crmRefresh(); return { held: r.held.map(x => x.why), refused: r.refused } }, [rows, me]),
    as: p => page.selectOption('#me', p),
    toast: () => page.textContent('#toast'),
    go: v => page.click(`nav button[data-v=${v}]`),
    done: async () => { h.ok(errors.length === 0, 'no page errors: ' + errors.slice(0, 3).join(' | ')); console.log(`${pass} passed, ${fail} failed`); await browser.close(); process.exit(fail ? 1 : 0) },
  };
  return h;
};
