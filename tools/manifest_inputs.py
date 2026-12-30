"""Require a complete checkout before regenerating published files."""
from pathlib import Path
import subprocess


def tracked_files(root):
    """Every tracked file, sorted bytewise, except the manifest itself. A file in the tree that is neither tracked nor
    ignored is refused (PR 1206 round 10: the manifest is git ls-files, so a new file regenerated before `git add` was
    left out of PUBLISHED-FILES.sha256 without a word): add it, or ignore it, first."""
    others = subprocess.check_output(["git", "ls-files", "-z", "--others", "--exclude-standard"], cwd=root)
    untracked = sorted(n.decode("utf-8", "replace") for n in others.split(b"\0")
                       if n and not (b"__pycache__" in n.split(b"/") and n.endswith((b".pyc", b".pyo"))))   # the interpreter's own by-products (importing this file writes one)
    if untracked:
        raise ValueError("untracked input: %s (git add it, or ignore it, before regenerating)" % ", ".join(untracked[:10]))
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


# Only a Part heading immediately introducing a file belongs to the template.
BUNDLE_END = r"(?=\n\n---\n\n# Part [^\n]+\n\n<!-- FILE: |\n\n\n<!-- FILE: |\Z)"
