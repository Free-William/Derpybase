# SPDX-License-Identifier: Apache-2.0
"""Build studio-campaign.html: campaign.py's payload embedded into app.html (one self-contained page)."""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, "..", "ux", "pagekit"))
import campaign  # noqa: E402
import pagekit  # noqa: E402

model = pagekit.js(campaign.payload(), ensure_ascii=False, separators=(",", ":"))
page = pagekit.fill(pagekit.read(os.path.join(HERE, "app.html")), {
    "/*UICOREJS*/": pagekit.ui_core(),
    "/*MODEL*/": model,
}, "app.html")
pagekit.write(os.path.join(HERE, "studio-campaign.html"), page)
print("studio-campaign.html", len(page), "bytes")
