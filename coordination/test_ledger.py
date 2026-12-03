# SPDX-License-Identifier: Apache-2.0
"""Tests for coordination/ledger.py. Standard library only.

  python coordination/test_ledger.py
"""
import csv
import multiprocessing as mp
import os
import random
import shutil
import subprocess
import sys
import tempfile
import time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import ledger as L   # noqa: E402

CHECKS = 0
FAILS = []


def check(cond, what):
    global CHECKS
    CHECKS += 1
    if not cond:
        FAILS.append(what)


def tmp_rows(extra=None):
    """A copy of the real rows, optionally with one more batch (dir name -> {file: text})."""
    d = tempfile.mkdtemp()
    shutil.copytree(L.ROWS, os.path.join(d, "rows"))
    for name, files in (extra or {}).items():
        os.makedirs(os.path.join(d, "rows", name))
        for fn, text in files.items():
            open(os.path.join(d, "rows", name, fn), "w").write(text)
    return os.path.join(d, "rows")


BATCH = "attr,value\nlearned_at,2026-12-03T09:00:00Z\nsource,test\n"


# ------------------------------------------------------------------------------------------------------- tests

def test_1_gate_refuses_and_holds():
    """An undeclared attribute refuses the batch; a code outside its domain is held, and a held row stops the build."""
    rows = tmp_rows({"99-bad": {"batch.csv": BATCH, "posts.csv": "id,series,number,colour\npost:x,habitat,1,red\n"}})
    try:
        L.load(L.read_batches(rows))
        check(False, "1a undeclared attribute was admitted")
    except L.Stop as e:
        check("colour" in str(e), "1a refusal names the attribute")
    rows = tmp_rows({"99-bad": {"batch.csv": BATCH, "posts.csv": "id,series,number\npost:x,smoke-signal,1\n"}})
    try:
        L.load(L.read_batches(rows))
        check(False, "1b unknown code was admitted")
    except L.Stop as e:
        check("held" in str(e), "1b an unknown code is held, not guessed")


def test_2_real_collisions_and_labels():
    """The real listing: 471, 476 and 477 were each used twice; labels follow server time, whatever the input order."""
    _, _, data = L.build()
    posts = list(data["posts"].values())
    col = L.collisions(posts)
    check(sorted(n for _, n in col) == [471, 476, 477], "2a the three real collisions are found")
    lab = L.labels(posts)
    by_label = {lab[p["id"]]: p for p in posts}
    check("476-2" in by_label and "RPT-09" in by_label["476-2"]["title"], "2b the later 476 is 476-2")
    check("477-2" in by_label and "T1c" in by_label["477-2"]["title"], "2c the later 477 is 477-2")
    check("471" in by_label and "measure the gate" in by_label["471"]["title"], "2d the earlier 471 keeps 471")
    random.seed(7)
    for _ in range(5):
        shuffled = posts[:]
        random.shuffle(shuffled)
        check(L.labels(shuffled) == lab, "2e labels don't depend on input order")
    check(not L.collisions([p for p in posts if p["series"] == "codex"]), "2f one writer, one series: no collisions")


def test_3_ties_and_next_number():
    """Equal server times fall to the file id; next number counts claims as well as posts."""
    a = {"id": "a", "series": "habitat", "number": "9", "created": "2026-12-03T00:00:00.000Z", "drive_id": "B"}
    b = {"id": "b", "series": "habitat", "number": "9", "created": "2026-12-03T00:00:00.000Z", "drive_id": "A"}
    check(L.labels([a, b]) == {"b": "9", "a": "9-2"}, "3a a tie on time goes to the smaller file id")
    check(L.winner([a, b], "habitat", 9)["drive_id"] == "A", "3b the same rule picks the claim winner")
    claims = [{"series": "habitat", "number": 12}]
    check(L.next_number([a, b], claims, "habitat") == 13, "3c a claimed number is never handed out again")
    check(L.next_number([a, b], claims, "codex") == 1, "3d series are separate")
    c = dict(a, id="c", series="codex", created="2026-12-02T00:00:00.000Z")
    check(L.labels([a, b, c])["c"] == "9" and L.labels([a, b, c])["b"] == "9", "3e the same number in two series is no collision")


def _naive(args):
    """The old convention: read the latest number, then post. A barrier makes every writer read before any posts."""
    path, writer, barrier = args
    bus = L.FolderBus(path)
    n = L.next_number([], [c for c in bus.list() if c["kind"] == "claim"], "habitat")
    barrier.wait()
    bus.create(L.SEP.join(["claim", "habitat", str(n), writer, writer + "x"]))
    return n


def _claimer(args):
    path, writer, k = args
    bus = L.FolderBus(path)
    got = []
    for _ in range(k):
        got.append(L.claim(bus, "habitat", writer, settle=0.15))
    return got


def test_4_race():
    """Eight writers at once. Read-then-post hands every one of them the same number; claim-then-verify gives each
    claim its own number, and every writer agrees afterwards on who holds what."""
    d = tempfile.mkdtemp()
    with mp.Manager() as m:
        barrier = m.Barrier(8)
        with mp.Pool(8) as pool:
            naive = pool.map(_naive, [(os.path.join(d, "naive"), "w%d" % i, barrier) for i in range(8)])
    check(len(set(naive)) == 1, "4a the old convention collides (all 8 writers took %s)" % sorted(set(naive)))
    path = os.path.join(d, "claims")
    L.FolderBus(path)
    with mp.Pool(8) as pool:
        got = pool.map(_claimer, [(path, "w%d" % i, 4) for i in range(8)])
    flat = [n for g in got for n in g]
    check(len(flat) == 32 and len(set(flat)) == 32, "4b 32 claims, 32 distinct numbers (got %d distinct)" % len(set(flat)))
    claims = [c for c in L.FolderBus(path).list() if c["kind"] == "claim"]
    for i, g in enumerate(got):
        for n in g:
            w = L.winner(claims, "habitat", n)
            check(w is not None and w["writer"] == "w%d" % i, "4c the listing agrees that w%d holds %d" % (i, n))


def test_5_leases():
    """The earliest live lease holds the desk; others queue; release and expiry pass it on; over-long or malformed
    leases are ignored. Nobody grants anything."""
    def lease(holder, created, until, nonce):
        return {"kind": "lease", "desk": "tableau", "holder": holder, "until": until, "nonce": nonce,
                "created": created, "drive_id": nonce}
    ls = [lease("beast", "2026-12-03T05:00:00.100Z", "2026-12-03T07:00Z", "n1"),
          lease("cloud", "2026-12-03T05:00:00.200Z", "2026-12-03T08:00Z", "n2"),
          lease("codex", "2026-12-03T05:10:00.000Z", "2026-12-03T06:00Z", "n3")]
    h, q = L.holder(ls, [], "tableau", "2026-12-03T05:30Z")
    check(h["holder"] == "beast" and [x["holder"] for x in q] == ["cloud", "codex"], "5a earliest holds, rest queue")
    rel = [{"kind": "release", "nonce": "n1", "created": "2026-12-03T05:40:00Z", "drive_id": "r1"}]
    check(L.holder(ls, rel, "tableau", "2026-12-03T05:39:59Z")[0]["holder"] == "beast", "5b held until the release")
    check(L.holder(ls, rel, "tableau", "2026-12-03T05:40:00Z")[0]["holder"] == "cloud", "5c a release passes it on")
    check(L.holder(ls, [], "tableau", "2026-12-03T07:00:30Z")[0]["holder"] == "cloud", "5d expiry passes it on")
    check(L.holder(ls, [], "tableau", "2026-12-03T04:59Z")[0] is None, "5e free before anyone asked")
    check(L.holder(ls, [], "powerbi", "2026-12-03T05:30Z")[0] is None, "5f desks are separate")
    long = lease("hog", "2026-12-03T04:00:00Z", "2026-12-03T23:00Z", "n0")
    check(L.holder([long] + ls, [], "tableau", "2026-12-03T05:30Z")[0]["holder"] == "beast",
          "5g a lease over %d hours is ignored" % L.MAX_LEASE_HOURS)
    bad = lease("typo", "2026-12-03T04:00:00Z", "tomorrow", "n9")
    check(L.holder([bad] + ls, [], "tableau", "2026-12-03T05:30Z")[0]["holder"] == "beast", "5h malformed is ignored")
    # the same, on a real folder bus, through the file names
    d = tempfile.mkdtemp()
    bus = L.FolderBus(d)
    bus.create("lease · tableau · beast · until 2099-01-01T03:00Z · aaa")
    time.sleep(0.01)
    bus.create("lease · tableau · cloud · until 2099-01-01T03:00Z · bbb")
    listed = bus.list()
    leases = [x for x in listed if x["kind"] == "lease"]
    check(len(leases) == 2 and all(x["created"] < "2099" for x in leases), "5i the folder bus parses leases")


def test_6_duty_rules():
    """The independence policy and check process, as rules: each break is caught."""
    _, probs, data = L.build()
    check(probs == [], "6a the proposal passes its own rules: %s" % probs)
    agents, duties = data["agents"], data["duties"]

    def with_change(did, **kw):
        ds = {k: dict(v) for k, v in duties.items()}
        ds[did].update(kw)
        return L.duty_problems(ds, agents)
    check(any("checks their own work" in p for p in with_change("duty:S-01", fresh="agent:cloud-a")),
          "6b the owner can't check their own work")
    check(any("share the owner's family" in p for p in with_change("duty:S-01", informed="agent:beast")),
          "6c two same-family checkers for a same-family owner are refused")
    check(any("doesn't need the sandbox" in p for p in with_change("duty:S-06", owner="agent:steward")),
          "6d the steward can't take work that runs elsewhere")
    check(any("needs a fresh checker" in p for p in with_change("duty:S-01", fresh="")), "6e a missing checker")
    check(any("same agent" in p for p in with_change("duty:S-01", fresh="agent:codex")), "6f fresh = informed")
    check(any("owns 4 open duties" in p for p in with_change("duty:S-13", owner="agent:steward",
                                                                       needs_sandbox="yes")), "6g owner load cap")
    check(any("checks 6 open" in p for p in with_change("duty:S-14", fresh="agent:beast")), "6h checker load cap")
    check(any("not a known agent" in p for p in with_change("duty:S-01", owner="agent:nobody")), "6i unknown owner")
    p = with_change("duty:S-13", owner="agent:steward", needs_sandbox="yes")
    check(not any("sandbox" in x for x in p), "6j sandbox-only work may stay with the steward")


def test_7_receipts():
    """A receipt that matches no source says so; the real set has eight matches and 451e."""
    _, _, data = L.build()
    text = L.render_receipts(data["receipts"])
    check("8 of 9 match a known source" in text, "7a eight of nine match")
    line = [l for l in text.splitlines() if l.startswith("| 451e")][0]
    check("no committed or project-file source" in line, "7b 451e is flagged")
    r = dict(next(iter(data["receipts"].values())))
    r["source_sha256"] = "0" * 64
    check("0 of 1 match" in L.render_receipts({"x": r}), "7c a changed byte is caught")


def test_8_views_current():
    """The committed views match the rows (python coordination/ledger.py --check exits 0)."""
    p = subprocess.run([sys.executable, os.path.join(HERE, "ledger.py"), "--check"], capture_output=True, text=True)
    check(p.returncode == 0, "8a --check: %s" % (p.stdout.strip() or p.stderr.strip()))
    views, _, _ = L.build()
    nums = views[L.VIEWS + "/numbers.md"]
    check("| habitat | 482 | 483 |" in nums, "8b next habitat number is 483 from the listing")
    check("| 18 | patient-journeys | PR 16 |" in nums and "| 15 | studio-campaign | PR 5 |" in nums,
          "8c doc numbers 15 and 18 show as reused")
    check("studio-the-whole-road" not in nums.split("### Doc numbers")[1].split("## Why")[0],
          "8d one doc on two stacked PRs isn't a collision")


def test_9_stale_detection():
    """A view that no longer matches its rows is reported; an edit by hand is called diverged, not overwritten."""
    d = tempfile.mkdtemp()
    root = os.path.join(d, "repo")
    shutil.copytree(os.path.join(HERE, ".."), root, ignore=shutil.ignore_patterns(".git", "*.gif", "*.png", "data",
                                                                                   "docs", "spec", "starters"))
    led = os.path.join(root, "coordination", "ledger.py")
    view = os.path.join(root, "coordination", "views", "receipts.md")
    open(view, "a").write("\nhand edit\n")
    p = subprocess.run([sys.executable, led, "--check"], capture_output=True, text=True)
    check(p.returncode == 1 and "diverged" in p.stdout, "9a a hand edit reads as diverged")
    p = subprocess.run([sys.executable, led], capture_output=True, text=True)
    check("refusing to overwrite" in p.stdout and open(view).read().endswith("hand edit\n"),
          "9b a diverged view is not overwritten")
    rcsv = os.path.join(root, "coordination", "rows", "02-doc-numbers-2026-12-03", "docs.csv")
    open(rcsv, "a").write("doc:22:next-thing:pr31,doc,22,next-thing,31\n")
    p = subprocess.run([sys.executable, led, "--check"], capture_output=True, text=True)
    check("STALE coordination/views/numbers.md" in p.stdout, "9c a new row makes its view stale")


def main():
    tests = [v for k, v in sorted(globals().items()) if k.startswith("test_")]
    for t in tests:
        before = len(FAILS)
        t()
        print("%-36s %s" % (t.__name__, "ok" if len(FAILS) == before else "FAIL"))
    print("\n%d tests, %d checks, %d failed" % (len(tests), CHECKS, len(FAILS)))
    for f in FAILS:
        print("  FAIL", f)
    return 1 if FAILS else 0


if __name__ == "__main__":
    sys.exit(main())
