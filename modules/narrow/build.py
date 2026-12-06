#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
# DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
"""Inline the engine and the data into one self-contained page: modules/narrow/narrow.html.

    python3 modules/narrow/build_data.py && python3 modules/narrow/gen_claims.py && python3 modules/narrow/build.py
"""
import os

HERE = os.path.dirname(os.path.abspath(__file__))


def main():
    src = open(os.path.join(HERE, "narrow.src.html"), encoding="utf-8").read()
    eng = open(os.path.join(HERE, "engine.js"), encoding="utf-8").read()
    hotels = open(os.path.join(HERE, "data", "hotels.json"), encoding="utf-8").read()
    claims = open(os.path.join(HERE, "data", "claims.json"), encoding="utf-8").read()
    for t in (eng, hotels, claims):
        assert "</script" not in t
    for m in ("/*ENGINE*/", "/*DATA_HOTELS*/", "/*DATA_CLAIMS*/"):
        assert src.count(m) == 1, m
    page = src.replace("/*ENGINE*/", eng).replace("/*DATA_HOTELS*/", hotels).replace("/*DATA_CLAIMS*/", claims)
    out = os.path.join(HERE, "narrow.html")
    with open(out, "w", encoding="utf-8") as f:
        f.write(page)
    print("modules/narrow/narrow.html: %d KB" % (len(page.encode()) // 1024))


if __name__ == "__main__":
    main()
