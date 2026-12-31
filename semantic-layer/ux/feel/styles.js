// SPDX-License-Identifier: Apache-2.0
// DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
//
// Work styles: one row (feel/work_styles.csv) names a theme, an Adapt workspace, two presentations, a density and one
// form per family (whole-page layout, menu, drill depth, field detail, shape: semantic-layer/ux/forms), so a
// person picks how they like to work instead of one default for everyone. This file only reads those rows and hands
// each value to the piece that owns it: FEEL.setTheme for the theme, ADAPT for the workspace and presentations, and a
// data-density attribute on <body> for spacing. `studio.html?style=<id>` opens in a style without saving (recorders).
(function(){
'use strict';
const ROWS = window.FEEL_ROWS, FEEL = window.FEEL;
if (!ROWS || !ROWS.work_styles || !FEEL) return;
const STY = Object.fromEntries(ROWS.work_styles.map(r => [r.style, r])), KEY = 'derpy-style';
const q = new URLSearchParams(location.search), ASK = STY[q.get('style')] ? q.get('style') : null;
const get = () => { try { return localStorage.getItem(KEY); } catch (e) { return null; } };
const esc = t => String(t).replace(/[&<>"]/g, c => ({'&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;'}[c]));
const FAMS = window.FORMS ? Object.keys(FORMS.FAM) : ['shell', 'menu', 'drill', 'fields', 'shape'];   // every family in forms/families.csv
// an edition (feel/editions.csv) names the style it opens with, e.g. studio.html?edition=enterprise. The edition keeps
// its own saved settings (app.html scopes localStorage to it), so a style chosen inside it wins there, and plain Studio
// never sees it. The edition's own style is not saved, so a later change to its row still reaches everyone.
const ED = (ROWS.editions || []).find(e => e.edition === q.get('edition') && STY[e.style]) || null;
let busy = false, cur = ASK || (STY[get()] ? get() : (ED ? ED.style : null));

// Adapt cycles a presentation family with its own header button; pressing it until it shows the wanted one keeps
// Adapt the only writer of its own state.
function present(fam, want){
  const A = window.ADAPT; if (!A || !A.S || !A.S.pres) return;
  for (let i = 0; i < 4 && A.S.pres[fam] !== want; i++){
    const b = document.querySelector(`#adbar .adh button[data-adpres="${fam}"]`); if (!b) { A.S.pres[fam] = want; break; } b.click();
  }
}
function apply(id, quiet){
  const s = STY[id]; if (!s) return false;
  cur = id; if (!ASK) try { localStorage.setItem(KEY, id); } catch (e) {}
  document.body.dataset.density = s.density || 'regular';
  if (FEEL.theme !== s.theme) FEEL.setTheme(s.theme);
  const A = window.ADAPT;
  if (A){ try { A.setWorkspace(s.workspace, true); present('toolbuttons', s.toolbuttons); present('toolsbar', s.toolsbar);
    // the Adapt level is set when a style is chosen, not at every visit, so a level the person picks afterwards stays
    if (s.adapt && A.level && quiet !== true) A.level(s.adapt); } catch (e) {} }
  // the forms module owns the shape of the page: a style names one form per family, and FORMS does the rest
  const F = window.FORMS; if (F){ busy = true; try { for (const f of FAMS) if (s[f] && !q.get('form.' + f) && F.get(f) !== s[f]) F.set(f, s[f], true); } finally { busy = false; } }
  if (!quiet) FEEL.announce(`Work style: ${s.name}. ${s.suits}.`);
  paint();
  return true;
}
// a style holds while its theme does; another theme from the menu makes the style "your own"
const live = () => cur && STY[cur] && STY[cur].theme === FEEL.theme && (!window.FORMS || FAMS.every(f => !STY[cur][f] || q.get('form.' + f) || FORMS.get(f) === STY[cur][f])) ? cur : null;
function html(){
  const on = live();
  return `<div class="feel-styles"><h4>Work style <small>a whole interface for how you like to work: layout, menus, detail, shape and theme</small></h4><div class="feel-sts" role="radiogroup" aria-label="Work style">${
    ROWS.work_styles.map(s => `<label class="feel-st${s.style === on ? ' on' : ''}"><input type="radio" name="feelstyle" value="${esc(s.style)}"${s.style === on ? ' checked' : ''}><span><b>${esc(s.name)}</b><small>${esc(s.suits)}</small></span></label>`).join('')
  }</div></div>`;
}
function paint(){
  const pop = document.getElementById('feelmenu'); if (!pop || pop.hidden) return;
  const old = pop.querySelector('.feel-styles'); if (old) old.remove();
  pop.insertAdjacentHTML('afterbegin', html());
}
// the Feel menu redraws itself whole; put the styles back on top each time it does
// (feel.js makes the menu once the header is there, so the watch starts whenever the menu first exists)
function watch(){
  const pop = document.getElementById('feelmenu'); if (!pop || pop.dataset.styles) return; pop.dataset.styles = '1';
  new MutationObserver(() => { if (!pop.hidden && !pop.querySelector('.feel-styles')) paint(); }).observe(pop, {childList: true, attributes: true, attributeFilter: ['hidden']});
  if (!pop.hidden) paint();
}
watch(); document.addEventListener('DOMContentLoaded', watch); window.addEventListener('load', watch);
document.addEventListener('click', e => { if (e.target && e.target.closest && e.target.closest('#feelopen')) watch(); }, true);
document.addEventListener('change', e => { const t = e.target; if (t && t.name === 'feelstyle') apply(t.value); });
// a form changed by hand makes the style "your own": it is no longer put back at the next visit
if (window.FORMS) FORMS.on(() => { if (busy) return; if (cur && !live()){ cur = null; if (!ASK) try { localStorage.removeItem(KEY); } catch (e) {} } paint(); });
FEEL.styles = STY; FEEL.setStyle = id => apply(id); FEEL.style = live; FEEL.edition = () => ED ? ED.edition : null;
if (cur) apply(cur, !ASK && cur === get()); else document.body.dataset.density = 'regular';
})();
