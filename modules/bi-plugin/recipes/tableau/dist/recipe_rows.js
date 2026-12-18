// SPDX-License-Identifier: Apache-2.0
// DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
//
// Rows from a Tableau worksheet or a Power BI visual, at claim grain, turned into the rows Studio's hybrid kit draws
// from (semantic-layer/ux/hybrids/kit.js, HK.init). The hybrids and flows then draw exactly as they do in Studio, on
// whatever rows the host's own security let through.
//
// A field is matched to a role by its name (aliases below) unless the host says which well it sits in. Nothing is
// guessed past that: a role the view doesn't carry becomes one "(not given)" group and a note names it, and a view the
// cards weren't built for is refused with the reason rather than drawn wrong.
(function (root) {
  'use strict';
  const R = {};
  const bare = s => { const t = String(s == null ? '' : s).trim(); const m = /^(SUM|AVG|MIN|MAX|ATTR|AGG|COUNT|COUNTD|MEDIAN|NONE|USR)\((.*)\)$/i.exec(t); return (m ? m[2] : t).toLowerCase().replace(/[_\s]+/g, ' ').trim(); };
  R.ROLES = {
    provider: ['provider', 'provider name', 'billing provider', 'rendering provider'],
    practice: ['practice', 'provider group', 'clinic'],
    specialty: ['specialty', 'provider specialty'],
    member: ['member', 'member key', 'member id', 'patient', 'patient id'],
    payer: ['payer', 'payer code', 'insurer'],
    service_date: ['service date', 'svc', 'date of service', 'service month', 'svc month', 'date'],
    paid: ['paid', 'paid amount', 'paid usd', 'paid amount (settled)', 'amount'],
    dx: ['dx', 'dx code', 'diagnosis', 'diagnosis code', 'primary dx'],
    dx_desc: ['dx desc', 'dx description', 'diagnosis description'],
    bill_kind: ['bill kind', 'care setting', 'setting', 'claim type'],
    held: ['held', 'held chain', 'is held'],
    claim: ['claim', 'claim id', 'chain', 'chain id', 'claim key'],
    status: ['status', 'claim status'],
  };
  const NEED = ['member', 'service_date', 'paid'];
  const NOT_GIVEN = '(not given)';
  const isNull = v => v == null || v === '%null%' || (typeof v === 'string' && v.trim() === '') || (typeof v === 'number' && isNaN(v));

  // columns: names as the host gives them; given: {role: column} the host's wells already settle
  R.match = function (columns, given = {}) {
    const out = Object.assign({}, given), used = new Set(Object.values(given));
    for (const [role, names] of Object.entries(R.ROLES)) {
      if (out[role]) continue;
      const c = columns.find(c => !used.has(c) && names.includes(bare(c)));
      if (c) { out[role] = c; used.add(c); }
    }
    return out;
  };

  const pad = n => String(n).padStart(2, '0');
  // a service date as {month: 'YYYY-MM', day}; a month-only value has no day
  // A date cell as a calendar day. Hosts hand dates over as Date objects: at UTC midnight, or (Power BI) at the viewer's
  // local midnight, which is the previous UTC day east of Greenwich. Read UTC midnight as UTC, anything else as local.
  const cal = d => (d.getUTCHours() || d.getUTCMinutes() || d.getUTCSeconds() || d.getUTCMilliseconds())
    ? [d.getFullYear(), d.getMonth() + 1, d.getDate()] : [d.getUTCFullYear(), d.getUTCMonth() + 1, d.getUTCDate()];
  function when(v) {
    if (v instanceof Date && !isNaN(v)) { const [y, m, d] = cal(v); return {month: `${y}-${pad(m)}`, day: d}; }
    const m = /^(\d{4})-(\d{2})(?:-(\d{2}))?/.exec(String(v).trim());
    return m ? {month: `${m[1]}-${m[2]}`, day: m[3] ? +m[3] : null} : null;
  }
  const monthsBetween = (a, b) => { const out = []; let [y, m] = a.split('-').map(Number); const [y1, m1] = b.split('-').map(Number);
    while (y < y1 || (y === y1 && m <= m1)) { out.push(`${y}-${pad(m)}`); if (++m > 12) { m = 1; y++; } } return out; };
  const heldOf = v => { if (isNull(v)) return 0; if (typeof v === 'number') return v ? 1 : 0; const s = String(v).trim().toLowerCase(); return ['1', 'true', 'yes', 'held', 'partial'].includes(s) ? 1 : 0; };

  // rows: [{column: value}]; roles: {role: column}. Returns {data (for HK.init), notes, refused}.
  R.toKitData = function (rows, roles, o = {}) {
    const notes = [];
    const missing = NEED.filter(r => !roles[r]);
    if (missing.length) return {data: null, notes, refused: `Put ${missing.map(r => r.replace('_', ' ')).join(', ')} on the view: every hybrid follows members through time by what was paid.`};
    const absent = ['provider', 'practice', 'specialty', 'payer', 'dx', 'bill_kind'].filter(r => !roles[r]);
    if (absent.length) notes.push(`Not on the view: ${absent.map(r => r.replace('_', ' ')).join(', ')}. Each shows as one "${NOT_GIVEN}" group.`);
    if (!roles.claim) notes.push('No claim id on the view: two claims with the same member, date and fields arrive as one row from the host, so claim counts can be low. Add the claim id to Detail.');
    const keys = ['provider', 'practice', 'specialty', 'member_key', 'payer', 'dx', 'bill_kind'];
    const role = {member_key: 'member'};
    const dict = {}, ix = {};
    keys.forEach(k => { dict[k] = []; ix[k] = new Map(); });
    const id = (k, v) => { const s = isNull(v) ? NOT_GIVEN : String(v); let i = ix[k].get(s); if (i == null) { i = dict[k].length; dict[k].push(s); ix[k].set(s, i); } return i; };
    const desc = new Map();
    let undated = 0, noDay = 0, unpaid = 0;
    const kept = [];
    rows.forEach(r => {
      const w = when(r[roles.service_date]);
      if (!w) { undated++; return; }
      if (w.day == null) noDay++;
      let paid = r[roles.paid]; paid = isNull(paid) ? null : +paid;
      if (paid == null || !Number.isFinite(paid)) { unpaid++; paid = 0; }
      kept.push({r, w, paid});
    });
    if (!kept.length) return {data: null, notes, refused: 'No row has a service date the cards can place on a calendar.'};
    const ms = kept.map(k => k.w.month).sort();
    const months = monthsBetween(ms[0], ms[ms.length - 1]);
    if (months.length > (o.maxMonths || 60)) return {data: null, notes, refused: `The view spans ${months.length} months; the cards draw one column per month and are built for up to ${o.maxMonths || 60}. Filter the dates.`};
    const out = kept.map(({r, w, paid}) => {
      const a = keys.map(k => id(k, r[roles[role[k] || k]]));
      if (roles.dx_desc) desc.set(a[5], isNull(r[roles.dx_desc]) ? '' : String(r[roles.dx_desc]));
      return [a[0], a[1], a[2], a[3], a[4], months.indexOf(w.month), w.day || 1, Math.round(paid), a[5], a[6], roles.held ? heldOf(r[roles.held]) : 0];
    });
    if (undated) notes.push(`${undated} row(s) have no service date and are left out.`);
    if (noDay) notes.push('Service dates are months only, so each claim sits on the 1st of its month.');
    if (unpaid) notes.push(`${unpaid} row(s) have no paid amount; they count as claims with $0 paid.`);
    if (dict.payer.length > 3) return {data: null, notes, refused: `The view has ${dict.payer.length} payers; the hybrid cards are drawn for up to 3 (one colour band each). Filter to 3 payers.`};
    return {data: {months, dict, dxdesc: dict.dx.map((_, i) => desc.get(i) || ''), rows: out, cols: ['provider', 'practice', 'specialty', 'member', 'payer', 'm', 'day', 'paid', 'dx', 'kind', 'held'], source: o.source || 'host rows'}, notes, refused: null};
  };

  // payer colours and names for payers the kit doesn't know: the kit's categorical palette, the payer's own name
  R.palette = function (K) {
    K.D.dict.payer.forEach((p, i) => { if (!K.PCOL[p]) K.PCOL[p] = K.CAT[(i + 1) % K.CAT.length]; if (!K.PNAME[p]) K.PNAME[p] = p; });
  };

  // the cards to offer: every entry, by id, with its title. A card's finding is about the gallery's rows, so it is
  // never shown over someone else's data; its prompt is.
  R.cards = HY => HY.map(h => ({id: h.id, title: h.title, prompt: h.prompt, recipe: h.recipe, height: h.height || 420}));

  root.DerpyRecipeRows = R;                         // the view finds it here, in a page or inside a bundle
  if (typeof module !== 'undefined' && module.exports) module.exports = R;
})(typeof window !== 'undefined' ? window : globalThis);
