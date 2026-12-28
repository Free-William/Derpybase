// SPDX-License-Identifier: Apache-2.0
// DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
//
// Failing-first regression suite for Groovy Loft history cloning (B35 L6 / loft-history-clone):
//   1. Claude on derpy's 5-step trace: mute, unmute, undo, undo, redo leaves clip muted ('1').
//   2. Codex on derpy's 376-session reload/redo grid (47 clips x 8 sessions: toggle + bars edits).
//   3. Refused in-place edit / propose after undo cannot rewrite earlier history groups.
//   4. LOFT.changing() returns cloned ops rather than live R row aliases.
//   5. core.js and the embedded script in loft.html stay byte-for-byte identical.
'use strict';
const assert = require('assert');
const fs = require('fs');
const path = require('path');
const vm = require('vm');

const HERE = __dirname;
const CORE_PATH = path.join(HERE, 'core.js');
const HTML_PATH = path.join(HERE, 'loft.html');

function loadShippedFromHtml(htmlText) {
  const mCols = htmlText.match(/window\.LOFT_COLS\s*=\s*(\{[\s\S]*?\});/);
  const mRows = htmlText.match(/window\.LOFT_ROWS\s*=\s*(\{[\s\S]*?\});/);
  assert(mCols && mRows, 'loft.html must define window.LOFT_COLS and window.LOFT_ROWS');
  return {cols: JSON.parse(mCols[1]), rows: JSON.parse(mRows[1])};
}

function extractEmbeddedCore(htmlText) {
  const startMarker = "// SPDX-License-Identifier: Apache-2.0\n// DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.\n//\n// Groovy, the core: a music studio whose song, mixer, instruments and panels are rows.";
  const endMarker = "if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', boot); else boot();\n})();";
  const start = htmlText.indexOf(startMarker);
  assert(start >= 0, 'loft.html must contain embedded core.js start marker');
  const end = htmlText.indexOf(endMarker, start);
  assert(end >= 0, 'loft.html must contain embedded core.js end marker');
  return htmlText.slice(start, end + endMarker.length);
}

const coreSource = fs.readFileSync(CORE_PATH, 'utf-8');
const htmlSource = fs.readFileSync(HTML_PATH, 'utf-8');
const embeddedCore = extractEmbeddedCore(htmlSource);
const SHIPPED_DATA = loadShippedFromHtml(htmlSource);

function makeFakeElement(tag) {
  const el = {
    tagName: String(tag || 'div').toUpperCase(),
    children: [],
    dataset: {},
    style: {setProperty() {}},
    attrs: {},
    textContent: '',
    classList: {add() {}, remove() {}, toggle() {}, contains() { return false; }},
    setAttribute(k, v) { el.attrs[k] = String(v); },
    getAttribute(k) { return k in el.attrs ? el.attrs[k] : null; },
    removeAttribute(k) { delete el.attrs[k]; },
    addEventListener() {},
    removeEventListener() {},
    appendChild(child) { el.children.push(child); return child; },
    removeChild(child) { const i = el.children.indexOf(child); if (i >= 0) el.children.splice(i, 1); return child; },
    get firstChild() { return el.children[0] || null; },
    querySelector() { return null; },
    querySelectorAll() { return []; },
    closest() { return null; },
    focus() {},
    click() {},
  };
  return el;
}

function bootLoft(sourceText, initialStorage) {
  const store = new Map(Object.entries(initialStorage || {}));
  const localStorage = {
    getItem(k) { return store.has(k) ? store.get(k) : null; },
    setItem(k, v) { store.set(k, String(v)); },
    removeItem(k) { store.delete(k); },
  };
  const body = makeFakeElement('body');
  const doc = {
    readyState: 'loading',
    body,
    documentElement: makeFakeElement('html'),
    createElement: tag => makeFakeElement(tag),
    createElementNS: (_ns, tag) => makeFakeElement(tag),
    createTextNode: txt => ({nodeType: 3, textContent: String(txt)}),
    querySelector: () => null,
    querySelectorAll: () => [],
    addEventListener() {},
  };
  const win = {
    FEEL: {volume: 0.5, sound: false, play() {}, setTheme() {}, audit() { return []; }},
    GROOVY_VOICES: {},
    LOFT_COLS: JSON.parse(JSON.stringify(SHIPPED_DATA.cols)),
    LOFT_ROWS: JSON.parse(JSON.stringify(SHIPPED_DATA.rows)),
    localStorage,
    document: doc,
    matchMedia: () => ({matches: false, addEventListener() {}}),
    addEventListener() {},
    requestAnimationFrame() { return 0; },
    cancelAnimationFrame() {},
    setTimeout,
    clearTimeout,
    URL: {createObjectURL() { return 'blob:fake'; }, revokeObjectURL() {}},
    Blob: function FakeBlob() {},
    Node: function FakeNode() {},
  };
  win.window = win;
  const ctx = vm.createContext(Object.assign(win, {console, Math, Date, JSON, Set, Map, Array, Object, String, Number, Boolean, RegExp, Error, TypeError, Float32Array, Int16Array, Uint8Array}));
  vm.runInContext(sourceText, ctx);
  // Core registers boot on DOMContentLoaded when readyState==='loading'; restore is triggered inside boot,
  // or we can trigger restore directly via a clean boot when readyState==='complete' — keep a lightweight
  // reload helper that runs restore() on the fresh LOFT with the persisted localStorage.
  return {LOFT: ctx.LOFT, store, ctx};
}

function bootLoftWithRestore(sourceText, initialStorage) {
  // Expose restore() by appending a single test-only hook inside the VM copy (never modifies source on disk).
  const hooked = sourceText.replace(
    'Object.assign(LOFT, {',
    'Object.assign(LOFT, {restore, '
  );
  const env = bootLoft(hooked, initialStorage);
  env.LOFT.restore();
  return env;
}

let pass = 0, fail = 0;
function check(name, fn) {
  try {
    fn();
    pass++;
    console.log('ok   ' + name);
  } catch (err) {
    fail++;
    console.log('FAIL ' + name + ': ' + (err && err.message ? err.message : err));
  }
}

// 1. Byte-for-byte sync between core.js and loft.html embedded script
check('core.js matches embedded script in loft.html byte-for-byte', () => {
  assert.strictEqual(embeddedCore.trim(), coreSource.trim());
});

for (const [label, src] of [['core.js', coreSource], ['loft.html', embeddedCore]]) {
  // 2. Claude on derpy's 5-step trace: mute, unmute, undo, undo, redo across all 47 clips
  check(`${label}: mute, unmute, undo, undo, redo leaves clip muted (all 47 clips)`, () => {
    const clipIds = SHIPPED_DATA.rows.clips.map(c => c.clip);
    assert.strictEqual(clipIds.length, 47);
    let broken = 0;
    for (const cid of clipIds) {
      const {LOFT} = bootLoft(src);
      const getMute = () => LOFT.R.clips.find(c => c.clip === cid).mute;
      assert.strictEqual(getMute(), '0');
      assert.strictEqual(LOFT.edit('Mute ' + cid, R => { R.clips.find(c => c.clip === cid).mute = '1'; }), true);
      assert.strictEqual(getMute(), '1');
      assert.strictEqual(LOFT.edit('Unmute ' + cid, R => { R.clips.find(c => c.clip === cid).mute = '0'; }), true);
      assert.strictEqual(getMute(), '0');
      // Group 0's saved after-row must stay immutable ('1'), never mutated to '0'.
      assert.strictEqual(LOFT.history.groups[0].ops[0].a.mute, '1', `${cid}: group 0 op.a was mutated in place`);
      LOFT.undo();
      assert.strictEqual(getMute(), '1', `${cid}: first undo should restore mute=1`);
      LOFT.undo();
      assert.strictEqual(getMute(), '0', `${cid}: second undo should restore mute=0`);
      LOFT.redo();
      if (getMute() !== '1') broken++;
      assert.strictEqual(getMute(), '1', `${cid}: redo of Mute left mute=${getMute()} instead of '1'`);
    }
    assert.strictEqual(broken, 0);
  });

  // 3. Codex on derpy's 376-session reload grid (47 clips x 8 sessions: toggle mute + change bars)
  check(`${label}: 376 mute/toggle/bars/reload sessions preserve exact mute and bars state after restore`, () => {
    const clipIds = SHIPPED_DATA.rows.clips.map(c => c.clip);
    let sessions = 0, mismatches = 0;
    for (let idx = 0; idx < clipIds.length; idx++) {
      const cid = clipIds[idx];
      const other = clipIds[(idx + 1) % clipIds.length];
      for (const secondTarget of [cid, other]) {
        for (const secondKind of ['toggle', 'bars']) {
          for (const undoCount of [1, 2]) {
            sessions++;
            const {LOFT, store} = bootLoft(src);
            const clipOf = (L, id) => L.R.clips.find(c => c.clip === id);
            const origBars = clipOf(LOFT, cid).bars;
            const targetOrigBars = clipOf(LOFT, secondTarget).bars;
            const nextBars = targetOrigBars === '4' ? '2' : '4';
            // Edit 1: mute cid
            assert.strictEqual(LOFT.edit('Mute ' + cid, R => { R.clips.find(c => c.clip === cid).mute = '1'; }), true);
            // Edit 2: toggle mute on secondTarget, or change valid bars on secondTarget
            if (secondKind === 'toggle') {
              assert.strictEqual(LOFT.edit('Toggle ' + secondTarget, R => {
                const r = R.clips.find(c => c.clip === secondTarget);
                r.mute = r.mute === '1' ? '0' : '1';
              }), true);
            } else {
              assert.strictEqual(LOFT.edit('Bars ' + secondTarget, R => {
                const r = R.clips.find(c => c.clip === secondTarget);
                r.bars = nextBars;
              }), true);
              assert.strictEqual(clipOf(LOFT, secondTarget).bars, nextBars);
            }
            for (let u = 0; u < undoCount; u++) LOFT.undo();
            const wantMute = undoCount === 1 ? '1' : '0';
            const wantBars = origBars;
            const wantTargetMute = secondTarget === cid ? wantMute : '0';
            const wantTargetBars = targetOrigBars;
            assert.strictEqual(clipOf(LOFT, cid).mute, wantMute);
            assert.strictEqual(clipOf(LOFT, cid).bars, wantBars);
            assert.strictEqual(clipOf(LOFT, secondTarget).mute, wantTargetMute);
            assert.strictEqual(clipOf(LOFT, secondTarget).bars, wantTargetBars);
            // Reload from persisted localStorage and restore
            const reloaded = bootLoftWithRestore(src, Object.fromEntries(store));
            const gotCid = clipOf(reloaded.LOFT, cid);
            const gotTarget = clipOf(reloaded.LOFT, secondTarget);
            if (gotCid.mute !== wantMute || gotCid.bars !== wantBars ||
                gotTarget.mute !== wantTargetMute || gotTarget.bars !== wantTargetBars) {
              mismatches++;
            }
            // Redo after reload must also restore mute='1' and origBars when head was 0 -> 1
            if (undoCount === 2) {
              reloaded.LOFT.redo();
              const redoneCid = clipOf(reloaded.LOFT, cid);
              const redoneTarget = clipOf(reloaded.LOFT, secondTarget);
              if (redoneCid.mute !== '1' || redoneCid.bars !== origBars ||
                  redoneTarget.bars !== targetOrigBars) {
                mismatches++;
              }
            }
          }
        }
      }
    }
    assert.strictEqual(sessions, 376);
    assert.strictEqual(mismatches, 0, `${mismatches} of ${sessions} sessions restored wrong mute/bars`);
  });

  // 4. Refused in-place edit / propose cannot mutate committed history (resurrected refused edit on redo)
  check(`${label}: refused edit after mute+undo cannot rewrite history or resurrect invalid bars on redo`, () => {
    const clipIds = SHIPPED_DATA.rows.clips.map(c => c.clip);
    for (const cid of clipIds) {
      const {LOFT} = bootLoft(src);
      const origBars = LOFT.R.clips.find(c => c.clip === cid).bars;
      assert.strictEqual(LOFT.edit('Mute ' + cid, R => { R.clips.find(c => c.clip === cid).mute = '1'; }), true);
      // Refused edit (invalid bars='0') mutates the live row in R before commit() rolls R back
      const refused = LOFT.edit('Bad bars', R => { R.clips.find(c => c.clip === cid).bars = '0'; });
      assert.strictEqual(refused, false);
      assert.strictEqual(LOFT.history.groups[0].ops[0].a.bars, origBars, `${cid}: refused edit mutated history op.a.bars`);
      LOFT.undo();
      LOFT.redo();
      const row = LOFT.R.clips.find(c => c.clip === cid);
      assert.strictEqual(row.mute, '1', `${cid}: redo lost mute`);
      assert.strictEqual(row.bars, origBars, `${cid}: redo resurrected refused bars=${row.bars}`);
      assert.strictEqual(LOFT.problems(LOFT.R).length, 0, `${cid}: redo left studio in invalid state`);
    }
  });

  // 5. LOFT.changing() returns cloned ops, never live R row aliases
  check(`${label}: LOFT.changing() returns cloned ops detached from live R`, () => {
    const {LOFT} = bootLoft(src);
    LOFT.begin();
    const liveRow = LOFT.R.clips.find(c => c.clip === 'c01');
    liveRow.mute = '1';
    const ops = LOFT.changing();
    assert.strictEqual(ops.length, 1);
    assert.strictEqual(ops[0].a.mute, '1');
    // Mutating returned op must not mutate live R, and mutating live R must not mutate returned op.
    ops[0].a.mute = '9';
    assert.strictEqual(liveRow.mute, '1', 'mutating LOFT.changing() op mutated live R');
    liveRow.mute = '0';
    assert.strictEqual(ops[0].a.mute, '9', 'mutating live R mutated previously returned LOFT.changing() op');
  });
}

console.log(`${pass} passed, ${fail} failed`);
process.exit(fail ? 1 : 0);
