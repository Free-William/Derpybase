// Groovy Row Studio — Pure CSV Store, Validation Gate, Edit Ledger, Snapshots & EAV Bridge
// Works in both Browser (window.GroovyStore) and Node.js (module.exports)
(function (root) {
  'use strict';

  function parseCSV(text) {
    const src = String(text || '').replace(/\r\n/g, '\n').replace(/\r/g, '\n');
    const rows = [];
    let row = [];
    let field = '';
    let inQuotes = false;
    for (let i = 0; i < src.length; i++) {
      const ch = src[i];
      if (inQuotes) {
        if (ch === '"') {
          if (src[i + 1] === '"') {
            field += '"';
            i++;
          } else {
            inQuotes = false;
          }
        } else {
          field += ch;
        }
      } else {
        if (ch === '"') {
          inQuotes = true;
        } else if (ch === ',') {
          row.push(field);
          field = '';
        } else if (ch === '\n') {
          row.push(field);
          if (row.some(c => c !== '')) rows.push(row);
          row = [];
          field = '';
        } else {
          field += ch;
        }
      }
    }
    if (field !== '' || row.length > 0) {
      row.push(field);
      if (row.some(c => c !== '')) rows.push(row);
    }
    if (!rows.length) return { headers: [], rows: [] };
    const headers = rows[0];
    const objs = [];
    for (let r = 1; r < rows.length; r++) {
      const obj = {};
      for (let c = 0; c < headers.length; c++) {
        obj[headers[c]] = rows[r][c] !== undefined ? rows[r][c] : '';
      }
      objs.push(obj);
    }
    return { headers, rows: objs };
  }

  function escapeCSVCell(val) {
    const s = val === null || val === undefined ? '' : String(val);
    if (/[",\n\r]/.test(s)) return '"' + s.replace(/"/g, '""') + '"';
    return s;
  }

  function serializeCSV(headers, rows) {
    const lines = [headers.map(escapeCSVCell).join(',')];
    for (const r of rows) {
      lines.push(headers.map(h => escapeCSVCell(r[h])).join(','));
    }
    return lines.join('\n') + '\n';
  }

  function deepClone(obj) {
    return JSON.parse(JSON.stringify(obj));
  }

  function detectRoutingCycle(routes) {
    const adj = new Map();
    for (const r of routes) {
      if (r.from_strip && r.to_strip) {
        if (!adj.has(r.from_strip)) adj.set(r.from_strip, []);
        adj.get(r.from_strip).push(r.to_strip);
      }
    }
    const color = new Map(); // 0=white,1=gray,2=black
    function dfs(u, path) {
      color.set(u, 1);
      for (const v of (adj.get(u) || [])) {
        const c = color.get(v) || 0;
        if (c === 1) return path.concat([v]);
        if (c === 0) {
          const cyc = dfs(v, path.concat([v]));
          if (cyc) return cyc;
        }
      }
      color.set(u, 2);
      return null;
    }
    for (const k of adj.keys()) {
      if ((color.get(k) || 0) === 0) {
        const cyc = dfs(k, [k]);
        if (cyc) return cyc;
      }
    }
    return null;
  }

  function validateTables(tables) {
    const errors = [];
    const rules = tables.rules || [];
    for (const rule of rules) {
      const tbl = rule.table;
      const col = rule.column;
      const chk = rule.check;
      const arg = rule.arg || '';
      const rows = tables[tbl] || [];
      if (chk === 'unique') {
        const seen = new Set();
        rows.forEach((r, idx) => {
          const v = r[col] || '';
          if (seen.has(v)) errors.push(`${rule.rule_id} ${tbl}:${idx + 2} dup ${col}=${v}`);
          seen.add(v);
        });
      } else if (chk === 'fk') {
        const [rt, rc] = arg.split('.');
        const valid = new Set((tables[rt] || []).map(x => x[rc] || ''));
        rows.forEach((r, idx) => {
          const v = r[col] || '';
          if (v && !valid.has(v)) errors.push(`${rule.rule_id} ${tbl}:${idx + 2} ${col}=${v} missing in ${arg}`);
        });
      } else if (chk === 'range') {
        const [lo, hi] = arg.split('..').map(Number);
        rows.forEach((r, idx) => {
          const v = Number(r[col]);
          if (!Number.isFinite(v) || v < lo || v > hi) {
            errors.push(`${rule.rule_id} ${tbl}:${idx + 2} ${col}=${r[col]} outside [${lo},${hi}]`);
          }
        });
      } else if (chk === 'acyclic') {
        const cyc = detectRoutingCycle(rows);
        if (cyc) errors.push(`${rule.rule_id} ${tbl} cycle ${cyc.join('->')}`);
      }
    }
    const songMap = {};
    for (const r of (tables.song || [])) songMap[r.param] = r.value;
    const bounds = { bpm: [40, 240], swing: [50, 75], humanize: [0, 1], master_volume: [0, 1.5] };
    for (const [k, [lo, hi]] of Object.entries(bounds)) {
      if (songMap[k] !== undefined) {
        const v = Number(songMap[k]);
        if (!Number.isFinite(v) || v < lo || v > hi) errors.push(`SONG ${k}=${songMap[k]} outside [${lo},${hi}]`);
      }
    }
    return errors;
  }

  function createStore(initial) {
    const baseHeaders = deepClone(initial.headers || {});
    const baseTables = deepClone(initial.tables || {});
    let headers = deepClone(baseHeaders);
    let tables = deepClone(baseTables);
    const edits = [];
    let editCursor = 0; // number of applied edits
    let listeners = [];
    let lens = { table: 'song', key: 'bpm', col: 'value', oldVal: '', newVal: '', note: 'Hover or turn any control to inspect its CSV row' };

    function emit(kind, detail) {
      for (const fn of listeners) {
        try { fn(kind, detail); } catch (e) { console.error(e); }
      }
    }

    function subscribe(fn) {
      listeners.push(fn);
      return () => { listeners = listeners.filter(x => x !== fn); };
    }

    function getSong(param, fallback) {
      const r = (tables.song || []).find(x => x.param === param);
      return r ? r.value : fallback;
    }

    function getSongNum(param, fallback) {
      const v = Number(getSong(param, fallback));
      return Number.isFinite(v) ? v : fallback;
    }

    function getParam(inst, param, fallback) {
      const r = (tables.params || []).find(x => x.instrument === inst && x.param === param);
      return r ? r.value : fallback;
    }

    function getInstParams(inst) {
      const out = {};
      for (const r of (tables.params || [])) {
        if (r.instrument === inst) out[r.param] = r.value;
      }
      return out;
    }

    function applyOp(op, reverse) {
      if (op.kind === 'batch') {
        const list = reverse ? op.ops.slice().reverse() : op.ops;
        for (const sub of list) applyOp(sub, reverse);
        return;
      }
      const tbl = tables[op.table];
      if (!tbl) return;
      if (op.kind === 'set') {
        const row = tbl.find(r => Object.entries(op.match).every(([k, v]) => String(r[k]) === String(v)));
        if (row) {
          row[op.col] = String(reverse ? op.oldVal : op.newVal);
        } else if (!reverse && op.createRow) {
          tbl.push(deepClone(op.createRow));
        }
      } else if (op.kind === 'add') {
        if (reverse) {
          const idx = tbl.findIndex(r => Object.entries(op.match).every(([k, v]) => String(r[k]) === String(v)));
          if (idx >= 0) tbl.splice(idx, 1);
        } else {
          tbl.push(deepClone(op.row));
        }
      } else if (op.kind === 'del') {
        if (reverse) {
          tbl.splice(Math.min(op.index, tbl.length), 0, deepClone(op.row));
        } else {
          const idx = tbl.findIndex(r => Object.entries(op.match).every(([k, v]) => String(r[k]) === String(v)));
          if (idx >= 0) tbl.splice(idx, 1);
        }
      }
    }

    function commit(op, label) {
      // Truncate redo tail
      if (editCursor < edits.length) edits.splice(editCursor);
      const entry = {
        seq: edits.length + 1,
        at: new Date().toISOString(),
        label: label || op.label || `${op.table}.${op.kind}`,
        op: deepClone(op),
      };
      // Validate candidate before committing (hold bad edits, never corrupt state!)
      const snap = deepClone(tables);
      applyOp(entry.op, false);
      const errs = validateTables(tables);
      if (errs.length) {
        tables = snap;
        setLens({ table: op.table || 'rules', key: 'HELD', col: 'validation', oldVal: '', newVal: errs[0], note: 'Edit refused by rules.csv: ' + errs[0] });
        emit('refused', { errors: errs, op });
        return { ok: false, errors: errs };
      }
      edits.push(entry);
      editCursor = edits.length;
      if (op.kind === 'set') {
        const keyStr = Object.values(op.match || {}).join(':');
        setLens({ table: op.table, key: keyStr, col: op.col, oldVal: op.oldVal, newVal: op.newVal, note: entry.label });
      } else {
        setLens({ table: op.table || 'batch', key: entry.label, col: op.kind, oldVal: '', newVal: 'committed', note: entry.label });
      }
      emit('change', entry);
      return { ok: true, entry };
    }

    function setCell(table, match, col, newVal, label) {
      const tbl = tables[table] || [];
      const row = tbl.find(r => Object.entries(match).every(([k, v]) => String(r[k]) === String(v)));
      const oldVal = row ? String(row[col]) : '';
      const nv = String(newVal);
      if (row && oldVal === nv) return { ok: true, noop: true };
      const createRow = row ? null : Object.assign({}, match, { [col]: nv });
      return commit({ kind: 'set', table, match, col, oldVal, newVal: nv, createRow }, label || `${table}.${col} = ${nv}`);
    }

    function addRow(table, row, keyCols, label) {
      const match = {};
      for (const k of keyCols) match[k] = row[k];
      return commit({ kind: 'add', table, match, row }, label || `Add ${table} row`);
    }

    function deleteRow(table, match, label) {
      const tbl = tables[table] || [];
      const idx = tbl.findIndex(r => Object.entries(match).every(([k, v]) => String(r[k]) === String(v)));
      if (idx < 0) return { ok: false, errors: ['Row not found'] };
      return commit({ kind: 'del', table, match, row: deepClone(tbl[idx]), index: idx }, label || `Delete ${table} row`);
    }

    function commitBatch(ops, label) {
      if (!ops.length) return { ok: true, noop: true };
      return commit({ kind: 'batch', table: 'batch', ops }, label);
    }

    function undo() {
      if (editCursor <= 0) return false;
      editCursor--;
      applyOp(edits[editCursor].op, true);
      emit('change', { undo: true, seq: edits[editCursor].seq });
      return true;
    }

    function redo() {
      if (editCursor >= edits.length) return false;
      applyOp(edits[editCursor].op, false);
      editCursor++;
      emit('change', { redo: true, seq: edits[editCursor - 1].seq });
      return true;
    }

    function resetToBase() {
      tables = deepClone(baseTables);
      headers = deepClone(baseHeaders);
      editCursor = 0;
      emit('change', { reset: true });
    }

    function replayFromEmpty(upToSeq) {
      tables = deepClone(baseTables);
      const limit = Math.min(upToSeq !== undefined ? upToSeq : edits.length, edits.length);
      for (let i = 0; i < limit; i++) {
        applyOp(edits[i].op, false);
      }
      editCursor = limit;
      emit('change', { replay: true, cursor: editCursor });
    }

    function setLens(info) {
      lens = Object.assign({}, lens, info);
      emit('lens', lens);
    }

    function getSnapshotDiff(snapId) {
      const rows = (tables.snapshots || []).filter(r => r.snapshot === snapId);
      return rows.map(r => {
        let cur = '';
        if (r.target_table === 'song') cur = getSong(r.target_key, '');
        else if (r.target_table === 'strips') {
          const s = (tables.strips || []).find(x => x.strip === r.target_key);
          cur = s ? s[r.param] : '';
        } else if (r.target_table === 'params') {
          cur = getParam(r.target_key, r.param, '');
        }
        return {
          table: r.target_table,
          key: r.target_key,
          param: r.param,
          current: String(cur),
          target: String(r.value),
          changed: String(cur) !== String(r.value),
          about: r.about,
        };
      });
    }

    function applySnapshot(snapId) {
      const rows = (tables.snapshots || []).filter(r => r.snapshot === snapId);
      if (!rows.length) return { ok: false, errors: ['Unknown snapshot ' + snapId] };
      const ops = [];
      for (const r of rows) {
        if (r.target_table === 'song') {
          const oldVal = getSong(r.target_key, '');
          if (String(oldVal) !== String(r.value)) {
            ops.push({ kind: 'set', table: 'song', match: { param: r.target_key }, col: 'value', oldVal: String(oldVal), newVal: String(r.value) });
          }
        } else if (r.target_table === 'strips') {
          const s = (tables.strips || []).find(x => x.strip === r.target_key);
          if (s && String(s[r.param]) !== String(r.value)) {
            ops.push({ kind: 'set', table: 'strips', match: { strip: r.target_key }, col: r.param, oldVal: String(s[r.param]), newVal: String(r.value) });
          }
        } else if (r.target_table === 'params') {
          const oldVal = getParam(r.target_key, r.param, '');
          if (String(oldVal) !== String(r.value)) {
            ops.push({ kind: 'set', table: 'params', match: { instrument: r.target_key, param: r.param }, col: 'value', oldVal: String(oldVal), newVal: String(r.value) });
          }
        }
      }
      return commitBatch(ops, `Apply snapshot: ${rows[0].label}`);
    }

    function exportAllCSV() {
      const out = {};
      for (const name of Object.keys(tables).sort()) {
        const hdrs = headers[name] || (tables[name][0] ? Object.keys(tables[name][0]) : []);
        out[name] = serializeCSV(hdrs, tables[name]);
      }
      return out;
    }

    function exportBundleText() {
      const all = exportAllCSV();
      const parts = [];
      for (const [name, csvText] of Object.entries(all)) {
        parts.push(`=== TABLE: ${name}.csv ===\n${csvText}`);
      }
      return parts.join('\n');
    }

    function importBundleText(bundleText) {
      const nextTables = deepClone(tables);
      const nextHeaders = deepClone(headers);
      const sections = String(bundleText || '').split(/^=== TABLE: ([a-zA-Z0-9_-]+)\.csv ===\n/m);
      let count = 0;
      for (let i = 1; i < sections.length; i += 2) {
        const name = sections[i];
        const body = sections[i + 1] || '';
        const parsed = parseCSV(body.trim());
        nextHeaders[name] = parsed.headers;
        nextTables[name] = parsed.rows;
        count++;
      }
      if (!count) return { ok: false, errors: ['No === TABLE: name.csv === sections found'] };
      const errs = validateTables(nextTables);
      if (errs.length) return { ok: false, errors: errs };
      headers = nextHeaders;
      tables = nextTables;
      emit('change', { imported: count });
      return { ok: true, count };
    }

    function importSingleCSV(tableName, csvText) {
      const parsed = parseCSV(csvText);
      const nextTables = deepClone(tables);
      const nextHeaders = deepClone(headers);
      nextHeaders[tableName] = parsed.headers;
      nextTables[tableName] = parsed.rows;
      const errs = validateTables(nextTables);
      if (errs.length) return { ok: false, errors: errs };
      headers = nextHeaders;
      tables = nextTables;
      emit('change', { importedTable: tableName });
      return { ok: true, rows: parsed.rows.length };
    }

    // Tall EAV objects.csv bridge (Bramble Fork 3 / Patch round-trip verification)
    function exportEAV() {
      const eavRows = [];
      for (const tblName of Object.keys(tables).sort()) {
        const hdrs = headers[tblName] || [];
        tables[tblName].forEach((row, idx) => {
          const eid = `${tblName}:${idx}`;
          for (const h of hdrs) {
            eavRows.push({ entity: eid, table: tblName, row_index: String(idx), attr: h, value: row[h] !== undefined ? String(row[h]) : '', origin: 'groovy-row-studio' });
          }
        });
      }
      return serializeCSV(['entity', 'table', 'row_index', 'attr', 'value', 'origin'], eavRows);
    }

    function importEAV(csvText) {
      const parsed = parseCSV(csvText);
      const byTable = {};
      const hdrMap = {};
      for (const r of parsed.rows) {
        const t = r.table;
        const idx = Number(r.row_index);
        if (!byTable[t]) byTable[t] = {};
        if (!hdrMap[t]) hdrMap[t] = [];
        if (!hdrMap[t].includes(r.attr)) hdrMap[t].push(r.attr);
        if (!byTable[t][idx]) byTable[t][idx] = {};
        byTable[t][idx][r.attr] = r.value;
      }
      const nextTables = {};
      const nextHeaders = {};
      for (const t of Object.keys(byTable).sort()) {
        nextHeaders[t] = hdrMap[t];
        const idxs = Object.keys(byTable[t]).map(Number).sort((a, b) => a - b);
        nextTables[t] = idxs.map(i => byTable[t][i]);
      }
      const errs = validateTables(nextTables);
      if (errs.length) return { ok: false, errors: errs };
      headers = nextHeaders;
      tables = nextTables;
      emit('change', { importedEAV: true });
      return { ok: true, tables: Object.keys(nextTables).length };
    }

    function exportEditsCSV() {
      const rows = edits.map((e, idx) => ({
        seq: String(e.seq),
        state: idx < editCursor ? 'applied' : 'redo',
        at: e.at,
        label: e.label,
        op_json: JSON.stringify(e.op),
      }));
      return serializeCSV(['seq', 'state', 'at', 'label', 'op_json'], rows);
    }

    function songTotalBars() {
      let maxBar = 1;
      for (const c of (tables.clips || [])) {
        const end = Number(c.start_bar) + Number(c.bars) - 1;
        if (Number.isFinite(end) && end > maxBar) maxBar = end;
      }
      return maxBar;
    }

    return {
      get tables() { return tables; },
      get headers() { return headers; },
      get edits() { return edits; },
      get editCursor() { return editCursor; },
      get lens() { return lens; },
      subscribe,
      getSong,
      getSongNum,
      getParam,
      getInstParams,
      setCell,
      addRow,
      deleteRow,
      commitBatch,
      undo,
      redo,
      resetToBase,
      replayFromEmpty,
      setLens,
      getSnapshotDiff,
      applySnapshot,
      validate: () => validateTables(tables),
      exportAllCSV,
      exportBundleText,
      importBundleText,
      importSingleCSV,
      exportEAV,
      importEAV,
      exportEditsCSV,
      songTotalBars,
    };
  }

  const api = {
    parseCSV,
    serializeCSV,
    detectRoutingCycle,
    validateTables,
    createStore,
  };

  if (typeof module !== 'undefined' && module.exports) module.exports = api;
  else root.GroovyStore = api;
})(typeof window !== 'undefined' ? window : globalThis);
