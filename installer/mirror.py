#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
# DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
"""Workspace-local offline mirror bridge for WORK/.derpy/repo-mirror.git.

Staged to WORK/.derpy/mirror.py by the host check so any sandboxed agent — with or without the `derpy` CLI,
including containers and Windows AppContainer where local-directory git transport fails — can list, clone,
and fetch branches from the host-synced read-only mirror offline.

    python .derpy/mirror.py list
    python .derpy/mirror.py clone <dest> [--branch master] [--remote origin]
    python .derpy/mirror.py fetch <branch> [--clone .] [--remote mirror]

Standard library only; no network access; never pushes to the mirror.
"""
import argparse
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path

NO_WINDOW = getattr(subprocess, "CREATE_NO_WINDOW", 0)   # Windows opens a console per child otherwise, over whoever is at the PC

MIRROR_REF_OK = re.compile(r"[A-Za-z0-9._/-]+")
NAME_OK = re.compile(r"[A-Za-z0-9][A-Za-z0-9._-]{0,80}")


def git_safe(*a, cwd=None, stdin_text=None):
    """Run git with hooks disabled and safe.directory=* so cross-user sandboxes never trip dubious ownership."""
    r = subprocess.run(["git", "-c", "core.hooksPath=" + os.devnull, "-c", "safe.directory=*"] + list(a),
                       cwd=str(cwd) if cwd is not None else None,
                       input=stdin_text, capture_output=True, creationflags=NO_WINDOW, text=True)
    return r.returncode, r.stdout, r.stderr


def default_mirror():
    """Default bare mirror sitting alongside this script (WORK/.derpy/repo-mirror.git)."""
    return Path(__file__).resolve().parent / "repo-mirror.git"


def validate_ref(ref):
    if not (MIRROR_REF_OK.fullmatch(ref) and not ref.startswith(("/", ".")) and ".." not in ref and "//" not in ref):
        raise ValueError("invalid ref name: %r" % ref)


def validate_remote(remote):
    if not NAME_OK.fullmatch(remote):
        raise ValueError("invalid remote name: %r" % remote)


def mirror_heads(repo_dir):
    rc, out, _err = git_safe("for-each-ref", "--format=%(refname:short)\t%(objectname)\t%(committerdate:unix)",
                             "refs/heads", cwd=repo_dir)
    if rc != 0:
        return {}
    heads = {}
    for line in out.splitlines():
        parts = line.split("\t")
        if len(parts) == 3:
            try:
                heads[parts[0]] = (parts[1], int(parts[2]))
            except ValueError:
                pass
    return heads


def list_refs(mirror):
    """List refs currently mirrored in a bare mirror without network access."""
    mirror = Path(mirror)
    if not (mirror / "HEAD").exists():
        return []
    return [(b, sha, ctime) for b, (sha, ctime) in sorted(mirror_heads(mirror).items())]


def fetch_ref(mirror, clone, ref, remote="mirror"):
    """Fetch one branch from mirror into clone as refs/remotes/<remote>/<ref>.
    Tries local-object fast path, then direct bare-repo fetch, then an incremental bundle bridge (zero sh.exe)."""
    validate_ref(ref)
    validate_remote(remote)
    mirror = Path(mirror).resolve()
    clone = Path(clone).resolve()
    if not (mirror / "HEAD").exists():
        raise RuntimeError("no repo mirror at %s (wait for the host check or run derpy mirror sync)" % mirror)
    rc, out, _err = git_safe("rev-parse", "-q", "--verify", "refs/heads/" + ref, cwd=mirror)
    if rc != 0 or not out.strip():
        raise RuntimeError("ref %r is not in %s (check installer/mirror-refs.csv)" % (ref, mirror))
    target_sha = out.strip()
    dst_ref = "refs/remotes/%s/%s" % (remote, ref)

    # Already have the commit locally: advance the remote-tracking ref with zero I/O
    if git_safe("rev-parse", "-q", "--verify", target_sha + "^{commit}", cwd=clone)[0] == 0:
        rc_u, out_u, err_u = git_safe("update-ref", dst_ref, target_sha, cwd=clone)
        if rc_u != 0:
            raise RuntimeError("update-ref failed: " + (err_u or out_u).strip())
        return {"ref": ref, "sha": target_sha, "remote_ref": dst_ref, "via": "local-object"}

    # Direct bare-repo fetch (fast path on Linux, macOS, Docker, and standard Windows shells)
    rc_d, _out_d, _err_d = git_safe("fetch", "-q", "--no-tags", str(mirror),
                                    "+refs/heads/%s:%s" % (ref, dst_ref), cwd=clone)
    if rc_d == 0:
        return {"ref": ref, "sha": target_sha, "remote_ref": dst_ref, "via": "direct"}

    # Windows AppContainer fallback: incremental read-only bundle from the mirror (zero sh.exe)
    rc_g, gd_out, gd_err = git_safe("rev-parse", "--git-dir", cwd=clone)
    if rc_g != 0:
        raise RuntimeError("not a git repository: %s (%s)" % (clone, gd_err.strip()))
    git_dir = Path(gd_out.strip())
    if not git_dir.is_absolute():
        git_dir = clone / git_dir
    tmp_bundle = git_dir / ("derpy-mirror-%d.bundle" % os.getpid())
    rc_t, tips_out, _ = git_safe("for-each-ref", "--format=%(objectname)", "--sort=-committerdate", cwd=clone)
    tips = list(dict.fromkeys(ln.strip() for ln in tips_out.splitlines() if ln.strip()))[:64] if rc_t == 0 else []
    negatives = []
    if tips:
        rc_c, chk_out, _ = git_safe("cat-file", "--batch-check=%(objectname) %(objecttype)",
                                    cwd=mirror, stdin_text="\n".join(tips) + "\n")
        if rc_c == 0:
            negatives = ["^" + ln.split()[0] for ln in chk_out.splitlines()
                         if ln.endswith(" commit") and not ln.startswith(target_sha + " ")]
    try:
        rc_b, out_b, err_b = git_safe("bundle", "create", "-q", str(tmp_bundle), "refs/heads/" + ref, *negatives,
                                      cwd=mirror)
        if rc_b != 0 and negatives:
            rc_b, out_b, err_b = git_safe("bundle", "create", "-q", str(tmp_bundle), "refs/heads/" + ref, cwd=mirror)
        if rc_b != 0:
            raise RuntimeError("mirror bundle create failed: " + (err_b or out_b).strip())
        rc_f, out_f, err_f = git_safe("fetch", "-q", "--no-tags", str(tmp_bundle),
                                      "+refs/heads/%s:%s" % (ref, dst_ref), cwd=clone)
        if rc_f != 0:
            raise RuntimeError("mirror bundle fetch failed: " + (err_f or out_f).strip())
    finally:
        try:
            tmp_bundle.unlink(missing_ok=True)
        except OSError:
            pass
    return {"ref": ref, "sha": target_sha, "remote_ref": dst_ref, "via": "bundle-bridge"}


def _default_branch(mirror):
    heads = mirror_heads(mirror)
    rc, out, _ = git_safe("symbolic-ref", "--short", "HEAD", cwd=mirror)
    if rc == 0 and out.strip() in heads:
        return out.strip()
    if "master" in heads:
        return "master"
    if heads:
        return sorted(heads)[0]
    raise RuntimeError("mirror at %s has no branches yet" % mirror)


def clone_repo(mirror, dst, branch=None, remote="origin", depth=None):
    """Clone one branch from mirror into a fresh directory dst.
    Tries direct git clone first; on local-transport failure (e.g. Windows AppContainer), uses the bundle bridge.
    depth: a shallow clone of that many commits (disk-caps.csv clone_each). A local path ignores --depth, so the
    direct clone goes through a file:// URL then; the bundle bridge always brings the whole branch."""
    validate_remote(remote)
    mirror = Path(mirror).resolve()
    dst = Path(dst).resolve()
    if not (mirror / "HEAD").exists():
        raise RuntimeError("no repo mirror at %s (wait for the host check or run derpy mirror sync)" % mirror)
    branch = branch or _default_branch(mirror)
    validate_ref(branch)
    rc, out, _ = git_safe("rev-parse", "-q", "--verify", "refs/heads/" + branch, cwd=mirror)
    if rc != 0 or not out.strip():
        raise RuntimeError("branch %r is not in %s (check installer/mirror-refs.csv)" % (branch, mirror))
    target_sha = out.strip()
    if dst.exists() and (not dst.is_dir() or any(dst.iterdir())):
        raise RuntimeError("destination already exists and is not empty: %s" % dst)

    existed = dst.exists()
    dst.parent.mkdir(parents=True, exist_ok=True)
    shallow = ["--depth", str(int(depth))] if depth else []
    src = mirror.as_uri() if depth else str(mirror)
    rc_c, _out_c, _err_c = git_safe("clone", "-q", "--no-tags", *shallow, "--origin", remote, "--branch", branch,
                                    src, str(dst))
    if rc_c == 0:
        return {"dst": str(dst), "branch": branch, "sha": target_sha, "remote": remote, "via": "direct"}

    if not existed and dst.exists():
        shutil.rmtree(dst, ignore_errors=True)
    rc_i, out_i, err_i = git_safe("init", "-q", "-b", branch, str(dst))
    if rc_i != 0:
        raise RuntimeError("git init failed: " + (err_i or out_i).strip())
    git_safe("remote", "add", remote, str(mirror), cwd=dst)
    fetch_ref(mirror, dst, branch, remote=remote)
    dst_ref = "refs/remotes/%s/%s" % (remote, branch)
    rc_co, out_co, err_co = git_safe("checkout", "-q", "-B", branch, dst_ref, cwd=dst)
    if rc_co != 0:
        raise RuntimeError("git checkout failed: " + (err_co or out_co).strip())
    git_safe("branch", "--set-upstream-to=%s/%s" % (remote, branch), branch, cwd=dst)
    return {"dst": str(dst), "branch": branch, "sha": target_sha, "remote": remote, "via": "bundle-bridge"}


def main(argv=None):
    ap = argparse.ArgumentParser(description="Offline repo-mirror bridge (list, clone, fetch)")
    ap.add_argument("--mirror", default=None, help="path to bare repo-mirror.git (default: beside this script)")
    sub = ap.add_subparsers(dest="cmd")

    sub.add_parser("list", help="list branches mirrored in repo-mirror.git")

    p_clone = sub.add_parser("clone", help="clone a branch from repo-mirror.git into a fresh directory")
    p_clone.add_argument("dest", help="destination directory for the fresh clone")
    p_clone.add_argument("--branch", default=None, help="branch to check out (default: mirror HEAD / master)")
    p_clone.add_argument("--remote", default="origin", help="remote name (default: origin)")
    p_clone.add_argument("--depth", type=int, default=None,
                         help="shallow clone of this many commits (one working clone per task: disk-caps.csv)")

    p_fetch = sub.add_parser("fetch", help="fetch a branch from repo-mirror.git into an existing clone")
    p_fetch.add_argument("ref", help="branch name in repo-mirror.git")
    p_fetch.add_argument("--clone", default=".", help="path to existing git clone (default: current directory)")
    p_fetch.add_argument("--remote", default="mirror", help="remote namespace (default: mirror)")

    a = ap.parse_args(argv)
    mirror = Path(a.mirror) if a.mirror else default_mirror()
    cmd = a.cmd or "list"
    try:
        if cmd == "list":
            refs = list_refs(mirror)
            if not refs:
                print("mirror is empty or not synced yet (%s)" % mirror)
                return 0
            for b, sha, _ts in refs:
                print("%-44s %s" % (b, sha[:10]))
            return 0
        if cmd == "clone":
            res = clone_repo(mirror, a.dest, branch=a.branch, remote=a.remote, depth=a.depth)
            print("cloned %s (%s) into %s via %s" % (res["branch"], res["sha"][:10], res["dst"], res["via"]))
            return 0
        if cmd == "fetch":
            res = fetch_ref(mirror, a.clone, a.ref, remote=a.remote)
            print("fetched %s (%s) -> %s via %s" % (res["ref"], res["sha"][:10], res["remote_ref"], res["via"]))
            return 0
    except (ValueError, RuntimeError) as e:
        print(str(e), file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
