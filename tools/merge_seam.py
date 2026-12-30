"""Plan a conflicted two-parent merge in a disposable checkout. HEAD is the target.
--write rebuilds files for inspection. It never stages, commits or publishes.
"""
import argparse
import csv
import io
from pathlib import Path
import re
import subprocess
import sys

from manifest_inputs import tracked_files, BUNDLE_END

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "modules/forks"))
import forks


def git(*args):
    return subprocess.check_output(["git", *args], cwd=ROOT)


def table(raw):
    rows = list(csv.reader(io.StringIO(raw.decode("utf-8"), newline=""), strict=True))
    if not rows or not rows[0] or len(set(rows[0])) != len(rows[0]) or any(
            len(row) != len(rows[0]) for row in rows):
        raise ValueError("empty, repeated or ragged schema")
    return rows


def encode(rows):
    buf = io.StringIO(newline="")
    writer = csv.writer(buf)
    result = []
    for row in rows:
        buf.seek(0)
        buf.truncate()
        writer.writerow(row)
        result.append(buf.getvalue()[:-2] + "\n")
    return "".join(result).encode()


def append(parts, key):
    base, left, right = map(table, parts)
    if left[:len(base)] != base or right[:len(base)] != base:
        raise ValueError("changed schema, edit, reorder or deletion")
    index = base[0].index(key)
    seen = {}
    for side in (left, right):
        local = set()
        for row in side[1:]:
            k = row[index]
            if not k.strip() or k in local or seen.setdefault(k, row) != row:
                raise ValueError(f"duplicate, blank or competing {key}={k!r}")
            local.add(k)
    return encode([base[0], *seen.values()])


def history(logs, seals):
    for log, seal in zip(logs, seals):
        if log[0] != forks.LOG_HEAD or seal[0] != ["rows", "sha256"]:
            raise ValueError("fork schema changed")
        if log[:len(logs[0])] != logs[0] or seal[:len(seals[0])] != seals[0]:
            raise ValueError("rewritten fork history")
        facts = [dict(zip(log[0], row)) for row in log[1:]]
        forks.check_log(facts)
        forks.check_seals(facts, [dict(zip(seal[0], row)) for row in seal[1:]])
    ours, theirs = [side[len(logs[0]):] for side in logs[1:]]
    decisions = lambda rows: {row[2].split("/")[0] for row in rows}
    if decisions(ours) & decisions(theirs):
        raise ValueError("both branches touched the same decision")
    # Reapply admission rules to both additions in the final merge order.
    def facts_for(rows):
        return [dict(zip(forks.LOG_HEAD, row)) for row in rows]
    attrs, _, _ = forks.load_rules()
    forks.gate(facts_for(ours + theirs), facts_for(logs[0][1:]), attrs)
    merged = logs[1] + theirs
    pins = sorted(seals[1][1:] + [row for row in seals[2][1:] if row not in seals[1]], key=lambda row: int(row[0]))
    forks.check_seals(facts_for(merged[1:]), [dict(zip(seals[0][0], row)) for row in pins])
    return encode(merged), encode([seals[0][0]] + pins)


def layout(part):
    """Remove only the fields regen_bundles replaces."""
    text = part.decode("utf8")
    text = re.sub(r"Generated \S+ from commit `[0-9a-f]+`", "Generated", text, count=1)
    if "## Sources" in text:
        start = text.index("## Sources")
        end = text.index("```", text.index("```", start) + 3)
        text = text[:start] + re.sub(r"^([0-9a-f]{64})  (.+)$", r"hash  \2", text[start:end], flags=re.M) + text[end:]
    template, count = re.subn(
        r"(^<!-- FILE: ([^\n]+?) -->\n\n## File: `\2`\n\n).*?" + BUNDLE_END,
        r"\1", text, flags=re.M | re.S)
    if not count:
        raise ValueError("missing bundle template")
    return template


def plan():
    with Path(__file__).with_name("merge_seams.csv").open(newline="", encoding="utf8") as f:
        rules = {r["path"]: r for r in csv.DictReader(f)}
    conflicts = {}
    for record in git("ls-files", "-u", "-z").split(b"\0"):
        if record:
            meta, path = record.decode().split("\t", 1)
            mode, _, stage = meta.split()
            conflicts.setdefault(path, set()).add((mode, stage))
    if not conflicts:
        raise ValueError("no unresolved paths")
    for path, stages in conflicts.items():
        if path not in rules or stages != {("100644", s) for s in "123"}:
            raise ValueError(f"unknown seam or unsupported stages: {path}")
    if len((ROOT / git("rev-parse", "--git-path", "MERGE_HEAD").decode().strip()).read_text().splitlines()) != 1:
        raise ValueError("expected one incoming head")
    heads = git("rev-parse", "HEAD", "MERGE_HEAD").decode().splitlines()
    base, = git("merge-base", "--all", *heads).decode().splitlines()
    revs = [base, *heads]

    def versions(path):
        return [git("show", rev + ":" + path) for rev in revs]

    writes = {}
    recipes = {rules[p]["recipe"] for p in conflicts}
    rebuild = bool(recipes & {"log", "seal", "view"})
    bundles = bool(recipes & {"bundle", "manifest"})
    if rebuild or bundles:
        # The generators read working files. Keep staged merge resolutions,
        # but never publish unrelated unstaged bytes as generated evidence.
        dirty = set(git("diff", "--name-only", "-z").decode().split("\0")) - {""} - conflicts.keys()
        if dirty:
            raise ValueError(f"unstaged edits: {sorted(dirty)}")
    if rebuild:
        log, seal = [next(p for p in rules if rules[p]["recipe"] == kind)
                     for kind in ("log", "seal")]
        writes[log], writes[seal] = history(*[list(map(table, versions(p))) for p in (log, seal)])
    for path in conflicts:
        if [git("show", f":{stage}:{path}") for stage in "123"] != versions(path):
            raise ValueError(f"conflict stages differ from merge parents: {path}")
        rule = rules[path]
        if rule["recipe"] == "append":
            writes[path] = append(versions(path), rule["key"])
    if bundles:
        tracked_files(ROOT)
        for path, rule in rules.items():
            if rule["recipe"] != "bundle":
                continue
            parts = versions(path)
            if path not in conflicts:
                parts.append(git("show", ":" + path))
            headings = [re.findall(rb"^<!-- FILE: (.*?) -->$", part, re.M) for part in parts]
            if not headings[0] or headings[1:] != headings[:1] * (len(parts) - 1):
                raise ValueError("bundle membership changed")
            if len(set(map(layout, parts))) != 1:
                raise ValueError("bundle layout changed")
            if path in conflicts:
                writes[path] = parts[1]
    outputs = set(writes)
    for path, rule in rules.items():
        if (rebuild and rule["recipe"] == "view") or (bundles and rule["recipe"] in ("bundle", "manifest")):
            outputs.add(path)
    for path in outputs:
        dest = ROOT / path
        if dest.resolve() != dest or not dest.is_file():
            raise ValueError(f"unsafe or missing output: {path}")
        if path not in conflicts and git("diff", "--name-only", "--", path):
            raise ValueError(f"unstaged edits: {path}")
    return writes, outputs, rebuild, bundles


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--write", action="store_true")
    args = parser.parse_args()
    writes, outputs, rebuild, bundles = plan()
    print("Outputs", *sorted(outputs), sep="\n")
    if not args.write:
        return
    original = {p: (ROOT / p).read_bytes() for p in outputs}
    try:
        for path, data in writes.items():
            (ROOT / path).write_bytes(data)
        if rebuild:
            forks.build()
        if bundles:
            subprocess.run([sys.executable, "tools/regen_bundles.py"], cwd=ROOT, check=True)
    except BaseException:
        for path, data in original.items():
            (ROOT / path).write_bytes(data)
        raise
    print("Inspect outputs and run the affected suites and finish gate before staging.")


if __name__ == "__main__":
    try:
        main()
    except (ValueError, OSError, csv.Error, forks.Refused, subprocess.CalledProcessError) as error:
        sys.exit(f"refused: {error}")
