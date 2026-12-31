"""Build cast.html, the report-breaker cast page, from out/cast.json (export.py). The page is a viewer: every word
and number it shows comes from the export, which follows the rows in rows/.

    python build_page.py [--data out/cast.json] [--out cast.html]
"""
import argparse
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent.parent.parent.parent / "semantic-layer" / "ux" / "pagekit"))
import pagekit  # noqa: E402


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--data", default=str(HERE / "out" / "cast.json"))
    ap.add_argument("--out", default=str(HERE / "cast.html"))
    a = ap.parse_args()
    data = json.load(open(a.data, encoding="utf-8"))
    page = pagekit.write_data(str(HERE / "page.html"), a.out, data, ensure_ascii=False)
    print(a.out, len(page), "bytes")


if __name__ == "__main__":
    main()
