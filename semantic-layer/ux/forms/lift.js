// SPDX-License-Identifier: Apache-2.0
// DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
//
// Lift: how a thing that opens on top of the page (a right-click menu, a hover card, a codex, a dropdown, the command
// box) is set apart from what is under it. Soft is how Studio ships. The other forms give the top layer a much darker
// shadow, a heavier border, and for menus a dimmed page behind, so it can never be read as part of the page. Every
// value is a row (forms/tokens.csv, family lift); this file only hands the raw values to CSS as --lift-<token>,
// because the core hands tokens over as quoted strings, which a shadow cannot be. lift.css says where they apply.
(function(){
'use strict';
const F = window.FORMS; if (!F) return;
const NAMES = () => [...new Set(F.ROWS.tokens.filter(t => t.family === 'lift').map(t => t.token))];
function paint(){
  const b = document.body; if (!b) return;
  for (const n of NAMES()) b.style.removeProperty('--lift-' + n);
  for (const t of F.tokens('lift')) b.style.setProperty('--lift-' + t.token, t.value);
}
paint(); document.addEventListener('DOMContentLoaded', paint);
F.on(f => { if (f === 'lift') paint(); });
F.lift = {paint};
})();
