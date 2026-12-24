"""Require a complete checkout before regenerating published files."""
from pathlib import Path
import subprocess


def tracked_files(root):
    raw = subprocess.check_output(["git", "ls-files", "-z", "--deduplicate"], cwd=root)
    paths = []
    for name in sorted(raw.split(b"\0")):
        if not name or name == b"PUBLISHED-FILES.sha256":
            continue
        path = name.decode("utf-8")
        if "\n" in path or "\r" in path:
            raise ValueError(f"line break in manifest path: {path!r}")
        if not (Path(root) / path).is_file():
            raise ValueError(f"missing tracked input: {path}")
        paths.append(path)
    return paths
