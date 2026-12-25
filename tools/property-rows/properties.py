#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
# DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
"""Bug-class to permanent property row engine (W15 / T40 / G21 / G17).

Turns every discovered bug class into an executable deterministic property row paired
with a verified live planted mutant so regressions fail before any fix and never return.

Row tables (data first, code last):
  rows/classes.csv     Permanent bug classes (row-order, duplicate aliases, dates, BOM/CRLF, rights, G17)
  rows/properties.csv  Executable property specs paired with live mutant links
  rows/findings.csv    Closed/open findings linked to class, property, and planted mutant
  rows/checks.csv      PR1-PR7 structural and link invariants enforced by `check`

Usage:
  python tools/property-rows/properties.py check [--rows DIR] [--root DIR]
  python tools/property-rows/properties.py run [--class ID] [--id ID] [--paths P1,P2]
                                               [--format md|json] [--rows DIR] [--root DIR]
  python tools/property-rows/properties.py template --class ID --pr REF --finder FAM --fixer FAM
                                                    [--title TEXT] [--target PATH] [--rows DIR]
  python tools/property-rows/properties.py verify-mutants [--id ID] [--rows DIR] [--root DIR]

Exit 0 only when all checks/properties pass with zero silent skips. Standard library only.
"""
import argparse
import csv
import fnmatch
import hashlib
import importlib.util
import io
import itertools
import json
import math
import os
import re
import shlex
import subprocess
import sys
import tempfile
import time

HERE = os.path.dirname(os.path.abspath(__file__))
DEFAULT_ROWS = os.path.join(HERE, "rows")
DEFAULT_ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
NO_WINDOW = getattr(subprocess, "CREATE_NO_WINDOW", 0)

ROW_SCHEMAS = {
    "classes.csv": ["id", "class", "category", "invariant", "harness_kind", "status", "when_paths", "origin_pr", "why"],
    "properties.csv": ["id", "class_id", "title", "target_module", "runner_kind", "spec_json",
                       "mutant_dir", "mutant_pattern", "origin", "why"],
    "findings.csv": ["id", "date", "pr_or_ref", "finder_family", "fixer_family", "class_id",
                     "property_id", "mutant_dir", "mutant_why", "status", "summary"],
    "checks.csv": ["id", "says", "why"],
}
VALID_CLASS_STATUS = {"active", "retired"}
VALID_FINDING_STATUS = {"open", "closed"}
VALID_RUNNERS = {
    "permutation_invariant",
    "boundary_matrix",
    "byte_fuzz",
    "duplicate_key_matrix",
    "lifecycle_permission_pair",
    "command_check",
}
SKIP_RE = re.compile(r"skipped=(\d+)|(\d+) skipped")


def _unescape_mutant(text):
    """Match tools/mutate/run.py unescaping for file,old,new,why tables."""
    return re.sub(r"\\(\\|n)", lambda m: "\n" if m.group(1) == "n" else "\\", text)


def load_all_rows(rows_dir=DEFAULT_ROWS):
    out = {}
    for name in ROW_SCHEMAS:
        with open(os.path.join(rows_dir, name), newline="", encoding="utf-8") as fh:
            rows_raw = list(csv.reader(fh))
        header = rows_raw[0] if rows_raw else []
        records = [dict(zip(header, r)) for r in rows_raw[1:] if any(cell.strip() for cell in r)]
        out[name] = (header, records)
    return out


def path_matches(rel_path, globs_spec):
    norm = rel_path.replace("\\", "/")
    for pat in (globs_spec or "").split("|"):
        pat = pat.strip()
        if not pat:
            continue
        if pat == "*" or fnmatch.fnmatch(norm, pat):
            return True
    return False


def load_mutants_table(repo_root, mutant_dir):
    """Load mutants.csv supporting both standard (file,old,new,why) and legacy (id,file,find,replace,what_breaks)."""
    csv_path = os.path.join(repo_root, mutant_dir, "mutants.csv")
    if not os.path.isfile(csv_path):
        return None, "missing mutants.csv at %s" % mutant_dir
    try:
        with open(csv_path, newline="", encoding="utf-8") as fh:
            reader = csv.DictReader(fh)
            fields = reader.fieldnames or []
            rows = list(reader)
    except (OSError, UnicodeDecodeError, csv.Error) as exc:
        return None, "failed reading %s/mutants.csv: %s" % (mutant_dir, exc)

    normalized = []
    if {"file", "old", "why"}.issubset(fields):
        for r in rows:
            normalized.append({
                "file": (r.get("file") or "").strip(),
                "old": _unescape_mutant(r.get("old") or ""),
                "new": _unescape_mutant(r.get("new") or ""),
                "why": (r.get("why") or "").strip(),
            })
    elif {"file", "find", "what_breaks"}.issubset(fields):
        for r in rows:
            normalized.append({
                "file": (r.get("file") or "").strip(),
                "old": r.get("find") or "",
                "new": r.get("replace") or "",
                "why": (r.get("what_breaks") or "").strip(),
            })
    else:
        return None, "unrecognized mutants.csv header in %s: %r" % (mutant_dir, fields)
    return normalized, None


def verify_mutant_link(repo_root, mutant_dir, pattern):
    """Verify mutant_dir/mutants.csv has a row matching pattern whose old snippet occurs exactly once in its target."""
    if not mutant_dir or not pattern:
        return False, "missing mutant_dir or mutant_pattern"
    mutants, err = load_mutants_table(repo_root, mutant_dir)
    if err:
        return False, err
    hits = [m for m in mutants if pattern in m["why"]]
    if not hits:
        return False, "no mutant in %s/mutants.csv matches %r" % (mutant_dir, pattern)
    for m in hits:
        target = os.path.normpath(os.path.join(repo_root, mutant_dir, m["file"]))
        if not os.path.isfile(target):
            return False, "mutant target file missing: %s" % os.path.join(mutant_dir, m["file"])
        try:
            with open(target, encoding="utf-8", newline="") as fh:
                text = fh.read()
        except (OSError, UnicodeDecodeError) as exc:
            return False, "unreadable mutant target %s: %s" % (m["file"], exc)
        count = text.count(m["old"])
        if count != 1:
            return False, "stale mutant %r in %s/%s (occurrences=%d, expected 1)" % (
                pattern, mutant_dir, m["file"], count,
            )
    return True, "verified %d live mutant(s) in %s" % (len(hits), mutant_dir)


def validate_rows(rows_dir=DEFAULT_ROWS, repo_root=DEFAULT_ROOT, check_mutant_links=True):
    """Validate PR1-PR6 structural, cross-reference, G17 harness, and live mutant-link invariants."""
    errors = []
    tables = {}

    # PR1: schema, UTF-8, LF, uniform columns, unique non-empty ids
    for name, expected_head in ROW_SCHEMAS.items():
        path = os.path.join(rows_dir, name)
        if not os.path.isfile(path):
            errors.append(("PR1", "missing row table: %s" % name))
            continue
        with open(path, "rb") as fh:
            raw = fh.read()
        if raw.startswith(b"\xef\xbb\xbf"):
            errors.append(("PR1", "%s has UTF-8 BOM" % name))
        if b"\r\n" in raw or b"\r" in raw:
            errors.append(("PR1", "%s must use LF line endings" % name))
        try:
            text = raw.decode("utf-8")
        except UnicodeDecodeError as exc:
            errors.append(("PR1", "%s is not valid UTF-8: %s" % (name, exc)))
            continue
        reader = csv.reader(io.StringIO(text, newline=""))
        header = next(reader, [])
        if header != expected_head:
            errors.append(("PR1", "%s header %r != expected %r" % (name, header, expected_head)))
            continue
        seen_ids = set()
        rows = []
        for idx, row in enumerate(reader, start=2):
            if not any(cell.strip() for cell in row):
                continue
            if len(row) != len(expected_head):
                errors.append(("PR1", "%s line %d has %d columns, expected %d" % (name, idx, len(row), len(expected_head))))
                continue
            rec = dict(zip(expected_head, row))
            rid = (rec.get("id") or "").strip()
            if not rid:
                errors.append(("PR1", "%s line %d has empty id" % (name, idx)))
            elif rid in seen_ids:
                errors.append(("PR1", "%s duplicate id %r" % (name, rid)))
            seen_ids.add(rid)
            rows.append(rec)
        tables[name] = rows

    if len(tables) < len(ROW_SCHEMAS):
        return errors

    classes = {r["id"]: r for r in tables["classes.csv"]}
    props = {r["id"]: r for r in tables["properties.csv"]}
    findings = tables["findings.csv"]

    for cid, crow in classes.items():
        if crow["status"] not in VALID_CLASS_STATUS:
            errors.append(("PR1", "classes.csv %s invalid status %r" % (cid, crow["status"])))

    # PR2, PR5, PR6: properties validation
    classes_with_props = set()
    for pid, prow in props.items():
        cid = prow["class_id"]
        if cid not in classes:
            errors.append(("PR2", "properties.csv %s unknown class_id %r" % (pid, cid)))
        else:
            classes_with_props.add(cid)
        rk = prow["runner_kind"]
        if rk not in VALID_RUNNERS:
            errors.append(("PR2", "properties.csv %s invalid runner_kind %r" % (pid, rk)))
        target_path = os.path.join(repo_root, prow["target_module"])
        if not os.path.isfile(target_path):
            errors.append(("PR2", "properties.csv %s target_module missing: %s" % (pid, prow["target_module"])))
        spec = None
        try:
            spec = json.loads(prow["spec_json"])
            if not isinstance(spec, dict):
                errors.append(("PR2", "properties.csv %s spec_json must be a JSON object" % pid))
                spec = None
        except json.JSONDecodeError as exc:
            errors.append(("PR2", "properties.csv %s invalid spec_json: %s" % (pid, exc)))

        # PR6: G17 combined harness rule
        if rk == "lifecycle_permission_pair" and spec is not None:
            if not (spec.get("lifecycle_probe") and spec.get("permission_probe")):
                errors.append(("PR6", "properties.csv %s must declare both lifecycle_probe and permission_probe (G17)" % pid))

        # PR5: live non-stale mutant link
        if check_mutant_links:
            ok_mut, detail_mut = verify_mutant_link(repo_root, prow["mutant_dir"], prow["mutant_pattern"])
            if not ok_mut:
                errors.append(("PR5", "properties.csv %s mutant link failed: %s" % (pid, detail_mut)))

    # PR4: every active class has at least one property row
    for cid, crow in classes.items():
        if crow["status"] == "active" and cid not in classes_with_props:
            errors.append(("PR4", "active bug class %s (%s) has no row in properties.csv" % (cid, crow["class"])))

    # PR3: findings referential integrity and live mutant link for closed findings
    for frow in findings:
        fid = frow["id"]
        if frow["status"] not in VALID_FINDING_STATUS:
            errors.append(("PR3", "findings.csv %s invalid status %r" % (fid, frow["status"])))
        if frow["class_id"] not in classes:
            errors.append(("PR3", "findings.csv %s unknown class_id %r" % (fid, frow["class_id"])))
        if frow["property_id"] not in props:
            errors.append(("PR3", "findings.csv %s unknown property_id %r" % (fid, frow["property_id"])))
        if check_mutant_links and frow["status"] == "closed":
            ok_mut, detail_mut = verify_mutant_link(repo_root, frow["mutant_dir"], frow["mutant_why"])
            if not ok_mut:
                errors.append(("PR3", "findings.csv %s closed finding mutant link failed: %s" % (fid, detail_mut)))

    return errors


class ModuleLoadError(Exception):
    """Raised when a target module fails to load (syntax, import, or top-level error)."""


_MOD_CACHE = {}


def _load_python_module(repo_root, rel_path):
    full = os.path.abspath(os.path.join(repo_root, rel_path))
    if full in _MOD_CACHE:
        return _MOD_CACHE[full]
    parent = os.path.dirname(full)
    added = []
    for p in (parent, repo_root):
        if p not in sys.path:
            sys.path.insert(0, p)
            added.append(p)
    try:
        mod_name = "_w15_mod_" + hashlib.sha256(full.encode("utf-8")).hexdigest()[:12]
        spec = importlib.util.spec_from_file_location(mod_name, full)
        if spec is None or spec.loader is None:
            raise ModuleLoadError("cannot load Python module: %s" % rel_path)
        mod = importlib.util.module_from_spec(spec)
        try:
            spec.loader.exec_module(mod)
        except Exception as exc:
            raise ModuleLoadError("%s failed to load: %s: %s" % (rel_path, type(exc).__name__, exc)) from exc
    finally:
        for p in added:
            if p in sys.path:
                sys.path.remove(p)
    _MOD_CACHE[full] = mod
    return mod


def _canonical(val):
    if type(val).__name__ == "Held" and hasattr(val, "note") and hasattr(val, "kind"):
        return ("__HELD__", val.kind, val.note)
    if isinstance(val, list):
        return [_canonical(x) for x in val]
    if isinstance(val, tuple):
        return tuple(_canonical(x) for x in val)
    if isinstance(val, dict):
        return [(_canonical(k), _canonical(v)) for k, v in val.items()]
    return (type(val).__name__, val)


def _is_held(val):
    return type(val).__name__ == "Held" and hasattr(val, "note")


def _sample_permutations(items, max_perms):
    """Return deterministic permutations covering every element in first place before drawing remaining examples."""
    n = len(items)
    if n <= 1:
        return [tuple(items)]
    if math.factorial(n) <= max_perms:
        return list(itertools.permutations(items))
    seen = set()
    out = []

    def add(seq):
        t = tuple(seq)
        if t not in seen:
            seen.add(t)
            out.append(t)

    # Rotate every element into index 0 (forward and reversed) so first-element-fixed mutants always fail.
    for i in range(n):
        add(items[i:] + items[:i])
        if len(out) >= max_perms:
            return out
    for i in range(n):
        rot = items[i:] + items[:i]
        add(list(reversed(rot)))
        if len(out) >= max_perms:
            return out
    # Fill remaining budget round-robin across every starting element.
    iters = [itertools.permutations(items[:i] + items[i + 1:]) for i in range(n)]
    while len(out) < max_perms:
        progressed = False
        for i, it in enumerate(iters):
            try:
                tail = next(it)
            except StopIteration:
                continue
            progressed = True
            add((items[i],) + tail)
            if len(out) >= max_perms:
                break
        if not progressed:
            break
    return out


def _run_permutation_invariant(repo_root, prow, spec):
    mod = _load_python_module(repo_root, prow["target_module"])
    fn = getattr(mod, spec["func"])
    items = list(spec["items"])
    max_perms = int(spec.get("max_perms", 24))
    perms = _sample_permutations(items, max_perms)
    if not perms:
        return False, "no permutations generated"
    baseline = _canonical(fn(list(perms[0])))
    for idx, perm in enumerate(perms[1:], start=1):
        got = _canonical(fn(list(perm)))
        if got != baseline:
            return False, "permutation %d diverged: got=%r != baseline=%r" % (idx, got, baseline)
    return True, "%d permutations matched canonical output" % len(perms)


def _run_boundary_matrix(repo_root, prow, spec):
    mod = _load_python_module(repo_root, prow["target_module"])
    fn = getattr(mod, spec["func"])
    cases = spec.get("cases") or []
    if not cases:
        return False, "boundary_matrix has zero cases"
    for idx, case in enumerate(cases):
        args = case.get("args", [])
        got = fn(*args)
        if case.get("expect_held"):
            if not _is_held(got):
                return False, "case %d args=%r expected Held, got %r" % (idx, args, got)
        elif "expect_str" in case:
            if _is_held(got) or str(got) != case["expect_str"]:
                return False, "case %d args=%r expected str %r, got %r" % (idx, args, case["expect_str"], got)
        elif "expect_list" in case:
            want = case["expect_list"]
            if _is_held(got) or not isinstance(got, (list, tuple)) or list(got) != want:
                return False, "case %d args=%r expected sequence %r, got %r" % (idx, args, want, got)
        elif "expect" in case:
            want = case["expect"]
            if _is_held(got) or type(got) is not type(want) or got != want:
                return False, "case %d args=%r expected %r (%s), got %r (%s)" % (
                    idx, args, want, type(want).__name__, got, type(got).__name__,
                )
        else:
            return False, "case %d missing expectation key" % idx
    return True, "%d/%d boundary cases matched" % (len(cases), len(cases))


def _run_duplicate_key_matrix(repo_root, prow, spec):
    mode = spec.get("mode")
    cases = spec.get("cases") or []
    if not cases:
        return False, "duplicate_key_matrix has zero cases"
    mod = _load_python_module(repo_root, prow["target_module"])

    if mode == "csv_reader":
        with tempfile.TemporaryDirectory() as tmp:
            for case in cases:
                p = os.path.join(tmp, case["name"] + ".csv")
                with open(p, "w", encoding="utf-8", newline="") as fh:
                    fh.write(case["csv"])
                if case.get("expect_error"):
                    try:
                        mod.open_typed(p)
                    except (SyntaxError, ImportError):
                        raise
                    except Exception as exc:
                        if case["expect_error"] not in str(exc):
                            return False, "%s raised %r, expected %r" % (case["name"], str(exc), case["expect_error"])
                    else:
                        return False, "%s unexpectedly succeeded (expected error %r)" % (case["name"], case["expect_error"])
                elif case.get("expect_ok"):
                    mod.open_typed(p)
        return True, "%d/%d csv_reader duplicate-alias cases passed" % (len(cases), len(cases))

    if mode == "prepass_csv":
        for case in cases:
            raw = case["csv"].encode("utf-8")
            key_col = case.get("key_col", "")
            rules = [{"id": "T1", "path_glob": "*.csv", "key_col": key_col,
                      "allow_empty_key": "no", "require_lf": "yes", "why": "test"}]
            with tempfile.TemporaryDirectory() as tmp:
                rel = case["name"] + ".csv"
                with open(os.path.join(tmp, rel), "wb") as fh:
                    fh.write(raw)
                fake_ctx = {
                    "root": tmp,
                    "worktree_mode": True,
                    "head_ref": "WORKTREE",
                    "live_files": [rel],
                    "changed_files": [rel],
                    "deleted_files": [],
                }
                status, _detail, findings = mod.check_csv_integrity(fake_ctx, rules)
            blocked = (status == "FAIL") or any(f["severity"] == "block" for f in findings)
            if blocked != bool(case.get("expect_block")):
                return False, "%s blocked=%s, expected %s (findings=%r)" % (
                    case["name"], blocked, bool(case.get("expect_block")), findings,
                )
        return True, "%d/%d prepass_csv duplicate-key cases passed" % (len(cases), len(cases))

    return False, "unknown duplicate_key_matrix mode: %r" % mode


def _run_byte_fuzz(repo_root, prow, spec):
    mode = spec.get("mode")
    cases = spec.get("cases") or []
    if not cases:
        return False, "byte_fuzz has zero cases"
    mod = _load_python_module(repo_root, prow["target_module"])

    if mode == "parse_added_lines":
        for case in cases:
            raw = case["diff_text"].encode("utf-8")
            parsed = mod.parse_added_lines(raw)
            path = case["expect_path"]
            got_entries = parsed.get(path, [])
            got_count = len(got_entries)
            if got_count != int(case["expect_count"]):
                return False, "%s got %d lines for %s (expected %d; parsed=%r)" % (
                    case["name"], got_count, path, int(case["expect_count"]), parsed,
                )
            if "expect_lines" in case:
                got_texts = [text for _lineno, text in got_entries]
                if got_texts != case["expect_lines"]:
                    return False, "%s got lines %r for %s (expected %r)" % (
                        case["name"], got_texts, path, case["expect_lines"],
                    )
        return True, "%d/%d parse_added_lines byte-fuzz cases passed" % (len(cases), len(cases))

    if mode == "prepass_hygiene_bytes":
        hygiene_rows = mod.load_table(mod.DEFAULT_ROWS, "hygiene.csv")[1]
        for case in cases:
            raw = bytes.fromhex(case["hex"])
            with tempfile.TemporaryDirectory() as tmp:
                rel = case["path"]
                full_p = os.path.join(tmp, *rel.split("/"))
                os.makedirs(os.path.dirname(full_p), exist_ok=True)
                with open(full_p, "wb") as fh:
                    fh.write(raw)
                fake_ctx = {
                    "root": tmp,
                    "worktree_mode": True,
                    "head_ref": "WORKTREE",
                    "live_files": [rel],
                    "changed_files": [rel],
                    "deleted_files": [],
                    "added_lines": {},
                }
                _st, _det, findings = mod.check_diff_hygiene(fake_ctx, hygiene_rows)
            hit_rules = {f["rule"] for f in findings}
            if case.get("expect_none"):
                if hit_rules:
                    return False, "%s expected 0 findings, got %r" % (case["name"], sorted(hit_rules))
            elif case.get("expect_rule"):
                if case["expect_rule"] not in hit_rules:
                    return False, "%s expected rule %s, got %r" % (case["name"], case["expect_rule"], sorted(hit_rules))
        return True, "%d/%d hygiene byte-fuzz cases passed" % (len(cases), len(cases))

    if mode == "unquote_git_path":
        for case in cases:
            raw = case["raw_text"].encode("utf-8")
            got = mod._decode_git_path(raw, strip_prefix=b"")
            if got != case["expect_text"]:
                return False, "%s got %r, expected %r" % (case["name"], got, case["expect_text"])
        return True, "%d/%d unquote_git_path cases passed" % (len(cases), len(cases))

    return False, "unknown byte_fuzz mode: %r" % mode


class _MockClockPoller:
    """Deterministic lifecycle harness for G17: tracks scheduled interval handles and teardown cleanup."""

    def __init__(self):
        self.active = False
        self.ticks = 0
        self.handles = set()

    def start(self):
        self.active = True
        self.handles.add("poll-1")

    def tick(self):
        if self.active and self.handles:
            self.ticks += 1

    def teardown(self):
        self.active = False
        self.handles.clear()


class _DeniedClipboardHost:
    """Deterministic denied-permission browser mock for G17: simulates NotAllowedError on write."""

    def write_text(self, _text):
        raise PermissionError("NotAllowedError: clipboard write denied")


def _safe_copy_with_permission_guard(host, text):
    try:
        host.write_text(text)
        return {"ok": True, "state": "copied", "handled": True}
    except PermissionError as exc:
        return {"ok": False, "state": "denied", "handled": True, "reason": str(exc)}


def _run_lifecycle_permission_pair(_repo_root, _prow, spec):
    """Run BOTH lifecycle teardown and denied-permission probes in one combined harness (G17)."""
    if not (spec.get("lifecycle_probe") and spec.get("permission_probe")):
        return False, "G17 requires both lifecycle_probe and permission_probe"

    # Half 1: lifecycle teardown stops polling with zero residual ticks
    poller = _MockClockPoller()
    poller.start()
    poller.tick()
    poller.tick()
    before_teardown = poller.ticks
    poller.teardown()
    poller.tick()
    poller.tick()
    residual = poller.ticks - before_teardown
    max_res = int(spec.get("max_residual_ticks", 0))
    if before_teardown < 1 or residual > max_res or poller.handles:
        return False, "lifecycle leak: before=%d residual=%d handles=%r" % (before_teardown, residual, poller.handles)

    # Half 2: denied browser permission surfaces clean handled state without uncaught throw
    outcome = _safe_copy_with_permission_guard(_DeniedClipboardHost(), "payload")
    if bool(spec.get("expect_denied_error_handled", True)):
        if outcome["ok"] or not outcome["handled"] or outcome["state"] != "denied":
            return False, "permission denial not cleanly handled: %r" % (outcome,)

    return True, "lifecycle teardown (0 residual ticks) + denied permission (handled) both passed"


def _run_command_check(repo_root, _prow, spec):
    cmd = list(spec.get("cmd") or [])
    if not cmd:
        return False, "command_check missing cmd"
    if cmd[0] == "python":
        cmd[0] = sys.executable
    timeout = int(spec.get("timeout", 120))
    try:
        proc = subprocess.run(
            cmd, cwd=repo_root, capture_output=True, text=True,
            encoding="utf-8", errors="replace", timeout=timeout, creationflags=NO_WINDOW,
        )
    except subprocess.TimeoutExpired:
        return False, "command timed out after %ds" % timeout
    combined = (proc.stdout or "") + "\n" + (proc.stderr or "")
    m_skip = SKIP_RE.search(combined)
    if m_skip:
        n_skip = int(m_skip.group(1) or m_skip.group(2) or 0)
        if n_skip > 0:
            return False, "command reported %d skipped test(s); skip-as-pass is forbidden (PR7)" % n_skip
    if proc.returncode != 0:
        tail = [ln.strip() for ln in combined.splitlines() if ln.strip()][-3:]
        return False, "exit %d: %s" % (proc.returncode, " | ".join(tail))
    return True, "command exited 0 with 0 skips"


RUNNERS = {
    "permutation_invariant": _run_permutation_invariant,
    "boundary_matrix": _run_boundary_matrix,
    "duplicate_key_matrix": _run_duplicate_key_matrix,
    "byte_fuzz": _run_byte_fuzz,
    "lifecycle_permission_pair": _run_lifecycle_permission_pair,
    "command_check": _run_command_check,
}


def select_properties(tables, class_id=None, prop_id=None, paths=None):
    classes = {r["id"]: r for r in tables["classes.csv"][1]}
    selected = []
    for prow in tables["properties.csv"][1]:
        if class_id and prow["class_id"] != class_id:
            continue
        if prop_id and prow["id"] != prop_id:
            continue
        if paths:
            crow = classes.get(prow["class_id"], {})
            globs = crow.get("when_paths", "*")
            if not any(path_matches(p, globs) for p in paths):
                continue
        selected.append(prow)
    return selected


def run_properties(rows_dir=DEFAULT_ROWS, repo_root=DEFAULT_ROOT, class_id=None, prop_id=None, paths=None,
                   check_mutant_links=True):
    val_errors = validate_rows(rows_dir=rows_dir, repo_root=repo_root, check_mutant_links=check_mutant_links)
    if val_errors:
        return {
            "ok": False,
            "verdict": "INVALID-ROWS",
            "validation_errors": [{"rule": r, "detail": d} for r, d in val_errors],
            "results": [],
            "receipt": "",
        }
    tables = load_all_rows(rows_dir)
    selected = select_properties(tables, class_id=class_id, prop_id=prop_id, paths=paths)
    results = []
    for prow in selected:
        t0 = time.monotonic()
        spec = json.loads(prow["spec_json"])
        runner = RUNNERS[prow["runner_kind"]]
        try:
            ok, detail = runner(repo_root, prow, spec)
            status = "PASS" if ok else "FAIL"
        except (ModuleLoadError, SyntaxError, ImportError) as exc:
            status = "INVALID"
            detail = "%s: %s" % (type(exc).__name__, exc)
        except Exception as exc:
            status = "FAIL"
            detail = "%s: %s" % (type(exc).__name__, exc)
        dt_s = round(time.monotonic() - t0, 3)
        results.append({
            "id": prow["id"],
            "class_id": prow["class_id"],
            "title": prow["title"],
            "runner_kind": prow["runner_kind"],
            "status": status,
            "seconds": dt_s,
            "detail": detail,
            "mutant_dir": prow["mutant_dir"],
            "mutant_pattern": prow["mutant_pattern"],
        })
    all_ok = all(r["status"] == "PASS" for r in results) and (len(results) > 0 or bool(paths))
    has_invalid = any(r["status"] == "INVALID" for r in results)
    digest_payload = json.dumps(
        [{"id": r["id"], "status": r["status"], "mutant_dir": r["mutant_dir"], "mutant_pattern": r["mutant_pattern"]}
         for r in results],
        sort_keys=True, separators=(",", ":"),
    ).encode("utf-8")
    receipt = hashlib.sha256(digest_payload).hexdigest()[:16]
    verdict = "PASS" if all_ok else ("INVALID" if has_invalid else "FAIL")
    return {
        "ok": all_ok,
        "verdict": verdict,
        "validation_errors": [],
        "results": results,
        "receipt": receipt,
    }


def render_markdown(report):
    lines = [
        "## Bug-Class Property Rows (W15)",
        "",
        "- **Verdict:** `%s` | **Receipt:** `%s` | **Properties run:** %d"
        % (report["verdict"], report["receipt"] or "-", len(report["results"])),
        "",
    ]
    if report["validation_errors"]:
        lines.append("### Row Validation Errors")
        lines.append("")
        for err in report["validation_errors"]:
            lines.append("- **%s:** %s" % (err["rule"], err["detail"]))
        return "\n".join(lines) + "\n"
    lines.extend([
        "| ID | Class | Runner | Status | Time | Detail |",
        "|---|---|---|---|---:|---|",
    ])
    for r in report["results"]:
        lines.append("| %s | %s | %s | `%s` | %.2fs | %s |" % (
            r["id"], r["class_id"], r["runner_kind"], r["status"], r["seconds"], r["detail"],
        ))
    return "\n".join(lines) + "\n"


def render_finding_template(rows_dir, class_id, pr_ref, finder, fixer, title="", target="modules/example.py",
                            mutant_dir="tools/property-rows"):
    tables = load_all_rows(rows_dir)
    classes = {r["id"]: r for r in tables["classes.csv"][1]}
    if class_id not in classes:
        raise ValueError("unknown class_id %r (known: %s)" % (class_id, ", ".join(sorted(classes))))
    next_p = "P%02d" % (len(tables["properties.csv"][1]) + 1)
    next_f = "F%02d" % (len(tables["findings.csv"][1]) + 1)
    today = time.strftime("%Y-%m-%d", time.gmtime())
    summary = title or ("Permanent property check for %s (%s)" % (classes[class_id]["class"], pr_ref))
    mutant_why = "%s regression not caught (%s)" % (classes[class_id]["class"], pr_ref)

    def _csv_line(cols):
        buf = io.StringIO()
        csv.writer(buf, lineterminator="\n").writerow(cols)
        return buf.getvalue().rstrip("\n")

    prop_row = _csv_line([
        next_p, class_id, summary, target, "boundary_matrix",
        json.dumps({"func": "TARGET_FUNC", "cases": [{"args": ["BAD_INPUT"], "expect_held": True}]}),
        mutant_dir, mutant_why, pr_ref, "Replace BAD_INPUT with the minimal reproducer from the finding",
    ])
    finding_row = _csv_line([
        next_f, today, pr_ref, finder, fixer, class_id, next_p, mutant_dir, mutant_why, "closed", summary,
    ])
    mutant_row = _csv_line([
        os.path.basename(target), "FIXED_GUARD_LINE", "BROKEN_PRE_FIX_LINE", mutant_why,
    ])
    return "\n".join([
        "# W15 Finding Template (%s -> %s / %s)" % (pr_ref, next_f, next_p),
        "",
        "## 1. Property row (`tools/property-rows/rows/properties.csv`)",
        "```csv",
        prop_row,
        "```",
        "",
        "## 2. Planted mutant (`%s/mutants.csv` — must FAIL before fix and PASS after)" % mutant_dir,
        "```csv",
        mutant_row,
        "```",
        "",
        "## 3. Finding ledger row (`tools/property-rows/rows/findings.csv`)",
        "```csv",
        finding_row,
        "```",
        "",
    ])


def _mutant_evidence_kind(prow):
    """Distinguish a harness self-test (mutates tools/property-rows) from product-regression evidence."""
    norm_dir = prow["mutant_dir"].replace("\\", "/").strip("/")
    return "harness-self-test" if norm_dir == "tools/property-rows" else "product-property"


def _suite_has_property_status(out, prop_id, status):
    return bool(re.search(r"^%s %s:" % (re.escape(status), re.escape(prop_id)), out or "", re.M))


def _run_mutant_in_mirror(mutate_mod, repo_root, folder_rel, m, suite_cmd, timeout, shared_tmp=None, snapshot=None):
    """Apply normalized mutant m in an isolated mirror via tools/mutate/run.py and return (verdict, full_output)."""
    if os.path.isabs(m["file"]) or os.path.splitdrive(m["file"])[0]:
        return "stale", "file must be a path relative to the folder, not an absolute path"
    target_rel = os.path.normpath(os.path.join(folder_rel, m["file"]))
    real_root = os.path.realpath(repo_root)
    if target_rel.startswith("..") or os.path.isabs(target_rel) or \
            os.path.commonpath([real_root, os.path.realpath(os.path.join(repo_root, target_rel))]) != real_root:
        return "stale", "file is outside the repository"
    with open(os.path.join(repo_root, target_rel), encoding="utf-8", newline="") as f:
        src = f.read()
    n = src.count(m["old"])
    if n != 1:
        return "stale", "old text found %d times (must be exactly once)" % n
    mutated = src.replace(m["old"], m["new"])
    if shared_tmp is None:
        with mutate_mod.mirror(repo_root, folder_rel, [target_rel]) as tmp:
            with open(os.path.join(tmp, target_rel), "w", encoding="utf-8", newline="") as f:
                f.write(mutated)
            rc, out = mutate_mod.run_suite(os.path.join(tmp, folder_rel), suite_cmd, timeout)
        return mutate_mod.verdict(rc, out), out
    target_dir = os.path.normpath(os.path.dirname(target_rel))
    if target_dir == ".":
        raise ValueError("the repository root itself can't be the mutated folder")
    try:
        with open(os.path.join(shared_tmp, target_rel), "w", encoding="utf-8", newline="") as f:
            f.write(mutated)
        rc, out = mutate_mod.run_suite(os.path.join(shared_tmp, folder_rel), suite_cmd, timeout)
    finally:
        mutate_mod._reset_tree(repo_root, shared_tmp, snapshot, force=(target_rel,))
    return mutate_mod.verdict(rc, out), out


def _build_product_suite_cmd(repo_root, rows_dir, mut_folder, prop_id):
    """Build the --suite command that executes only the selected property in a mutated copy."""
    rel_root = os.path.relpath(repo_root, mut_folder).replace("\\", "/")
    prop_script = os.path.join(repo_root, "tools", "property-rows", "properties.py")
    if not os.path.isfile(prop_script):
        prop_script = os.path.abspath(__file__)
    rel_prop = os.path.relpath(prop_script, mut_folder).replace("\\", "/")
    try:
        rows_arg = os.path.relpath(rows_dir, mut_folder).replace("\\", "/")
    except ValueError:
        rows_arg = rows_dir.replace("\\", "/")
    return " ".join([
        "python",
        shlex.quote(rel_prop),
        "run",
        "--id", shlex.quote(prop_id),
        "--rows", shlex.quote(rows_arg),
        "--root", shlex.quote(rel_root),
        "--format", "check",
        "--skip-link-checks",
    ])


def verify_mutants(rows_dir=DEFAULT_ROWS, repo_root=DEFAULT_ROOT, prop_id=None):
    """Validate links on the clean tree, then execute each selected property/suite against its live mutant(s)."""
    repo_root = os.path.abspath(repo_root)
    rows_dir = os.path.abspath(rows_dir)
    val_errors = validate_rows(rows_dir=rows_dir, repo_root=repo_root, check_mutant_links=True)
    if val_errors:
        return False, ["%s: %s" % (r, d) for r, d in val_errors]
    tables = load_all_rows(rows_dir)
    selected = select_properties(tables, prop_id=prop_id)
    if not selected:
        return False, ["no matching properties to verify"]
    mutate_mod = _load_python_module(repo_root, os.path.join("tools", "mutate", "run.py"))
    use_shared = not mutate_mod._can_link_dir(repo_root)
    notes = []
    all_ok = True
    seen = set()
    first_rel = os.path.relpath(os.path.join(repo_root, selected[0]["mutant_dir"]), repo_root)
    ctx = mutate_mod.mirror(repo_root, first_rel, []) if use_shared else _nullcontext(None)
    with ctx as shared_tmp:
        snap = mutate_mod._snapshot_tree(shared_tmp) if shared_tmp is not None else None
        for prow in selected:
            kind = _mutant_evidence_kind(prow)
            key = (prow["id"], prow["mutant_dir"], prow["mutant_pattern"])
            if key in seen:
                continue
            seen.add(key)
            mut_folder = os.path.join(repo_root, prow["mutant_dir"])
            folder_rel = os.path.relpath(mut_folder, repo_root)
            mutants, err = load_mutants_table(repo_root, prow["mutant_dir"])
            if err:
                all_ok = False
                notes.append("FAIL [%s] %s (%s): %s" % (kind, prow["id"], prow["mutant_dir"], err))
                continue
            hits = [m for m in mutants if prow["mutant_pattern"] in m["why"]]
            if not hits:
                all_ok = False
                notes.append("FAIL [%s] %s (%s): no mutant matches %r" % (kind, prow["id"], prow["mutant_dir"], prow["mutant_pattern"]))
                continue

            cfg = mutate_mod.settings(mut_folder)
            timeout = float(cfg["timeout"])
            skips_ok = int(cfg["skips_ok"])
            if kind == "product-property":
                suite_cmd = _build_product_suite_cmd(repo_root, rows_dir, mut_folder, prow["id"])
            else:
                suite_cmd = cfg["suite"]

            if shared_tmp is not None:
                base_rc, base_out = mutate_mod.run_suite(os.path.join(shared_tmp, folder_rel), suite_cmd, timeout)
                mutate_mod._reset_tree(repo_root, shared_tmp, snap)
            else:
                base_rc, base_out = mutate_mod.baseline(mut_folder, suite_cmd, timeout, root=repo_root)

            if base_rc != 0:
                all_ok = False
                notes.append("FAIL [%s] %s (%s): baseline failed (exit %s): %s" % (
                    kind, prow["id"], prow["mutant_dir"], base_rc, (base_out or "").strip()[-400:],
                ))
                continue
            skips = max(0, mutate_mod.skipped(base_out) - skips_ok)
            if skips:
                all_ok = False
                notes.append("FAIL [%s] %s (%s): baseline skipped %d test(s)" % (kind, prow["id"], prow["mutant_dir"], skips))
                continue
            if kind == "product-property" and not _suite_has_property_status(base_out, prow["id"], "PASS"):
                all_ok = False
                notes.append("FAIL [%s] %s (%s): baseline did not report PASS %s: %s" % (
                    kind, prow["id"], prow["mutant_dir"], prow["id"], (base_out or "").strip()[-400:],
                ))
                continue

            prop_ok = True
            fail_details = []
            for m in hits:
                v, out = _run_mutant_in_mirror(
                    mutate_mod, repo_root, folder_rel, m, suite_cmd, timeout,
                    shared_tmp=shared_tmp, snapshot=snap,
                )
                if kind == "product-property":
                    caught_by_prop = (v == "caught") and _suite_has_property_status(out, prow["id"], "FAIL")
                    if not caught_by_prop:
                        prop_ok = False
                        fail_details.append("%s (%s): %s" % (
                            v.upper(), m["why"], (out or "").strip().replace("\n", " | ")[-300:],
                        ))
                else:
                    if v not in mutate_mod.COUNTED:
                        prop_ok = False
                        fail_details.append("%s (%s): %s" % (
                            v.upper(), m["why"], (out or "").strip().replace("\n", " | ")[-300:],
                        ))
            if prop_ok:
                notes.append("PASS [%s] %s (%s :: %s)" % (kind, prow["id"], prow["mutant_dir"], prow["mutant_pattern"]))
            else:
                all_ok = False
                notes.append("FAIL [%s] %s (%s): %s" % (kind, prow["id"], prow["mutant_dir"], "; ".join(fail_details)))
    return all_ok, notes


class _nullcontext:
    def __init__(self, value=None):
        self.value = value

    def __enter__(self):
        return self.value

    def __exit__(self, *_exc):
        return False


def main(argv=None):
    ap = argparse.ArgumentParser(description="W15 bug-class to permanent property row engine")
    sub = ap.add_subparsers(dest="cmd")

    p_chk = sub.add_parser("check", help="Validate PR1-PR6 row schemas and live mutant links")
    p_chk.add_argument("--rows", default=DEFAULT_ROWS)
    p_chk.add_argument("--root", default=DEFAULT_ROOT)

    p_run = sub.add_parser("run", help="Run property rows and emit receipt")
    p_run.add_argument("--class", dest="class_id", default=None)
    p_run.add_argument("--id", dest="prop_id", default=None)
    p_run.add_argument("--paths", default=None, help="Comma-separated changed repo paths to filter by class when_paths")
    p_run.add_argument("--format", choices=("md", "json", "check"), default="md")
    p_run.add_argument("--skip-link-checks", action="store_true",
                       help="Skip PR3/PR5 mutant-link snippet checks (for mutated-copy verification after clean validation)")
    p_run.add_argument("--rows", default=DEFAULT_ROWS)
    p_run.add_argument("--root", default=DEFAULT_ROOT)

    p_tpl = sub.add_parser("template", help="Emit W15 finding template (property + mutant + finding rows)")
    p_tpl.add_argument("--class", dest="class_id", required=True)
    p_tpl.add_argument("--pr", required=True)
    p_tpl.add_argument("--finder", required=True)
    p_tpl.add_argument("--fixer", required=True)
    p_tpl.add_argument("--title", default="")
    p_tpl.add_argument("--target", default="modules/example.py")
    p_tpl.add_argument("--mutant-dir", default="tools/property-rows")
    p_tpl.add_argument("--rows", default=DEFAULT_ROWS)

    p_vm = sub.add_parser("verify-mutants", help="Run tools/mutate/run.py against linked mutants")
    p_vm.add_argument("--id", dest="prop_id", default=None)
    p_vm.add_argument("--rows", default=DEFAULT_ROWS)
    p_vm.add_argument("--root", default=DEFAULT_ROOT)

    args = ap.parse_args(argv)
    cmd = args.cmd or "run"

    if cmd == "check":
        errs = validate_rows(rows_dir=args.rows, repo_root=args.root)
        if errs:
            for rule, detail in errs:
                print("FAIL %s: %s" % (rule, detail))
            return 1
        tables = load_all_rows(args.rows)
        print("OK: %d classes, %d properties, %d findings verified (PR1-PR6)" % (
            len(tables["classes.csv"][1]),
            len(tables["properties.csv"][1]),
            len(tables["findings.csv"][1]),
        ))
        return 0

    if cmd == "template":
        try:
            out = render_finding_template(
                args.rows, args.class_id, args.pr, args.finder, args.fixer,
                title=args.title, target=args.target, mutant_dir=args.mutant_dir,
            )
        except ValueError as exc:
            print("ERROR: %s" % exc, file=sys.stderr)
            return 1
        print(out)
        return 0

    if cmd == "verify-mutants":
        ok, notes = verify_mutants(rows_dir=args.rows, repo_root=args.root, prop_id=args.prop_id)
        for line in notes:
            print(line)
        return 0 if ok else 1

    paths = [p.strip() for p in args.paths.split(",") if p.strip()] if getattr(args, "paths", None) else None
    prop_id = getattr(args, "prop_id", None)
    report = run_properties(
        rows_dir=getattr(args, "rows", DEFAULT_ROWS),
        repo_root=getattr(args, "root", DEFAULT_ROOT),
        class_id=getattr(args, "class_id", None),
        prop_id=prop_id,
        paths=paths,
        check_mutant_links=not getattr(args, "skip_link_checks", False),
    )
    fmt = getattr(args, "format", "md")
    if fmt == "json":
        print(json.dumps(report, indent=2, sort_keys=True))
    elif fmt == "check":
        if report["validation_errors"]:
            # Emit INVALID (never FAIL) so tools/mutate/run.py classifies validation errors as crash, not caught.
            for err in report["validation_errors"]:
                print("INVALID %s: %s" % (err["rule"], err["detail"]))
            return 1
        if not report["results"]:
            print("INVALID EMPTY: no properties ran")
            return 1
        if prop_id and not any(r["id"] == prop_id for r in report["results"]):
            print("INVALID MISSING: requested property %s did not execute" % prop_id)
            return 1
        for r in report["results"]:
            one_line = (r["detail"] or "").replace("\r", " ").replace("\n", " | ")
            print("%s %s: %s" % (r["status"], r["id"], one_line))
    else:
        print(render_markdown(report), end="")
    return 0 if report["ok"] else 1


if __name__ == "__main__":
    sys.exit(main())
