// Compare the two checked-out entry points on their own data. No desktop estimates.
const { chromium } = require('playwright')
const { pathToFileURL } = require('node:url')
const path = require('node:path')
const assert = require('node:assert/strict')
const file = (name) => pathToFileURL(path.resolve(__dirname, '..', name)).href

async function compare(b) {
  const p = await b.newPage({
    viewport: { width: 1440, height: 900 },
    reducedMotion: 'reduce',
  })
  const errors = []
  p.on('pageerror', (e) => errors.push(e.message))
  const save = async (name) => {
    if (process.env.SHOTS)
      await p.screenshot({ path: path.join(process.env.SHOTS, name + '.png') })
  }
  await p.goto(file('suite/suite.html') + '?ds=world&viz=bubble&look=desk')
  await p
    .locator('#view circle.mk')
    .nth(5)
    .click({ button: 'right', force: true })
  console.log(
    'Suite',
    await p.evaluate(() => [
      SUITE.R.datasets.length,
      SUITE.R.viz.length,
      document.querySelectorAll('.ctx .citem').length,
    ]),
  )
  await save('desk-mark')
  await p.locator('.ctx .citem', { hasText: 'Why this number?' }).click()
  await p.locator('.dchip', { hasText: 'Where it comes from' }).click()
  assert.ok((await p.locator('.dflow li').count()) >= 5)
  await save('desk-lineage')
  await p.goto(file('suite-c.html') + '#build')
  await p.evaluate(() => PICKER.all())
  const mark = p.locator('#vizbox .vchart [data-dv]').first()
  await mark.click({ button: 'right', force: true })
  const menu = p.locator('.ctxmenu')
  await menu.waitFor()
  const item = (name) => menu.getByRole('menuitem', { name }).first()
  console.log(
    'Focus',
    await p.evaluate(() => [
      PICKER.counts().n,
      VIZ_ORDER.length,
      document.querySelectorAll('.ctxmenu [data-mi]').length,
    ]),
  )
  await save('focus-mark')
  await item('More questions').click()
  await item('Trace source').click()
  assert.match(await p.locator('#wiki').innerText(), /definition rev/)
  await save('focus-receipt')
  await p.click('#drawerbtn')
  await p.click('#c-expand')
  await mark.click({ button: 'right', force: true })
  await menu.waitFor()
  console.log('Full', await menu.locator('[data-mi]').count())
  await save('full-mark')
  await item('Break this point down by plan').click()
  assert.deepEqual(await p.evaluate(() => state.rows), ['plan'])
  await save('focus-plan')
  assert.deepEqual(errors, [])
}
chromium.launch().then(async (b) => {
  try {
    await compare(b)
  } finally {
    await b.close()
  }
})
