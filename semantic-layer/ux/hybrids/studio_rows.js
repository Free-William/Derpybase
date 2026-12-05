// HStudioRows: build the hybrids rows.json shape from Studio's in-page model JSON, so the hybrids tab can run
// inside Studio on live data. A port of make_rows.py: claim_event plus claim_held at one cutoff, voided chains
// dropped, amounts from cents to whole dollars (rounded half to even, as Python's round() does). Held rows carry
// their held source amount and held=1; the kit never counts them as paid.
//
// HStudioRows.fromModel(model, cutoff = 'CUT-FINAL') -> {months, dict, dxdesc, cols, rows, source}
// Pass the result to HK.init(). test_studio_rows.js checks it equals rows.json on studio.html's model.
(function (root) {
  const KEYS = ['provider', 'practice', 'specialty', 'member_key', 'payer', 'dx', 'bill_kind'];
  // Python's round(x) for x = cents / 100: halves go to the even neighbour
  const roundEven = x => { const f = Math.floor(x), d = x - f; return d > .5 ? f + 1 : d < .5 ? f : (f % 2 === 0 ? f : f + 1); };
  function fromModel(model, cutoff) {
    cutoff = cutoff || 'CUT-FINAL';
    const F = model && model.facts;
    if (!F || !F.claim_event || !F.claim_event[cutoff]) throw new Error(`The model has no claim_event facts at ${cutoff}.`);
    const ce = F.claim_event[cutoff], ch = (F.claim_held && F.claim_held[cutoff]) || [], months = model.months;
    const d = {}, at = {};
    KEYS.forEach(k => { d[k] = []; at[k] = new Map(); });
    const ix = (k, v) => { let i = at[k].get(v); if (i == null) { i = d[k].length; d[k].push(v); at[k].set(v, i); } return i; };
    const rows = [], desc = new Map();
    for (const [held, src] of [[0, ce], [1, ch]]) {
      for (const r of src) {
        if (r.status === 'void') continue;
        desc.set(r.dx, r.dx_desc == null ? '' : r.dx_desc);
        const amt = held ? (r.held_source_amount ?? 0) : (r.paid_usd || 0);
        rows.push([ix('provider', r.provider), ix('practice', r.practice), ix('specialty', r.specialty),
          ix('member_key', r.member_key), ix('payer', r.payer), months.indexOf(r.svc_month),
          parseInt(String(r.svc).slice(8, 10), 10), roundEven(amt / 100), ix('dx', r.dx), ix('bill_kind', r.bill_kind), held]);
      }
    }
    return {months, dict: d, dxdesc: d.dx.map(x => desc.get(x)),
      cols: ['provider', 'practice', 'specialty', 'member', 'payer', 'm', 'day', 'paid', 'dx', 'kind', 'held'],
      rows, source: `claim_event + claim_held at ${cutoff} (voids dropped)`};
  }
  // read the model from a page that embeds it as <script id="model" type="application/json"> (Studio does)
  function fromPage(doc, cutoff) {
    const el = (doc || document).getElementById('model');
    if (!el) throw new Error('This page has no model script.');
    return fromModel(JSON.parse(el.textContent), cutoff);
  }
  root.HStudioRows = {fromModel, fromPage, roundEven};
})(typeof window !== 'undefined' ? window : globalThis);
