#!/usr/bin/env python3
"""Compile rows/*.csv into menu_bundle.js for zero-server file:// execution."""
import csv
import glob
import json
import os

HERE = os.path.dirname(os.path.abspath(__file__))


def read_csv(path):
    with open(path, newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def main():
    rows = {}
    for p in sorted(glob.glob(os.path.join(HERE, "rows", "*.csv"))):
        name = os.path.splitext(os.path.basename(p))[0]
        rows[name] = read_csv(p)

    out_path = os.path.join(HERE, "menu_bundle.js")
    payload = "window.R2_ROWS = " + json.dumps(rows, ensure_ascii=False, separators=(",", ":")) + ";\n"
    with open(out_path, "w", encoding="utf-8") as f:
        f.write(payload.replace("</", "<\\/"))

    summary = {k: len(v) for k, v in rows.items()}
    print(f"Built {out_path} ({len(payload):,} bytes): {summary}")


if __name__ == "__main__":
    main()
