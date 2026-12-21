"""Rebuild PP3 from synthetic plans and pocket-kin kind IDs. No model calls."""
import csv
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[3]))
from conditions import pip

PROJECTS = ["library fair", "garden club", "music festival", "science camp", "art show"]


def rows(path):
    with path.open(encoding="utf-8-sig", newline="") as f:
        yield from csv.DictReader(f)


def example(row, project):
    source = project + " " + row["source"]
    op, arg, request = row["operation"], row["argument"], row["request"]
    steps = []

    def step(name, body):
        steps.append(f"{len(steps)+1}. *{name}* is {body}.")
        return name

    target = source
    hint = ""
    if op in ("keep", "keepcount"):
        target = step("matches", f"those of *{source}* for which *{arg}*")
        hint = f"Keep entries matching '{arg}'. "
    elif op in ("once", "count"):
        target = step("distinct entries", f"*{source}*, each one only once, earliest first")
        hint = "Remove duplicates in first occurrence order. "
    elif op in ("order", "first", "last"):
        target = step("sorted entries", f"*{source}* in order of *{arg}*")
        hint = f"Sort by {arg} ascending. "
        if op != "order":
            target = step("selected", f"the {op} of *{target}*")
            hint += f"Take the {op} entry. "
    elif op == "group":
        target = step("groups", f"*{source}* put into groups by *{arg}*, earliest group first")
    elif op not in ("each", "minus", "sum"):
        raise ValueError(op)

    if op in ("count", "keepcount"):
        body = f"how many there are in *{target}*"
    elif op == "group":
        body = f"how many there are in each group of *{target}*"
    elif op == "each":
        body = f"*{arg}* for each of *{target}*"
    elif op == "minus":
        body = f"*{source}* minus *{project} {arg}*"
        hint = f"Subtract {project} {arg}. "
    elif op == "sum":
        body = f"*{target}* all added up"
    else:
        body = f"*{request}* done your way, to *{target}*"
    step("answer", body)
    ask = f"Use the {source}. {hint}{request[0].upper() + request[1:]}."
    return ask, steps


def build():
    kinds = {r["id"]: r["kind"] for r in rows(HERE.parents[5] / "pocket-kin/rows/tasks.csv")}
    records = []
    for i, row in enumerate(rows(HERE / "plans.csv"), 1):
        key = row["kind_id"]
        for project in PROJECTS:
            ask, steps = example(row, project)
            readback = pip(steps)
            if readback[-1] != f"Pip got all {len(steps)}. Pip goes! ~":
                raise ValueError((ask, steps, readback))
            records.append(dict(kind_id=key, kind=kinds[key], pattern=f"{key}-{i:02}",
                                ask=ask, steps=steps))
    if (len(records) != 300 or len({r["kind"] for r in records}) < 20
            or len({tuple(r["steps"]) for r in records}) != len(records)
            or len({r["ask"] for r in records}) != len(records)):
        raise ValueError("Check PP3 coverage and uniqueness")
    payload = "".join(json.dumps(r, ensure_ascii=False) + "\n" for r in records)
    (HERE / "steps.jsonl").write_bytes(payload.encode())
    print(len(records), "whole reads,", sum(len(r["steps"]) for r in records), "steps")


if __name__ == "__main__":
    build()
