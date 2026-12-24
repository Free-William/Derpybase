// SPDX-License-Identifier: Apache-2.0
// DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
//
// Forms: the shapes Studio's interface can take, as rows. A family (forms/families.csv) is one thing that can take
// several forms: the page's layout, the kind of menu, how far a hover drills, how much a field row says, the shape and
// weight of controls. Each form is a row (forms/forms.csv) with its numbers in forms/tokens.csv. This file is the small
// core every form's own file builds on: it keeps which form each family has, puts it on <body> as data-fm-<family>,
// hands the form's tokens to CSS as --fm-<token>, remembers the choice, and tells listeners. It draws nothing itself
// except the chooser. A work style (feel/work_styles.csv) is then one row that picks a form for every family.
(function(){
'use strict';
const ROWS = window.FORMS_ROWS; if (!ROWS) return;
const KEY = 'derpy-forms', body = document.body;
const FAM = Object.fromEntries(ROWS.families.map(f => [f.family, f]));
const OF = f => ROWS.forms.filter(r => r.family === f), ROW = (f, v) => ROWS.forms.find(r => r.family === f && r.form === v);
const DEF = f => (OF(f).find(r => +r.default) || OF(f)[0] || {}).form;
const esc = t => String(t == null ? '' : t).replace(/[&<>"]/g, c => ({'&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;'}[c]));
const q = new URLSearchParams(location.search);
const saved = (() => { try { return JSON.parse(localStorage.getItem(KEY) || '{}'); } catch (e) { return {}; } })();
const ASKED = {};   // ?form.<family>=<form> opens in a form without saving (recorders and checks)
const cur = {};
for (const f of Object.keys(FAM)){ const a = q.get('form.' + f); if (a && ROW(f, a)) ASKED[f] = a; cur[f] = ASKED[f] || (ROW(f, saved[f]) ? saved[f] : DEF(f)); }
const listeners = [];
const tokens = (f, v) => ROWS.tokens.filter(t => t.family === f && t.form === (v || cur[f]));
const token = (f, name, dflt) => { const t = tokens(f).find(t => t.token === name); return t ? t.value : dflt; };
function paintAttr(f){
  body.setAttribute('data-fm-' + f, cur[f]);
  for (const t of ROWS.tokens.filter(t => t.family === f)) body.style.removeProperty(`--fm-${f}-${t.token}`);
  for (const t of tokens(f)) body.style.setProperty(`--fm-${f}-${t.token}`, /^[\d.]+(px|em|%)?$|^(none|uppercase)$/.test(t.value) ? t.value : JSON.stringify(t.value));
}
const ASK_STYLE = (() => { const s = q.get('style'); return !!(s && window.FEEL_ROWS && FEEL_ROWS.work_styles && FEEL_ROWS.work_styles.some(r => r.style === s)); })();
const persist = () => { if (Object.keys(ASKED).length || ASK_STYLE) return; try { localStorage.setItem(KEY, JSON.stringify(cur)); } catch (e) {} };
function set(f, v, quiet){
  if (!FAM[f] || !ROW(f, v)) return false;
  const was = cur[f]; if (was === v) return true;
  cur[f] = v; paintAttr(f); persist();
  for (const fn of listeners) try { fn(f, v, was); } catch (e) { console.error('forms listener', e); }
  document.dispatchEvent(new CustomEvent('forms:change', {detail: {family: f, form: v, was}}));
  if (!quiet && window.FEEL && FEEL.announce) FEEL.announce(`${FAM[f].title}: ${ROW(f, v).title}. ${ROW(f, v).suits}.`);
  if (!quiet && window.FEEL && FEEL.play) try { FEEL.play('snap'); } catch (e) {}
  paintPanel();
  return true;
}
const reset = () => { for (const f of Object.keys(FAM)) set(f, DEF(f), true); paintPanel(); };

// ------------------------------------------------------------ the chooser: one row of choices per family
let panel = null, opener = null;
function paintPanel(){
  if (!panel || panel.hidden) return;
  const focus = document.activeElement && panel.contains(document.activeElement) ? document.activeElement.getAttribute('data-fmset') : null;
  panel.innerHTML = `<div class="fmh"><b>Shape the interface</b><small>each row is one thing that can take several forms; a work style picks one of each</small><button type="button" class="fmx" data-fmclose aria-label="Close">×</button></div>`
    + Object.keys(FAM).map(f => `<div class="fmfam" role="radiogroup" aria-label="${esc(FAM[f].title)}"><h6 title="${esc(FAM[f].about)}">${esc(FAM[f].title)}</h6><div class="fmopts">${
      OF(f).map(r => `<button type="button" role="radio" class="fmopt" data-fmset="${esc(f)}:${esc(r.form)}" aria-checked="${cur[f] === r.form}" title="${esc(r.suits)}">${esc(r.title)}</button>`).join('')}</div><p class="fmsuits">${esc((ROW(f, cur[f]) || {}).suits || '')}</p></div>`).join('')
    + `<div class="fmfoot"><button type="button" class="fmreset" data-fmreset>Back to how Studio ships</button></div>`;
  if (focus){ const b = panel.querySelector(`[data-fmset="${focus}"]`); b && b.focus(); }
}
function open(on){
  if (!panel) return;
  panel.hidden = !on; opener && opener.setAttribute('aria-expanded', String(!!on));
  if (on){ paintPanel(); const b = panel.querySelector('[aria-checked="true"]'); b && b.focus(); } else if (opener && panel.contains(document.activeElement)) opener.focus();
}
function mount(){
  if (panel) return;
  const host = document.querySelector('header'); if (!host) return;
  opener = document.createElement('button'); opener.type = 'button'; opener.id = 'fmopen'; opener.className = 'fmopen';
  opener.setAttribute('aria-haspopup', 'dialog'); opener.setAttribute('aria-expanded', 'false'); opener.title = 'Shape the interface: layout, menus, drill-down, field rows, shape and weight';
  opener.innerHTML = '<span aria-hidden="true">⬡</span><span class="fml"> Form</span>'; opener.setAttribute('aria-label', 'Form: shape the interface');
  const feel = document.getElementById('feelopen'); (feel && feel.parentElement ? feel.parentElement : host).insertBefore(opener, feel ? feel.nextSibling : null);
  panel = document.createElement('div'); panel.id = 'fmpanel'; panel.className = 'fmpanel'; panel.hidden = true; panel.setAttribute('role', 'dialog'); panel.setAttribute('aria-label', 'Shape the interface');
  document.body.appendChild(panel);
  opener.addEventListener('click', () => open(panel.hidden));
  panel.addEventListener('click', e => {
    const s = e.target.closest('[data-fmset]'); if (s){ const [f, v] = s.dataset.fmset.split(':'); set(f, v); return; }
    if (e.target.closest('[data-fmreset]')){ reset(); return; }
    if (e.target.closest('[data-fmclose]')) open(false);
  });
  panel.addEventListener('keydown', e => {
    if (e.key === 'Escape'){ e.stopPropagation(); open(false); return; }
    const b = e.target.closest('[data-fmset]'); if (!b) return;
    const all = [...b.parentElement.querySelectorAll('[data-fmset]')], i = all.indexOf(b);
    if (e.key === 'ArrowRight' || e.key === 'ArrowLeft'){ e.preventDefault(); const n = all[(i + (e.key === 'ArrowRight' ? 1 : -1) + all.length) % all.length]; n.focus(); n.click(); }
    if (e.key === 'ArrowDown' || e.key === 'ArrowUp'){ e.preventDefault(); const fams = [...panel.querySelectorAll('.fmfam')], j = fams.indexOf(b.closest('.fmfam')), nf = fams[(j + (e.key === 'ArrowDown' ? 1 : -1) + fams.length) % fams.length]; (nf.querySelector('[aria-checked="true"]') || nf.querySelector('[data-fmset]')).focus(); }
  });
  document.addEventListener('pointerdown', e => { if (!panel.hidden && !panel.contains(e.target) && !opener.contains(e.target)) open(false); }, true);
}
for (const f of Object.keys(FAM)) paintAttr(f);
window.FORMS = {ROWS, FAM, esc, of: OF, row: ROW, def: DEF, get: f => cur[f], set, reset, token, tokens, on: fn => { listeners.push(fn); }, open, mount, all: () => Object.assign({}, cur)};
mount(); document.addEventListener('DOMContentLoaded', mount);
})();
