// Check identity against this checkout of classic Studio, including refused charts.
const { chromium } = require('playwright')
const assert = require('node:assert/strict')
const { pathToFileURL } = require('node:url')
const path = require('node:path')

async function inspect(b, name) {
  const page = await b.newPage({ viewport: { width: 1440, height: 900 } })
  const errors = []
  page.on('pageerror', (e) => errors.push(e.message))
  const target = pathToFileURL(path.resolve(__dirname, '..', name)).href
  await page.goto(target + '#build')
  const result = await page.evaluate(() => {
    PICKER.all()
    const inventory = FIELDS.map((f) => [f.id, f.role, f.name, f.sensitivity])
    const queries = [['payer', 'month'], ['plan'], ['age_band'], ['zip3']]
    const frames = queries.map((dims) => {
      if (!dims.every((d) => DIM[d])) throw Error('Unknown dimension ' + dims)
      state.rows = dims
      const q = runQuery()
      return {
        options: vizOptions(q).map((o) => o.slice(0, 4)),
        cells: frameOf(q).cells.map((c) => [c.k, c.v, c.st, c.held]),
        blocked: restrictedDrill(q),
        withheld: q.heldWithheld,
      }
    })
    return { inventory, frames, views: VIZ_ORDER }
  })
  assert.deepEqual(errors, [])
  await page.close()
  return result
}
async function verify(b) {
  const classic = await inspect(b, 'studio.html')
  const focus = await inspect(b, 'suite-c.html')
  assert.ok(classic.inventory.length >= 300)
  assert.ok(classic.frames.at(-1).blocked)
  assert.ok(classic.frames[0].options.some((o) => !o[2]))
  assert.deepEqual(focus, classic)
  console.log(
    'Same fields, view order, eligibility, refusal reasons, values, states and holds',
    focus.inventory.length,
    focus.views.length,
    focus.frames.map((f) => f.cells.length),
  )
}
chromium.launch().then(async (b) => {
  try {
    await verify(b)
  } finally {
    await b.close()
  }
})
