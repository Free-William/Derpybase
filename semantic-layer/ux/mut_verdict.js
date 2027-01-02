// SPDX-License-Identifier: Apache-2.0
// DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
//
// One verdict for every mutation harness. A mutation is caught only when the suite reports a failed check: a non-zero
// exit AND at least one "FAIL ..." line. A crash (TypeError, page error, no checks run) or a timeout (status null) is
// not a witness, so it is reported separately and counts as not caught.
'use strict';
const verdict = r => {
  const out = String((r && r.stdout) || '');
  if (!r || r.status === null || (r.error && r.error.code === 'ETIMEDOUT')) return 'timeout';
  if (r.status !== 0 && /^FAIL /m.test(out)) return 'caught';
  if (r.status !== 0) return 'crash';
  return 'survived';
};
// the first FAIL line, or a crash's first error line, for the log
const why = r => {
  const out = String((r && r.stdout) || ''), err = String((r && r.stderr) || '');
  const f = out.match(/^FAIL [^\n]*/m);
  if (f) return f[0].slice(5, 115);
  const e = (out + '\n' + err).split('\n').find(l => /Error|ERROR|Timeout/.test(l));
  return (e || out.slice(-160) || err.slice(-160)).trim().slice(0, 115);
};
// The unmutated suite must pass cleanly before any mutant is judged, or a mutant's failure proves nothing: null when
// it did (exit 0, no FAIL line, no SKIP line), else why not (audit 3, Antigravity P1-15c).
const baseline = r => {
  const out = String((r && r.stdout) || '') + String((r && r.stderr) || '');
  if (!r || r.status === null || (r.error && r.error.code === 'ETIMEDOUT')) return 'the unmutated suite timed out';
  if (/^SKIP\b/m.test(out)) return 'the unmutated suite skipped (' + (out.match(/^SKIP[^\n]*/m)[0].slice(0, 100)) + '): a skip catches nothing';
  if (/^FAIL /m.test(out)) return 'the unmutated suite already fails: ' + why(r);
  if (r.status !== 0) return 'the unmutated suite exits ' + r.status + ': ' + why(r);
  return null;
};
// tally helper: t = tally(); t.add(name, r) -> verdict; t.line(label, total) -> summary; t.ok(total)
const tally = () => {
  const T = {caught: 0, survived: [], crash: [], timeout: []};
  T.add = (name, r) => { const v = verdict(r); if (v === 'caught') T.caught++; else T[v].push(name); return v; };
  T.line = (label, total) => `${T.caught}/${total} ${label} caught` + (T.survived.length ? `; survived: ${T.survived.join('; ')}` : '') +
    (T.crash.length ? `; not caught (crash, no FAIL line): ${T.crash.join('; ')}` : '') + (T.timeout.length ? `; not caught (timeout): ${T.timeout.join('; ')}` : '');
  T.ok = total => T.caught === total;
  return T;
};
module.exports = {verdict, why, tally, baseline};
