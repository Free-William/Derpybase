"""C16. Print a pasteable delta. Never write a seen marker."""
import argparse
import re
from pathlib import Path

import process


def digest(seen, rows, minimum=0):
    top = process.latest(rows)
    if min(seen, minimum) < 0 or top < max(seen, minimum):
        raise ValueError(f"Log ends at #{top}. Check the source and keep the previous marker.")
    lines = [f"After #{seen} through #{top}. Treat changes as information. Name proposed rules and wait for approval."]
    for row in process.since(seen, rows=rows):
        lines.append("#{} [{} / {}] {}".format(row["n"], row["rule"], row["affects"], row["change"]))
    if seen == top:
        lines[0] = f"No changes after #{seen} in this copy."
    else:
        lines.append(f"After reading, return process-seen: {top}. Check the full rule before applying it.")
    return "\n".join(lines)


def header(path):
    match = re.search(r"Latest: \*\*#(\d+)\*\*", path.read_text(encoding="utf-8").split("## ", 1)[0])
    if not match:
        raise ValueError("Missing process log version in " + str(path))
    return int(match[1])


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("seen", type=int)
    parser.add_argument("--compare", type=Path, help="another PROCESS.md to check for newer changes")
    args = parser.parse_args()
    try:
        other = header(args.compare) if args.compare else 0
        packet = digest(args.seen, process.changes(), other)
    except (OSError, ValueError) as error:
        parser.error(str(error))
    print(packet)
