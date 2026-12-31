#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
# DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
"""One mutation runner for every folder: the mutants are rows, the runner is shared.

A mutant is a row in FOLDER/mutants.csv (file, old, new, why, and an optional suite; new may be blank to delete): `old` must occur exactly
once in `file` (a path from FOLDER, `../` allowed), and the folder's suite must fail once it is replaced by `new`.
In old and new, \\n means a newline and \\\\ a backslash. FOLDER/mutate.csv (key,value rows, optional) says how to run the suite:
  suite     the command, run inside the folder's copy (default: python -m unittest; "python" means this interpreter)
  timeout   seconds per run (default 600)
  needs     what a full run wants from the environment, printed first (for example DERPY_PG_URL for Postgres)
  skips_ok  how many skips are known to be harmless here (a check of an outside vendor's tool, not of our code)
  links     "no" makes the mirror one real copy of the repository, reset between mutants, for suites that refuse
            paths reached through a link (process-log's docs check refuses any path that resolves outside the repo)

A skipped test can't catch anything, so the unmutated suite must also run with no skips (unittest "skipped=N",
pytest "N skipped") beyond `skips_ok`: otherwise the run stops with exit 3 and names the skips, because survivors would mean only that
a service such as Postgres was missing. --allow-skips runs anyway and labels the score PARTIAL.

Every mutant runs in a fresh temporary tree that mirrors the repository: the folders it mutates are real copies, and
everything else is a symbolic link back to the repository, so modules that import their neighbours still find them.
The real source is never edited, even when a run is killed. The unmutated suite runs first: if it fails or runs 0 tests, no mutant
can be judged and the run stops.

Verdicts, strictest first (as in semantic-layer/ux/mut_verdict.js, a crash is never a catch):
  caught    the suite ran and a check failed ("FAIL:" from unittest, or a "FAIL " line)
  error     the suite ran and a test raised from the mutated code, with no assertion failing: counted as caught,
            and listed so a reviewer can see which mutants the tests notice only by an exception
  crash     the suite exited non-zero without running its tests (a syntax or import error): not caught
  timeout   not caught
  survived  the suite passed: not caught
  stale     `old` isn't in `file` exactly once: the row needs updating

  python tools/mutate/run.py FOLDER [--only TEXT ...] [--suite CMD] [--timeout S] [--allow-skips]
Exit 0 only when every mutant is caught (or errors) and no test skipped. Standard library only.
"""
import argparse
import contextlib
import csv
import hashlib
import os
import re
import shlex
import shutil
import stat
import subprocess
import sys
import tempfile
import time

SKIPS = re.compile(r"skipped=(\d+)|(\d+) skipped")
FAILED = re.compile(r"^(FAIL: |FAIL )", re.M)
ERRORED = re.compile(r"^ERROR: ", re.M)
RAN = re.compile(r"^Ran (\d+) tests?", re.M)
NO_TESTS = re.compile(r"(?:^Ran 0 tests?\b|\bno tests ran\b|\bcollected 0 items\b)", re.M)
COUNTED = ("caught", "error")
IGNORE = shutil.ignore_patterns("__pycache__", "node_modules", ".git")


def read_rows(path):
    with open(path, newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def unescape(s):
    """In a mutants CSV, \\n is a newline and \\\\ a backslash; any other backslash stays as written."""
    return re.sub(r"\\(\\|n)", lambda m: "\n" if m.group(1) == "n" else "\\", s)


def escape(s):
    return s.replace("\\", "\\\\").replace("\n", "\\n")


def load(path):
    rows = read_rows(path)
    for r in rows:
        missing = [k for k in ("file", "old", "why") if not (r.get(k) or "").strip()]
        if missing:
            raise ValueError("mutant row %r is missing %s" % (r, ", ".join(missing)))
        r["old"], r["new"] = unescape(r["old"]), unescape(r.get("new") or "")
    return rows


def settings(folder):
    p = os.path.join(folder, "mutate.csv")
    s = {"suite": "python -m unittest", "timeout": "600", "needs": "", "skips_ok": "0", "links": "yes"}
    if os.path.exists(p):
        s.update({r["key"]: r["value"] for r in read_rows(p)})
    return s


def verdict(rc, out):
    if rc is None:
        return "timeout"
    if rc == 0:
        return "survived"
    if NO_TESTS.search(out) or "Failed to import test module" in out or "_FailedTest" in out:
        return "crash"
    if FAILED.search(out) or re.search(r"^FAILED .+::", out, re.M):
        return "caught"
    ran = RAN.search(out)
    if ERRORED.search(out) and ran and int(ran.group(1)) > 0:
        return "error"
    return "crash"


def repo_root(folder):
    try:
        out = subprocess.run(["git", "-C", folder, "rev-parse", "--show-toplevel"], capture_output=True, text=True,
                             check=True).stdout.strip()
        if out:
            return out
    except (OSError, subprocess.CalledProcessError):
        pass
    here_root = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    real_folder = os.path.realpath(folder)
    real_here = os.path.realpath(here_root)
    try:
        if os.path.commonpath([real_here, real_folder]) == real_here and real_folder != real_here:
            return here_root
    except ValueError:
        pass
    return os.path.abspath(folder)


COPY_ONLY = False  # set by `links,no` in mutate.csv: the mirror is all real copies


def link(src, dst):
    """A link from dst to src. Windows without the symlink privilege (WinError 1314): a folder becomes a junction,
    and if junctions are also blocked (e.g. AppContainer WinError 5), falls back to a copy so the mirror still works."""
    try:
        if COPY_ONLY:
            raise OSError("links,no: copy instead")
        os.symlink(src, dst)
    except OSError:
        if os.path.isdir(src):
            try:
                if COPY_ONLY:
                    raise ImportError("links,no")
                import _winapi  # only reached on Windows
                _winapi.CreateJunction(src, dst)
            except (ImportError, AttributeError, OSError):
                # _winapi.CreateJunction creates an empty directory at dst before DeviceIoControl fails (WinError 5)
                if os.path.isdir(dst) and not is_link(dst):
                    shutil.rmtree(dst, ignore_errors=True)
                shutil.copytree(src, dst, ignore=IGNORE)
        else:
            shutil.copy2(src, dst)


def is_link(p):
    return os.path.islink(p) or (hasattr(os.path, "isjunction") and os.path.isjunction(p))


def unlink(p):
    if os.path.islink(p) or not os.path.isdir(p):
        os.unlink(p)
    else:
        os.rmdir(p)  # a junction: removes the link, never the folder it points at


def materialize(root, tmp, rel):
    """Make tmp/rel a real copy: each linked folder on the way down becomes a real folder of links, then rel is copied."""
    parts = [p for p in rel.replace(os.sep, "/").split("/") if p and p != "."]
    cur = tmp
    for i, part in enumerate(parts):
        nxt = os.path.join(cur, part)
        src = os.path.join(root, *parts[:i + 1])
        if is_link(nxt):
            unlink(nxt)
            if i == len(parts) - 1:
                shutil.copytree(src, nxt, ignore=IGNORE)
            else:
                os.mkdir(nxt)
                for child in os.listdir(src):
                    link(os.path.join(src, child), os.path.join(nxt, child))
        cur = nxt


@contextlib.contextmanager
def mirror(root, folder_rel, targets):
    """A temporary mirror of the repository (build_tree). Every link is removed before the folder is deleted, so the
    cleanup can never reach through a link or a Windows junction into the real repository."""
    tmp = tempfile.mkdtemp(prefix="mutate-")
    try:
        build_tree(root, folder_rel, targets, tmp)
        yield tmp
    finally:
        try:
            _force_remove(tmp)
        except OSError:
            shutil.rmtree(tmp, ignore_errors=True)


def build_tree(root, folder_rel, targets, tmp):
    """tmp mirrors the repository by links; the folder and each mutated file's folder become real copies."""
    for name in os.listdir(root):
        if name != ".git":
            link(os.path.join(root, name), os.path.join(tmp, name))
    done = []
    for rel in sorted({folder_rel, *(os.path.dirname(t) for t in targets)}, key=len):
        rel = os.path.normpath(rel)
        if rel.startswith("..") or any(rel == d or rel.startswith(d + os.sep) for d in done):
            continue
        if rel == ".":
            continue
        materialize(root, tmp, rel)
        done.append(rel)
    for target in targets:
        dst = os.path.join(tmp, target)
        if is_link(dst):
            unlink(dst)
            shutil.copy2(os.path.join(root, target), dst)


def run_suite(cwd, suite, timeout):
    cmd = [sys.executable if w == "python" else w for w in shlex.split(suite)]
    try:
        r = subprocess.run(cmd, cwd=cwd, capture_output=True, text=True, timeout=timeout,
                           env=dict(os.environ, PYTHONPATH="", PYTHONDONTWRITEBYTECODE="1"))
        return r.returncode, r.stdout + "\n" + r.stderr
    except subprocess.TimeoutExpired:
        return None, "over %ss" % timeout


def _paths(folder, root):
    folder = os.path.abspath(folder)
    root = root or repo_root(folder)
    return root, os.path.relpath(folder, root)


def _can_link_dir(root):
    """True when symlinks or NTFS junctions work for directories; False when pure copy fallback is needed."""
    probe_dir = next((os.path.join(root, n) for n in os.listdir(root)
                      if n != ".git" and os.path.isdir(os.path.join(root, n))), None)
    if not probe_dir:
        return True
    tmp = tempfile.mkdtemp(prefix="mutate-probe-")
    dst = os.path.join(tmp, "p")
    try:
        try:
            os.symlink(probe_dir, dst)
            return True
        except OSError:
            try:
                import _winapi
                _winapi.CreateJunction(probe_dir, dst)
                return True
            except (ImportError, AttributeError, OSError):
                return False
    finally:
        if is_link(dst):
            unlink(dst)
        shutil.rmtree(tmp, ignore_errors=True)


def _file_digest(path):
    h = hashlib.blake2b(digest_size=16)
    with open(path, "rb") as fh:
        while True:
            chunk = fh.read(65536)
            if not chunk:
                break
            h.update(chunk)
    return h.digest()


def _file_meta(st):
    return (st.st_size, st.st_mtime_ns, st.st_ctime_ns, stat.S_IMODE(st.st_mode), st.st_uid, st.st_gid, st.st_ino)


def _dir_meta(st):
    return (stat.S_IMODE(st.st_mode), st.st_uid, st.st_gid, st.st_atime_ns, st.st_mtime_ns)


def _ensure_dir_accessible(path):
    try:
        st = os.lstat(path)
        mode = stat.S_IMODE(st.st_mode)
        if os.name != "nt" and (mode & 0o700) != 0o700:
            os.chmod(path, mode | 0o700)
    except OSError:
        pass


def _set_dir_times(path, atime_ns, mtime_ns, exp_mode=None):
    try:
        os.utime(path, ns=(atime_ns, mtime_ns))
    except PermissionError:
        os.chmod(path, 0o700)
        try:
            os.utime(path, ns=(atime_ns, mtime_ns))
        finally:
            if exp_mode is not None:
                os.chmod(path, exp_mode)


def _restore_dir_meta(path, meta):
    exp_mode, exp_uid, exp_gid, exp_atime_ns, exp_mtime_ns = meta
    st = os.lstat(path)
    if (st.st_uid, st.st_gid) != (exp_uid, exp_gid) and hasattr(os, "chown"):
        try:
            os.chown(path, exp_uid, exp_gid)
            st = os.lstat(path)
        except OSError:
            pass
    if (st.st_atime_ns, st.st_mtime_ns) != (exp_atime_ns, exp_mtime_ns):
        _set_dir_times(path, exp_atime_ns, exp_mtime_ns, exp_mode=exp_mode)
        st = os.lstat(path)
    if stat.S_IMODE(st.st_mode) != exp_mode:
        os.chmod(path, exp_mode)


def _snapshot_tree(tmp):
    """Record every dir and file (including permissions and ownership) so copy-fallback runs reset all writable paths."""
    dirs = {}
    files = {}
    recent = time.time_ns() - 5_000_000_000
    root_meta = _dir_meta(os.lstat(tmp))
    stack = [("", tmp)]
    while stack:
        rel_dir, cur = stack.pop()
        with os.scandir(cur) as it:
            for e in it:
                rel = os.path.join(rel_dir, e.name) if rel_dir else e.name
                if is_link(e.path):
                    continue
                st = e.stat(follow_symlinks=False)
                if e.is_dir(follow_symlinks=False):
                    dirs[rel] = _dir_meta(st)
                    stack.append((rel, e.path))
                else:
                    files[rel] = _file_meta(st)
    # Content-hash small trees completely, plus any file touched near snapshot time (guards coarse mtime ticks)
    hash_all = len(files) <= 200
    digests = {rel: _file_digest(os.path.join(tmp, rel))
               for rel, meta in files.items() if hash_all or meta[1] >= recent}
    # Apply directory timestamps bottom-up and re-stat so scan-induced atime advances are reset before baseline
    # and filesystems where os.utime rounds timestamps (e.g. 9p) store a representable value before baseline.
    for rel in sorted(dirs, key=lambda p: p.count(os.sep), reverse=True):
        p = os.path.join(tmp, rel)
        mode, _, _, atime_ns, mtime_ns = dirs[rel]
        _set_dir_times(p, atime_ns, mtime_ns, exp_mode=mode)
        dirs[rel] = _dir_meta(os.lstat(p))
    _set_dir_times(tmp, root_meta[3], root_meta[4], exp_mode=root_meta[0])
    root_meta = _dir_meta(os.lstat(tmp))
    return {"root_meta": root_meta, "dirs": dirs, "files": files, "digests": digests}


def _force_remove(path):
    """Remove a file, link, or directory tree inside tmp, clearing read-only bits if a test set them."""
    if is_link(path):
        unlink(path)
        return
    if os.path.isdir(path):
        _ensure_dir_accessible(path)
        for here, dirs, files in os.walk(path, topdown=True, followlinks=False):
            _ensure_dir_accessible(here)
            for name in list(dirs) + files:
                p = os.path.join(here, name)
                if is_link(p):
                    unlink(p)
                    if name in dirs:
                        dirs.remove(name)
                elif name in dirs:
                    _ensure_dir_accessible(p)

        def _fix(fn, p, _exc):
            parent = os.path.dirname(p)
            if parent and os.path.isdir(parent):
                try:
                    os.chmod(parent, 0o700)
                except OSError:
                    pass
            try:
                os.chmod(p, 0o700)
            except OSError:
                pass
            fn(p)
        kw = {"onexc": _fix} if sys.version_info >= (3, 12) else {"onerror": _fix}
        shutil.rmtree(path, **kw)
    else:
        try:
            os.unlink(path)
        except PermissionError:
            parent = os.path.dirname(path)
            if parent and os.path.isdir(parent):
                try:
                    os.chmod(parent, 0o700)
                except OSError:
                    pass
            os.chmod(path, 0o600)
            os.unlink(path)


def _restore_file(src, dst, exp_uid=None, exp_gid=None):
    parent = os.path.dirname(dst)
    os.makedirs(parent, exist_ok=True)
    if os.path.lexists(dst):
        _force_remove(dst)
    try:
        shutil.copy2(src, dst)
    except PermissionError:
        os.chmod(parent, 0o700)
        shutil.copy2(src, dst)
    if exp_uid is not None and exp_gid is not None and hasattr(os, "chown"):
        st = os.lstat(dst)
        if (st.st_uid, st.st_gid) != (exp_uid, exp_gid):
            try:
                os.chown(dst, exp_uid, exp_gid)
            except OSError:
                pass


def _reset_tree(root, tmp, snap, force=()):
    """Reset every writable path in tmp back to root so neither baseline nor any mutant can leak state."""
    expected_dirs = snap["dirs"]
    expected_files = snap["files"]
    digests = snap["digests"]
    force_set = {os.path.normpath(p) for p in force if p}
    seen_dirs = set()
    seen_files = set()

    _ensure_dir_accessible(tmp)
    stack = [("", tmp)]
    while stack:
        rel_dir, cur = stack.pop()
        _ensure_dir_accessible(cur)
        with os.scandir(cur) as it:
            entries = list(it)
        for e in entries:
            rel = os.path.join(rel_dir, e.name) if rel_dir else e.name
            if is_link(e.path):
                unlink(e.path)
                continue
            if e.is_dir(follow_symlinks=False):
                if rel not in expected_dirs:
                    _force_remove(e.path)
                else:
                    seen_dirs.add(rel)
                    _ensure_dir_accessible(e.path)
                    stack.append((rel, e.path))
            else:
                if rel not in expected_files:
                    _force_remove(e.path)
                    continue
                seen_files.add(rel)
                st = e.stat(follow_symlinks=False)
                exp = expected_files[rel]
                changed = rel in force_set or _file_meta(st) != exp
                if not changed and rel in digests:
                    changed = _file_digest(e.path) != digests[rel]
                if changed:
                    _restore_file(os.path.join(root, rel), e.path, exp_uid=exp[4], exp_gid=exp[5])
                    expected_files[rel] = _file_meta(os.lstat(e.path))

    for rel in sorted(expected_dirs.keys() - seen_dirs, key=lambda p: p.count(os.sep)):
        os.makedirs(os.path.join(tmp, rel), exist_ok=True)
    for rel in sorted(expected_files.keys() - seen_files):
        dst = os.path.join(tmp, rel)
        exp = expected_files[rel]
        _restore_file(os.path.join(root, rel), dst, exp_uid=exp[4], exp_gid=exp[5])
        expected_files[rel] = _file_meta(os.lstat(dst))
    # Restore directory timestamps, permissions, and ownership bottom-up after all child cleanup and restores
    for rel in sorted(expected_dirs, key=lambda p: p.count(os.sep), reverse=True):
        _restore_dir_meta(os.path.join(tmp, rel), expected_dirs[rel])
    if "root_meta" in snap:
        _restore_dir_meta(tmp, snap["root_meta"])


def _run_one_in(root, folder_rel, m, suite, timeout, shared_tmp=None, snapshot=None):
    # An absolute file would replace the folder in os.path.join and point the write outside the disposable copy,
    # so refuse it, then check the resolved path really sits inside the repository before reading or writing.
    if os.path.isabs(m["file"]) or os.path.splitdrive(m["file"])[0]:
        return "stale", "file must be a path relative to the folder, not an absolute path"
    target_rel = os.path.normpath(os.path.join(folder_rel, m["file"]))
    real_root = os.path.realpath(root)
    if target_rel.startswith("..") or os.path.isabs(target_rel) or \
            os.path.commonpath([real_root, os.path.realpath(os.path.join(root, target_rel))]) != real_root:
        return "stale", "file is outside the repository"
    path = os.path.join(root, target_rel)
    if not os.path.isfile(path):
        return "stale", "missing target file"
    with open(path, encoding="utf-8", newline="") as f:
        src = f.read()
    sep = "\r\n" if "\r\n" in src else "\n"
    old, new = (m[k].replace("\r\n", "\n").replace("\n", sep) for k in ("old", "new"))
    n = src.count(old)
    if n != 1:
        return "stale", "old text found %d times (must be exactly once)" % n
    if shared_tmp is None:
        with mirror(root, folder_rel, [target_rel]) as tmp:
            dest = os.path.realpath(os.path.join(tmp, target_rel))
            if os.path.commonpath([os.path.realpath(tmp), dest]) != os.path.realpath(tmp):
                return "stale", "target is not a private copy"
            with open(dest, "w", encoding="utf-8", newline="\n") as f:
                f.write(src.replace(old, new))
            rc, out = run_suite(os.path.join(tmp, folder_rel), suite, timeout)
        return verdict(rc, out), _why(out)
    if os.path.commonpath([os.path.realpath(shared_tmp), os.path.realpath(os.path.join(shared_tmp, target_rel))]) != os.path.realpath(shared_tmp):
        return _run_one_in(root, folder_rel, m, suite, timeout)
    try:
        with open(os.path.join(shared_tmp, target_rel), "w", encoding="utf-8", newline="\n") as f:
            f.write(src.replace(old, new))
        rc, out = run_suite(os.path.join(shared_tmp, folder_rel), suite, timeout)
    finally:
        _reset_tree(root, shared_tmp, snapshot, force=(target_rel,))
    return verdict(rc, out), _why(out)


def run_one(folder, m, suite, timeout, root=None):
    root, folder_rel = _paths(folder, root)
    return _run_one_in(root, folder_rel, m, suite, timeout)


def baseline(folder, suite, timeout, root=None):
    root, folder_rel = _paths(folder, root)
    with mirror(root, folder_rel, []) as tmp:
        return run_suite(os.path.join(tmp, folder_rel), suite, timeout)


def skipped(out):
    """How many tests the suite skipped, from unittest's "skipped=N" or pytest's "N skipped"."""
    return sum(int(a or b) for line in out.splitlines()
               if re.match(r"^(?:OK |FAILED |={2,}|[0-9]+ .* in [0-9.]+s)", line)
               for a, b in SKIPS.findall(line))


def _skip_lines(out):
    return [ln.strip() for ln in out.splitlines() if re.search(r"\bskipped\b", ln) and not SKIPS.search(ln)][:10]


def _why(out):
    m = re.search(r"^(?:FAIL|ERROR):? ?([^\n]*)", out, re.M)
    if m:
        return m.group(1)[:100]
    err = [ln for ln in out.splitlines() if re.search(r"Error|Exception", ln)]
    return (err[-1] if err else "")[:100]


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("folder")
    ap.add_argument("--only", nargs="*", default=[], help="run only mutants whose why or old text contains one of these")
    ap.add_argument("--suite")
    ap.add_argument("--timeout", type=float)
    ap.add_argument("--allow-skips", action="store_true", help="judge mutants even though some tests skip (PARTIAL)")
    a = ap.parse_args(argv)
    s = settings(a.folder)
    suite, timeout = a.suite or s["suite"], a.timeout or float(s["timeout"])
    rows = load(os.path.join(a.folder, "mutants.csv"))
    if a.only:
        rows = [m for m in rows if any(o in m["why"] or o in m["old"] for o in a.only)]
    if not rows:
        print("no matching mutants")
        return 2
    if s["needs"]:
        print("needs: " + s["needs"])
    root, folder_rel = _paths(a.folder, None)
    global COPY_ONLY
    COPY_ONLY = s["links"] == "no"
    use_shared = COPY_ONLY or not _can_link_dir(root)
    ctx = mirror(root, folder_rel, []) if use_shared else contextlib.nullcontext(None)
    # A row may name its own suite (a `suite` column): a folder with several test files runs only the one that
    # covers that row's file, instead of the whole folder suite for every mutant. --suite overrides every row.
    for m in rows:
        m["suite"] = a.suite or (m.get("suite") or "").strip() or suite
    with ctx as shared_tmp:
        snap = _snapshot_tree(shared_tmp) if shared_tmp is not None else None
        skips = 0
        for each in dict.fromkeys(m["suite"] for m in rows):
            if shared_tmp is not None:
                rc, out = run_suite(os.path.join(shared_tmp, folder_rel), each, timeout)
                _reset_tree(root, shared_tmp, snap)
            else:
                rc, out = baseline(a.folder, each, timeout, root=root)
            if rc != 0:
                print("the unmutated suite (%s) fails, so no mutant can be judged:\n%s" % (each, out[-2000:]))
                return 2
            ran = RAN.search(out)
            if (ran and int(ran.group(1)) == 0) or NO_TESTS.search(out):
                print("the unmutated suite (%s) ran 0 tests, so no mutant can be judged:\n%s" % (each, out[-2000:]))
                return 2
            skips += skipped(out)
        skips = max(0, skips - int(s["skips_ok"]))
        if skips and not a.allow_skips:
            print("the unmutated suite skips %d test(s), so survivors would only mean a missing service, not a gap:" % skips)
            for ln in _skip_lines(out):
                print("  " + ln)
            print("set up what `needs` says and run again (the suite with -v names each skip), or pass --allow-skips for a PARTIAL score")
            return 3
        tally = {}
        for m in rows:
            v, why = _run_one_in(root, folder_rel, m, m["suite"], timeout, shared_tmp=shared_tmp, snapshot=snap)
            tally[v] = tally.get(v, 0) + 1
            print("%-8s %-48s %s" % (v.upper(), m["why"][:48], "" if v == "caught" else why), flush=True)
    counted = sum(tally.get(k, 0) for k in COUNTED)
    print(("PARTIAL (%d tests skipped): " % skips if skips else "") + "%d of %d mutants caught" % (counted, len(rows)) +
          "".join("; %d %s" % (n, k) for k, n in sorted(tally.items()) if k != "caught"))
    return 0 if counted == len(rows) and not skips else 1


if __name__ == "__main__":
    sys.exit(main())
