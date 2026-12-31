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
     'if out and out[0] in ("admitted", "corroborated", "overtaken", "unchanged"):', 'if out:'),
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
     'if settled and settled != value:', 'if False:'),
    ("Ignore interval and provenance when deciding what changed",
     'if old and (old[1], old[2], old[3], old[4]) == (value, vt, source, origin):', 'if old and old[1] == value:'),
    ("Ignore the batch input digest",
     'same = prior[0] == ihash', 'same = True'),
    ("`believed()` ignores the valid date",
     '    if valid_on:\n', '    if False:\n'),
    ("Don't carry re-held holds forward",
     'c.execute("UPDATE holds SET carried_to=? WHERE hold_id=?", (out[1], h[0]))', 'pass'),
    ("Drop hold evidence on retry",
     '"source": h[5], "origin": h[6], "valid_from": h[7], "valid_to": h[8]} for', '"source": h[5], "origin": "origin not recorded", "valid_from": None, "valid_to": None} for'),
    ("No corroboration (an agreeing source supersedes)",
     'if old and (old[5] == batch_id or restated) and (old[1], old[2]) == (value, vt):', 'if False:'),
    ("Retry ignores the decision's scope",
     'eligible = [h for h in held if _in_scope(scope, h[0], h[3], h[2])]', 'eligible = list(held)'),
    ("Retry ignores the decision's time",
     'held_at <= ? AND hold_id', '? IS NOT NULL AND hold_id'),
    ("Run releases and carries after the commit receipt",
     'result = admit(conn, new_batch_id, learned_at, policy, finalize=finalize, retry_of=retry_of)',
     'result = admit(conn, new_batch_id, learned_at, policy, retry_of=retry_of)\n        finalize(conn)'),
    ("Corroborate by a shared run label",
     'if old and (old[5] == batch_id or restated)', 'if old and (old[5] == batch_id or restated or old[7] == came_from)'),
    ("No authority order (input order decides)",
     'for r in sorted(rows, key=_authority(policy, seq)):', 'for r in list(rows):'),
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
     'conn = sqlite3.connect(path, isolation_level=None, timeout=BUSY_MS / 1000, factory=Store)',
     'conn = sqlite3.connect(":memory:", isolation_level=None, timeout=BUSY_MS / 1000, factory=Store)'),
    ("v0.3.2: a backdated write is let through",
     '    if at < latest:', '    if False:'),
    ("v0.3.2: the backdating check reads admissions only",
     'LATEST_TIME_SQL = ("SELECT MAX(t) FROM (SELECT MAX(learned_at) AS t FROM store UNION ALL SELECT MAX(superseded_at)"',
     'LATEST_TIME_SQL = ("SELECT MAX(t) FROM (SELECT NULL AS t FROM store UNION ALL SELECT NULL"'),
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
     '    except Exception:\n        if conn.in_transaction:\n            _commit(conn)',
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
     'have = {key(r) for r in rows if approval(r) == "approved"}', 'have = set()'),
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
     '        for h in engine_holds:\n            _check_input(h)', '        for h in ():\n            _check_input(h)'),
    ("run 2.12: the name type accepts anything",
     '        return bool(NAME_RE.fullmatch(value)) and "--" not in value', '        return True'),
    ("hostile BEAST-DEC13-03: engine holds left out of the retry hash",
     '    if engine_holds:   # hostile hunt BEAST-DEC13-03', '    if False:   # hostile hunt BEAST-DEC13-03'),
    ("hostile GEMINI-HH-03: a conflict hold hides a wrong type",
     '            if value is not None and value.strip() != "" and not _type_ok(term["type"], value):',
     '            if False:'),
    ("hostile BEAST-DEC13-02: approving a type skips stored values",
     '                if misfits:   # hostile hunt BEAST-DEC13-02', '                if False:   # hostile hunt BEAST-DEC13-02'),
    ("hostile GEMINI-HH-05: a retry may stage into a used batch",
     '(new_batch_id,) * 3).fetchone():', '(new_batch_id,) * 3).fetchone() and False:'),
    ("hostile GEMINI-HH-04: reads compare times in the caller's shape",
     '    if latest and len(latest) != len(recorded_at):', '    if False:'),
    ("hostile GEMINI-HH-04: impossible read times are read as text",
     '    if not isinstance(recorded_at, str) or not TIME_RE.fullmatch(recorded_at) or not _real_time(recorded_at):',
     '    if not isinstance(recorded_at, str):'),
    ("hostile GEMINI-HH-04: impossible valid dates are read as text",
     '    if valid_on is not None and not _type_ok("date", valid_on):', '    if False:'),
    ("hostile GEMINI-HH-01: the approved view at a past time keeps proposals",
     '    if require_approved:\n        rows = _approved_only(rows, lambda r: (r[0], r[1], r[5]), lambda r: r[3], " (as of',
     '    if False:\n        rows = _approved_only(rows, lambda r: (r[0], r[1], r[5]), lambda r: r[3], " (as of'),
    # v0.3.7: the cold read (2026-12-25), one or more breaks per fix
    ("cold 1: a proposed gate or describing attribute stands in for the term's value",
     '    if term_approved:   # a proposed domain', '    if False:   # a proposed domain'),
    ("cold 1: any proposal makes the whole term proposed",
     'term_approved = all(a in best and best[a][2] == "approved" for a in REQUIRED_TERM_ATTRS)',
     'term_approved = all(a in best and best[a][2] == "approved" for a in REQUIRED_TERM_ATTRS) and not proposed'),
    ("blind SEC-03: a person-approved store approves by origin anyway",
     'if getattr(conn, "approval", "origin") == "person":   # SEC-03', 'if False:   # SEC-03'),
    ("blind SEC-03: a person-approved store keeps the caller's policy",
     '        policy = STRICT_POLICY\n', '        pass\n'),
    ("blind SEC-03: a person-approved store reopens laxer",
     'if approval is not None and approval != kept:', 'if False:'),
    ("blind BUG-02: a later overlapping period leaves the older value whole",
     'if approved:   # ... and over overlapping periods', 'if False:   # ... and over overlapping periods'),
    ("blind BUG-02: approval leaves the older overlapping value whole",
     '_trim_overlaps(conn, cur.lastrowid, entity, a, value, None, vf, vt, at, decision_id, "approval", piece=piece)', 'None'),
    ("blind BUG-02: a source's later period trims another source's",
     'AND (? IS NULL OR source = ?)"', 'AND (? IS NULL OR ? IS NOT NULL)"'),
    ("blind BUG-02: a retried old word trims a newer value",
     'newer = [r for r in rows if after is not None and _word_pos(conn, r[0], r[4]) > after]', 'newer = []'),
    ("review v0.3.9: a retried word yields to the first newer value only",
     '        for r in newer:\n            pieces = _minus(', '        for r in newer[:1]:\n            pieces = _minus('),
    ("review v0.3.9: a trimmed piece takes a new place in write order",
     '    if src is not None:\n        return _word_pos', '    if False:\n        return _word_pos'),
    ("review v0.3.9: C6's same-start match sees a piece",
     'if _stated_start(conn, r[0], r[5]) == (vf or None)]', 'if True]'),
    ("review v0.3.9: a piece with the new word's start is left whole",
     'OR " + IS_PIECE + ")"', 'OR 0)"'),
    ("review v0.3.9: approval's same-start match sees a piece",
     '" AND NOT " + IS_PIECE.replace("current.", "store.")', '" AND NOT 0"'),
    ("review v0.3.9: the first calendar day has a day before it",
     '        if lo < clo:   # clo > FIRST_DAY', '        if lo <= clo:   # clo > FIRST_DAY'),
    ("review v0.3.9: a blank bound setting says something",
     'if (attr == "meaning" or attr in BOUND_TERM_ATTRS) and _says_nothing(value):', 'if attr in ("meaning", "blank_meaning") and _says_nothing(value):'),
    ("review v0.3.9: C8 at approval passes a blank value",
     '" AND value IS NOT ?", (entity, a, value)).fetchone()', '" AND value <> ?", (entity, a, value)).fetchone()'),
    ("review v0.3.9: an agreeing restatement is left beside the older row",
     '    newer = [r for r in rows if after', '    rows = [r for r in rows if r[1] != value]\n    newer = [r for r in rows if after'),
    ("C91: a newer overlap with another start never makes a proposal stale",
     "or ((r[3] or FIRST_DAY) <= (_vt or LAST_DAY)", "or (False"),
    ("review v0.3.9: a piece's word starts where the piece starts",
     "    while src is not None:\n        stmt_id, admitted_in = src,", "    while 0:\n        stmt_id, admitted_in = src,"),
    ("blind BUG-02: a split keeps no days after the newer period",
     '        if hi > chi:\n            out.append(', '        if False:\n            out.append('),
    ("blind BUG-09: only the meaning binds a key at the gate",
     'if attr in BOUND_TERM_ATTRS:   # C8', 'if attr == "meaning":   # C8'),
    ("blind BUG-09: only the meaning binds a key at approval",
     'a in BOUND_TERM_ATTRS:   # C8 holds at approval', 'a == "meaning":   # C8 holds at approval'),
    ("cold 2: an AI's draft meaning claims the key",
     'settled = existing and existing["approved"].get(attr)', 'settled = existing and existing[attr]'),
    ("cold 2: a second draft meaning replaces the first",
     'if not settled and draft and draft != value and origin not in policy["auto_approve"]:', 'if False:'),
    ("cold 3: retry_holds() ignores the decision's effect",
     '    if not DECISION_EFFECTS.get(dec[2]):', '    if False:'),
    ("cold 3: decide() takes any effect",
     '        if effect is not None and effect not in DECISION_EFFECTS:', '        if False:'),
    ("cold 4: no real-clock check",
     '        if _parse_time(at) > limit:', '        if False:'),
    ("cold 5: every read calls itself final",
     '    out.final = latest is not None and latest > recorded_at', '    out.final = True'),
    ("cold 5: a closed store takes a second write at the same time",
     'if writes_store and getattr(conn, "same_time", "open") == "closed" and', 'if False and'),
    ("cold 6: values() keys proposals without their period",
     'rows = _approved_only(rows, lambda r: (r[0], r[1], r[5]), lambda r: r[3], "", span=lambda r: (r[5], r[6]))',
     'rows = _approved_only(rows, lambda r: (r[0], r[1]), lambda r: r[3], "")'),
    ("cold 7: overlapping periods in one batch aren't a conflict",
     '        conflicted |= _overlaps(data_rows, seq)', '        pass'),
    ("cold 7: periods a day apart never overlap",
     '                if b_from != a_from and b_val != a_val:', '                if False:'),
    ("cold 8: the dictionary in force today gates every date",
     '            term = _term(conn, attr, on=day)', '            term = _term(conn, attr)'),
    ("cold 9: typed values are stripped again",
     '    s = value   # never stripped', '    s = value.strip()   # never stripped'),
    ("cold 9: names aren't checked",
     '            problem = (_name_problem("entity ID", r[2]) or _name_problem("attribute name", r[3])', '            problem = (None'),
    ("cold 9: a whitespace-only meaning is a meaning",
     '            if (attr == "meaning" or attr in BOUND_TERM_ATTRS) and _says_nothing(value):', '            if False:'),
    ("cold 10: no index on supersession times",
     'CREATE INDEX IF NOT EXISTS store_superseded ON store (superseded_at) WHERE superseded_at IS NOT NULL;', ''),
    ("cold 10: no index on batch times",
     'CREATE INDEX IF NOT EXISTS batches_learned ON admitted_batches (learned_at);', ''),
    # v0.3.8: review lenses R1 (2026-12-25), one or more breaks per fix
    ("lens 1: a retried hold replaces a word learned after it was held",
     '        if later:   # the held word is older', '        if False:   # the held word is older'),
    ("lens 2: a stale proposal is approved over a newer approved value",
     '            if newer:\n                raise Refusal(["the proposal for', '            if False:\n                raise Refusal(["the proposal for'),
    ("lens 3: approve() ignores what was reviewed",
     '        if reviewed is not None:\n            unseen', '        if False:\n            unseen'),
    ("lens 3: the decision row doesn't name what it approved",
     '"approved by %s: %s" % (decided_by, named)', '"approved by %s" % decided_by'),
    ("lens 4: a failed COMMIT leaves the transaction open",
     '        conn.execute("COMMIT")\n    except BaseException:\n        if conn.in_transaction:',
     '        conn.execute("COMMIT")\n    except BaseException:\n        if False:'),
    ("lens 5: dictionary sources may disagree in one batch",
     '            if len(vals) > 1:\n                disputed', '            if False:\n                disputed'),
    ("lens 7: new rows may be staged into an admitted batch",
     '        if old is None and admitted:', '        if False:'),
    # v0.3.7, after the cross-family review (Codex on two boxes, Antigravity), one or more breaks per finding
    ("review: approve() may give a key a second meaning (C8)",
     '                if other:   # cross-family review', '                if False:   # cross-family review'),
    ("review: a decision covers holds made after it in the same minute",
     '(SELECT IFNULL(MAX(hold_id), 0) FROM holds))', 'NULL)'),
    ("review: a read takes rows and finality in separate snapshots",
     '    if conn.in_transaction:   # the caller', '    if True:   # the caller'),
    ("review: the name inside a term: or edge: ID isn't checked",
     '                       or (r[2][:5] in ("term:", "edge:")', '                       or (False'),
    ("review: invisible characters make a meaning",
     'c.isspace() or unicodedata.category(c) in ("Cf", "Cc", "Zl", "Zp", "Zs")', 'c.isspace()'),
    ("review: a blank meaning may say nothing",
     'if (attr == "meaning" or attr in BOUND_TERM_ATTRS) and _says_nothing(value):', 'if attr == "meaning" and _says_nothing(value):'),
    ("review: a reopened store forgets its same-time rule",
     "        conn.same_time = conn.execute(\"SELECT value FROM store_rules WHERE name='same_time'\").fetchone()[0]",
     '        conn.same_time = same_time or SETTINGS["same_time_rule"]'),
    # v0.3.8, after the cross-family review (Codex on two boxes, Antigravity), one or more breaks per finding
    ("review: a stale proposal behind a newer approved value is approved anyway",
     "and _word_pos(conn, r[1], r[2]) > mine", "and False"),
    ("review: a hold's watermark is taken from minutes",
     "IFNULL(after_stmt, (SELECT", "IFNULL(NULL, (SELECT"),
    ("review: a carried hold takes the retry's time",
     '(h[10], h[11], h[12], out[1])', '(None, h[11], h[12], out[1])'),
    ("review: a retried proposal waits beside a newer approved value",
     '(r[6] == "approved" or (r is old and not approved))', '(r is old and not approved)'),
    ("review: holds from different batches meet as a conflict",
     "by_key.setdefault((r[2], r[3], r[7], seq(r[1])), set())", "by_key.setdefault((r[2], r[3], r[7], 0), set())"),
    ("review: holds from one batch lose their disagreement",
     "        order.setdefault(h[11], len(order) + 1)", "        order.setdefault(h[0], len(order) + 1)"),
    ("review: pending retries run before approved blockers",
     '(0, rank) if automatic or not rank else (1, -rank)', '(0, rank)'),
    ("review: statement IDs needn't match exactly",
     'for r in rows if r[0] not in want] + \\', 'for r in rows if False] + \\'),
    ("review: a dict may stand for several proposals of one attribute",
     '        if len(rs) > 1:\n            out.append', '        if False:\n            out.append'),
    ("review: a reviewed tuple compares the words only",
     '        if want != (v, vf, vt):', '        if want[0] != v:'),
    ("review: overlapping dictionary periods may disagree",
     "            for (ent, attr, vf, _sq) in _overlaps(same):", "            for (ent, attr, vf, _sq) in ():"),
    # v0.3.8, after the cross-family re-review
    ("re-review: a proposed attribute missing from reviewed= passes",
     '        if a not in reviewed:\n            out.append', '        if False:\n            out.append'),
    ("re-review: a reviewed attribute with nothing proposed passes",
     'for a in sorted(set(reviewed) - set(per_attr))]', 'for a in ()]'),
    ("re-review: one reviewed value covers any period",
     'else (want, None, None)   # one value', 'else (want, vf, vt)   # one value'),
    ("re-review: a retried row already stored keeps its hold open",
     '"overtaken", "unchanged"):', '"overtaken"):'),
    ("re-review: a carried hold forgets its first batch",
     '(h[10], h[11], h[12], out[1])', '(h[10], None, None, out[1])'),
    ("re-review: one side of a conflict may be retried alone",
     '            if others:\n                raise Refusal(["hold %d disagreed', '            if False:\n                raise Refusal(["hold %d disagreed'),
    ("re-review: a word a retry stored counts as new",
     'and _word_pos(conn, r[0], r[5]) > after]', 'and (r[0], 0) > after]'),
    ("re-review: a v0.3.7 store isn't upgraded",
     'if version in (1, 2, 3):', 'if version in (1, 2):'),
    # v0.3.8, after the second cross-family re-review
    ("re-review 2: an upgraded store's holds get no order",
     '            _backfill_hold_order(conn)', '            pass'),
    ("re-review 2: a carried hold in an upgraded store takes the retry's order",
     '        if hid in parent:   # carried', '        if False:   # carried'),
    ("fourth pass: an upgraded hold-only batch ignores a decision taken before it",
     '" WHERE seen_hold IS NULL OR seen_hold < ?))"', '" WHERE seen_hold IS NULL OR seen_hold < ? - 1e18))"'),
    ("fourth pass: a newer proposal overtakes a retried approved word",
     '(r[6] == "approved" or (r is old and not approved))', '(r[6] == "approved" or r is old)'),
    ("fourth pass: a retried approved word replaces a proposal written after it",
     'old = None   # a proposal written after', 'old = old   # a proposal written after'),
    ("fourth pass: approval's stale check compares statement IDs, not write order",
     'and _word_pos(conn, r[1], r[2]) > mine), None)', 'and r[1] > _sid), None)'),
    ("fourth pass: an upgraded hold's watermark ignores its own batch's first statement",
     'after = first - 1 if first is not None else', 'after = first - 1 if False else'),
    ("third pass: a hold-only batch's watermark ignores batch order in its minute",
     "learned_at < ? OR (learned_at = ? AND admitted_in IN", "learned_at <= ? OR (? IS NULL AND admitted_in IN"),
    ("re-review 2: a caller's row may pose as a retry's",
     '    if posing:   # second', '    if False:   # second'),
    ("re-review 2: a malformed reviewed entry crashes",
     '        if len(want) != 3:', '        if False:'),
    ("re-review 2: conflicts over separate periods block each other",
     'if o not in ids and (vf or "") <= (h[8] or "9999-12-31") and (h[7] or "") <= (vt or "9999-12-31")]', 'if o not in ids]'),
    ("lens NB60: a reversed data period isn't held",
     '            if _empty_span(vf, vt):   # after the term', '            if False:   # after the term'),
    ("lens NB61: a name may hold an SQL comment",
     'and "--" not in value   # spliced', 'and True   # spliced'),
    # Challenge C91 (Antigravity, 2026-12-27): seven breaks on kernel v0.3.9
    ("C91: approve() uses store_key order instead of write order",
     '        rows.sort(key=lambda r: _word_pos(conn, r[0], conn.execute(   # write order, never store_key valid_from order (C91)\n'
     '            "SELECT admitted_in FROM store WHERE stmt_id=?", (r[0],)).fetchone()[0]))',
     '        pass'),
    ("C91: dated type tightening skips misfits when a later date already has the target type",
     'if conn.execute("SELECT 1 FROM current WHERE entity=? AND attr=\'type\'", (ent,)).fetchone():',
     'if (_term(conn, ent[5:]) or {}).get("type") not in (None, value):'),
    ("C91: stale retried hold ignores a newer same-start cross-source piece",
     '        if not later:   # a newer same-start word cut into a piece stays newer (C91, mirrors approve()\'s _stated_start)',
     '        if False:   # a newer same-start word cut into a piece stays newer (C91, mirrors approve()\'s _stated_start)'),
    ("C91: admit() under approval='person' writes no receipt on policy refusal",
     '_receipts(conn, run_id, [("check approval policy",',
     'None and _receipts(conn, run_id, [("check approval policy",'),
    ("C91: retry_holds() stages rows before refusing an auto-approving policy",
     '    if getattr(conn, "approval", "origin") == "person" and policy and policy["auto_approve"]:',
     '    if False and getattr(conn, "approval", "origin") == "person" and policy and policy["auto_approve"]:'),
    ("C91: invalid origin isn't checked at the gate",
     '                       or (r[6] not in ORIGINS and "origin %r isn\'t one of %s" % (r[6], ORIGINS)))',
     '                       or False)'),
    ("C91: approved-only readers ignore a proposal extending past valid_to",
     '        if span is None:\n            return False',
     '        if True or span is None:\n            return False'),
    ("C91: approved-only spans group by entity+attr instead of key(r)",
     '                spans.setdefault(key(r), []).append(span(r))',
     '                spans.setdefault((r[0], r[1]), []).append(span(r))'),
    ("C91: approve() skips effective-day dictionary revalidation",
     '        for (_sid, a, value, _s, _o, vf, _vt, _l) in rows:   # recheck effective-day term before approving (C91)',
     '        for (_sid, a, value, _s, _o, vf, _vt, _l) in ():   # recheck effective-day term before approving (C91)'),
    ("C91: admit() type tightening checks start-in-period (BETWEEN) instead of overlap",
     '                                                         " AND IFNULL(valid_from, \'0001-01-01\') <= ?"\n'
     '                                                         " AND IFNULL(valid_to, \'9999-12-31\') >= ?"\n'
     '                                                         " AND NOT (entity GLOB \'term:*\' AND attr IN (%s)) AND NOT (entity GLOB \'edge:*\' AND attr IN (\'from\',\'kind\',\'to\',\'rule\'))"\n'
     '                                                         % ",".join("?" * len(SEED_TERM_ATTRS)),\n'
     '                                                         (ent[5:], hi, lo) + SEED_TERM_ATTRS)',
     '                                                         " AND IFNULL(valid_from, substr(learned_at, 1, 10)) BETWEEN ? AND ?"\n'
     '                                                         " AND NOT (entity GLOB \'term:*\' AND attr IN (%s)) AND NOT (entity GLOB \'edge:*\' AND attr IN (\'from\',\'kind\',\'to\',\'rule\'))"\n'
     '                                                         % ",".join("?" * len(SEED_TERM_ATTRS)),\n'
     '                                                         (ent[5:], lo, hi) + SEED_TERM_ATTRS)'),
    ("C91: approve() type tightening checks start-in-period (BETWEEN) instead of overlap",
     '                                                     " AND IFNULL(valid_from, \'0001-01-01\') <= ?"\n'
     '                                                     " AND IFNULL(valid_to, \'9999-12-31\') >= ?"\n'
     '                                                     " AND NOT (entity GLOB \'term:*\' AND attr IN (%s)) AND NOT (entity GLOB \'edge:*\' AND attr IN (\'from\',\'kind\',\'to\',\'rule\'))"\n'
     '                                                     % ",".join("?" * len(SEED_TERM_ATTRS)),\n'
     '                                                     (entity[5:], hi, lo) + SEED_TERM_ATTRS)',
     '                                                     " AND IFNULL(valid_from, substr(learned_at, 1, 10)) BETWEEN ? AND ?"\n'
     '                                                     " AND NOT (entity GLOB \'term:*\' AND attr IN (%s)) AND NOT (entity GLOB \'edge:*\' AND attr IN (\'from\',\'kind\',\'to\',\'rule\'))"\n'
     '                                                     % ",".join("?" * len(SEED_TERM_ATTRS)),\n'
     '                                                     (entity[5:], lo, hi) + SEED_TERM_ATTRS)'),
]

# v0.3.7: the kernel's rules kept as rows (kernel/rows/*.csv) get breaks of their own: one edit to one row, and the
# suite must fail, so a row is checked like code (data first, code last, never code alone).
ROW_MUTATIONS = [
    ("rows: the strict policy approves observed rows", "policies.csv", "\nstrict-v1,,", "\nstrict-v1,observed,"),
    ("rows: a unit no longer binds its key", "term-attrs.csv", "\nunit,describes,yes,", "\nunit,describes,,"),
    ("rows: owner becomes required", "term-attrs.csv", "\nowner,describes,", "\nowner,required,"),
    ("rows: a proposed domain counts", "term-attrs.csv", "\nallowed,gate,", "\nallowed,required,"),
    ("rows: 'keep' releases holds", "decision-effects.csv", "\nkeep,no,", "\nkeep,yes,"),
    ("rows: zero-width characters allowed in names", "name-checks.csv", "\ncategory Cf,", "\nnot a check Cf,"),
    ("rows: empty names allowed", "name-checks.csv", "\nnot empty,", "\nnot a check,"),
    ("rows: no real-clock limit to speak of", "settings.csv", "\nfuture_allowance_minutes,1440,", "\nfuture_allowance_minutes,5000000000,"),
    ("rows: stores default to closed times", "settings.csv", "\nsame_time_rule,open,", "\nsame_time_rule,closed,"),
]



# Second replacements for mutations that need two edits.
EXTRA = {
    "C91: stale retried hold ignores a newer same-start cross-source piece": [
        ('if _stated_start(conn, r[0], r[5]) == (vf or None)]',
         'if _piece_of(conn, r[0], r[5]) is None]')],
    # Disable the full-span fallback as well when testing the old tightening bugs.
    **{name: [('problem = _check_dictionary(conn, name)', 'problem = None')]
       for name, _, _ in MUTATIONS if name.startswith(("run 2.5:", "C91: dated type", "C91: admit() type"))},
    **{name: [('problem = _check_dictionary(conn, entity[5:])', 'problem = None')]
       for name, _, _ in MUTATIONS if name.startswith(("hostile BEAST-DEC13-02:", "C91: approve() type"))},
    # C91 adds a second line of defence to both cases. Recreate the original failures
    # by removing the fallback as well as the first check, leaving other retries alone.
    "review: a retried proposal waits beside a newer approved value": [
        ('        if not later:\n            for newer in conn.execute(',
         '        if approved and not later:\n            for newer in conn.execute(')],
    "C91: retry_holds() stages rows before refusing an auto-approving policy": [
        ('        conn.execute("DELETE FROM intake WHERE batch_id=?", (new_batch_id,))',
         '        pass')],
    "v0.3.2: the backdating check reads admissions only": [
    ('" FROM store WHERE superseded_at IS NOT NULL UNION ALL SELECT MAX(decided_at) FROM decisions"',
     '" FROM store WHERE superseded_at IS NOT NULL UNION ALL SELECT NULL FROM decisions"')],
    "Corroborate by a shared run label": [
    ('"SELECT stmt_id, value, valid_to, source, origin, admitted_in, approval FROM current"',
     '"SELECT stmt_id, value, valid_to, source, origin, admitted_in, approval, came_from FROM current"')],
    "C91: approved-only spans group by entity+attr instead of key(r)": [
    ('        for s in spans.get(key(r), ()):\n',
     '        for s in spans.get((r[0], r[1]), ()):\n')]}


def run_suite(folder):
    env = {k: v for k, v in os.environ.items() if not k.startswith("PYTHON")}
    p = subprocess.run([sys.executable, "-E", "-s", "-X", "utf8", "test_derpybase_mini.py"], cwd=folder, env=env,
                       capture_output=True, text=True, encoding="utf-8", timeout=120)   # -E drops PYTHONUTF8 (Windows)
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
        shutil.copytree(os.path.join(HERE, "rows"), os.path.join(tmp, "rows"))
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
        open(os.path.join(tmp, "derpybase_mini.py"), "w", encoding="utf-8").write(src)
        for name, fname, old, new in ROW_MUTATIONS:
            path = os.path.join(tmp, "rows", fname)
            original = open(os.path.join(HERE, "rows", fname), encoding="utf-8").read()
            if original.count(old) != 1:
                problems.append("%s: its text matches %d times, not once" % (name, original.count(old)))
                continue
            open(path, "w", encoding="utf-8").write(original.replace(old, new))
            _, _, mfailed, crashed, code = run_suite(tmp)
            open(path, "w", encoding="utf-8").write(original)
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
    print("%d mutations (%d in code, %d in rows), %d killed, %d problems" % (
        len(MUTATIONS) + len(ROW_MUTATIONS), len(MUTATIONS), len(ROW_MUTATIONS), sum(1 for r in rows if r[1] > 0), len(problems)))
    for p in problems:
        print("PROBLEM " + p)
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())
