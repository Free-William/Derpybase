#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
# DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
"""Build reality.html: every reality-check flag on a timeline, and for each traced flag the walk from file and line
to flag, the robot's body and timeline, and what each possible fix would change. The page is a viewer: everything it
shows is in reality.json (reality.py trace).

Usage: python build_page.py [--data reality.json] [--out reality.html]"""
import argparse
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[4] / "semantic-layer" / "ux" / "pagekit"))
import pagekit  # noqa: E402


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--data", default=str(HERE / "reality.json"))
    ap.add_argument("--out", default=str(HERE / "reality.html"))
    a = ap.parse_args()
    data = json.loads(Path(a.data).read_text(encoding="utf-8"))
    page = pagekit.write_data(str(HERE / "page.html"), a.out, data, ensure_ascii=False)
    print(a.out, len(page), "bytes")


if __name__ == "__main__":
    main()
