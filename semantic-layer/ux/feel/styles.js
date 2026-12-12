// SPDX-License-Identifier: Apache-2.0
// DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
//
// Work styles: one row (feel/work_styles.csv) names a theme, an Adapt workspace, two presentations and a density, so a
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
let cur = ASK || (STY[get()] ? get() : null);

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
  if (A){ try { A.setWorkspace(s.workspace, true); present('toolbuttons', s.toolbuttons); present('toolsbar', s.toolsbar); } catch (e) {} }
  if (!quiet) FEEL.announce(`Work style: ${s.name}. ${s.suits}.`);
  paint();
  return true;
}
// a style holds while its theme does; another theme from the menu makes the style "your own"
const live = () => cur && STY[cur] && STY[cur].theme === FEEL.theme ? cur : null;
function html(){
  const on = live();
  return `<div class="feel-styles"><h4>Work style <small>a theme, a layout and a spacing for how you like to work</small></h4><div class="feel-sts" role="radiogroup" aria-label="Work style">${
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
FEEL.styles = STY; FEEL.setStyle = id => apply(id); FEEL.style = live;
if (cur) apply(cur, true); else document.body.dataset.density = 'regular';
})();
