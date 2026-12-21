"""Build playback.html from the playback and casebook rows.

The page is a viewer: every word it shows comes from these files.
  playback/steps.csv             one row per step of the load (P01-P15)
  playback/not-made-of-data.csv  the parts that are code, and how to make them more data
  playback/whats-new.csv         what landed since the walkthrough was written, per step, with its PRs and status
  playback/usability.csv         other ways to present each step, from three agent families, with the principle each follows or bends
  casebook/casebook.json         the busters, traced frame by frame (built by casebook.py)
  runs/summary.csv               timing per box and stage

Usage: python build_page.py [--out playback.html]
"""
import argparse
import csv
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
PIPE = HERE.parent


def rows(path):
    with open(path, newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default=str(HERE / "playback.html"))
    a = ap.parse_args()
    data = {
        "steps": rows(HERE / "steps.csv"),
        "code": rows(HERE / "not-made-of-data.csv"),
        "usability": rows(HERE / "usability.csv"),
        "new": rows(HERE / "whats-new.csv"),
        "cases": json.loads((PIPE / "casebook" / "casebook.json").read_text(encoding="utf-8")),
        "timing": [r for r in rows(PIPE / "runs" / "summary.csv")],
    }
    blob = json.dumps(data, ensure_ascii=False, separators=(",", ":"))
    blob = blob.replace("</", "<\\/")  # keep the script tag closed only where we close it
    page = (HERE / "page.html").read_text(encoding="utf-8").replace("/*DATA*/null", blob)
    Path(a.out).write_text(page, encoding="utf-8")
    print(a.out, len(page), "bytes")


if __name__ == "__main__":
    main()
