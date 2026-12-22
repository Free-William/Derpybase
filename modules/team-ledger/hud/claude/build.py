#!/usr/bin/env python3
"""looks.csv -> looks_data.js, so the page reads the rows without a server. Don't edit looks_data.js by hand."""
import csv, json, os
HERE = os.path.dirname(os.path.abspath(__file__))
rows = list(csv.DictReader(open(os.path.join(HERE, "looks.csv"), encoding="utf-8")))
with open(os.path.join(HERE, "looks_data.js"), "w", encoding="utf-8") as f:
    f.write("// Built by build.py from looks.csv. Don't edit by hand.\nwindow.HUD_LOOKS = " +
            json.dumps(rows, ensure_ascii=False, indent=0) + ";\n")
print(len(rows), "looks")
