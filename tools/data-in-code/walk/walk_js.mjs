// SPDX-License-Identifier: Apache-2.0
// DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
// JavaScript half of walk.py: reads {root, jobs:[{rel, off, kind, text?}], local:[names]} on stdin and prints
// {units: {rel: [unit]}, lines: {rel: [code lines]}, errors}. Units carry facts only; walk.py applies the rows.
// Uses acorn from a local node_modules, NODE_PATH or /opt/node-tools; with none, it exits 2.
import fs from "node:fs";
import path from "node:path";
import { createRequire } from "node:module";

const req = createRequire(import.meta.url);
let acorn = null;
for (const p of ["acorn", "/opt/node-tools/node_modules/acorn", ...(process.env.NODE_PATH || "").split(path.delimiter).filter(Boolean).map((d) => path.join(d, "acorn"))]) {
  try { acorn = req(p); break; } catch (e) { /* next */ }
}
if (!acorn) { console.error("acorn not found"); process.exit(2); }

const input = JSON.parse(fs.readFileSync(0, "utf8"));
const root = input.root;
const here = path.dirname(new URL(import.meta.url).pathname);
const readCsv = (p) => {
  const txt = fs.readFileSync(p, "utf8").replace(/\r/g, "");
  const out = []; let row = [], cell = "", q = false;
  for (let i = 0; i < txt.length; i++) {
    const ch = txt[i];
    if (q) { if (ch === '"' && txt[i + 1] === '"') { cell += '"'; i++; } else if (ch === '"') q = false; else cell += ch; }
    else if (ch === '"') q = true; else if (ch === ",") { row.push(cell); cell = ""; }
    else if (ch === "\n") { row.push(cell); out.push(row); row = []; cell = ""; } else cell += ch;
  }
  if (cell || row.length) { row.push(cell); out.push(row); }
  const [h, ...body] = out; return body.filter((r) => r.length > 1).map((r) => Object.fromEntries(h.map((k, i) => [k, r[i] ?? ""])));
};
const markers = {};
for (const r of readCsv(path.join(here, "rows", "markers.csv"))) if (r.lang === "js") (markers[r.match] ||= []).push([r.pattern, r.kind]);
const calls = Object.create(null);  // no prototype: a call named valueOf or toString must not find Object's own
for (const r of readCsv(path.join(here, "rows", "calls.csv"))) if (r.lang === "js" || r.lang === "any") calls[r.name] = r.word;
const local = new Set(input.local);
const SQL = /^\s*(SELECT|WITH|INSERT|UPDATE|DELETE|CREATE|DROP|ALTER|PRAGMA)\b/i;

function hostKind({ name, method, prop, readprop, stmt }) {
  if (name) {
    for (const [p, k] of markers.prefix || []) if (name === p || name.startsWith(p + ".")) return k;
    for (const [p, k] of markers.name || []) if (name === p) return k;
  }
  if (method) for (const [p, k] of markers.method || []) if (method === p) return k;
  if (prop) for (const [p, k] of markers.prop || []) if (prop === p) return k;
  if (readprop) for (const [p, k] of markers.readprop || []) if (readprop === p) return k;
  if (stmt) for (const [p, k] of markers.stmt || []) if (stmt === p) return k;
  return null;
}

const isScalar = (n) => n && ((n.type === "Literal" && !n.regex) || (n.type === "UnaryExpression" && n.operator === "-" && n.argument.type === "Literal") ||
  (n.type === "TemplateLiteral" && n.expressions.length === 0));
function leaves(n) {
  if (!n) return [0, 0];
  if (n.type === "ObjectExpression") return n.properties.reduce((a, p) => { if (p.type !== "Property") return [a[0], a[1] + 1]; const [x, y] = leaves(p.value); return [a[0] + x, a[1] + y]; }, [0, 0]);
  if (n.type === "ArrayExpression") return n.elements.reduce((a, e) => { const [x, y] = leaves(e); return [a[0] + x, a[1] + y]; }, [0, 0]);
  if (n.type === "CallExpression" && n.arguments.length && n.callee.type !== "MemberExpression") {
    // a row written as a call: N('native', 'drawn', ['rows'], {...}) is a row of plain values
    const [s, t] = n.arguments.reduce((a, e) => { const [x, y] = leaves(e); return [a[0] + x, a[1] + y]; }, [0, 0]);
    return s === t ? [s, t] : [0, Math.max(1, t)];
  }
  return isScalar(n) ? [1, 1] : [0, 1];
}
const isLiteral = (n) => { if (!n || (n.type !== "ObjectExpression" && n.type !== "ArrayExpression")) return false; const [s, t] = leaves(n); return s >= 3 && s / t >= 0.8; };
const dotted = (n) => {
  const parts = [];
  while (n && n.type === "MemberExpression" && !n.computed) { parts.push(n.property.name ?? n.property.value); n = n.object; }
  if (n && n.type === "Identifier") { parts.push(n.name); return [parts.reverse().join("."), true, n.name]; }
  if (n && n.type === "ThisExpression") { parts.push("this"); return [parts.reverse().join("."), true, "this"]; }
  return [parts.reverse().join("."), false, null];
};
const GLOBALS = new Set(["Math", "Object", "Array", "Number", "String", "JSON", "Date", "Promise", "Reflect", "Symbol", "Intl", "console", "document", "window", "navigator", "performance", "crypto", "localStorage", "sessionStorage", "location", "history", "URL", "Map", "Set", "WebAssembly", "process", "require", "fs", "path", "Buffer"]);

function walkFile(rel, text, off, units, lines, kindTag) {
  let ast;
  const opts = { ecmaVersion: "latest", locations: true, allowHashBang: true, allowReturnOutsideFunction: true, allowAwaitOutsideFunction: true, allowImportExportEverywhere: true };
  try { ast = acorn.parse(text, { ...opts, sourceType: "module" }); }
  catch (e) { try { ast = acorn.parse(text, { ...opts, sourceType: "script" }); } catch (e2) { return String(e2.message).slice(0, 80); } }
  // code lines: every line covered by a token (comments skipped)
  try {
    for (const t of acorn.tokenizer(text, { ...opts, sourceType: "module" })) {
      for (let i = t.loc.start.line; i <= t.loc.end.line; i++) lines.add(i + off);
    }
  } catch (e) {
    text.split("\n").forEach((l, i) => { const s = l.trim(); if (s && !s.startsWith("//")) lines.add(i + 1 + off); });
  }
  const L = (n) => n.loc.start.line + off, E = (n) => n.loc.end.line + off;
  const unit = (a, b, cons, extra = {}) => ({ a, b, cons: [...cons], calls: [], host: [], bucket: null, template: false, literal: false, ...extra });

  function block(body) { for (const st of body) stmt(st); }
  function child(st) { if (!st) return; if (st.type === "BlockStatement") block(st.body); else stmt(st); }
  function fnBody(fn, headerUnit) {
    if (fn.body.type === "BlockStatement") { block(fn.body.body); }
  }

  function stmt(st) {
    const T = st.type;
    if (T === "ImportDeclaration" || T === "ExportAllDeclaration" || (T === "ExportNamedDeclaration" && !st.declaration)) {
      units.push(unit(L(st), E(st), [], { bucket: "wiring" })); return;
    }
    if ((T === "ExportNamedDeclaration" || T === "ExportDefaultDeclaration") && st.declaration) {
      const d = st.declaration;
      if (d.type && /Statement|Declaration/.test(d.type)) return stmt(d);
      const u = unit(L(st), E(st), ["assign"]); units.push(u); exprs([d], u); if (isLiteral(d)) u.literal = true; return;
    }
    if (T === "ExpressionStatement" && st.directive) { units.push(unit(L(st), E(st), [], { bucket: "wiring" })); return; }
    if (T === "FunctionDeclaration") {
      const hb = Math.max(L(st), st.body.loc.start.line + off);
      const u = unit(L(st), hb, ["def"]); u.fnhead = [L(st), E(st)]; if (st.async) u.host.push(hostKind({ stmt: "asyncfn" }) || "io");
      units.push(u); exprs(st.params, u); fnBody(st); return;
    }
    if (T === "ClassDeclaration") {
      units.push(unit(L(st), Math.max(L(st), st.body.loc.start.line + off), [], { bucket: "wiring" }));
      for (const m of st.body.body) {
        if (m.type === "MethodDefinition" && m.value.body) {
          const u = unit(L(m), Math.max(L(m), m.value.body.loc.start.line + off), ["def"]); u.fnhead = [L(m), E(m)];
          if (m.value.async) u.host.push("io");
          units.push(u); block(m.value.body.body);
        } else if (m.type === "PropertyDefinition") { const u = unit(L(m), E(m), ["assign"]); units.push(u); exprs([m.value], u); if (isLiteral(m.value)) u.literal = true; }
        else if (m.type === "StaticBlock") block(m.body);
      }
      return;
    }
    if (T === "VariableDeclaration") {
      const u = unit(L(st), E(st), ["var"]);
      const inits = st.declarations.map((d) => d.init).filter(Boolean);
      if (inits.length && inits.every(isLiteral)) u.literal = true;
      units.push(u); exprs(inits, u); return;
    }
    if (T === "ExpressionStatement") {
      const u = unit(L(st), E(st), []);
      const ex = st.expression;
      if (ex.type === "AssignmentExpression" && isLiteral(ex.right)) u.literal = true;
      units.push(u); exprs([ex], u); return;
    }
    if (T === "IfStatement") {
      const arms = decisionChain(st);
      if (arms >= 3) { const u = unit(L(st), E(st), ["if"]); u.decision = arms; units.push(u); return; }
      const u = unit(L(st), E(st), ["if"]); units.push(u); exprs([st.test], u); child(st.consequent); child(st.alternate); return;
    }
    if (T === "SwitchStatement") {
      const dec = st.cases.length >= 3 && st.cases.every((c) => (!c.test || isScalar(c.test)) &&
        c.consequent.filter((x) => x.type !== "BreakStatement").length <= 1 &&
        c.consequent.every((x) => x.type === "BreakStatement" || (x.type === "ReturnStatement" && (isScalar(x.argument) || isLiteral(x.argument))) ||
          (x.type === "ExpressionStatement" && x.expression.type === "AssignmentExpression" && (isScalar(x.expression.right) || isLiteral(x.expression.right)))));
      const u = unit(L(st), E(st), ["switch"]);
      if (dec) { u.decision = st.cases.length; units.push(u); return; }
      units.push(u); exprs([st.discriminant, ...st.cases.map((c) => c.test).filter(Boolean)], u);
      for (const c of st.cases) block(c.consequent); return;
    }
    if (T === "ForStatement") { const u = unit(L(st), E(st), ["for-count"]); units.push(u); exprs([st.init, st.test, st.update].filter(Boolean), u); child(st.body); return; }
    if (T === "ForOfStatement" || T === "ForInStatement") { const u = unit(L(st), E(st), carries(st.body) ? ["for-each", "fold"] : ["for-each"]); if (st.await) u.host.push("io"); units.push(u); exprs([st.right], u); child(st.body); return; }
    if (T === "WhileStatement" || T === "DoWhileStatement") { const u = unit(L(st), E(st), ["while"]); units.push(u); exprs([st.test], u); child(st.body); return; }
    if (T === "TryStatement") {
      const u = unit(L(st), E(st), []); u.host.push(hostKind({ stmt: "try" }) || "io"); units.push(u);
      block(st.block.body); if (st.handler) block(st.handler.body.body); if (st.finalizer) block(st.finalizer.body); return;
    }
    if (T === "ReturnStatement") { const u = unit(L(st), E(st), ["return"]); units.push(u); if (st.argument) { exprs([st.argument], u); if (isLiteral(st.argument)) u.literal = true; } return; }
    if (T === "ThrowStatement") { const u = unit(L(st), E(st), ["raise"]); units.push(u); exprs([st.argument], u); return; }
    if (T === "BreakStatement") { units.push(unit(L(st), E(st), ["break"])); return; }
    if (T === "ContinueStatement") { units.push(unit(L(st), E(st), ["continue"])); return; }
    if (T === "BlockStatement") { block(st.body); return; }
    if (T === "LabeledStatement") { stmt(st.body); return; }
    if (T === "EmptyStatement") return;
    const u = unit(L(st), E(st), []); units.push(u);
  }

  function carries(body) {
    // a loop whose steps feed the next one (v = f(v) inside it) is a fold, not 'each' (fork walk-to-rows)
    const st = [body];
    while (st.length) {
      const n = st.pop();
      if (!n || typeof n.type !== "string") continue;
      if (n.type === "AssignmentExpression" && n.operator === "=" && n.left.type === "Identifier") {
        const id = n.left.name, q = [n.right];
        while (q.length) { const m = q.pop(); if (!m || typeof m.type !== "string") continue; if (m.type === "Identifier" && m.name === id) return true;
          for (const k of Object.keys(m)) { const v = m[k]; if (Array.isArray(v)) q.push(...v); else if (v && typeof v.type === "string") q.push(v); } }
      }
      if (/Function/.test(n.type)) continue;
      for (const k of Object.keys(n)) { const v = n[k]; if (Array.isArray(v)) st.push(...v); else if (v && typeof v.type === "string") st.push(v); }
    }
    return false;
  }

  function decisionChain(st) {
    let n = st, arms = 0;
    const constTest = (t) => t.type === "BinaryExpression" && ["===", "=="].includes(t.operator) && isScalar(t.right) && ["Identifier", "MemberExpression"].includes(t.left.type);
    const plain = (b) => { const s = b && (b.type === "BlockStatement" ? (b.body.length === 1 ? b.body[0] : null) : b); if (!s) return false;
      const v = s.type === "ReturnStatement" ? s.argument : (s.type === "ExpressionStatement" && s.expression.type === "AssignmentExpression" ? s.expression.right : null);
      return v && (isScalar(v) || isLiteral(v) || v.type === "Identifier"); };
    while (n && n.type === "IfStatement") {
      if (!(constTest(n.test) && plain(n.consequent))) return 0;
      arms++;
      if (n.alternate && n.alternate.type === "IfStatement") n = n.alternate;
      else if (!n.alternate || plain(n.alternate)) break; else return 0;
    }
    return arms;
  }

  // expressions: facts for this unit; a function body inside becomes its own units
  function exprs(list, u) {
    const stack = [...list];
    while (stack.length) {
      const n = stack.pop();
      if (!n || typeof n.type !== "string") continue;
      const T = n.type;
      if (T === "FunctionExpression" || T === "ArrowFunctionExpression") {
        u.cons.push("lambda");
        if (n.async) u.host.push("io");
        if (n.body.type === "BlockStatement") { units.push({ span: [L(n), E(n)] }); block(n.body.body); continue; }
        stack.push(n.body); continue;
      }
      if (T === "ClassExpression") { stmt({ ...n, type: "ClassDeclaration" }); continue; }
      if (T === "BinaryExpression") {
        const texty = n.operator === "+" && [n.left, n.right].some((x) => (x.type === "Literal" && typeof x.value === "string") || x.type === "TemplateLiteral");
        u.cons.push(texty ? "fstring" : "op:" + ({ "===": "==", "!==": "!=", in: "in", instanceof: "instanceof" }[n.operator] || n.operator));
      } else if (T === "LogicalExpression") u.cons.push("op:" + ({ "&&": "and", "||": "or", "??": "??" }[n.operator]));
      else if (T === "UnaryExpression") u.cons.push("op:" + ({ "!": "not", "-": "neg", "+": "pos" }[n.operator] || n.operator));
      else if (T === "UpdateExpression") u.cons.push(n.operator === "++" ? "op:+" : "op:-");
      else if (T === "ConditionalExpression") u.cons.push("ifexp");
      else if (T === "TemplateLiteral") {
        if (n.loc.end.line - n.loc.start.line >= 2 || SQL.test(n.quasis.map((q) => q.value.cooked).join(""))) u.template = true;
        if (n.expressions.length) u.cons.push("fstring");
      } else if (T === "TaggedTemplateExpression") { u.template = true; }
      else if (T === "Literal" && typeof n.value === "string" && SQL.test(n.value)) u.template = true;
      else if (T === "AwaitExpression") u.host.push("io");
      else if (T === "YieldExpression") u.cons.push("yield");
      else if (T === "ObjectExpression" || T === "ArrayExpression") { if ((n.properties || n.elements || []).length) u.cons.push("container"); }
      else if (T === "SpreadElement") u.cons.push("starred");
      else if (T === "AssignmentExpression") {
        if (n.operator !== "=") u.cons.push("op:" + n.operator.slice(0, -1));
        else u.cons.push("assign");
        if (n.left.type === "MemberExpression" && !n.left.computed) {
          const k = hostKind({ prop: n.left.property.name });
          if (k) u.host.push(k);
        }
      } else if (T === "MemberExpression" && !n._callee) {
        const [name, rooted, top] = dotted(n);
        let k = null;
        if (rooted && GLOBALS.has(top)) k = hostKind({ name });
        if (!k && !n.computed) k = hostKind({ readprop: n.property.name });
        if (k) u.host.push(k);
        else if (!n.computed && n.property.name === "length") u.cons.push("@count");
        else if (rooted && GLOBALS.has(top) && calls[name]) u.cons.push("@" + calls[name]);
        else u.cons.push(n.computed ? "index" : "attr");
      } else if (T === "CallExpression" || T === "NewExpression") {
        if (T === "NewExpression") u.cons.push("new");
        call(n, u, T === "NewExpression");
        if (n.callee.type === "MemberExpression") n.callee._callee = true;
      } else if (T === "SequenceExpression") u.cons.push("seq");
      else if (T === "ImportExpression") u.host.push("io");
      for (const key of Object.keys(n)) {
        if (key === "loc" || key === "start" || key === "end" || key === "_callee") continue;
        const v = n[key];
        if (Array.isArray(v)) for (const x of v) { if (x && typeof x.type === "string") stack.push(x); }
        else if (v && typeof v.type === "string") stack.push(v);
      }
    }
  }

  function call(n, u, isNew) {
    const c = n.callee;
    const [name, rooted, top] = dotted(c);
    u.calls.push(name || "?");
    if (c.type === "Identifier") {
      const k = hostKind({ name });
      if (k) { u.host.push(k); return; }
      if (calls[name] !== undefined) { const w = calls[name]; if (w === "host") u.host.push("io"); else u.cons.push("@" + w); return; }
      u.cons.push("call-local"); return;
    }
    if (c.type === "MemberExpression") {
      if (rooted && GLOBALS.has(top)) {
        const k = hostKind({ name });
        if (k) { u.host.push(k); return; }
        if (calls[name] !== undefined) { const w = calls[name]; if (w === "host") u.host.push("io"); else u.cons.push("@" + w); return; }
      }
      const m = c.computed ? null : (c.property.name ?? c.property.value);
      if (m) {
        const k = hostKind({ method: m });
        if (k) { u.host.push(k); return; }
        if (calls["." + m] !== undefined) { const w = calls["." + m]; if (w === "host") u.host.push("io"); else u.cons.push("@" + w); return; }
        if (local.has(m)) { u.cons.push("call-local"); return; }
        u.cons.push("@need:unmapped ." + m); return;
      }
      u.cons.push("call-local"); return;
    }
    u.cons.push("call-local");
  }

  block(ast.body);
  return null;
}

// first pass: local names (functions, methods, and variables holding functions) across every job
const parsed = [];
for (const job of input.jobs) {
  const text = job.text ?? fs.readFileSync(path.join(root, job.rel), "utf8");
  parsed.push([job, text]);
  try {
    const opts = { ecmaVersion: "latest", allowHashBang: true, allowReturnOutsideFunction: true, allowAwaitOutsideFunction: true, allowImportExportEverywhere: true };
    let a; try { a = acorn.parse(text, { ...opts, sourceType: "module" }); } catch (e) { a = acorn.parse(text, { ...opts, sourceType: "script" }); }
    const st = [a];
    while (st.length) {
      const n = st.pop();
      if (!n || typeof n.type !== "string") continue;
      if (n.type === "FunctionDeclaration" && n.id) local.add(n.id.name);
      if (n.type === "MethodDefinition" && n.key && n.key.name) local.add(n.key.name);
      if (n.type === "VariableDeclarator" && n.id.type === "Identifier" && n.init && /Function/.test(n.init.type)) local.add(n.id.name);
      if (n.type === "Property" && n.key && n.key.name && n.value && /Function/.test(n.value.type)) local.add(n.key.name);
      if (n.type === "AssignmentExpression" && n.left.type === "MemberExpression" && !n.left.computed && n.right && /Function/.test(n.right.type)) local.add(n.left.property.name);
      for (const k of Object.keys(n)) { const v = n[k]; if (Array.isArray(v)) st.push(...v); else if (v && typeof v.type === "string") st.push(v); }
    }
  } catch (e) { /* reported below */ }
}
const units = {}, lines = {}, errors = [];
for (const [job, text] of parsed) {
  const us = (units[job.rel] ||= []);
  const ls = new Set(lines[job.rel] || []);
  const err = walkFile(job.rel, text, job.off, us, ls, job.kind);
  if (err) errors.push([job.rel + (job.off ? "@" + (job.off + 1) : ""), err]);
  lines[job.rel] = [...ls];
}
process.stdout.write(JSON.stringify({ units, lines, errors }));
