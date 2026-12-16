// Run with node test_objects.js. No browser or network required.
const assert = require('node:assert/strict');
global.window = global;
require('./rows.js');
require('./objects.js');
require('./suite.js');
const { object, R, markObject } = SUITE;
const sheet = { ds: 'world', viz: 'bar', enc: { x: 'region', y: 'population' } };
const dashboard = object('dashboards', { sheets: [sheet] });
const tile = dashboard.follow('tiles')[0];
assert.equal(tile.value, sheet);
assert.deepEqual(tile.values('fields').map(f => f.field).sort(), ['population', 'region']);
const world = tile.follow('dataset')[0];
const region = world.follow('fields').find(f => f.key() === 'region');
assert.equal(region.values('dataset')[0], world.value);
assert.equal(region.values('schema')[0].type, 'dimension');
assert.equal(world.follow('calculations')[0].values('dataset')[0], world.value);
assert.equal(tile.follow('view')[0].key(), 'bar');
assert.equal(object('aliases', {field: 'term', value: 'Fall'}).key(), 'term\u0001Fall');
const mark = markObject('world', { filt: ['region', 'Europe'], m: 'population' });
const keep = mark.follow('holders').find(use => use.value.behavior === 'keep');
assert.equal(keep.follow('behavior')[0].values('uses').includes(keep.value), true);
assert.equal(object('menus', { name: 'File' }).values('items').some(x => x.do === 'pptx'), true);

// A role change replaces the projection. Already open objects must follow it.
const before = R.fields;
R.fields = before.filter(f => f !== region.value);
assert.deepEqual(mark.values('fields').map(f => f.field), ['population']);
R.fields = before;

// Walk a cycle without cloning the shared dataset. A new inverse needs only a rule.
const source = object('sources', R.sources.find(s => s.id === 'grandbend'));
const edge = source.follow('contexts')[0].follow('connections')[0];
assert.equal(edge.follow('left')[0].values('left').includes(edge.value), true);
const target = edge.follow('right')[0];
target.schema.links.incoming = ['relations', 'id', 'right'];
assert.equal(target.values('incoming').includes(edge.value), true);
delete target.schema.links.incoming;
assert.throws(() => object('unknown', {}), /Unknown suite object/);
console.log('Object walks, shared endpoints, live visibility and dictionary extension passed');
