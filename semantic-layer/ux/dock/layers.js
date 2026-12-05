// SPDX-License-Identifier: Apache-2.0
// DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
//
// The example workspace: three more semantic layers (Pharmacy, Quality, Provider network) of designed fields, so Build
// can be tried at the size a real team works at: hundreds of fields from several layers. Every field here is INVENTED
// and DESIGNED, NOT BUILT: it has a name, a role, a folder and a meaning, but no rows, so it browses, searches, sorts,
// hides and renames like any field, and the chart says plainly that it has no rows yet. Nothing is random: the same
// names come out every time, made from the word lists below.
//
// It loads by default; ?workspace=small in the address, or the layer switcher at the top of the Data panel, leaves it out.
(function(){
'use strict';
const X = {
  rx: {name: 'Pharmacy layer', owner: 'Pharmacy analytics (example)', col: '#2a9d8f', note: 'fills, drugs, prescribers and pharmacies',
    dims: {Drug: ['Drug class', 'Drug name', 'Brand or generic', 'Specialty drug flag', 'Formulary tier', 'Route', 'Strength', 'Dosage form'],
           Dispensing: ['Pharmacy channel', 'Pharmacy name', 'Pharmacy chain', 'Fill month', 'Fill year', 'Refill number', 'Days supply band'],
           Prescriber: ['Prescriber specialty', 'Prescriber name', 'Prescriber region', 'Prescriber network status']},
    meas: {Cost: ['Ingredient cost', 'Dispensing fee', 'Rebate amount', 'Net drug cost', 'Member copay'], Use: ['Fill count', 'Days supply', 'Units dispensed', 'Prescriptions', 'Members with a fill']},
    vary: ['per member month', 'mail order', 'retail', 'specialty', 'year to date', 'prior year', 'per 1,000 members'],
    filt: ['Specialty fills only', 'Generic fills only', 'Mail order only', 'Reversed fills excluded', 'Compound fills excluded', 'Controlled substances only', 'Paid fills only']},
  qual: {name: 'Quality layer', owner: 'Quality programs (example)', col: '#9b5de5', note: 'measures, gaps in care and outcomes',
    dims: {Program: ['Quality program', 'Measure name', 'Measure domain', 'Measure year', 'Star weight', 'Numerator source'],
           Population: ['Eligible population', 'Risk tier', 'Chronic condition', 'Attributed clinic', 'Care manager'],
           Outcome: ['Gap status', 'Gap closure month', 'Outreach channel', 'Outreach result', 'Exclusion reason']},
    meas: {Rates: ['Measure rate', 'Gap closure rate', 'Readmission rate', 'Screening rate', 'Adherence rate'], Counts: ['Open gaps', 'Closed gaps', 'Eligible members', 'Outreach attempts', 'Avoidable visits']},
    vary: ['vs target', 'vs prior year', 'year to date', 'by age band', 'rolling 12 months', 'risk adjusted', 'per 1,000 members'],
    filt: ['Open gaps only', 'Eligible members only', 'Exclusions removed', 'Hybrid measures only', 'Star measures only', 'Attributed members only', 'Final rates only']},
  net: {name: 'Provider network layer', owner: 'Network management (example)', col: '#f4a261', note: 'contracts, sites, panels and access',
    dims: {Contract: ['Contract name', 'Contract type', 'Contract start month', 'Fee schedule', 'Payment model', 'Risk arrangement'],
           Site: ['Site name', 'Site county', 'Site type', 'Bed size band', 'Accreditation', 'Telehealth offered'],
           Panel: ['Panel status', 'Accepting new members', 'Language spoken', 'Board certification', 'Network tier']},
    meas: {Access: ['Providers in network', 'Open panels', 'Average drive minutes', 'Appointment wait days', 'Sites within 30 miles'], Money: ['Contracted spend', 'Shared savings', 'Quality bonus paid', 'Capitation paid', 'Out-of-network spend']},
    vary: ['per member month', 'vs prior year', 'year to date', 'by county', 'urban', 'rural', 'per 1,000 members'],
    filt: ['In network only', 'Accepting new members only', 'Telehealth sites only', 'Active contracts only', 'Board certified only', 'Primary care only', 'Value-based contracts only']},
};
const slug = s => s.toLowerCase().replace(/[^a-z0-9]+/g, '_').replace(/^_|_$/g, '');
const ids = {};
let loaded = false;
function make(key){
  const L = X[key], out = [];
  const add = (name, role, folder, meaning, extra) => {
    const id = 'ex_' + key + '_' + slug(name);
    if (FB[id]) return;
    const f = Object.assign({id, name, caption: name, role, entity: `${L.name} (example)`, grain: '', additivity: role === 'measure' ? 'designed' : '', period_anchor: '', datatype: '', unit: '',
      origin: 'example', approval: 'proposed', sensitivity: 'internal', owner: L.owner, source_family: [], status: 'not_built',
      meaning: `Example field (invented, designed, no rows yet) in the ${L.name}: ${meaning}`, formula: '', deprecated_by: null, came_from: 'example workspace',
      hierarchy_parent: null, hierarchy_capable: 0, example: key}, extra || {});
    FIELDS.push(f); FB[id] = f; PATHS[id] = [[L.name, folder]]; out.push(id);
  };
  for (const [folder, names] of Object.entries(L.dims)) names.forEach(n => add(n, 'dimension', folder, `${n.toLowerCase()}, one value per row of ${L.note}.`));
  for (const [folder, names] of Object.entries(L.meas)) names.forEach(n => {
    add(n, 'measure', folder, `${n.toLowerCase()}, summed at the query grain.`);
    L.vary.forEach(v => add(`${n} (${v})`, 'measure', folder + ' › Variants', `${n.toLowerCase()}, ${v}.`));
  });
  L.filt.forEach(n => add(n, 'filter', 'Filters', `a saved condition: ${n.toLowerCase()}.`));
  ids[key] = out;
  return out;
}
// layersOf is the page's: a field in an example layer belongs to that layer alone
function hook(){
  if (hook.done || typeof layersOf !== 'function') return; hook.done = true;
  const base = layersOf;
  layersOf = function(id){ const f = FB[id]; if (f && f.example && X[f.example]) return [f.example]; return base.apply(this, arguments); };
}
function load(quiet){
  if (loaded) return 0;
  hook(); let n = 0;
  for (const key of Object.keys(X)){ LAYERS[key] = {name: X[key].name, owner: X[key].owner, col: X[key].col, note: X[key].note, example: true}; n += make(key).length; }
  loaded = true;
  try { renderAll(); } catch (e) {} if (window.PICKER && PICKER.refresh) try { PICKER.refresh(); } catch (e) {}
  if (!quiet && typeof toast === 'function') toast(`Example workspace: ${n} designed fields in 3 more layers (invented, no rows yet)`);
  return n;
}
window.XLAYERS = {load, get loaded(){ return loaded; }, ids, X, count: () => Object.values(ids).reduce((a, b) => a + b.length, 0)};
// On by default, before the picker reads the layer, so a project starts with its own pieces and the example layers wait
// in Choose pieces… (Choose pieces > All brings every field in). ?workspace=small, or the layer switcher, leaves them out.
const KW = 'derpy-workspace';
let off = false; try { off = localStorage.getItem(KW) === 'small'; } catch (e) {}
if (/[?&]workspace=small\b/.test(location.search + location.hash)) off = true;
if (/[?&]workspace=example\b/.test(location.search + location.hash)) off = false;
window.XLAYERS.KW = KW;
window.XLAYERS.setOn = on => { try { localStorage.setItem(KW, on ? 'example' : 'small'); } catch (e) {} if (on) load(); else location.reload(); };
if (!off) load(true);
})();
