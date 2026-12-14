#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
# DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
"""Run cross-OS parity gates defined as rows in testing/os-gates.csv.

Every gate is a row: id, suite, cwd, command, must_pass_windows, line_endings, check_path, why.
Standard library only.

    python testing/check_os_gates.py [--list] [--only ID ...] [--check-lf-only] [--timeout 600]
"""
import argparse
import csv
import os
import shlex
import subprocess
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = HERE.parent
GATES_CSV = HERE / "os-gates.csv"


def load_gates(path=None):
    """Validate and return rows from testing/os-gates.csv."""
    p = Path(path) if path else GATES_CSV
    with open(p, newline="", encoding="utf-8") as fh:
        rows = list(csv.DictReader(fh))
    seen = set()
    for i, r in enumerate(rows, 2):
        gid = (r.get("id") or "").strip()
        if not gid or gid in seen:
            raise ValueError("%s line %d: missing or duplicate id %r" % (p, i, gid))
        seen.add(gid)
        if (r.get("must_pass_windows") or "").strip() not in ("true", "false"):
            raise ValueError("%s line %d: must_pass_windows must be true or false" % (p, i))
        if (r.get("line_endings") or "").strip() not in ("lf", "any"):
            raise ValueError("%s line %d: line_endings must be lf or any" % (p, i))
        for col in ("suite", "cwd", "command", "why"):
            if not (r.get(col) or "").strip():
                raise ValueError("%s line %d: %s is required" % (p, i, col))
    return rows


def check_lf(path):
    """Return (ok, crlf_count) for a file that must use LF line endings."""
    raw = Path(path).read_bytes()
    crlf = raw.count(b"\r\n")
    return crlf == 0, crlf


def has_lf_check(row):
    """True when a gate row declares line_endings=lf with a non-empty check_path."""
    return row["line_endings"] == "lf" and bool((row.get("check_path") or "").strip())


def run_gate(row, repo=REPO, timeout=600, lf_only=False):
    """Run one os-gates.csv row and verify any LF line-ending check_path."""
    t0 = time.monotonic()
    if lf_only and not has_lf_check(row):
        return False, "gate has no LF check_path", time.monotonic() - t0
    if not lf_only:
        cmd = [sys.executable if w == "python" else w for w in shlex.split(row["command"])]
        cwd = Path(repo) / row["cwd"]
        try:
            r = subprocess.run(cmd, cwd=str(cwd), capture_output=True, text=True, timeout=timeout,
                               env=dict(os.environ, PYTHONDONTWRITEBYTECODE="1"))
        except subprocess.TimeoutExpired:
            return False, "timeout (>%ss)" % timeout, time.monotonic() - t0
        if r.returncode != 0:
            tail = ((r.stdout or "") + "\n" + (r.stderr or "")).strip().splitlines()
            msg = tail[-1][:140] if tail else ("exit %d" % r.returncode)
            return False, "exit %d: %s" % (r.returncode, msg), time.monotonic() - t0
    check_path = (row.get("check_path") or "").strip()
    if has_lf_check(row):
        p = Path(repo) / check_path
        if not p.exists():
            return False, "missing check_path %s" % check_path, time.monotonic() - t0
        ok_lf, crlf = check_lf(p)
        if not ok_lf:
            return False, "%s contains %d CRLF sequence(s)" % (check_path, crlf), time.monotonic() - t0
    return True, "ok", time.monotonic() - t0


def main(argv=None):
    ap = argparse.ArgumentParser(description="Run OS parity gates from testing/os-gates.csv")
    ap.add_argument("--list", action="store_true", help="list gate rows without running")
    ap.add_argument("--only", nargs="+", default=[], help="run only gates matching these ids")
    ap.add_argument("--windows-only", action="store_true", help="run only rows with must_pass_windows=true")
    ap.add_argument("--self-contained", action="store_true", help="skip rows that declare external needs (Playwright, Postgres, NumPy, loopback)")
    ap.add_argument("--check-lf-only", action="store_true", help="only verify line_endings=lf on check_path files")
    ap.add_argument("--timeout", type=float, default=900)
    a = ap.parse_args(argv)
    all_rows = load_gates()
    if a.only:
        known = {r["id"] for r in all_rows}
        unknown = sorted(set(a.only) - known)
        if unknown:
            print("unknown OS gate id(s): %s (run --list to see valid ids)" % ", ".join(unknown), file=sys.stderr)
            return 2
    rows = list(all_rows)
    if a.windows_only:
        rows = [r for r in rows if r["must_pass_windows"] == "true"]
    if a.self_contained:
        rows = [r for r in rows if not (r.get("needs") or "").strip()]
    if a.only:
        want = set(a.only)
        rows = [r for r in rows if r["id"] in want]
    if a.check_lf_only:
        rows = [r for r in rows if has_lf_check(r)]
    if a.list:
        for r in rows:
            need = ("  needs=" + r["needs"]) if (r.get("needs") or "").strip() else ""
            print("%-18s win=%-5s eol=%-3s %s%s" % (r["id"], r["must_pass_windows"], r["line_endings"], r["suite"], need))
        return 0
    if not rows:
        print("no OS gates matched the selection (0 gates to run)", file=sys.stderr)
        return 2
    failed = 0
    for r in rows:
        ok, detail, secs = run_gate(r, timeout=a.timeout, lf_only=a.check_lf_only)
        status = "PASS" if ok else "FAIL"
        print("%-4s %-18s %6.1fs  %s" % (status, r["id"], secs, detail), flush=True)
        if not ok:
            failed += 1
    print("%d/%d OS gates passed" % (len(rows) - failed, len(rows)))
    return 0 if failed == 0 else 1


if __name__ == "__main__":
    sys.exit(main())
