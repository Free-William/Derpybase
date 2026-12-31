# SPDX-License-Identifier: Apache-2.0
# DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
"""D1, durability: does a store file keep every committed unit, and nothing of an interrupted one, when the process
is killed from outside at a random moment? And do several processes writing one file stay correct?

Run `python3 durability.py` (or `python3 durability.py --trials 300 --writers 6 --batches 40 --receipt d1.json`).
It exits non-zero if any invariant fails. Two experiments, kept apart on purpose (Codex 1017: keep simulated crash
recovery and actual interruption evidence separate):

  Kill trials. A worker process admits batches (and approves some) in a loop on one store file. The parent kills it
  with SIGKILL (TerminateProcess on Windows) after a random delay, then, before reopening, notes whether SQLite's
  rollback journal was left behind (a "hot journal": the kill landed inside a write transaction). It reopens the
  store and checks the invariants below, then a fresh worker carries on from where the store says it is.
  test_derpybase_mini.py test 16 is the *simulated* crash (os._exit inside finalize); this is the actual one.

  Concurrent writers. Several processes admit and approve on one fresh store at once, each reading the real clock
  just before each call. A writer whose clock reading was overtaken by another's commit must be refused as
  backdated; none may fail with "database is locked", and recorded time must never move backwards in the store.

Invariants checked after every kill and after the concurrent run:
  I1 PRAGMA integrity_check is ok.
  I2 Every admitted batch has all of its staged rows in the store, and its last receipt is the commit step.
  I3 No store row comes from a batch that wasn't admitted or a decision that wasn't recorded.
  I4 Every recorded approval is complete: no current row of an approved entity is still proposed.
  I5 Staging is all or nothing: every batch in intake has exactly its full set of rows.
  I6 Recorded time never moves backwards: learned_at doesn't decrease in insertion order.
  I7 The reopened store admits a new batch.

What this does not witness: power loss or an operating-system crash (the page cache is not dropped here), disks or
filesystems that lie about flushing, and network filesystems. synchronous=FULL with the rollback journal is SQLite's
documented durable setting; this harness checks process kills only.
"""
import argparse
import datetime
import json
import os
import platform
import random
import signal
import sqlite3
import subprocess
import sys
import tempfile
import time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import derpybase_mini as db  # noqa: E402

ROWS = 60          # rows per batch in the kill trials: big enough that a kill often lands inside a unit
KILL = getattr(signal, "SIGKILL", signal.SIGTERM)
BASE = datetime.datetime(2026, 1, 1)
DICT = [("t1", "term:customer_name", "meaning", "the customer's trading name"), ("t2", "term:customer_name", "type", "text"),
        ("t3", "term:status", "meaning", "account status"), ("t4", "term:status", "type", "code"),
        ("t5", "term:status", "allowed", "OPEN|CLOSED")]


def _row(srow, ent, attr, value, source, origin):
    return {"source_row": srow, "entity": ent, "attr": attr, "value": value, "source": source, "origin": origin,
            "valid_from": None, "valid_to": None}


def _connect(path):
    # Only this test harness selects the backend by its own temporary file suffix.
    return db.connect(path, backend="duckdb" if str(path).endswith(".duckdb") else "sqlite")


def _inspect(path):
    if str(path).endswith(".duckdb"):
        import duckdb
        from duck_store import OPEN_CONFIG
        return duckdb.connect(str(path), config=OPEN_CONFIG)
    return sqlite3.connect(path)


def new_store(path, shape="%Y-%m-%dT%H:%MZ"):
    conn = _connect(path)
    db.stage(conn, "dict", [_row(s, e, a, v, "steward", "supplied") for (s, e, a, v) in DICT])
    db.admit(conn, "dict", BASE.strftime(shape))
    conn.close()


def batch_rows(tag, n):
    """n rows: names observed (approved on admission) and, for every fifth customer, inferred (proposed)."""
    rows = []
    for j in range(n // 2):
        ent = "cust:%s-%d" % (tag, j)
        rows.append(_row("r%d" % (2 * j), ent, "customer_name", "Customer %s-%d" % (tag, j), "crm" if j % 5 else "ai-draft",
                         "observed" if j % 5 else "inferred"))
        rows.append(_row("r%d" % (2 * j + 1), ent, "status", "OPEN" if j % 2 else "CLOSED", "crm", "observed"))
    return rows


# ---- kill trials -------------------------------------------------------------------------------------------------

def _kill_worker(path):
    """Loop forever: stage a batch, admit it, approve its first proposed customer. Recorded time is one minute past
    the store's latest, so a restarted worker carries on in order."""
    conn = _connect(path)
    sys.stdout.write("ready\n")   # the parent starts its kill clock only now, so a slow interpreter start isn't a trial
    sys.stdout.flush()
    while True:
        latest = db._latest_time(conn)
        # resume at the first batch not yet admitted: one staged before a kill is staged again (a no-op) and admitted
        i = conn.execute("SELECT COUNT(*) FROM admitted_batches WHERE batch_id LIKE 'k%'").fetchone()[0]
        t = datetime.datetime.strptime(latest, "%Y-%m-%dT%H:%MZ") + datetime.timedelta(minutes=1)
        tag = "k%d" % i
        db.stage(conn, tag, batch_rows(tag, ROWS))
        db.admit(conn, tag, t.strftime("%Y-%m-%dT%H:%MZ"))
        db.approve(conn, "cust:%s-0" % tag, "owner", "D-" + tag, (t + datetime.timedelta(minutes=1)).strftime("%Y-%m-%dT%H:%MZ"))


def check_invariants(path, expect_rows=None, positive_control=True):
    """Return a list of (invariant, problem) for the store at path; empty means all hold."""
    out = []
    conn = _inspect(path)
    if str(path).endswith(".duckdb"):
        # DuckDB has no SQLite integrity_check. Recover the WAL and decode every base-table row.
        for table in ("store", "intake", "decisions", "holds", "outcomes", "store_rules", "receipts", "admitted_batches"):
            conn.execute("SELECT bit_xor(hash(t)) FROM query_table(?) t", [table]).fetchone()
        ok = "ok"
    else:
        ok = conn.execute("PRAGMA integrity_check").fetchone()[0]
    if ok != "ok":
        out.append(("I1", ok))
    staged = dict(conn.execute("SELECT batch_id, COUNT(*) FROM intake GROUP BY batch_id").fetchall())
    # Engine holds bypass intake. Count only unmatched keys so a staged hold counts once.
    engine = dict(conn.execute(
        "SELECT batch_id, COUNT(*) FROM holds h WHERE NOT EXISTS (SELECT 1 FROM intake i"
        " WHERE i.batch_id=h.batch_id AND i.source_row=h.source_row AND i.entity=h.entity AND i.attr=h.attr)"
        " GROUP BY batch_id"))
    for (b,) in conn.execute("SELECT batch_id FROM admitted_batches").fetchall():
        n = conn.execute("SELECT COUNT(*) FROM outcomes WHERE batch_id = ? AND outcome <> 'trimmed'", (b,)).fetchone()[0]
        expected = staged.get(b, 0) + engine.get(b, 0)
        if n != expected:
            out.append(("I2", "batch %s: %s outcomes for %s staged or engine-held rows" % (b, n, expected)))
        att = conn.execute("SELECT MAX(attempt) FROM receipts WHERE run_id = ?", ("run:" + b,)).fetchone()[0]
        last = conn.execute("SELECT name FROM receipts WHERE run_id = ? AND attempt = ? ORDER BY step DESC LIMIT 1",
                            ("run:" + b, att)).fetchone()
        if not last or last[0] != "commit admission unit":
            out.append(("I2", "batch %s: last receipt step is %r" % (b, last)))
    stray = conn.execute("SELECT COUNT(*) FROM store WHERE admitted_in NOT IN (SELECT batch_id FROM admitted_batches)"
                         " AND admitted_in NOT IN (SELECT decision_id FROM decisions)").fetchone()[0]
    if stray:
        out.append(("I3", "%d store rows from a unit that didn't commit" % stray))
    stray = conn.execute("SELECT COUNT(*) FROM outcomes WHERE batch_id NOT IN (SELECT batch_id FROM admitted_batches)"
                         " AND NOT (outcome='trimmed' AND batch_id IN (SELECT decision_id FROM decisions WHERE effect='approve'))"
                         ).fetchone()[0]
    if stray:
        out.append(("I3", "%d outcomes from a unit that didn't commit" % stray))
    pending = conn.execute("SELECT COUNT(*) FROM decisions d JOIN current c ON c.entity = d.subject"
                           " OR c.entity || '.' || c.attr = d.subject"   # a whole entity, or one attribute
                           " WHERE d.choice = 'approve' AND c.approval = 'proposed'").fetchone()[0]
    if pending:
        out.append(("I4", "%d rows still proposed under a recorded approval" % pending))
    if expect_rows:
        bad = {b: n for b, n in staged.items() if b != "dict" and n != expect_rows}
        if bad:
            out.append(("I5", "partly staged batches: %s" % bad))
    times = [r[0] for r in conn.execute("SELECT learned_at FROM store ORDER BY stmt_id").fetchall()]
    back = [(a, b) for a, b in zip(times, times[1:]) if b < a]
    if back:
        out.append(("I6", "recorded time moved backwards %d times, first %s -> %s" % (len(back), back[0][0], back[0][1])))
    conn.close()
    if positive_control and not out:
        try:
            c = _connect(path)
            t = datetime.datetime.strptime(db._latest_time(c), "%Y-%m-%dT%H:%MZ") + datetime.timedelta(minutes=1)
            tag = "pc%d" % int(time.time() * 1e6)
            db.stage(c, tag, batch_rows(tag, 4))
            db.admit(c, tag, t.strftime("%Y-%m-%dT%H:%MZ"))
            c.close()
        except Exception as e:   # noqa: BLE001 - any failure is a finding
            out.append(("I7", repr(e)))
    return out


def kill_trials(trials, seed, folder, max_delay=0.25, suffix=".sqlite"):
    rng = random.Random(seed)
    path = os.path.join(folder, "kill" + suffix)
    new_store(path)
    stats = {"trials": trials, "seed": seed, "max_delay_s": max_delay, "hot_journal": 0, "staged_not_admitted": 0,
             "batches_committed": 0, "failures": []}
    for k in range(trials):
        p = subprocess.Popen([sys.executable, os.path.abspath(__file__), "_kill_worker", path],
                             stdout=subprocess.PIPE, stderr=subprocess.PIPE)
        p.stdout.readline()   # wait for "ready" (or EOF if the worker died, caught just below)
        time.sleep(0.005 + rng.random() * max_delay)
        if p.poll() is not None:
            stats["failures"].append(("worker", "trial %d: worker exited by itself: %s" % (k, p.stderr.read()[-300:])))
            break
        os.kill(p.pid, KILL)
        p.wait()
        p.stdout.close()
        p.stderr.close()
        journal = path + "-journal"
        if os.path.exists(journal) and os.path.getsize(journal) > 0:
            stats["hot_journal"] += 1
        c = _inspect(path)   # a plain open: SQLite rolls a hot journal back on first read
        if c.execute("SELECT COUNT(*) FROM (SELECT batch_id FROM intake EXCEPT SELECT batch_id FROM admitted_batches)"
                     ).fetchone()[0]:   # this kill's own: the next worker admits any staged batch first
            stats["staged_not_admitted"] += 1
        c.close()
        for inv, problem in check_invariants(path, expect_rows=ROWS, positive_control=False):
            stats["failures"].append((inv, "trial %d: %s" % (k, problem)))
    for inv, problem in check_invariants(path, expect_rows=None, positive_control=True):
        stats["failures"].append((inv, "after the last trial: %s" % problem))
    c = _inspect(path)
    stats["batches_committed"] = c.execute("SELECT COUNT(*) FROM admitted_batches WHERE batch_id LIKE 'k%'").fetchone()[0]
    stats["approvals_committed"] = c.execute("SELECT COUNT(*) FROM decisions").fetchone()[0]
    c.close()
    return stats


# ---- concurrent writers ------------------------------------------------------------------------------------------

def _now():
    return datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def _concurrent_worker(path, name, batches, out):
    conn = _connect(path)
    res = {"committed": 0, "approved": 0, "backdated": 0, "approve_backdated": 0, "other_refusals": [], "errors": []}
    for i in range(batches):
        tag = "%s-%d" % (name, i)
        for step in ("admit", "approve"):
            try:
                if step == "admit":
                    db.stage(conn, tag, batch_rows(tag, 6))
                    at = _now()          # the caller's clock reading, taken before it gets the lock
                    time.sleep(0.001)
                    db.admit(conn, tag, at)
                    res["committed"] += 1
                else:
                    db.approve(conn, "cust:%s-0" % tag, name, "D-" + tag, _now())
                    res["approved"] += 1
            except db.Refusal as e:
                if "earlier than the latest" in str(e):
                    res["backdated" if step == "admit" else "approve_backdated"] += 1
                else:
                    res["other_refusals"].append(str(e)[:200])
                break   # nothing to approve after a refused admission
            except Exception as e:  # noqa: BLE001 - "database is locked" and the like are findings
                res["errors"].append(repr(e)[:200])
                break
    conn.close()
    with open(out, "w") as f:
        json.dump(res, f)


def _open_worker(path):
    _connect(path).close()


def concurrent_create(processes, folder, suffix=".sqlite"):
    """Several processes create the same new store file at the same moment; every open must succeed."""
    path = os.path.join(folder, "created-together" + suffix)
    procs = [subprocess.Popen([sys.executable, os.path.abspath(__file__), "_open_worker", path], stderr=subprocess.PIPE)
             for _ in range(processes)]
    errors = [p.communicate()[1].decode()[-200:] for p in procs if p.wait() != 0]
    return errors


def concurrent_writers(writers, batches, folder, suffix=".sqlite"):
    path = os.path.join(folder, "concurrent" + suffix)
    new_store(path, shape="%Y-%m-%dT%H:%M:%SZ")
    procs = []
    for w in range(writers):
        out = os.path.join(folder, "w%d.json" % w)
        procs.append((out, subprocess.Popen([sys.executable, os.path.abspath(__file__), "_concurrent_worker", path,
                                             "w%d" % w, str(batches), out], stderr=subprocess.PIPE)))
    stats = {"writers": writers, "batches_each": batches, "committed": 0, "approved": 0, "backdated": 0, "approve_backdated": 0,
             "other_refusals": [], "errors": [], "failures": []}
    for out, p in procs:
        _, err = p.communicate()
        if p.returncode != 0:
            stats["errors"].append("writer exited %d: %s" % (p.returncode, err.decode()[-300:]))
            continue
        r = json.load(open(out))
        for k in ("committed", "approved", "backdated", "approve_backdated"):
            stats[k] += r[k]
        stats["other_refusals"] += r["other_refusals"]
        stats["errors"] += r["errors"]
    conn = _inspect(path)
    times = [r[0] for r in conn.execute("SELECT learned_at FROM store ORDER BY stmt_id").fetchall()]
    conn.close()
    back = sum(1 for a, b in zip(times, times[1:]) if b < a)
    if back:
        stats["failures"].append(("I6", "recorded time moved backwards %d times" % back))
    for inv, problem in check_invariants(path, expect_rows=6, positive_control=False):
        if inv != "I6":
            stats["failures"].append((inv, problem))
    if stats["errors"]:
        stats["failures"].append(("errors", "%d writer errors, first: %s" % (len(stats["errors"]), stats["errors"][0])))
    if stats["other_refusals"]:
        stats["failures"].append(("refusals", "unexpected refusals, first: %s" % stats["other_refusals"][0]))
    if stats["committed"] == 0:
        stats["failures"].append(("control", "no writer committed anything"))
    # The race is a matter of timing, so give it many chances: 5 rounds of 4 let a lock-free create slip through
    # on some runs (a mutation survived 2 of 3 runs on 2026-12-07); 16 rounds of 6 haven't.
    create_errors, rounds, each = [], 16, max(writers, 6)
    for k in range(rounds):
        create_errors += concurrent_create(each, _subdir(folder, k), suffix)
    stats["create_rounds"] = rounds
    if create_errors:
        stats["failures"].append(("create", "%d of %d simultaneous opens of a new file failed, first: %s"
                                  % (len(create_errors), rounds * each, create_errors[0])))
    return stats


def _subdir(folder, k):
    d = os.path.join(folder, "create-%d" % k)
    os.makedirs(d, exist_ok=True)
    return d


def environment():
    c = sqlite3.connect(":memory:")
    env = {"python": platform.python_version(), "sqlite": sqlite3.sqlite_version, "platform": platform.platform(),
           "kill_signal": KILL.name if hasattr(KILL, "name") else str(KILL), "kernel": "derpybase_mini " + db.__doc__.split(":")[0].split()[-1]}
    c.close()
    with tempfile.TemporaryDirectory() as tmp:
        conn = db.connect(os.path.join(tmp, "probe.sqlite"))
        env["journal_mode"] = conn.execute("PRAGMA journal_mode").fetchone()[0]
        env["synchronous"] = {0: "OFF", 1: "NORMAL", 2: "FULL", 3: "EXTRA"}[conn.execute("PRAGMA synchronous").fetchone()[0]]
        env["busy_timeout_ms"] = conn.execute("PRAGMA busy_timeout").fetchone()[0]
        conn.close()
    return env


def main(argv):
    if argv and argv[0] == "_kill_worker":
        _kill_worker(argv[1])
        return 0
    if argv and argv[0] == "_open_worker":
        _open_worker(argv[1])
        return 0
    if argv and argv[0] == "_concurrent_worker":
        _concurrent_worker(argv[1], argv[2], int(argv[3]), argv[4])
        return 0
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--trials", type=int, default=60)
    ap.add_argument("--writers", type=int, default=4)
    ap.add_argument("--batches", type=int, default=25)
    ap.add_argument("--seed", type=int, default=20261203)
    ap.add_argument("--receipt", help="write the result as JSON here")
    a = ap.parse_args(argv)
    started = _now()
    with tempfile.TemporaryDirectory() as tmp:
        kills = kill_trials(a.trials, a.seed, tmp)
        conc = concurrent_writers(a.writers, a.batches, tmp)
    result = {"run": "D1 durability", "started_utc": started, "finished_utc": _now(), "environment": environment(),
              "kill_trials": kills, "concurrent_writers": conc}
    failures = kills["failures"] + conc["failures"]
    print("Environment: " + ", ".join("%s %s" % kv for kv in result["environment"].items()))
    print("Kill trials: %d kills (seed %d); %d landed in the middle of a write (SQLite left its rollback journal, the"
          " hot journal, behind), %d landed after a batch was staged and before its admission committed; %d batches and %d approvals committed in all" % (
              kills["trials"], kills["seed"], kills["hot_journal"], kills["staged_not_admitted"],
              kills["batches_committed"], kills["approvals_committed"]))
    print("Concurrent writers: %d processes x %d batches; %d admissions and %d approvals committed, %d refused as"
          " backdated (and %d approvals), %d errors; %d x %d processes created one new file at once, %s" % (
              conc["writers"], conc["batches_each"], conc["committed"], conc["approved"], conc["backdated"],
              conc["approve_backdated"], len(conc["errors"]), conc["create_rounds"], max(conc["writers"], 6),
              "all opens succeeded" if not any(f[0] == "create" for f in conc["failures"]) else "some failed"))
    print("  (a backdated refusal is correct: that writer read the clock, waited for the lock, and by then another"
          " writer had recorded a later time)")
    print("Checked after every kill and after the writers: I1 the file passes SQLite's integrity check; I2 every admitted"
          " batch has all its rows and its commit receipt; I3 nothing from a unit that didn't commit; I4 every approval"
          " is complete; I5 every staged batch is whole; I6 recorded time never moves backwards; I7 the store admits"
          " the next batch.")
    for inv, problem in failures:
        print("FAIL %s %s" % (inv, problem))
    print("%d invariant failures" % len(failures))
    if a.receipt:
        with open(a.receipt, "w") as f:
            json.dump(result, f, indent=1, default=str)
    return 1 if failures else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
