function install(actions) {
  const bar = document.createElement('div')
  bar.id = 'c-bar'
  bar.innerHTML = `<strong title="Right-click a mark to follow its data">Studio / Focus</strong>
    <button id="c-mode" title="Switch workspace · Alt+M">Power mode</button>
    <button id="c-expand" aria-pressed="false">Full menu</button>
    <a href="suite/suite.html" target="_blank" rel="noopener">Datasets ↗</a>
    <output aria-live="polite"></output>`
  document.querySelector('.app>header').prepend(bar)
  const mode = bar.querySelector('#c-mode'), expand = bar.querySelector('#c-expand')
  const focus = () => document.body.classList.contains('c-focus')
  function setMode(on) {
    document.body.classList.toggle('c-focus', on)
    mode.textContent = on ? 'Power mode' : 'Focus mode'
    if (on && state.tab !== 'build') switchTab('build')
    window.dispatchEvent(new Event('resize'))
  }
  mode.onclick = () => setMode(!focus())
  expand.onclick = () => {
    const full = expand.getAttribute('aria-pressed') !== 'true'
    expand.setAttribute('aria-pressed', String(full))
    expand.textContent = full ? 'Rank menu' : 'Full menu'
    report(full ? 'All actions shown together' : 'Top three first · all actions still available')
  }
  window.addEventListener('keydown', e => {
    if (e.altKey && e.key.toLowerCase() === 'm') {
      e.preventDefault()
      setMode(!focus())
    }
  })
  function report(text) {
    const out = bar.querySelector('output')
    out.title = out.textContent = text
    toast(text)
  }
  window.forkMenu = (head, original, selected, query) => {
    if (!focus() || !selected) return {head, items: original}
    const mark = selected?.mk, m = mark?.m, pairs = selected?.pairs || []
    const measure = MEAS[m] && FB[m] ? FB[m].name : ''
    // A comparison ghost belongs to a different cutoff. Leave it to native drill.
    const point = !!(measure && pairs.length && pairs.length === query.dims.length &&
      !query.synthetic && !restrictedDrill(query) && !String(mark.k).includes('§'))
    const anchors = pairs.filter(([d]) => d !== 'month')
    const anchor = anchors.map(([d,v]) => lab(d,v)).join(' · ')
    const eligible = {
      always: true, point, measure: !!measure && !MEAS[m].ratio,
      ratio: !!measure && !!MEAS[m].ratio,
      filtered: state.vfil.length && HIST.i > 0,
      series: point && anchors.length && (pairs.length > anchors.length || !state.rows.includes('month')),
      split: point
    }
    function follow(row) {
      const keep = row.requires === 'series' ? anchors : pairs
      // A selected member already satisfied its dimension filter. Preserve all other filters.
      const added = keep.map(([d,v]) => ({d, vals:[String(v)], keep:true}))
      state.vfil = state.vfil.filter(old => !added.some(f => f.d === old.d)).concat(added)
      state.rows = [row.dimension]
      state.vals = [m]
      state.viz = row.view
      state.vz.calc = ''
      state.vz.topN = 0
      renderAll()
      const gloss = keep.map(([d,v]) => lab(d,v)).join(' · ')
      report('Derpish · ' + row.phrase.replace('{1}', gloss) + ' → ' + FB[row.dimension].name)
    }
    function define() {
      state.sel = m
      renderWiki()
      openDrawer(true)
    }
    const run = {
      rows: () => vizDrill(mark.k, m), reverse: () => restore(-1),
      definition: define, ratio: define,
      receipt: () => {
        const panel = document.querySelector('#wiki')
        panel.replaceChildren()
        for (const line of receiptLines()) {
          const p = document.createElement('p')
          p.textContent = line
          panel.append(p)
        }
        openDrawer(true)
      }
    }
    const ranked = actions.filter(r => eligible[r.requires] && (!r.dimension ||
      (DIM[r.dimension] && FB[r.dimension] && inProject(r.dimension) &&
       (r.requires === 'series' || !state.rows.includes(r.dimension)) &&
       factsOf(m).every(f => DIM[r.dimension][f]))))
      .sort((a,b) => b.score - a.score)
      .map(r => ({ic:'↗', t:r.label.replace('{anchor}',anchor).replace('{measure}',measure),
        run:r.dimension ? () => follow(r) : run[r.id]}))
    const all = [...ranked, '-', ...original]
    if (expand.getAttribute('aria-pressed') === 'true') return {head, items:all}
    return {head:'<span class="c-rank">Next · </span>' + head,
      items:[...ranked.slice(0,3),
        ...(ranked.length > 3 ? [{ic:'⋯', t:'More questions', sub:() => ({head,items:ranked.slice(3)})}] : []),
        '-', ...original]}
  }
  setMode(true)
  // Routes reached through search or a keyboard shortcut need the full tab rail.
  window.addEventListener('hashchange', () => {
    if (focus() && state.tab !== 'build') setMode(false)
  })
}
