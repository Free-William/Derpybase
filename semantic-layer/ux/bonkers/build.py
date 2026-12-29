# SPDX-License-Identifier: Apache-2.0
# DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
"""Build bonkers.html from the template, slots.csv and the rolls:  python build.py [--data out/data.js] [--out out/bonkers.html]"""
import argparse
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
UX = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(UX, "pagekit"))
sys.path.insert(0, os.path.join(UX, "feel"))
sys.path.insert(0, HERE)
import pagekit  # noqa: E402
import gen  # noqa: E402

PAGE_ROWS = ("settings", "dx", "px", "groups", "events", "eras", "busters", "tooltips", "looks", "ages")


def rows_js(data_years):
    out = {n: gen.rows(n + ".csv") for n in PAGE_ROWS}
    anchors = [(int(r["year"]), float(r["mult"])) for r in gen.rows("trends.csv") if r["kind"] == "price"]
    out["price"] = [round(gen.curve(anchors, y), 4) for y in data_years]
    return "window.BONKERS_ROWS=" + pagekit.js(out, separators=(",", ":"), ensure_ascii=False) + ";"


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--data", default=os.path.join(HERE, "out", "data.js"))
    ap.add_argument("--out", default=os.path.join(HERE, "out", "bonkers.html"))
    a = ap.parse_args()
    data = pagekit.read(a.data)
    import json
    head, rolls = data[:data.index("=") + 1], json.loads(data[data.index("=") + 1:].rstrip().rstrip(";"))
    years = rolls["dicts"]["year"]
    # out/data.js is generated row data, not repo JavaScript: re-encode it with pagekit.js (the json path), which
    # escapes </, <!--, U+2028 and U+2029. script() only escapes </script, so a roll holding "<!--<script" could
    # swallow the page's own </script> (C26-F2). Same bytes as before for data with none of those.
    data_js = head + pagekit.js(rolls, separators=(",", ":")) + ";\n"
    import feel_rows

    def feel(_):
        return ("window.FEEL_ROWS=" + pagekit.js(feel_rows.tables(("themes", "sound_packs", "motion_sets", "tricks", "cues")),
                                                 separators=(",", ":"), ensure_ascii=False) + ";\n"
                + pagekit.script(pagekit.read(os.path.join(UX, "feel", "feel.js"))))

    page = pagekit.build(os.path.join(HERE, "bonkers.html"), os.path.join(HERE, "slots.csv"),
                         {"rows": lambda _: rows_js(years), "data": lambda _: data_js, "feel": feel})
    pagekit.write(a.out, page)
    print(a.out, len(page) // 1000, "KB")


if __name__ == "__main__":
    main()
