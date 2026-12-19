"""Prepare and reconcile blind orchestration ratings. See README.md."""
import csv
import math
import random
import sys
from pathlib import Path


def read(path):
    with open(path, encoding="utf-8-sig", newline="") as stream:
        return list(csv.DictReader(stream))


def write(path, rows):
    with open(path, "x", encoding="utf-8", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)


def index(rows, *fields):
    result = {}
    for row in rows:
        key = tuple(row[f] for f in fields)
        if not all(s and s.strip() == s for s in key) or key in result:
            raise ValueError(f"blank, padded or repeated key {key}")
        result[key] = row
    if not result:
        raise ValueError("empty sheet")
    return result


def blind(rows):
    index(rows, "model", "item")
    models = {r["model"] for r in rows}
    items = {r["item"] for r in rows}
    if len(items) != 5 or len(rows) != len(models) * 5:
        raise ValueError("expected the same five items for each model")
    key, sheet = [], []
    for i, r in enumerate(random.SystemRandom().sample(rows, len(rows)), 1):
        seconds = float(r["seconds"])
        if not math.isfinite(seconds) or seconds < 0:
            raise ValueError("invalid elapsed time")
        if any(m.casefold() in (r["item"] + " " + r["reply"]).casefold() for m in models):
            raise ValueError("review identifying text before blinding")
        token = f"R{i:05d}"
        key.append(dict(id=token, model=r["model"], item=r["item"], seconds=seconds, reply=r["reply"]))
        sheet.append(dict(id=token, item=r["item"], reply=r["reply"],
                          claim="", job="", verdict="", inventions="", why=""))
    return key, sheet


def reconcile(key, ratings):
    private = index(key, "id")
    public = index(ratings, "id")
    if private.keys() != public.keys():
        raise ValueError("missing or unexpected rating IDs")
    merged = []
    for token, record in private.items():
        row = public[token]
        if row["reply"] != record["reply"] or row["item"] != record["item"] or not row["why"].strip():
            raise ValueError("changed reply, wrong item or missing explanation")
        marks = {k: row[k] for k in ("claim", "job", "verdict")}
        if any(v not in ("0", "1") for v in marks.values()) or not row["inventions"].isdecimal():
            raise ValueError("expected binary marks and a nonnegative invention count")
        if not row["reply"].strip() and "1" in marks.values():
            raise ValueError("empty answer received credit")
        merged.append(dict(record, **marks, inventions=row["inventions"], why=row["why"]))
    return merged


if __name__ == "__main__":
    if len(sys.argv) != 5 or sys.argv[1] not in ("blind", "join"):
        raise SystemExit("blind replies.csv private.csv judge.csv | join private.csv rated.csv scored.csv")
    mode, source, second, output = sys.argv[1:]
    if mode == "blind":
        key, sheet = blind(read(source))
        if Path(output).exists() or Path(second).resolve() == Path(output).resolve():
            raise SystemExit("choose distinct new output paths")
        write(second, key)
        write(output, sheet)
    else:
        write(output, reconcile(read(source), read(second)))
