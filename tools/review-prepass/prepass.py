#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
# DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
"""Review pre-pass (W04): one row-driven command runs every deterministic PR check and prints a review header.

Everything checked is driven by rows beside this script (data first, code last):
  rows/checks.csv           ordered deterministic checks (git, syntax, hygiene, csv, tests, mutants, ratchets)
  rows/suites.csv           path-glob -> test suite and optional mutant folder routes
  rows/hygiene.csv          diff-scoped security and portability hygiene rules (added lines + touched file bytes)
  rows/csv_rules.csv        structural and primary-key rules for touched CSV files
  rows/ai_edges.csv         non-deterministic AI-edge questions handed off to the reviewer by touched path
  rows/header_sections.csv  ordered sections for the rendered Markdown review header

Usage:
  python tools/review-prepass/prepass.py [run] [--base REF] [--head REF] [--root DIR]
                                         [--format md|json] [--out FILE] [--dry-run]
                                         [--only ID,...] [--skip ID,...] [--no-mutants] [--allow-skips]
  python tools/review-prepass/prepass.py check [--rows DIR]

Exit 0 when no blocking check fails (or on check pass); exit 1 on any blocking failure.
Standard library only.
"""
import argparse
import codecs
import csv
import fnmatch
import hashlib
import io
import json
import os
import re
import shlex
import subprocess
import sys
import time
import warnings

HERE = os.path.dirname(os.path.abspath(__file__))
DEFAULT_ROWS = os.path.join(HERE, "rows")
NO_WINDOW = getattr(subprocess, "CREATE_NO_WINDOW", 0)

TEST_FILE_RE = re.compile(r"(^|/)(test_[^/]*|[^/]*[._]test\.[a-z]+|mutat[^/]*|e2e\.js)$")
HUNK_RE = re.compile(r"^@@ -(\d+)(?:,(\d+))? \+(\d+)(?:,(\d+))? @@")
SKIP_RE = re.compile(r"skipped=(\d+)|(\d+) skipped")

ROW_SCHEMAS = {
    "checks.csv": ["id", "order", "category", "kind", "title", "command", "when_paths", "blocks", "timeout", "why"],
    "suites.csv": ["id", "path_glob", "test_cmd", "cwd", "mutant_dir", "warn_strict", "why"],
    "hygiene.csv": ["id", "category", "severity", "scope", "applies_to", "match", "unless", "skip_paths",
                    "tests_count", "why"],
    "csv_rules.csv": ["id", "path_glob", "key_col", "allow_empty_key", "require_lf", "why"],
    "ai_edges.csv": ["id", "path_glob", "deterministic_covered", "ai_edge_focus", "why"],
    "header_sections.csv": ["id", "order", "section", "title", "show_when", "why"],
}
VALID_KINDS = {"git_meta", "syntax_warn", "diff_hygiene", "csv_integrity", "path_tests", "path_mutants", "repo_tool"}
VALID_SEVERITIES = {"block", "warn", "info"}
VALID_SCOPES = {"added_line", "file_bytes"}
VALID_SHOW_WHEN = {"always", "on_findings"}


def load_table(rows_dir, name):
    path = os.path.join(rows_dir, name)
    with open(path, newline="", encoding="utf-8") as fh:
        reader = csv.reader(fh)
        header = next(reader, [])
        rows = [dict(zip(header, r)) for r in reader if any(cell.strip() for cell in r)]
    return header, rows


def load_all_rows(rows_dir=DEFAULT_ROWS):
    return {name: load_table(rows_dir, name) for name in ROW_SCHEMAS}


def validate_rows(rows_dir=DEFAULT_ROWS):
    """Check every CSV table in rows_dir for schema, uniqueness, enums, and regex validity."""
    errors = []
    for name, expected_head in ROW_SCHEMAS.items():
        path = os.path.join(rows_dir, name)
        if not os.path.isfile(path):
            errors.append("missing row table: %s" % name)
            continue
        with open(path, "rb") as fh:
            raw = fh.read()
        if b"\r\n" in raw:
            errors.append("%s contains CRLF line endings" % name)
        head, rows = load_table(rows_dir, name)
        if head != expected_head:
            errors.append("%s header is %r, expected %r" % (name, head, expected_head))
            continue
        seen_ids = set()
        for idx, row in enumerate(rows, 2):
            rid = (row.get("id") or "").strip()
            if not rid:
                errors.append("%s:%d empty id" % (name, idx))
            elif rid in seen_ids:
                errors.append("%s:%d duplicate id %r" % (name, idx, rid))
            seen_ids.add(rid)
            if len((row.get("why") or "").split()) < 4:
                errors.append("%s:%d (%s) why must be at least 4 words" % (name, idx, rid))
            if name == "checks.csv":
                if row["kind"] not in VALID_KINDS:
                    errors.append("checks.csv:%d (%s) unknown kind %r" % (idx, rid, row["kind"]))
                if row["blocks"] not in ("yes", "no"):
                    errors.append("checks.csv:%d (%s) blocks must be yes or no" % (idx, rid))
                for num_col in ("order", "timeout"):
                    if not row[num_col].isdigit():
                        errors.append("checks.csv:%d (%s) %s must be integer" % (idx, rid, num_col))
                if row["kind"] == "repo_tool" and not row["command"].strip():
                    errors.append("checks.csv:%d (%s) repo_tool requires command" % (idx, rid))
            elif name == "hygiene.csv":
                if row["severity"] not in VALID_SEVERITIES:
                    errors.append("hygiene.csv:%d (%s) unknown severity %r" % (idx, rid, row["severity"]))
                if row["scope"] not in VALID_SCOPES:
                    errors.append("hygiene.csv:%d (%s) unknown scope %r" % (idx, rid, row["scope"]))
                if row["tests_count"] not in ("yes", "no"):
                    errors.append("hygiene.csv:%d (%s) tests_count must be yes or no" % (idx, rid))
                if row["scope"] == "added_line":
                    for col in ("match", "unless"):
                        pat = row[col]
                        if pat:
                            try:
                                re.compile(pat)
                            except re.error as exc:
                                errors.append("hygiene.csv:%d (%s) invalid %s regex: %s" % (idx, rid, col, exc))
                elif row["match"] != "__UTF8_CHECK__":
                    try:
                        re.compile(_unescape_bytes(row["match"]))
                    except (re.error, ValueError) as exc:
                        errors.append("hygiene.csv:%d (%s) invalid byte pattern: %s" % (idx, rid, exc))
            elif name == "csv_rules.csv":
                if row.get("allow_empty_key") not in ("yes", "no"):
                    errors.append("csv_rules.csv:%d (%s) allow_empty_key must be yes or no" % (idx, rid))
                if row.get("require_lf") not in ("yes", "no"):
                    errors.append("csv_rules.csv:%d (%s) require_lf must be yes or no" % (idx, rid))
            elif name == "header_sections.csv":
                if row["show_when"] not in VALID_SHOW_WHEN:
                    errors.append("header_sections.csv:%d (%s) unknown show_when %r" % (idx, rid, row["show_when"]))
                if not row["order"].isdigit():
                    errors.append("header_sections.csv:%d (%s) order must be integer" % (idx, rid))
    return errors


def _unescape_bytes(pattern):
    """Turn ASCII escapes like \\r, \\n, \\xef into a raw bytes regex pattern."""
    return codecs.escape_decode(pattern.encode("ascii"))[0]


def path_matches(rel_path, pattern_spec):
    """Return True if rel_path matches any |-separated glob (full path or basename)."""
    norm = rel_path.replace("\\", "/")
    base = norm.rsplit("/", 1)[-1]
    for pat in (pattern_spec or "").split("|"):
        p = pat.strip()
        if not p:
            continue
        if p == "*":
            return True
        if "/" in p:
            if fnmatch.fnmatch(norm, p):
                return True
        elif fnmatch.fnmatch(base, p) or fnmatch.fnmatch(norm, p):
            return True
    return False


def any_path_matches(paths, pattern_spec):
    if (pattern_spec or "").strip() == "*":
        return True
    return any(path_matches(p, pattern_spec) for p in paths)


def run_git(root, *args, timeout=30):
    try:
        proc = subprocess.run(
            ["git", "-c", "core.quotePath=false", "-C", root] + list(args),
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=timeout,
            creationflags=NO_WINDOW,
        )
        return proc.returncode, proc.stdout, proc.stderr
    except (OSError, subprocess.SubprocessError) as exc:
        return 127, "", str(exc)


def detect_repo_root(start=None):
    target = os.path.abspath(start or os.getcwd())
    rc, out, _ = run_git(target, "rev-parse", "--show-toplevel")
    return os.path.abspath(out.strip()) if rc == 0 and out.strip() else target


def detect_base_ref(root, requested=None):
    if requested:
        rc, out, err = run_git(root, "rev-parse", "--verify", "--quiet", requested + "^{commit}")
        if rc == 0 and out.strip():
            return requested, out.strip(), ""
        return requested, "", "unresolved --base ref %r: %s" % (requested, (err or "").strip() or "not a commit")
    for candidate in ("origin/master", "master", "origin/main", "main", "HEAD"):
        rc, out, _ = run_git(root, "rev-parse", "--verify", "--quiet", candidate + "^{commit}")
        if rc == 0 and out.strip():
            return candidate, out.strip(), ""
    return "", "", "could not resolve any default base ref (origin/master, master, origin/main, main, HEAD)"


def _parse_name_status_z(raw_out):
    """Parse `git diff --name-status -z` output without losing spaces, quotes, or Unicode."""
    tokens = raw_out.split("\x00")
    if tokens and tokens[-1] == "":
        tokens.pop()
    status_map = {}
    i = 0
    while i < len(tokens):
        code = tokens[i]
        i += 1
        if not code:
            continue
        if code[0] in ("R", "C"):
            if i + 1 < len(tokens):
                rel = tokens[i + 1].replace("\\", "/")
                status_map[rel] = code
            i += 2
        else:
            if i < len(tokens):
                rel = tokens[i].replace("\\", "/")
                status_map[rel] = code
            i += 1
    return status_map


def collect_git_context(root, base_arg=None, head_arg=None):
    """Collect exact base/head SHAs, merge-base, changed file status, added lines, and merge-tree status."""
    errors = []
    base_ref, base_sha, base_err = detect_base_ref(root, base_arg)
    if base_err:
        errors.append(base_err)

    worktree_mode = head_arg is None or head_arg.upper() == "WORKTREE"
    head_query = "HEAD^{commit}" if worktree_mode else (head_arg + "^{commit}")
    rc_h, head_sha_out, head_err = run_git(root, "rev-parse", "--verify", "--quiet", head_query)
    head_sha = head_sha_out.strip() if rc_h == 0 and head_sha_out.strip() else ""
    if not head_sha:
        label = "HEAD" if worktree_mode else ("--head ref %r" % head_arg)
        errors.append("unresolved %s: %s" % (label, (head_err or "").strip() or "not a commit"))

    rc_cur, cur_head_out, _ = run_git(root, "rev-parse", "--verify", "--quiet", "HEAD^{commit}")
    cur_head = cur_head_out.strip() if rc_cur == 0 else ""
    rc_br, branch_out, _ = run_git(root, "rev-parse", "--abbrev-ref", "HEAD")
    branch_name = branch_out.strip() if rc_br == 0 else ""

    merge_base = ""
    if base_sha and head_sha:
        rc_mb, mb_out, _ = run_git(root, "merge-base", base_sha, head_sha)
        if rc_mb == 0:
            merge_base = mb_out.strip()
    diff_base = merge_base or base_sha

    status_map = {}
    if base_sha and head_sha:
        if worktree_mode:
            rc_ns, ns_out, ns_err = run_git(root, "diff", "--name-status", "-z", diff_base)
        else:
            rc_ns, ns_out, ns_err = run_git(root, "diff", "--name-status", "-z", diff_base, head_sha)
        if rc_ns == 0:
            status_map.update(_parse_name_status_z(ns_out))
        else:
            errors.append("failed to collect changed files: %s" % ((ns_err or ns_out).strip() or "git diff exit %d" % rc_ns))

    untracked = []
    dirty = False
    rc_st, st_out, st_err = run_git(root, "status", "--porcelain", "-z")
    if rc_st == 0:
        dirty = bool(st_out)
    else:
        errors.append("failed to read git status: %s" % ((st_err or st_out).strip() or "git status exit %d" % rc_st))
    if worktree_mode and not errors:
        rc_un, un_out, un_err = run_git(root, "ls-files", "--others", "--exclude-standard", "-z")
        if rc_un == 0:
            for item in un_out.split("\x00"):
                rel = item.replace("\\", "/")
                if rel:
                    untracked.append(rel)
                    status_map.setdefault(rel, "?")
        else:
            errors.append("failed to list untracked files: %s" % ((un_err or un_out).strip() or "git ls-files exit %d" % rc_un))

    changed = sorted(status_map)
    live_files = sorted(p for p, code in status_map.items() if not code.startswith("D"))
    deleted_files = sorted(p for p, code in status_map.items() if code.startswith("D"))

    # Parse added lines from unified diff with zero context
    added_lines = {}
    if base_sha and head_sha:
        if worktree_mode:
            rc_df, df_out, df_err = run_git(
                root, "diff", "-U0", "--no-color", "--no-ext-diff", "--src-prefix=a/", "--dst-prefix=b/", diff_base
            )
        else:
            rc_df, df_out, df_err = run_git(
                root, "diff", "-U0", "--no-color", "--no-ext-diff", "--src-prefix=a/", "--dst-prefix=b/", diff_base, head_sha
            )
        if rc_df == 0:
            added_lines.update(parse_added_lines(df_out, known_paths=set(status_map)))
        else:
            errors.append("failed to collect diff hunks: %s" % ((df_err or df_out).strip() or "git diff exit %d" % rc_df))
    if worktree_mode and not errors:
        for rel in untracked:
            full = os.path.join(root, rel)
            if os.path.isfile(full):
                with open(full, "rb") as fh:
                    raw = fh.read()
                if b"\x00" not in raw:
                    text = raw.decode("utf-8", errors="replace")
                    added_lines[rel] = [(i, ln) for i, ln in enumerate(text.splitlines(), 1)]

    # Merge-tree cleanliness against base_sha (only meaningful when comparing commits)
    merge_clean = "unavailable"
    merge_conflicts = []
    merge_unavailable_reason = ""
    if base_sha and head_sha:
        if base_sha == head_sha:
            merge_clean = "clean (same commit)"
        else:
            rc_mt, mt_out, mt_err = run_git(root, "merge-tree", "--write-tree", base_sha, head_sha)
            if rc_mt == 0:
                merge_clean = "clean"
            elif rc_mt == 1:
                merge_clean = "CONFLICT"
                for ln in (mt_out + "\n" + mt_err).splitlines():
                    if "CONFLICT" in ln:
                        merge_conflicts.append(ln.strip())
            else:
                merge_clean = "unavailable"
                merge_unavailable_reason = (mt_err or mt_out).strip() or ("git merge-tree exit %d" % rc_mt)
    else:
        merge_unavailable_reason = "base or head commit did not resolve"

    head_mismatch = (not worktree_mode) and bool(head_sha) and bool(cur_head) and (head_sha != cur_head)

    return {
        "root": root,
        "base_ref": base_ref,
        "base_sha": base_sha,
        "head_ref": "WORKTREE" if worktree_mode else head_arg,
        "head_sha": head_sha,
        "branch": branch_name,
        "merge_base": merge_base,
        "worktree_mode": worktree_mode,
        "worktree_dirty": dirty,
        "head_mismatch": head_mismatch,
        "errors": errors,
        "status_map": status_map,
        "changed_files": changed,
        "live_files": live_files,
        "deleted_files": deleted_files,
        "untracked_files": untracked,
        "added_lines": added_lines,
        "merge_clean": merge_clean,
        "merge_conflicts": merge_conflicts,
        "merge_unavailable_reason": merge_unavailable_reason,
    }


def parse_added_lines(diff_text, known_paths=None):
    """Extract {rel_path: [(new_lineno, line_text), ...]} from unified `git diff` output.

    Tracks hunk line counts (`@@ -a,b +c,d @@`) so added/deleted/context lines inside a hunk
    (such as JS `++ counter;` rendered as `+++ counter;` or `++counter;` rendered as `+++counter;`)
    are never misinterpreted as file or hunk headers.
    """
    out = {}
    cur_file = None
    cur_line = 0
    old_rem = 0
    new_rem = 0
    lines = diff_text.split("\n")
    if lines and lines[-1] == "":
        lines.pop()
    for raw in lines:
        if raw.endswith("\r"):
            raw = raw[:-1]
        if old_rem > 0 or new_rem > 0:
            if raw.startswith("+") and new_rem > 0:
                if cur_file is not None:
                    out.setdefault(cur_file, []).append((cur_line, raw[1:]))
                cur_line += 1
                new_rem -= 1
                continue
            if raw.startswith("-") and old_rem > 0:
                old_rem -= 1
                continue
            if raw.startswith(" "):
                if old_rem > 0:
                    old_rem -= 1
                if new_rem > 0:
                    new_rem -= 1
                cur_line += 1
                continue
            if raw.startswith("\\"):
                continue
            # Malformed/truncated hunk fallback: reset hunk state and parse line as header.
            old_rem = 0
            new_rem = 0
        if raw.startswith("diff --git "):
            cur_file = None
        elif raw.startswith("+++ "):
            target = raw[4:]
            if target == "/dev/null":
                cur_file = None
            else:
                if target.startswith("b/"):
                    target = target[2:]
                if known_paths is not None and target not in known_paths and target.endswith("\t"):
                    trimmed = target.rstrip("\t")
                    if trimmed in known_paths:
                        target = trimmed
                cur_file = target.replace("\\", "/")
        elif raw.startswith("@@ "):
            m = HUNK_RE.match(raw)
            if m:
                old_rem = int(m.group(2)) if m.group(2) is not None else 1
                cur_line = int(m.group(3))
                new_rem = int(m.group(4)) if m.group(4) is not None else 1
    return out


def read_target_bytes(ctx, rel_path):
    """Read exact bytes of a touched file from disk (WORKTREE mode) or git show (every explicit commit)."""
    if ctx["worktree_mode"]:
        full = os.path.join(ctx["root"], rel_path)
        if os.path.isfile(full):
            with open(full, "rb") as fh:
                return fh.read()
        return None
    if not ctx["head_sha"]:
        return None
    proc = subprocess.run(
        ["git", "-c", "core.quotePath=false", "-C", ctx["root"], "show", "%s:%s" % (ctx["head_sha"], rel_path)],
        capture_output=True,
        timeout=30,
        creationflags=NO_WINDOW,
    )
    return proc.stdout if proc.returncode == 0 else None


def check_syntax_warnings(ctx):
    """Compile every touched Python file with SyntaxWarning elevated to error."""
    findings = []
    py_files = [p for p in ctx["live_files"] if p.endswith(".py")]
    if not py_files:
        return "n/a", "no touched Python files", []
    for rel in py_files:
        raw = read_target_bytes(ctx, rel)
        if raw is None:
            findings.append({"severity": "block", "rule": "C02", "path": rel, "line": 0,
                             "detail": "unreadable live Python file (missing on disk or blob unavailable)"})
            continue
        try:
            src = raw.decode("utf-8")
        except UnicodeDecodeError as exc:
            findings.append({"severity": "block", "rule": "C02", "path": rel, "line": 0,
                             "detail": "non-UTF-8 Python file: %s" % exc})
            continue
        with warnings.catch_warnings(record=True) as caught:
            warnings.simplefilter("always", SyntaxWarning)
            try:
                compile(src, rel, "exec")
            except SyntaxError as err:
                findings.append({"severity": "block", "rule": "C02", "path": rel, "line": err.lineno or 0,
                                 "detail": "SyntaxError: %s" % err.msg})
                continue
        for w in caught:
            if issubclass(w.category, SyntaxWarning):
                findings.append({"severity": "block", "rule": "C02", "path": rel, "line": w.lineno or 0,
                                 "detail": "SyntaxWarning: %s" % w.message})
    status = "FAIL" if findings else "PASS"
    detail = "%d/%d Python files clean" % (len(py_files) - len({f["path"] for f in findings}), len(py_files))
    return status, detail, findings


def check_diff_hygiene(ctx, hygiene_rows):
    """Run diff-scoped added-line rules and touched-file byte rules from rows/hygiene.csv."""
    findings = []
    if not ctx["live_files"]:
        return "n/a", "no touched live files", []
    # 1) Added-line rules
    added_rules = [r for r in hygiene_rows if r["scope"] == "added_line"]
    for rel, lines in sorted(ctx["added_lines"].items()):
        if rel not in ctx["live_files"]:
            continue
        is_test = bool(TEST_FILE_RE.search(rel))
        for rule in added_rules:
            if rule["tests_count"] == "no" and is_test:
                continue
            if rule["skip_paths"] and path_matches(rel, rule["skip_paths"]):
                continue
            if not path_matches(rel, rule["applies_to"]):
                continue
            pat = re.compile(rule["match"])
            unless = re.compile(rule["unless"]) if rule["unless"] else None
            for lineno, text in lines:
                if pat.search(text) and not (unless and unless.search(text)):
                    findings.append({
                        "severity": rule["severity"],
                        "rule": rule["id"],
                        "path": rel,
                        "line": lineno,
                        "detail": "%s — %s" % (rule["why"], text.strip()[:100]),
                    })

    # 2) File-byte rules
    byte_rules = [r for r in hygiene_rows if r["scope"] == "file_bytes"]
    for rel in ctx["live_files"]:
        raw = read_target_bytes(ctx, rel)
        if raw is None:
            findings.append({
                "severity": "block",
                "rule": "C03",
                "path": rel,
                "line": 0,
                "detail": "unreadable live file (missing on disk or blob unavailable)",
            })
            continue
        is_test = bool(TEST_FILE_RE.search(rel))
        for rule in byte_rules:
            if rule["tests_count"] == "no" and is_test:
                continue
            if rule["skip_paths"] and path_matches(rel, rule["skip_paths"]):
                continue
            if not path_matches(rel, rule["applies_to"]):
                continue
            if rule["match"] == "__UTF8_CHECK__":
                try:
                    raw.decode("utf-8")
                except UnicodeDecodeError as exc:
                    findings.append({
                        "severity": rule["severity"],
                        "rule": rule["id"],
                        "path": rel,
                        "line": 0,
                        "detail": "%s (byte %d)" % (rule["why"], exc.start),
                    })
            else:
                bpat = re.compile(_unescape_bytes(rule["match"]))
                if bpat.search(raw):
                    findings.append({
                        "severity": rule["severity"],
                        "rule": rule["id"],
                        "path": rel,
                        "line": 0,
                        "detail": rule["why"],
                    })

    blockers = [f for f in findings if f["severity"] == "block"]
    warns = [f for f in findings if f["severity"] == "warn"]
    if blockers:
        status = "FAIL"
    elif warns:
        status = "WARN"
    else:
        status = "PASS"
    detail = "%d block, %d warn across %d files" % (len(blockers), len(warns), len(ctx["live_files"]))
    return status, detail, findings


def check_csv_integrity(ctx, csv_rules):
    """Validate every touched CSV file for UTF-8, header uniqueness, uniform column count, and primary keys."""
    csv_files = [p for p in ctx["live_files"] if p.endswith(".csv")]
    if not csv_files:
        return "n/a", "no touched CSV files", []
    findings = []
    for rel in csv_files:
        raw = read_target_bytes(ctx, rel)
        if raw is None:
            findings.append({"severity": "block", "rule": "C04", "path": rel, "line": 0,
                             "detail": "unreadable live CSV file (missing on disk or blob unavailable)"})
            continue
        matched = [r for r in csv_rules if path_matches(rel, r["path_glob"])]
        if any(r["require_lf"] == "yes" for r in matched) and b"\r\n" in raw:
            findings.append({"severity": "block", "rule": "C04", "path": rel, "line": 0,
                             "detail": "CRLF found in LF-required CSV"})
        try:
            text = raw.decode("utf-8")
        except UnicodeDecodeError as exc:
            findings.append({"severity": "block", "rule": "C04", "path": rel, "line": 0,
                             "detail": "invalid UTF-8 at byte %d" % exc.start})
            continue
        rows = list(csv.reader(io.StringIO(text)))
        if not rows or not any(c.strip() for c in rows[0]):
            findings.append({"severity": "block", "rule": "C04", "path": rel, "line": 1,
                             "detail": "empty CSV header"})
            continue
        header = rows[0]
        if len(set(header)) != len(header):
            dups = sorted({h for h in header if header.count(h) > 1})
            findings.append({"severity": "block", "rule": "C04", "path": rel, "line": 1,
                             "detail": "duplicate header columns: %s" % ", ".join(dups)})
        expected_cols = len(header)
        for lineno, row in enumerate(rows[1:], 2):
            if not row:
                continue
            if len(row) != expected_cols:
                findings.append({"severity": "block", "rule": "C04", "path": rel, "line": lineno,
                                 "detail": "ragged row: %d columns, expected %d" % (len(row), expected_cols)})
        # Primary-key uniqueness for keyed rules
        for rule in matched:
            kcol = (rule.get("key_col") or "").strip()
            if not kcol:
                continue
            if kcol not in header:
                findings.append({"severity": "block", "rule": rule["id"], "path": rel, "line": 1,
                                 "detail": "missing key column %r" % kcol})
                continue
            kidx = header.index(kcol)
            seen = {}
            for lineno, row in enumerate(rows[1:], 2):
                if len(row) <= kidx:
                    continue
                val = row[kidx].strip()
                if not val and rule["allow_empty_key"] == "no":
                    findings.append({"severity": "block", "rule": rule["id"], "path": rel, "line": lineno,
                                     "detail": "empty key in column %r" % kcol})
                elif val:
                    if val in seen:
                        findings.append({"severity": "block", "rule": rule["id"], "path": rel, "line": lineno,
                                         "detail": "duplicate key %r in %r (first at line %d)" % (val, kcol, seen[val])})
                    else:
                        seen[val] = lineno
    status = "FAIL" if findings else "PASS"
    detail = "%d/%d CSV files valid" % (len(csv_files) - len({f["path"] for f in findings}), len(csv_files))
    return status, detail, findings


def _suite_covers_file(suites, rel):
    return any(rel in s["argv"] or rel in s["cmd"] for s in suites)


def route_suites_and_mutants(ctx, suite_rows):
    """Map touched files to explicit routes in rows/suites.csv plus auto-discovered local tests and mutants."""
    root = ctx["root"]
    changed = ctx["changed_files"]
    live = ctx["live_files"]
    suites = []
    seen_cmds = set()
    covered_dirs = set()
    mutant_dirs = []
    seen_mutants = set()

    routed_dirs = set()
    for row in suite_rows:
        matched_paths = [p for p in changed if path_matches(p, row["path_glob"])]
        if matched_paths:
            for p in matched_paths:
                routed_dirs.add(os.path.dirname(p))
            cmd = row["test_cmd"].strip()
            cwd = row["cwd"].strip() or "."
            if cmd:
                argv = shlex.split(cmd, posix=True)
                key = (tuple(argv), cwd)
                if key not in seen_cmds:
                    suites.append({"id": row["id"], "cmd": cmd, "argv": argv, "cwd": cwd, "source": "rows/suites.csv"})
                    seen_cmds.add(key)
                    m_disc = re.search(r"-s\s+([^\s]+)", cmd)
                    if m_disc:
                        covered_dirs.add(m_disc.group(1).rstrip("/"))
            mdir = (row.get("mutant_dir") or "").strip().rstrip("/")
            if mdir and mdir not in seen_mutants and os.path.isfile(os.path.join(root, mdir, "mutants.csv")):
                mutant_dirs.append({"dir": mdir, "source": "rows/suites.csv"})
                seen_mutants.add(mdir)

    # Auto-discover touched test_*.py, sibling test_<module>.py in any dir, or local test_*.py in unrouted dirs
    touched_dirs = sorted({os.path.dirname(p) for p in live})
    for rel in live:
        if not rel.endswith(".py"):
            continue
        parent = os.path.dirname(rel)
        base = os.path.basename(rel)
        if base.startswith("test_"):
            already = _suite_covers_file(suites, rel) or parent in covered_dirs
            if not already:
                argv = ["python", "-W", "error::SyntaxWarning", rel]
                key = (tuple(argv), ".")
                if key not in seen_cmds:
                    suites.append({"id": "auto", "cmd": shlex.join(argv), "argv": argv, "cwd": ".", "source": "auto-test-file"})
                    seen_cmds.add(key)
        else:
            sibling = (parent + "/" if parent else "") + "test_" + base
            if parent not in covered_dirs and not _suite_covers_file(suites, sibling):
                if os.path.isfile(os.path.join(root, sibling)):
                    argv = ["python", "-W", "error::SyntaxWarning", sibling]
                    key = (tuple(argv), ".")
                    if key not in seen_cmds:
                        suites.append({"id": "auto", "cmd": shlex.join(argv), "argv": argv, "cwd": ".", "source": "auto-sibling-test"})
                        seen_cmds.add(key)
    for d in touched_dirs:
        if not d or d in covered_dirs or d in routed_dirs:
            continue
        full_d = os.path.join(root, d)
        if not os.path.isdir(full_d):
            continue
        local_tests = sorted(f for f in os.listdir(full_d) if f.startswith("test_") and f.endswith(".py"))
        uncovered = [f for f in local_tests if not _suite_covers_file(suites, d + "/" + f)]
        if uncovered:
            argv = ["python", "-W", "error::SyntaxWarning", "-m", "unittest", "discover", "-s", d, "-p", "test_*.py"]
            key = (tuple(argv), ".")
            if key not in seen_cmds:
                suites.append({"id": "auto", "cmd": shlex.join(argv), "argv": argv, "cwd": ".", "source": "auto-dir"})
                seen_cmds.add(key)
                covered_dirs.add(d)

    # Auto-discover mutants.csv in any touched folder or ancestor inside repo
    for d in touched_dirs:
        cur = d
        while cur:
            if cur not in seen_mutants and os.path.isfile(os.path.join(root, cur, "mutants.csv")):
                mutant_dirs.append({"dir": cur, "source": "auto-mutants"})
                seen_mutants.add(cur)
            parent = os.path.dirname(cur)
            if parent == cur:
                break
            cur = parent

    return suites, mutant_dirs


def run_command_spec(cmd_spec, cwd, timeout, root_val=None):
    parts = list(cmd_spec) if isinstance(cmd_spec, (list, tuple)) else shlex.split(cmd_spec, posix=True)
    if root_val is not None:
        parts = [tok.replace("{root}", root_val) for tok in parts]
    if parts and parts[0] in ("python", "python3"):
        parts[0] = sys.executable
    env = os.environ.copy()
    env["PYTHONDONTWRITEBYTECODE"] = "1"
    existing_pp = env.get("PYTHONPATH", "")
    env["PYTHONPATH"] = cwd + (os.pathsep + existing_pp if existing_pp else "")
    t0 = time.monotonic()
    try:
        proc = subprocess.run(
            parts,
            cwd=cwd,
            env=env,
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=timeout,
            creationflags=NO_WINDOW,
        )
        elapsed = time.monotonic() - t0
        return proc.returncode, (proc.stdout or "").strip(), (proc.stderr or "").strip(), elapsed
    except subprocess.TimeoutExpired:
        return 124, "", "timed out after %ds" % timeout, float(timeout)
    except OSError as exc:
        return 127, "", str(exc), 0.0


def tail_line(stdout_text, stderr_text="", rc=0):
    primary = stdout_text if (rc == 0 and stdout_text) else (stderr_text or stdout_text)
    lines = [ln.strip() for ln in primary.splitlines() if ln.strip()]
    return lines[-1][:140] if lines else "(no output)"


def match_ai_edges(ctx, edge_rows):
    hits = []
    for row in edge_rows:
        if any_path_matches(ctx["changed_files"], row["path_glob"]):
            hits.append(row)
    return hits


def compute_receipt(ctx, results):
    """Canonical SHA-256 receipt over base/head SHAs, checkout state, touched file hashes, and check verdicts."""
    file_digests = {}
    for rel in ctx["changed_files"]:
        if rel in ctx["deleted_files"]:
            file_digests[rel] = "DELETED"
        else:
            raw = read_target_bytes(ctx, rel)
            file_digests[rel] = hashlib.sha256(raw).hexdigest()[:16] if raw is not None else "MISSING"
    payload = {
        "base_sha": ctx["base_sha"],
        "head_sha": ctx["head_sha"],
        "head_mismatch": ctx["head_mismatch"],
        "worktree_mode": ctx["worktree_mode"],
        "worktree_dirty": ctx["worktree_dirty"],
        "errors": ctx["errors"],
        "files": file_digests,
        "checks": [{"id": r["id"], "status": r["status"], "blocks": r["blocks"]} for r in results],
    }
    blob = json.dumps(payload, sort_keys=True, separators=(",", ":")).encode("utf-8")
    return hashlib.sha256(blob).hexdigest()[:16]


def run_prepass(root, base=None, head=None, rows_dir=DEFAULT_ROWS, dry_run=False,
                only=None, skip=None, no_mutants=False, allow_skips=False):
    tables = load_all_rows(rows_dir)
    check_rows = sorted(tables["checks.csv"][1], key=lambda r: (int(r["order"]), r["id"]))
    suite_rows = tables["suites.csv"][1]
    hygiene_rows = tables["hygiene.csv"][1]
    csv_rules = tables["csv_rules.csv"][1]
    edge_rows = tables["ai_edges.csv"][1]
    section_rows = sorted(tables["header_sections.csv"][1], key=lambda r: (int(r["order"]), r["id"]))

    ctx = collect_git_context(root, base_arg=base, head_arg=head)
    suites, mutant_dirs = route_suites_and_mutants(ctx, suite_rows)
    only_set = {x.strip() for x in (only or []) if x.strip()}
    skip_set = {x.strip() for x in (skip or []) if x.strip()}

    checkout_unmatched = (not ctx["worktree_mode"]) and (ctx["head_mismatch"] or ctx["worktree_dirty"])
    if checkout_unmatched:
        reasons = []
        if ctx["head_mismatch"]:
            reasons.append("checked-out HEAD differs from --head %s" % ctx["head_ref"])
        if ctx["worktree_dirty"]:
            reasons.append("working tree is dirty")
        checkout_unmatched_msg = "; ".join(reasons)
    else:
        checkout_unmatched_msg = ""

    results = []
    all_findings = []

    for crow in check_rows:
        cid = crow["id"]
        cat = crow["category"]
        kind = crow["kind"]
        blocks = crow["blocks"] == "yes"
        timeout = int(crow["timeout"])

        if only_set and cid not in only_set and cat not in only_set:
            results.append({"id": cid, "title": crow["title"], "category": cat, "blocks": blocks,
                            "status": "SKIPPED", "elapsed": 0.0, "detail": "filtered by --only", "findings": []})
            continue
        if cid in skip_set or cat in skip_set or (no_mutants and kind == "path_mutants"):
            reason = "--no-mutants" if (no_mutants and kind == "path_mutants") else "filtered by --skip"
            results.append({"id": cid, "title": crow["title"], "category": cat, "blocks": blocks,
                            "status": "SKIPPED", "elapsed": 0.0, "detail": reason, "findings": []})
            continue
        if kind != "git_meta" and not any_path_matches(ctx["changed_files"], crow["when_paths"]):
            results.append({"id": cid, "title": crow["title"], "category": cat, "blocks": blocks,
                            "status": "n/a", "elapsed": 0.0, "detail": "no matching paths", "findings": []})
            continue

        t0 = time.monotonic()
        findings = []

        if kind == "git_meta":
            detail = "%d changed (%d live, %d deleted), merge-tree: %s" % (
                len(ctx["changed_files"]), len(ctx["live_files"]), len(ctx["deleted_files"]), ctx["merge_clean"]
            )
            status = "PASS"
            if ctx["errors"]:
                status = "FAIL"
                detail = "; ".join(ctx["errors"])
                for err in ctx["errors"]:
                    findings.append({"severity": "block", "rule": cid, "path": "<git>", "line": 0, "detail": err})
            elif ctx["merge_clean"] == "CONFLICT":
                status = "FAIL"
                for c in ctx["merge_conflicts"]:
                    findings.append({"severity": "block", "rule": cid, "path": "<git>", "line": 0, "detail": c})
            else:
                if ctx["merge_clean"] == "unavailable":
                    status = "WARN"
                    findings.append({"severity": "warn", "rule": cid, "path": "<git>", "line": 0,
                                     "detail": "merge-tree check unavailable: %s" % (ctx["merge_unavailable_reason"] or "unknown reason")})
                if checkout_unmatched:
                    status = "WARN"
                    findings.append({"severity": "warn", "rule": cid, "path": "<git>", "line": 0,
                                     "detail": "commit mode with non-matching checkout (%s); file checks read commit blobs, subprocess evidence marked incomplete" % checkout_unmatched_msg})
        elif kind == "syntax_warn":
            status, detail, findings = check_syntax_warnings(ctx)
        elif kind == "diff_hygiene":
            status, detail, findings = check_diff_hygiene(ctx, hygiene_rows)
        elif kind == "csv_integrity":
            status, detail, findings = check_csv_integrity(ctx, csv_rules)
        elif kind == "path_tests":
            if not suites:
                status, detail = "n/a", "no test suites matched"
            elif dry_run:
                status, detail = "PLANNED", "%d suite(s): %s" % (len(suites), "; ".join(s["cmd"] for s in suites))
            elif checkout_unmatched:
                status = "INCOMPLETE"
                detail = "skipped %d suite(s): %s" % (len(suites), checkout_unmatched_msg)
                findings.append({"severity": "warn", "rule": cid, "path": "<checkout>", "line": 0,
                                 "detail": "subprocess test evidence incomplete (%s)" % checkout_unmatched_msg})
            else:
                passed = 0
                for s in suites:
                    cwd = os.path.join(root, s["cwd"]) if s["cwd"] != "." else root
                    rc, out, err, _ = run_command_spec(s["argv"], cwd, timeout)
                    combined = out + ("\n" + err if err else "")
                    m_skip = SKIP_RE.search(combined)
                    skip_note = ""
                    if m_skip:
                        n_sk = int(m_skip.group(1) or m_skip.group(2))
                        if n_sk > 0:
                            skip_note = " (skipped=%d)" % n_sk
                    if rc == 0:
                        passed += 1
                        if skip_note:
                            findings.append({"severity": "warn", "rule": cid, "path": s["cmd"], "line": 0,
                                             "detail": "suite passed with skipped tests" + skip_note})
                    else:
                        findings.append({"severity": "block", "rule": cid, "path": s["cmd"], "line": 0,
                                         "detail": "exit %d: %s" % (rc, tail_line(out, err, rc))})
                status = "FAIL" if any(f["severity"] == "block" for f in findings) else ("WARN" if findings else "PASS")
                detail = "%d/%d suites passed" % (passed, len(suites))
        elif kind == "path_mutants":
            runner = os.path.join(root, "tools", "mutate", "run.py")
            if not mutant_dirs:
                status, detail = "n/a", "no mutants.csv in touched folders"
            elif not os.path.isfile(runner):
                status, detail = "n/a", "tools/mutate/run.py not present in root"
            elif dry_run:
                status, detail = "PLANNED", "%d mutant suite(s): %s" % (len(mutant_dirs), ", ".join(m["dir"] for m in mutant_dirs))
            elif checkout_unmatched:
                status = "INCOMPLETE"
                detail = "skipped %d mutant suite(s): %s" % (len(mutant_dirs), checkout_unmatched_msg)
                findings.append({"severity": "warn", "rule": cid, "path": "<checkout>", "line": 0,
                                 "detail": "subprocess mutation evidence incomplete (%s)" % checkout_unmatched_msg})
            else:
                passed = 0
                for m in mutant_dirs:
                    argv = ["python", "tools/mutate/run.py", m["dir"]] + (["--allow-skips"] if allow_skips else [])
                    rc, out, err, _ = run_command_spec(argv, root, timeout)
                    if rc == 0:
                        passed += 1
                    else:
                        findings.append({"severity": "block", "rule": cid, "path": m["dir"], "line": 0,
                                         "detail": "exit %d: %s" % (rc, tail_line(out, err, rc))})
                status = "FAIL" if findings else "PASS"
                detail = "%d/%d mutant suites killed" % (passed, len(mutant_dirs))
        elif kind == "repo_tool":
            cmd_tpl = crow["command"]
            parts = [tok.replace("{root}", root) for tok in shlex.split(cmd_tpl, posix=True)]
            script_path = parts[1] if len(parts) > 1 and parts[0] in ("python", "python3") else ""
            if script_path and not os.path.isfile(os.path.join(root, script_path)):
                status, detail = "n/a", "%s not present in root" % script_path
            elif dry_run:
                status, detail = "PLANNED", " ".join(parts)
            elif checkout_unmatched:
                status = "INCOMPLETE"
                detail = "skipped %s: %s" % (script_path or cmd_tpl, checkout_unmatched_msg)
                findings.append({"severity": "warn", "rule": cid, "path": script_path or cmd_tpl, "line": 0,
                                 "detail": "subprocess repo-tool evidence incomplete (%s)" % checkout_unmatched_msg})
            else:
                rc, out, err, _ = run_command_spec(cmd_tpl, root, timeout, root_val=root)
                if rc == 0:
                    status, detail = "PASS", tail_line(out, err, rc)
                else:
                    status, detail = "FAIL", "exit %d: %s" % (rc, tail_line(out, err, rc))
                    findings.append({"severity": "block", "rule": cid, "path": script_path or cmd_tpl, "line": 0,
                                     "detail": detail})
        else:
            status, detail = "n/a", "unknown check kind"

        elapsed = round(time.monotonic() - t0, 2)
        all_findings.extend(findings)
        results.append({
            "id": cid,
            "title": crow["title"],
            "category": cat,
            "blocks": blocks,
            "status": status,
            "elapsed": elapsed,
            "detail": detail,
            "findings": findings,
        })

    blocking_failures = [r for r in results if r["blocks"] and r["status"] == "FAIL"]
    incomplete_list = [r for r in results if r["status"] == "INCOMPLETE"]
    warnings_list = [f for f in all_findings if f["severity"] == "warn"]
    skipped_list = [r for r in results if r["status"] == "SKIPPED"]
    if dry_run:
        verdict = "DRY-RUN"
    elif blocking_failures:
        verdict = "HOLD (%d blocking check failure%s)" % (len(blocking_failures), "" if len(blocking_failures) == 1 else "s")
    elif incomplete_list:
        verdict = "INCOMPLETE (%d incomplete, %d skipped, %d warn)" % (
            len(incomplete_list), len(skipped_list), len(warnings_list)
        )
    elif skipped_list:
        verdict = "PARTIAL-PASS (%d skipped, %d warn)" % (len(skipped_list), len(warnings_list))
    elif warnings_list:
        verdict = "PASS WITH WARNINGS (%d warn)" % len(warnings_list)
    else:
        verdict = "READY FOR AI-EDGE REVIEW"

    receipt = compute_receipt(ctx, results)
    ai_edges = match_ai_edges(ctx, edge_rows)

    return {
        "verdict": verdict,
        "ok": not blocking_failures,
        "receipt": receipt,
        "git": {
            "branch": ctx["branch"],
            "base_ref": ctx["base_ref"],
            "base_sha": ctx["base_sha"][:10],
            "head_ref": ctx["head_ref"],
            "head_sha": ctx["head_sha"][:10],
            "merge_base": ctx["merge_base"][:10],
            "worktree_dirty": ctx["worktree_dirty"],
            "head_mismatch": ctx["head_mismatch"],
            "merge_clean": ctx["merge_clean"],
            "errors": ctx["errors"],
            "changed_files": ctx["changed_files"],
            "deleted_files": ctx["deleted_files"],
        },
        "suites": suites,
        "mutant_dirs": mutant_dirs,
        "checks": results,
        "findings": all_findings,
        "ai_edges": ai_edges,
        "sections": section_rows,
    }


def render_markdown(report):
    """Render the pasteable review header from rows/header_sections.csv."""
    out = io.StringIO()
    w = out.write
    g = report["git"]
    for sec in report["sections"]:
        name = sec["section"]
        if sec["show_when"] == "on_findings" and not report["findings"]:
            continue
        if name == "summary":
            w("## %s\n\n" % sec["title"])
            w("- **Verdict:** `%s` | **Receipt:** `%s`\n" % (report["verdict"], report["receipt"]))
            dirty_note = ", dirty=`%s`" % ("yes" if g["worktree_dirty"] else "no") if g["head_ref"] == "WORKTREE" else ""
            w("- **Range:** `%s` (`%s`) .. `%s` (`%s`, branch `%s`, merge-base `%s`%s)\n" % (
                g["base_ref"], g["base_sha"] or "-", g["head_ref"], g["head_sha"] or "-",
                g["branch"] or "-", g["merge_base"] or "-", dirty_note
            ))
            w("- **Merge-tree vs base:** `%s` | **Files:** %d changed (%d deleted)\n\n" % (
                g["merge_clean"], len(g["changed_files"]), len(g["deleted_files"])
            ))
        elif name == "checks":
            w("### %s\n\n" % sec["title"])
            w("| ID | Check | Status | Time | Detail |\n")
            w("|---|---|---|---:|---|\n")
            for r in report["checks"]:
                detail = r["detail"].replace("|", "\\|").replace("\n", " ")
                w("| %s | %s | `%s` | %.2fs | %s |\n" % (r["id"], r["title"], r["status"], r["elapsed"], detail))
            w("\n")
        elif name == "findings":
            w("### %s\n\n" % sec["title"])
            for f in report["findings"]:
                loc = "%s:%d" % (f["path"], f["line"]) if f["line"] else f["path"]
                w("- `[%s %s]` `%s` — %s\n" % (f["severity"].upper(), f["rule"], loc, f["detail"]))
            w("\n")
        elif name == "scope":
            w("### %s\n\n" % sec["title"])
            if g["changed_files"]:
                sample = g["changed_files"][:25]
                more = " (+%d more)" % (len(g["changed_files"]) - 25) if len(g["changed_files"]) > 25 else ""
                w("- **Changed files:** %s%s\n" % (", ".join("`%s`" % p for p in sample), more))
            else:
                w("- **Changed files:** (none)\n")
            if report["suites"]:
                w("- **Suites routed:** %s\n" % "; ".join("`%s` (%s)" % (s["cmd"], s["source"]) for s in report["suites"]))
            else:
                w("- **Suites routed:** (none)\n")
            if report["mutant_dirs"]:
                w("- **Mutant folders:** %s\n" % ", ".join("`%s` (%s)" % (m["dir"], m["source"]) for m in report["mutant_dirs"]))
            else:
                w("- **Mutant folders:** (none)\n")
            w("\n")
        elif name == "ai_edge":
            w("### %s\n\n" % sec["title"])
            for e in report["ai_edges"]:
                w("- **%s (`%s`):** %s\n" % (e["id"], e["path_glob"], e["ai_edge_focus"]))
            w("\n")
    return out.getvalue()


def main(argv=None):
    args_list = list(sys.argv[1:] if argv is None else argv)
    if args_list and args_list[0] == "check":
        ap_c = argparse.ArgumentParser(prog="prepass.py check")
        ap_c.add_argument("--rows", default=DEFAULT_ROWS)
        ns = ap_c.parse_args(args_list[1:])
        errs = validate_rows(ns.rows)
        if errs:
            for e in errs:
                print("ERROR: " + e)
            return 1
        counts = {n: len(load_table(ns.rows, n)[1]) for n in ROW_SCHEMAS}
        print("ok: rows valid (%s)" % ", ".join("%s=%d" % (k, v) for k, v in counts.items()))
        return 0

    if args_list and args_list[0] == "run":
        args_list = args_list[1:]

    ap = argparse.ArgumentParser(description="Row-driven deterministic PR review pre-pass (W04)")
    ap.add_argument("--base", default=None, help="Base ref to diff against (default: origin/master or master)")
    ap.add_argument("--head", default=None, help="Head ref (default: WORKTREE including staged/unstaged/untracked)")
    ap.add_argument("--root", default=None, help="Repository root directory")
    ap.add_argument("--rows", default=DEFAULT_ROWS, help="Directory holding pre-pass CSV row tables")
    ap.add_argument("--format", choices=("md", "json"), default="md", help="Output format (default: md)")
    ap.add_argument("--out", default=None, help="Optional file path to also write the rendered header")
    ap.add_argument("--dry-run", action="store_true", help="Plan routes and checks without running subprocesses")
    ap.add_argument("--only", default="", help="Comma-separated check IDs or categories to run")
    ap.add_argument("--skip", default="", help="Comma-separated check IDs or categories to skip")
    ap.add_argument("--no-mutants", action="store_true", help="Skip mutation suites (marked SKIPPED in header)")
    ap.add_argument("--allow-skips", action="store_true", help="Forward --allow-skips to tools/mutate/run.py")
    ns = ap.parse_args(args_list)

    root = detect_repo_root(ns.root)
    report = run_prepass(
        root=root,
        base=ns.base,
        head=ns.head,
        rows_dir=ns.rows,
        dry_run=ns.dry_run,
        only=ns.only.split(",") if ns.only else None,
        skip=ns.skip.split(",") if ns.skip else None,
        no_mutants=ns.no_mutants,
        allow_skips=ns.allow_skips,
    )
    rendered = json.dumps(report, indent=2, sort_keys=True) + "\n" if ns.format == "json" else render_markdown(report)
    if ns.out:
        with open(ns.out, "w", encoding="utf-8", newline="\n") as fh:
            fh.write(rendered)
    sys.stdout.write(rendered)
    return 0 if report["ok"] else 1


if __name__ == "__main__":
    sys.exit(main())
