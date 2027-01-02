// SPDX-License-Identifier: Apache-2.0
// DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
// The second reader of rows/gates.csv: the same decision as release.py decide(), from the same rows, so the gate
// logic never lives in one program alone (U6). test_release.py runs both on every case in rows/cases.csv.
"use strict";
const OPS = {"<=": (a, b) => a <= b, ">=": (a, b) => a >= b, "<": (a, b) => a < b, ">": (a, b) => a > b,
             "==": (a, b) => a === b, "!=": (a, b) => a !== b};
const NEED = /^\s*([a-z_]+)\s*(<=|>=|==|!=|<|>)\s*([a-z_]+|-?\d+(\.\d+)?)\s*$/;

function value(R, s, name) {
  if (/^-?\d+(\.\d+)?$/.test(name)) return Number(name);
  if (Object.prototype.hasOwnProperty.call(s, name)) return Number(s[name]);
  const p = R.policy.find(x => x.id === name);
  return p ? Number(p.value) : null;  // an unknown signal never passes a gate
}

function decide(R, step, s) {
  const gates = R.gates.filter(g => g.step === step);
  if (!gates.length) throw new Error("no gates for step " + step);
  const unmet = gates.filter(g => {
    const m = NEED.exec(g.need);
    if (!m) throw new Error("gate need not readable: " + g.need);
    const a = value(R, s, m[1]), b = value(R, s, m[3]);
    return !(a !== null && b !== null && OPS[m[2]](a, b));
  }).map(g => g.id);
  return {step, go: unmet.length === 0, unmet, verdict: unmet.length ? "hold:" + unmet.join("+") : "go"};
}

module.exports = {decide};
