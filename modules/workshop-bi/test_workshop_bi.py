# SPDX-License-Identifier: Apache-2.0
# DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
"""Checks for workshop-bi: the Report Workshop's proved tiles as Tableau and Power BI files, on the committed Sunny
Hollow store.     python modules/workshop-bi/test_workshop_bi.py        (needs node with Playwright)"""
import os
import shutil
import sys
import xml.etree.ElementTree as ET
import zipfile

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "paper-trail"))
from checks import TMP, check, done, refused  # noqa: E402
import build_bi  # noqa: E402

SAMPLE = os.path.join(HERE, "..", "workshop", "samples", "sunny-hollow")
out = os.path.join(TMP, "store")
os.makedirs(out)
shutil.copy(os.path.join(SAMPLE, "rows.csv"), out)   # the committed store, which the Workshop's own test proves is what its steps give
ARGS = ["--dir", out, "--sql", os.path.join(SAMPLE, "inputs", "source.sql"), "--name", "Sunny Hollow ED visits"]

bi = os.path.join(TMP, "bi")
rc = build_bi.main([os.path.join(SAMPLE, "data"), bi] + ARGS)
check(rc == 0 and os.path.exists(os.path.join(bi, "Sunny Hollow ED visits.twbx")) and os.path.exists(os.path.join(bi, "powerbi", "Sunny Hollow ED visits.pbip")),
      "a Tableau workbook and a Power BI project are written")
with open(os.path.join(bi, "receipt.md"), encoding="utf-8") as f:
    receipt = f.read()
check(receipt.count("| written |") == 1 and receipt.count("| left out |") == 5 and "as its check proved" in receipt and "built on a held field" in receipt and "| mapping:region | check:region |" in receipt and "Nothing outside themselves" in receipt,
      "only the tile that is proved and has a sheet is written; the other five are left out, each with its reason")
with zipfile.ZipFile(os.path.join(bi, "Sunny Hollow ED visits.twbx")) as z:
    twb = ET.fromstring(z.read("Sunny Hollow ED visits.twb"))
check([w.get("name") for w in twb.iter("worksheet")] == ["Member months, by month"]
      and [z.get("name") for z in twb.find("dashboards/dashboard").iter("zone") if z.get("name")] == ["Member months, by month"],
      "the workbook holds one sheet and a dashboard with that sheet in its slot, and nothing for an unproved tile")
sys.path.insert(0, os.path.join(HERE, "..", "..", "tools", "bi-check"))
import tableau_shape_check  # noqa: E402
check(tableau_shape_check.main([os.path.join(bi, "Sunny Hollow ED visits.twbx")]) == 0, "the workbook passes the repo's Tableau shape check (rules from Desktop's own refusals)")
other = os.path.join(TMP, "other-data")
shutil.copytree(os.path.join(SAMPLE, "data"), other)
with open(os.path.join(other, "eligibility.csv"), encoding="utf-8") as f:
    kept = f.read().splitlines()
with open(os.path.join(other, "eligibility.csv"), "w", encoding="utf-8") as f:
    f.write("\n".join(kept[:-1]) + "\n")   # the tables changed after the check was run: one member month fewer
check("but its check proved" in refused(build_bi.main, [other, os.path.join(TMP, "bi2")] + ARGS) and not os.path.exists(os.path.join(TMP, "bi2")),
      "if the tables no longer give what the check proved, nothing is written")

for name in sorted(os.listdir(os.path.join(HERE, "sunny-hollow"))):
    a, b2 = os.path.join(HERE, "sunny-hollow", name), os.path.join(bi, name)
    if os.path.isfile(a):
        with open(a, "rb") as f, open(b2, "rb") as g:
            check(f.read() == g.read(), "the committed %s is exactly what the build writes" % name)
# Switch the certified line to a bar, keeping its two breakdown columns and proof.
rows = os.path.join(out, "rows.csv")
with open(rows, encoding="utf-8", newline="") as f:
    contents = f.read()
with open(rows, "w", encoding="utf-8", newline="") as f:
    f.write(contents.replace("tile:a-mm-region,mark,line,", "tile:a-mm-region,mark,bar,"))
multi = os.path.join(TMP, "bi-multi")
build_bi.main([os.path.join(SAMPLE, "data"), multi] + ARGS)
with open(os.path.join(multi, "receipt.md"), encoding="utf-8") as f:
    omitted = f.read()
check("BI export supports one breakdown column per tile" in omitted and omitted.count("| written |") == 1,
      "a proved multi-column bar is left out with its reason and the supported tile still exports")
with open(os.path.join(HERE, "build_bi.py"), encoding="utf-8") as f:
    check("ET.SubElement" not in f.read() and sorted(n for n in os.listdir(HERE) if n.endswith(".py")) == ["build_bi.py", "test_workshop_bi.py"],
          "one adapter script, and it builds no Tableau or Power BI structure of its own")
done()
