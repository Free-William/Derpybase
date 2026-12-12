// SPDX-License-Identifier: Apache-2.0
// DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
// Shared browser UI core helpers (pagekit/ui_core.js).
// HTML escaper: escapes &, <, >, ", '; null and undefined become ''.
function esc(s) {
  return String(s == null ? '' : s).replace(/[&<>"']/g, c => ({
    '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;'
  }[c]));
}
var UI = (typeof globalThis !== 'undefined' && globalThis.UI) || {};
UI.esc = esc;
if (typeof globalThis !== 'undefined') { globalThis.UI = UI; globalThis.esc = esc; }
if (typeof module !== 'undefined' && module.exports) module.exports = { esc, UI };
