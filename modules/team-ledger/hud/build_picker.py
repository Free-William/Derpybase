#!/usr/bin/env python3
"""Writes picker_data.js from looks.csv and takes.csv: every HUD look the team has made, each credited to its take."""
import csv, json, os, sys

HERE = os.path.dirname(os.path.abspath(__file__))


def read(name):
    with open(os.path.join(HERE, name), newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def build():
    looks, takes = read("looks.csv"), read("takes.csv")
    known = {t["take"] for t in takes}
    bad = [l["look"] for l in looks if l["take"] and l["take"] not in known]
    bad += [l["look"] for l in looks if not os.path.exists(os.path.join(HERE, l["page"].split("?")[0]))]
    if bad:
        sys.exit("looks with no take or no page: %s" % bad)
    return "window.HUD_PICKER = %s;\n" % json.dumps({"looks": looks, "takes": takes}, separators=(",", ":"))


if __name__ == "__main__":
    out = os.path.join(HERE, "picker_data.js")
    js = build()
    if "--check" in sys.argv:
        sys.exit(0 if open(out, encoding="utf-8").read() == js else "picker_data.js is stale: run build_picker.py")
    open(out, "w", encoding="utf-8").write(js)
    print("%s looks" % js.count('"look"'))
