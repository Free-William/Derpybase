# SPDX-License-Identifier: Apache-2.0
# DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
"""Build step for the Space image: download space.csv's model_file into model_dir and check it against model_sha256.
Standard library only. Refuses (exit 1) on a hash mismatch, so a bad download fails the build instead of the box."""
import csv
import hashlib
import os
import sys
import urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
with open(os.path.join(HERE, "space.csv"), newline="", encoding="utf-8") as f:
    S = {r["key"]: r["value"] for r in csv.DictReader(f)}


def url():
    repo = S["model"].split(":")[0]
    return "https://huggingface.co/%s/resolve/main/%s" % (repo, S["model_file"])


def main():
    d = os.path.expanduser(S["model_dir"])
    os.makedirs(d, exist_ok=True)
    out, part, h = os.path.join(d, S["model_file"]), os.path.join(d, S["model_file"] + ".part"), hashlib.sha256()
    with urllib.request.urlopen(url(), timeout=120) as r, open(part, "wb") as f:
        for chunk in iter(lambda: r.read(1 << 20), b""):
            h.update(chunk)
            f.write(chunk)
    if h.hexdigest() != S["model_sha256"]:
        os.remove(part)
        sys.exit("model_file hash %s is not space.csv's model_sha256" % h.hexdigest())
    os.replace(part, out)
    print("model ready:", out)


if __name__ == "__main__":
    main()
