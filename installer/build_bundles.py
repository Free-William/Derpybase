#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
# DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
"""build_bundles: the downloadable installers, one zip per operating system.

  python installer/build_bundles.py OUT_DIR [--ref LABEL]

Each zip holds DERPYBase (this checkout, without .git) and one double-click launcher that runs the same
installer as the one-line command, from the files in the zip instead of a download:

  DERPYBase-macOS.zip     Install DERPYBase.command
  DERPYBase-Windows.zip   Install DERPYBase.bat
  DERPYBase-Linux.zip     install-derpybase.sh

The installer still fetches uv, Python 3.12 and the packages you pick (each licence-checked); nothing else is
bundled, so no third-party binary is redistributed in these zips. Check: each zip opens, holds the kernel and
the launcher, and its launcher is executable where that matters.
"""
import os
import stat
import subprocess
import sys
import zipfile

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(HERE)
SKIP_DIRS = {".git", "__pycache__", ".pytest_cache", "node_modules"}
LAUNCHERS = {"macOS": "Install DERPYBase.command", "Windows": "Install DERPYBase.bat", "Linux": "install-derpybase.sh"}
README = """DERPYBase {os}

1. Unzip this folder anywhere (your Downloads folder is fine).
2. Double-click "{launcher}".{extra}
3. When it says "All set!", Derpy Home opens in your browser. Next time, type `derpy` in a terminal{also}.

No admin rights needed. Everything stays on your computer. The installer downloads uv, a private Python 3.12
and the packages you pick (each one licence-checked); it asks before adding the optional ones.
Remove it any time with `derpy uninstall`. Built from {commit}.
"""
EXTRA = {"macOS": "\n   The first time, macOS may say it can't check the developer: right-click the file, choose Open, then Open.",
         "Windows": "\n   If Windows SmartScreen appears, choose \"More info\", then \"Run anyway\".",
         "Linux": "\n   If double-clicking opens a text editor, run it from a terminal instead: sh install-derpybase.sh"}
ALSO = {"macOS": "", "Windows": " or double-click DERPYBase on your desktop", "Linux": " or pick DERPYBase in your apps menu"}


def files(skip=()):
    skip = {os.path.abspath(x) for x in skip}
    for root, dirs, names in os.walk(REPO):
        dirs[:] = sorted(d for d in dirs if d not in SKIP_DIRS and os.path.abspath(os.path.join(root, d)) not in skip)
        for n in sorted(names):
            if n.endswith(".pyc") or n == ".git":   # a worktree's .git is a file pointing at the main repo
                continue
            full = os.path.join(root, n)
            yield full, os.path.relpath(full, REPO).replace(os.sep, "/")


def add(z, full, arc, executable=False):
    info = zipfile.ZipInfo.from_file(full, arc)
    mode = os.stat(full).st_mode
    if executable:
        mode |= stat.S_IXUSR | stat.S_IXGRP | stat.S_IXOTH
    info.external_attr = (mode & 0xFFFF) << 16
    info.compress_type = zipfile.ZIP_DEFLATED
    with open(full, "rb") as f:
        z.writestr(info, f.read())


def build(out_dir):
    os.makedirs(out_dir, exist_ok=True)
    try:
        commit = subprocess.run(["git", "-C", REPO, "rev-parse", "HEAD"], capture_output=True, text=True, encoding="utf-8", errors="replace").stdout.strip()
    except OSError:
        commit = ""
    made = []
    for osname, launcher in LAUNCHERS.items():
        path = os.path.join(out_dir, "DERPYBase-%s.zip" % osname)
        with zipfile.ZipFile(path, "w") as z:
            for full, rel in files(skip=[out_dir]):     # never zip the zips
                add(z, full, "DERPYBase/DERPYBase/" + rel, executable=rel.endswith(".sh"))
            if commit:
                c = zipfile.ZipInfo("DERPYBase/DERPYBase/installer/COMMIT")
                c.external_attr = 0o644 << 16
                z.writestr(c, commit + "\n")
            add(z, os.path.join(HERE, "launchers", launcher), "DERPYBase/" + launcher, executable=True)
            readme = zipfile.ZipInfo("DERPYBase/READ ME FIRST.txt")
            readme.external_attr = 0o644 << 16
            readme.compress_type = zipfile.ZIP_DEFLATED
            z.writestr(readme, README.format(
                os=osname, launcher=launcher, extra=EXTRA[osname], also=ALSO[osname],
                commit=("commit " + commit[:7]) if commit else "a local copy"))
        with zipfile.ZipFile(path) as z:            # the check
            names = set(z.namelist())
            assert "DERPYBase/" + launcher in names, launcher
            assert "DERPYBase/DERPYBase/kernel/derpybase_mini.py" in names
            assert "DERPYBase/DERPYBase/installer/derpy.py" in names
            assert not any("/.git/" in n for n in names)
            assert not any(n.endswith(".zip") and "DERPYBase-" in n for n in names), "a bundle inside a bundle"
            if osname != "Windows":
                mode = z.getinfo("DERPYBase/" + launcher).external_attr >> 16
                assert mode & stat.S_IXUSR, "launcher must be executable"
        made.append((path, os.path.getsize(path)))
        print("✓ %-28s %5.1f MB" % (os.path.basename(path), os.path.getsize(path) / 1e6))
    return made


if __name__ == "__main__":
    if len(sys.argv) < 2:
        print(__doc__)
        sys.exit(2)
    build(sys.argv[1])
