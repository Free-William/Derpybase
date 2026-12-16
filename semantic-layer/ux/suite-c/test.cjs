// Run with Playwright installed after python3 build.py.
const { chromium } = require('playwright')
const assert = require('node:assert/strict')
const { pathToFileURL } = require('node:url')
const path = require('node:path')

async function replay(browser) {
  const page = await browser.newPage({ viewport: { width: 1440, height: 900 } })
  const errors = []
  page.on('pageerror', (e) => errors.push(e.message))
  await page.goto(
    pathToFileURL(path.resolve(__dirname, '../suite-c.html')).href,
  )
  const menu = page.locator('.ctxmenu')
  const pick = (text) =>
    menu.getByRole('menuitem', { name: text }).first().click()
  const open = async () => {
    const mark = page.locator('#vizbox .vchart [data-dv]').first()
    await mark.dispatchEvent('contextmenu', {
      button: 2,
      clientX: 600,
      clientY: 380,
    })
    await menu.waitFor()
  }
  const snap = () => page.evaluate(() => JSON.stringify(specOf()))
  // Exercise predicates separately from Studio’s own release checks.
  const checks = await page.evaluate(() => {
    const m = window.__lastViz.marks[0]
    const get = (q, k, measure) =>
      window
        .forkMenu(
          '',
          [],
          {
            mk: { ...m, m: measure || m.m, k },
            pairs: q.dims.map((d) => [d, 'test']),
          },
          q,
        )
        .items.map((x) => x.t)
    return [
      get({ dims: ['zip3'] }, '["test"]'),
      get({ dims: ['payer'], synthetic: true }, '["test"]'),
      get({ dims: ['payer'] }, 'other§["test"]'),
      get({ dims: ['payer'] }, '["test"]', 'pmpm'),
    ]
  })
  for (const guard of checks.slice(0, 3))
    assert.ok(
      !guard.some((t) => /Follow |Break |Compare age|behind this/.test(t)),
    )
  assert.match(checks.at(-1)[0], /ratio/)
  const before = await snap()
  await open()
  assert.ok((await menu.getByRole('menuitem').count()) > 4)
  assert.match(await menu.innerText(), /Keep only/)
  assert.match(await menu.innerText(), /age bands/)
  await page.keyboard.press('Enter')
  assert.deepEqual(
    await page.evaluate(() => [
      state.rows,
      state.vals,
      state.viz,
      state.vfil[0].vals,
    ]),
    [['month'], ['paid'], 'line', ['BB']],
  )
  const after = await snap()
  await page.click('#c-mode')
  assert.equal(await snap(), after)
  await open()
  assert.doesNotMatch(await menu.innerText(), /More questions/)
  await page.keyboard.press('Escape')
  await page.keyboard.press('Alt+m')
  assert.equal(await snap(), after)
  await open()
  await pick('Undo last view change')
  assert.equal(await snap(), before)
  console.log(
    await page.evaluate(() => {
      PICKER.all()
      return [PICKER.counts(), vizOptions(window.__lastQ).length]
    }),
  )
  await open()
  await pick('Break this point down by plan')
  assert.deepEqual(
    await page.evaluate(() => [state.rows, state.vfil.map((v) => v.d)]),
    [['plan'], ['payer', 'month']],
  )
  assert.ok(await page.locator('#vizbox .vchart [data-dv]').count())
  assert.match(await page.locator('#c-bar output').textContent(), /Derpish/)
  await page.click('#c-expand')
  await open()
  assert.ok((await menu.getByRole('menuitem').count()) > 10)
  await pick('Trace source and held counts')
  assert.match(await page.locator('#wiki').innerText(), /definition rev/)
  await page.evaluate(() => {
    openDrawer(false)
    restore(-1)
  })
  await page.click('#c-expand')
  await open()
  await pick('More questions')
  await pick('Read the definition')
  assert.equal(await page.evaluate(() => state.sel), 'paid')
  assert.deepEqual(errors, [])
  console.log(
    'PASS · keyboard, mode continuity, undo, Plan, receipt and field page',
  )
}
chromium.launch().then(async (b) => {
  try {
    await replay(b)
  } finally {
    await b.close()
  }
})
