#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
# DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
"""Box doctor (W18 / T37 / G09): row-driven box health, disk stewardship, and cleanup screening.

Reads thresholds from installer/rows/disk-caps.csv and box-disk-profiles.csv alongside
installer/rows/box-doctor-checks.csv and box-doctor-remediation.csv. Emits deterministic
status rows and a read-only cleanup-candidate inventory (size, age, unique commits, dirty
state). Wakes a model ONLY on an uncatalogued failure; never deletes files.

Usage:
  python installer/box_doctor.py check [--rows DIR]
  python installer/box_doctor.py diagnose [--work DIR] [--box NAME] [--rows DIR]
                                          [--format md|json|csv] [--now EPOCH]
                                          [--disk-free-gb FLOAT]

Exit 0 when no FAIL status exists (or on check pass); exit 1 on any FAIL status.
Standard library only.
"""
import argparse
import csv
import hashlib
import io
import json
import os
import shutil
import subprocess
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
DEFAULT_ROWS = os.path.join(HERE, "rows")
NO_WINDOW = getattr(subprocess, "CREATE_NO_WINDOW", 0)

CHECK_HEADER = [
    "id", "order", "category", "kind", "metric", "warn_threshold", "fail_threshold",
    "unit", "cap_item", "warn_code", "fail_code", "why",
]
REMED_HEADER = [
    "code", "severity", "catalogued", "wake_model", "owner_approval_needed", "action", "why",
]
UNITS_HEADER = ["unit", "bytes", "rule", "why"]
VALID_KINDS = {"disk_free", "repos_total", "clone_each", "clone_retention", "dir_age", "mirror_lag", "zero_byte", "platform_caps"}
BYTE_CAP_KINDS = {"disk_free", "repos_total", "clone_each"}
VALID_YN = {"yes", "no"}
VALID_SEV = {"warn", "fail", "info"}


def _read_csv_checked(path, expected_header, key_col):
    errors = []
    if not os.path.isfile(path):
        return [], ["missing file: %s" % path]
    raw = open(path, "rb").read()
    if raw.startswith(b"\xef\xbb\xbf"):
        errors.append("%s has UTF-8 BOM" % os.path.basename(path))
    if b"\r\n" in raw or b"\r" in raw:
        errors.append("%s must use LF line endings" % os.path.basename(path))
    try:
        text = raw.decode("utf-8")
    except UnicodeDecodeError as exc:
        return [], ["%s invalid UTF-8: %s" % (os.path.basename(path), exc)]
    reader = csv.reader(io.StringIO(text, newline=""))
    header = next(reader, [])
    if header != expected_header:
        errors.append("%s header %r != expected %r" % (os.path.basename(path), header, expected_header))
        return [], errors
    rows = []
    seen = set()
    for idx, row in enumerate(reader, start=2):
        if not any(cell.strip() for cell in row):
            continue
        if len(row) != len(expected_header):
            errors.append("%s line %d has %d cols, expected %d" % (os.path.basename(path), idx, len(row), len(expected_header)))
            continue
        rec = dict(zip(expected_header, row))
        key = (rec.get(key_col) or "").strip()
        if not key:
            errors.append("%s line %d has empty %s" % (os.path.basename(path), idx, key_col))
        elif key in seen:
            errors.append("%s duplicate %s %r" % (os.path.basename(path), key_col, key))
        seen.add(key)
        rows.append(rec)
    return rows, errors


def load_disk_units(rows_dir=DEFAULT_ROWS):
    """Bytes per disk unit from installer/rows/disk-units.csv (shared with connect.py)."""
    units = {}
    path = os.path.join(rows_dir, "disk-units.csv")
    with open(path, newline="", encoding="utf-8") as fh:
        for r in csv.DictReader(fh):
            name = (r.get("unit") or "").strip()
            if name:
                units[name] = float(int(r["bytes"]))
    return units


def bytes_per_unit(unit="GB", rows_dir=DEFAULT_ROWS):
    units = load_disk_units(rows_dir)
    if unit not in units or units[unit] <= 0:
        raise ValueError("unknown or invalid disk unit %r in disk-units.csv" % unit)
    return units[unit]


GB = bytes_per_unit("GB")


def load_disk_caps(rows_dir=DEFAULT_ROWS):
    caps = {}
    path = os.path.join(rows_dir, "disk-caps.csv")
    with open(path, newline="", encoding="utf-8") as fh:
        for r in csv.DictReader(fh):
            prof = (r.get("profile") or "").strip()
            item = (r.get("item") or "").strip()
            if prof and item:
                caps.setdefault(prof, {})[item] = float(r["cap"])
    return caps


def load_disk_cap_units(rows_dir=DEFAULT_ROWS):
    cap_units = {}
    path = os.path.join(rows_dir, "disk-caps.csv")
    with open(path, newline="", encoding="utf-8") as fh:
        for r in csv.DictReader(fh):
            prof = (r.get("profile") or "").strip()
            item = (r.get("item") or "").strip()
            if prof and item:
                cap_units.setdefault(prof, {})[item] = (r.get("unit") or "").strip()
    return cap_units


def load_box_profiles(rows_dir=DEFAULT_ROWS):
    profiles = {}
    path = os.path.join(rows_dir, "box-disk-profiles.csv")
    with open(path, newline="", encoding="utf-8") as fh:
        for r in csv.DictReader(fh):
            box = (r.get("box") or "").strip().lower()
            if box:
                profiles[box] = {
                    "profile": (r.get("profile") or "").strip(),
                    "bench_drive": (r.get("bench_drive") or "").strip(),
                }
    return profiles


def resolve_profile(box_name, rows_dir=DEFAULT_ROWS):
    profiles = load_box_profiles(rows_dir)
    key = (box_name or "").strip().lower()
    if key in profiles:
        return profiles[key]["profile"], profiles[key]["bench_drive"]
    default = profiles.get("*", {"profile": "everyday-pc", "bench_drive": "a drive other than the system disk"})
    return default["profile"], default["bench_drive"]


def validate_rows(rows_dir=DEFAULT_ROWS):
    """Validate W18 health check and remediation rows against disk-caps.csv and box-disk-profiles.csv."""
    checks, errs = _read_csv_checked(os.path.join(rows_dir, "box-doctor-checks.csv"), CHECK_HEADER, "id")
    remeds, r_errs = _read_csv_checked(os.path.join(rows_dir, "box-doctor-remediation.csv"), REMED_HEADER, "code")
    unit_rows, u_errs = _read_csv_checked(os.path.join(rows_dir, "disk-units.csv"), UNITS_HEADER, "unit")
    errors = errs + r_errs + u_errs
    if errors:
        return errors

    units = {}
    for ur in unit_rows:
        try:
            val = int(ur["bytes"])
            if val <= 0:
                raise ValueError
            units[ur["unit"].strip()] = float(val)
        except ValueError:
            errors.append("disk-units.csv unit %r has non-positive integer bytes %r" % (ur["unit"], ur["bytes"]))
    if not units:
        errors.append("disk-units.csv is empty")
        return errors

    remed_map = {r["code"]: r for r in remeds}
    if "UNCATALOGUED_FAILURE" not in remed_map:
        errors.append("box-doctor-remediation.csv missing UNCATALOGUED_FAILURE row")
    elif remed_map["UNCATALOGUED_FAILURE"]["wake_model"] != "yes" or remed_map["UNCATALOGUED_FAILURE"]["catalogued"] != "no":
        errors.append("UNCATALOGUED_FAILURE must have catalogued=no and wake_model=yes")

    for code, r in remed_map.items():
        if r["severity"] not in VALID_SEV:
            errors.append("remediation %s invalid severity %r" % (code, r["severity"]))
        for col in ("catalogued", "wake_model", "owner_approval_needed"):
            if r[col] not in VALID_YN:
                errors.append("remediation %s invalid %s %r" % (code, col, r[col]))
        if r["catalogued"] == "yes" and r["wake_model"] == "yes":
            errors.append("remediation %s is catalogued=yes so wake_model must be no (W18)" % code)

    caps = load_disk_caps(rows_dir)
    cap_units = load_disk_cap_units(rows_dir)
    profiles = load_box_profiles(rows_dir)
    if not caps or not profiles:
        errors.append("disk-caps.csv or box-disk-profiles.csv is empty")
        return errors

    for box, info in profiles.items():
        if info["profile"] not in caps:
            errors.append("box-disk-profiles.csv box %r references unknown profile %r" % (box, info["profile"]))

    for chk in checks:
        cid = chk["id"]
        if chk["kind"] not in VALID_KINDS:
            errors.append("check %s unknown kind %r" % (cid, chk["kind"]))
        try:
            int(chk["order"])
        except ValueError:
            errors.append("check %s order %r is not an integer" % (cid, chk["order"]))
        for col in ("warn_code", "fail_code"):
            code = (chk[col] or "").strip()
            if code and code not in remed_map:
                errors.append("check %s %s %r not in box-doctor-remediation.csv" % (cid, col, code))
        if chk["kind"] in BYTE_CAP_KINDS and chk["unit"] not in units:
            errors.append("check %s unit %r missing from disk-units.csv" % (cid, chk["unit"]))
        if chk["cap_item"]:
            for item in chk["cap_item"].split("|"):
                item = item.strip()
                for prof, prof_caps in caps.items():
                    if item not in prof_caps:
                        errors.append("check %s cap_item %r missing for profile %r in disk-caps.csv" % (cid, item, prof))
                    elif chk["kind"] in BYTE_CAP_KINDS:
                        c_unit = cap_units.get(prof, {}).get(item, "")
                        if c_unit not in units:
                            errors.append("disk-caps.csv %s/%s unit %r missing from disk-units.csv" % (prof, item, c_unit))
                        elif c_unit != chk["unit"]:
                            errors.append("check %s unit %r != disk-caps.csv %s/%s unit %r" % (cid, chk["unit"], prof, item, c_unit))
        else:
            for col in ("warn_threshold", "fail_threshold"):
                try:
                    float(chk[col])
                except ValueError:
                    errors.append("check %s missing numeric %s" % (cid, col))

    return errors


def _safe_is_symlink_or_reparse(path):
    """Avoid following POSIX symlinks or Windows NTFS junctions (G09)."""
    if os.path.islink(path):
        return True
    try:
        st = os.lstat(path)
        attrs = getattr(st, "st_file_attributes", 0)
        if attrs & 0x0400:  # FILE_ATTRIBUTE_REPARSE_POINT on Windows
            return True
    except OSError:
        return False
    return False


def _dir_size_and_latest_mtime(root_path):
    total_bytes = 0
    latest_mtime = 0.0
    try:
        latest_mtime = os.lstat(root_path).st_mtime
    except OSError:
        return 0, 0.0
    stack = [root_path]
    while stack:
        cur = stack.pop()
        try:
            with os.scandir(cur) as it:
                for entry in it:
                    p = entry.path
                    if _safe_is_symlink_or_reparse(p):
                        continue
                    try:
                        st = entry.stat(follow_symlinks=False)
                    except OSError:
                        continue
                    if st.st_mtime > latest_mtime:
                        latest_mtime = st.st_mtime
                    if entry.is_dir(follow_symlinks=False):
                        stack.append(p)
                    elif entry.is_file(follow_symlinks=False):
                        total_bytes += st.st_size
        except OSError:
            continue
    return total_bytes, latest_mtime


def _run_git(repo_dir, *args, timeout=15):
    try:
        proc = subprocess.run(
            ["git", "-c", "core.hooksPath=" + os.devnull, "-c", "safe.directory=*", "-C", repo_dir] + list(args),
            capture_output=True, text=True, encoding="utf-8", errors="replace",
            timeout=timeout, creationflags=NO_WINDOW,
        )
        return proc.returncode, proc.stdout.strip(), proc.stderr.strip()
    except (OSError, subprocess.TimeoutExpired) as exc:
        return 1, "", str(exc)


CLONE_ROOTS = ("", ".sandbox/repos")


def _clone_entries(work_dir):
    """Yield (rel_name, abs_path) for git clones in workspace root and .sandbox/repos without following symlinks."""
    seen = set()
    for rel_root in CLONE_ROOTS:
        if rel_root:
            cur = work_dir
            ok = True
            for part in rel_root.split("/"):
                cur = os.path.join(cur, part)
                if _safe_is_symlink_or_reparse(cur) or not os.path.isdir(cur):
                    ok = False
                    break
            if not ok:
                continue
            scan_dir = cur
        else:
            scan_dir = work_dir
        try:
            entries = sorted(os.scandir(scan_dir), key=lambda e: e.name)
        except OSError:
            continue
        for entry in entries:
            if _safe_is_symlink_or_reparse(entry.path):
                continue
            if not entry.is_dir(follow_symlinks=False):
                continue
            if entry.name.startswith("."):
                continue
            git_marker = os.path.join(entry.path, ".git")
            if not os.path.exists(git_marker):
                continue
            rel_name = ("%s/%s" % (rel_root, entry.name)) if rel_root else entry.name
            norm = os.path.normcase(os.path.abspath(entry.path))
            if norm in seen:
                continue
            seen.add(norm)
            yield rel_name, entry.path


def inventory_clones(work_dir, now_ts, retention_days, clone_cap_gb, unit_bytes=None):
    """Read-only inventory of git clones in work_dir and .sandbox/repos (size, age, branch, dirty, unique commits)."""
    divisor = GB if unit_bytes is None else float(unit_bytes)
    candidates = []
    if not os.path.isdir(work_dir):
        return candidates

    for rel_name, repo_path in _clone_entries(work_dir):
        size_bytes, latest_mtime = _dir_size_and_latest_mtime(repo_path)
        age_days = max(0.0, (now_ts - latest_mtime) / 86400.0) if latest_mtime > 0 else 0.0

        rc_br, branch, _ = _run_git(repo_path, "rev-parse", "--abbrev-ref", "HEAD")
        rc_hd, head_sha, _ = _run_git(repo_path, "rev-parse", "HEAD")
        rc_st, st_out, _ = _run_git(repo_path, "status", "--porcelain", "--untracked-files=normal")
        dirty = "unknown" if rc_st != 0 else ("yes" if st_out else "no")

        # Include detached HEAD, every local branch and stash. Only remote
        # tracking refs can establish that a commit has another copy.
        unique_commits = "unknown"
        rc_c, cnt_s, _ = _run_git(repo_path, "rev-list", "--count", "HEAD",
                                  "--all", "--not", "--remotes")
        if rc_c == 0 and cnt_s.isdigit():
            unique_commits = int(cnt_s)

        size_gb = size_bytes / divisor
        if dirty != "no" or unique_commits == "unknown" or (isinstance(unique_commits, int) and unique_commits > 0):
            rec = "keep_or_ask_owner"
            owner_needed = "yes"
        elif age_days >= retention_days or size_gb > clone_cap_gb:
            rec = "candidate_for_p63_cleanup"
            owner_needed = "no"
        else:
            rec = "active_within_caps"
            owner_needed = "no"

        candidates.append({
            "name": rel_name,
            "path": repo_path.replace("\\", "/"),
            "bytes": size_bytes,
            "gb": round(size_gb, 3),
            "age_days": round(age_days, 2),
            "branch": branch if rc_br == 0 else "unknown",
            "head_sha": head_sha[:10] if rc_hd == 0 else "unknown",
            "dirty": dirty,
            "unique_commits": unique_commits,
            "recommendation": rec,
            "owner_approval_needed": owner_needed,
        })
    return candidates


def _oldest_entry_age_min(dir_path, now_ts):
    """Measure age of the oldest queued file under dir_path (ignoring empty scaffold directories and symlinks)."""
    if not os.path.isdir(dir_path):
        return 0.0, 0
    oldest = None
    count = 0
    for root, dirs, files in os.walk(dir_path, followlinks=False):
        dirs[:] = [d for d in dirs if not d.startswith(".") and not _safe_is_symlink_or_reparse(os.path.join(root, d))]
        for fname in files:
            if fname.startswith("."):
                continue
            p = os.path.join(root, fname)
            if _safe_is_symlink_or_reparse(p):
                continue
            try:
                st = os.lstat(p)
            except OSError:
                continue
            count += 1
            if oldest is None or st.st_mtime < oldest:
                oldest = st.st_mtime
    if oldest is None:
        return 0.0, 0
    return max(0.0, (now_ts - oldest) / 60.0), count


def _count_zero_byte_stalls(work_dir, now_ts, min_age_sec=300):
    stalled = []
    for sub in ("link-outbox", "publish-outbox", "team-out"):
        d = os.path.join(work_dir, sub)
        if not os.path.isdir(d):
            continue
        for root, dirs, files in os.walk(d, followlinks=False):
            dirs[:] = [x for x in dirs if not _safe_is_symlink_or_reparse(os.path.join(root, x))]
            for fname in files:
                p = os.path.join(root, fname)
                if _safe_is_symlink_or_reparse(p):
                    continue
                try:
                    st = os.lstat(p)
                except OSError:
                    continue
                if st.st_size == 0 and (now_ts - st.st_mtime) >= min_age_sec:
                    stalled.append(os.path.relpath(p, work_dir).replace("\\", "/"))
    return stalled


def _mirror_lag_min(work_dir, now_ts):
    mirror_dir = os.path.join(work_dir, ".derpy", "repo-mirror.git")
    if not os.path.isdir(mirror_dir):
        return None
    mtimes = []
    for rel in ("HEAD", "packed-refs", os.path.join("refs", "heads", "master")):
        p = os.path.join(mirror_dir, rel)
        if os.path.isfile(p):
            try:
                mtimes.append(os.lstat(p).st_mtime)
            except OSError:
                pass
    if not mtimes:
        try:
            mtimes.append(os.lstat(mirror_dir).st_mtime)
        except OSError:
            return None
    return max(0.0, (now_ts - max(mtimes)) / 60.0)


def _platform_capability_failures(work_dir):
    failures = []
    if sys.version_info < (3, 9):
        failures.append("python<3.9")
    if shutil.which("git") is None:
        failures.append("git_missing")
    if not os.path.isdir(work_dir):
        failures.append("workspace_missing")
    elif not os.access(work_dir, os.W_OK):
        failures.append("workspace_not_writable")
    try:
        "café".encode("utf-8").decode("utf-8")
    except UnicodeError:
        failures.append("utf8_broken")
    return failures


def evaluate_code(remed_map, code):
    """Look up remediation row; unknown code defaults to UNCATALOGUED_FAILURE (wake_model=yes)."""
    row = remed_map.get(code)
    if row is None:
        fallback = remed_map.get("UNCATALOGUED_FAILURE", {})
        return {
            "code": code or "UNCATALOGUED_FAILURE",
            "catalogued": "no",
            "wake_model": "yes",
            "owner_approval_needed": fallback.get("owner_approval_needed", "yes"),
            "action": fallback.get("action", "Wake a model with diagnostic receipt"),
        }
    return {
        "code": code,
        "catalogued": row["catalogued"],
        "wake_model": row["wake_model"],
        "owner_approval_needed": row["owner_approval_needed"],
        "action": row["action"],
    }


def diagnose(work_dir, box_name="unknown", rows_dir=DEFAULT_ROWS, now_ts=None, disk_free_gb=None,
             probe_overrides=None):
    """Run all W18 doctor rows, produce status rows + cleanup inventory, and decide wake_model."""
    val_errors = validate_rows(rows_dir)
    if val_errors:
        return {
            "ok": False,
            "verdict": "INVALID-ROWS",
            "box": box_name,
            "profile": "",
            "wake_model": True,
            "validation_errors": val_errors,
            "status_rows": [],
            "cleanup_candidates": [],
            "receipt": "",
        }

    now_ts = float(time.time() if now_ts is None else now_ts)
    checks, _ = _read_csv_checked(os.path.join(rows_dir, "box-doctor-checks.csv"), CHECK_HEADER, "id")
    remeds, _ = _read_csv_checked(os.path.join(rows_dir, "box-doctor-remediation.csv"), REMED_HEADER, "code")
    remed_map = {r["code"]: r for r in remeds}
    caps_all = load_disk_caps(rows_dir)
    cap_units_all = load_disk_cap_units(rows_dir)
    disk_units = load_disk_units(rows_dir)
    profile, bench_drive = resolve_profile(box_name, rows_dir)
    prof_caps = caps_all[profile]
    prof_units = cap_units_all[profile]
    free_unit = prof_units["free_floor"]
    free_divisor = disk_units[free_unit]
    repos_unit = prof_units["repos_total"]
    repos_divisor = disk_units[repos_unit]
    clone_unit = prof_units["clone_each"]
    clone_divisor = disk_units[clone_unit]
    overrides = probe_overrides or {}

    clones = inventory_clones(
        work_dir, now_ts,
        retention_days=prof_caps["clone_retention"],
        clone_cap_gb=prof_caps["clone_each"],
        unit_bytes=clone_divisor,
    )

    if disk_free_gb is None:
        try:
            target = work_dir if os.path.isdir(work_dir) else os.path.dirname(os.path.abspath(work_dir))
            free_gb = shutil.disk_usage(target).free / free_divisor
        except OSError:
            free_gb = -1.0
    else:
        free_gb = float(disk_free_gb)

    status_rows = []
    for chk in sorted(checks, key=lambda r: int(r["order"])):
        cid = chk["id"]
        kind = chk["kind"]
        metric = chk["metric"]
        status = "OK"
        measured = 0.0
        threshold_str = ""
        code = ""
        detail = ""

        try:
            if cid in overrides:
                ov = overrides[cid]
                if isinstance(ov, Exception):
                    raise ov
                status = ov.get("status", "FAIL")
                measured = ov.get("measured", 0)
                code = ov.get("code", "UNCATALOGUED_FAILURE")
                detail = ov.get("detail", "override")
                threshold_str = str(ov.get("threshold", ""))
            elif kind == "disk_free":
                floor_gb = prof_caps["free_floor"]
                alarm_gb = prof_caps["free_alarm"]
                measured = round(free_gb, 2)
                threshold_str = "floor=%g/alarm=%g" % (floor_gb, alarm_gb)
                if free_gb < 0:
                    status = "FAIL"
                    code = "UNCATALOGUED_FAILURE"
                    detail = "disk_usage unavailable"
                elif free_gb < alarm_gb:
                    status = "FAIL"
                    code = chk["fail_code"]
                    detail = "%.2f %s free < alarm %.0f %s" % (free_gb, free_unit, alarm_gb, free_unit)
                elif free_gb < floor_gb:
                    status = "WARN"
                    code = chk["warn_code"]
                    detail = "%.2f %s free < floor %.0f %s (bench: %s)" % (free_gb, free_unit, floor_gb, free_unit, bench_drive)
                else:
                    detail = "%.2f %s free (>= %.0f %s floor)" % (free_gb, free_unit, floor_gb, free_unit)
            elif kind == "repos_total":
                cap_gb = prof_caps["repos_total"]
                total_gb = sum(c["bytes"] for c in clones) / repos_divisor
                measured = round(total_gb, 3)
                warn_gb = cap_gb * float(chk["warn_threshold"])
                fail_gb = cap_gb * float(chk["fail_threshold"])
                threshold_str = "warn=%g/fail=%g" % (warn_gb, fail_gb)
                if total_gb >= fail_gb:
                    status, code = "FAIL", chk["fail_code"]
                    detail = "%.2f %s across %d clones >= %.0f %s cap" % (total_gb, repos_unit, len(clones), fail_gb, repos_unit)
                elif total_gb >= warn_gb:
                    status, code = "WARN", chk["warn_code"]
                    detail = "%.2f %s across %d clones >= %.0f %s warn" % (total_gb, repos_unit, len(clones), warn_gb, repos_unit)
                else:
                    detail = "%.2f %s across %d clones" % (total_gb, repos_unit, len(clones))
            elif kind == "clone_each":
                cap_gb = prof_caps["clone_each"]
                max_gb = max((c["bytes"] / clone_divisor for c in clones), default=0.0)
                measured = round(max_gb, 3)
                warn_gb = cap_gb * float(chk["warn_threshold"])
                fail_gb = cap_gb * float(chk["fail_threshold"])
                threshold_str = "warn=%g/fail=%g" % (warn_gb, fail_gb)
                over = [c["name"] for c in clones if (c["bytes"] / clone_divisor) > warn_gb]
                if max_gb > fail_gb:
                    status, code = "FAIL", chk["fail_code"]
                    detail = "max clone %.2f %s > %.2f %s (%s)" % (max_gb, clone_unit, fail_gb, clone_unit, ", ".join(over))
                elif max_gb > warn_gb:
                    status, code = "WARN", chk["warn_code"]
                    detail = "clones over %.2f %s cap: %s" % (warn_gb, clone_unit, ", ".join(over))
                else:
                    detail = "max clone %.2f %s (<= %.2f %s)" % (max_gb, clone_unit, warn_gb, clone_unit)
            elif kind == "clone_retention":
                cap_days = prof_caps["clone_retention"]
                clean_clones = [c for c in clones if c["dirty"] == "no" and c["unique_commits"] == 0]
                oldest = max((c["age_days"] for c in clean_clones), default=0.0)
                measured = round(oldest, 2)
                warn_d = cap_days * float(chk["warn_threshold"])
                fail_d = cap_days * float(chk["fail_threshold"])
                threshold_str = "warn=%g/fail=%g" % (warn_d, fail_d)
                stale = [c["name"] for c in clean_clones if c["age_days"] >= warn_d]
                if oldest >= fail_d and stale:
                    status, code = "FAIL", chk["fail_code"]
                    detail = "stale clean clones (>= %.0fd): %s" % (fail_d, ", ".join(stale))
                elif stale:
                    status, code = "WARN", chk["warn_code"]
                    detail = "clean clones past %.0fd retention: %s" % (warn_d, ", ".join(stale))
                else:
                    detail = "0 clean clones past %.0fd retention" % warn_d
            elif kind == "dir_age":
                sub_map = {
                    "link_outbox_age_min": "link-outbox",
                    "publish_outbox_age_min": "publish-outbox",
                    "team_out_age_min": "team-out",
                }
                sub = sub_map[metric]
                age_min, cnt = _oldest_entry_age_min(os.path.join(work_dir, sub), now_ts)
                measured = round(age_min, 1)
                warn_m = float(chk["warn_threshold"])
                fail_m = float(chk["fail_threshold"])
                threshold_str = "warn=%g/fail=%g" % (warn_m, fail_m)
                if age_min >= fail_m:
                    status, code = "FAIL", chk["fail_code"]
                    detail = "%s oldest entry %.1f min (%d queued)" % (sub, age_min, cnt)
                elif age_min >= warn_m:
                    status, code = "WARN", chk["warn_code"]
                    detail = "%s oldest entry %.1f min (%d queued)" % (sub, age_min, cnt)
                else:
                    detail = "%s clean (%d queued, max %.1f min)" % (sub, cnt, age_min)
            elif kind == "mirror_lag":
                lag = _mirror_lag_min(work_dir, now_ts)
                warn_m = float(chk["warn_threshold"])
                fail_m = float(chk["fail_threshold"])
                threshold_str = "warn=%g/fail=%g" % (warn_m, fail_m)
                if lag is None:
                    measured = -1.0
                    status, code = "WARN", chk["warn_code"]
                    detail = ".derpy/repo-mirror.git not present"
                else:
                    measured = round(lag, 1)
                    if lag >= fail_m:
                        status, code = "FAIL", chk["fail_code"]
                        detail = "mirror lag %.1f min >= %.0f min" % (lag, fail_m)
                    elif lag >= warn_m:
                        status, code = "WARN", chk["warn_code"]
                        detail = "mirror lag %.1f min >= %.0f min" % (lag, warn_m)
                    else:
                        detail = "mirror fresh (%.1f min lag)" % lag
            elif kind == "zero_byte":
                stalled = _count_zero_byte_stalls(work_dir, now_ts)
                measured = len(stalled)
                threshold_str = "fail>=%g" % float(chk["fail_threshold"])
                if len(stalled) >= int(float(chk["fail_threshold"])):
                    status, code = "FAIL", chk["fail_code"]
                    detail = "zero-byte stalled files: %s" % ", ".join(stalled[:5])
                else:
                    detail = "0 zero-byte stalled files"
            elif kind == "platform_caps":
                fails = _platform_capability_failures(work_dir)
                measured = len(fails)
                threshold_str = "fail>=%g" % float(chk["fail_threshold"])
                if fails:
                    status, code = "FAIL", chk["fail_code"]
                    detail = "missing capabilities: %s" % ", ".join(fails)
                else:
                    detail = "Python %s, git, UTF-8, workspace writable" % sys.version.split()[0]
        except Exception as exc:
            status = "FAIL"
            code = "UNCATALOGUED_FAILURE"
            detail = "uncaught probe exception: %s: %s" % (type(exc).__name__, exc)

        if status == "OK":
            rem = {"code": "", "catalogued": "yes", "wake_model": "no", "owner_approval_needed": "no", "action": "none"}
        else:
            rem = evaluate_code(remed_map, code)

        status_rows.append({
            "check_id": cid,
            "category": chk["category"],
            "metric": metric,
            "status": status,
            "measured": measured,
            "unit": chk["unit"],
            "threshold": threshold_str,
            "code": rem["code"],
            "catalogued": rem["catalogued"],
            "wake_model": rem["wake_model"],
            "owner_approval_needed": rem["owner_approval_needed"],
            "action": rem["action"],
            "detail": detail,
        })

    # W18 core rule: wake a model ONLY on an uncatalogued failure (never on catalogued failures/warnings)
    wake_model = any(r["status"] != "OK" and (r["catalogued"] != "yes" or r["wake_model"] == "yes") for r in status_rows)
    has_fail = any(r["status"] == "FAIL" for r in status_rows)
    has_warn = any(r["status"] == "WARN" for r in status_rows)
    if has_fail:
        verdict = "WAKE-MODEL-UNCATALOGUED" if wake_model else "FAIL-CATALOGUED"
    elif has_warn:
        verdict = "WARN-CATALOGUED"
    else:
        verdict = "HEALTHY"

    digest_payload = json.dumps({
        "box": box_name,
        "profile": profile,
        "verdict": verdict,
        "wake_model": wake_model,
        "status_rows": [{k: r[k] for k in ("check_id", "status", "code", "catalogued", "wake_model")} for r in status_rows],
        "cleanup_candidates": [{k: c[k] for k in ("name", "dirty", "unique_commits", "recommendation")} for c in clones],
    }, sort_keys=True, separators=(",", ":")).encode("utf-8")
    receipt = hashlib.sha256(digest_payload).hexdigest()[:16]

    return {
        "ok": not has_fail,
        "verdict": verdict,
        "box": box_name,
        "profile": profile,
        "bench_drive": bench_drive,
        "wake_model": wake_model,
        "validation_errors": [],
        "status_rows": status_rows,
        "cleanup_candidates": clones,
        "receipt": receipt,
    }


def render_markdown(report):
    lines = [
        "## Box Doctor Report (W18)",
        "",
        "- **Box:** `%s` (`%s`) | **Verdict:** `%s` | **Wake model:** `%s` | **Receipt:** `%s`" % (
            report["box"], report["profile"] or "-", report["verdict"],
            "yes" if report["wake_model"] else "no", report["receipt"] or "-",
        ),
        "",
        "### Health Status Rows",
        "",
        "| ID | Metric | Status | Measured | Threshold | Code | Catalogued | Wake AI | Detail |",
        "|---|---|---|---:|---|---|---|---|---|",
    ]
    for r in report["status_rows"]:
        lines.append("| %s | %s | `%s` | %s %s | %s | %s | %s | %s | %s |" % (
            r["check_id"], r["metric"], r["status"], r["measured"], r["unit"],
            r["threshold"], r["code"] or "-", r["catalogued"], r["wake_model"], r["detail"],
        ))
    lines.extend([
        "",
        "### Cleanup Candidate Inventory (Read-Only)",
        "",
        "| Clone | GB | Age (d) | Branch | Dirty | Unique Commits | Recommendation | Owner Yes |",
        "|---|---:|---:|---|---|---:|---|---|",
    ])
    for c in report["cleanup_candidates"]:
        lines.append("| %s | %.3f | %.2f | `%s` | %s | %s | `%s` | %s |" % (
            c["name"], c["gb"], c["age_days"], c["branch"], c["dirty"],
            c["unique_commits"], c["recommendation"], c["owner_approval_needed"],
        ))
    if not report["cleanup_candidates"]:
        lines.append("| (none) | 0.000 | 0.00 | - | - | - | - | - |")
    return "\n".join(lines) + "\n"


def render_csv(report):
    buf = io.StringIO()
    cols = ["check_id", "category", "metric", "status", "measured", "unit", "threshold",
            "code", "catalogued", "wake_model", "owner_approval_needed", "action", "detail"]
    w = csv.DictWriter(buf, fieldnames=cols, lineterminator="\n")
    w.writeheader()
    for r in report["status_rows"]:
        w.writerow({k: r[k] for k in cols})
    return buf.getvalue()


def main(argv=None):
    ap = argparse.ArgumentParser(description="W18 row-driven box doctor and cleanup screener")
    sub = ap.add_subparsers(dest="cmd")

    p_chk = sub.add_parser("check", help="Validate box doctor rows against disk-caps.csv")
    p_chk.add_argument("--rows", default=DEFAULT_ROWS)

    p_diag = sub.add_parser("diagnose", help="Run health checks and clone cleanup inventory (read-only)")
    p_diag.add_argument("--work", default=os.getcwd())
    p_diag.add_argument("--box", default="unknown")
    p_diag.add_argument("--rows", default=DEFAULT_ROWS)
    p_diag.add_argument("--format", choices=("md", "json", "csv"), default="md")
    p_diag.add_argument("--now", type=float, default=None)
    p_diag.add_argument("--disk-free-gb", type=float, default=None)

    args = ap.parse_args(argv)
    cmd = args.cmd or "diagnose"

    if cmd == "check":
        errs = validate_rows(args.rows)
        if errs:
            for e in errs:
                print("FAIL: %s" % e)
            return 1
        checks, _ = _read_csv_checked(os.path.join(args.rows, "box-doctor-checks.csv"), CHECK_HEADER, "id")
        remeds, _ = _read_csv_checked(os.path.join(args.rows, "box-doctor-remediation.csv"), REMED_HEADER, "code")
        print("OK: %d health checks and %d remediation rows verified against disk-caps.csv" % (len(checks), len(remeds)))
        return 0

    report = diagnose(
        work_dir=getattr(args, "work", os.getcwd()),
        box_name=getattr(args, "box", "unknown"),
        rows_dir=getattr(args, "rows", DEFAULT_ROWS),
        now_ts=getattr(args, "now", None),
        disk_free_gb=getattr(args, "disk_free_gb", None),
    )
    fmt = getattr(args, "format", "md")
    if fmt == "json":
        print(json.dumps(report, indent=2, sort_keys=True))
    elif fmt == "csv":
        print(render_csv(report), end="")
    else:
        print(render_markdown(report), end="")
    return 0 if report["ok"] else 1


if __name__ == "__main__":
    sys.exit(main())
