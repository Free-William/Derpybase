# SPDX-License-Identifier: Apache-2.0
# DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
"""Create (if needed) and upload the public sandbox as a Hugging Face Docker Space: only the paths the Dockerfile copies, with the Dockerfile
and this folder's README (the Space's card) at the Space's root.

    pip install -U huggingface_hub && hf auth login
    python modules/sandbox-mcp/space/push.py <hf-name>/derpybase-sandbox [--dry-run]
"""
import argparse
import os
import re
import shutil
import sys
import csv
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(HERE)))


def paths():
    """Every source path the Dockerfile COPYs, read from the Dockerfile itself so the two can't drift."""
    out = []
    for line in open(os.path.join(HERE, "Dockerfile"), encoding="utf-8"):
        m = re.match(r"COPY\s+(?:--\S+\s+)*(.+)\s+\S+\s*$", line.strip())
        if m:
            out += m.group(1).split()
    return out


def rows():
    """space.csv as key -> value."""
    return {r["key"]: r["value"] for r in csv.DictReader(open(os.path.join(HERE, "space.csv"), encoding="utf-8"))}


def upload_args(r):
    """How the upload treats the Space's old files and old commits, read from the rows."""
    mirror = r.get("mirror", "no") == "yes"
    return {"delete_patterns": "*" if mirror else None, "squash": r.get("squash_history", "no") == "yes",
            "prune": r.get("prune_lfs", "no") == "yes"}


def sha256(path):
    import hashlib
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for block in iter(lambda: f.read(1 << 20), b""):
            h.update(block)
    return h.hexdigest()


def stale_lfs(lfs_files, keep):
    """The Space's stored large files whose content is not among the files this upload stages."""
    return [f for f in lfs_files if f.file_oid not in keep]


def prune_lfs(api, space, d):
    """Squashing drops old commits, but their large files stay stored (and counted) until deleted. Delete every one
    this upload doesn't carry; a refusal only prints, so the upload still gets its try."""
    keep = {sha256(os.path.join(r, f)) for r, _, fs in os.walk(d) for f in fs}
    try:
        stale = stale_lfs(list(api.list_lfs_files(space, repo_type="space")), keep)
        if stale:
            api.permanently_delete_lfs_files(space, stale, repo_type="space")
        print("Deleted %d stored large files (%.0f MB) that this upload doesn't carry." % (
            len(stale), sum(f.size for f in stale) / 1e6))
    except Exception as e:  # noqa: BLE001 - the token may lack the right; say so and carry on
        print("Could not delete old stored files (%s). On the Space: Settings, Storage, List LFS files, delete." % e)


def check_card():
    """Hugging Face refuses a card whose front matter breaks its rules; catch the ones we've hit before uploading."""
    text = open(os.path.join(HERE, "README.md"), encoding="utf-8").read()
    m = re.search(r"^short_description: (.*)$", text, re.M)
    if m and len(m.group(1).strip()) > 60:
        sys.exit("README.md short_description is %d characters; Hugging Face allows 60" % len(m.group(1).strip()))
    for key in ("sdk: docker", "app_port: 7860"):
        if key not in text:
            sys.exit("README.md front matter needs " + key)


def stage(dest):
    for p in paths():
        src = os.path.join(ROOT, p)
        if not os.path.exists(src):
            sys.exit("missing: " + p)
        to = os.path.join(dest, p)
        if os.path.isdir(src):
            shutil.copytree(src, to, dirs_exist_ok=True, ignore=shutil.ignore_patterns("__pycache__", "test_*", "push.py", "record_*", "smoke_*", "*.mp4", "*.gif"))
        else:
            os.makedirs(os.path.dirname(to), exist_ok=True)
            shutil.copy2(src, to)
    shutil.copy2(os.path.join(HERE, "Dockerfile"), os.path.join(dest, "Dockerfile"))
    shutil.copy2(os.path.join(HERE, "README.md"), os.path.join(dest, "README.md"))


def main(argv=None):
    a = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    a.add_argument("space", help="<hf-name>/<space-name>")
    a.add_argument("--dry-run", action="store_true", help="list what would be uploaded and stop")
    o = a.parse_args(argv)
    check_card()
    with tempfile.TemporaryDirectory() as d:
        stage(d)
        files = sorted(os.path.relpath(os.path.join(r, f), d) for r, _, fs in os.walk(d) for f in fs)
        print("\n".join(files))
        if o.dry_run:
            return 0
        from huggingface_hub import HfApi
        api = HfApi()   # uses the token from `hf auth login` (or HF_TOKEN)
        # makes the Space if it isn't there yet (public, Docker, free CPU basic); leaves an existing one as it is
        api.create_repo(o.space, repo_type="space", space_sdk="docker", private=False, exist_ok=True)
        how = upload_args(rows())
        if how["squash"]:
            # squash first as well: once the Space is full, the upload itself is refused, so the old commits must go before it
            api.super_squash_history(repo_id=o.space, repo_type="space", commit_message="DERPYBase sandbox")
        if how["prune"]:
            prune_lfs(api, o.space, d)
        api.upload_folder(repo_id=o.space, repo_type="space", folder_path=d, commit_message="DERPYBase sandbox",
                          delete_patterns=how["delete_patterns"])
        if how["squash"]:
            # and again after: every upload adds a commit that keeps its files; the free tier caps a Space at 1 GB
            api.super_squash_history(repo_id=o.space, repo_type="space", commit_message="DERPYBase sandbox")
        print("Uploaded. Watch the build at https://huggingface.co/spaces/" + o.space)
    return 0


if __name__ == "__main__":
    sys.exit(main())
