# SPDX-License-Identifier: Apache-2.0
# DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
"""Can the witness tests fail? Run `python3 mutations.py` to find out (spec 13.3: a check that can't fail is decoration).

Each mutation below is one deliberate break, written as an exact text replacement in derpybase_mini.py. For each,
the script copies the kernel and the witness tests into a fresh temporary folder, applies that one break, runs the
suite there, and counts the failed checks. The kernel in this folder is never changed. A mutation passes when the
suite fails; the script exits non-zero if any mutation survives, or if a replacement no longer matches the source
exactly once (the kernel changed and the list needs updating).

The first 28 breaks follow the README's mutation table, which the steward first applied by hand in the team's sandbox
on 2026-11-30; these are scripted reconstructions, so a count can differ from that first run. The next nine witness v0.3.2, and the last six D1 (durability).
"""
import os
import re
import shutil
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))

# (name, exact text in derpybase_mini.py, replacement)
MUTATIONS = [
    ("Skip the C3 approval gate",
     'if term["approval"] != "approved":', 'if False:'),
    ("Remove the admission rollback (C7)",
     'conn.execute("ROLLBACK TO unit")', 'pass'),
    ("Let in-batch conflicts through",
     'conflicted = {k for k, vals in by_key.items() if len(vals) > 1}', 'conflicted = set()'),
    ("Auto-approve every origin",
     'approved = origin in policy["auto_approve"]', 'approved = True'),
    ("Release holds on any retried outcome",
     'if out and out[0] in ("admitted", "corroborated"):', 'if out:'),
    ("Skip dictionary type validation",
     'if attr == "type" and value not in TYPES:', 'if False:'),
    ("Write the success receipt outside the unit",
     '_receipts(conn, run_id, steps + [commit])\n        conn.execute("RELEASE unit")',
     'conn.execute("RELEASE unit")\n        conn.execute("SAVEPOINT unit")\n        _receipts(conn, run_id, steps + [commit])\n'
     '        conn.execute("RELEASE unit")'),
    ("Remove the `approve()` rollback",
     'conn.execute("ROLLBACK TO approval")', 'pass'),
    ("Retry holds without a recorded decision",
     'if not dec:',
     'if not dec:   # mutated: invent a decision that covers every hold, recorded now\n'
     '        dec = ("holds:" + ",".join(str(r[0]) for r in conn.execute("SELECT hold_id FROM holds")), learned_at)\n'
     '    if False:'),
    ("Skip the C8 check",
     'if existing and existing["meaning"] and existing["meaning"] != value:', 'if False:'),
    ("Ignore interval and provenance when deciding what changed",
     'if old and (old[1], old[2], old[3], old[4]) == (value, vt, source, origin):', 'if old and old[1] == value:'),
    ("Ignore the batch input digest",
     'same = prior[0] == ihash', 'same = True'),
    ("`believed()` ignores the valid date",
     '    if valid_on:\n', '    if False:\n'),
    ("Don't carry re-held holds forward",
     'c.execute("UPDATE holds SET carried_to=? WHERE hold_id=?", (out[1], h))', 'pass'),
    ("Drop hold evidence on retry",
     '"origin": o, "valid_from": vf, "valid_to": vt} for', '"origin": "origin not recorded", "valid_from": None, "valid_to": None} for'),
    ("No corroboration (an agreeing source supersedes)",
     'if old and (old[5] == batch_id or restated) and (old[1], old[2]) == (value, vt):', 'if False:'),
    ("Retry ignores the decision's scope",
     'eligible = [h for h in held if _in_scope(scope, h[0], h[3])]', 'eligible = list(held)'),
    ("Retry ignores the decision's time",
     'held_at <= ? AND code IN', '? IS NOT NULL AND code IN'),
    ("Run releases and carries after the commit receipt",
     'result = admit(conn, new_batch_id, learned_at, policy, finalize=finalize)',
     'result = admit(conn, new_batch_id, learned_at, policy)\n    finalize(conn)'),
    ("Corroborate by a shared run label",
     'if old and (old[5] == batch_id or restated)', 'if old and (old[5] == batch_id or restated or old[7] == came_from)'),
    ("No authority order (input order decides)",
     'ordered = sorted(rows, key=_authority(policy))', 'ordered = list(rows)'),
    ("Policy listing order changes the digest",
     'sorted(policy["auto_approve"])', 'list(policy["auto_approve"])'),
    ("Corroboration drops its evidence",
     '"corroborated", old[0], value, source, origin)', '"corroborated", old[0], None, None, None)'),
    ("Allow restaging different content",
     'elif tuple(old) != rec[4:]:', 'elif False:'),
    ("Let an empty batch through",
     '    if not rows and not engine_holds:\n        _receipts(conn, run_id, steps)\n        raise',
     '    if False:\n        _receipts(conn, run_id, steps)\n        raise'),
    ("v0.3.1: commit step also lands in the refusal receipt",
     '_receipts(conn, run_id, steps + [commit])', 'steps.append(commit)\n        _receipts(conn, run_id, steps)'),
    ("v0.3.1: retry time not checked against its decision",
     'if learned_at < dec[1]:', 'if False:'),
    ("v0.3.1: an unchanged restatement doesn't count for corroboration",
     'same_unit = a[5] == batch_id or conn.execute(', 'same_unit = a[5] == batch_id or None and conn.execute('),
    ("v0.3.2: the calendar check is skipped",
     'datetime.date(int(parts[0]), int(parts[1]), int(parts[2]))', 'None'),
    ("v0.3.2: connect() ignores its path (memory only)",
     'conn = sqlite3.connect(path, isolation_level=None, timeout=BUSY_MS / 1000)',
     'conn = sqlite3.connect(":memory:", isolation_level=None, timeout=BUSY_MS / 1000)'),
    ("v0.3.2: a backdated write is let through",
     '    if at < latest:', '    if False:'),
    ("v0.3.2: the backdating check reads admissions only",
     '"SELECT MAX(t) FROM (SELECT MAX(learned_at) AS t FROM store UNION ALL SELECT MAX(superseded_at)"',
     '"SELECT MAX(t) FROM (SELECT NULL AS t FROM store UNION ALL SELECT NULL"'),
    ("v0.3.2: a malformed recorded time is let through",
     'if not isinstance(at, str) or not TIME_RE.fullmatch(at):', 'if False:'),
    ("v0.5: an impossible calendar time is let through",
     '    if not _real_time(at):\n', '    if False:\n'),
    ("v0.5: integers take any number of minus signs",
     'INT_RE = re.compile(r"-?[0-9]+", re.ASCII)', 'INT_RE = re.compile(r"-*[0-9]+", re.ASCII)'),
    ("v0.5: digits take any Unicode digit",
     'INT_RE = re.compile(r"-?[0-9]+", re.ASCII)', 'INT_RE = re.compile(r"-?\\d+")'),
    ("v0.5: a minus may follow the decimal point",
     'DEC_RE = re.compile(r"-?(?:[0-9]+(?:\\.[0-9]*)?|\\.[0-9]+)", re.ASCII)', 'DEC_RE = re.compile(r"-?(?:[0-9]+(?:\\.[0-9]*)?|\\.-?[0-9]+)", re.ASCII)'),
    ("v0.3.2: one store may mix time shapes",
     'if len(latest) != len(at):', 'if False:'),
    ("v0.3.2: valid intervals aren't checked",
     '            if problem:   # every data row', '            if False:   # every data row'),
    ("v0.3.2: dates accept non-ASCII digits",
     'DATE_RE = re.compile(r"\\d{4}-\\d{2}-\\d{2}", re.ASCII)', 'DATE_RE = re.compile(r"\\d{4}-\\d{2}-\\d{2}")'),
    ("v0.3.2: connect() accepts any SQLite file",
     'if version != 0 or conn.execute("SELECT 1 FROM sqlite_master").fetchone():', 'if False:'),
    ("D1: units take a deferred lock (writers collide)",
     '    conn.execute("BEGIN IMMEDIATE")\n    try:\n        yield', '    conn.execute("BEGIN")\n    try:\n        yield'),
    ("D1: no lock around an operation (the time check races its unit)",
     '    if conn.in_transaction:\n        yield\n        return\n', '    if True:\n        yield\n        return\n'),
    ("D1: a refused operation is rolled back whole (its receipt is lost)",
     '    except Exception:\n        if conn.in_transaction:\n            conn.execute("COMMIT")',
     '    except Exception:\n        if conn.in_transaction:\n            conn.execute("ROLLBACK")'),
    ("D1: a file store doesn't wait for the disk",
     'conn.execute("PRAGMA synchronous = FULL")', 'conn.execute("PRAGMA synchronous = OFF")'),
    ("D1: staging keeps the rows before a refusal",
     'conn.execute("ROLLBACK TO staging")', 'pass'),
    ("D1: a new store file is created without the lock",
     'conn.execute("BEGIN IMMEDIATE")   # several processes', 'conn.execute("BEGIN")   # several processes'),
    # blind review run 2 (2026-12-12)
    ("run 2.1: conflicts compare values only (valid_to ignored)",
     'add((r[4], r[8]))', 'add(r[4])'),
    ("run 2.2: a proposal archives the approved value",
     '        old = prop[-1] if prop else None\n', '        old = prop[-1] if prop else (appr[-1] if appr else None)\n'),
    ("run 2.2: approve() leaves the old approved value current",
     "\" AND superseded_at IS NULL AND IFNULL(valid_from,'')=IFNULL(?,'') AND stmt_id<>?\"",
     "\" AND superseded_at IS NULL AND IFNULL(valid_from,'')=IFNULL(?,'') AND stmt_id<>? AND 0\""),
    ("run 2.2: approved-only readers drop a key with a pending proposal",
     'rows = [r for r in rows if r[3] == "approved" or (r[0], r[1]) not in have]', 'pass'),
    ("run 2.3: believed() reads valid_to as exclusive",
     '(valid_to IS NULL OR valid_to >= ?)"', '(valid_to IS NULL OR valid_to > ?)"'),
    ("run 2.3: empty or reversed spans are stored",
     '    return vf is not None and vt is not None and vt < vf', '    return False'),
    ("run 2.3: a one-day span is held as empty",
     '    return vf is not None and vt is not None and vt < vf', '    return vf is not None and vt is not None and vt <= vf'),
    ("run 2.4: dictionary rows skip the interval check",
     "            if problem:   # dictionary rows", "            if False:   # dictionary rows"),
    ("run 2.5: a type change isn't checked against stored values",
     '                    if misfits:\n', '                    if False:\n'),
    ("run 2.8: engine holds are written outside the unit's savepoint",
     '        for h in engine_holds:\n            held += _hold(', '        for h in ():\n            held += _hold('),
    ("run 2.12: the name type accepts anything",
     '        return bool(NAME_RE.fullmatch(value))', '        return True'),
    ("hostile BEAST-DEC13-03: engine holds left out of the retry hash",
     '    if engine_holds:   # hostile hunt BEAST-DEC13-03', '    if False:   # hostile hunt BEAST-DEC13-03'),
    ("hostile GEMINI-HH-03: a conflict hold hides a wrong type",
     '            if value is not None and value.strip() != "" and not _type_ok(term["type"], value):',
     '            if False:'),
    ("hostile BEAST-DEC13-02: approving a type skips stored values",
     '                if misfits:   # hostile hunt BEAST-DEC13-02', '                if False:   # hostile hunt BEAST-DEC13-02'),
    ("hostile GEMINI-HH-05: a retry may stage into a used batch",
     '                    (new_batch_id, new_batch_id)).fetchone():', '                    (new_batch_id, new_batch_id)).fetchone() and False:'),
    ("hostile GEMINI-HH-04: reads compare times in the caller's shape",
     '    if latest and len(latest) != len(recorded_at):', '    if False:'),
    ("hostile GEMINI-HH-04: impossible read times are read as text",
     '    if not isinstance(recorded_at, str) or not TIME_RE.fullmatch(recorded_at) or not _real_time(recorded_at):',
     '    if not isinstance(recorded_at, str):'),
    ("hostile GEMINI-HH-04: impossible valid dates are read as text",
     '    if valid_on is not None and not _type_ok("date", valid_on):', '    if False:'),
    ("K10: approved history drops approved rows",
     'rows = [r for r in rows if r[3] == "approved"]', 'rows = [r for r in rows if r[3] != "approved"]'),
    ("hostile GEMINI-HH-01: the approved view at a past time keeps proposals",
     '    if require_approved:\n        have', '    if False:\n        have'),
]


# Second replacements for mutations that need two edits.
EXTRA = {"v0.3.2: the backdating check reads admissions only": [
    ('" FROM store UNION ALL SELECT MAX(decided_at) FROM decisions UNION ALL', '" FROM store UNION ALL SELECT NULL FROM decisions UNION ALL')],
    "Corroborate by a shared run label": [
    ('"SELECT stmt_id, value, valid_to, source, origin, admitted_in, approval FROM current"',
     '"SELECT stmt_id, value, valid_to, source, origin, admitted_in, approval, came_from FROM current"')]}


def run_suite(folder):
    env = {k: v for k, v in os.environ.items() if not k.startswith("PYTHON")}
    p = subprocess.run([sys.executable, "-E", "-s", "test_derpybase_mini.py"], cwd=folder, env=env,
                       capture_output=True, text=True, timeout=120)
    m = re.search(r"(\d+) tests, (\d+) checks, (\d+) failed", p.stdout)
    crashed = p.stdout.count(" crashed")
    if not m:   # the suite didn't finish (a syntax or import error): never counted as a kill
        return (0, 0, -1, crashed, p.returncode)
    return (int(m.group(1)), int(m.group(2)), int(m.group(3)), crashed, p.returncode)


def main():
    src = open(os.path.join(HERE, "derpybase_mini.py"), encoding="utf-8").read()
    problems, rows = [], []
    with tempfile.TemporaryDirectory() as tmp:
        for name in ("test_derpybase_mini.py", "durability.py", "derpybase_cli.py"):   # the suite runs all three
            shutil.copy(os.path.join(HERE, name), tmp)
        shutil.copytree(os.path.join(HERE, "examples"), os.path.join(tmp, "examples"))
        open(os.path.join(tmp, "derpybase_mini.py"), "w", encoding="utf-8").write(src)
        tests, checks, failed, _, code = run_suite(tmp)
        print("Unmutated: %d tests, %d checks, %d failed" % (tests, checks, failed))
        if failed != 0 or checks == 0 or code != 0:
            problems.append("the unmutated suite must pass")
        for name, old, new in MUTATIONS:
            mutated = src
            for o, n in [(old, new)] + EXTRA.get(name, []):
                if mutated.count(o) != 1:
                    problems.append("%s: its text matches %d times, not once" % (name, mutated.count(o)))
                    break
                mutated = mutated.replace(o, n)
            else:
                open(os.path.join(tmp, "derpybase_mini.py"), "w", encoding="utf-8").write(mutated)
                _, _, mfailed, crashed, code = run_suite(tmp)
                rows.append((name, mfailed, crashed))
                if mfailed < 0:
                    problems.append("%s: the suite didn't finish, so this isn't a kill" % name)
                elif mfailed == 0 or code == 0:
                    problems.append("%s: survived (no check failed, or the suite exited 0)" % name)
    print()
    print("| Mutation | Checks that failed |")
    print("|---|---|")
    for name, mfailed, crashed in rows:
        note = "" if not crashed else " (%d test%s crashed)" % (crashed, "" if crashed == 1 else "s")
        print("| %s | %s%s |" % (name, mfailed if mfailed >= 0 else "suite did not finish", note))
    print()
    print("%d mutations, %d killed, %d problems" % (len(MUTATIONS), sum(1 for r in rows if r[1] > 0), len(problems)))
    for p in problems:
        print("PROBLEM " + p)
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())
