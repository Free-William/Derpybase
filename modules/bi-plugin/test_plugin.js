// SPDX-License-Identifier: Apache-2.0
// DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
//
// Witness checks for the plugin core's mapping rules, in node with no host and no dependencies: `node test_plugin.js`
// (exits non-zero on any failure, or if none ran). Each rule has a known-bad case it must catch. test_hosts.js runs the
// built plugins in a browser against mocked Tableau and Power BI hosts; mutations.js breaks the core on purpose.
'use strict';
const path = require('path');
const DV = require(path.join(__dirname, '..', '..', 'semantic-layer', 'ux', 'viz', 'viz.js'));
const P = require(process.env.PLUGIN_JS || path.join(__dirname, 'core', 'plugin_core.js'));
const FIX = require('./fixtures/rows.json').rows;
let n = 0; const failed = [];
const check = (name, cond) => { n++; if (!cond) { failed.push(name); console.log('FAIL', name); } };
const M = 'Paid amount (settled)';
const map = {x: 'Service month', color: 'Payer', y: [M]};
const cellOf = (F, x, c) => F.cells.find(z => z.kv.x === x && z.kv.c === c);

// 1. the warehouse fixture: every value and state lands where SQL put it
{
  const {frame: F, notes} = P.toFrame(DV, FIX, map);
  check('fixture: no notes when the state field is there', notes.length === 0);
  check('fixture: one cell per row', F.cells.length === FIX.length);
  let same = 0;
  FIX.forEach(r => {
    const c = cellOf(F, r['Service month'], r.Payer), st = c && c.st.m0;
    const want = {confirmed: 'ok', partial: 'partial', 'no eligible result': 'none', 'confirmed zero': 'zero'}[r[M + ' state']];
    const vOk = want === 'none' ? c.v.m0 == null : Math.abs(c.v.m0 - r[M]) < 1e-9;
    if (c && st === want && vOk && (c.held.m0 || 0) === (r[M + ' held'] || 0)) same++;
  });
  check('fixture: every cell matches its SQL row (value, state, held)', same === FIX.length);
  check('fixture: months read as time and sorted', F.fields.x.time === 'valid' && F.fields.x.order.join() === [...new Set(FIX.map(r => r['Service month']))].sort().join());
  check('fixture: a line over time', P.spec(DV, F).mark === 'line');
  const res = DV.render(F, P.spec(DV, F), {width: 640, height: 300});
  check('fixture: the engine draws it', !res.refused && res.marks.length === FIX.length);
  check('fixture: 4 partial badges', (res.html.match(/class="dv-badge/g) || []).length === FIX.filter(r => r[M + ' state'] === 'partial').length);
  check('fixture: 12 no-result rings', (res.html.match(/class="dv-none"/g) || []).length === FIX.filter(r => r[M + ' state'] === 'no eligible result').length);
}

// 2. known-bad cases, each must be caught
{
  const rows = [{m: '2024-01', p: 5, 'p state': 'no eligible result'}, {m: '2024-02', p: 3, 'p state': 'confirmed'}];
  const {frame: F} = P.toFrame(DV, rows, {x: 'm', y: ['p']});
  check('a 0 or value under "no eligible result" is not drawn as a value', F.cells[0].v.m0 == null && F.cells[0].st.m0 === 'none');
}
{
  const {frame: F} = P.toFrame(DV, [{m: 'a', p: null, 'p state': 'confirmed zero'}, {m: 'b', p: 1, 'p state': 'confirmed'}], {x: 'm', y: ['p']});
  check('"confirmed zero" with a blank is a real 0', F.cells[0].v.m0 === 0 && F.cells[0].st.m0 === 'zero');
}
{
  const {frame: F} = P.toFrame(DV, [{m: 'a', p: null, 'p state': 'confirmed'}, {m: 'b', p: 1, 'p state': 'partial'}], {x: 'm', y: ['p']});
  check('"confirmed" with a blank becomes no result, not zero', F.cells[0].v.m0 == null && F.cells[0].st.m0 === 'none');
}
{
  const {frame: F, notes} = P.toFrame(DV, [{m: 'a', p: 4, 'p state': 'approved-ish'}, {m: 'b', p: 1, 'p state': 'confirmed'}], {x: 'm', y: ['p']});
  check('an unknown state word is unknown, never confirmed', F.cells[0].st.m0 === 'unknown');
  check('an unknown state word is named in a note', notes.some(t => /approved-ish/.test(t)));
}
{
  const {frame: F, notes} = P.toFrame(DV, [{m: 'a', p: null}, {m: 'b', p: 0}], {x: 'm', y: ['p']});
  check('no state field: a note says so', notes.some(t => /No state field for p/.test(t)));
  check('no state field: a blank is no result, not zero', F.cells[0].v.m0 == null && F.cells[1].v.m0 === 0);
}
{
  // Power BI names well fields after their summarization (BEAST-Claude, Habitat 534 X1): the companions are still found
  const rows = [{m: 'a', 'Sum of Paid': 5, 'First Paid state': 'partial', 'Sum of Paid held': 1}, {m: 'b', 'Sum of Paid': null, 'First Paid state': 'no eligible result', 'Sum of Paid held': 0}];
  const {frame: F, notes} = P.toFrame(DV, rows, {x: 'm', y: ['Sum of Paid']});
  check('Power BI "First … state" / "Sum of … held" are found as companions', F.cells[0].st.m0 === 'partial' && F.cells[1].st.m0 === 'none' && !notes.some(t => /No state field/.test(t)));
  const c = P.companions(['First visit', 'First visit state', 'visit state'], ['First visit']);
  check('an exact companion name wins over a summarized one', c.state['First visit'] === 'First visit state');
  // "First … state" and "Last … state" both in the well (BEAST-Claude 554): one is used, and the pair is named
  const two = P.toFrame(DV, [{m: 'a', 'Sum of Paid': 5, 'First Paid state': 'partial', 'Last Paid state': 'confirmed'}], {x: 'm', y: ['Sum of Paid']}).notes;
  check('two fields that could be one companion: a note names both', two.some(t => /'First Paid state' and 'Last Paid state' could each be the same companion; used 'First Paid state'/.test(t)) && !two.some(t => /No state field/.test(t)));
  check('one companion per name: no such note', !notes.some(t => /could each be/.test(t)));
  check('the note names both hosts\' wells', P.toFrame(DV, [{m: 'a', p: 1}], {x: 'm', y: ['p']}).notes.some(t => /Tooltip or Detail in Tableau, or to the 'States and held counts' well in Power BI/.test(t)));
}
{
  const {frame, notes} = P.toFrame(DV, [{m: 'a', p: 1}], {x: 'm', y: []});
  check('no measure mapped: a prompt, not a frame', frame === null && /Put a field/.test(notes[0]));
}
{
  const {frame: F, notes} = P.toFrame(DV, [{m: 'a', p: 1, 'p state': 'confirmed'}, {m: 'a', p: 2, 'p state': 'confirmed'}], {x: 'm', y: ['p']});
  check('a repeated axis value is reported', notes.some(t => /repeated/.test(t)) && F.cells.length === 1);
}
{
  const {frame: F} = P.toFrame(DV, [{m: 'b', p: 1}, {m: 'a', p: 2}], {x: 'm', y: ['p']});
  check('names that are not dates keep their arrival order and are not time', F.fields.x.time !== 'valid' && P.spec(DV, F).mark === 'bar');
}
{
  const {frame: F} = P.toFrame(DV, [{m: 'a', r: 2, 'r state': 'confirmed'}, {m: 'b', r: 1, 'r state': 'confirmed'}], {x: 'm', y: ['r']});
  const {frame: G} = P.toFrame(DV, [{m: 'a', 'PMPM rate': 2}], {x: 'm', y: ['PMPM rate']});
  check('a rate is not additive (no stacks); a sum is', G.fields.m0.additive === false && F.fields.m0.additive === true);
}

{
  const {frame: F} = P.toFrame(DV, [{m: '2024-03', p: 1}, {m: '2024-01', p: 2}, {m: '2024-02', p: 3}], {x: 'm', y: ['p']});
  check('months that arrive out of order are drawn in order', F.fields.x.order.join() === '2024-01,2024-02,2024-03');
}

// 2b. from the code review: dates, blanks, codes, duplicates, mixed states, legends with two measures
{
  const d = (y, mo, day = 1) => new Date(Date.UTC(y, mo - 1, day));
  const {frame: F} = P.toFrame(DV, [{m: d(2024, 3), p: 1}, {m: d(2024, 1), p: 2}, {m: d(2024, 2), p: 3}], {x: 'm', y: ['p']});
  check('Date objects on the first of the month read as months, in order', F.fields.x.time === 'valid' && F.fields.x.order.join() === '2024-01,2024-02,2024-03');
  const {frame: G} = P.toFrame(DV, [{m: d(2024, 1, 15), p: 1}, {m: d(2024, 1, 2), p: 2}], {x: 'm', y: ['p']});
  check('other Date objects read as days', G.fields.x.time === 'valid' && G.fields.x.order.join() === '2024-01-02,2024-01-15');
}
{
  const {frame: F} = P.toFrame(DV, [{m: 'a', p: '  '}, {m: 'b', p: Infinity}, {m: 'c', p: true}, {m: 'd', p: ' 4 '}], {x: 'm', y: ['p']});
  check('a whitespace, infinite or boolean measure is no result, never zero', F.cells.slice(0, 3).every(c => c.v.m0 == null) && F.cells[3].v.m0 === 4);
}
{
  const zips = [{z: '9021', p: 1}, {z: '1002', p: 2}];
  check('4-digit codes are not years unless the host says the field is a date', P.toFrame(DV, zips, {x: 'z', y: ['p']}).frame.fields.x.time !== 'valid'
    && P.toFrame(DV, zips, {x: 'z', y: ['p'], xTime: true}).frame.fields.x.time === 'valid');
  const {frame: F} = P.toFrame(DV, [{m: null, p: 1}, {m: '2024-02', p: 2}, {m: '2024-01', p: 3}], {x: 'm', y: ['p']});
  check('a null member goes last on a time axis', F.fields.x.time === 'valid' && F.fields.x.order.join() === '2024-01,2024-02,(null)');
}
{
  const rows = [{m: 'a', p: 1, 'p state': 'confirmed'}, {m: 'a', p: null, 'p state': 'confirmed'}, {m: 'b', p: 2, 'p state': 'confirmed'}, {m: 'b', p: 2, 'p state': 'confirmed'}];
  const {frame: F} = P.toFrame(DV, rows, {x: 'm', y: ['p']});
  check('duplicate rows that disagree show as unknown, not as either value', F.cells[0].v.m0 == null && F.cells[0].st.m0 === 'unknown');
  check('duplicate rows that agree keep their value', F.cells[1].v.m0 === 2 && F.cells[1].st.m0 === 'ok');
}
{
  const {frame: F, notes} = P.toFrame(DV, [{m: 'a', p: 1, 'p state': '*'}, {m: 'b', p: 1, 'p state': 'confirmed'}], {x: 'm', y: ['p']});
  check("Tableau's * (several states) is unknown with its own note, not an unknown word", F.cells[0].st.m0 === 'unknown' && notes.some(t => /several states/.test(t)) && !notes.some(t => /not recognized/.test(t)));
}
{
  const {notes} = P.toFrame(DV, [{m: 'a', s: 'x', p: 1, q: 2}], {x: 'm', color: 's', y: ['p', 'q']});
  check('a second measure left out because of the legend is named in a note', notes.some(t => /q left out/.test(t)));
  check('data cut off by the host is reported', P.toFrame(DV, [{m: 'a', p: 1}], {x: 'm', y: ['p'], truncated: 30000}).notes.some(t => /first 30000 rows/.test(t)));
  check('a calculation like SUM(x)/SUM(y) keeps its name', P.bare('SUM(x)/SUM(y)') === 'SUM(x)/SUM(y)' && P.bare('SUM(Paid (net))') === 'Paid (net)');
}

// 3. Tableau: encodings name the field, summary columns name the aggregate
{
  const spec = {activeMarksSpecificationIndex: 0, marksSpecifications: [{encodings: [
    {id: 'x', field: {name: 'Service month'}}, {id: 'color', field: {name: 'Payer'}}, {id: 'y', field: {name: M}}]}]};
  const cols = ['Service month', 'Payer', `SUM(${M})`, `ATTR(${M} state)`, `SUM(${M} held)`];
  const table = {columns: cols.map((fieldName, index) => ({fieldName, index})), data: FIX.map(r => [r['Service month'], r.Payer, r[M], r[M + ' state'], r[M + ' held']].map(v => ({value: v == null ? '%null%' : String(v), nativeValue: v})))};
  const {rows, mapping} = P.fromTableau(spec, table);
  check('Tableau: "SUM(Paid)" column found for the "Paid" encoding', mapping.y[0] === `SUM(${M})` && mapping.x === 'Service month' && mapping.color === 'Payer');
  const {frame: F, notes} = P.toFrame(DV, rows, mapping);
  check('Tableau: state and held found through ATTR()/SUM()', notes.length === 0 && F.cells.filter(c => c.st.m0 === 'partial').length === 4);
  check('Tableau: "%null%" on the axis is a null member, not a name', P.toFrame(DV, [{a: '%null%', b: 1}, {a: 'k', b: 2}], {x: 'a', y: ['b']}).frame.cells[0].kv.x === '(null)');
  check('Tableau: "%null%" is no result', P.toFrame(DV, [{a: 'x', b: '%null%'}], {x: 'a', y: ['b']}).frame.cells[0].v.m0 == null);
}

// 4. Power BI: a table data view with roles
{
  const columns = [{displayName: 'Service month', roles: {x: true}}, {displayName: 'Payer', roles: {color: true}}, {displayName: M, roles: {y: true}}, {displayName: M + ' state', roles: {states: true}}, {displayName: M + ' held', roles: {states: true}}];
  const dv = {table: {columns, rows: FIX.map(r => [r['Service month'], r.Payer, r[M], r[M + ' state'], r[M + ' held']])}};
  const {rows, mapping} = P.fromPowerBI(dv);
  check('Power BI: roles become the mapping', mapping.x === 'Service month' && mapping.color === 'Payer' && mapping.y.join() === M);
  const {frame: F} = P.toFrame(DV, rows, mapping);
  check('Power BI: 12 no-result cells', F.cells.filter(c => c.st.m0 === 'none').length === 12);
  const twin = {metadata: {segment: {}}, table: {columns: [{displayName: 'Month', roles: {x: true}, type: {dateTime: true}}, {displayName: 'Paid', roles: {y: true}}, {displayName: 'Paid', roles: {y: true}}], rows: [[new Date(Date.UTC(2024, 0, 1)), 1, 2]]}};
  const tw = P.fromPowerBI(twin);
  check('Power BI: two fields sharing a caption stay two columns', tw.mapping.y.join('|') === 'Paid|Paid (2)' && tw.rows[0]['Paid (2)'] === 2);
  check('Power BI: a date axis is time, and a cut-off data view is flagged', tw.mapping.xTime === true && tw.mapping.truncated === 1);
  const tt = P.fromTableau({marksSpecifications: [{encodings: [{id: 'x', field: {name: 'Year'}}, {id: 'y', field: {name: 'p'}}]}]}, {columns: [{fieldName: 'Year', index: 0, dataType: 'date'}, {fieldName: 'SUM(p)', index: 1}], data: [[{value: '2024', nativeValue: '2024'}, {value: '1', nativeValue: 1}]]});
  check('Tableau: a date-typed column tells the core the axis is time', tt.mapping.xTime === true);
  check('Power BI: no data view is an empty mapping, not a crash', P.fromPowerBI(undefined).mapping.y.length === 0);
}

// 5. what the plugin brings back in each tool comes from Studio's native-support table, not a list kept here
{
  const t = P.targets(DV, 'tableau'), b = P.targets(DV, 'powerbi'), has = (l, id) => l.some(x => x.id === id);
  check('targets: result states are a plugin feature in both tools', has(t, 'states') && has(b, 'states'));
  check('targets: a native bar is not', !has(t, 'bar') && !has(b, 'bar'));
  check('targets: tool differences come through (box plot: native in Tableau, not in Power BI)', !has(t, 'box') && has(b, 'box'));
}

// 6. B37 level-up: suppressed state blanking, ZIP3 map, crosstab, and row-driven geometry marks
{
  DV.GEO = require(path.join(__dirname, '..', '..', 'semantic-layer', 'ux', 'viz', 'vendor', 'geo-new-england.js'));
  require(path.join(__dirname, '..', '..', 'semantic-layer', 'ux', 'viz', 'geometry', 'rowmarks.js'));
  const zrows = [
    {ZIP3: '011', PMPM: 320, 'PMPM state': 'confirmed'},
    {ZIP3: '012', PMPM: 410, 'PMPM state': 'partial', 'PMPM held': 2},
    {ZIP3: '010', PMPM: 0, 'PMPM state': 'suppressed (<11)'},
  ];
  const {frame: ZF} = P.toFrame(DV, zrows, {x: 'ZIP3', y: ['PMPM']});
  check('suppressed (<11) maps to suppressed and blanks any host-supplied 0', ZF.cells[2].st.m0 === 'suppressed' && ZF.cells[2].v.m0 == null);
  check('ZIP3 axis auto-detects geo=zip3', ZF.fields.x.geo === 'zip3');
  const mres = DV.render(ZF, P.spec(DV, ZF, 'map'), {width: 640, height: 360});
  check('map renders New England ZIP3 hex tiles with suppressed <11 hatching (no <undefined)', !mres.refused && /<svg/.test(mres.html) && /011/.test(mres.html) && /(&lt;|<)11/.test(mres.html) && !/undefined/.test(mres.html));
  const cres = DV.render(P.toFrame(DV, FIX.slice(0, 12), {x: 'Service month', color: 'Payer', y: [M]}).frame,
    P.spec(DV, P.toFrame(DV, FIX.slice(0, 12), {x: 'Service month', color: 'Payer', y: [M]}).frame, 'crosstab'), {width: 640, height: 320});
  check('crosstab renders matrix table through plugin core', !cres.refused && /<table/.test(cres.html));
  const lrows = [{Payer: 'BB', Paid: 149579, 'Paid state': 'partial'}, {Payer: 'EC', Paid: 247647, 'Paid state': 'partial'}, {Payer: 'HW', Paid: 306190, 'Paid state': 'partial'}];
  const {frame: LF} = P.toFrame(DV, lrows, {x: 'Payer', y: ['Paid']});
  const lres = DV.render(LF, P.spec(DV, LF, 'lollipop'), {width: 600, height: 300});
  const rres = DV.render(LF, P.spec(DV, LF, 'rose'), {width: 600, height: 300});
  check('row-driven geometry marks (lollipop, rose) render via plugin core', !lres.refused && /<svg/.test(lres.html) && !rres.refused && /<svg/.test(rres.html));
  const brows = [
    {Month: '2025-01', Payer: 'BB', Paid: 100, 'Paid state': 'confirmed'}, {Month: '2025-01', Payer: 'HW', Paid: 200, 'Paid state': 'confirmed'},
    {Month: '2025-02', Payer: 'BB', Paid: 250, 'Paid state': 'confirmed'}, {Month: '2025-02', Payer: 'HW', Paid: 150, 'Paid state': 'confirmed'},
  ];
  const {frame: BF} = P.toFrame(DV, brows, {x: 'Month', color: 'Payer', y: ['Paid']});
  const bres = DV.render(BF, P.spec(DV, BF, 'bump'), {width: 600, height: 300});
  check('row-driven geometry mark (bump) renders rank ribbons via plugin core', !bres.refused && /<svg/.test(bres.html));
}

console.log(`${n - failed.length}/${n} plugin checks passed`);
process.exit(failed.length || !n ? 1 : 0);
