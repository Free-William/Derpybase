#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
# DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
"""Stable releases beside ongoing testing. The process is rows (rows/*.csv): three channels (edge, candidate,
stable), the gates each step must pass, what may be backported, which stress jobs hit which channel. This file only
reads them; release.js reads the same gate rows and test_release.py checks the two agree on every case.

  release.py check                          rows hang together
  release.py decide --step promote --set soak_hours=50 ...   go, or hold with the unmet gates
  release.py gather [--ref SHA]             signals from GitHub and the ledgers (needs GITHUB_TOKEN for CI state)
  release.py status                         the open candidate and what it still needs
  release.py notes --version vYYYY.MM.N     release notes from the process log and merge titles since last stable
  release.py manifest                       the part versions this tree carries (rows/parts.csv)
  release.py cut --version vYYYY.MM.N       the git commands for a cut (printed; the release workflow runs them)
  release.py suite                          the workflows to run on a candidate or stable (rows/suite.csv)
"""
import argparse
import csv
import datetime as dt
import hashlib
import json
import os
import re
import subprocess
import sys
import urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
ROWS = os.path.join(HERE, "rows")
OPS = {"<=": lambda a, b: a <= b, ">=": lambda a, b: a >= b, "<": lambda a, b: a < b, ">": lambda a, b: a > b,
       "==": lambda a, b: a == b, "!=": lambda a, b: a != b}
VERSION_RE = re.compile(r"^v\d{4}\.(0[1-9]|1[0-2])\.\d+$")
NEED_RE = re.compile(r"^\s*([a-z_]+)\s*(<=|>=|==|!=|<|>)\s*([a-z_]+|-?\d+(\.\d+)?)\s*$")


def read(name):
    with open(os.path.join(ROWS, name), newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def rows():
    names = ["channels", "signals", "policy", "gates", "severities", "stress", "steps", "cases", "releases",
             "backports", "forks", "parts", "suite"]
    return {n: read(n + ".csv") for n in names}


def value(R, signals, name):
    """A signal the caller gave, else a policy row, else None: an unknown signal never passes a gate."""
    if re.match(r"^-?\d+(\.\d+)?$", name):
        return float(name)
    if name in signals:
        return float(signals[name])
    for p in R["policy"]:
        if p["id"] == name:
            return float(p["value"])
    return None


def holds(R, need, signals):
    m = NEED_RE.match(need)
    if not m:
        raise ValueError("gate need not readable: %r" % need)
    a, b = value(R, signals, m.group(1)), value(R, signals, m.group(3))
    return a is not None and b is not None and OPS[m.group(2)](a, b)


def decide(R, step, signals):
    gates = [g for g in R["gates"] if g["step"] == step]
    if not gates:
        raise ValueError("no gates for step %r" % step)
    unmet = [g["id"] for g in gates if not holds(R, g["need"], signals)]
    return {"step": step, "go": not unmet, "unmet": unmet,
            "verdict": "go" if not unmet else "hold:" + "+".join(unmet)}


def check(R):
    bad = []
    sig = {s["id"] for s in R["signals"]}
    pol = {p["id"] for p in R["policy"]}
    steps = {s["step"] for s in R["steps"]}
    chans = {c["id"] for c in R["channels"]}
    for g in R["gates"]:
        m = NEED_RE.match(g["need"])
        if not m:
            bad.append("%s: need not readable" % g["id"])
            continue
        for side in (m.group(1), m.group(3)):
            if not re.match(r"^-?\d", side) and side not in sig | pol:
                bad.append("%s: %s is neither a signal nor a policy row" % (g["id"], side))
        if g["step"] not in steps | {"drop"}:
            bad.append("%s: step %s has no row in steps.csv" % (g["id"], g["step"]))
        if len(g["why"].split()) < 6:
            bad.append("%s: why under six words (P36)" % g["id"])
    for s in R["stress"]:
        for c in [x.strip() for x in s["runs_on"].split(",")]:
            if c not in chans:
                bad.append("%s: runs on unknown channel %s" % (s["id"], c))
    for c in R["cases"]:
        if c["step"] not in {g["step"] for g in R["gates"]}:
            bad.append("%s: step %s has no gates" % (c["id"], c["step"]))
    for r in R["releases"]:
        base = r["version"].split("-rc.")[0]
        if not VERSION_RE.match(base):
            bad.append("release %s: not vYYYY.MM.N" % r["version"])
        if r["channel"] not in chans:
            bad.append("release %s: unknown channel %s" % (r["version"], r["channel"]))
    sev = {s["id"] for s in R["severities"]}
    for b in R["backports"]:
        if b["severity"] not in sev:
            bad.append("backport %s: unknown severity %s" % (b["id"], b["severity"]))
    wf_dir = os.path.join(ROOT, ".github", "workflows")
    files = {f.rsplit(".", 1)[0] for f in os.listdir(wf_dir) if f.endswith(".yml")} if os.path.isdir(wf_dir) else set()
    rows_ = {r["workflow"] for r in R["suite"]}
    for w in sorted(files - rows_):
        bad.append("workflow %s.yml has no row in suite.csv: say whether a release runs it" % w)
    for w in sorted(rows_ - files):
        bad.append("suite.csv names %s.yml, which doesn't exist" % w)
    for r in R["suite"]:
        if r["dispatch"] == "1" and r["role"] != "check":
            bad.append("suite %s: only role check is dispatched on a release" % r["workflow"])
    for s in R["signals"]:
        if len(s["why"].split()) < 6:
            bad.append("signal %s: why under six words (P36)" % s["id"])
    return bad


def git(*args):
    return subprocess.run(["git", "-C", ROOT] + list(args), capture_output=True, text=True).stdout.strip()


def last_stable(R):
    done = [r for r in R["releases"] if r["channel"] == "stable" and r["status"] == "released"]
    return done[-1] if done else None


def open_candidate(R):
    c = [r for r in R["releases"] if r["channel"] == "candidate" and r["status"] == "soaking"]
    return c[-1] if c else None


def hours_since(stamp, now=None):
    t = dt.datetime.fromisoformat(stamp.replace("Z", "+00:00"))
    now = now or dt.datetime.now(dt.timezone.utc)
    return (now - t).total_seconds() / 3600


def ci_state(R, sha):
    """Latest run of each workflow on a commit, from GitHub's Actions API: failed, still running, and the
    rows/suite.csv checks that never ran there. Without a token, None: the gates then stay unmet."""
    tok = os.environ.get("GITHUB_TOKEN") or os.environ.get("GH_TOKEN")
    repo = os.environ.get("GITHUB_REPOSITORY", "Free-William/Derpybase")
    if not tok:
        return None
    latest, page = {}, 1
    while True:
        req = urllib.request.Request("https://api.github.com/repos/%s/actions/runs?head_sha=%s&per_page=100&page=%d"
                                     % (repo, sha, page), headers={"Authorization": "Bearer " + tok,
                                                                   "Accept": "application/vnd.github+json"})
        with urllib.request.urlopen(req, timeout=30) as r:
            runs = json.load(r)["workflow_runs"]
        for run in runs:
            w = os.path.basename(run["path"]).rsplit(".", 1)[0]
            if w not in latest or run["created_at"] > latest[w]["created_at"]:
                latest[w] = run
        if len(runs) < 100:
            break
        page += 1
    return ci_tally(R, latest)


def ci_tally(R, latest):
    """latest: workflow name -> its newest run on the commit ({status, conclusion})."""
    selfish = {r["workflow"] for r in R["suite"] if r["role"] == "self"}
    red = sum(1 for w, r in latest.items() if w not in selfish and r["status"] == "completed"
              and r["conclusion"] not in ("success", "skipped", "neutral"))
    pending = sum(1 for w, r in latest.items() if w not in selfish and r["status"] != "completed")
    missing = sum(1 for r in R["suite"] if r["dispatch"] == "1" and r["workflow"] not in latest)
    return red, pending, missing


def gather(R, ref="HEAD", version=None, base=None):
    """Signals for one release. version: the release being decided (default: the open candidate). base: the
    release whose backports count (default: version; for a hotfix, the stable release it fixes)."""
    s = {}
    sha = git("rev-parse", ref) or ref
    ci = ci_state(R, sha)
    if ci:
        s["ci_red"], s["ci_pending"], s["suite_missing"] = ci
    # no token: the CI signals stay unknown, and an unknown signal never passes a gate
    st = last_stable(R)
    if st:
        s["changes_since_stable"] = len([x for x in git("log", "--first-parent", "--format=%H",
                                                        st["commit"] + ".." + sha).splitlines() if x])
    else:
        s["changes_since_stable"] = 1
    cand = open_candidate(R)
    s["open_candidate"] = 1 if cand else 0
    if version is None and cand:
        version = cand["version"]
    if version is None:
        return sha, s
    row = next((r for r in R["releases"] if r["version"] == version), None)
    stamp = row["cut_at"] if row and row["cut_at"] else git("log", "-1", "--format=%cI", sha)
    if stamp:
        h = hours_since(stamp)
        s["soak_hours"] = round(h, 1)
        s["candidate_age_days"] = round(h / 24, 1)
    base = base or version
    mine = [b for b in R["backports"] if b["release"] == base]
    s["blockers_open"] = sum(1 for b in mine if b["status"] == "open" and b["blocks"] == "1")
    s["fix_on_master"] = 1 if mine and all(b["master_pr"].strip() for b in mine) else 0
    s["family_review"] = 1 if row and row["reviewed_by"].strip() else 0
    s["human_go"] = 1 if row and row["go_by"].strip() else 0
    s["notes_ready"] = 1 if os.path.exists(os.path.join(HERE, "notes", version + ".md")) else 0
    return sha, s


def manifest(R):
    out = {}
    for p in R["parts"]:
        path = os.path.join(ROOT, p["file"])
        if not os.path.exists(path):
            out[p["id"]] = "missing"
            continue
        if p["read"] == "sha256":
            with open(path, "rb") as f:
                out[p["id"]] = "sha256:" + hashlib.sha256(f.read()).hexdigest()[:16]
            continue
        with open(path, encoding="utf-8") as f:
            m = re.search(p["read"], f.read())
        out[p["id"]] = m.group(1) if m else "not found"
    return out


def process_rows():
    with open(os.path.join(ROOT, "modules", "process-log", "rows", "changes.csv"), newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def notes(R, version, ref="HEAD"):
    st = last_stable(R)
    since = int(st["process_no"]) if st and st["process_no"] else None
    man = manifest(R)
    lines = ["# DERPYBase %s" % version, ""]
    if st:
        lines.append("Changes since %s (%s)." % (st["version"], st["commit"][:9]))
        merges = [x for x in git("log", "--first-parent", "--format=%s", st["commit"] + ".." + ref).splitlines() if x]
    else:
        lines.append("The first stable release. Everything on master up to this commit, checked by every gate in "
                     "modules/releases/rows/gates.csv.")
        merges = []
    lines += ["", "## What it carries", ""]
    lines += ["- %s: %s" % (k, v) for k, v in man.items()]
    if merges:
        lines += ["", "## Merged (%d)" % len(merges), ""] + ["- " + m for m in merges]
    changes = [c for c in process_rows() if since is None or int(c["n"]) > since]
    if since is not None and changes:
        lines += ["", "## How agents work: process log #%d to #%s" % (since + 1, changes[-1]["n"]), ""]
        lines += ["- #%s %s: %s" % (c["n"], c["rule"], c["change"]) for c in changes]
    lines += ["", "## Channels", "", "- stable: this release (tag %s, branch stable)" % version,
              "- edge: master, which keeps moving; newest work and all stress testing land there first", ""]
    return "\n".join(lines)


def cut_commands(version, sha):
    return ["git switch -c release/%s %s" % (version, sha),
            "git tag -a %s-rc.1 -m 'DERPYBase %s candidate 1'" % (version, version),
            "git push origin release/%s %s-rc.1" % (version, version)]


LEDGER_FIELDS = ["version", "channel", "commit", "cut_at", "promoted_at", "process_no", "kernel", "cut_by",
                 "reviewed_by", "go_by", "status", "notes"]


def ledger(version, fields):
    """Add or update one row of rows/releases.csv (the only writer; agents edit reviewed_by and go_by by PR)."""
    path = os.path.join(ROWS, "releases.csv")
    rs = read("releases.csv")
    row = next((r for r in rs if r["version"] == version), None)
    if row is None:
        row = {k: "" for k in LEDGER_FIELDS}
        row["version"] = version
        rs.append(row)
    for k, v in fields.items():
        if k not in LEDGER_FIELDS:
            raise ValueError("releases.csv has no column %r" % k)
        row[k] = v
    with open(path, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=LEDGER_FIELDS, lineterminator="\n")
        w.writeheader()
        w.writerows(rs)
    return row


def now_utc():
    return dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%MZ")


def parse_sets(items):
    out = {}
    for kv in items or []:
        k, _, v = kv.partition("=")
        out[k.strip()] = float(v)
    return out


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("check")
    d = sub.add_parser("decide")
    d.add_argument("--step", required=True)
    d.add_argument("--set", action="append")
    d.add_argument("--gather", action="store_true", help="start from gathered signals, then apply --set")
    d.add_argument("--ref", default="HEAD")
    d.add_argument("--version")
    d.add_argument("--base")
    g = sub.add_parser("gather")
    g.add_argument("--ref", default="HEAD")
    g.add_argument("--version")
    g.add_argument("--base")
    sub.add_parser("status")
    n = sub.add_parser("notes")
    n.add_argument("--version", required=True)
    n.add_argument("--ref", default="HEAD")
    n.add_argument("--write", action="store_true", help="write notes/VERSION.md")
    sub.add_parser("manifest")
    c = sub.add_parser("cut")
    c.add_argument("--version", required=True)
    c.add_argument("--ref", default="HEAD")
    sub.add_parser("suite")
    lg = sub.add_parser("ledger")
    lg.add_argument("--version", required=True)
    lg.add_argument("--field", action="append", help="column=value; value 'now' means the current UTC time")
    a = ap.parse_args(argv)
    R = rows()
    if a.cmd == "check":
        bad = check(R)
        for b in bad:
            print("FAIL", b)
        print("release rows: %d problems" % len(bad))
        return 1 if bad else 0
    if a.cmd == "decide":
        sig = gather(R, a.ref, a.version, a.base)[1] if a.gather else {}
        sig.update(parse_sets(a.set))
        r = decide(R, a.step, sig)
        print(json.dumps(r))
        for gid in r["unmet"]:
            gate = next(x for x in R["gates"] if x["id"] == gid)
            print("  needs %s: %s (%s; checked by %s)" % (gid, gate["need"], gate["why"], gate["who_checks"]),
                  file=sys.stderr)
        return 0 if r["go"] else 3
    if a.cmd == "gather":
        sha, s = gather(R, a.ref, a.version, a.base)
        print(json.dumps({"ref": sha, "signals": s}))
        return 0
    if a.cmd == "status":
        cand, st = open_candidate(R), last_stable(R)
        print("stable: %s" % (st["version"] + " " + st["commit"][:9] if st else "none yet"))
        if not cand:
            print("candidate: none open; next step is a cut")
            print(json.dumps(decide(R, "cut", gather(R)[1])))
        else:
            print("candidate: %s cut %s" % (cand["version"], cand["cut_at"]))
            print(json.dumps(decide(R, "promote", gather(R, cand["commit"], cand["version"])[1])))
        return 0
    if a.cmd == "notes":
        base = a.version.split("-rc.")[0]
        if not VERSION_RE.match(base):
            print("version must look like vYYYY.MM.N", file=sys.stderr)
            return 2
        text = notes(R, base, a.ref)
        if a.write:
            os.makedirs(os.path.join(HERE, "notes"), exist_ok=True)
            with open(os.path.join(HERE, "notes", base + ".md"), "w", encoding="utf-8") as f:
                f.write(text)
        print(text)
        return 0
    if a.cmd == "ledger":
        fields = {}
        for kv in a.field or []:
            k, _, v = kv.partition("=")
            fields[k] = now_utc() if v == "now" else v
        print(json.dumps(ledger(a.version, fields)))
        return 0
    if a.cmd == "suite":
        print("\n".join(r["workflow"] + ".yml" for r in R["suite"] if r["dispatch"] == "1"))
        return 0
    if a.cmd == "manifest":
        print(json.dumps(manifest(R), indent=1))
        return 0
    if a.cmd == "cut":
        if not VERSION_RE.match(a.version):
            print("version must look like vYYYY.MM.N", file=sys.stderr)
            return 2
        sha = git("rev-parse", a.ref)
        print("\n".join(cut_commands(a.version, sha)))
        print("then add to rows/releases.csv: %s-rc.1,candidate,%s,<now UTC>,,%s,%s,<you>,,,soaking," % (
            a.version, sha, manifest(R)["process_log"], manifest(R)["kernel"]))
        return 0


if __name__ == "__main__":
    sys.exit(main())
