// node test_studio_rows.js
// HStudioRows.fromModel on the model embedded in ../studio.html at CUT-FINAL must give exactly rows.json.
// The model is read the same way make_rows.py reads it: the <script id="model"> element's text, parsed as JSON.
const fs = require('fs'), path = require('path'), assert = require('assert');
require('./studio_rows.js');
const html = fs.readFileSync(path.join(__dirname, '..', 'studio.html'), 'utf8');
const m = html.match(/<script[^>]*id="model"[^>]*>([\s\S]*?)<\/script>/);
if (!m) { console.log('FAIL: no model script in studio.html'); process.exit(1); }
const model = JSON.parse(m[1]);
const got = globalThis.HStudioRows.fromModel(model, 'CUT-FINAL');
const want = JSON.parse(fs.readFileSync(path.join(__dirname, 'rows.json'), 'utf8'));
let ok = true;
try { assert.deepStrictEqual(got, want); } catch (e) { ok = false; console.log('FAIL: fromModel differs from rows.json'); console.log(String(e.message).slice(0, 1500)); }
// same keys in the same order, so a JSON dump matches too (Python escapes non-ASCII, so compare parsed text)
if (ok && JSON.stringify(got) !== JSON.stringify(want)) { ok = false; console.log('FAIL: same values but a different key order'); }
console.log(`${got.rows.length} rows, ${got.months.length} months, ${got.dict.provider.length} providers, ${got.dict.dx.length} codes, ${got.rows.filter(r => r[10]).length} held`);
console.log(ok ? 'studio_rows: fromModel(studio.html model, CUT-FINAL) equals rows.json' : 'studio_rows: FAILED');
process.exit(ok ? 0 : 1);
