// SPDX-License-Identifier: Apache-2.0
// DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
// JavaScript half of survey.py: reads [[relpath, "js"|"html"], ...] on stdin, prints {findings, parsed, unparsed}.
// Uses acorn from the usual places (a local node_modules, NODE_PATH, /opt/node-tools); with none, it exits 2.
import fs from "node:fs";
import path from "node:path";
import { createRequire } from "node:module";

const req = createRequire(import.meta.url);
let acorn = null;
for (const p of ["acorn", "/opt/node-tools/node_modules/acorn", ...(process.env.NODE_PATH || "").split(path.delimiter).filter(Boolean).map((d) => path.join(d, "acorn"))]) {
  try { acorn = req(p); break; } catch (e) { /* next */ }
}
if (!acorn) { console.error("acorn not found"); process.exit(2); }

const [root, sJson] = process.argv.slice(2);
const S = JSON.parse(sJson);
const files = JSON.parse(fs.readFileSync(0, "utf8"));
const SQL = /^\s*(SELECT|WITH|INSERT|UPDATE|DELETE|CREATE|DROP|ALTER|PRAGMA)\b/i;
const SQLW = /\b(SELECT|FROM|WHERE|JOIN|GROUP BY|INSERT INTO|CREATE TABLE|CREATE VIEW|VALUES)\b/g;

const isScalar = (n) => (n.type === "Literal" && !n.regex) ||
  (n.type === "UnaryExpression" && n.operator === "-" && n.argument.type === "Literal") ||
  (n.type === "TemplateLiteral" && n.expressions.length === 0);
const keyName = (p) => p.key && (p.key.type === "Identifier" ? p.key.name : p.key.type === "Literal" ? String(p.key.value) : null);

function leaves(n) {
  if (!n) return [0, 0];
  if (n.type === "ObjectExpression") return n.properties.reduce((a, p) => {
    if (p.type !== "Property") return [a[0], a[1] + 1];
    const [x, y] = leaves(p.value); return [a[0] + x, a[1] + y];
  }, [0, 0]);
  if (n.type === "ArrayExpression") return n.elements.reduce((a, e) => { const [x, y] = leaves(e); return [a[0] + x, a[1] + y]; }, [0, 0]);
  return isScalar(n) ? [1, 1] : [0, 1];
}
function recKeys(n) {
  if (n && n.type === "ObjectExpression" && n.properties.every((p) => p.type === "Property" && keyName(p) !== null && !p.computed))
    return n.properties.map(keyName).sort().join("|");
  if (n && n.type === "ArrayExpression") return "#" + n.elements.length;
  return null;
}
const flatRec = (n) => n.type === "ObjectExpression" ? n.properties.every((p) => isScalar(p.value)) : n.elements.every((e) => e && isScalar(e));
function shape(n) {
  if (n.type === "ArrayExpression") {
    const el = n.elements.filter(Boolean);
    if (el.length && el.every(isScalar)) return ["list", el.length, ""];
    const ks = el.map(recKeys);
    if (el.length && ks.every(Boolean) && new Set(ks).size === 1) return [el.every(flatRec) ? "table" : "nested", el.length, ks[0]];
    if (el.length && ks.every(Boolean)) return ["nested", el.length, ""];
    return ["mixed", el.length, ""];
  }
  const ps = n.properties.filter((p) => p.type === "Property");
  const vs = ps.map((p) => p.value);
  if (vs.length && vs.every(isScalar)) return ["map", vs.length, ""];
  const ks = vs.map(recKeys);
  if (vs.length && ks.every(Boolean) && new Set(ks).size === 1) return [vs.every(flatRec) ? "keyed_table" : "nested", vs.length, ks[0]];
  if (vs.length && vs.every((v) => ["ObjectExpression", "ArrayExpression", "Literal"].includes(v.type))) return ["nested", vs.length, ""];
  return ["mixed", vs.length, ""];
}
function nameOf(parent) {
  if (!parent) return "expr";
  if (parent.type === "VariableDeclarator" && parent.id.type === "Identifier") return parent.id.name;
  if (parent.type === "AssignmentExpression") { const l = parent.left; return l.type === "MemberExpression" ? (l.property.name || "member") : (l.name || "target"); }
  if (parent.type === "Property") return keyName(parent) || "property";
  return parent.type.replace(/(Expression|Statement)$/, "").toLowerCase();
}

function scripts(src) {
  // [offsetLine, code] for each inline <script> block without src=; other lines blanked so lines stay true
  const out = []; const re = /<script\b([^>]*)>([\s\S]*?)<\/script>/gi; let m;
  while ((m = re.exec(src))) {
    if (/\bsrc\s*=/.test(m[1]) || /type\s*=\s*["']?(application\/json|text\/template|text\/csv)/i.test(m[1])) continue;
    const before = src.slice(0, m.index + m[0].indexOf(">") + 1);
    out.push([before.split("\n").length - 1, m[2]]);
  }
  return out;
}

const findings = []; let parsed = 0; const unparsed = [];
for (const [rel, kind] of files) {
  const src = fs.readFileSync(path.join(root, rel), "utf8");
  const blocks = kind === "html" ? scripts(src) : [[0, src]];
  for (const [off, code] of blocks) {
    let ast = null;
    for (const sourceType of ["module", "script"]) {
      try { ast = acorn.parse(code, { ecmaVersion: "latest", sourceType, locations: true, allowHashBang: true, allowReturnOutsideFunction: true }); break; } catch (e) { /* try next */ }
    }
    if (!ast) { unparsed.push(rel); continue; }
    parsed++;
    const taken = [];
    const inside = (a, b) => taken.some(([x, y]) => x <= a && b <= y);
    const visit = (n, parent) => {
      if (!n || typeof n.type !== "string") return;
      if ((n.type === "ObjectExpression" || n.type === "ArrayExpression") && !inside(n.start, n.end)) {
        const lines = n.loc.end.line - n.loc.start.line + 1;
        const [sh, entries, keys] = shape(n);
        if (lines >= S.min_lines && entries >= S.min_entries) {
          const [p, t] = leaves(n); const share = t ? p / t : 0;
          if (share >= S.min_leaf_share || sh === "mixed") {
            findings.push({ lang: "js", path: rel, line: n.loc.start.line + off, end: n.loc.end.line + off, lines, name: nameOf(parent),
              shape: share >= S.min_leaf_share ? sh : "mixed", entries, keys, leaf_share: Math.round(share * 100) / 100 });
            taken.push([n.start, n.end]); return;
          }
        }
      }
      const str = n.type === "Literal" && typeof n.value === "string" ? n.value
        : n.type === "TemplateLiteral" ? n.quasis.map((q) => q.value.cooked).join("?") : null;
      if (str && SQL.test(str) && (str.match(SQLW) || []).length >= 2) {
        const lines = n.loc.end.line - n.loc.start.line + 1;
        if (lines >= S.sql_min_lines) findings.push({ lang: "js", path: rel, line: n.loc.start.line + off, end: n.loc.end.line + off, lines, name: nameOf(parent), shape: "sql", entries: 1, keys: "", leaf_share: 1 });
      }
      for (const k of Object.keys(n)) {
        if (k === "loc") continue;
        const v = n[k];
        if (Array.isArray(v)) v.forEach((c) => c && typeof c.type === "string" && visit(c, n));
        else if (v && typeof v.type === "string") visit(v, n);
      }
    };
    visit(ast, null);
  }
}
process.stdout.write(JSON.stringify({ findings, parsed, unparsed }));
